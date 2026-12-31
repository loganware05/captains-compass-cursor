"""python3 -m orchestrator.integrations.deskdive.cli"""

import argparse
import json
import sys

from .manifest import DEFAULT_TARGET, verify_artifact_sha256
from .policy import MODES, build_policy, render_policy_toml
from .preflight import HOSTS, generate_mcp_config, run_preflight


class _Parser(argparse.ArgumentParser):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, allow_abbrev=False, **kwargs)

    def error(self, message):
        raise ValueError("invalid arguments")


def main(argv=None):
    parser = _Parser(prog="deskdive-adapter")
    commands = parser.add_subparsers(dest="command", required=True)
    actions = commands.add_parser("window").add_subparsers(dest="action", required=True)
    for action in ("status", "doctor", "self-check"):
        actions.add_parser(action)
    actions.add_parser("guide").add_argument(
        "--exercise", required=True, action="append", choices=["textedit"]
    )
    cooperative = commands.add_parser("cooperative").add_subparsers(dest="action", required=True)
    cooperative.add_parser("status")
    checker = cooperative.add_parser("check")
    checker.add_argument("descriptor")
    checker.add_argument("--transcript", action="append")
    cooperative.add_parser("guide").add_argument(
        "--exercise", required=True, action="append", choices=["practice"]
    )
    verify = commands.add_parser("verify")
    verify.add_argument("--artifact", required=True)
    verify.add_argument("--target", default=DEFAULT_TARGET)
    policy = commands.add_parser("policy")
    policy.add_argument("--task-kind", choices=MODES, default="guide")
    policy.add_argument("--only-app", action="extend", nargs="+", default=[])
    policy.add_argument("--strict", action="store_true")
    policy.add_argument("--native", action="store_true", help="emit DeskDive v1 TOML")
    policy.add_argument("--format", choices=("toml", "json"), default="toml")
    config = commands.add_parser("config")
    config.add_argument("--host", required=True, choices=HOSTS)
    config.add_argument("--binary", default="deskdive")
    config.add_argument("--config-path")
    preflight = commands.add_parser("preflight")
    preflight.add_argument("--binary", required=True)
    for sub in (verify, config, preflight):
        sub.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
        ok = True
        if args.command == "window":
            from . import window

            if args.action == "guide" and args.exercise != ["textedit"]:
                raise ValueError("duplicate exercise")
            data = window.run(args.action)
            ok = data["ok"]
        elif args.command == "cooperative":
            if args.action == "check":
                from pathlib import Path
                import runpy

                if args.transcript and len(args.transcript) != 1:
                    raise ValueError("duplicate transcript")
                # Only load the control checkout's kit, never a product path.
                root = Path(__file__).resolve().parents[3]
                kit = root / "examples" / "cooperative-guidance" / "contract.py"
                if kit.resolve(strict=True) != kit or not kit.is_file():
                    raise ValueError("missing contract checker")
                check = runpy.run_path(str(kit))["check"]
                data = check(args.descriptor, args.transcript[0] if args.transcript else None)
            else:
                from .cooperative import run

                if args.action == "guide" and args.exercise != ["practice"]:
                    raise ValueError("duplicate exercise")
                data = run(args.action)
            ok = data["ok"]
        elif args.command == "verify":
            data = verify_artifact_sha256(args.artifact, target=args.target)
            ok = data["verified"]
        elif args.command == "policy":
            data = build_policy(
                task_kind=args.task_kind, only_apps=args.only_app, strict=args.strict
            )
            if args.format == "toml":
                print(render_policy_toml(data, native=args.native), end="")
                return 0
            if args.native:
                raise ValueError("native export requires TOML")
        elif args.command == "config":
            data = generate_mcp_config(
                args.host, binary_path=args.binary, config_path=args.config_path
            )
            if args.host == "codex" and not args.json:
                server = data["mcp_servers"]["deskdive"]
                print("[mcp_servers.deskdive]")
                for key, value in server.items():
                    print(f"{key} = {json.dumps(value)}")
                return 0
        else:
            data = run_preflight(args.binary)
            ok = data["ok"]
        print(
            json.dumps(
                data, sort_keys=True, indent=None if getattr(args, "json", True) else 2
            )
        )
        return 0 if ok else 2
    except (ValueError, OSError):
        print(
            "DeskDive request rejected. Check arguments and local files.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
