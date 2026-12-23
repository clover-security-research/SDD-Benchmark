Implemented the Live Data Tables feature and marked all tasks complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/outline-0005-live-data-tables-speckit-20261222-163642-41fc0e/specs/001-live-data-tables/tasks.md). The work includes managed connections, cached tables, Google Sheets authorization and author retention, sharing, diagnostics, downloads, exports, and feature controls.

Verification passed: 36 focused tests, TypeScript, production build, and changed-file Oxlint with warnings only. OAuth tests used a mocked Google token exchange; a live Google account flow wasn’t run. The production build reported large-chunk warnings.

Changes remain uncommitted in the working tree.