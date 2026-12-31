#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
lab=../../../../patches/deskdive/v0.5.2/window/compare/lab
base="$HOME/.local/share"
mkdir -p "$base"
out=$(mktemp -d "$base/.practice.XXXXXXXX")
trap 'rm -rf "$out"' EXIT
clang -Wall -Werror -c "$lab/Lab.c" -o "$out/Lab.o"
clang -Wall -Werror -c "$lab/../../Identity.c" -o "$out/Identity.o"
compile() {
  local src=$1 name=$2
  shift 2
  swiftc "$@" -parse-as-library -warnings-as-errors -target arm64-apple-macosx15.2 \
    -import-objc-header "$lab/Lab.h" Protocol.swift "$src.swift" "$out"/*.o \
    -framework Security -o "$out/$name"
}
sign_pair() {
  : > "$out/manifest"
  for role in Supervisor Editor; do
    codesign -f -s - --identifier "local.northstar.practice.$role" "$out/$role"
    codesign --verify --strict "$out/$role"
    digest=$(shasum -a 256 "$out/$role" | cut -d' ' -f1)
    pin=$(codesign -dvvv "$out/$role" 2>&1 | sed -n 's/^CDHash=//p')
    [[ ${#pin} == 40 ]]
    printf '%s %s %s\n' "$role" "$digest" "$pin" >> "$out/manifest"
  done
}
case "${1:-}" in
  test)
    compile Tests Tests
    compile ContractVectors ContractVectors
    "$out/ContractVectors" ../../../../examples/cooperative-guidance/practice-v1.json
    "$out/Tests"
    compile Supervisor Supervisor -DPRACTICE_TEST
    compile TestPeer Editor
    sign_pair
    python3 -I -B check.py "$out"
    rm "$out/Editor"
    compile Editor Editor
    sign_pair
    result=0
    "$out/Editor" || result=$?
    [[ "$result" == 4 ]]
    ;;
  install)
    dest="$base/northstar-practice-486"
    [[ ! -e "$dest" && ! -L "$dest" ]] || { echo "Practice destination already exists" >&2; exit 1; }
    compile Supervisor Supervisor
    compile Editor Editor
    sign_pair
    rm "$out"/*.o
    mv "$out" "$dest"
    trap - EXIT
    ;;
  *) exit 2 ;;
esac
