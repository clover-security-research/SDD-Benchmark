Generated [tasks.md](specs/001-service-accounts/tasks.md) for **Service Accounts & Keyless Pipeline Access**. It contains 33 tasks. All have sequential IDs, checkboxes and file paths, and all 23 story tasks have the appropriate story label.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Static script access | 7 | Deploy in a granted folder, deny access to a sibling, then withdraw Build and verify the next CLI operation is denied. |
| US2 · Trusted pipeline access | 9 | Build from both mirrors, handle 256 eligible jobs within one minute, and use the original token after restart. |
| US3 · Pull-request checks | 3 | Verify GitHub and GitLab pull requests receive only the explicit validation rule’s scope and lifetime. |
| US4 · Exchange diagnostics | 4 | As a folder reader, identify a branch mismatch and simulate a correction without issuing a credential or publishing an edit. |

The remaining 10 tasks cover setup, shared prerequisites and final integration. **Phases 1–3 are the suggested MVP**, ending with US1’s static-access check. After US2, pull-request enforcement and reader diagnostics can proceed in parallel.

Only the task-generation step was performed.