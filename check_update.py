#!/usr/bin/env python3
"""Resolve a stable, strictly newer libsignal tag without writing to GitHub."""
import argparse
import json
import re
import subprocess
from pathlib import Path
from urllib.request import Request, urlopen

UPSTREAM = "https://github.com/signalapp/libsignal.git"
LATEST = "https://api.github.com/repos/signalapp/libsignal/releases/latest"


def version(tag):
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError(f"Unrecognized release tag {tag!r}")
    return tuple(map(int, tag[1:].split(".")))


def sha(value):
    if not re.fullmatch("[0-9a-f]{40}", value):
        raise ValueError("Expected a complete Git commit ID")
    return value


def resolve(tag):
    ref = f"refs/tags/{tag}"
    peeled = ref + "^{}"
    output = subprocess.check_output(
        ["git", "ls-remote", "--exit-code", "--tags", UPSTREAM, ref, peeled],
        text=True,
    )
    refs = {name: commit for commit, name in (line.split() for line in output.splitlines())}
    return sha(refs.get(peeled, refs[ref]))


def select(lock, release=None, lookup=resolve):
    current, commit = lock.split()
    version(current)
    sha(commit)
    if release is None:
        return current, commit, False
    if release["draft"] or release["prerelease"]:
        raise ValueError("Expected a stable upstream release")
    tag = release["tag_name"]
    if version(tag) < version(current):
        return current, commit, False
    candidate = sha(lookup(tag))
    if version(tag) == version(current):
        if candidate != commit or tag != current:
            raise ValueError("Pinned release changed upstream, inspect manually")
        return current, commit, False
    return tag, candidate, True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--locked", action="store_true", help="Build the existing lock")
    args = parser.parse_args()
    release = None
    if not args.locked:
        with urlopen(Request(LATEST, headers={"Accept": "application/vnd.github+json"}), timeout=30) as r:
            release = json.load(r)
    tag, commit, changed = select(Path("libsignal.lock").read_text(), release)
    print(f"tag={tag}")
    print(f"commit={commit}")
    print("changed=" + str(changed).lower())


if __name__ == "__main__":
    main()
