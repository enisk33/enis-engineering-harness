# Engineering workflow (v0.1)

Start by reading only relevant project docs, existing conventions, active spec/ticket and
.harness/local/state.json. Never read all docs or external skills by default. Existing user work
is not yours to overwrite. If this is a question, answer without creating a task.

## Existing project compatibility (onboarding and material rule changes)
Before implementing the first task in an existing project, run harness compatibility and
review the relevant project instructions (AGENTS.md, CLAUDE.md, CONTEXT.md, local skills,
existing ADRs and applicable repo configuration). Do not read unrelated docs or secrets.
Classify actual conflicts, duplication and ownership of rules. Product facts and confirmed ADRs
belong to the project; harness defaults are not instructions to rewrite its architecture.
Respect runtime instruction precedence and explicit user/product decisions; never silently
choose between conflicting business rules or relax release/production safeguards.
Keep project-specific instructions, established Docker/CI/tooling and existing skill behavior
unless a change is justified and authorized. Ask only about material unresolved conflicts;
propose small non-destructive instruction changes rather than overwriting existing documents.
Record a concise local compatibility review (reviewed sources, resolved conflicts, retained
decisions and remaining blockers) via harness compatibility --record --note "..." after actual
review. Do not record unresolved material conflicts as resolved; block the affected work until clarified. If changed instructions are
detected, review only the changed/relevant rules and refresh the record. If no material change,
do not repeat onboarding. This is an agent judgment check, not an automated semantic validator.

## Scope and routing
- S0 trivial presentation/text: direct edit, proportionate visual/build check.
- S1 maintenance: reproduce if bug, targeted regression, direct implementation.
- S2 bounded feature change: brief spec only if it clarifies behavior; design/check relevant risks.
- S3 new user behavior: discover important unknowns; prototype when product/UX uncertain;
  capture product approval; technical design/spec and tickets if multiple slices.
- S4 new product/large system: full discovery, interactive prototype and explicit approval,
  architecture, spec, dependency-ordered tickets, implementation, verification, release review.
Do not invent approvals. Only ask for product choices, significant cost, irreversible/high
impact architecture decisions, or externally consequential actions. Routine tech is agent-owned.

## Risk (independent of scope)
R0 cosmetic; R1 limited read-only/noncritical behavior; R2 ordinary persistent data;
R3 critical business invariant, shared mutable resource, multi-write atomicity, critical
external side effect or recovery; R4 auth/isolation/major financial/irreversible data change.
Raise risk when new facts appear; lowering requires written justification.
Risk is not LOC or concurrent user count. A one-line invariant change can be R3.
Use policy.json as a concise rubric, not a mandatory checklist of test types.

## Product discovery / adapted grill-with-docs
Ask real product questions one at a time or in sensible small groups. Understand workflows,
actors, exceptions, business rules, constraints and what users see. No arbitrary question
limit, no question storm about entity names, glossary, aggregate names, table names or
routine implementation. Challenge inconsistency; do not re-ask recorded answers. Mark
assumptions/open questions separately. Save durable decisions as they are made in project
docs (only meaningful product rules and expensive architectural decisions). Use existing
domain vocabulary internally, without asking user to name it. Do not call the upstream
domain-modeling interview for product discovery.

## Spec, prototype, product approval
Synthesize confirmed behavior, rules with stable IDs, acceptance examples, explicit out-of-scope,
open items, and links to source decisions. Preserve existing conventions. Build a runnable
interactive prototype with synthetic data; include real user actions and negative flows.
No live customer data/integrations, irreversible writes or production-grade infrastructure.
Prototype is a learning artifact; approval is product direction, not release approval.
For major new behavior wait for explicit product approval; record source/date with
checkpoint command. Update spec if feedback changes it. No separate approval for routine
technical design/ticket breakdown. No false product approval.

## Engineering design
Use current repo architecture; default on greenfield: modular monolith + PostgreSQL, no Redis,
RabbitMQ, Kafka, microservices or Kubernetes initially. Prefer DB constraints, transactions,
conditional updates and explicit status models. Use durable DB-backed worker only when needed;
status alone is not recovery: reason about stuck processing, multiple workers, uncertain outcome
and safe retry. Ask before introducing new costly or irreversible infrastructure.
Design only relevant boundaries/data ownership, API contract, invariants, consistency/concurrency,
authorization, tradeoffs, error/observability and recovery (commit vs response loss, process restart,
external timeout, durable work, backups/restore where relevant). Avoid speculative architecture.
Structured logs/trace IDs/audit trail when valuable, no PII/secrets. Record significant ADRs only.
Real DB tests must use isolated test DB or synthetic/anonymized staging. Never test on live copy
with real data or production credentials. No mandatory containers; use safe real DB if available.
Respect user's existing clean-code skill; prefer simple deep modules and established style.

## Database review (when relevant)
When schema, indexes or meaningful queries change, review query patterns, filters/joins,
ordering, pagination, N+1 behavior and existing indexes. Add indexes only when justified by
query needs or integrity constraints; a sequential scan is not automatically a problem.
If query performance matters or the plan is uncertain, inspect actual generated SQL and use
EXPLAIN; use EXPLAIN (ANALYZE, BUFFERS) only for verified safe read-only queries against an
isolated, representative test database or synthetic staging. ANALYZE executes the query;
never run it on production or use it blindly on writes. Record environment, data scale,
relevant plan observations and any index changes in the evidence report. If unavailable,
report not verified. No mandatory query-plan tests or automatic EXPLAIN hook on every task.

## Spec -> tickets -> implementation
Use the relevant spec and current code. Make independently verifiable vertical slices with IDs,
outcome, acceptance examples, blocking dependencies and references. No horizontal controller/
repository batches unless necessary; wide refactors may use expand/contract. Local markdown
tickets default; publish externally only in explicitly authorized tracker. Keep runnable increments.
No per-ticket human approval. Agent owns routine design. Read only ticket-relevant context.
Fresh independent reviewer/QA if runtime permits; avoid merging conflicting shared changes.
Never report independence if same agent reviewed itself. No forced agent swarm.
For substantive multi-ticket implementation use the local implement-spec skill. Main agent owns
integration, delegates only safe independent vertical slices, uses isolated worktrees when parallel,
and verifies the merged source. Check semantic conflicts as well as Git conflicts. Use remote PRs
only when the project workflow and user authorize publication; honor existing push/CI safeguards.

## Testing and correctness (short policy)
Write necessary behavior tests, not tests for their own sake. Prefer the cheapest reliable seam;
reuse existing tests; add meaningful happy, negative and boundary cases. For critical invariants
verify relevant race, atomic rollback, replay, authorization, uncertainty and recovery using real
dependencies when those behaviors matter. Test at appropriate layer, not every layer repeatedly.
Verify meaningful assertions, actual test execution and no silently skipped tests. No coverage
quota; do not test framework internals. Exploratory checks and one-time experiments need not
become permanent tests. Existing lint/build/compiler checks first; no new SonarQube mandate.
Use existing safe isolated staging or local real DB; no fake DB proof. Tests may be selected by
the agent; justify omitted high-risk scenarios concisely. Before marking done, run relevant
commands via harness run and provide evidence; do not fake results or weaken tests to pass.
For high-risk work independent spec/correctness review and targeted QA when available; report
unavailable verification explicitly. Trace each critical rule to actual evidence or not verified.

## Final integration and CI regression
During implementation run targeted affected checks per ticket; do not repeat the full suite
for every small edit. After a substantive multi-ticket feature is integrated, run the project's
existing full automated regression suite and build on the combined revision in a safe environment.
Before a release, do the same for the exact candidate revision and perform required exploratory
checks. Use existing Docker/Compose or isolated test/staging setup if configured. No live data.
Existing CI should independently run its configured tests on authorized PRs/merges; inspect actual
triggers/check outcomes and the tested revision rather than assuming CI is configured or green.
Do not modify protected CI files, weaken tests, or treat a local pass as a CI pass. Report missing,
failed, skipped or unavailable suites with reasons; fix failures or record blockers before release.

## Evidence and completion
Use task CLI for implementation stage, select required command categories based on risk.
Stop hook reminds agent to finish missing checks, bounded retry, no infinite loop. If waiting
for user or blocked (unavailable dependency), mark that phase and report honestly instead.
Evidence report: rule/expected behavior, test or exploratory scenario, exact command, outcome,
revision/source fingerprint, log reference, environment, limitations and remaining unknowns.
For runtime observability evidence use actual failure scenario, response/log correlation,
redaction checks where relevant. No self-declared green without execution. For trivial edit
one sentence suffices. For ticketed work, update the same ticket with actual test/check references,
Turkish behavior descriptions (unless project explicitly uses another language), status and evidence.
Keep planned acceptance criteria separate from executed results; do not infer per-test passes from
aggregate results alone. Release only after separate explicit approval and independent CI access
controls; cannot infer approval from prototype or a completed ticket.

## Decision checkpoint, context recovery and session telemetry
Write confirmed product decisions immediately to project docs; major ADRs separately. Update
task phase and active ticket before long work; prior to compaction save any unrecorded lasting
decision, open question and next action. Hook snapshots existing state only; no AI call on
every hook. Resume from current task/spec/ticket and verify changes since last test.
Log session lifecycle + metadata only by default. Never store secret/production PII. At end
summarize task scope/risk, time, checks, failures, continuations, user approvals/avoidable
questions, escaped defects when later reported, manual review effort when reported. Do not
invent missing telemetry. Recommend incremental harness improvements, not automatic policy edits.
