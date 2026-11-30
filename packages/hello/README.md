# hello

Run `kern run official/hello -- World` to print a greeting. Use `--env` to see the package identity, revision and storage paths Kern passed to this process.

`--args` writes each argument followed by a NUL byte. An empty argument produces one NUL byte. With zero arguments the output is empty. `--stdin` copies bytes unchanged. `--exit-code 7` exits with status 7.
