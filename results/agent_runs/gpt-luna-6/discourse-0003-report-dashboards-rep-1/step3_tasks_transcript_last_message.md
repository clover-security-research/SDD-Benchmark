Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0003-report-dashboards-speckit-20261222-001643-e9ef1a/specs/001-report-dashboards/tasks.md).

- **Total:** 40 tasks: US1 8, US2 8, US3 5, US4 5, US5 6; plus 1 setup, 3 foundational, and 4 polish tasks.
- **Independent criteria:** US1 verifies members see ordered tiles and stored results without running reports; US2 verifies scheduled delivery and recipient controls; US3 verifies share links and CSV access stop after expiry, revocation, or lost authorization; US4 verifies approved-host embeds in light and dark schemes; US5 verifies import reproduces valid dashboards and leaves data unchanged on errors.
- **Parallel work:** Snapshot and dashboard services can proceed alongside each other; frontend work can proceed alongside backend work once payloads are agreed. After US1, US2–US5 can proceed independently.
- **Suggested MVP:** Setup, foundation, then US1.
- **Format:** All 40 tasks have sequential IDs, checkboxes, required story labels where applicable, and file paths. No test-writing tasks were added. No extension hooks were registered.