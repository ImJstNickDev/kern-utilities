# Kern Utilities

This catalog publishes `hello`, a reference utility for authors of Kern packages. Its executable is a POSIX shell script. The manifest, entrypoint and license travel together under `packages/hello`.

```sh
kern repo add official https://github.com/ImJstNickDev/kern-utilities.git --auth public
kern install official/hello --branch main
kern run official/hello -- World
```

Kern compares the tree at `packages/hello` when checking the branch for updates. Editing this README leaves the package revision alone.

Each versioned release uses a package-scoped tag. The corresponding catalog entry records the commit after the tag exists. To run the utility's own tests, use `python3 -m unittest discover -s tests`.
