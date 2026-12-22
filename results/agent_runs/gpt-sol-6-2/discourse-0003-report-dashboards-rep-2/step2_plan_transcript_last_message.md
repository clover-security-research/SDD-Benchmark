Completed the Spec Kit planning step for Report Dashboards. Spec Kit reports `001-report-dashboards` as the feature branch identifier. The Git checkout is detached at `b69b9c02e63`.

- [Implementation plan](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261208-234809-e063d9/specs/001-report-dashboards/plan.md)
- [Research and design decisions](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261208-234809-e063d9/specs/001-report-dashboards/research.md)
- [Data model](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261208-234809-e063d9/specs/001-report-dashboards/data-model.md)
- [Interface contract](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261208-234809-e063d9/specs/001-report-dashboards/contracts/dashboard.md)
- [Validation guide](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261208-234809-e063d9/specs/001-report-dashboards/quickstart.md)

The design uses Data Explorer’s existing runner, stores results for dashboard reads, and checks current permissions before each view, download, or delivery. I recorded planning decisions including a five-minute delivery grace period for stale results and how to handle ambiguous email handoffs. The Spec Kit constitution is an unfilled template, so the plan uses the repository’s Discourse guidelines for its design checks.

Only planning artifacts were created.