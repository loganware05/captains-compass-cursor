"""Offline Captain checklist and evidence scoring for DeskDive."""

from orchestrator.integrations.deskdive import locked_deskdive_fields


def locked_pilot_fields():
    return dict(**locked_deskdive_fields(), unattended_allowed=False)


from .checklist import build_pilot_plan
from .render import render_json, render_markdown
from .scorecard import evaluate_pilot_evidence

__all__ = [
    "locked_pilot_fields",
    "build_pilot_plan",
    "evaluate_pilot_evidence",
    "render_json",
    "render_markdown",
]
