import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("publish.sh").resolve()
LOCK = "v0.110.0 " + "a" * 40


class PublishTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.dist = self.root / "dist"
        self.dist.mkdir()
        (self.root / "libsignal.lock").write_text(LOCK + "\n")
        self.env = dict(os.environ, GITHUB_REF="refs/heads/main", GITHUB_SHA="b" * 40,
                        GITHUB_REPOSITORY="example/archive", CURRENT=LOCK, EXISTING="",
                        PATH=f"{self.root}:{os.environ['PATH']}")
        for name, body in {
            "gh": 'if [[ $1 == api ]]; then echo "$CURRENT"; else echo "$@"; fi',
            "git": '[[ $1 == ls-remote ]] && echo "$EXISTING"',
        }.items():
            script = self.root / name
            script.write_text("#!/usr/bin/env bash\n" + body + "\n")
            script.chmod(0o755)
        self.assets = ["libsignal-ffi.h"] + [
            f"libsignal_ffi-{p}.a" for p in ("darwin-arm64", "linux-amd64", "linux-arm64")
        ]
        for asset in self.assets:
            (self.dist / asset).write_bytes(b"fixture")
        digest = hashlib.sha256(b"fixture").hexdigest()
        (self.dist / "SHA256SUMS").write_text("".join(f"{digest}  {f}\n" for f in self.assets))

    def publish(self, **env):
        return subprocess.run([SCRIPT, "dist"], cwd=self.root, env={**self.env, **env},
                              capture_output=True, text=True)

    def test_exact_assets_and_revision(self):
        (self.dist / "unexpected").touch()
        result = self.publish()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.split()[:8],
                         ["release", "create", "v0.110.0", *self.assets, "SHA256SUMS"])
        self.assertIn("--target " + self.env["GITHUB_SHA"], result.stdout)
        self.assertNotIn("unexpected", result.stdout)

    def test_stale_or_existing_release(self):
        for result in (self.publish(CURRENT="different"), self.publish(EXISTING="tag")):
            self.assertEqual(result.returncode, 0)
            self.assertNotIn("release create", result.stdout)

    def test_reject_branch_and_corrupt_files(self):
        self.assertNotEqual(self.publish(GITHUB_REF="refs/heads/topic").returncode, 0)
        (self.dist / self.assets[1]).write_bytes(b"changed")
        result = self.publish()
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn("release create", result.stdout)
