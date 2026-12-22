Generated [Booking Attachments tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0004-booking-attachments-speckit-20261209-004950-29f5a4/specs/001-booking-attachments/tasks.md) with **35 tasks**. All tasks passed checklist format validation for sequential IDs, applicable story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Send files when booking | 7 | Submit a required PDF and share link. Verify import failure handling, host visibility, and isolation across 40 seats. |
| US2 · Deliver event resources | 4 | Verify five resources appear on paid and pending bookings and in their first emails. Replace a resource and confirm earlier copies remain available. |
| US3 · Find and manage booking files | 4 | Verify attendee edits before start, verified reuse across hosts, host removal, and denial for unrelated credentials. |
| US4 · Keep booking communications consistent | 5 | Create and reschedule bookings, then change a file. Verify recipient-scoped emails, calendar descriptions, and signed webhooks. |
| US5 · Manage storage without reading files | 3 | Verify an unaffiliated admin can inspect storage totals and delete a file, with old links revoked and bytes reclaimed after physical deletion. |

The other 12 tasks cover setup, shared foundations, and release validation. The suggested MVP is **US1 after setup and foundation**. The task list identifies parallel work for every story, including question configuration alongside import transport, and email, calendar, and webhook projections after reschedule support.