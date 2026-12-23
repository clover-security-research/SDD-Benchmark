Implemented the Plugin Catalog across permissions, JCasC configuration, request approvals, private sources, previews, queued installs and rollbacks, audit history, and accessible UI. All 30 tasks are checked off in [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0005-plugin-catalog-speckit-20261222-070534-643e05/specs/001-plugin-catalog/tasks.md).

**Validation passed:** Maven core build and Checkstyle, 5 catalog Java tests, 44 browser tests, `corepack yarn build`, `corepack yarn lint`, Jelly XML parsing, and `git diff --check`. Webpack reported bundle-size recommendations, but the build completed.

Changes remain uncommitted in the working tree.