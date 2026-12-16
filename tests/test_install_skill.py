"""The URL installer must work outside a checkout, with no plotting dependencies."""

import io
import json
import os
import subprocess
import sys
from pathlib import Path

import install_skill as installer
import pytest

SOURCE = Path(__file__).resolve().parents[1] / "src/mplplots/data/skills/mplplots"
DOCUMENTS = {name: (SOURCE / name).read_bytes() for name in installer.FILES}
COMMIT = "a" * 40


def test_standalone_help_does_not_import_the_package(tmp_path: Path) -> None:
    script = tmp_path / "install_skill.py"
    script.write_bytes(Path(installer.__file__).read_bytes())
    result = subprocess.run(
        [sys.executable, "-I", "-B", "-S", str(script), "--help"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=True,
    )
    assert "--client" in result.stdout


@pytest.fixture
def remote(monkeypatch: pytest.MonkeyPatch) -> dict[str, bytes]:
    def resolve(args: list[str], **_kwargs: object) -> subprocess.CompletedProcess[bytes]:
        assert args == ["git", "ls-remote", "--exit-code", installer.REPOSITORY, "refs/heads/main"]
        revision = os.environ["TEST_REVISION"]
        return subprocess.CompletedProcess(args, 0, f"{revision}\trefs/heads/main\n".encode())

    monkeypatch.setenv("TEST_REVISION", COMMIT)
    monkeypatch.setattr(installer.subprocess, "run", resolve)
    payload = DOCUMENTS.copy()

    def fetch(url: str, *, timeout: int) -> io.BytesIO:
        prefix = f"{installer.RAW}/{os.environ['TEST_REVISION']}/src/mplplots/data/skills/mplplots/"
        assert url.startswith(prefix) and timeout > 0
        return io.BytesIO(payload[url.removeprefix(prefix)])

    monkeypatch.setattr(installer, "urlopen", fetch)
    monkeypatch.setattr(sys, "argv", ["install_skill.py", "--client", "codex"])
    return payload


@pytest.fixture
def target(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    return tmp_path / ".codex/skills/mplplots"


def test_snapshot_refresh_and_repair(
    remote: dict[str, bytes], target: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert installer.main() == 0
    assert not (tmp_path / ".claude").exists()
    assert not (tmp_path / ".agents").exists()
    assert not any(path.is_symlink() for path in tmp_path.rglob("*"))
    for name in installer.FILES:
        assert (target / name).read_bytes() == DOCUMENTS[name]
    assert json.loads((target / installer.RECEIPT).read_bytes())["commit"] == COMMIT
    os.utime(target / "SKILL.md", (1000, 1000))
    assert installer.main() == 0
    assert (target / "SKILL.md").stat().st_mtime == 1000
    (target / installer.FILES[1]).unlink()
    assert installer.main() == 0
    assert (target / installer.FILES[1]).read_bytes() == DOCUMENTS[installer.FILES[1]]
    monkeypatch.setenv("TEST_REVISION", "b" * 40)
    for name in installer.FILES:
        remote[name] += b"\nUpdated.\n"
    assert installer.main() == 0
    assert json.loads((target / installer.RECEIPT).read_bytes())["commit"] == "b" * 40
    for name in installer.FILES:
        assert (target / name).read_bytes() == remote[name]


@pytest.mark.parametrize("body", [b"", b"bad\n", b"# Style guide\ntruncated"])
def test_bad_download_preserves_previous_install(
    remote: dict[str, bytes], target: Path, body: bytes
) -> None:
    assert installer.main() == 0
    remote["SKILL.md"] += b"\nUpdated.\n"
    remote[installer.FILES[1]] = body
    assert installer.main() == 1
    for name in installer.FILES:
        assert (target / name).read_bytes() == DOCUMENTS[name]


@pytest.mark.parametrize("name", [*installer.FILES, installer.RECEIPT, "my-notes.md"])
def test_local_edits_and_extra_files_stop_an_update(
    target: Path, remote: dict[str, bytes], name: str
) -> None:
    assert installer.main() == 0
    (target / name).write_bytes(b"mine")
    remote["SKILL.md"] += b"\nUpdated.\n"
    assert installer.main() == 3
    assert (target / name).read_bytes() == b"mine"


@pytest.mark.parametrize("component", [".codex", ".codex/skills", ".codex/skills/mplplots"])
def test_never_follows_linked_directories(tmp_path: Path, component: str) -> None:
    outside = tmp_path / "other"
    outside.mkdir()
    link = tmp_path / component
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(outside, target_is_directory=True)
    with pytest.raises(installer.Conflict):
        installer.install(tmp_path, ("codex",))
    assert list(outside.iterdir()) == []


def test_refuses_an_unmanaged_directory_and_a_dangling_link(
    tmp_path: Path, target: Path, remote: dict[str, bytes]
) -> None:
    target.mkdir(parents=True)
    (target / "SKILL.md").write_text("mine")
    assert installer.main() == 3
    assert (target / "SKILL.md").read_text() == "mine"
    target.rename(tmp_path / "mine")
    assert installer.main() == 0
    (target / "SKILL.md").unlink()
    (target / "SKILL.md").symlink_to(tmp_path / "missing")
    remote["SKILL.md"] += b"\nUpdated.\n"
    assert installer.main() == 3
    assert (target / "SKILL.md").is_symlink() and not (tmp_path / "missing").exists()


def test_busy_and_failed_switch_leave_old_documents(
    remote: dict[str, bytes], target: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert installer.main() == 0
    work = tmp_path / ".codex/.mplplots-install"
    work.mkdir()
    assert installer.main() == 75
    work.rmdir()
    original = Path.rename

    def rename(path: Path, dest: Path) -> Path:
        if path == work / "new":
            raise OSError("simulated failed install")
        return original(path, dest)

    monkeypatch.setattr(Path, "rename", rename)
    remote["SKILL.md"] += b"\nUpdated.\n"
    assert installer.main() == 1
    assert not work.exists()
    for name in installer.FILES:
        assert (target / name).read_bytes() == DOCUMENTS[name]


def test_both_clients_are_checked_before_updating_either(
    target: Path, remote: dict[str, bytes], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "argv", ["install_skill.py", "--client", "all"])
    assert installer.main() == 0
    other = tmp_path / ".claude/skills/mplplots"
    for root in (target, other):
        for name in installer.FILES:
            assert (root / name).read_bytes() == DOCUMENTS[name]
    (other / "SKILL.md").write_text("mine")
    remote["SKILL.md"] += b"\nUpdated.\n"
    assert installer.main() == 3
    assert (target / "SKILL.md").read_bytes() == DOCUMENTS["SKILL.md"]
    assert (other / "SKILL.md").read_text() == "mine"


def test_invalid_receipt_and_work_file_are_conflicts(
    target: Path, remote: dict[str, bytes], tmp_path: Path
) -> None:
    assert installer.main() == 0
    receipt = target / installer.RECEIPT
    state = json.loads(receipt.read_bytes())
    del state["commit"]
    receipt.write_text(json.dumps(state))
    remote["SKILL.md"] += b"\nUpdated.\n"
    assert installer.main() == 3
    work = tmp_path / ".codex/.mplplots-install"
    work.write_text("mine")
    assert installer.main() == 3
    assert work.read_text() == "mine"


def test_edit_during_staging_survives_switch(
    remote: dict[str, bytes], target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert installer.main() == 0
    remote["SKILL.md"] += b"\nUpdated.\n"
    original = Path.rename

    def rename(path: Path, dest: Path) -> Path:
        if path == target:
            (target / "notes").write_text("mine")
        return original(path, dest)

    monkeypatch.setattr(Path, "rename", rename)
    assert installer.main() == 3
    assert (target / "notes").read_text() == "mine"
    assert (target / "SKILL.md").read_bytes() == DOCUMENTS["SKILL.md"]


@pytest.mark.parametrize("component", [".codex", ".codex/skills"])
def test_redirected_parent_during_download_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, component: str
) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    # A different client root may even have its own in-flight installation.
    other_work = elsewhere / ".mplplots-install"
    other_work.mkdir()
    (other_work / "note").write_text("mine")
    (elsewhere / "skills").mkdir()

    def redirect() -> tuple[str, dict[str, bytes]]:
        parent = tmp_path / component
        parent.rename(tmp_path / "original")
        parent.symlink_to(elsewhere, target_is_directory=True)
        return COMMIT, DOCUMENTS

    monkeypatch.setattr(installer, "download", redirect)
    with pytest.raises(installer.Conflict):
        installer.install(tmp_path, ("codex",))
    assert (other_work / "note").read_text() == "mine"
    assert not (elsewhere / "skills/mplplots").exists()
    assert not (elsewhere / "mplplots").exists()
