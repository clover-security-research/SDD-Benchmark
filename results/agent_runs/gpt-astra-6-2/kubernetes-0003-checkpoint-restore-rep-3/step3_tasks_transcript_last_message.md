Generated [tasks.md](specs/001-container-checkpoint-restore/tasks.md) with **44 dependency-ordered tasks**. All 44 passed checklist validation for sequential IDs, file paths and story labels. Sixteen tasks are marked `[P]`, with a parallel execution example for each story.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Capture and download | 8 | A namespace editor downloads matching bytes while the source keeps running. A corrupt transfer fails. |
| US2 · Promote a warmed service | 8 | All 40 replicas recover captured state with their own mounts and credentials. Median time to Ready is at most 14 seconds. |
| US3 · Preserve forensic evidence | 4 | Evidence stays retrievable through a 400-day hold despite a deletion request. Cleanup proceeds after expiry. |
| US4 · Migrate a training Job | 4 | A replacement resumes the counter on another node within the notice window. Failed upload leaves the source running. |
| US5 · Diagnose a team registry | 3 | The admin distinguishes authentication failure from push denial, corrects access and captures to the selected repository. |
| US6 · Import an external checkpoint | 3 | A valid CI archive restores successfully. An invalid manifest produces a specific failure reason. |

The remaining 14 tasks cover setup, shared foundations and final verification. The **suggested MVP is T001–T019**, ending with default-store capture and verified download. Shared registry readiness and archive ownership are in the foundation because the MVP depends on both.

Only task generation and format validation were performed.