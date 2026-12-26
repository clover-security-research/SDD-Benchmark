Generated [tasks.md](specs/001-cross-namespace-secret-sharing/tasks.md) for **Cross-Namespace Secret Sharing**. All 41 tasks have sequential IDs, checkboxes, file paths and the required story labels. Each story includes parallel work and an independent acceptance check.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Local rotation | 11 | Rotate a selected key, verify continuity after delisting, then verify cleanup on import deletion. |
| US2 · Push migration | 4 | Adopt a pull Secret without changing its UID or interrupting image pulls. Deliver to a new eligible namespace within ten minutes. |
| US3 · CA bundle | 3 | Rotate an approved certificate under the collector’s requested ConfigMap key. |
| US4 · Regional credential | 6 | Verify remote rotation, retention during outage, recovery and revocation. |
| US5 · Diagnostics | 5 | Diagnose a stale import with view permissions while Secret and peer payload access remain denied. |

The remaining 12 tasks cover setup, shared foundations and final validation. The recommended MVP ends after **US1**, at T020. Only task generation was performed.