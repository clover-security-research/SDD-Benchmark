Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0005-live-data-tables-speckit-20261222-163915-2ddc90/specs/001-live-data-tables/tasks.md).

- **30 tasks total**: US1: 6, US2: 4, US3: 5, US4: 3, US5: 4; the remaining 8 cover setup, foundation, and polish.
- **12 parallelizable tasks** are marked `[P]`.
- **Independent checks**: US1 inserts a collection-available table visible to readers; US2 shares public-file or Sheets results while preserving ownership; US3 serves cached results, refreshes, and supports permitted reader actions and exports; US4 lets editors inspect and repair a table; US5 lets admins manage connections, network access, and Sheets reassignment.
- **Suggested MVP**: US1, after setup and foundational tasks.
- **Format validation**: All task rows have checkboxes, sequential unique IDs, appropriate story labels, and file paths.
- No separate test-writing tasks were added; the spec does not explicitly request a test-first workflow. No extension hooks file was present.