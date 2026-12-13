# T3 MCP/HTTP Live Adapter (durable plan copy)

> **AWAITING APPROVAL** — plan ID `t3-mcp-live-adapter`. Active gate: root
> `IMPLEMENTATION_PLAN.md`. Budget: `.agent/budgets/t3-mcp-live-adapter.md`.

## Goal

Inject MCP/HTTP transport into I2 `LiveT3ExecutionAdapter` so live
capabilities/start/status/collect/cancel work behind dual gates, with hermetic
RecordingTransport tests. Defer specialized, B4 FIX→SUBMIT, XRV ops-verified,
Bend #278.

## Baseline

`origin/main` @ `5a76f27` / **v1.89.2**. Proposed **v1.90.0**.

See root plan for acceptance criteria and open questions.
