#!/usr/bin/env bash
# Check every member. A cross build can contain host objects from CMake.
set -euo pipefail

platform=${1:?expected platform}
archive=${2:?expected archive}
case "$platform" in
  darwin-arm64) format="Mach-O arm64" ;;
  linux-amd64) format="elf64-x86-64" ;;
  linux-arm64) format="elf64-littleaarch64" ;;
  *) echo "Unsupported platform $platform" >&2; exit 1 ;;
esac
"${LLVM_READOBJ:-llvm-readobj}" --file-headers "$archive" |
  awk -v expected="$format" '
    /^File: / {file=$0; files++}
    /^Format: / {
      count++
      if ($0 != "Format: " expected) {
        print file, $0, "expected", expected > "/dev/stderr"
        bad=1
      }
    }
    END {
      if (!files || files != count || bad) exit 1
      print count, "objects checked for", expected
    }
  '
