Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0002-folder-feeds-speckit-20261224-213214-05a2b3/specs/001-folder-feeds/tasks.md) for **Add from Link and Folder Feeds**. It contains **46 tasks** across eight phases, including 11 setup and foundation tasks and four final validation tasks.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · One-off import | 8 | Import a PDF twice, leave Files, and verify both copies and completion notices. A failed import leaves no partial file. |
| US2 · Scheduled report | 7 | Refresh changed content, then identical content. The shared file keeps its ID and gains exactly one previous version. |
| US5 · Administrator controls | 5 | Verify host policy, creator-specific transfer limits and a redacted audit record. |
| US3 · Team maintenance | 7 | Edit a source using saved credentials, verify takeover after creator access loss, and confirm pause on the fifth consecutive failure. |
| US4 · Pipeline trigger | 4 | Submit an override followed by an empty request. Verify the saved name returns and an invalid signature queues nothing. |

**Suggested MVP:** Complete setup, foundation and US1 through T019. US5 precedes the P2 stories because the specification assigns administrator controls P1 priority.

All 46 tasks passed checklist validation for checkbox format, sequential ID, story label placement and file path. The checklist identifies parallel test work for every story. Partner Appendix A was unavailable, so its fixtures remain an explicit acceptance follow-up.