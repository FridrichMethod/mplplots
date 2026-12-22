"""The URL installer must work outside a checkout, with no plotting dependencies."""

import errno
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import install_skill as installer
import pytest

SOURCE = Path(__file__).resolve().parents[1] / "src/mplplots/data/skills/mplplots"
DOCUMENTS = {name: (SOURCE / name).read_bytes() for name in installer.FILES}
COMMIT = "a" * 40
# Runs the real installer up to its download, then waits there until the test kills it.
INTERRUPTED = """
import sys
sys.path.insert(0, sys.argv.pop(1))
import install_skill

def download():
    print("downloading", flush=True)
    sys.stdin.read()
    raise OSError("not killed")

install_skill.download = download
sys.exit(install_skill.main())
"""


def snapshot(root: Path) -> dict[Path, bytes | None]:
    return {path: path.read_bytes() if path.is_file() else None for path in root.rglob("*")}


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
    return tmp_path / ".agents/skills/mplplots"


def test_snapshot_refresh_and_repair(
    remote: dict[str, bytes], target: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert installer.main() == 0
    assert [path.name for path in tmp_path.iterdir()] == [".agents"]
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


def test_other_content_of_the_shared_directory_is_left_alone(
    remote: dict[str, bytes], target: Path, tmp_path: Path
) -> None:
    for name in ("notes.md", "skills/notes.md", "skills/other/SKILL.md"):
        (tmp_path / ".agents" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / ".agents" / name).write_text("mine")
    (tmp_path / "release").mkdir()
    link = target.with_name("linked")
    link.symlink_to(tmp_path / "release", target_is_directory=True)
    before = snapshot(tmp_path)
    for _ in range(2):
        assert installer.main() == 0
        assert (target / "SKILL.md").read_bytes() == remote["SKILL.md"]
        assert {
            path: data
            for path, data in snapshot(tmp_path).items()
            if not path.is_relative_to(target) and path.name != ".mplplots-install.lock"
        } == before
        assert link.is_symlink()
        remote["SKILL.md"] += b"\nUpdated.\n"


@pytest.mark.parametrize("component", [".agents", ".agents/skills", ".agents/skills/mplplots"])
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


def test_held_lock_is_busy_before_any_download_or_change(
    remote: dict[str, bytes], target: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(sys, "argv", ["install_skill.py", "--client", "all"])
    assert installer.main() == 0
    remote["SKILL.md"] += b"\nUpdated.\n"
    with monkeypatch.context() as patch:
        patch.setattr(installer, "download", lambda: pytest.fail("downloaded without the locks"))
        for base in (".agents", ".claude"):
            with installer._lock(tmp_path / base / ".mplplots-install.lock"):
                before = snapshot(tmp_path)
                assert installer.main() == 75
                assert snapshot(tmp_path) == before
    assert installer.main() == 0
    assert (target / "SKILL.md").read_bytes() == remote["SKILL.md"]


@pytest.mark.usefixtures("remote")
@pytest.mark.parametrize("component", [".agents", ".agents/skills"])
def test_directory_created_by_another_process_is_used(
    target: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, component: str
) -> None:
    original = Path.mkdir

    def mkdir(path: Path, *args: Any, **kwargs: Any) -> None:
        if path == tmp_path / component:
            original(path)  # another process wins the race after the installer's check
        original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "mkdir", mkdir)
    assert installer.main() == 0
    for name in installer.FILES:
        assert (target / name).read_bytes() == DOCUMENTS[name]


@pytest.mark.usefixtures("remote")
def test_killed_installer_does_not_block_the_next_run(target: Path, tmp_path: Path) -> None:
    script = [sys.executable, "-I", "-B", "-c", INTERRUPTED]
    with subprocess.Popen(
        [*script, str(Path(installer.__file__).parent), "--client", "codex"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        text=True,
    ) as process:
        assert process.stdout is not None
        assert process.stdout.readline() == "downloading\n"
        assert installer.main() == 75
        process.kill()
        process.wait()
    work = tmp_path / ".agents/.mplplots-install"
    assert work.is_dir() and not target.exists()
    assert installer.main() == 0
    assert not work.exists()
    lock = work.with_name(".mplplots-install.lock")
    assert lock.is_file()
    if sys.platform != "win32":
        assert lock.stat().st_mode & 0o777 == 0o600
    for name in installer.FILES:
        assert (target / name).read_bytes() == DOCUMENTS[name]


@pytest.mark.usefixtures("remote")
@pytest.mark.parametrize("partial", [None, "new", "new/SKILL.md", "new/references/style-guide.md"])
def test_unfinished_copy_of_a_dead_run_is_removed(
    target: Path, tmp_path: Path, partial: str | None
) -> None:
    work = tmp_path / ".agents/.mplplots-install"
    work.mkdir(parents=True)
    if partial == "new":
        (work / partial).mkdir()
    elif partial:
        (work / partial).parent.mkdir(parents=True)
        (work / partial).write_bytes(b"---\nname: mpl")
    assert installer.main() == 0
    assert not work.exists()
    for name in installer.FILES:
        assert (target / name).read_bytes() == DOCUMENTS[name]


@pytest.mark.usefixtures("remote", "target")
@pytest.mark.parametrize(
    "name", ["previous/SKILL.md", "notes.md", "new/notes.md", "new/references/notes.md"]
)
def test_other_content_of_a_dead_run_is_kept(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    work = tmp_path / ".agents/.mplplots-install"
    (work / "new/references").mkdir(parents=True)
    (work / "new/SKILL.md").write_text("unfinished")
    (work / name).parent.mkdir(exist_ok=True)
    (work / name).write_text("mine")
    before = snapshot(work)
    assert installer.main() == 3
    assert snapshot(work) == before
    assert str((work / name).parent) in capsys.readouterr().err


@pytest.mark.usefixtures("remote", "target")
@pytest.mark.parametrize("name", ["previous", "new", "new/references", "new/SKILL.md"])
def test_links_in_the_directory_of_a_dead_run_are_kept(tmp_path: Path, name: str) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "SKILL.md").write_text("mine")
    link = tmp_path / ".agents/.mplplots-install" / name
    link.parent.mkdir(parents=True)
    link.symlink_to(outside)
    assert installer.main() == 3
    assert link.is_symlink()
    assert (outside / "SKILL.md").read_text() == "mine"


@pytest.mark.usefixtures("remote")
@pytest.mark.parametrize("kind", ["link", "dangling link", "directory"])
def test_lock_must_be_a_regular_file(target: Path, tmp_path: Path, kind: str) -> None:
    lock = tmp_path / ".agents/.mplplots-install.lock"
    lock.parent.mkdir()
    other = tmp_path / "other"
    if kind == "directory":
        lock.mkdir()
    else:
        lock.symlink_to(other)
        if kind == "link":
            other.write_text("mine")
    before = snapshot(tmp_path)
    assert installer.main() == 3
    assert before.items() <= snapshot(tmp_path).items()
    assert lock.is_symlink() == (kind != "directory")
    assert other.exists() == (kind == "link")
    assert not target.exists()


@pytest.mark.usefixtures("remote")
@pytest.mark.skipif(sys.platform == "win32", reason="replaces the Unix lock call")
def test_unsupported_lock_is_an_error_and_not_busy(
    target: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def flock(_descriptor: int, _operation: int) -> None:
        raise OSError(errno.ENOLCK, "no locks available")

    monkeypatch.setattr("fcntl.flock", flock)
    assert installer.main() == 1
    assert not target.exists()


@pytest.mark.parametrize("undone", [True, False])
def test_failed_switch_leaves_old_documents(
    remote: dict[str, bytes],
    target: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    undone: bool,
) -> None:
    assert installer.main() == 0
    work = tmp_path / ".agents/.mplplots-install"
    original = Path.rename

    def rename(path: Path, dest: Path) -> Path:
        if path == work / "new" or (path == work / "previous" and not undone):
            raise OSError("simulated failed install")
        return original(path, dest)

    monkeypatch.setattr(Path, "rename", rename)
    remote["SKILL.md"] += b"\nUpdated.\n"
    assert installer.main() == 1
    assert work.exists() != undone
    for name in installer.FILES:
        assert ((target if undone else work / "previous") / name).read_bytes() == DOCUMENTS[name]


@pytest.mark.usefixtures("remote", "target")
@pytest.mark.parametrize("client, base", [("codex", ".agents"), ("claude", ".claude")])
def test_one_client_is_installed_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, client: str, base: str
) -> None:
    monkeypatch.setattr(sys, "argv", ["install_skill.py", "--client", client])
    assert installer.main() == 0
    assert [path.name for path in tmp_path.iterdir()] == [base]
    for name in installer.FILES:
        assert (tmp_path / base / "skills/mplplots" / name).read_bytes() == DOCUMENTS[name]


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
    work = tmp_path / ".agents/.mplplots-install"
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


@pytest.mark.parametrize("component", [".agents", ".agents/skills"])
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
