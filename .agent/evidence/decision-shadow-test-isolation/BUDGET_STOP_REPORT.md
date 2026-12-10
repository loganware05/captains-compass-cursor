# Budget stop for issue #368

The first validation cycle failed the full-suite directory timestamp criterion, reaching the approved maximum of one failed cycle. The scoped M41 change is committed locally at `e02eb5f`. Its targeted tests and cleanup checks pass. The residual source write was independently reproduced in the M43 shadow-only regression case. Production code is unchanged.

The last merged baseline is `8f412f5`, also available as `rollback/pre-decision-shadow-test-isolation`. No paid calls were made. Estimated incremental external cost was USD 0.

Recommended Captain decision: extend scope to that M43 test and raise the failed-validation allowance to two total. Use the remaining iteration to move the M43 case into a temporary repository, verify both cases independently and rerun full-suite inventory acceptance before opening the PR.
Captain decision: scope and failed-cycle extension approved; iteration two resumed.
