---
name: evidence-report
description: Present concise natural-language results with executed checks, actual evidence, and unresolved risks.
---
Read the active ticket/spec and relevant .harness/local/evidence.jsonl entries. Match each
critical rule to verifiable behavior, check command, exit status and source fingerprint.
Check real environment/test execution; exit 0 alone is not sufficient. Distinguish failed,
not run, skipped and not applicable. Summarize observability/recovery/security when relevant.
Mark independent review unavailable if not done. Use a short report for simple changes.

For ticketed work, write the evidence back to the ticket itself in Turkish by default unless an
explicit project language preference overrides it. For each relevant acceptance criterion, link the
actual test/check, Turkish description of its verified behavior, observed status (Geçti/Kaldı/
Çalıştırılmadı/Uygulanamaz), and evidence reference. Do not invent test names or per-test outcomes.
If runner output only gives an aggregate result, report that limitation.
