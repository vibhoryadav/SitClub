"""Read-only Git operations using object IDs and literal tree paths."""

import os
import re
import selectors
import shutil
import subprocess
import time
from dataclasses import dataclass

from django.conf import settings

from .storage import git_environment, repository_path

MAX_LISTING = 1024 * 1024
MAX_FILE = 256 * 1024
MAX_DIFF = 512 * 1024
HISTORY_PAGE_SIZE = 30
OBJECT_ID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", re.ASCII)


class MissingObject(Exception):
    pass


class BrowseLimit(Exception):
    pass


def git_read(repo, arguments, limit=MAX_LISTING):
    command = [
        shutil.which("git") or "git", "--no-replace-objects", "--literal-pathspecs",
        f"--git-dir={repository_path(repo.pk)}", *arguments,
    ]
    environment = git_environment() | {"GIT_NO_LAZY_FETCH": "1"}
    with subprocess.Popen(command, env=environment, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            deadline = time.monotonic() + settings.GIT_TIMEOUT
            output = bytearray()
            try:
                while True:
                    remaining = deadline - time.monotonic()
                    if remaining <= 0 or not selector.select(remaining):
                        raise BrowseLimit
                    chunk = os.read(process.stdout.fileno(), 65536)
                    if not chunk:
                        break
                    output.extend(chunk)
                    if len(output) > limit:
                        raise BrowseLimit
                if process.wait(timeout=max(0, deadline - time.monotonic())):
                    raise MissingObject
            except subprocess.TimeoutExpired as error:
                raise BrowseLimit from error
            finally:
                if process.poll() is None:
                    process.kill()
    return bytes(output)


def branches(repo):
    output = git_read(repo, ["for-each-ref", "--format=%(refname:strip=2)%00%(objectname)%00%(HEAD)",
                             "--sort=refname", "refs/heads/"])
    return {
        name: (oid.decode("ascii"), head == b"*")
        for row in output.splitlines()
        for raw_name, oid, head in [row.split(b"\0")]
        if (name := utf8_name(raw_name)) is not None and OBJECT_ID.fullmatch(oid.decode("ascii"))
    }


def utf8_name(value):
    try:
        return value.decode("utf-8")
    except UnicodeDecodeError:
        return None


def selected_branch(options, branch):
    if branch is not None:
        if len(branch) > 1024 or branch not in options:
            raise MissingObject
        return branch
    return next((name for name, (_, head) in options.items() if head), next(iter(options), None))


def validate_path(path):
    if len(path.encode("utf-8")) > 4096 or any(
        part in {"", ".", ".."} or "\x00" in part for part in path.split("/")
    ):
        raise MissingObject
    return path


@dataclass
class Entry:
    name: str
    path: str | None
    kind: str
    oid: str


def tree_entries(repo, oid, parent=""):
    if not OBJECT_ID.fullmatch(oid):
        raise MissingObject
    prefix = f"{parent}/" if parent else ""
    output = git_read(repo, ["ls-tree", "-z", oid, "--"])
    entries = parse_entries(output, prefix)
    return sorted(entries, key=lambda entry: (entry.kind != "tree", entry.name.casefold()))


def parse_entries(output, prefix=""):
    entries = []
    for row in output.split(b"\0"):
        if not row:
            continue
        metadata, raw_name = row.split(b"\t", 1)
        mode, kind, object_id = metadata.decode("ascii").split()
        if mode == "120000":
            kind = "symlink"
        name = utf8_name(raw_name)
        entries.append(Entry(
            name if name is not None else raw_name.decode("utf-8", "replace"),
            prefix + name if name is not None and kind in {"blob", "tree"} else None,
            kind, object_id,
        ))
    return entries


def find_entry(repo, oid, path):
    validate_path(path)
    if not OBJECT_ID.fullmatch(oid):
        raise MissingObject
    output = git_read(repo, ["ls-tree", "-z", oid, "--", path])
    for entry in parse_entries(output):
        if entry.path == path:
            entry.name = path.rsplit("/", 1)[-1]
            return entry
    raise MissingObject


def blob(repo, entry):
    if entry.kind != "blob" or not OBJECT_ID.fullmatch(entry.oid):
        raise MissingObject
    return git_read(repo, ["cat-file", "blob", entry.oid], MAX_FILE)


def plain_text(data):
    if b"\x00" in data:
        return None
    return utf8_name(data)


def commit_history(repo, oid, offset):
    output = git_read(repo, ["log", "--no-notes", "--no-show-signature", "--encoding=UTF-8",
                             "-z", "--format=%H%x00%an%x00%aI%x00%s", f"--skip={offset}",
                             f"--max-count={HISTORY_PAGE_SIZE + 1}", oid, "--"])
    fields = output.removesuffix(b"\0").split(b"\0")
    commits = []
    for index in range(0, len(fields) - 3, 4):
        commit_id, author, date, subject = (
            field.decode("utf-8", "replace") for field in fields[index:index + 4]
        )
        if OBJECT_ID.fullmatch(commit_id):
            commits.append({"oid": commit_id, "author": author, "date": date, "subject": subject})
    return commits


def commit_diff(repo, tip, oid):
    if not OBJECT_ID.fullmatch(oid):
        raise MissingObject
    # Require reachability from the chosen branch, including for Git objects
    # that may still exist after a branch was deleted or rewritten.
    git_read(repo, ["merge-base", "--is-ancestor", oid, tip], 0)
    parents = git_read(repo, ["rev-list", "--parents", "-n", "1", oid, "--"]).decode("ascii").split()
    if not parents or parents[0] != oid:
        raise MissingObject
    options = ["--no-ext-diff", "--no-textconv", "--no-renames", "--no-color", "--diff-algorithm=myers"]
    if len(parents) > 1:
        args = ["diff", *options, parents[1], oid, "--"]
    else:
        args = ["diff-tree", "--root", "--no-commit-id", "-r", "-p", *options, oid, "--"]
    try:
        return git_read(repo, args, MAX_DIFF).decode("utf-8", "replace")
    except BrowseLimit:
        return None
