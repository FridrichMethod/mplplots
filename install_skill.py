"""Install the personal mplplots skill from GitHub with Python 3.11+ and Git.

Run this file with Python -I -B. It needs no checkout or third-party packages.
Project copies are managed separately by `mplplots install-skill --project`.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

if sys.platform == "win32":
    import msvcrt

    LOCK_HELD = PermissionError
else:
    import fcntl

    LOCK_HELD = BlockingIOError

if sys.version_info < (3, 11):  # noqa: UP036 - This download bypasses the package metadata.
    sys.exit("mplplots: the skill installer needs Python 3.11 or newer")

REPOSITORY = "https://github.com/FridrichMethod/mplplots.git"
RAW = "https://raw.githubusercontent.com/FridrichMethod/mplplots"
FILES = ("SKILL.md", "references/style-guide.md")
RECEIPT = ".mplplots.json"
CLIENTS = {"codex": ".agents", "claude": ".claude"}
TIMEOUT = 60


class Conflict(Exception):
    """A destination needs the owner's attention."""


class Busy(Exception):
    """Another running installer holds the lock."""


def download() -> tuple[str, dict[str, bytes]]:
    """Read both documents from one immutable revision of main."""
    result = subprocess.run(
        ["git", "ls-remote", "--exit-code", REPOSITORY, "refs/heads/main"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        timeout=TIMEOUT,
        check=True,
    )
    commit, ref = result.stdout.decode("ascii").split()
    if ref != "refs/heads/main" or not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("unexpected Git response for main")
    documents = {}
    for name in FILES:
        url = f"{RAW}/{commit}/src/mplplots/data/skills/mplplots/{name}"
        with urlopen(url, timeout=TIMEOUT) as response:
            data = response.read()
        if not data.strip() or not data.endswith(b"\n"):
            raise ValueError(f"incomplete download of {name}")
        documents[name] = data
    skill = documents["SKILL.md"].decode("utf-8")
    if not skill.startswith("---\nname: mplplots\n") or FILES[1] not in skill:
        raise ValueError("unexpected skill document")
    if not documents[FILES[1]].decode("utf-8").startswith("# Style guide\n"):
        raise ValueError("unexpected style guide")
    return commit, documents


def _exists(path: Path, *, directory: bool = False) -> bool:
    """Check one path component without following links or Windows junctions."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    required = stat.S_ISDIR if directory else stat.S_ISREG
    if not required(info.st_mode) or (
        sys.platform == "win32" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise Conflict(f"unexpected file type or link at {path}")
    return True


def _check_layout(root: Path) -> None:
    """Refuse links and files that the installer does not create in a skill directory."""
    for folder, allowed in (
        (root, {"SKILL.md", "references", RECEIPT}),
        (root / "references", {"style-guide.md"}),
    ):
        if _exists(folder, directory=True) and any(p.name not in allowed for p in folder.iterdir()):
            raise Conflict(f"unexpected files in {folder}")
    for name in (*FILES, RECEIPT):
        _exists(root / name)


def _check_destination(root: Path, documents: dict[str, bytes]) -> bool:
    """Return whether the install is current, refusing local or unowned content."""
    if not _exists(root, directory=True):
        return False
    receipt = root / RECEIPT
    if not _exists(receipt):
        raise Conflict(f"unmanaged skill at {root}")
    try:
        state = json.loads(receipt.read_text(encoding="utf-8"))
        hashes = state["sha256"]
        if (
            set(state) != {"sha256", "commit"}
            or not re.fullmatch("[0-9a-f]{40}", state["commit"])
            or not isinstance(hashes, dict)
            or set(hashes) != set(FILES)
            or not all(re.fullmatch("[0-9a-f]{64}", value) for value in hashes.values())
        ):
            raise ValueError
    except (KeyError, TypeError, ValueError) as error:
        raise Conflict(f"invalid receipt at {receipt}") from error

    _check_layout(root)
    current = True
    for name in FILES:
        path = root / name
        if not _exists(path):
            current = False
            continue
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != hashes[name]:
            raise Conflict(f"local edits in {path}")
        if data != documents.get(name):
            current = False
    return current


@contextmanager
def _lock(path: Path) -> Iterator[None]:
    """Hold a lock that the operating system releases even if this process is killed.

    The file stays in place, because unlinking it would let two installers hold a lock.
    """
    _exists(path)
    # A lock on NFS needs a writable descriptor.
    flags = os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
    try:
        try:
            if sys.platform == "win32":
                msvcrt.locking(descriptor, msvcrt.LK_NBLCK, 1)
            else:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except LOCK_HELD as error:
            raise Busy(f"another installer is running and holds {path}") from error
        yield
    finally:
        os.close(descriptor)


def _remove_leftover(work: Path) -> None:
    """Remove the unfinished copy of a dead run while holding the lock."""
    previous = work / "previous"
    if os.path.lexists(previous):
        raise Conflict(
            f"an interrupted update left the previous skill at {previous}. "
            f"Move it back to {work.parent / 'skills' / 'mplplots'} if nothing is there"
        )
    if any(path.name != "new" for path in work.iterdir()):
        raise Conflict(f"unexpected files in {work}")
    _check_layout(work / "new")
    shutil.rmtree(work)


@contextmanager
def _workspace(home: Path, client: str) -> Iterator[Path]:
    """Reserve the installer directory outside the agent's search path."""
    if not home.is_absolute() or client not in CLIENTS:
        raise ValueError("expected an absolute home and a supported client")
    base = home / CLIENTS[client]
    skills = base / "skills"
    for parent in (base, skills):
        if not _exists(parent, directory=True):
            parent.mkdir(mode=0o700, exist_ok=True)
    work = base / ".mplplots-install"
    with _lock(base / ".mplplots-install.lock"):
        if _exists(work, directory=True):
            _remove_leftover(work)
        work.mkdir(mode=0o700)
        owned = work.lstat()
        try:
            yield work
        finally:
            if not _exists(base, directory=True) or not os.path.samestat(owned, work.lstat()):
                raise Conflict(f"installer directory changed at {work}")
            # Preserve the previous copy if a failed switch could not be undone.
            if not (work / "previous").exists():
                shutil.rmtree(work)


def _target(work: Path) -> Path:
    """Recheck the parents after downloading and before switching directories."""
    skills = work.parent / "skills"
    for path in (work.parent, work, skills):
        if not _exists(path, directory=True):
            raise Conflict(f"directory disappeared at {path}")
    return skills / "mplplots"


def _replace(work: Path, commit: str, documents: dict[str, bytes]) -> None:
    """Publish a complete directory and restore the previous copy on failure."""
    previous = work / "previous"
    staged = work / "new"
    (staged / "references").mkdir(parents=True)
    hashes = {}
    for name in FILES:
        data = documents[name]
        (staged / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    receipt = json.dumps({"commit": commit, "sha256": hashes}, sort_keys=True)
    (staged / RECEIPT).write_text(receipt + "\n", encoding="utf-8")
    target = _target(work)
    if _exists(target, directory=True):
        target.rename(previous)
    try:
        # A local edit or an unrelated directory may have appeared during staging.
        _check_destination(previous, documents)
        staged.rename(target)
    except BaseException:
        if previous.exists():
            previous.rename(target)
        raise
    if previous.exists():
        shutil.rmtree(previous)
    print(f"installed  {target} ({commit})")


def _old_codex_copy(home: Path) -> Path | None:
    """Return the copy in the deprecated Codex location, refusing local or unowned content."""
    old = home / ".codex" / "skills" / "mplplots"
    if not os.path.lexists(old):
        return None
    for base in CLIENTS.values():
        skills = home / base / "skills"
        # With one directory in both places, this is the current copy of that client.
        if skills.exists() and skills.samefile(old.parent):
            return None
    for path in (old.parent.parent, old.parent, old):
        _exists(path, directory=True)
    # An interrupted removal may leave an empty directory.
    if any(old.iterdir()):
        _check_destination(old, {})
    return old


def _remove_old_codex_copy(home: Path) -> None:
    """Remove the old copy, which Codex would list beside the new one."""
    old = _old_codex_copy(home)
    if old is None:
        return
    # The receipt is the last file to go, so that a rerun can finish an interrupted removal.
    for name in FILES:
        (old / name).unlink(missing_ok=True)
    if (old / "references").exists():
        (old / "references").rmdir()
    (old / RECEIPT).unlink(missing_ok=True)
    old.rmdir()
    print(f"removed    {old}")


def install(home: Path, clients: tuple[str, ...]) -> None:
    """Check all selected destinations before changing any installed skill."""
    if "codex" in clients:
        # Before the lock, because taking it creates ~/.agents.
        _old_codex_copy(home)
    with ExitStack() as stack:
        workspaces = [stack.enter_context(_workspace(home, client)) for client in clients]
        commit, documents = download()
        pending = []
        for work in workspaces:
            target = _target(work)
            if _check_destination(target, documents):
                print(f"unchanged  {target}")
            else:
                pending.append(work)
        for work in pending:
            _replace(work, commit, documents)
        if "codex" in clients:
            _remove_old_codex_copy(home)


def main() -> int:
    """Install the selected clients and return a dotfiles payload status."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client", choices=(*CLIENTS, "all"), default="all")
    args = parser.parse_args()
    try:
        install(Path.home(), tuple(CLIENTS) if args.client == "all" else (args.client,))
    except Busy as error:
        print(f"mplplots: {error}", file=sys.stderr)
        return 75
    except Conflict as error:
        print(
            f"mplplots: {error}. Review the existing files and move them aside to retry.",
            file=sys.stderr,
        )
        return 3
    except (OSError, HTTPException, ValueError, subprocess.SubprocessError) as error:
        print(f"mplplots: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
