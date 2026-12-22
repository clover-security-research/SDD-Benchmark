Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0001-support-desk-speckit-20261208-154517-fe25be/specs/001-support-desk/tasks.md) with 42 tasks. All tasks passed checklist validation for sequential IDs, story labels, and file paths. The data-model field citations also passed validation.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Email intake and threading | 6 | Exchange mail with a staged requester, verify reference-based replies, and rerun conversion without changing references. |
| US2 · Agent workflow | 6 | Reply from an agent’s secondary address, post private notes through both channels, and verify sidebar fields and first-response credit. |
| US3 · Customer portal | 5 | Invite by CC, sign in and reply, then remove the participant and verify access is revoked for their session and direct file URLs. |
| US4 · Solve, transcripts, and ratings | 6 | Compare staff and customer PDFs, verify duplicate-solve handling, submit a rating, and test replies before and after closure. |
| US5 · Shared macros | 8 | Compare macro effects across all four entry points and verify that revoking a group grant prevents subsequent grants. |
| US6 · Linked files | 4 | Verify approved downloads, size and destination limits, private failure notes, and retry timing. |

Seven tasks cover setup, shared prerequisites, and release acceptance. The plan identifies parallel work within every story and allows linked-file retrieval work to overlap with macro implementation once portal file access is defined.

The suggested first MVP is **US1 plus setup and foundational tasks**.