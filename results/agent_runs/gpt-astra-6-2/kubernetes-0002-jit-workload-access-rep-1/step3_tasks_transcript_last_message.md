Generated [tasks.md](./specs/001-jit-workload-access/tasks.md) with **42 dependency-ordered tasks**. All tasks passed checklist validation for sequential IDs, phase-appropriate story labels and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Production shell | 10 | Pending access and self-approval fail. Independent approval enables an ordinary kubectl shell within two minutes. |
| US2 · Session limits and replay | 6 | Two clients race for one slot. Exactly one opens, and a viewer can replay its recording. |
| US3 · Amend and end access | 5 | Routine edits preserve an open shell. Termination rejects new sessions immediately and closes existing ones within 30 seconds. |
| US4 · Node diagnostics | 5 | Team approval requires both placement and delegation. A separately authorized cluster approver can approve host access. |
| US5 · Web terminal | 4 | One credential follows an approved extension, shares the session budget and loses access after narrowing or termination, including across restart. |

The remaining 12 tasks cover setup, shared prerequisites and cross-cutting work. Each story includes a parallel work example. US4 and US5 can proceed independently once the common streaming lifecycle is complete.

**Suggested MVP:** setup, foundation and US1. The plan’s Alpha release blocker is explicit in T007: after a crash, the implementation must distinguish an accepted upstream command from a connection that never opened. Only the task-generation step was performed.