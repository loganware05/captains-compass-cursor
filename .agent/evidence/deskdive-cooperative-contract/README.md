# Cooperative contract validation · #488 · 2026-12-31

The [portable kit](../../../examples/cooperative-guidance/README.md)
passed on the development Mac using Python 3.13. The signed practice
installation remained ready. No product checkout, installer, production
Swift file, installed helper or permission changed.

| Check | Observed result |
| --- | --- |
| Portable conformance | Seven tests passed with isolated Python and no site packages |
| Clean temporary copy | Both workflows replayed with matching CLI results. File contents unchanged. Ambient sentinel modules stayed inert. |
| Swift practice mapping | 16 shared cases passed against the unchanged v1 Session implementation and Python translation |
| Local suites | 27 DeskDive tests including the optional Draft 2020-12 comparison, plus six launcher tests passed |
| Practice build | Signed peer, tampering, timeout, parent loss, private build and wrong-parent checks passed |
| CLI | Both positive transcripts exited 0. Truncated confirmation exited 2. Existing status returned ready. |

Reproduce with the kit commands, then from the control checkout run

```sh
python3 -B -m unittest discover -s tests/orchestrator -p 'test_deskdive*.py'
python3 -B -m unittest discover -s tests/orchestrator -p 'test_m34_c1_single_launcher_ux.py'
bash orchestrator/integrations/deskdive/practice/build.sh test
./scripts/northstar deskdive cooperative status
```

The optional schema comparison needs jsonschema on the test host. The
kit does not. Review covered bounded regular files, nonblocking FIFO
refusal, parent and final symlink rejection, duplicate fields, malformed
UTF-8, redacted errors, stale sequence and revision, cancellation during
confirmation, expiry before clean close and trailing messages. Plain
text instructions and JSON results have no color or GUI dependency.

The checker validates supplied synthetic data. It cannot authenticate
a running app or measure its real timing. No new attended session was
run. The original v1 evidence applies only to that editor. Linux was not
exercised. Roll back by reverting this scoped commit to the checkpoint
rollback/pre-contract-488 at 11c5448. No local installation needs removal.
