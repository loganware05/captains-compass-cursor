"""Local signed process tests with no UI."""
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1])
for mode in ("done", "version", "stop", "cancel", "changed", "stale", "malformed", "repeat", "extra"):
    (root / "case").write_text(mode)
    result = subprocess.run([root / "Supervisor"], capture_output=True, timeout=6)
    expected = {"done": b"done\n", "stop": b"cancelled\n", "cancel": b"cancelled\n"}
    if (result.returncode, result.stdout) != (
        0 if mode in expected else 4, expected.get(mode, b"")
    ) or b"sentinel-private" in result.stderr:
        sys.exit("Unexpected practice protocol outcome for " + mode)
print("Signed progress protocol passed")

(root / "case").write_text("hang")
hung = subprocess.run([root / "Supervisor"], capture_output=True, timeout=6)
if hung.returncode or hung.stdout != b"timeout\n" or hung.stderr != b"waiting\n":
    sys.exit("Stuck editor was not contained")

(root / "case").write_text("orphan")
with subprocess.Popen([root / "Supervisor"], stdout=subprocess.PIPE, stderr=subprocess.PIPE) as parent:
    if parent.stderr.readline() != b"waiting\n":
        sys.exit("Peer did not start")
    parent.kill()
    # The worker inherits stderr. EOF requires the worker to release it too.
    if parent.communicate(timeout=3) != (b"", b""):
        sys.exit("Unexpected result on parent loss")

manifest = root / "manifest"
original = manifest.read_text()
manifest.write_text(original.replace("Editor ", "Editor 0"))
refused = subprocess.run([root / "Supervisor"], capture_output=True, timeout=5)
if refused.returncode != 4 or refused.stdout:
    sys.exit("Altered digest accepted")
manifest.write_text(original)
print("Timeout, parent-loss and manifest refusal passed")
