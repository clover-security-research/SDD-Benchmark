Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0005-legal-hold-speckit-20261209-051700-b3531c/specs/001-legal-hold-ediscovery/tasks.md) for Legal Hold and eDiscovery. All **48 tasks** passed checklist format validation for sequential IDs, phase-appropriate labels, and file paths.

| Story | Tasks | Independent test |
| --- | ---: | --- |
| US1 · Private case workspace | 6 | Add guest counsel, transfer ownership, and verify access across roles. |
| US2 · Preserve and release evidence | 11 | Exercise overlapping holds, destructive file operations, notices, expiry, and final cleanup. |
| US3 · Search and review | 9 | Simulate an incomplete source and reopen a reference after overwrite and deletion. |
| US4 · Export and delivery | 11 | Verify a ZIP from a 50,000-reference selection and test delivery retry, revocation, and expiry. |

The remaining 11 tasks cover setup, shared prerequisites, and final validation. The checklist identifies parallel work within each story, including contract tests, regression tests, and implementation in separate files.

**Suggested MVP** is setup, foundation, and US1. The checklist treats proposed class and migration filenames as implementation choices to verify against repository conventions.