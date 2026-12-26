# libsignal-bin

Static [libsignal](https://github.com/signalapp/libsignal) FFI archives for
[signal-go](https://github.com/gwillem/signal-go). The two fields in
`libsignal.lock` identify the upstream tag and its resolved commit.

Each new release contains the upstream C header `libsignal-ffi.h`,
`libsignal_ffi-darwin-arm64.a` (macOS 14+), `libsignal_ffi-linux-amd64.a`
(musl), `libsignal_ffi-linux-arm64.a` (GNU/Linux, glibc), and `SHA256SUMS`. Consumers can use `make deps-download` in signal-go.

The build checks every archive member with llvm-readobj. To repeat a check
locally, run `./verify-archive.sh linux-arm64 dist/libsignal_ffi-linux-arm64.a`.
Set LLVM_READOBJ if your distribution uses a versioned executable.

## Release procedure

1. Update the lock file and test the same source revision with signal-go.
   See the signal-go repository skill `update-libsignal-bin`.
2. Push the reviewed commit to main. Run the workflow without publishing.
   Inspect the new run ID and download its packaged artifact into an empty directory.

   ```sh
   gh workflow run build.yml --ref main
   gh run list --workflow build.yml --event workflow_dispatch
   gh run watch "$RUN_ID" --exit-status
   gh run download "$RUN_ID" -n release -D dist
   (cd dist && sha256sum -c SHA256SUMS)
   ```

3. After testing the artifacts and confirming authorization to publish, verify
   that main still points to the tested commit and that the release is absent.
   Run `gh workflow run build.yml --ref main -f publish=true`. Watch that run
   by ID. Verify all five assets with `gh release view "$(cut -d' ' -f1 libsignal.lock)"`.
   The workflow creates a new release and will fail on an existing release.
4. Verify the published download and tests in signal-go before distributing it.
