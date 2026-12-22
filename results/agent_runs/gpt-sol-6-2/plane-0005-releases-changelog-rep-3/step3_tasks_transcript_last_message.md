Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0011-releases-changelog-speckit-20261208-225426-bb4465/specs/001-releases-public-changelog/tasks.md) with 42 dependency-ordered tasks. Verified sequential IDs, checklist syntax, story labels, and file paths for every task.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Cross-project authoring | 6 | Paste 46 valid references, verify picker scope and guest denial, then transfer ownership and check CI permissions. |
| US2 · Release notes | 6 | Edit a shared note from outside its project, verify both activity histories, reorder sections, and stage images. |
| US3 · Review and publication | 8 | Approve, preview, schedule, cancel, and retry publication while checking embargo and duplicate prevention. |
| US4 · Public changelog | 6 | Browse public pages and RSS, exercise subscription consent and email retries, then verify corrections and archival. |
| US5 · Customer widget | 7 | Compare audience visibility, rotate the embed key, and verify unread state, reactions, and Intake feedback. |

Nine tasks cover setup, foundations, and cross-cutting validation. Each story has parallel unit and contract test tasks. US4 and US5 test work can also overlap once publication primitives are available.

The suggested MVP is US1 after setup and foundations. Proposed filenames for new modules follow the plan’s existing app boundaries. Only `tasks.md` was generated.