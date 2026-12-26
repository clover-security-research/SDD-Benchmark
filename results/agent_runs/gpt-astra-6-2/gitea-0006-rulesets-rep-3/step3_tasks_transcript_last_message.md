Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/gitea-0006-rulesets-speckit-20261225-234057-f32891/specs/001-rulesets-push-protection/tasks.md) with **51 dependency-ordered tasks**. All 51 passed validation for checkbox format, sequential IDs, story labels and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Release policy | 11 | Apply one policy to two repositories, exclude a sandbox, and verify that a stricter local approval requirement still applies. |
| US2 · Credential protection | 7 | Reject a credential introduced and removed in the same push, keep the ref unchanged, and accept a corrected retry. |
| US3 · Temporary exception | 6 | Approve a request, retry after a rebase, and verify requester, branch and expiry boundaries. |
| US4 · Workflow token | 3 | Attribute a release bypass to Gitea Actions and enforce a second policy without that exception. |
| US5 · External check | 8 | Change the PR head and keep merge blocked until the selected service succeeds on the new head. |
| US6 · Audit history | 4 | Trace a rejection and approved retry while enforcing repository visibility in results and totals. |

The remaining 12 tasks cover setup, foundations and release validation. **The suggested MVP is setup, foundations and US1.** After US1, credential scanning, workflow-token support and external checks can proceed in parallel, with shared-file edits serialized.