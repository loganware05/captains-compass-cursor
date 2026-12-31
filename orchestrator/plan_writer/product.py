"""Use trusted registry inputs without inheriting the control memory stores."""

import os
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from orchestrator.kernel.authority import valid_id
from orchestrator.product_checkout import checkout, git, regular, require
from orchestrator.plan_writer.build import build_capability_plan


def product_plan(control, target, objective, plan_id):
    require(valid_id(plan_id) and len(plan_id) <= 128, "invalid plan ID")
    root = checkout(target)

    def common(directory):
        return directory / os.fsdecode(
            git(directory, "rev-parse", "--git-common-dir")
        ).removesuffix("\n")

    require(
        not common(root).samefile(common(control)),
        "expected separate product repository",
    )
    agent = root / ".agent"
    plans = agent / "plans"
    require(not agent.is_symlink() and agent.is_dir(), "unsafe agent directory")
    marker = agent / "COMPASS_VERSION"
    regular(marker)
    require(
        re.fullmatch(rb"\d+\.\d+\.\d+\n?", marker.read_bytes()),
        "invalid installation marker",
    )
    context = root / "PROJECT_CONTEXT.md"
    regular(context)
    require(context.stat().st_size <= 262144, "project context exceeds 256 KiB")
    require(not plans.is_symlink(), "unsafe plans directory")
    plans.mkdir(exist_ok=True)
    dest = plans / plan_id
    require(not os.path.lexists(dest), "plan already exists, choose a new ID")
    with TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        result = build_capability_plan(
            scratch,
            objective,
            {"project_context": context.read_text(encoding="utf-8")},
            plan_id=plan_id,
            registry_root=control,
        )
        with TemporaryDirectory(dir=plans) as staging:
            ready = Path(staging) / "ready"
            ready.mkdir()
            for rel in result.artifact_paths.values():
                (ready / Path(rel).name).write_bytes((scratch / rel).read_bytes())
            require(not os.path.lexists(dest), "plan already exists")
            ready.rename(dest)
        return result
