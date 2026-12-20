# v0.1 baseline verification
Ran `python -m unittest discover -s tests -v` against temporary local Git repos.
All 12 tests passed. Tests exercise a real subprocess and Git content fingerprint with
controlled fixture commands (not product tests).

- Install with existing AGENTS guidance and hook settings: preserve/merge, idempotent.
- Compatibility review: requires initial review, records actual agent review stamp, ignores ordinary
  code edits, detects updated project instructions and reminds on SessionStart.
- Existing altered policy: fail without overwriting.
- Trivial work: no mandatory test matrix.
- S4 approval phase: missing approval rejected; explicitly simulated checkpoint unlocks.
- Stop: two bounded continuation responses, then incomplete; no completion without evidence.
- Discovery/blocked: no forced implementation continuation.
- Source edits: invalidate prior evidence; new successful execution restores validity.
- Failed latest check: green evidence no longer sufficient.
- Selected concurrency category: require that category, not unrelated integration check.
- Guards: reject example production deployment/migration, protected CI edits, secret access;
  allow ordinary test command.
- Lifecycle/metadata: snapshot, recovery record, session summary and no raw prompt/tool args.

Not verified: live Codex/Claude hook dispatch and UX, native Windows shell, actual application
test quality and external skill installations. No production or staging resources accessed.
No deployment authorization can be inferred from this result.
