"""Validate indexed archive bytes and exercise release and branch tracking with a supplied Kern."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from package_release import git, isolated_xdg, package

PUBLIC_REPO = "ImJstNickDev/kern-utilities"
PUBLIC_URL = "https://github.com/" + PUBLIC_REPO + ".git"


def verify_assets(executable, releases, work, published):
    for release in releases:
        for artifact in release.get("artifacts", []):
            if artifact["provider"] != "github-release" or artifact["platform"] != "any-linux":
                raise ValueError("unexpected hello artifact provider or platform")
            with tempfile.TemporaryDirectory(dir=work) as tmp:
                target = Path(tmp)
                report = package(ROOT, release["tag"], target, executable)
                for field in ("asset", "size", "sha256"):
                    if artifact[field] != report[field]:
                        raise ValueError(f"{release['tag']} catalog disagrees with packed {field}")
                if report["commit"] != release["commit"]:
                    raise ValueError(f"{release['tag']} catalog commit differs from the packed tag")
                if published:
                    downloaded = target / "download"
                    downloaded.mkdir()
                    subprocess.run(["gh", "release", "download", release["tag"], "--repo", PUBLIC_REPO,
                                    "--pattern", report["asset"], "--dir", downloaded], check=True)
                    file = downloaded / report["asset"]
                    with file.open("rb") as stream:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()
                    if digest != report["sha256"] or file.stat().st_size != report["size"]:
                        raise ValueError(f"{release['tag']} published bytes disagree with catalog")


def verify_tracking(executable, work, published):
    env = isolated_xdg(work / "profile")

    def kern(*args):
        return subprocess.check_output([executable, *args], env=env)

    def change(*args):
        return json.loads(kern("--json", *args, "--yes"))["result"]["result"]

    kern("dev", "repo", "validate", ROOT)
    head = git(ROOT, "rev-parse", "HEAD")
    git_dir = work / "catalog.git"
    git(ROOT, "clone", "--quiet", "--bare", "--no-hardlinks", "--", str(ROOT), str(git_dir))
    git(git_dir, "fetch", "--quiet", "--no-tags", str(ROOT), head)
    git(git_dir, "update-ref", "refs/heads/main", head)
    for candidate in git(ROOT, "log", "--first-parent", "--reverse", "--format=%H", "HEAD", "--", "index/hello.toml").splitlines():
        index = tomllib.loads(git(ROOT, "show", f"{candidate}:index/hello.toml"))
        if [r["version"] for r in index.get("releases", [])] == ["1.0.0"]:
            break
    else:
        raise ValueError("could not find the initial 1.0.0-only catalog")
    git(git_dir, "update-ref", "refs/heads/ci-catalog", candidate)
    change("repo", "add", "fixture", git_dir, "--auth", "local", "--catalog-branch", "ci-catalog", "--trust")
    installed = change("install", "fixture/hello", "--release")
    if installed["version"] != "1.0.0" or kern("hello", "--version") != b"1.0.0\n":
        raise ValueError("initial release was not installed")
    git(git_dir, "update-ref", "refs/heads/ci-catalog", head)
    updated = change("update", "fixture/hello")
    if updated["version"] == installed["version"] or kern("hello", "--version").decode().strip() != updated["version"]:
        raise ValueError("rolling release failed to advance")
    tracked = change("track", "fixture/hello", "--branch", "main")
    if tracked["tracking"]["kind"] != "branch" or tracked["commit"] != head:
        raise ValueError("branch installation did not activate checkout HEAD")
    if kern("run", "fixture/hello", "--", "World") != b"Hello, World!\n":
        raise ValueError("local branch runtime failed")
    if published:
        # The same registry UUID remains bound to its URL. Use a fresh profile for the real origin.
        env = isolated_xdg(work / "public-profile")
        change("repo", "add", "official", PUBLIC_URL, "--auth", "public", "--trust")
        branch = change("install", "official/hello", "--branch", "main")
        change("update", "official/hello")
        if branch["tracking"]["ref"] != "main" or kern("hello", "World") != b"Hello, World!\n":
            raise ValueError("public branch runtime failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kern", default="kern")
    parser.add_argument("--published", action="store_true", help="also verify public GitHub archives and branch")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        index = tomllib.loads((ROOT / "index/hello.toml").read_text())
        verify_assets(args.kern, index["releases"], work, args.published)
        verify_tracking(args.kern, work, args.published)
    print("Verified archive digests and sizes, rolling release update, branch selection and runtime.")


if __name__ == "__main__":
    main()
