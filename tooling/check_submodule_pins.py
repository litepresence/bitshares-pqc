#!/usr/bin/env python3
"""BTS-PQ-1 Task 0.3: Check that all git submodule pins are reachable from a published ref.

Scans the current repository and, when run from the workspace root, every
nested git repository under repos/ that contains a .gitmodules file. Exits 0
when every submodule pin is reachable from a remote branch/tag (or fetchable
from the submodule URL). Exits 1 when any pin is unpublished or no submodule
is found (so the check cannot pass vacuously).

Usage:
    python3 tooling/check_submodule_pins.py [--check] [--repo-root PATH]

Exit codes:
    0 - all pins reachable from published refs
    1 - at least one pin is unpublished, or no submodules found
"""

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

WORKSPACE_ROOT = Path(__file__).resolve().parent.parent


def run(cmd, cwd=None, capture=True, timeout=60):
    """Run a command and return (returncode, stdout, stderr)."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            shell=False,
            capture_output=capture,
            text=True,
            timeout=timeout,
        )
        return result.returncode, result.stdout.strip(), result.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", f"timeout after {timeout}s"


def get_submodules(repo_root):
    """Parse .gitmodules and return list of dicts with name, path, url."""
    gitmodules = os.path.join(repo_root, ".gitmodules")
    if not os.path.exists(gitmodules):
        return []

    submodules = []
    current = {}
    with open(gitmodules, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith("[submodule"):
                if current:
                    submodules.append(current)
                current = {}
                name = line.split('"')[1] if '"' in line else ""
                current["name"] = name
            elif line.startswith("path =") and current:
                current["path"] = line.split("=", 1)[1].strip()
            elif line.startswith("url =") and current:
                current["url"] = line.split("=", 1)[1].strip()

    if current:
        submodules.append(current)

    return submodules


def pin_reachable_locally(submodule_dir, pin_sha):
    """True if pin_sha is contained in a remote-tracking branch or tag."""
    if not os.path.isdir(os.path.join(submodule_dir, ".git")) and not os.path.isfile(
        os.path.join(submodule_dir, ".git")
    ):
        return False
    for ref_prefix in ("refs/remotes", "refs/tags"):
        rc, refs, _ = run(
            ["git", "for-each-ref", "--format=%(refname)", ref_prefix],
            cwd=submodule_dir,
        )
        if rc != 0:
            continue
        for ref in refs.splitlines():
            if not ref or ref.endswith("/HEAD"):
                continue
            rc2, _, _ = run(
                ["git", "merge-base", "--is-ancestor", pin_sha, ref],
                cwd=submodule_dir,
            )
            if rc2 == 0:
                return True
    return False


def pin_reachable_remote(url, pin_sha):
    """Ask the remote whether pin_sha is fetchable/reachable from a published ref."""
    if not url:
        return False
    with tempfile.TemporaryDirectory(prefix="submodule-pin-") as tmp:
        run(["git", "init", "-q", "."], cwd=tmp)
        # GitHub supports fetching a reachable commit SHA directly; if the SHA
        # is not reachable from any advertised ref the server rejects it.
        rc, _, _ = run(
            ["git", "fetch", "--quiet", "--depth=1", url, pin_sha],
            cwd=tmp,
            timeout=45,
        )
        if rc == 0:
            return True
        # Some servers reject SHA wants but advertise branch/tag tips. A tip
        # equal to pin_sha still proves publication.
        rc, out, _ = run(["git", "ls-remote", "--heads", "--tags", url], timeout=30)
        if rc == 0:
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 2 and parts[0] == pin_sha:
                    return True
    return False


def is_published(repo_root, submodule_path, submodule_url, pin_sha):
    """Check if pin_sha is published via a remote-tracking ref or the remote."""
    submodule_dir = os.path.join(repo_root, submodule_path)
    if pin_reachable_locally(submodule_dir, pin_sha):
        return True
    return pin_reachable_remote(submodule_url, pin_sha)


def discover_repos(explicit_root=None):
    """Return repository roots that contain .gitmodules."""
    roots = []
    if explicit_root:
        return [str(Path(explicit_root).resolve())]

    cwd = Path.cwd().resolve()
    # Prefer the repository containing the current working directory when it
    # has submodules.
    rc, top, _ = run(["git", "rev-parse", "--show-toplevel"], cwd=str(cwd))
    if rc == 0:
        top_path = Path(top.strip()).resolve()
        if (top_path / ".gitmodules").exists():
            roots.append(str(top_path))

    # Also scan the three project repos under the workspace root.
    for name in ("bitshares-core", "bitshares-js", "python-bitshares"):
        child = WORKSPACE_ROOT / "repos" / name
        if child.is_dir() and (child / ".gitmodules").exists():
            if str(child.resolve()) not in roots:
                roots.append(str(child.resolve()))
    if not roots and (WORKSPACE_ROOT / ".gitmodules").exists():
        roots.append(str(WORKSPACE_ROOT))
    return roots


def main():
    parser = argparse.ArgumentParser(description="Check submodule pins are published")
    parser.add_argument("--check", action="store_true", help="run the check (default)")
    parser.add_argument("--repo-root", default=None, help="explicit repository root")
    args = parser.parse_args()

    repo_roots = discover_repos(args.repo_root)
    if not repo_roots:
        print("ERROR: no git repository with .gitmodules found.", file=sys.stderr)
        return 1

    total_submodules = 0
    all_published = True
    for repo_root in repo_roots:
        submodules = get_submodules(repo_root)
        if not submodules:
            continue
        print(f"Repository: {repo_root}")
        for sub in submodules:
            total_submodules += 1
            name = sub.get("name", "unknown")
            path = sub.get("path", "")
            url = sub.get("url", "")

            rc, stdout, _ = run(
                ["git", "ls-files", "--stage", path], cwd=repo_root
            )
            if rc != 0 or not stdout.strip():
                print(f"  {name}: NO PIN - gitlink not staged")
                all_published = False
                continue

            parts = stdout.strip().split()
            if len(parts) < 3:
                print(f"  {name}: ERROR - unexpected ls-files output: {stdout.strip()}")
                all_published = False
                continue

            pin_sha = parts[1]
            if is_published(repo_root, path, url, pin_sha):
                print(f"  {name}: {pin_sha[:10]} reachable from published ref")
            else:
                print(f"  {name}: {pin_sha[:10]} UNPUBLISHED ({url})")
                all_published = False

    if total_submodules == 0:
        print("ERROR: no submodules found in scanned repositories.", file=sys.stderr)
        return 1

    if not all_published:
        print("\nOne or more submodule pins are not reachable from published refs.")
        print("Publish them before merging, or record the blocker in FIXME.md.")
        return 1

    print(f"\nAll {total_submodules} submodule pin(s) reachable from published refs.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
