# Kern Utilities

This catalog publishes `hello`, a reference utility for authors of Kern packages. Its executable is a POSIX shell script. The manifest, entrypoint and license travel together under `packages/hello`.

```sh
kern repo add official https://github.com/ImJstNickDev/kern-utilities.git --auth public
kern install official/hello --branch main
kern run official/hello -- World
```

Kern compares the tree at `packages/hello` when checking the branch for updates. Editing this README leaves the package revision alone.

Each versioned release uses a package-scoped tag. The corresponding catalog entry records the commit after the tag exists. To run the utility's own tests, use `python3 -m unittest discover -s tests`.

## Verify a change

The check workflow downloads Kern v0.1.0 from its official Linux x86_64 release and checks the archive against the published checksum and the digest pinned in this repository. Run the same package checks locally with Python 3.11 or newer, Git, and an explicitly supplied Kern executable.

```sh
KERN_TEST_BIN="$(command -v kern)" python3 -m unittest discover -s tests
python3 tests/catalog.py
python3 tests/integration.py --kern "$(command -v kern)"
```

The integration test rebuilds each indexed archive from its tagged commit and compares its SHA-256 and size to the catalog. It installs 1.0.0 from the historical catalog, advances through a rolling update and switches to the current checkout's main branch. Add `--published` to check the public Git branch and download the published assets with GitHub CLI. The lifecycle checks use temporary XDG profiles.

## Publish an archive

1. Commit the package and create its package-scoped Git tag. The tag version must match `packages/hello/package.toml`.
2. Push the tag. Run **Publish hello** from the `main` workflow and enter the existing tag, such as `hello/v1.2.0`. The workflow uses Kern v0.1.0 to pack the exact tagged commit. An existing release causes the workflow to stop.
3. Use the commit, asset name, SHA-256 and byte count from the workflow summary to add the release to `index/hello.toml` in a separate change. The check workflow verifies that the published bytes agree with the catalog.
