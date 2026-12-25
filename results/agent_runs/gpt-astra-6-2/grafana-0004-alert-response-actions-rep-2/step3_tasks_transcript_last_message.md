Generated [tasks.md](specs/001-alert-response-actions/tasks.md) for **Alert Response Actions**. All 40 tasks passed checklist validation for sequential IDs, applicable labels and file paths. Eleven tasks cover shared setup, foundations and release verification.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Restart the affected worker | 13 | Two workers across two firing episodes produce exactly four correctly targeted launches on three replicas. |
| US2 · Approve a production rollback | 6 | Two distinct eligible approvals trigger one rollback. Duplicate votes, rejection and expiry produce no additional launch. |
| US3 · Silence from a notification | 6 | Opening a link leaves the alert unchanged. Signed-out confirmation applies the displayed operation once, and disabling buttons invalidates old links. |
| US4 · Diagnose a failed run | 4 | A folder Viewer can find the failed and corrected runs from all three history views and export credential-safe curl. |

**Suggested MVP:** setup, foundations and US1. Each story identifies tests that can be developed in parallel. After US1, history work can proceed alongside approval and notification work.