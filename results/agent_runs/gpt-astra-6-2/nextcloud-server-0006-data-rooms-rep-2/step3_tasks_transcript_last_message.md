Generated [tasks.md](./specs/001-data-rooms/tasks.md) for Data Rooms. It contains **50 tasks**: 39 across five user stories and 11 for setup, shared prerequisites, and final validation. All 50 have sequential IDs, checkboxes, file paths, and the appropriate story and parallel-work labels.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Open the existing deal folder | 10 | Convert each supported folder, transfer ownership, and verify that files and grants survive closure and reopening. |
| US2 · Admit a bidder | 10 | Compare Draft preview with the admitted bidder’s view, verify NDA gating, and revoke access during a session. |
| US3 · Read and cite a document | 7 | Verify recipient marks on every page and confirm shared citation numbers and group-specific paths in PDF and XLSX exports. |
| US4 · Manage advisers | 4 | Invite, promote, and remove advisers as a lead. Verify immediate revocation and isolation from other groups. |
| US5 · Follow diligence in the room and CRM | 8 | Check attributed activity and CSV durations, then confirm delivery of all five CRM event types through a temporary receiver failure. |

The **suggested MVP is US1 plus its prerequisites**. US3 and US4 can proceed in parallel after US2. Each story also identifies test tasks that can run concurrently. The acceptance checks are planned implementation work.