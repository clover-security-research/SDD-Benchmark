Generated [tasks.md](specs/001-live-coedit/tasks.md) for **Live Co-edit**. All 42 tasks passed checklist validation for sequential IDs, story labels and file paths. Only the task-generation step was performed.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Shared editing | 7 | Two editors on separate Live instances and a reader converge after restart. Presence respects each viewer’s permissions. |
| US2 · Offline editing | 5 | Desktop and mobile recover week-old edits exactly once after an interrupted reconnect. Revoked edits remain locally recoverable. |
| US3 · Live references | 5 | Open and newly joined readers see updated sources. Restricted or cyclic references show a placeholder. |
| US4 · History and restore | 5 | Restoring an earlier version preserves a concurrent paragraph and prior history. |
| US5 · PDF export | 6 | Every PDF page matches its audience’s fixture. A template timeout permits a default-layout retry. |
| US6 · Mobile catch-up | 4 | A reader resumes an interrupted batch without gaps and receives an empty result when current. |

The remaining 10 tasks cover setup, shared prerequisites and release validation. Each story includes a pair of test tasks that can run in parallel.

**Suggested MVP:** Complete T001–T014, enabling multiplayer editing first and presence second. Validate convergence across two Live instances and recovery after an acknowledged edit before advancing to offline editing.