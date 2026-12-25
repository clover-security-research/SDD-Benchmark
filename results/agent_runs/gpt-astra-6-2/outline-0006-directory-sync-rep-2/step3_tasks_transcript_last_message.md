Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261225-131014-f26448/specs/001-directory-sync/tasks.md) with **46 dependency-ordered tasks** for Directory sync.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Offboarding | 9 | Unassign once across three workspaces. Verify interactive access ends within 60 seconds, documents survive, and credential handover expires at day 14. |
| US2 · Onboarding | 7 | Open one welcome link on two devices, then verify first SSO sign-in links to the same account. |
| US3 · Roles and groups | 8 | Remove the higher-ranked group and verify local role and collection access update immediately while sibling roles stay intact. |
| US4 · Delegated management | 7 | As a delegated member, rotate a token, change a mapping and export matching failures. Revoke delegation and verify immediate denial. |

The remaining 15 tasks cover setup, shared foundations and release qualification. **The suggested MVP is setup, foundation and US1**, demonstrated with existing accounts and credentials. Each story includes a pair of test tasks that can run in parallel.

Validated all 46 checklist entries for sequential IDs, phase-appropriate story labels and file paths. No extension hooks were configured.