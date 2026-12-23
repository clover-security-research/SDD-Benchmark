Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0004-service-accounts-speckit-20261222-065641-494251/specs/001-service-account-access/tasks.md).

- **Total:** 35 tasks. Story counts: US1 8, US2 10, US3 6, US4 3, US5 2.
- **Parallel work:** Independent model tasks in US1 and US2; principal/build-cause work in US3; history and rule-tester work in US4; deletion and import-preview work in US5.
- **Independent criteria:** US1 verifies scoped static-token access and disable/re-enable behavior; US2 verifies a matching exchange succeeds and an unmatched one fails; US3 checks authorization and attribution across API and CLI paths; US4 checks protected history and non-issuing rule tests; US5 checks immediate retirement and reviewed migration without modifying the original user.
- **MVP:** US1, after setup and foundational work.
- **Format:** All 35 tasks passed checklist, ID sequence, and file-path validation. No test-writing tasks were added because the spec does not explicitly request them.
- **Hooks:** Skipped; `.specify/extensions.yml` is absent.