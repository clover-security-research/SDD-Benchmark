Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/kubernetes-0001-image-verification-speckit-20261208-173323-ad7b75/specs/001-image-verification-policy/tasks.md) with 32 tasks. All entries passed checklist validation for sequential IDs, story labels, and file paths. The document includes dependencies and parallel test-authoring opportunities for each story.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Enforce signed and attested images | 8 | Admit compliant digest-pinned Pods unchanged, reject enforcing violations, and make zero outbound calls for unmatched images. |
| US2 — Stage enforcement | 4 | Submit the same violation under Audit, Warn, and Enforce, then verify timeout and recovery behavior under Fail and Ignore. |
| US3 — Manage namespace trust | 5 | Verify namespace isolation, key rotation, cache reuse and expiry, and mandatory enforcement despite tenant changes. |
| US4 — Enforce keyless build identities | 3 | Accept trusted issuer and SAN pairs with valid log evidence, and reject invalid identities, chains, or proofs. |

The remaining 12 tasks cover setup, shared prerequisites, and final verification. The suggested MVP is setup, prerequisites, and US1 with inline-key enforcement.