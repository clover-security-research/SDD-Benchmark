Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/zulip-0006-message-review-speckit-20261222-211005-27a1b0/specs/001-message-review/tasks.md).

- **44 tasks total**, with sequential IDs and valid checklist formatting.
- **By story:** US1: 6, US2: 9, US3: 11, US4: 3, US5: 7. The remaining 8 are setup, foundational, or polish tasks.
- **Independent checks:** US1 verifies policy and reviewer configuration; US2 checks held-message status and privacy; US3 checks queue access, handoff, approval, and rejection; US4 checks channel-scoped trust; US5 checks classifier verdicts and failure handling.
- **Parallel work:** Backend and frontend test tasks can run alongside each other in US1, US2, US3, and US5. US5 implementation can proceed alongside US3/US4 after US1 and US2.
- **Suggested first usable MVP:** US1–US3, so held messages can be configured, managed, and resolved.

No extension hooks were configured. Format validation passed; I did not run implementation tests.