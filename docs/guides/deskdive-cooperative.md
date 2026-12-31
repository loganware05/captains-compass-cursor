# NorthStar cooperative practice

Use this mode to try guidance inside a participating app. The practice
editor is the only supported app. It checks a fixed word and its selection
locally and shows instructions returned by the NorthStar supervisor.
A confirmed result means that this editor reported the expected state and
the person using it explicitly confirmed. It does not certify other apps,
visual isolation or capture quality.

## Run the exercise

From the checkout containing the cooperative feature on Apple silicon
macOS 15.2 or later, check the installation first.

```sh
./scripts/northstar deskdive cooperative status
```

If unavailable on a new machine, use the reviewed checkout and Xcode
command line tools to build and verify the pair. The installer refuses
to replace an existing installation.

```sh
bash orchestrator/integrations/deskdive/practice/build.sh test
bash orchestrator/integrations/deskdive/practice/build.sh install
./scripts/northstar deskdive cooperative status
```

When status returns `ready`, run

```sh
./scripts/northstar deskdive cooperative guide --exercise practice
```

1. Click **Start** or press Return. Keep the editor active.
2. Type **NORTHSTAR** in uppercase. Use Backspace for corrections.
3. Press Command–A to select the whole word. Click the field or press an
   arrow key to clear the selection. Editing invalidates confirmation.
4. Click **Confirm completion** or press Return. The editor clears its
   field, displays completion briefly and exits.

Stop, Escape, closing the window or switching apps after Start cancels
the session. The deadline is 60 seconds from launch. No screen recording,
Accessibility grant, account switch, pasted text or model connection is
needed. Cancel if an unexpected permission prompt appears.

The practice field accepts up to 16 ASCII letters. It supports a whole-word
selection only. It deliberately omits file operations, clipboard integration,
undo, drag and drop, document restoration and system text services.

## Results and integration contract

Version 1 returns only `version`, `exercise`, `evidence`, `status` and `ok`.
Evidence is always `cooperative`. Ready and confirmed exit 0. Unavailable,
cancelled, timeout and failed exit 2. Invalid requests exit 2 without
echoing inputs. A failure never invokes another guidance mode.

The supervisor verifies the editor and owns its lifetime. The editor
checks its parent. A private pair of pipes carries bounded ASCII lines.
After a protocol version and fresh UUID handshake, both directions use
the same version, session and increasing zero-based revision. Each event
requires a matching reply before another event. The editor classifies its
own state. The supervisor returns a fixed instruction code.

| Editor event | Supervisor reply | Meaning |
| --- | --- | --- |
| ready | consent | Wait for explicit Start |
| start, editing | type | The exercise is active |
| matched | select | Exact sample present |
| selected | confirm | Exact sample fully selected |
| confirm | done | Editor rechecked the current selection |
| stop, expired | cancelled, timeout | End without success |

Only transitions are sent. Never put content, selection coordinates, user
keystrokes, content hashes or free-form prompts in this protocol. The
fixed `matched` state necessarily reveals that the known sample matched.
The supervisor requires a clean child exit and no extra messages before
publishing confirmation. The editor is trusted to report truthfully.
The trust boundary includes the local account and build directory. Local
ad hoc signatures and a private manifest do not defend against an attacker
who controls that account. The sandbox denies outbound IP connections.
No event stream is shared with models, memory or the capture scorer.

To support another app, define its local state predicates, allowed transitions,
revocation behavior, signed identity and explicit consent UI. Review its
implementation and tests before adding a named exercise. This command
accepts no external app, path, content or window identifier.

## Rollback

Exit practice and verify its two processes have stopped. The dedicated
directory `~/.local/share/northstar-practice-486` should contain only
`Editor`, `Supervisor` and `manifest`. Move that directory aside to disable
practice. Verify status returns unavailable. Revert the feature commit
to remove the commands. Preserve the separate DeskDive installation.

## For product teams

Use the [portable v2 starter kit](../../examples/cooperative-guidance/README.md)
to validate a workflow and synthetic transcript before proposing a new
integration. The offline checker never opens this editor or registers
another application. The signed practice workflow remains on v1.
