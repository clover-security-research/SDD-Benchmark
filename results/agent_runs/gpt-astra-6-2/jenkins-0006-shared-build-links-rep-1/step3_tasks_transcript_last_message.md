Generated [tasks.md](specs/001-shared-build-links/tasks.md) with **35 tasks**: 25 across six user stories, five for setup and foundations, and five for cross-cutting work. Verified that every task has a checkbox, sequential ID, file path and applicable story label.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Show a customer a build | 6 | Alternate Summary and Console links while signed out. Verify each retains its scope after the creator leaves. |
| US2 · Control external access | 4 | Extend, duplicate, revoke and suspend links across sibling folders. Verify selective restoration after restart. |
| US3 · Deliver a firmware image | 3 | Resume a 1–3 GB image, compare its bytes and race two transfers for the final download slot. |
| US4 · Retry a failed device test | 4 | Inspect a failed case, change a device choice and follow the queued rerun into its build. |
| US5 · Trace release evidence | 3 | Discover a later deployment and traverse eligible evidence while unrelated and blocked builds stay inaccessible. |
| US6 · Notify a customer team | 5 | Display a provider rejection safely, then verify deferred delivery, retries and suppression after revocation. |

The **suggested MVP is phases 1–3 through US1**. It includes Console because the first story requires demonstrating isolation between two links to the same build. After US1, management, artifacts, reruns and notifications can proceed in parallel. Related-build indexing can also start then, with the full evidence journey depending on US4’s test-case projection.