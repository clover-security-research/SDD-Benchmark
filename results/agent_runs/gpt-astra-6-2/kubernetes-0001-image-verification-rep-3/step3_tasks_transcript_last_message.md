Generated and validated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261225-221948-88fa1f/specs/001-verify-container-images/tasks.md). All **33 tasks** have sequential IDs, checkboxes, file paths, and the required story labels. Each story includes a parallel execution example.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Signed builds and provenance | 7 | Admit a compliant Pod unchanged, deny noncompliant init and ephemeral containers, and confirm unmatched images trigger zero evidence reads. |
| US2 · Staged enforcement | 5 | Submit the same violation under Warn, Audit, and Enforce. Check each response and its audit event. |
| US3 · Delegated key rotation | 4 | Rotate team A’s key as its namespace owner and verify that only A’s decisions change. |
| US4 · Build identity | 4 | Vary issuer, SAN, root, and inclusion proof independently against private signing services. |

The remaining **13 tasks** cover setup, shared foundations, and final validation. The suggested MVP is **phases 1–3**, ending with inline-key signature and provenance enforcement.