Generated [tasks.md](specs/001-agent-self-enrollment/tasks.md) for **Agent Pools & Self-Enrollment**. It contains **42 tasks**, including 15 marked for parallel execution. All tasks passed checklist validation for sequential IDs, applicable labels and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Delegate a fleet and run its first build | 13 | Bootstrap an agent, run matching Freestyle and Pipeline jobs, keep an unlabeled job queued and verify reader visibility. |
| US2 · Issue and retire credentials | 5 | Race two enrollments for one use, identify the winner in Activity and verify revocation and default rotation. |
| US3 · Admit inventory-approved machines | 6 | Verify that ready approvals finish during a delayed decision, denials preserve token uses and Test Hook leaves membership unchanged. |
| US4 · Rebuild, promote and retire a machine | 6 | Refresh at capacity, move with source authorization and verify retention for offline, kept and reconnected agents. |

The remaining 12 tasks cover setup, shared foundations and final validation. **The suggested MVP is phases 1–3 through US1**, ending with a delegated machine running its first matching build. Acceptance checks are documented for the implementation step.