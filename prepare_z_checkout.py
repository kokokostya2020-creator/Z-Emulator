#!/usr/bin/env python3
"""Prepare Z in a new local folder. Never pushes, signs in, or starts paid CI."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

BASE = "698f7f906016e2613a43e0aa9d906c17a8fca2bc"
UPSTREAM = "https://github.com/Provenance-Emu/Provenance.git"
HERE = Path(__file__).resolve().parent
PATCH = HERE / "Z-Emulator.patch"
ENV = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1", "GIT_TERMINAL_PROMPT": "0"}

def run(cwd: Path, *args: str, capture=False) -> str:
    p = subprocess.run(args, cwd=cwd, env=ENV, check=True, text=True,
                       stdout=subprocess.PIPE if capture else None)
    return p.stdout.strip() if capture else ""

def create_root_snapshot(dest: Path, expected_base: str) -> str:
    """Create the actual root snapshot; also exercised against a local bare Git remote."""
    if run(dest, "git", "rev-parse", "HEAD", capture=True) != expected_base:
        raise RuntimeError("Checkout changed before root snapshot")
    run(dest, "git", "add", "-A")
    run(dest, "git", "diff", "--cached", "--check")
    tree = run(dest, "git", "write-tree", capture=True)
    commit = run(dest, "git", "-c", "user.name=Z Emulator", "-c",
                 "user.email=z-emulator@users.noreply.invalid", "commit-tree", tree,
                 "-m", f"Z Emulator: private source snapshot from Provenance {expected_base}", capture=True)
    run(dest, "git", "update-ref", "HEAD", commit, expected_base)
    if run(dest, "git", "rev-list", "--count", "HEAD", capture=True) != "1":
        raise RuntimeError("Prepared branch is not an independent root snapshot")
    if run(dest, "git", "status", "--porcelain", capture=True):
        raise RuntimeError("Prepared snapshot has uncommitted changes")
    return commit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", type=Path, default=Path("Z-Emulator"))
    parser.add_argument("--dry-run", action="store_true", help="Show the plan without downloading or writing anything")
    args = parser.parse_args()
    dest = args.destination.expanduser().resolve()
    if dest.exists():
        parser.error(f"Destination already exists: {dest}. Choose a fresh folder; nothing has been overwritten.")
    if not dest.parent.is_dir():
        parser.error("Parent directory must exist.")
    if shutil.which("git") is None:
        parser.error("Install Git before running this script.")
    if not PATCH.is_file():
        parser.error("Z-Emulator.patch must be next to this script.")
    sha = hashlib.sha256(PATCH.read_bytes()).hexdigest()
    manifest = json.loads((HERE / "build-manifest.json").read_text(encoding="utf-8"))
    if manifest["base_commit"] != BASE or manifest["patch_sha256"] != sha:
        parser.error("Checkpoint hash mismatch. Re-extract the verified ZIP.")
    if args.dry_run:
        print(f"Would create {dest}\nFetch {BASE} from {UPSTREAM}\nApply verified patch {sha}\nDisable unrelated workflows\nRun source checks\nCreate a local root snapshot suitable for a new private GitHub repository\nNo network write or GitHub push.")
        return 0
    if shutil.disk_usage(dest.parent).free < 5 * 1024**3:
        parser.error("Less than 5 GiB is available. Free some space or choose another drive.")
    dest.mkdir()
    try:
        run(dest, "git", "init", "--initial-branch=z-iphone")
        # The patch is pinned byte-for-byte to LF upstream files. A Windows user's
        # global autocrlf setting must not silently change the checked-out source.
        run(dest, "git", "config", "core.autocrlf", "false")
        if os.name == "nt":
            run(dest, "git", "config", "core.longpaths", "true")
        run(dest, "git", "remote", "add", "upstream", UPSTREAM)
        run(dest, "git", "fetch", "--depth=1", "--no-tags", "upstream", BASE)
        actual = run(dest, "git", "rev-parse", "FETCH_HEAD", capture=True)
        if actual != BASE: raise RuntimeError(f"Unexpected upstream commit: {actual}")
        run(dest, "git", "checkout", "-B", "z-iphone", BASE)
        run(dest, "git", "apply", "--check", str(PATCH))
        run(dest, "git", "apply", str(PATCH))
        workflows = dest / ".github" / "workflows"
        disabled = dest / ".github" / "upstream-workflows-disabled"
        for workflow in workflows.iterdir():
            if workflow.name != "z-emulator-build.yml" and workflow.suffix.lower() in (".yml", ".yaml"):
                disabled.mkdir(exist_ok=True)
                if (disabled / workflow.name).exists():
                    raise RuntimeError(f"Workflow archive conflict: {workflow.name}")
                workflow.rename(disabled / workflow.name)
        active = sorted(p.name for p in workflows.iterdir() if p.suffix.lower() in (".yml",".yaml"))
        if active != ["z-emulator-build.yml"]:
            raise RuntimeError(f"Unexpected active workflows: {active}")
        run(dest, sys.executable, "Scripts/z-emulator/validate_source.py")
        run(dest, "git", "diff", "--check")
        # GitHub refuses a shallow history pushed into an empty repository. Keep the
        # full checked-out source tree and licenses, but make one local root commit
        # with the pinned source revision in its message. No remote is written.
        create_root_snapshot(dest, BASE)
        print("\nLocal Z source ready:", dest)
        print("No GitHub repository created, no push, no CI run. Local snapshot ready for the private remote.")
        return 0
    except (OSError, subprocess.CalledProcessError, RuntimeError) as err:
        print(f"Preparation stopped: {err}\nPartial local checkout preserved at {dest}; no push was attempted.", file=sys.stderr)
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
