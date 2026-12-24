"""Local-only regression test for shallow-to-empty-remote Git import."""
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import unittest
from prepare_z_checkout import create_root_snapshot

def git(cwd, *args, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)

class GitImportTests(unittest.TestCase):
    def test_shallow_rejection_and_root_fix(self):
        with TemporaryDirectory() as d:
            root = Path(d)
            src = root/"source"; src.mkdir()
            git(src, "init", "--initial-branch=main")
            (src/"LICENSE").write_text("fixture license\n")
            git(src, "add", ".")
            git(src, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-m", "license")
            (src/"code.txt").write_text("original\n")
            git(src, "add", ".")
            git(src, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                "commit", "-m", "source")
            local = root/"local"
            git(root, "clone", "--depth=1", src.as_uri(), str(local))
            base = git(local, "rev-parse", "HEAD").stdout.strip()
            remote = root/"remote.git"
            git(root, "init", "--bare", str(remote))
            git(remote, "config", "receive.shallowUpdate", "false")
            failure = git(local, "push", remote.as_uri(), "HEAD:refs/heads/main", check=False)
            self.assertNotEqual(failure.returncode, 0)
            self.assertIn("shallow update not allowed", failure.stderr)
            (local/"code.txt").write_text("fixed\n")
            snapshot = create_root_snapshot(local, base)
            git(local, "push", remote.as_uri(), "HEAD:refs/heads/main")
            self.assertEqual(git(remote,"rev-parse","refs/heads/main").stdout.strip(),snapshot)
            self.assertEqual(git(remote,"rev-list","--count","refs/heads/main").stdout.strip(),"1")
            self.assertEqual(git(remote,"show","refs/heads/main:LICENSE").stdout,"fixture license\n")
            self.assertEqual(git(remote,"show","refs/heads/main:code.txt").stdout,"fixed\n")

if __name__ == "__main__":
    unittest.main()
