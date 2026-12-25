Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0005-legal-hold-speckit-20261224-221903-09ab85/specs/001-legal-hold-ediscovery/tasks.md) for **Legal Hold and eDiscovery**. It contains **49 tasks** across eight phases, including nine shared setup, foundation, and validation tasks.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Open a confidential case | 5 | Compare case visibility and team permissions across owner, guest, unrelated manager, and admin sessions. |
| US2 · Preserve a custodian’s files | 11 | Recover exact bytes under overlapping holds, verify notice visibility, and confirm cleanup after final release. |
| US3 · Find and review evidence | 7 | Account for incomplete sources, distinguish search snapshots from live items, and verify case-local tags. |
| US4 · Produce and deliver a collection | 11 | Reconcile 50,000 natives with the load file, recollect by reference after result deletion, and verify delivery receipts. |
| US5 · Close and account for a matter | 6 | Confirm closure stops collection and reminders while preserving history and unexpired downloads. |

**Suggested MVP:** Setup, foundation, and US1 deliver confidential case management. US2 is the first increment that preserves evidence.

Each story identifies tests that can be written in parallel. The three delivery adapters can also proceed independently once their shared transport is ready. All 49 checklist entries were validated for sequential IDs and file paths, with story labels on story tasks. No implementation or other Spec Kit step was run.