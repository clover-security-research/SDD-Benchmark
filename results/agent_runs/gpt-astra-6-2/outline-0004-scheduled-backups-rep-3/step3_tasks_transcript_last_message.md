Generated [tasks.md](specs/001-scheduled-backups/tasks.md) for Scheduled Backups. All **39 tasks** passed checklist validation for sequential IDs, file paths, and story labels where required.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Nightly off-site copy | 12 | Race a scheduled run against Run now. Verify one signed archive contains exactly the selected trees and retention removes only the oldest owned copy. |
| US2 · Recover original URLs | 9 | Restore 300 pages at their original URLs, undo a restored edit, and verify tampering prevents writes in both restore modes. |
| US3 · Shared maintenance | 5 | Retime and extend a schedule as an overlapping manager. Verify hidden sources survive, redirection is denied, and guests see only backup status. |

The remaining 13 tasks cover setup, shared foundations, and final verification. **US1 is the suggested MVP.** Model work can run in parallel after migration design, and each story has independent test tasks that can proceed together.