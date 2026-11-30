from pathlib import Path
import subprocess
import tomllib
import uuid

def read(path):
    return tomllib.loads(Path(path).read_text())

uuid.UUID(read("registry.toml")["registry"]["id"])
assert list(Path("index").glob("*.toml")) == [Path("index/hello.toml")]
index = read("index/hello.toml")
package = read(Path(index["package"]["path"]) / "package.toml")
assert package["package"]["name"] == index["package"]["name"] == "hello"
for release in index.get("releases", []):
    commit = subprocess.check_output(["git", "rev-parse", f"refs/tags/{release['tag']}^{{commit}}"], text=True).strip()
    assert commit == release["commit"]
    manifest = subprocess.check_output(["git", "show", f"{commit}:{release['path']}/package.toml"], text=True)
    assert tomllib.loads(manifest)["package"]["version"] == release["version"]
