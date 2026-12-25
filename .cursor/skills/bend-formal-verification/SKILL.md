---
name: bend-formal-verification
description: Repair NorthStar policy lifecycle implementations against Captain-owned Bend contracts and verify mutation controls
---

# Bend formal verification

Use this Rattle-inspired contract-first loop for the opt-in Bend and Lean
workflow in ADR-110. No Rattle installation is required.

1. State the intended invariant and a violating example. The Captain owns
   `LAWS.bend` and `SPEC.bend`. Have the Captain write or update the law and
   specification before changing the implementation.
2. Run `northstar formal check policy-lifecycle` and
   `northstar formal check policy-lifecycle --strict-laws`. Keep mutation
   controls enabled and confirm that deliberate faults are caught.
3. Isolate the first counterexample or mismatch. Compare the input, expected
   result and actual result against the approved law. If the contract is
   ambiguous, return it to the Captain.
4. Repair the implementation or proof and repeat both checks. Never weaken a
   law or skip mutation controls to pass. Record failures and final verdicts.

If `.agent/tools/` is absent, report the toolchain as unavailable. Never claim
a Lean-checked proof without actual successful Lean evidence. Python contract
checks cover only the finite cases in the guide.
