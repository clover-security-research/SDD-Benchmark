Generated [tasks.md](specs/001-agent-self-enrollment/tasks.md) for **Agent Pools & Self-Enrollment**. It contains 39 tasks across eight phases. All 39 passed checklist-format validation for sequential IDs, applicable labels and file paths. Only the task-generation step was run.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Delegate a fleet | 10 | A prepared VM starts a matching build within 60 seconds. Unrestricted work stays queued, and unauthorized edits fail. |
| US2 · Manage credentials | 4 | Two installers race for one use. Exactly one succeeds. Rotation, revocation and selective removal preserve unrelated agents. |
| US3 · Rebuild or promote a host | 5 | A verified host retains its identity and workspace across rebuild and transfer. A failed move preserves its source membership. |
| US4 · Apply inventory policy | 6 | Approved labels appear, refusals consume no use or capacity, and a fast lookup finishes ahead of a slow one. |
| US5 · Discover capacity | 4 | A reader sees consistent capacity, utilization and authorized data in the UI and JSON/XML exports. |

The remaining 10 tasks cover setup, shared foundations and final validation. **The recommended MVP is phases 1–3**, ending with US1’s first-build check. Each story includes a parallel execution example, and the dependency section identifies shared files whose edits need to be sequenced.