Generated [tasks.md](./specs/001-agent-self-enrollment/tasks.md) for **Agent Pools & Self-Enrollment**. All 40 tasks passed checklist-format validation, including sequential IDs, story labels where required, and file paths. Only the task-generation step was performed.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Delegate a fleet | 10 | Boot a prepared VM, start a matching build within 60 seconds, and verify delegated settings on the next host. |
| US2 · Issue and retire credentials | 6 | Race two hosts for one token use, then verify revocation preserves an existing connection until removal. |
| US3 · Discover capacity and route builds | 5 | Verify label routing, utilization, and permission-filtered JSON and XML exports. |
| US4 · Admit inventory-approved hosts | 5 | Verify approval, refusal, and timeout behavior while unrelated enrollments continue. |
| US5 · Rebuild, promote, and retire hosts | 5 | Preserve history through rebuild and transfer, then verify retention across restart. |

The remaining nine tasks cover setup, foundations, and final qualification. **17 tasks are marked for parallel execution**, with examples for each story.

**Suggested MVP:** Complete setup, foundations, and US1. Its delivery gate is a delegated maintainer taking a prepared machine from boot to its first matching build.