Generated [Data Rooms tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261209-060037-3b9b02/specs/001-add-data-rooms/tasks.md) with **50 tasks**, including 10 shared setup, foundation, and validation tasks.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 — Room setup and lifecycle | 8 | Create a room from a shared folder, assign roles, exercise opening and closing, then delete it and verify the source files remain. |
| US2 — Bidder access | 9 | Compare group preview with visitor access and verify grant isolation, email-code sign-in, NDA acceptance, and revocation. |
| US3 — Documents and index | 8 | Compare personalized pages and download permissions, then verify numbering and visibility in PDF and XLSX exports. |
| US4 — Bidder team | 4 | Invite, promote, and remove an adviser while checking group boundaries, capacity, and final-lead protection. |
| US5 — Activity and CRM | 7 | Verify attribution and CSV output, signed deliveries, and retries through an approved receiver. |
| US6 — Instance governance | 4 | Verify disabled-by-default behavior, delegated settings, audit records, and aggregate metrics. |

The suggested MVP is **Setup, Foundation, and US1**. The checklist identifies parallel test work in every story and allows US4 to proceed alongside US3 once US2 is complete.

Verified that all 50 tasks have sequential IDs, correct story labels, and file paths, and that all 77 data-model field entries are cited. I proposed target filenames where the plan specified only directories. No extension hooks were configured.