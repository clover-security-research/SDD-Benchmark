Generated [tasks.md](./specs/001-booking-attachments/tasks.md) for **Booking Attachments**. It contains **42 tasks**: 28 across five user stories and 14 for setup, shared infrastructure, and release validation. All 42 passed format checks for sequential IDs, checkboxes, applicable story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Send a document | 10 | Compare the organizer’s download with the original, reopen an imported file after its source disappears, and verify attribution across seats. |
| US2 · Receive the workbook | 5 | Open the workbook from the first paid or pending-confirmation booking email and verify that replacing the master preserves the booked copy. |
| US5 · Reclaim storage privately | 4 | Delete a file as a nonparticipant admin, verify organizer and instance totals, and confirm content access is denied. |
| US3 · Maintain and reuse files | 5 | Reuse a file across hosts with contributor proof, replace the copy independently, and verify attendee edits close at the meeting start. |
| US4 · Deliver inventory to integrations | 4 | Verify signed create, change, and reschedule notifications, then check that removal revokes a previously delivered link. |

**Suggested MVP:** Setup, foundation, and US1 deliver the resume handoff end to end. The plan identifies parallel work for every story. US5 can also start immediately after the foundation using seeded inventory. Only task generation was performed.