#!/usr/bin/env bash
# Called only by the publishing job on main, after all consumer tests pass.
set -euo pipefail

dist=${1:?expected release artifact directory}
[[ "$GITHUB_REF" == refs/heads/main ]]
read -r tag commit < libsignal.lock
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ && "$commit" =~ ^[0-9a-f]{40}$ ]]

# Compare the current lock, allowing unrelated main commits during a long build.
current=$(gh api "repos/$GITHUB_REPOSITORY/contents/libsignal.lock?ref=main" \
  -H 'Accept: application/vnd.github.raw+json')
if [[ "$current" != "$tag $commit" ]]; then
  echo "The lock changed while building $tag. Skipping the superseded release."
  exit 0
fi
# Never attach binaries to an unrelated tag or overwrite a previous release.
existing=$(git ls-remote --refs origin "refs/tags/$tag")
if [[ -n "$existing" ]]; then
  echo "Tag $tag already exists. Skipping publication."
  exit 0
fi

assets=(libsignal-ffi.h libsignal_ffi-darwin-arm64.a libsignal_ffi-linux-amd64.a libsignal_ffi-linux-arm64.a)
cd "$dist"
# Require a matching digest for each expected file before uploading any of them.
sha256sum "${assets[@]}" | cmp - SHA256SUMS
gh release create "$tag" "${assets[@]}" SHA256SUMS --repo "$GITHUB_REPOSITORY" \
  --target "$GITHUB_SHA" --title "libsignal $tag" \
  --notes "Static FFI archives built from https://github.com/signalapp/libsignal/commit/$commit"
