Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0005-api-tokens-speckit-20261222-205818-d92230/specs/001-api-tokens-connected-apps/tasks.md).

It contains **46 tasks**: 7 foundational, 36 across the user stories, and 3 polish tasks. Story counts: US1 8, US2 7, US3 5, US4 5, US5 6, US6 5. No separate setup tasks were needed for this initialized repository.

- **Parallel opportunities:** Some tests and client work can proceed alongside backend work after API shapes are agreed. US1, US2, and US6 can start after the foundation; US3 depends on US2, and US4 depends on US1 and US2.
- **Independent criteria:** US1 verifies scope and channel limits plus one-time secrets; US2 verifies approval, one-time claim, and disconnect; US3 verifies elevated approval and additional access without replacing the secret; US4 verifies the 24-hour overlap and secure delivery retries; US5 verifies policy, oversight, activity, and revocation; US6 verifies legacy compatibility and eligibility restrictions.
- **Suggested MVP:** US1, with US6 legacy-key regression checks.
- **Format validation:** All tasks have checkboxes, sequential IDs, appropriate labels, and file paths. No extension hooks were configured.