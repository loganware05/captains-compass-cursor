"""Offline DeskDive pilot entry point."""

import argparse
import json
import os
import stat
import sys
from contextlib import ExitStack

from orchestrator.integrations.deskdive.manifest import DEFAULT_TARGET

from . import build_pilot_plan, evaluate_pilot_evidence, render_json, render_markdown
from .checklist import checked_path


def _unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def _read(path):
    path = checked_path(path)
    flags = os.O_RDONLY | os.O_NOFOLLOW
    with ExitStack() as stack:
        directory = None
        for part in path.parent.parts:
            directory = os.open(part, flags | os.O_DIRECTORY, dir_fd=directory)
            stack.callback(os.close, directory)
        fd = os.open(path.name, flags | os.O_NONBLOCK, dir_fd=directory)
        stack.callback(os.close, fd)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError("regular file required")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            data = stream.read(65537)
        if len(data) > 65536:
            raise ValueError("oversized evidence")
        return json.loads(data.decode("utf-8"), object_pairs_hook=_unique)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="deskdive-pilot")
    commands = parser.add_subparsers(dest="command", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("--sandbox", default=".")
    prepare.add_argument("--target", default=DEFAULT_TARGET)
    prepare.add_argument("--task-kind", choices=("guide", "plan"), default="guide")
    score = commands.add_parser("score")
    score.add_argument("--evidence", required=True)
    for command in (prepare, score):
        command.add_argument(
            "--format", choices=("markdown", "json"), default="markdown"
        )
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        return exc.code
    try:
        if args.command == "prepare":
            doc = build_pilot_plan(
                args.sandbox, target=args.target, task_kind=args.task_kind
            )
        else:
            doc = evaluate_pilot_evidence(_read(args.evidence))
        print(render_json(doc) if args.format == "json" else render_markdown(doc))
        return 0
    except (OSError, ValueError, RecursionError):
        print("Invalid or unsafe pilot input.", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
