#!/usr/bin/env python3
"""Pack hello at an existing package-scoped tag and report its catalog metadata."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
TAG = re.compile(r"hello/v((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?)")


def isolated_xdg(root):
    return {
        **os.environ,
        **{"XDG_" + kind + "_HOME": str(root / kind.lower()) for kind in ("CONFIG", "DATA", "CACHE", "STATE")},
        "KERN_BIN_DIR": str(root / "bin"),
    }


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-c", "core.hooksPath=/dev/null", "-C", repo, *args], text=True
    ).strip()


def package(repo, tag, dest, executable):
    match = TAG.fullmatch(tag)
    if not match:
        raise ValueError("expected hello/v followed by a published SemVer")
    version = match.group(1)
    commit = git(repo, "rev-parse", "--verify", "refs/tags/" + tag + "^{commit}")
    asset = f"hello-{version}-any-linux.tar.gz"
    output = dest.resolve() / asset
    with tempfile.TemporaryDirectory() as work:
        base = Path(work)
        tree = base / "tree"
        git(repo, "clone", "--quiet", "--no-hardlinks", "--no-checkout", "--", str(repo), str(tree))
        git(tree, "checkout", "--quiet", "--detach", commit)
        path = tree / "packages/hello"
        manifest = tomllib.loads((path / "package.toml").read_text())
        if manifest["package"]["name"] != "hello" or manifest["package"]["version"] != version:
            raise ValueError(f"{tag} disagrees with its package manifest")
        if manifest["compatibility"]["architectures"] != ["any"] or manifest["compatibility"]["os"] != ["linux"]:
            raise ValueError("the hello release archive requires an any-linux manifest")
        env = isolated_xdg(base)
        subprocess.run([executable, "--quiet", "dev", "validate", path], env=env, check=True)
        raw = subprocess.check_output([executable, "--json", "dev", "pack", path, "--output", output], env=env)
        packed = json.loads(raw)["result"]
    size = output.stat().st_size
    with output.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if packed["size"] != size or packed["sha256"] != digest:
        raise ValueError("packed file disagrees with Kern's report")
    return {"tag": tag, "commit": commit, "asset": asset, "size": size, "sha256": digest}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--kern", default="kern")
    args = parser.parse_args()
    try:
        metadata = package(ROOT, args.tag, args.output_dir, args.kern)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Cannot pack release: {error}\n")
    print(json.dumps(metadata))


if __name__ == "__main__":
    main()
