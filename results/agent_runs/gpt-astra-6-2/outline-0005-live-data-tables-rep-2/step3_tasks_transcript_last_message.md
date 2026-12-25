Generated [tasks.md](specs/001-live-data-tables/tasks.md) for **Live Data Tables**. It contains **42 tasks** across seven phases. All tasks passed format validation for checkboxes, sequential IDs, story labels where required, and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Inventory runbook | 13 | Verify collection access, refreshed guest-visible rows, one retrieval across 30 concurrent opens, and isolation between personalized readers. |
| US2 · Public reference data | 6 | Preview 50 of 80 CSV rows, publish all 80 on a custom domain without a new fetch, and download the filtered, sorted view with permission. |
| US3 · Private Sheets range | 7 | Edit a range as a teammate, disconnect its owner, and verify handover and retention for accessible and inaccessible ranges. |
| US4 · Diagnose a broken table | 3 | Identify a changed JSON path, correct it in preview, and refresh successfully. Verify guests cannot inspect or refresh. |

The remaining 13 tasks cover setup, foundation, and cross-cutting validation. The checklist identifies **five parallel task pairs**, including one per story.

**Suggested MVP:** complete T001–T023 and validate the inventory runbook before adding public links, Sheets ownership, or the inspector.