# DeskDive window workflow • #483

Approved 2026-12-29. Limits of 5 iterations, 3 failed validation cycles,
120 active minutes and $0 incremental API spend.

Started 02:59 UTC. Used 0 iterations, 0 failures, 0 minutes, $0.

Iteration 1, 4 active minutes. First validation cycle failed on private
directory handling and codesign requirement syntax. Corrected both.
CLI tests 9 passed and live fixture 1/1 and 2/2. One failed cycle, $0.

Iteration 2, 6 active minutes cumulative. Native build, 33 Rust tests,
Swift fixture checks, 35 Python tests and account refusal passed.
One failed cycle cumulative, $0 incremental spend estimated.

Iteration 3, 8 active minutes cumulative. Review-driven changes hit Swift
type-check failures in the frame callback and watchdog during development.
Counted as a second failed validation cycle. Corrected both, rebuilt and
passed offline Guide tests and the live 1/1 and 2/2 repeat. $0 incremental.

Iteration 4, 10 active minutes cumulative, 2 failed cycles cumulative.
Four isolation scenarios, denial, recovery, launcher, protocol and cleanup
checks passed. Estimated incremental spend $0. Isolated trial blocked.
