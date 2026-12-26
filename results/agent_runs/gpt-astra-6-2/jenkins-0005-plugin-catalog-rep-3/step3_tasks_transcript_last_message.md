Generated [tasks.md](specs/001-plugin-catalog/tasks.md) with **48 tasks** for Plugin Catalog & Self-Service Plugin Requests. The suggested MVP is **T001–T021**, from controller setup through a two-Steward request and a verified post-restart installation.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Scheduled installation | 13 | Two distinct approvals produce one queued install. Jenkins drains running builds and confirms the plugin loaded after restart. |
| US2 · Delegated maintenance | 4 | Seeded entries survive re-enablement. A Steward can queue an allowed upgrade, and patch tracking selects 3.4.1 over 3.5. |
| US3 · Internal repository | 5 | A verified private site supplies the internal build and its next compatible patch. |
| US4 · Vendor request | 5 | The requester can correct a failed preview, select one plugin and install the reviewed artifact. |
| US5 · Approval history | 4 | An auditor can trace two distinct sign-offs, the intervening edit and the resulting installation in one export. |
| US6 · Rollback | 4 | Immediate backup restore and scheduled site-based recovery both confirm the restored version after restart. |

The remaining **13 tasks** cover setup, shared foundations and final validation. **18 tasks** are marked parallelizable, with an execution example for each story.

Validated all 48 checklist entries for sequential IDs, applicable labels and file paths, and verified citations for every data-model field. Only the task-generation step was performed.