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

Iteration 5, 2026-12-29. Cumulative 5/5 iterations and 3/3 failed
validation cycles. Conservative elapsed estimate 36/120 minutes including
attended setup. Incremental API cost estimated $0. Account and signed
installation verified. Corrected test-account fixture grant during setup.
Doctor 1/1, fresh self-check passed, live Guide selection refused 0/0.
Stopped at the approved limits. See the Budget Stop Report.

Captain approved resumption on 2026-12-29. Revised limits 7 iterations
and 5 failed cycles. Starting usage 5 and 3, 36 minutes, $0 incremental.
Time and spend unchanged.

Iteration 6, 2026-12-29. 6/7 iterations, 4/5 failed validation cycles,
59/120 minutes cumulative including attended setup, $0 incremental.
Native and Python checks passed. After refreshing the rebuilt helper's
grants, Guide returned window_hidden_extra with zero samples requested.

Iteration 7, 2026-12-29. 7/7 iterations and 5/5 failed validation cycles.
65/120 minutes cumulative including attended setup, estimated incremental
API spend $0. Native tests passed, 34 focused Python tests passed. Live
doctor passed 1/1. Guide passed selection, the stop probe and Start.
First sample refused as stale, requested 1, accepted 0, confirmed false.
Stopped at both extended limits.

Second Captain-approved extension. Starting usage 7 iterations, 5 failed
cycles, 65 minutes and $0 incremental spend. Revised limits 9 iterations,
7 failed cycles, 120 minutes and zero incremental API spend.

Iteration 8, 2026-12-30. 8/9 iterations, 6/7 failed validation cycles.
Estimated 70 active minutes, excluding overnight inactivity. $0 incremental.
Native and 34 Python tests passed. Live screenshot refused missing or
ambiguous sample attachments. The second launch refused a nonempty
document before capture. Installed helper verified for a clean retry.

Iteration 9, 2026-12-30. 9/9 iterations and 7/7 failed cycles. Estimated
76/120 active minutes cumulative, $0 incremental spend. Direct attended
retry using the same installed helper returned ax_binding before any frame
request. No helper process or temporary job remained. Stopped at both limits.

Third Captain-approved extension. Limits 12 iterations and 10 failed
cycles, 120 active minutes, $0 incremental. Starting at 9, 7 and 76 minutes.

Iteration 10, 2026-12-30. 10/12 iterations, 8/10 failed cycles.
Estimated 83 active minutes, $0 incremental. Reconciled later frame_stop
result (1/2). New build passed native and 34 Python tests. Two attended
checks of this build reported window_multiple after sampling (1/2, 0/1).

Iteration 11, 2026-12-30. 11/12 iterations, 8/10 failed cycles.
Estimated 86/120 active minutes cumulative, $0 incremental. Native tests
and 34 Python tests passed. Live doctor 1/1 and Guide 2/2 confirmed.
No residual helper jobs or processes. Attended completion objective met.

Iteration 12, 2026-12-30. 12/12 iterations, 8/10 failed cycles, estimated
93/120 active minutes and $0 incremental API spend. All four safety trials
passed. Offline review reproduced two hardening findings. Stop at the
iteration limit. No further implementation or validation in this cycle.

Captain approved three more iterations. Resume at 12/15 iterations,
8/10 failed cycles, 93/120 active minutes and $0 incremental spend.

Iteration 13, 2026-12-30. 13/15 iterations, 8/10 failed cycles, estimated
95/120 active minutes, $0 incremental. Python tests and inert launchd
cleanup checks passed, including a simulated lost bootstrap reply.

Iteration 14, 2026-12-30. 14/15 iterations, 8/10 failed cycles, estimated
97/120 active minutes, $0 incremental. Signed offline build and native
transient tests passed. 44 focused Python tests, doctor, and three
inert launchd scenarios passed. No permissions or installed files changed.

Iteration 15, 2026-12-30. 15/15 iterations, 8/10 failed cycles, estimated
98/120 active minutes and $0 incremental. Independent review follow-up,
45 focused Python tests, native checks and three inert launch scenarios
passed. Stop at the iteration limit. No live capture was performed.

Captain approved one supervised validation cycle. Starting usage 15/16
iterations, 8/10 failed cycles, 98/120 active minutes and $0 incremental.

Iteration 16, 2026-12-30. 16/16 iterations, 9/10 failed cycles, estimated
103/120 active minutes and $0 incremental. Hardened trial refused first
sample at post_multiple_layer_zero. Cleanup verified. Budget stop.

Captain approved two metadata-only diagnostic iterations. Starting at
16/18 iterations, 9/10 failed cycles, 103/120 active minutes, $0 incremental.

Iteration 17. 17/18 iterations, 9/10 failed cycles. Estimated 106/120
active minutes, $0 incremental. Matched a single newly visible surface
in the failing inventory to a 68 ms WindowServer lifetime. No new capture.

Iteration 18. 18/18 iterations, 9/10 failed cycles. Estimated 108/120
active minutes, $0 incremental. Compared 11 existing stream request
timelines and verified the relative geometry against sharing metadata.
No implementation changes or new live trials. Stop at iteration limit.
