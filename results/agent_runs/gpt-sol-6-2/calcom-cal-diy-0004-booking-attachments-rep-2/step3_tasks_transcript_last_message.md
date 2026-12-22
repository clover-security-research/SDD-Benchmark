Generated [Booking Attachments tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0004-booking-attachments-speckit-20261209-004935-43746c/specs/001-booking-attachments/tasks.md) with **35 tasks**. All tasks passed checklist format validation for sequential IDs, phase-appropriate labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 — Send files while booking | 8 | Submit a required file and download the original as host. Verify import retry and seat isolation. |
| US2 — Deliver pre-read resources | 4 | Book without an Attachments question and verify the resource appears immediately and in the first email. |
| US3 — Review, update, and reuse files | 5 | Replace, remove, and reuse files with the expected identity, ownership, and timing checks. |
| US4 — Receive file information in existing workflows | 4 | Verify scoped emails, calendar descriptions, and signed webhooks after creation, changes, and rescheduling. |
| US5 — Inspect and reclaim storage | 4 | Inspect and delete files as an administrator, verify content access is denied, and run retention cleanup. |

The remaining 10 tasks cover setup, shared foundations, and final validation. The checklist identifies parallel work for each story, including question settings, source policy, and content delivery in US1.

**Suggested MVP:** Complete setup, the shared foundation, and US1. US2 is the next P1 increment. I used the specification’s acceptance scenarios and quickstart for verification. Only `tasks.md` was added.