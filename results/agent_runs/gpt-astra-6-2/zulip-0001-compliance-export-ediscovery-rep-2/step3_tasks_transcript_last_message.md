Generated [tasks.md](./specs/001-compliance-export-ediscovery/tasks.md) with **44 dependency-ordered tasks**. Only the task-generation step was performed.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Delegate authority | 4 | Grant and revoke access using existing credentials while ordinary permissions stay unchanged. |
| US2 · Preserve evidence | 9 | Verify evidence survives deletion, retention expiry and account removal until the final overlapping hold is released. |
| US3 · Reconstruct a conversation | 9 | Reconcile a clean import against known source records and files. Verify missing evidence fails the job. |
| US4 · Deliver evidence | 10 | Confirm a callback fetch and two consecutive MinIO intervals across a transfer failure, with no gaps or duplicate confirmations. |
| US5 · Reconstruct the audit trail | 3 | Reconstruct one realm’s actions after bundle disposal and distinguish link issuance from completed downloads. |

The remaining nine tasks cover setup, shared foundations and final verification. Each story has a pair of test tasks that can run in parallel.

The suggested MVP is **delegated authority through US1**. US3 is the first milestone that produces an importable evidence bundle. Verified sequential IDs, checklist formatting, story labels, file paths and design links. No task-generation hooks were configured.