Generated [tasks.md](specs/001-service-accounts/tasks.md) with **43 tasks**. All tasks have sequential IDs, checkboxes, file paths and the appropriate story labels. Fifteen are marked for parallel work.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Ownership | 8 | A delegate creates an account. Its manager changes group access while direct shares persist. |
| US2 · Credentials | 8 | Conversion preserves existing app passwords and files. Scoped tokens enforce read-only access, and revoking one leaves its siblings working. |
| US3 · Pairing | 5 | Three devices race for two slots. Exactly two receive credentials. Five incorrect entries close a fresh code. |
| US4 · Delivery | 7 | Receiver acknowledgement completes rotation. A 24-hour outage ends credential access and triggers one failure notice. |
| US5 · Scanning | 6 | Two people alternate at one copier. Each can preview and reprint only their own files. |

The remaining **9 tasks** cover setup, shared foundations and final verification. The suggested MVP is **US1 after setup and foundation**. Once US2 is complete, pairing, delivery and scanning can proceed independently. Only the task-generation step was performed.