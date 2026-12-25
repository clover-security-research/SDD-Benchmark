Generated [tasks.md](specs/001-container-checkpoint-restore/tasks.md) with **48 tasks**. All 48 passed checklist validation for sequential IDs, phase-appropriate story labels and file paths. The list identifies 16 parallelizable tasks across seven stories.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Diagnostic capture | 8 | An editor downloads a digest-matching archive while the source keeps serving. |
| US2 · Capture policy | 3 | Every capture purpose returns `PolicyNever` for a protected Pod, with zero archives written. |
| US3 · Forensic retention | 5 | Evidence remains downloadable through an attempted early deletion and is removed after the 400-day hold expires. |
| US4 · Warm rollout | 8 | All 40 replicas resume the saved cache with destination-provided resources. |
| US5 · Job migration | 5 | A replacement resumes the saved step on another node. Failed upload leaves the source running until preemption. |
| US6 · Registry diagnosis | 4 | Invalid credentials produce `AuthFailed`. Corrected credentials restore `Ready` on the next successful probe. |
| US7 · CI import | 3 | An external archive restores without recapture and survives until its last reference is deleted. |

The remaining 12 tasks cover setup, shared foundations and final verification. The suggested MVP is **US1 after the foundation**, validated end to end on a disposable cluster. Only task generation and document validation were performed.