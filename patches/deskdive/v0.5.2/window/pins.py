"""Build and pin two local synthetic bundles. Never reuse a previous grant."""
import hashlib
import plistlib
import re
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
source = Path(__file__).resolve().parent
pins = ["struct Pin { let name, bundle, digest, requirement: String }"]
for name, field in (("Synthetic481", "targetPin"), ("Foreign481", "foreignPin")):
    bundle = "local.northstar." + name
    app = root / (name + ".app")
    exe = app / "Contents/MacOS" / name
    exe.parent.mkdir(mode=0o700, parents=True, exist_ok=False)
    (app / "Contents/Info.plist").write_bytes(plistlib.dumps(dict(
        CFBundleIdentifier=bundle, CFBundleExecutable=name,
        CFBundleName=name, CFBundlePackageType="APPL", NSHighResolutionCapable=True,
        LSUIElement=field == "foreignPin")))
    subprocess.run(["swiftc", "-parse-as-library", str(source / "Fixture.swift"), "-o", exe], check=True)
    subprocess.run(["codesign", "-s", "-", "--force", "--identifier", bundle, app], check=True)
    subprocess.run(["codesign", "--verify", "--strict", app], check=True)
    info = subprocess.check_output(["codesign", "-dvvv", app], stderr=subprocess.STDOUT, text=True)
    cd = re.search(r"^CDHash=([0-9a-f]{40})$", info, re.MULTILINE)[1]
    digest = hashlib.sha256(exe.read_bytes()).hexdigest()
    pins.append(f'let {field} = Pin(name:"{name}",bundle:"{bundle}",digest:"{digest}",'
                f'requirement:#"identifier "{bundle}" and cdhash H"{cd}""#)')
(root / "Pins.swift").write_text("\n".join(pins) + "\n")
