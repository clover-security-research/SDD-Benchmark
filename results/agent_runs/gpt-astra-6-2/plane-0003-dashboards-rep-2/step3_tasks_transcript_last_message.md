Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0003-dashboards-speckit-20261225-133937-7da315/specs/001-workspace-dashboards/tasks.md) with **52 tasks** across eight phases. All tasks passed checklist validation for sequential IDs, applicable story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Build and read a report | 10 | Owner sees eight items and guest sees three, in either opening order. Exports match each viewer’s scope, and presentation retains the saved filters. |
| US2 · Maintain and reuse | 5 | An editor selects owner projects but sees only permitted results. A guest duplicates the board and edits the copy independently. |
| US3 · Display an external metric | 8 | A permitted source displays its value and unit. A failed refresh preserves the last reading and restricts diagnostics to editors and owners. |
| US4 · Email a snapshot | 8 | Two inboxes receive identical owner-visible figures. After one recipient unsubscribes, Send now reaches only the other. |
| US5 · Publish and withdraw | 8 | Signed-out pages, embeds, and downloads show aggregates. Withdrawal blocks the next request, including previously cached results. |

The remaining **13 tasks** cover setup, shared foundations, and cross-cutting validation. **The suggested MVP is Phases 1–3**, ending with US1’s two-profile acceptance check. Each story includes parallel test work, and digest delivery and publication can proceed independently once the shared reporting foundation is available. Only task generation was performed.