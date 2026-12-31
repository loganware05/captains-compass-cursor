# Application-cooperative guidance

Captain approved · 2026-12-31 · plan ID `deskdive-cooperative-guide`

## Outcome and decision

Deliver one working macOS exercise through
`./scripts/northstar deskdive cooperative guide --exercise practice`.
The Captain starts a disposable NorthStar practice editor, types the
displayed sample NORTHSTAR, selects it and confirms. NorthStar provides
the next instruction from a fixed local list. This demonstrates the
integration contract for applications we control. TextEdit has no such
integration in this repository. Do not claim support for it.

The [native study](../../../.agent/evidence/deskdive-native-coverage/README.md)
found incomplete external observation. Here the editor reports its own
model and selection changes. A successful result means the approved
app reported completion and the Captain confirmed it. It says nothing
about screen contents or absence of overlays. Keep the two-frame Guide,
ordinary diagnostic refusals, existing safety stops and pilot score intact.
No automatic switching between modes.

## Scope and setup after approval

Create a linked follow-up issue for #483 and a dedicated feature branch,
worktree and rollback checkpoint based on 005caed. Keep #484 in draft.
Prepare a separate dependent draft PR. Limit edits to the new cooperative
helper and build tests, DeskDive CLI and adapter, launcher help, focused
tests, governance records and documentation. Reuse the signed lab's
identity and supervision patterns without linking its fault injection or
capture code into the practice app. No changes to the installed helpers,
product repositories, third-party apps, model routing or memory.

## Implementation

1. Define a versioned local protocol and deterministic NorthStar state
   machine. Add `deskdive cooperative status` for offline verification
   and the single explicit exercise command. Reject unsupported apps,
   arbitrary paths, duplicated arguments and incompatible versions.
   Return distinct unavailable, cancelled, failed and confirmed outcomes.
   Use an explicit cooperative evidence type. Never manufacture frame
   counts or send these results to the capture scorer.
2. Build a signed, pinned AppKit helper and supervisor for Apple silicon.
   Provide a reproducible private build and verification command. Verify
   ownership, canonical paths, permissions, hashes, code identities,
   process birth and parentage. Use anonymous pipes with a fresh session
   challenge, sequence and revision checks, strict enums, bounded sizes
   and deadlines. Deny outbound networking. Reject malformed, stale,
   replayed, missing or unexpected messages. Terminate and reap only
   verified owned children. No listeners, system services or auto-start.
3. Give the helper one disposable, in-memory plain-text field. Disable
   persistence, document opening, undo history, spelling services and
   drag or paste imports. Explain what is shared before enabling Start.
   Keep Stop available immediately. Use only app-local events. Validate
   the exact sample and full selection inside the editor. Report only
   fixed states such as ready, editing, matched and selected, plus
   protocol metadata. Never send text, keystrokes, lengths, selections,
   hashes of user content, window titles, screenshots or clipboard data.
   NorthStar returns fixed instruction codes. Show readable, keyboard
   accessible prompts and a separate Confirm action.
4. Invalidate completion on edits or selection changes. Bind Confirm to
   the latest revision and recheck locally at confirmation before
   accepting a single terminal result. Handle focus transitions to
   controls without losing the intended selection. Stop on Escape,
   Stop, window close, app deactivation after Start, parent loss, failed
   checks or 60-second expiry. Make cancellation win over late success.
   Require clean shutdown for success. Retain only bounded outcome data.
5. Keep the production path separate from deterministic tests. Exercise
   the real state machine and signed subprocess transport with a
   test-only peer. No simulated success path in the shipping command.
   Document the integration contract, trust boundary and how a future
   app could implement it. Additional app identities require separate
   review.

## Acceptance and validation

- Test clean completion, incorrect text of the same length, partial
  selection, deselection, edit after selection, stale Confirm, duplicate
  Start, timeout and cancellation during confirmation. Test wrong parent,
  signature and manifest tampering, invalid frames, broken pipes, stuck
  peers, cleanup failure and no orphaned helpers.
- Check output, errors and temporary files for sentinel content. Verify
  no screen capture, global input monitoring, Accessibility automation,
  audio, network, external provider, clipboard reads or new macOS grants.
  Run static checks, signed builds, launcher and adapter regressions,
  existing Guide refusal checks, security and accessibility review.
- After offline checks and review pass, run one attended practice trial
  in the current account with advance notice. Only the Captain supplies
  the sample and confirmation. Verify Start, instructions, keyboard
  navigation and visible outcome. Stop on unexpected permission prompts.
  Record attended status separately. No screenshots or browser surface.
- Publish aggregate evidence, remaining limitations and rollback steps.
  Approval covers this exercise only. No release or automatic deployment.

## Rollback and autonomy budget

Remove only the cooperative build and manifest after verifying child
exit. Revert the scoped commits to the new checkpoint. Leave existing
DeskDive binaries, grants and PRs unchanged.

Approved eight implementation and validation iterations, five failed
cycles, 75 active minutes and $0 incremental spend. Track usage under
.agent/budgets/deskdive-cooperative-guide.md. Stop at the first limit,
scope change, destructive action or unresolved high security risk and
write .agent/evidence/deskdive-cooperative-guide/BUDGET_STOP_REPORT.md.
Keep all prior ledgers closed.

## Outcome · 2026-12-31

Issue #486, feature/486-cooperative-guide, checkpoint 005caed. Signed
practice exercise confirmed in the attended run. See [validation](../../../.agent/evidence/deskdive-cooperative-guide/README.md)
and the [operator guide](../../guides/deskdive-cooperative.md).
