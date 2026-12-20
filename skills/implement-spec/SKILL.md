---
name: implement-spec
description: Implement an agreed specification by managing dependency-aware vertical tickets, selective delegation, safe integration and independent verification.
---

Read the relevant sections of .harness/WORKFLOW.md, approved spec, actual project architecture,
ADRs and active ticket graph. Use native agent/PR capabilities only when available and authorized;
do not introduce a separate orchestration service or custom agent definitions.

## Route by scope and risk

- Small, clear changes: the main agent can implement directly; no forced worktree or PR.
- Multi-ticket work: the main agent is the integration owner. Identify ready tickets whose
  genuine blockers have completed and decide whether work is safely parallelizable.
- Delegate parallel tickets only when their write scopes and contracts are independent.
  Serialize overlapping modules, API/schema contracts, migrations, shared invariants and other
  high-conflict changes. Two tickets can conflict semantically even in different files.
- If subagents or isolated worktrees are unavailable, implement sequentially. Never pretend
  independent review or parallel execution occurred.

## Implementer handoff

Give each worker only the ticket, relevant rule/acceptance IDs, spec/ADR/API references, blockers,
allowed change scope, expected working branch/base revision, and necessary verification.
Each worker owns its vertical slice end to end, including relevant application code, tests and
actual evidence. Return changed files, commit/diff, acceptance results and open issues.
No unapproved product choices, production access, deployment, unrelated refactors or changes to
another worker's branch. Keep useful existing conventions. Use independent reviewer/QA for risk
that merits it; request read-only review and do not assert enforced read-only access unless available.

## Integrate and detect conflicts

Use isolated branches/worktrees for concurrently delegated code changes; each starts from the
appropriate integration base. Keep one integration owner and merge ready changes in dependency
order. Do not merge a stale diff blindly. Inspect existing working changes and overlapping
paths/contracts; preserve user work, no destructive reset or automatic force-push.

- Git conflicts: inspect `git status` and the conflicting diff, resolve against the agreed spec/ADR
  and intended behavior. Do not simply choose ours/theirs or overwrite another agent's work.
- Semantic conflicts: re-read affected invariants and contracts, migration compatibility and
  shared state; GitHub does not prove correctness. Run relevant combined regression/integration
  checks on the actual merged source. Do not mark green from worker-only evidence.
- If a remote PR workflow is configured and authorized, use draft PRs or one integration PR
  with ticket references and evidence. GitHub may expose merge conflicts; do not rely on it as
  the sole detector. Existing branch protections, user approval and harness push restrictions
  still apply. If publishing is blocked, prepare the local branch/PR summary for the user to
  push; do not bypass safeguards. No remote PRs for trivial work unless requested.
- Escalate only unresolved product/architecture decisions or inaccessible/conflicting work.
  No endless correction loop: report blocked work and evidence honestly.

## Finish

Check all relevant tickets against the original spec. After substantive multi-ticket integration,
run build and the project's existing full automated regression suite against the integrated revision
in a safe test environment; targeted per-ticket green checks are not sufficient. Verify the configured
CI result separately if a PR/merge is authorized. Missing/failed checks remain unverified. Close only
genuinely verified ticket work and update Turkish acceptance/evidence descriptions by default.
Independent reviewer checks the integrated diff and critical rules; QA exercises relevant real
user flows when supported. Return a short report of implemented tickets, integration conflicts
and resolutions, actual current checks, and unresolved risks. Product approval is not release
approval; no automated deployment.
