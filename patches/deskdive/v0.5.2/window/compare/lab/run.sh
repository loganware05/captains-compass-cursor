#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
: "${CARGO_TARGET_DIR:?set to the patched fixture cargo target}"
out=$(mktemp -d "$(pwd -P)/lab-build.XXXXXXXX")
trap 'rm -rf "$out"' EXIT
for src in ../Identity.c lab/Lab.c; do
  clang -Wall -Werror -c "$src" -o "$out/$(basename "$src").o"
done
swiftc -parse-as-library -warnings-as-errors -target arm64-apple-macosx15.2 \
  -DCOMPARE_TEST -DSYNTHETIC_LAB -DFIXTURE_TESTING -import-objc-header lab/Lab.h \
  ../Fixture.swift Compare.swift Controls.swift Tests.swift ControlTests.swift lab/*.swift \
  "$out"/*.o "$CARGO_TARGET_DIR/debug/libdeskdive.a" -Xlinker -dead_strip \
  -framework SystemConfiguration -framework Security -framework Carbon -framework AVFoundation \
  -framework AudioToolbox -framework CoreAudio -framework VideoToolbox -framework Vision \
  -framework CoreMedia -framework CoreVideo -framework ApplicationServices -liconv -o "$out/Lab"
cd "$out"
for role in Supervisor Worker; do
  cp Lab "$role"
  codesign -f -s - --identifier "local.northstar.lab.$role" "$role"
  codesign --verify --strict "$role"
  digest=$(shasum -a 256 "$role" | cut -d' ' -f1)
  pin=$(codesign -dvvv "$role" 2>&1 | sed -n 's/^CDHash=//p')
  [[ ${#pin} == 40 ]]
  printf '%s %s %s\n' "$role" "$digest" "$pin" >> manifest
done
chmod 600 manifest
run() { /usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))' "$@"; }
if [[ ${1:-} == native || ${1:-} == check ]]; then
  run ./Supervisor "$1"
elif [[ $# == 0 ]]; then
run ./Supervisor
# A worker without a verified parent must refuse before reading a command.
refusal() {
  local result=0
  run "$@" >/dev/null 2>&1 || result=$?
  [[ "$result" == 4 ]] || { echo "Expected identity refusal" >&2; exit 1; }
}
refusal ./Worker
cp manifest original
chmod 644 manifest
refusal ./Supervisor
chmod 600 manifest
awk '{$2="invalid"; print}' original > manifest
refusal ./Supervisor
cp original manifest
mv Worker pinned
ln -s pinned Worker
refusal ./Supervisor
rm Worker
mv pinned Worker
# Require a positive parent-loss signal and EOF on the inherited error pipe.
python3 - <<'PY'
import subprocess
p = subprocess.run(['/usr/bin/sandbox-exec', '-p',
    '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))',
    './Supervisor', 'parent-loss'], capture_output=True, timeout=6)
if p.returncode or p.stderr != b'Synthetic parent lost\n' or p.stdout:
    raise SystemExit("Supervisor-loss check failed")
PY
echo "Synthetic identity, tamper and parent-loss checks passed"
run ./Supervisor
else
  exit 2
fi
# Exact executable paths only. Never signal processes found by enumeration.
if /bin/ps -axo comm= | grep -Fx -e "$out/Worker" -e "$out/Supervisor" >/dev/null; then
  echo "Synthetic helper still running" >&2
  exit 1
fi
echo "Lab cleanup passed"
