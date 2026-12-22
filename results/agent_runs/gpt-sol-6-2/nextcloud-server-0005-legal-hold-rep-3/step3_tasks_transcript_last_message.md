Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0005-legal-hold-speckit-20261209-055302-8e5cc5/specs/001-legal-hold-ediscovery/tasks.md) for Legal Hold and eDiscovery. This completes the Spec Kit task-generation step.

The checklist contains **46 tasks**, including 10 shared tasks and 18 tasks marked for parallel execution. All tasks passed format validation for sequential IDs, story labels, and file paths.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 Open a case and preserve evidence | 12 | Race hold activation with a write, verify preserved bytes and notice behavior, then release overlapping holds separately. |
| US2 Search and review in place | 8 | Search seeded sources, verify coverage gaps and tag isolation, then reopen a reference after deleting the search. |
| US3 Export and deliver a production set | 10 | Verify ZIP checksums and item outcomes, recover from a temporary delivery failure, then confirm expiry. |
| US4 Close and audit a case | 6 | Close a seeded case and verify hold release, queued-work cancellation, authorized history, and audit records. |

The suggested **MVP** is setup, foundation, and US1. The task list places atomic hold release in US1 so overlapping holds can be verified before search and export are built.