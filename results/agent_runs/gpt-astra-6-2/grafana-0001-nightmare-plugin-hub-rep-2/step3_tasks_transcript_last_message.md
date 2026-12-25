Generated [tasks.md](specs/001-plugin-hub/tasks.md) for **Private Plugin Catalog & In-App Provisioning**. It contains 40 tasks. All 40 passed checklist validation for sequential IDs, applicable labels, and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Publish for review | 8 | Submit two versions and verify that a separate curator can compare the evidence and approve each version independently. |
| US2 · Install across stacks | 11 | Install public and private panels, verify fleet opt-in behavior, and confirm another account cannot read or install the private release. |
| US3 · Install a configured data source | 6 | Preview the settings, install once, and run a dashboard query without entering or exposing the credential. |
| US4 · Update around a pin | 5 | Verify that only the unpinned stack advances, unpin to catch up, and confirm a failed update preserves the prior eligible version. |

The remaining 10 tasks cover setup, shared prerequisites, and final validation. **The suggested MVP is setup, foundation, and US1** (14 tasks). US2 adds the first runnable installation. After US2, template provisioning and pin management can proceed in parallel. Each story also identifies test tasks that can run concurrently.

Only the task-generation step was performed.