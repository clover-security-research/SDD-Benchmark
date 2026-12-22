Generated and validated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0003-job-promotion-speckit-20261209-014714-e668c4/specs/001-job-bundle-promotion/tasks.md). It contains **31 tasks**, including 14 shared tasks and parallel execution examples for all five stories. Every task passed checklist format validation, and every data-model field has a citation in an implementing task.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Linked promotion | 4 | Preview and update an existing job while preserving build state and authorized secrets. |
| US2 · Portable bundle | 2 | Migrate a nested folder and verify rollback when the final item fails. |
| US3 · Protected destinations | 5 | Reject self-approval, require fresh review after source changes, and record both actors. |
| US4 · Source handoff | 3 | Verify target authorization and require an explicit Apply. |
| US5 · Release tooling | 3 | Verify API-token attribution and a pending request for protected destinations. |

The suggested MVP is the shared foundation plus US1 on an unprotected destination. The task list follows specification order for the P1 stories and uses the existing acceptance scenarios for verification.