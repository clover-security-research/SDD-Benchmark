Generated and validated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0006-directory-sync-speckit-20261224-222754-d30baa/specs/001-directory-sync/tasks.md) for Directory Sync. It contains **39 dependency-ordered tasks**, including 17 marked for parallel work. All 39 have sequential IDs, checkboxes, file paths and the required story labels.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Offboard a leaver | 8 | Interactive access ends across eligible workspaces within 60 seconds. A transferred integration uses its new owner’s permissions, and an untransferred credential expires at day 14. |
| US2 · Prepare a joiner | 7 | A new user reaches assigned content from two devices before linking SSO. An existing email match retains its account, and an email change invalidates the old welcome link. |
| US3 · Delegate management | 6 | A delegate connects a provider and updates role mappings. Roles converge within one minute, and revoking the grant blocks the next management request. |
| US4 · Diagnose a failed sync | 6 | Filtered detail and JSON export agree across pages, preserve non-secret fields, mask credentials and stay within the workspace. |

The remaining 12 tasks cover setup, shared prerequisites and release validation. **Recommended MVP:** phases 1–3, demonstrating offboarding end to end with seeded accounts and a configured connection. Each story has parallel test-writing opportunities. US1 also separates session termination from integration handover enforcement.