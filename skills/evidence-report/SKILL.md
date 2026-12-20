---
name: evidence-report
description: Present concise natural-language results with executed checks, actual evidence, and unresolved risks.
---
Read the active ticket/spec and relevant .harness/local/evidence.jsonl entries. Match each
critical rule to verifiable behavior, check command, exit status and source fingerprint.
Check real environment/test execution; exit 0 alone is not sufficient. Distinguish failed,
not run, skipped and not applicable. Summarize observability/recovery/security when relevant.
Mark independent review unavailable if not done. Use a short report for simple changes.
