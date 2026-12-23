Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0001-compliance-export-ediscovery-speckit-20261222-200352-4276c3/specs/001-compliance-export/tasks.md) with **39 tasks**. No extension hooks were configured.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1: Operator role | 5 | Grant and revoke access; confirm compliance access works without organization admin privileges. |
| US2: Legal holds | 6 | Exercise deletion and retention with overlapping holds; confirm evidence remains preserved until the final release. |
| US3: Scoped exports | 7 | Compare filtered and unfiltered archives with known records; confirm incomplete exports never report success. |
| US4: Delivery and management | 8 | Verify webhook/S3 delivery, retries, schedules, downloads, expiry, and deletion. |
| US5: Audit and automation | 6 | Verify audit attribution/export and that credentials stay compliance-scoped and out of active sessions. |

Parallel opportunities and examples are included for all five stories. Suggested functional MVP: US1–US3; US1 establishes access, while US2 and US3 deliver preservation and export value. The 39 checklist items have sequential IDs, required story labels, and file paths. No application tests were run; this turn generated the task document only.