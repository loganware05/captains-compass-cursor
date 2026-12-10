# Budget stop for issue #364

The approved maximum of one failed validation cycle was reached on iteration one. The implementation is at `a2585e4`. The baseline and rollback checkpoint are `2291213` and `rollback/pre-specialized-model-test-isolation`.

The first clean-worktree pass ran 26 cases. Twenty-four passed. Two new adapter containment assertions failed in the level 1 and level 2 service tests. The services resolve the supplied repository path. On this machine the temporary directory was spelled /var/folders/... and resolved to /private/var/folders/.... The tests compared these spellings lexically. Both interrupted tests cleaned up. The controlled temporary parent was empty and a recursive comparison of .agent and the specialized fixture trees matched the pre-run inventory.

The two interrupted cases reached adapter creation. Their later evaluation assertions, two complete targeted passes, deliberate post-persistence interruptions, full-suite validation and PR preparation remain pending. The production modules were untouched. Estimated incremental external cost was USD 0.

Recommended Captain decision: allow one additional failed validation cycle (two total). Use the remaining implementation iteration to canonicalize the temporary fixture path before service calls and verify the original containment checks with both macOS path spellings.
Captain decision: approved the increase to two failed validation cycles. Iteration two authorized.
