Generated [tasks.md](specs/001-gitea-apps/tasks.md) with **41 tasks**. All tasks passed checklist validation for sequential IDs, labels and file paths. No extension hooks were configured.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Release bot | 13 | Publish as the bot on a selected repository. Verify the same token cannot access an excluded repository or write an issue. |
| US2 · Installation controls | 6 | Suspend one installation across REST, Git HTTP, LFS and packages while a second installation continues working. |
| US3 · Delegated releases | 5 | Publish as the consenting engineer on a writable repository, verify “via ReleaseDesk” attribution and deny publication on a read-only repository. |
| US4 · Manifest registration | 4 | Preview a local logo, confirm once and verify only the first code exchange returns credentials. |
| US5 · Events and checks | 6 | Verify selected-repository delivery and redelivery, then confirm that a failed required check blocks merge until it passes. |

The remaining seven tasks cover setup, shared foundations and release verification. The Git HTTP, LFS and package adapters can proceed in parallel once the shared access policy is ready. Each story also includes a parallel execution example.

**MVP:** US1 is the smallest demonstrable increment. The plan gates the first partner beta on both US1 and US2 so owners can stop an installed bot across every supported access surface.