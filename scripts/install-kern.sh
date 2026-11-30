#!/usr/bin/env bash
# Install the published Linux x86_64 manager into this workflow job.
set -euo pipefail
release=v0.1.0
sha=9ddb98103062a937413d52b4bf9c0caaa8cd868f5d562265a9baec06d0928008
repo=ImJstNickDev/kern-core
archive="kern-${release}-linux-x86_64.tar.gz"
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
gh release download "$release" --repo "$repo" --pattern "$archive" --pattern SHA256SUMS --dir "$work"
(
    cd "$work"
    awk -v file="$archive" -v sha="$sha" '$2 == file && $1 == sha {print; n++} END {if (n != 1) exit 1}' SHA256SUMS > expected
    sha256sum --check --strict expected
)
destination="${RUNNER_TEMP:?}/kern-${release}"
mkdir -p "$destination"
tar -xOzf "$work/$archive" kern > "$work/kern"
install -m755 "$work/kern" "$destination/kern"
test "$("$destination/kern" --version)" = "kern ${release#v}"
printf '%s\n' "$destination" >> "${GITHUB_PATH:?}"
