"""Explicit macOS window diagnostics and isolated TextEdit exercise."""

import hashlib
import json
import os
from pathlib import Path
import platform
import plistlib
import re
import stat
import subprocess
import tempfile
import time

FIXTURE = "WindowGuide481"
GUIDE = "TextGuide483"
GUIDE_REFUSALS = frozenset(
    (
        "window_missing window_multiple window_hidden_extra window_auxiliary "
        "window_owner window_inactive window_title overlap_owner ax_windows "
        "ax_binding ax_children ax_sheet ax_document_saved ax_document_unknown "
        "ax_focus ax_role ax_length ax_not_empty ax_range frame_error frame_invalid "
        "frame_unready frame_time_invalid frame_before_request frame_future "
        "frame_timeout frame_attachments frame_status frame_incomplete frame_image "
        "frame_dimensions frame_format frame_lock frame_layout frame_address "
        "frame_start frame_stop binding_changed binding_identity "
        "confirmation_changed ax_bounds_unreadable ax_bounds_mismatch "
        "ax_owner_unreadable ax_owner_mismatch frame_stop_timeout "
        "frame_stop_error frame_unchanged post_multiple_layer_zero "
        "post_multiple_surfaces post_window_lost"
    ).split()
)
REASONS = frozenset(
    (
        "permission unsupported policy identity handshake focus excluded "
        "selection geometry stale capture pattern hud stopped timeout scenario stop_probe ok"
    ).split()
)
PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
SANDBOX = '(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'


def require(condition):
    if not condition:
        raise ValueError("invalid window workflow")


def unique(items):
    require(len(dict(items)) == len(items))
    return dict(items)


def read(path, limit=2048):
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    require(len(data) <= limit)
    return json.loads(data, object_pairs_hook=unique)


def private(path, directory=False):
    info = path.lstat()
    require(info.st_uid == os.getuid() and not info.st_mode & 0o077)
    require(
        stat.S_ISDIR(info.st_mode)
        if directory
        else stat.S_ISREG(info.st_mode) and info.st_nlink == 1
    )


def verify(root, name):
    require(root.resolve(strict=True) == root)
    for parent in root.parents:
        info = parent.stat()
        require(
            info.st_uid in (0, os.getuid())
            and not info.st_mode & 0o022
            or info.st_uid == 0
            and info.st_mode & stat.S_ISVTX
        )
    private(root.parent, directory=True)
    private(root, directory=True)
    manifest = root / "reviewed.json"
    private(manifest)
    pins = read(manifest)
    require(type(pins) is dict and set(pins) in ({FIXTURE}, {FIXTURE, GUIDE}))
    binary = root / name
    private(binary)
    initial = binary.stat()
    require(name in pins and os.access(binary, os.X_OK))
    with binary.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    require(digest.hexdigest() == pins[name])
    subprocess.run(
        [
            "/usr/bin/codesign",
            "--verify",
            "--strict",
            "-R",
            '=identifier "local.northstar.' + name + '"',
            binary,
        ],
        check=True,
        timeout=5,
        env={"PATH": PATH},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    final = binary.lstat()
    require((initial.st_ino, initial.st_ctime_ns) == (final.st_ino, final.st_ctime_ns))
    return binary


def result(reason, **values):
    return dict(version=1, ok=reason == "ok", reason=reason, **values)


def parse(data, code, action):
    guide = action == "guide"
    fields = {"source", "reason", "requested", "accepted"}
    flags = {"confirmed"} if guide else {"permission", "pattern", "monitor", "hud"}
    require(type(data) is dict and set(data) == fields | flags)
    require(
        data["source"] == "window"
        and type(data["reason"]) is str
        and (data["reason"] in REASONS or (guide and data["reason"] in GUIDE_REFUSALS))
    )
    require(all(type(data[key]) is bool for key in flags))
    n, m = data["requested"], data["accepted"]
    require(
        type(n) is int
        and type(m) is int
        and 0 <= m <= n <= (1 if action == "doctor" else 2)
    )
    passed = data["reason"] == "ok"
    require(code == (0 if passed else 4))
    if guide:
        # Sampling is sequential. A refusal can leave at most one unaccepted frame.
        require(n - m <= 1)
        require(data["confirmed"] == passed and (not passed or n == m == 2))
    elif passed:
        check = action == "self-check"
        require(
            n == m == (2 if check else 1)
            and data["hud"] == check
            and data["permission"]
            and data["pattern"]
            and data["monitor"]
        )
    return result(
        data["reason"],
        stage=action,
        requested=n,
        accepted=m,
        **{k: data[k] for k in flags},
    )


def _cleanup(ctl, service, job, registered):
    """Reconcile even a lost bootstrap reply. Only remove our private plist."""
    expected = os.fsencode(job)
    removals = 0
    # After a lost reply, allow a full launchctl timeout for registration.
    # Bound retries even when the service manager is unresponsive.
    seen = registered
    deadline = time.monotonic() + 4
    for attempt in range(14):
        if attempt:
            time.sleep(0.1 if seen else 0.4)
        try:
            state = ctl("print", service)
        except subprocess.CalledProcessError as exc:
            if exc.returncode != 113 and time.monotonic() >= deadline:
                return False
            # launchctl's service-not-found status. On ambiguous bootstrap,
            # give a possibly pending registration another chance to appear.
            if exc.returncode == 113 and (
                seen or time.monotonic() >= deadline or attempt >= 11
            ):
                return True
            continue
        except (OSError, subprocess.TimeoutExpired):
            if time.monotonic() >= deadline:
                return False
            continue
        paths = re.findall(rb"^[ \t]*path = (.+)$", state, re.M)
        if paths != [expected]:
            return False
        seen = True
        if removals >= 2:
            continue
        try:
            removals += 1
            ctl("bootout", service)
        except (OSError, subprocess.SubprocessError):
            # A lost bootout reply is also ambiguous. Recheck before retrying.
            pass
    return False


def _wait_for_report(ctl, service, output, action):
    deadline = time.monotonic() + (65 if action == "guide" else 30)
    while time.monotonic() < deadline:
        time.sleep(0.2)
        state = ctl("print", service)
        if re.search(rb"^\s*last terminating signal = ", state, re.M):
            return result("helper_signaled", stage=action)
        match = re.search(rb"^\s*last exit code = (\d+)$", state, re.M)
        if match:
            try:
                if not output.stat().st_size:
                    return result("missing_report", stage=action)
                report = read(output)
            except FileNotFoundError:
                return result("missing_report", stage=action)
            return parse(report, int(match[1]), action)
    return result("timeout", stage=action)


def launch(binary, action):
    # launchd gives the already-approved fixture its own TCC identity.
    domain = f"gui/{os.getuid()}"
    with tempfile.TemporaryDirectory(dir=binary.parent) as temp:
        root = Path(temp)
        output = root / "result"
        command = [
            "/usr/bin/sandbox-exec",
            "-p",
            SANDBOX,
            str(binary),
            action,
            "--json",
        ]
        env = dict(HOME=temp, PATH=PATH, LANG="en_US.UTF-8", TMPDIR=temp + "/")
        if action == "guide":
            env["NS_GUIDE_PARENT"] = str(os.getpid())
        else:
            env["GUIDE_FIXTURE"] = "clean"
        label = "local.northstar.window." + root.name
        job = root / "trial.plist"
        job.write_bytes(
            plistlib.dumps(
                dict(
                    Label=label,
                    WorkingDirectory=temp,
                    RunAtLoad=True,
                    StandardOutPath=str(output),
                    ProgramArguments=[
                        "/usr/bin/env",
                        "-i",
                        *(k + "=" + v for k, v in env.items()),
                        *command,
                    ],
                )
            )
        )

        def ctl(*args):
            return subprocess.run(
                ["/bin/launchctl", *args],
                env=env,
                check=True,
                timeout=4,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
            ).stdout

        service = domain + "/" + label
        registered = False
        try:
            ctl("bootstrap", domain, job)
            registered = True
            outcome = _wait_for_report(ctl, service, output, action)
        except subprocess.TimeoutExpired:
            outcome = result("timeout", stage=action)
        except (OSError, subprocess.SubprocessError):
            outcome = result(
                "monitor_failed" if registered else "launch_failed", stage=action
            )
        except (ValueError, RecursionError):
            outcome = result("verification_failed", stage=action)
        finally:
            cleared = _cleanup(ctl, service, job, registered)
        if not cleared:
            return result(
                "cleanup_failed", stage=action, session_reason=outcome["reason"]
            )
        return outcome


def run(action):
    require(action in ("status", "doctor", "self-check", "guide"))
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        return result("unsupported")
    import pwd

    account = pwd.getpwuid(os.getuid())
    root = Path(account.pw_dir) / ".local/share/northstar-deskdive-481/window-pilot"
    isolated = (
        account.pw_name == "nswindowtest"
        and os.getuid() == os.geteuid()
        and os.getgid() == os.getegid()
    )
    try:
        fixture = verify(root, FIXTURE)
        if action == "status":
            return result(
                "ok",
                fixture_verified=True,
                isolated_account=isolated,
                guide_present=(root / GUIDE).exists(),
                permission="unchecked",
            )
        if action == "guide":
            if not isolated:
                return result("isolation_required")
            verify(root, GUIDE)
            check = launch(fixture, "self-check")
            if not check["ok"]:
                return check
            return launch(verify(root, GUIDE), "guide")
        return launch(fixture, action)
    except FileNotFoundError:
        return result("not_installed")
    except subprocess.TimeoutExpired:
        return result("timeout")
    except (OSError, ValueError, RecursionError, subprocess.SubprocessError):
        return result("verification_failed")
