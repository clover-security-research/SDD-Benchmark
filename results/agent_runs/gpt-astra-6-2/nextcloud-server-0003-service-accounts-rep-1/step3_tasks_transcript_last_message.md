Generated [tasks.md](./specs/001-service-accounts/tasks.md) for **Service Accounts**. It contains **47 tasks**. All have sequential checklist IDs and file paths, and all 35 story tasks have the corresponding story label.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Team account | 11 | A manager grants and removes folder access, then revokes one token while another keeps working. |
| US2 · Migration | 7 | Existing DAV clients survive conversion, interactive login fails, and disabling the account stops both clients. |
| US3 · Pairing | 4 | Three devices compete for two places and receive exactly two credentials. Five wrong guesses close a separate code. |
| US4 · Fleet rotation | 7 | A receiver acknowledges a retried delivery, activating the replacement and immediately invalidating the old credential. |
| US5 · Ward copier | 6 | A verified recipient scans and reprints from the five newest files. Switching users removes access to the previous selection. |

The remaining **12 tasks** cover setup, foundation and release validation. **13 tasks** are marked for parallel work, including separate contract and integration tests for every story.

The suggested MVP is **setup, foundation and US1**. It delivers the first independently testable workflow from delegated account creation through token revocation. Only the task-generation step was performed.