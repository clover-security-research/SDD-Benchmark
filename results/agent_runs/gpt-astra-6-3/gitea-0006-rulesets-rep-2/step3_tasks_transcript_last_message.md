Generated [tasks.md](specs/001-rulesets-push-protection/tasks.md) for **Gitea Rulesets and Push Protection**.

**55 tasks** across nine phases, including 28 parallelizable tasks.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Fleet protection | 9 | Verify inheritance, exclusions and cumulative enforcement |
| US2 — Blocked pushes | 6 | Detect secrets in intermediate commits and accept clean retries |
| US3 — Temporary exceptions | 7 | Verify approval, repeated use and expiry |
| US4 — Authorized automation | 4 | Distinguish workflow credentials from ordinary contributors |
| US5 — Partner checks | 9 | Reject stale verdicts and require fresh success |
| US6 — Decision tracing | 7 | Verify filtered visibility, audit and retention |
| Setup, foundation and polish | 13 | Cross-cutting prerequisites and release validation |

**Recommended MVP:** T001–T018, covering setup, shared infrastructure and US1.

All 55 tasks passed checklist-format validation. The document includes dependencies, parallel execution examples, model-field citations and incremental delivery guidance.

The external 40-pattern detector catalog remains a documented beta release dependency. No implementation or other Spec Kit steps were performed.