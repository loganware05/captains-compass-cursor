"""Temporary login job for a separately reviewed Guide diagnostics build."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import time


PHASES = ("initial_coverage", "pre_capture", "post_capture", "final_coverage")
REASONS = ("metadata", "excluded_app", "other_overlay", "mixed_overlays",
           "cursor_ambiguous", "cursor_unavailable", "cursor_unmatched", "cursor_listed")


def report_failure(detail):
    # Only share known failure categories. Native errors may contain private data.
    if isinstance(detail, str):
        for phase in PHASES:
            for code in REASONS:
                if detail.endswith(f"Guide {phase} {code}"):
                    print("Refusal:", phase, code)
                    return
    for reason in ("Guide native_filter failed", "Guide native_capture failed",
                   "Guide frame_geometry failed", "Guide frame_validation failed",
                   "App exclusion coverage failed", "Guide display proof failed",
                   "Guide native exclusion failed", "Foreground changed during capture",
                   "HUD windows changed during capture"):
        if isinstance(detail, str) and reason in detail:
            print("Refusal:", reason)
            return
    print("Unclassified failure (detail withheld)")


def inspect(command, result):
    if command == "doctor":
        checks = {c["name"]: c for c in result["checks"]}
        names = ("OS consent (capture)", "OS consent (accessibility)", "Desktop")
    else:
        checks = {key: {"ok": value} for key, value in result.items()}
        names = ("captured", "hud_visible", "capture_excluded", "monitor_healthy")
    flags = {n: checks.get(n, {}).get("ok") is True for n in names}
    print(json.dumps(flags))
    if command == "doctor" and not flags["Desktop"]:
        report_failure(checks.get("Desktop", {}).get("detail"))
    return all(flags.values())


def main(binary, digest, command):
    if command not in ("doctor", "self-check") or binary.name not in ("DeskDiveGuide", "GuideProbe481"):
        raise SystemExit("Expected DeskDiveGuide and doctor or self-check")
    if binary.is_symlink() or hashlib.sha256(binary.read_bytes()).hexdigest() != digest:
        raise SystemExit("Candidate digest mismatch")
    domain = f"gui/{os.getuid()}"
    with tempfile.TemporaryDirectory(dir=binary.parent) as directory:
        root = Path(directory)
        label = "local.northstar.guide." + root.name
        job = root / "trial.plist"
        output = root / "result"
        job.write_bytes(plistlib.dumps({
            "Label": label,
            "ProgramArguments": [
                "/usr/bin/env", "-i", "HOME=" + str(root), "LANG=en_US.UTF-8",
                "PATH=/usr/bin:/bin:/usr/sbin:/sbin", "TMPDIR=" + str(root) + "/",
                "/usr/bin/sandbox-exec", "-p",
                '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))',
                str(binary), command, "--json",
            ],
            "WorkingDirectory": directory,
            "RunAtLoad": True,
            "StandardOutPath": str(output),
        }))
        subprocess.run(["/bin/launchctl", "bootstrap", domain, job], check=True)
        try:
            for _ in range(150):
                time.sleep(0.2)
                state = subprocess.check_output(
                    ["/bin/launchctl", "print", f"{domain}/{label}"], text=True
                )
                for line in state.splitlines():
                    key, _, code = line.strip().partition(" = ")
                    if key != "last exit code" or not code.isdecimal():
                        continue
                    if not output.exists() or not output.stat().st_size:
                        raise SystemExit("No diagnostic output, exit " + code)
                    report = json.loads(output.read_text())
                    if code != "0":
                        print("Diagnostic exit", code)
                        report_failure(report.get("detail"))
                    return int(code) or int(not inspect(command, report))
            raise SystemExit("Trial timed out")
        finally:
            subprocess.run(["/bin/launchctl", "bootout", f"{domain}/{label}"], check=True)


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).absolute(), *sys.argv[2:]))
