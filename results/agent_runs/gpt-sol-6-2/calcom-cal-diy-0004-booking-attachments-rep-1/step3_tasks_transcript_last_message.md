Generated [Booking Attachments tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0004-booking-attachments-speckit-20261209-004602-964606/specs/001-booking-attachments/tasks.md) with **36 tasks**. All tasks passed checklist validation for sequential IDs, story labels, and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Send files when booking | 9 | Submit an upload and a link, then verify retry behavior, seat isolation, and the first-email deadline. |
| US2 · Review, update, and reuse files | 4 | Replace a file under the same number, reuse an earlier file under a new number, and verify access restrictions. |
| US3 · Deliver pre-reads automatically | 4 | Confirm pending and paid bookings receive resource copies that survive removal of the original. |
| US4 · Distribute the attachment list | 4 | Compare recipient emails and calendars, then verify signed webhook payloads and link revocation. |
| US5 · Manage storage privately | 3 | Verify operator inventory privacy, deletion, updated totals, and expiry with the feature flag disabled. |

The remaining 12 tasks cover setup, foundation, and cross-cutting verification. The dependency graph identifies parallel work in storage and permissions, booking input, participant mutations, resource UI, delivery, and operator cleanup.

**Suggested MVP** is setup, foundation, and US1. The task plan places first-email timing in US1, resource email rendering in US3, and the remaining delivery formatting in US4.