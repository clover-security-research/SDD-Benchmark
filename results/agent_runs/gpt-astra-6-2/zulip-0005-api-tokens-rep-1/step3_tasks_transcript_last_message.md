Generated [tasks.md](specs/001-api-tokens-apps/tasks.md) for **API tokens & connected apps**. It contains 43 dependency-ordered tasks. All 43 passed validation for checklist syntax, sequential IDs, story labels, and file paths.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Project access | 10 | Verify two-channel reads and live updates, send-only CI access, expiry, and continued full-key access. |
| US2 · Connect an app | 6 | Reject stale consent, disclose the credential to exactly one claimant, and preserve it through an approved expansion. |
| US3 · Escalated approval | 5 | Notify each approver, verify the app acts as the approver, and confirm a declined request yields no credential. |
| US4 · Rotation | 6 | Switch credentials without interruption, enforce the overlap cutoff, and deliver one failure notification after retries. |
| US5 · Offboarding | 6 | Revoke both credential generations immediately and verify admin visibility through the retention window. |

The remaining 10 tasks cover setup, shared prerequisites, and final verification. **13 tasks** are marked for parallel execution, with examples for every story.

The suggested MVP is **setup, foundation, and US1**. Its release checkpoint requires channel isolation across both stored messages and live delivery while existing full-key clients continue working.