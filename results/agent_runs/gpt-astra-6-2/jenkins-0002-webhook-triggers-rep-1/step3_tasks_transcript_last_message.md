Generated [tasks.md](specs/001-inbound-webhook-triggers/tasks.md) for **Inbound Webhook Triggers**. It contains **36 tasks** across eight phases. All tasks passed format validation for checkboxes, sequential IDs, applicable labels and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Build once for a matching push | 8 | Concurrent and post-restart duplicates start one build. A filtered push records the ref and unmatched pattern. |
| US2 · Dispatch across services | 5 | Two targets receive their declared parameters under the original owner. Revoking Build on one target skips it. |
| US3 · Diagnose and retry | 5 | A reader sees masked evidence. An authorized retry creates a linked attempt under current permissions. |
| US4 · Return deploy results | 4 | After both builds finish, a callback retry delivers the same aggregate report without restarting either build. |
| US5 · Convert a remote trigger | 3 | Both the converted webhook and the original trigger work with the existing token, and the audit identifies the converter. |

The remaining 11 tasks cover setup, shared foundations and final verification. **15 tasks** are marked parallelizable, with a parallel execution example for each story.

The suggested **MVP is setup, foundation and US1**, ending with the signed-push, duplicate and restart checks. Only the task-generation step was performed.