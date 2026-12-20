---
name: to-tickets
description: Split an agreed spec into independently verifiable vertical tickets with real dependencies.
---
Use .harness/templates/ticket.md; one file per ticket in project docs, or authorized tracker.
Define user-observable outcome, acceptance, risk, rule IDs, dependencies, evidence.
Work the ready frontier. Avoid a separate ticket for every layer or trivial action.
For broad refactors use expand-contract when applicable. No user approval of routine breakdown.

Keep acceptance criteria in Turkish by default (respect explicit project language overrides).
Separate planned acceptance behavior from actual executed verification. Update the same ticket
as work progresses with Turkish descriptions for each relevant check: scenario, action, expected
result, actual outcome, real test/file reference and evidence. Do not copy raw logs or duplicate
shared command evidence. Leave unexecuted/skipped checks explicit; never infer individual results
from a successful aggregate command alone. Use existing tests when sufficient.
