"""Canonical NorthStar policy and its DeskDive v1 configuration projection."""

import hashlib
import json
import re

MODES = {"guide": "guide", "plan": "dry_run", "run": "step_confirm"}
BLOCKED = (
    "com.1password.1password",
    "com.bitwarden.desktop",
    "org.keepassxc.keepassxc",
    "com.apple.keychainaccess",
    "com.apple.Passwords",
    "com.apple.systempreferences",
)
ROUTING = dict(
    speech="disabled", brain="disabled", decide="local", motor="direct", verify="os"
)


def build_policy(
    *, task_kind="guide", review_policy="standard", only_apps=None, strict=False
):
    if (
        task_kind not in MODES
        or review_policy != "standard"
        or type(strict) is not bool
    ):
        raise ValueError("invalid task or review policy")
    apps = [] if only_apps is None else only_apps
    if not isinstance(apps, (list, tuple)):
        raise ValueError("expected a list of bundle IDs")
    for app in apps:
        if (
            not isinstance(app, str)
            or len(app) > 255
            or not re.fullmatch(r"[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", app)
            or app.lower() in {name.lower() for name in BLOCKED}
        ):
            raise ValueError("invalid or protected bundle ID")
    if strict and task_kind == "run" and not apps:
        raise ValueError("strict run requires an explicit app allowlist")
    policy = dict(
        task_kind=task_kind,
        review_policy=review_policy,
        **ROUTING,
        max_session_micro_usd=0,
        protect_password_managers=True,
        only_apps=sorted(set(apps)),
        blocked_apps=list(BLOCKED),
        excluded_apps=list(BLOCKED),
    )
    policy["policy_hash"] = hashlib.sha256(_render(policy, False).encode()).hexdigest()
    return policy


def _render(policy, native):
    kind = policy["task_kind"]
    lines = ["version = 1"]
    if not native:
        lines.append(f'task_kind = "{kind}"')
    lines.extend(["", "[routing]"])
    lines.extend(f'{key} = "{value}"' for key, value in ROUTING.items())
    lines.extend(
        ["", "[control]", 'review_policy = "standard"', "max_session_micro_usd = 0"]
    )
    if native:
        lines.extend(
            [
                f'execution_mode = "{MODES[kind]}"',
                "",
                "[policy]",
                'denied_actions = ["open_url"]',
            ]
        )
        allow, deny = "allowed_apps", "denied_apps"
    else:
        lines.extend(["", "[boundaries]", "protect_password_managers = true"])
        allow, deny = "only_apps", "blocked_apps"
    lines.extend(
        [
            f'{allow} = {json.dumps(policy["only_apps"])}',
            f"{deny} = {json.dumps(BLOCKED)}",
            "",
            "[privacy]",
            f"excluded_apps = {json.dumps(BLOCKED)}",
            "",
        ]
    )
    return "\n".join(lines)


def render_policy_toml(policy, *, native=False):
    canonical = build_policy(
        task_kind=policy.get("task_kind"), only_apps=policy.get("only_apps")
    )
    if policy != canonical:
        raise ValueError("modified policy")
    return _render(canonical, native)
