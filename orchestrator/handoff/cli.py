"""Standalone Crew Handoff CLI."""

import argparse
import json
import sys

from .mcp_verify import HOSTS, verify_mcp_config
from .packet import (
    IDS,
    LISTS,
    _read,
    _unique,
    build_handoff_packet,
    verify_handoff_packet,
    write_handoff_packet,
)


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse diagnostics can include raw argument values.
        raise ValueError("invalid arguments")


def main(argv=None):
    parser = _Parser(prog="northstar handoff", allow_abbrev=False)
    sub = parser.add_subparsers(dest="command", required=True)
    create, verify, check = [
        sub.add_parser(name, allow_abbrev=False)
        for name in ("create", "verify", "check-mcp")
    ]
    for cmd in (create, verify, check):
        cmd.add_argument("--json", action="store_true")
    for key in (*IDS, "objective", "next_action"):
        create.add_argument("--" + key.replace("_", "-"), required=True)
    for key in LISTS:
        flags = ["--" + key[:-1].replace("_", "-")]
        if key in ("completed_checks", "open_risks"):
            flags.append("--" + key.split("_")[-1][:-1])
        create.add_argument(*flags, dest=key, action="append", default=[])
    for flag in ("--plan", "--plan-id", "--plan-revision", "--output"):
        create.add_argument(flag)
    create.add_argument("--apply", action="store_true")
    verify.add_argument("--expected-plan-id")
    verify.add_argument("--expected-revision")
    for cmd in (verify, check):
        cmd.add_argument("--path", required=True)
    check.add_argument("--host", choices=HOSTS, default="cursor")
    try:
        options = vars(parser.parse_args(argv))
        command = options.pop("command")
        compact = options.pop("json")
        if command == "create":
            output, apply = options.pop("output"), options.pop("apply")
            if apply and not output:
                raise ValueError
            result = build_handoff_packet(**options)
            if output:
                result = dict(
                    packet=result, **write_handoff_packet(result, output, apply=apply)
                )
        elif command == "verify":
            packet = json.loads(_read(options.pop("path")), object_pairs_hook=_unique)
            result = verify_handoff_packet(packet, **options)
        else:
            result = verify_mcp_config(options.pop("path"), **options)
        print(json.dumps(result, sort_keys=True, indent=None if compact else 2))
        return 0 if result.get("valid", True) else 2
    except SystemExit as exc:
        return exc.code
    except (ValueError, OSError, RecursionError):
        print("Invalid input or unsafe path", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
