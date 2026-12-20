# Engineering Harness

**A lightweight, correctness-first workflow for AI coding agents.**

Engineering Harness helps small teams turn product requirements into working, verifiable software without treating every change like a large-scale system design exercise.

It combines product discovery, risk-adaptive engineering, persistent project context, and lifecycle hooks. The goal is to make AI-assisted development easier to trust through observable behavior and fresh verification evidence — not simply more generated code.

> **v0.1 — experimental.** The local harness passes 12 automated checks. Live Codex and Claude Code integration and a real product pilot are still pending.

## The problem

Coding agents can implement features quickly. The harder questions are:

- Did the agent understand the business requirement?
- Are critical invariants preserved when requests race or operations fail?
- Can the application recover from interrupted work?
- Were the relevant checks actually executed against the current source?
- Can another session continue without reconstructing the whole conversation?

The harness addresses these questions with a small, reusable process layer. Product rules, architecture decisions and evidence remain in the **product repository**, not in the harness itself.

## How it works

```mermaid
flowchart TD
    A[User request] --> B{Scope and risk}
    B -->|Small, clear change| C[Implement proportionately]
    B -->|New or uncertain feature| D[Product discovery]
    D --> E[Specification and interactive prototype]
    E --> F[Human product approval]
    F --> G[Technical design and vertical tickets]
    G --> C
    C --> H[Run relevant checks]
    H --> I{Fresh evidence?}
    I -->|Missing or failing| C
    I -->|Sufficient| J[Review and evidence report]
    J --> K[Separate release approval]
```

The full workflow is reserved for meaningful or risky changes. A copy edit does not need a prototype, architecture document, or extensive test suite.

| Principle | Practice |
| --- | --- |
| **Product-first** | Ask about user workflows, business rules and exceptions; leave routine naming and technical implementation to the agent. |
| **Risk-adaptive** | Classify scope and correctness risk independently. Two requests can violate an invariant even in a 20-user system. |
| **Evidence over claims** | Record actual command exit codes, source fingerprints and relevant test results. An old successful check does not verify changed code. |
| **Context that survives sessions** | Keep specs, tickets, consequential decisions and task state close to the product code. |
| **Minimal infrastructure** | Prefer an existing product stack or a PostgreSQL-first modular monolith; introduce extra infrastructure only for a justified need. |

## Quick start

Requires **Python 3.10+** and **Git**, plus the normal tooling for your product. The harness itself does not require a running service, Redis, RabbitMQ, or Docker. **Docker-based product projects are supported by the workflow**: keep using your project's existing Docker/Compose configuration and documented test commands.

Clone the harness beside an existing, preferably disposable, Git project:

```bash
git clone https://github.com/enisk33/enis-engineering-harness.git engineering-harness
cd your-product-repo
python ../engineering-harness/harness.py install --project . --runtime codex
```

For Claude Code, use `--runtime claude`; for both, use `--runtime both`. On Windows, use `py -3` if necessary.

The installer merges lifecycle hooks with existing runtime settings, adds a short guidance block to the relevant instruction files, and copies local workflow assets without overwriting conflicting harness files. Review the generated changes and trust the hooks in your client before running them. Hook commands use machine-local interpreter paths, so rerun the installer in a new checkout.

For an existing project, run `python .harness/harness.py compatibility` and ask the agent to review existing repo instructions, product context, ADRs and relevant skills before its first implementation. The agent records its actual review locally using `compatibility --record --note "..."`. SessionStart checks the instruction fingerprint and reminds the agent if review is missing or stale; this is not an automated semantic conflict detector. Project architecture and business rules are preserved, and material contradictions are escalated rather than silently overwritten.

Then open your coding agent in the product repo and describe the work naturally. The agent follows the workflow through the installed instructions and skills.

### Example: a group lesson booking feature

The following illustrates the task checkpoints and verification commands the agent can use. A real prototype approval must happen before the corresponding checkpoint is recorded.

```bash
python .harness/harness.py task start --id BOOKING-01 --scope S3 --risk R3 --title "Group lesson booking" --phase discovery --approval-required --require build

# After product discovery and a working prototype:
python .harness/harness.py task phase --phase prototype
python .harness/harness.py task phase --phase waiting-product

# Only after the human actually approves:
python .harness/harness.py checkpoint --kind product --note "User approved prototype"
python .harness/harness.py task phase --phase design
python .harness/harness.py task phase --phase implementation

# Example checks for a .NET product; use your own project's commands:
python .harness/harness.py run --kind build -- dotnet build
python .harness/harness.py run --kind integration -- dotnet test
python .harness/harness.py verify
python .harness/harness.py task complete
```

These commands do not generate tests or implement the feature themselves. The agent owns implementation, selects meaningful checks, and records additional required categories when they matter.

## Features

| Capability | v0.1 behavior |
| --- | --- |
| Product discovery & approval | Adapted product-focused interview, throwaway prototype guidance, explicit approval checkpoint |
| Specification & tickets | Local templates for acceptance criteria and independently verifiable vertical slices |
| Scope & risk policy | S0–S4 scope and R0–R4 risk; risk determines the needed verification, not the number of users |
| Verification | Run real commands, capture result metadata, invalidate stale evidence, continue on missing checks with a bounded Stop hook |
| Context recovery | Persist task state and decision checkpoints; snapshot at compaction and use supported recovery hooks |
| Session telemetry | Local lifecycle events, summarized durations, verification attempts and approval records |
| Guardrails | Best-effort detection of dangerous commands and protected-file edits; no autonomous release |
| Architecture guidance | Correctness, recovery, observability, clean code and appropriate data consistency, without speculative scaling |

Testing is deliberately selective. A binding business rule may warrant a realistic concurrency, rollback, idempotency, or authorization test. Cosmetic changes do not require the same checks. Reuse existing tests, avoid framework-level duplicates, and use the appropriate environment for real database behavior.

## Repository layout

```text
engineering-harness/
├── harness.py          # Installer, task CLI, hooks and evidence recorder
├── policy.json         # Risk and verification defaults
├── WORKFLOW.md         # Agent engineering workflow
├── UPSTREAM.md         # External skill references and integration status
├── skills/             # Project-local workflow skills
├── templates/          # Specification and ticket templates
├── tests/              # Harness behavior tests
└── TEST-REPORT.md      # Baseline verification and limitations
```

An installed product receives `.harness/` and the selected runtime configuration. Local session state and evidence live under ignored `.harness/local/`.

## Verify the harness

Run from this repository:

```bash
python -m unittest discover -s tests -v
```

The current baseline is **12 passing tests**, including compatibility review freshness, installer preservation and idempotence, stale-evidence invalidation, failed-check handling, bounded continuation, product approval, and representative guardrail decisions. These tests exercise local Python/Git behavior and simulated hook payloads; they do not establish live agent compatibility or the quality of another application's tests.

See [TEST-REPORT.md](TEST-REPORT.md) for the exact scope.

## Security and privacy boundaries

Hooks are guardrails, **not a security sandbox or a substitute for access control**. Their pattern matching cannot recognize every indirect script, tool, or deployment path. Use least privilege, separate production credentials, isolated test/staging data, and CI-side release protection. Never expose production credentials or real customer data to the agent.

Raw prompt storage is disabled by default. Local event metadata contains prompt hashes/lengths and task context; optional prompt capture uses best-effort redaction, not a guarantee. Test command output is displayed locally; evidence persists metadata and an output hash. Unknown telemetry remains unknown.

A successful command is not proof of a meaningful test, and a recorded checkpoint is not cryptographic proof of human consent. Independent reviews and real authorization controls remain necessary.

## Current status and next steps

- **Implemented:** portable installer, workflow/skill adaptations, local task and checkpoint state, lifecycle event handlers, evidence recording and validation.
- **Next:** pilot live hooks in Codex and Claude Code, validate Windows/shell behavior and gather real session statistics.
- **Later:** evaluate third-party skill integration, improve review and evaluation, and pilot model-based concurrency verification with Microsoft Accordant on a critical module.

External tools are not installed or executed automatically. The [UPSTREAM.md](UPSTREAM.md) catalog distinguishes inspected Matt Pocock adaptations from optional integrations and references.

## Background

Built for pragmatic AI-assisted software engineering: rapid product validation, modest infrastructure, and correctness demonstrated through evidence.

Süreç dokümanı ve referanslar (İngilizce): [WORKFLOW.md](WORKFLOW.md), [UPSTREAM.md](UPSTREAM.md).
