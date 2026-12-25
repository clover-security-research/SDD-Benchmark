Generated [tasks.md](specs/001-image-verification-policy/tasks.md) with **34 tasks**. All checklist entries passed validation for sequential IDs, applicable labels and file paths. Each story includes a pair of test tasks that can run in parallel.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Signed builds and provenance | 7 | Admit compliant images unchanged, reject violations across all container types, and verify zero registry reads without a binding. |
| US2 · Staged rollout | 5 | Compare Audit, Warn and Enforce responses, audit events and metrics. Verify Fail and Ignore under one request-wide timeout. |
| US3 · Tenant key rotation | 6 | Verify isolation across two namespaces and enforce a rotated key on the first evaluation that observes it. |
| US4 · Build identity | 4 | With public egress disabled, accept the approved workflow and reject incorrect identities, untrusted chains and invalid proofs. |

The remaining 12 tasks cover setup, shared foundations and final validation. **Suggested MVP:** complete T001–T017 and validate inline-key enforcement with `TestAdmission`. Only task generation was performed.