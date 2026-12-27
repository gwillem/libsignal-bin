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
at 06:17 UTC. The update job needs permission to open PRs. In the
libsignal-bin repository enable **Settings → Actions → General → Allow GitHub Actions to create and
approve pull requests**. The workflow never approves or merges a PR.
It needs no personal access token or model API key.

- The scheduled job skips older and unchanged versions and releases with
  an existing proposal. It rejects unexpected tag formats and changed
  upstream commits for the pinned release.
- For a new tag, three read-only jobs build the pinned upstream commit,
  verify object formats and run the signal-go tests (including ffitrack
  ownership checks) and CLI build against the candidate artifacts. All jobs use the same signal-go main commit.
- A separate job with write access edits only libsignal.lock. It proposes
  a regular PR after all checks pass or a draft on failure. The PR links
  the build log and records both commits. Review the results before merging.
  A change to libsignal.lock on main triggers publication.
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

## Automatic releases

Merging a lock change into main starts a fresh build of that revision.
The release job waits for all three platforms and the packaging checks.
It verifies the current main lock, the tag's availability and the checksums
for exactly three archives and one header. It publishes these files and
SHA256SUMS under the upstream version. A superseded lock or existing tag
skips publication. A failed build never publishes. Scheduled checks,
ordinary pushes that leave the lock unchanged and default manual builds
cannot publish a release.

After a release, update the signal-go submodule and Makefile together.
Run `make deps-download` and `make test TEST_FLAGS=-count=1` there. See the
[upgrade skill](https://github.com/gwillem/signal-go/blob/main/.agents/skills/update-libsignal-bin/SKILL.md)
for binding changes and verification.

## Manual builds and recovery

To inspect an unpublished version, run a build-only dispatch and download
its artifact into an empty directory. Match the run to the reviewed SHA.

```sh
gh workflow run build.yml --ref main
gh run list --workflow build.yml --event workflow_dispatch
gh run watch "$RUN_ID" --exit-status
gh run download "$RUN_ID" -n release -D dist
(cd dist && sha256sum -c SHA256SUMS)
```

For an approved first release or recovery after a failed build, check that
the tag is absent and the lock is still current. Run
`gh workflow run build.yml --ref main -f publish=true`. This repeats the
full build and release checks. Inspect an existing tag or draft manually
before attempting recovery. The workflow never overwrites a tag.
