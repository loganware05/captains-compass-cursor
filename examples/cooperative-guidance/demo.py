"""Trusted synthetic examples. Run with python3 -I -B -S demo.py."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from contract import Session, Invalid, decode, replay, require

# Fixed challenge for reproducible public fixtures only.
SAMPLE = "0123456789abcdef0123456789abcdef"


class Example:
    def __init__(self, name):
        self.definition = decode((ROOT / (name + ".json")).read_bytes())
        self.session = Session(self.definition, SAMPLE)
        self.frames = []

    def emit(self, event, step=None):
        state = self.session
        rev = state.rev + int(event in ("advance", "invalidate"))
        common = dict(state.binding, seq=state.seq, rev=rev)
        request = dict(common, ms=state.seq * 100, event=event)
        if event == "expire":
            request["ms"] = 60000
        if event == "close" and state.elapsed >= 60000:
            request["ms"] = 60001
        if step is not None:
            request["step"] = step
        prompt = state.apply(event, state.seq, rev, request["ms"], step)
        self.frames.extend([request, dict(common, prompt=prompt)])
        return prompt

    def transcript(self):
        data = b"".join(
            (json.dumps(f, separators=(",", ":")) + "\n").encode() for f in self.frames
        )
        replay(self.definition, data)
        return data


def setup(cancel=False):
    app = Example("setup")
    app.emit("ready")
    app.emit("start")
    # Substitute real local predicates here. Never serialize their inputs.
    flags = {key: False for key in app.session.steps}

    def reconcile():
        for index, key in enumerate(app.session.steps):
            if not flags[key]:
                if index < app.session.completed:
                    app.emit("invalidate", key)
                break
            if index == app.session.completed:
                app.emit("advance", key)

    for key in app.session.steps:
        flags[key] = True
        reconcile()
    flags["settings"] = False
    reconcile()
    require(app.session.completed == 1)
    if cancel:
        app.emit("cancel")
    else:
        flags["settings"] = True
        reconcile()
        require(all(flags.values()))
        app.emit("confirm")
    require(app.emit("close") == ("cancelled" if cancel else "complete"))
    return app.transcript()


def practice(events):
    """Map v1 events to v2 prefix changes and translate the replies back."""
    app = Example("practice")
    prompts = []
    previous = None
    replies = {
        "ask": "consent",
        "do_match": "type",
        "do_select": "select",
        "review": "confirm",
    }
    for event in events:
        try:
            require(event != previous and app.session.phase != "closed")
            if event in ("stop", "expired", "confirm"):
                app.emit(
                    {"stop": "cancel", "expired": "expire", "confirm": "confirm"}[event]
                )
                app.emit("close")
                prompts.append(
                    {"stop": "cancelled", "expired": "timeout", "confirm": "done"}[
                        event
                    ]
                )
            elif event == "editing":
                require(app.session.phase == "active")
                prompt = (
                    app.emit("invalidate", "match")
                    if app.session.completed
                    else "do_match"
                )
                prompts.append(replies[prompt])
            else:
                if event == "matched":
                    prompt = (
                        app.emit("invalidate", "select")
                        if app.session.completed == 2
                        else app.emit("advance", "match")
                    )
                elif event == "selected":
                    prompt = app.emit("advance", "select")
                else:
                    require(event in ("ready", "start"))
                    prompt = app.emit(event)
                prompts.append(replies[prompt])
            previous = event
        except Invalid:
            return prompts + ["reject"], None
    return prompts, app.transcript()


if __name__ == "__main__":
    vectors = json.loads((ROOT / "practice-v1.json").read_text(encoding="utf-8"))
    for events, expected in vectors:
        require(practice(events)[0] == expected)
    require(practice(vectors[0][0])[1] == (ROOT / "practice.jsonl").read_bytes())
    require(setup() == (ROOT / "setup.jsonl").read_bytes())
    setup(cancel=True)
    print(
        "Synthetic compatibility passed: practice vectors, setup recovery and cancellation"
    )
