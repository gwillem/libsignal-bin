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

## Automated checks

The workflow checks the latest stable signalapp/libsignal release daily
at 06:17 UTC once installed on main. First push the matching signal-go
build and test targets to its main branch. In the libsignal-bin repository
enable **Settings → Actions → General → Allow GitHub Actions to create and
approve pull requests**. The workflow never approves or merges a PR.
It needs no personal access token or model API key.

- The scheduled job skips older and unchanged versions and releases with
  an existing proposal. It rejects unexpected tag formats and changed
  upstream commits for the pinned release.
- For a new tag, three read-only jobs build the pinned upstream commit,
  verify object formats and run the signal-go tests (including ffitrack
  ownership checks) and CLI build against
  the candidate artifacts. All jobs use the same signal-go main commit.
- A separate job with write access edits only libsignal.lock. It proposes
  a regular PR after all checks pass or a draft on failure. The PR links
  the build log and records both commits. Only a manual dispatch from
  main with publish enabled can create a release.
- For failures, inspect the first failed step. Retry infrastructure failures.
  For an API or ABI change, use signal-go's update-libsignal-bin skill to
  port the bindings and add regression tests. Once the Go changes are on
  main, rerun the update check. The new result is posted on the existing PR.
  Mark a draft ready only after reviewing the successful rerun.

Local dry runs use `python3 -m unittest -v` and `python3 check_update.py`.
The checker prints the resolved version, commit and update decision. It
does not edit the lock. To manually repeat the check on GitHub use
`gh workflow run build.yml --ref main -f check_updates=true`. Leave both
inputs off for a build of the current lock. A manual update check can
reopen the proposal process for a previously closed version.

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
