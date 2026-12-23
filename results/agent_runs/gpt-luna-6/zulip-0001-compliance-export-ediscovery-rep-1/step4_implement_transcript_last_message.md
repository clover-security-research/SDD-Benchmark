Implemented all **39 tasks** in `specs/001-compliance-export/tasks.md`; none remain unchecked. The working tree contains the uncommitted implementation.

The feature adds gated compliance exports, append-only audit records, custodian roles and holds, archive and delivery workers, destination controls, scheduling, retention protections, API documentation, and an archive inspection command. The production export/import guide explains how to use the workflow.

**Validation:** the compliance tests passed (22), the full retention suite passed (25), and the import/export plus retention suites passed (68). OpenAPI validation, migration checks, Django system checks, `git diff --check`, and Ruff lint and formatting checks passed. The full lint command is blocked at gitlint because this worktree lacks `refs/remotes/upstream/main`.

No commit or push was made.