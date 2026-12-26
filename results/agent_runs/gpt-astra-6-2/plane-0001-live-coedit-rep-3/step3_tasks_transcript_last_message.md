Generated [tasks.md](./specs/001-live-coedit/tasks.md) with **47 tasks** for Live Co-edit. The suggested MVP is **US1, multi-writer editing**, after setup and foundational work.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Shared editing | 6 | Two writers on separate Live instances converge with a reader. A restart preserves both edits. |
| US2 · Offline replay | 5 | A week-old offline edit survives restart and repeated replay. Revoked work remains visible to its author. |
| US3 · Presence | 5 | Members, viewers and guests can locate a selection while seeing only permitted identity fields. |
| US4 · Live references | 5 | Page and issue references refresh. An unavailable nested source affects only its own block. |
| US5 · Revision recovery | 5 | Restore preserves a concurrent insertion and records the immediately preceding revision. |
| US6 · PDF export | 7 | Member, Portal and Vault exports preserve layout and show only audience-authorized content. |
| US7 · Mobile catch-up | 4 | Interrupted HTTP batches resume without gaps and return a stable empty result when current. |

The remaining **10 tasks** cover setup, shared foundations and final validation. **22 tasks** are marked parallelizable, with a parallel execution example for every story. Offline replay can be built alongside presence and enabled after it, preserving the specified rollout order.

Validated all 47 checklist entries for sequential IDs, phase-appropriate labels and file paths. Only the task-generation step was performed.