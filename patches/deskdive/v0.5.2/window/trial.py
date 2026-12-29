"""Run the pinned synthetic window pilot in a temporary GUI job."""
import hashlib
import json
import os
import plistlib
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def inspect(report, command):
    allowed = set(("usage permission unsupported policy identity handshake focus excluded selection "
                   "geometry stale capture pattern hud stopped timeout scenario ok").split())
    if report.get("source") != "window" or report.get("reason") not in allowed:
        raise SystemExit("Invalid report")
    fields = ("permission", "pattern", "monitor", "hud")
    if not all(type(report.get(key)) is bool for key in fields):
        raise SystemExit("Invalid flags")
    for key in ("requested", "accepted"):
        if type(report.get(key)) is not int or not 0 <= report[key] <= 2:
            raise SystemExit("Invalid count")
    print(json.dumps({k:report[k] for k in ("source","reason","requested","accepted",*fields)}))
    check = command == "self-check"
    return (report["reason"] == "ok" and report["permission"] and report["pattern"]
            and report["monitor"] and report["hud"] == check
            and report["requested"] == report["accepted"] == (2 if check else 1))


def run(binary, digest, command, mode="clean"):
    if binary.name != "WindowGuide481" or not binary.is_file() or binary.is_symlink() or hashlib.sha256(binary.read_bytes()).hexdigest() != digest:
        raise SystemExit("Invalid binary")
    if command not in ("doctor","self-check") or mode not in ("clean","sibling","child","overlap","foreign","denial","stop"):
        raise SystemExit("Invalid scenario")
    domain = f"gui/{os.getuid()}"
    with tempfile.TemporaryDirectory(dir=binary.parent) as temp:
        root = Path(temp)
        label = "local.northstar.window." + root.name
        job = root / "trial.plist"
        output = root / "result"
        job.write_bytes(plistlib.dumps({
            "Label": label,
            "ProgramArguments": [
                "/usr/bin/env", "-i", "HOME="+temp, "LANG=en_US.UTF-8",
                "PATH=/usr/bin:/bin:/usr/sbin:/sbin", "TMPDIR="+temp+"/",
                "GUIDE_FIXTURE="+mode, "/usr/bin/sandbox-exec", "-p",
                '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))',
                str(binary), command, "--json"],
            "WorkingDirectory": temp, "RunAtLoad": True, "StandardOutPath": str(output)
        }))
        subprocess.run(["/bin/launchctl","bootstrap",domain,job], check=True)
        opened = False
        try:
            for _ in range(150):
                time.sleep(0.2)
                if mode == "denial" and not opened and (root/"ready").exists():
                    subprocess.run(["/usr/bin/open","-b","com.apple.systempreferences"],check=True)
                    opened = True
                state = subprocess.check_output(["/bin/launchctl","print",domain+"/"+label], text=True)
                for line in state.splitlines():
                    key, _, code = line.strip().partition(" = ")
                    if key != "last exit code" or not code.isdecimal():
                        continue
                    if not output.exists() or not output.stat().st_size:
                        raise SystemExit("Missing report (exit "+code+")")
                    report = json.loads(output.read_text())
                    passed = inspect(report, command)
                    return int(code) or int(not passed)
            raise SystemExit("Timed out")
        finally:
            subprocess.run(["/bin/launchctl","bootout",domain+"/"+label],check=True)


if __name__ == "__main__":
    sys.exit(run(Path(sys.argv[1]).absolute(),*sys.argv[2:]))
