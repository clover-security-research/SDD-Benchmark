Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0002-export-migration-speckit-20261222-200352-b28470/specs/001-workspace-vault/tasks.md).

It contains **42 tasks**: US1: 8, US2: 8, US3: 6, US4: 4, US5: 4; the remaining 12 cover setup, foundation, and polish.

**Independent test criteria**

- **US1:** Verify an encrypted export includes live data and assets, excludes soft-deleted data, supports resume, restricts access to members, records downloads, and rejects duplicate active manual exports.
- **US2:** Verify scheduled backups reach their destination, credentials stay protected, retention expires correctly, and unsafe or unavailable destinations fail safely.
- **US3:** Verify restore preserves identifiers, clone remaps them, authorization is enforced, and content, assets, memberships, and roles are restored without partial writes on conflicts.
- **US4:** Verify supported transformations run in order; altered archives, invalid directives, and unsafe manifests are rejected before target changes.
- **US5:** Verify public HTTPS archives can be restored through the shared import checks; unsafe, oversized, or unavailable sources fail without target changes.

Parallel work is identified for setup, independent tests, separate archive/client modules, destination adapters and serializers, and transformation/remote-fetch modules once their prerequisites are met.

**Suggested MVP:** Setup, foundation, and US1. All 42 task lines passed checklist-format validation, with sequential IDs, required story labels, and file paths. No implementation tests were run.