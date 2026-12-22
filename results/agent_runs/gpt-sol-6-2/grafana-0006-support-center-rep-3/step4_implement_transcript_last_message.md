Implemented Support Center behind the opt-in `supportCenter` flag. It includes org and instance bundles, a redacted diagnostics viewer, revocable share links, and signed recipes with trusted publishers.

Backend and frontend builds passed, along with the SQLite, PostgreSQL, and MySQL integration tests, seven Jest tests, and three Playwright stories. In the two-replica fixture, all 20 bundles finished within 60 seconds. The longest took 2.38 seconds.

**46 of 47 tasks are complete.** [T047](/data/tmp/ec2-user/agent_worktrees/grafana-0009-support-center-speckit-20261209-031227-a9110d/specs/001-support-center/tasks.md:97) remains open for the 13.5 preview, 13.6 GA rollout, and preview pilot measurements. All changes are in the working tree.