Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0002-access-requests-speckit-20261222-034358-e0a0fa/specs/001-access-requests/tasks.md).

There are **51 tasks**: 8 for US1, 8 for US2, 7 for US3, 4 for US4, 6 for US5, and 7 for US6. The remaining 11 cover setup, foundation, and polish.

**Independent test criteria**

- **US1:** Submit a resource request from a valid link, get it approved, and verify access; unknown targets and disabled cross-organization requests are rejected.
- **US2:** Verify one- and two-approval decisions, Grafana and Slack actions, decision history, and notifications.
- **US3:** Verify expiry, revocation, and extension remove or update only grant-owned access while preserving independent access.
- **US4:** Verify confirmed on-call requests receive access within one minute, while lookup failures remain pending for human review.
- **US5:** Verify team and role requests reach the correct approval home and approved grants follow their allowed duration.
- **US6:** Verify administrators can configure policies and settings, with inheritance, constraints, feature gates, and policy history enforced.

Parallel work is identified for separate resource definitions, story test files, backend and frontend work, and independent team and role grant adapters. The suggested MVP is **Setup + Foundational + US1**.

Format validation passed: all tasks use checkboxes and sequential IDs, story tasks have story labels, and every task names a concrete file path. No extension hooks were registered.