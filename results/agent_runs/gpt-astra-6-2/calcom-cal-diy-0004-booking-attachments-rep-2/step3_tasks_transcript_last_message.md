Generated [tasks.md](./specs/001-booking-attachments/tasks.md) for Booking Attachments. It contains **35 tasks**: 25 across five user stories and 10 for setup, shared infrastructure, and final verification. All tasks have sequential IDs, checkboxes, file paths, and the appropriate story and parallel-work labels.

| Story | Tasks | Parallel work | Independent acceptance check |
|---|---:|---|---|
| US1 · Send a document | 8 | Question settings, upload staging, link import | Download byte-identical device and link submissions after removing the remote original. |
| US2 · Receive a pre-read | 5 | Resource management and email rendering | Open a workbook from the first pending-booking email and verify that replacing the original preserves the old booking’s copy. |
| US3 · Maintain booking files | 6 | File mutations, signed webhooks, calendar descriptions | Replace and reschedule one seat’s file, then verify its number, visibility, count, and revocation after removal. |
| US4 · Reuse a submission | 3 | Ownership verification and reuse input | Reuse across hosts with proof, delete the source, and retrieve the independent copy. |
| US5 · Reclaim storage privately | 3 | Admin inventory and retention cleanup | Delete a file as a nonparticipant admin and verify storage totals without gaining content access. |

**Suggested MVP:** Complete setup, foundation, and US1 behind the feature flag. The first checkpoint demonstrates that a recruiter can retrieve a resume submitted by either supported intake method. Only the task-generation step was performed.