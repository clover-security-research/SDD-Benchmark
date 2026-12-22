Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261209-020550-d51918/specs/001-job-bundle-promotion/tasks.md) with **37 dependency-ordered tasks**. All tasks passed checklist validation for sequential IDs, story labels where required, and explicit file paths.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 Linked promotion | 6 | Promote an authorized job, preserve its target build state, and verify scope and revocation controls. |
| US2 Bundle export and import | 5 | Migrate 312 nested jobs and verify hierarchy, secret handling, and credential warnings. |
| US3 Protected review | 6 | Require a distinct authorized reviewer and verify that changed source content triggers fresh review. |
| US4 Source handoff | 3 | Load a preview after target sign-in and explicit confirmation, then reject replay. |
| US5 Automation | 2 | Verify API-token apply, attribution, permission denial, and protected review routing. |

The remaining 15 tasks cover setup, shared infrastructure, and release validation. Parallel work includes codec and migration coverage, web and CLI review interfaces, and handoff and automation coverage.

**Suggested MVP** is the shared foundation plus US1. The task list uses the plan’s 200 MiB default and records that choice explicitly.