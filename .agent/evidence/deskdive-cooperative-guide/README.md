# Cooperative practice · #486 · 2026-12-31

The attended run on Apple silicon macOS 26.5 returned exit 0.

```json
{"evidence":"cooperative","exercise":"practice","ok":true,"status":"confirmed","version":1}
```

The signed supervisor accepted the ordered progress and confirmation
messages, verified clean editor exit and saw no additional output. Neither
process remained after the trial. Only the two signed executables and the
private manifest remained in the dedicated installation. No extra macOS
permissions, screenshots or screen capture were used. This is a single
attended success for the practice editor. Native cancellation and VoiceOver
navigation were not separately exercised by a person.

## Validation and review

- Swift and C warnings-as-errors builds and strict signature checks passed.
  The test peer is built only in a disposable test directory. Installation
  compiles the editor from Editor.swift and never links the test peer,
  lab worker, DeskDive capture logic or synthetic event sources.
- State checks covered incorrect same-length input, partial selection,
  invalidation, duplicate start and terminal refusal. Signed peer tests
  covered confirmation, cancellation, changed selection, version mismatch,
  stale and malformed messages, trailing output, timeout and parent death.
  Manifest tampering and wrong-parent startup were rejected.
- 23 DeskDive and six launcher tests passed with unittest directory
  discovery. Existing comparison tests passed. Both ordinary capture
  diagnostic invocations refused with policy and exit 4. The two prior
  helper reference copies still matched their manifest.
- Review traced all event strings and outputs, the child verification
  and reap paths, deadline, sandbox, local key handling and accessibility
  label, keyboard equivalents and focus indicator. The app uses a custom
  keyboard field, not a general text editor. No browser UI was changed.
  The private account and its build inputs remain trusted.

[Instructions and rollback](../../../docs/guides/deskdive-cooperative.md).
Checkpoint rollback/pre-cooperative-486 at 005caed. Existing capture
restrictions, release gates and scoring are unchanged.
