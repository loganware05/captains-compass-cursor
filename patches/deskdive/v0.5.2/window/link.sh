#!/bin/bash
set -euo pipefail
umask 077
here="$(cd "$(dirname "$0")" && pwd)"
out="${1:?private output directory}"
name="${2:-WindowGuide481}"
main=Main
if [[ "$name" == WindowTests ]]; then main=Tests; fi
test ! -e "$out/$name"
clang -Wall -Werror -c "$here/Identity.c" -o "$out/Identity.o"
swiftc -parse-as-library -warnings-as-errors -target arm64-apple-macosx15.2 \
  -import-objc-header "$here/Bridge.h" "$here/Window.swift" "$here/$main.swift" "$out/Pins.swift" \
  "$out/Identity.o" "$CARGO_TARGET_DIR/debug/libdeskdive.a" -Xlinker -dead_strip \
  -framework SystemConfiguration -framework Security -framework Carbon -framework AVFoundation \
  -framework AudioToolbox -framework CoreAudio -framework VideoToolbox -framework Vision \
  -framework CoreMedia -framework CoreVideo -framework ApplicationServices -liconv -o "$out/$name"
codesign -f -s - --identifier "local.northstar.$name" "$out/$name"
codesign --verify --strict "$out/$name"
