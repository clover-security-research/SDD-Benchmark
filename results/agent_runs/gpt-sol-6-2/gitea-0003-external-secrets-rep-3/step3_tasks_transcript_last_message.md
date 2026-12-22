Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0006-external-secrets-speckit-20261127-211615-b118f1/specs/001-actions-external-secrets/tasks.md) with **43 dependency-ordered tasks**. Validated sequential IDs, checklist formatting, story labels, file paths, and data model citations. The plan identifies 20 parallelizable tasks, with examples for each story.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Trusted secret delivery | 13 | Run a reusable workflow with two inputs and verify masked, correctly attributed values and separate stored-secret behavior. |
| US2 · Authorization boundaries | 3 | Compare allowed and denied attempts, including concurrent jobs and fork reruns. Verify Gitea-denied attempts make zero provider calls. |
| US3 · Rotation and leases | 7 | Rotate or revoke within 60 seconds and verify fresh resolution, renewal, expiry, and cleanup. |
| US4 · Vault passthrough | 4 | Verify allowed reads succeed, out-of-scope reads and writes fail, and credentials are released at termination. |
| US5 · Observability | 6 | Compare successful, denied, and unreachable runs against sanitized audit, health, and job summaries. |

**Suggested MVP** starts with US1, including verified repository and environment authorization and a compatible runner. Run the US2 boundary checks before widening pilot access. Only the Spec Kit task-generation step was performed.