"""Run the metadata probe in the logged-in GUI session with outbound IP blocked."""
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import time


def main():
    binary = Path(sys.argv[1]).resolve(strict=True)
    if binary.name != "FilterProbe":
        raise SystemExit("Expected FilterProbe")
    domain = f"gui/{os.getuid()}"
    with tempfile.TemporaryDirectory(dir=binary.parent) as directory:
        root = Path(directory)
        label = "local.northstar.probe." + root.name
        job = root / "probe.plist"
        output = root / "result"
        job.write_bytes(plistlib.dumps({
            "Label": label,
            "ProgramArguments": [
                "/usr/bin/sandbox-exec", "-p",
                '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))',
                str(binary),
            ],
            "RunAtLoad": True,
            "StandardOutPath": str(output),
        }))
        subprocess.run(["/bin/launchctl", "bootstrap", domain, job], check=True)
        try:
            for _ in range(100):
                time.sleep(0.15)
                state = subprocess.check_output(
                    ["/bin/launchctl", "print", f"{domain}/{label}"], text=True
                )
                for line in state.splitlines():
                    key, _, code = line.strip().partition(" = ")
                    if key == "last exit code" and code.isdecimal():
                        result = output.read_text().strip()
                        print(result)
                        return int(code) or int(result != "WindowServer IDs available for native exclusion: 2/2")
            raise SystemExit("Probe timeout")
        finally:
            subprocess.run(["/bin/launchctl", "bootout", f"{domain}/{label}"], check=True)


if __name__ == "__main__":
    sys.exit(main())
