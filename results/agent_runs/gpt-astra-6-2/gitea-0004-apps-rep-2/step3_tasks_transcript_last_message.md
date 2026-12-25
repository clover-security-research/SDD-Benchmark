Generated [tasks.md](specs/001-gitea-apps/tasks.md) with **39 dependency-ordered tasks** for Gitea Apps. All 39 passed checklist validation for sequential IDs, applicable story labels and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Registration | 6 | Register ReleaseDesk, verify its seat-free bot identity and rotate its signing keys. |
| US2 · Installation access | 7 | Narrow access from twelve repositories to one, publish as the bot and suspend one installation while another continues. |
| US3 · User delegation | 4 | Publish as the engineer on a writable repository, verify denial on a read-only repository and revoke consent. |
| US4 · Events and checks | 6 | Verify signed delivery for a selected repository and require the publishing app’s successful check on the current head. |
| US5 · Vendor registration | 4 | Preview a manifest with a redirected logo, confirm it and verify concurrent redemption yields one credential bundle. |
| US6 · Oversight | 4 | Approve a change for one installation, suspend the app site-wide and reconcile operator reports. |

The remaining **8 tasks** cover setup, shared foundations and release verification. **US1 is the suggested MVP.** After registration works, installation access and vendor registration can proceed in parallel. The task list also identifies parallel work within each story.

Only the task-generation step was performed. The acceptance checks are criteria for the implementation step.