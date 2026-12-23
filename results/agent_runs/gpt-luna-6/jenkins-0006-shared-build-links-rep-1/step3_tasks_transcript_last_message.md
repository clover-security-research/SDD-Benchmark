Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0006-shared-build-links-speckit-20261222-071644-7bdaf8/specs/001-shared-build-links/tasks.md).

- **Total:** 40 tasks. Setup: 1; foundational: 4; US1: 9; US2: 8; US3: 9; US4: 6; polish: 3.
- **Independent checks:** US1 verifies anonymous, scoped access; US2 verifies selected content, resumable downloads, and reruns; US3 verifies delivery and revocation; US4 verifies policy changes take effect on the next request.
- **Parallel work:** UI, automation, and CLI adapters can proceed separately after the shared service; US3 and US4 can proceed in parallel after the foundations.
- **Suggested MVP:** Setup, foundations, and US1.
- **Format validation:** All 40 tasks use checklist format, sequential IDs, required story labels, and file paths. No tests were run.
- The spec requests eight locales without naming them; the task list records a concrete locale selection. No extension hooks were configured.