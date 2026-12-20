---
name: production-gate
description: Assess release readiness without performing or authorizing production deployment.
---
Review critical requirements, actual tests against the release source, independent review,
isolated staging evidence, applicable recovery, migrations, security and observability.
Use harness release-check as one local signal only. No production credentials, migration,
deployment or publishing; only explicit human authorization and external CI may release.
Do not modify CI protections. Report unknowns or blockers; product approval is not release approval.

Before naming a release candidate ready, require actual full existing automated regression and
build evidence on its exact source plus independently configured CI results when applicable.
Report unavailable or failed suites explicitly; never modify CI protections or skip failing tests.
