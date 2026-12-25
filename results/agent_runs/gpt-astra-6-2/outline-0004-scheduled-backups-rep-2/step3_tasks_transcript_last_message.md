Generated [tasks.md](specs/001-scheduled-backups/tasks.md) for **Scheduled Backups**. All 48 tasks passed checklist validation for sequential IDs, file paths, and story labels where required.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Keep an off-site copy | 16 | Back up two collections, inspect the archive in the customer bucket, and verify retention removes only the oldest owned copy. |
| US2 · Recover a collection without breaking links | 11 | Restore edited, trashed, and missing pages at their original URLs while preserving newer pages. Verify tampered archives cause no writes. |
| US3 · Share responsibility for scheduled copies | 5 | Verify overlapping managers can maintain a schedule, backups continue after the creator leaves, and guests can see the last successful backup on readable collections. |

The remaining 16 tasks cover setup, shared foundations, and release validation. The suggested **MVP is phases 1–3**, ending with an independently verified off-site copy. Model tasks can run in parallel after the migration task, and recovery and delegation can proceed concurrently after US1.