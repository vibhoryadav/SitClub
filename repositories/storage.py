import fcntl
import os
import shutil
import subprocess
from contextlib import contextmanager

from django.conf import settings


@contextmanager
def storage_lock():
    settings.GIT_ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (settings.GIT_ROOT / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def repository_path(repository_id):
    return settings.GIT_ROOT / f"{repository_id.hex}.git"


def git_environment():
    return {
        "PATH": os.defpath + os.pathsep + os.path.dirname(shutil.which("git") or "/usr/bin/git"),
        "HOME": str(settings.GIT_ROOT),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_CONFIG_COUNT": "6",
        "GIT_CONFIG_KEY_0": "core.hooksPath", "GIT_CONFIG_VALUE_0": os.devnull,
        "GIT_CONFIG_KEY_1": "receive.fsckObjects", "GIT_CONFIG_VALUE_1": "true",
        "GIT_CONFIG_KEY_2": "receive.maxInputSize", "GIT_CONFIG_VALUE_2": str(settings.GIT_MAX_PUSH),
        "GIT_CONFIG_KEY_3": "gc.auto", "GIT_CONFIG_VALUE_3": "0",
        "GIT_CONFIG_KEY_4": "receive.autogc", "GIT_CONFIG_VALUE_4": "false",
        "GIT_CONFIG_KEY_5": "transfer.hideRefs", "GIT_CONFIG_VALUE_5": "refs/replace",
    }


def initialize_repository(repository_id):
    subprocess.run(
        [shutil.which("git") or "git", "init", "--bare", "--template=",
         "--initial-branch=main", "--", str(repository_path(repository_id))],
        env=git_environment(), capture_output=True, check=True, timeout=settings.GIT_TIMEOUT,
    )


def remove_repository(repository_id):
    path = repository_path(repository_id)
    if path.exists():
        shutil.rmtree(path)


def disk_usage(directory):
    return sum(file.stat().st_size for file in directory.rglob("*") if file.is_file())
