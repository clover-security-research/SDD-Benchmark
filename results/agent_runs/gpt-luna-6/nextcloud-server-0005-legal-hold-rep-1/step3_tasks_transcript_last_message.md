Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0005-legal-hold-speckit-20261222-140308-9e5a83/specs/001-legal-hold-ediscovery/tasks.md).

- **Total:** 53 tasks — US1: 8, US2: 9, US3: 10, US4: 9, US5: 5.
- **Parallel opportunities:** Setup (T002–T003); case and admin UI (T014–T015); custodian service and UI (T020, T024); search adapter and review tags (T029, T032); destination service (T041).
- **Independent checks:** US1: verify case visibility, membership, ownership transfer, and admin inspection. US2: verify notices, silent holds, preserved content, and overlapping holds. US3: verify search completion states, reference resolution, and tags. US4: verify export contents, access, destination safety, and delivery status. US5: verify closure, read-only history, and preservation cleanup after the final hold.
- **Suggested MVP:** US1, followed by US2 for preservation functionality.
- **Format:** All 53 tasks have sequential IDs, required labels, and file paths; format check passed. No extension hooks were configured.

The plan recommends a maintainer discussion ticket before implementation because this feature spans multiple subsystems.