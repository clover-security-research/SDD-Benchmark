Generated [tasks.md](./specs/001-image-verification-policy/tasks.md) with **34 dependency-ordered tasks**. All 34 passed checklist-format validation, including sequential IDs, story labels where required, and file paths. Only the task-generation step was performed.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Enforce signatures and provenance | 9 | Admit qualifying pinned images unchanged and deny failing images in direct Pods, controller-created Pods, and container updates. |
| US2 · Roll out with evidence | 4 | Compare Audit, Warn, and Enforce for the same violation, then verify outage reporting and recovery. |
| US3 · Rotate delegated trust | 4 | Rotate one namespace’s key within the cache lifetime and verify that only its decision changes. |
| US4 · Trust a build identity | 4 | Verify that a private trust profile requires a valid chain, log proof, and matching issuer and subject from the same entry. |

The remaining 13 tasks cover setup, shared foundations, and final verification. **The suggested MVP is setup, foundation, and US1** with inline keys and `failurePolicy: Fail`. Each story identifies a pair of test or fixture tasks that can run in parallel.