# Cooperative guidance starter kit

Use this directory to design a guided task inside an application you
control. NorthStar needs only the step that changed. For instance, a setup
wizard can report that its settings are valid without sharing the settings.
The app decides which local checks pass and displays its own instructions.

## Try it

Copy this reviewed directory into a temporary project. From inside the
copy, use Python 3.10 or later on macOS or Linux. No NorthStar install,
packages, network access or desktop permissions are needed.

```sh
python3 -I -B -S demo.py
python3 -I -B -S conformance.py
python3 -I -B -S contract.py setup.json --transcript setup.jsonl
python3 -I -B -S contract.py practice.json --transcript practice.jsonl
```

Expect exit 0 and a result with kind `cooperative.compatibility` and
status `compatible` from each checker invocation. For negative examples,
check `invalid.json` or pair `practice.json` with `invalid.jsonl`. Both
exit 2. The first repeats a step ID. The second ends after confirmation
without a clean close. The result's status identifies the rejected input
(`descriptor` or `transcript`). Input data is never echoed. A correctly
cancelled example can pass compatibility.

From the NorthStar checkout, run the same checker on explicit files.

```sh
kit=examples/cooperative-guidance
./scripts/northstar deskdive cooperative check "$kit/setup.json"
./scripts/northstar deskdive cooperative check "$kit/setup.json" --transcript "$kit/setup.jsonl"
```

For untrusted projects, use the checker from a trusted checkout. Pass
only regular files by direct path with no symlink components or parent
traversal. On macOS use the physical path under /private when needed.
Never run a project's copy of the kit until you review it. Isolated
Python flags keep ambient Python paths out of the example runs.

## Adapt a workflow

1. Vendor the reviewed kit at a pinned revision. Keep your own definitions
   separate from these test fixtures. Copy [setup.json](setup.json) and
   assign stable application, workflow and release codes. Bump the release
   whenever a step or its meaning changes. Validate the descriptor alone.
2. For each ordered step, write a local predicate and map its instruction
   code to accessible, localized text. For the example, `do_workspace`
   asks the user to choose a workspace, `do_settings` asks them to finish
   settings, and `do_checks` asks them to run their checks. The code never
   contains a workspace path, value, diagnostic or command.
3. Follow [demo.py](demo.py) to reconcile a completed prefix with current
   predicates. The example corrects settings after all three steps passed.
   That revokes settings and checks together. Re-evaluate each dependent
   predicate against the new state before advancing it again. Show the
   active step and a keyboard-operable Stop control at all times.
4. Require explicit Start and a separate Confirm after local revalidation.
   Bind confirmation to the current revision. Cancel if it becomes stale
   while closing. Never auto-confirm. The demo simulates these actions.
5. Export only **synthetic** request/reply pairs for CI. Compare expected
   replies with [the specification](CONTRACT.md) and replay the transcript.
   Include invalidation, replay, cancellation and teardown failure in
   your application tests. Run the checker in CI with the same isolated
   invocation above. No repository script or installer is auto-enabled.
6. Before live use obtain a separate review of the app's predicates,
   trust binding, transport, deadlines, cleanup, keyboard access,
   screen-reader experience and data disclosures. Compatibility grants
   no launch or execution authority. No live v2 loader ships here.

To remove the kit, remove only the vendored copy and your explicit CI
step. This does not change the installed v1 practice editor.
