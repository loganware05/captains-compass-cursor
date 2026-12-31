#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
out="${1:?absolute private output directory}"
[[ "$out" = /* && -d "$out" ]]
[[ "$(cd "$out" && pwd -P)" == "$out" && "$(stat -f '%u:%Lp' "$out")" == "$(id -u):700" ]]
: "${CARGO_TARGET_DIR:?}"
obj="$(mktemp -d "$out/compareid.XXXXXX")/identity.o"
trap 'rm -f "$obj"; rmdir "$(dirname "$obj")"' EXIT
clang -Wall -Werror -c ../Identity.c -o "$obj"
sources=(Compare.swift Controls.swift Panel.swift)
name=CompareDiag483
if [[ "${2:-}" == test ]]; then
  sources+=(-DCOMPARE_TEST -DFIXTURE_TESTING ../Fixture.swift Tests.swift ControlTests.swift)
  name=CompareTests
else
  pins="${3:?path to fixture Pins.swift}"
  [[ -f "$pins" && ! -L "$pins" ]]
  sources+=("$pins")
fi
[[ ! -e "$out/$name" && ! -L "$out/$name" ]]
swiftc -parse-as-library -warnings-as-errors -target arm64-apple-macosx15.2 \
  -import-objc-header ../Bridge.h "${sources[@]}" "$obj" \
  "$CARGO_TARGET_DIR/debug/libdeskdive.a" -Xlinker -dead_strip \
  -framework SystemConfiguration -framework Security -framework Carbon -framework AVFoundation \
  -framework AudioToolbox -framework CoreAudio -framework VideoToolbox -framework Vision \
  -framework CoreMedia -framework CoreVideo -framework ApplicationServices -liconv -o "$out/$name"
codesign -f -s - --identifier "local.northstar.$name" "$out/$name"
codesign --verify --strict "$out/$name"
