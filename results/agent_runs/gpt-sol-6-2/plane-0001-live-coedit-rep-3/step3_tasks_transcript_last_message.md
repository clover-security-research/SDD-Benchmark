Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/plane-0002-live-coedit-speckit-20261127-220100-14b097/specs/001-live-coedit/tasks.md) with **44 tasks**. All tasks passed checklist format validation, and every data-model field resolves to an implementing task.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · Multiplayer | 8 | Two editors and a viewer converge, permission changes take effect, and edits survive restart. |
| US2 · Presence | 4 | Members see positions and recent activity, guests see only a count, and disconnected sessions expire. |
| US3 · Offline sync | 3 | Edits survive a client restart, merge once on reconnect, and stay queued if authorization fails. |
| US4 · Live references | 5 | Source changes update open pages, and unavailable references show a placeholder. |
| US5 · History and restore | 6 | Active and idle changes create versions, and concurrent restore preserves unaffected edits and the pre-restore state. |
| US6 · PDF export | 5 | Default and enterprise exports honor rendering-context permissions and support layout and media fallbacks. |
| US7 · Mobile catch-up | 4 | A client catches up without sockets and retains pending edits when a checkpoint requires refresh. |

The remaining nine tasks cover setup, foundation, and cross-cutting validation. Each story identifies parallel test work, such as Django contract tests alongside Live or editor unit tests.

**Suggested MVP** — Complete setup and foundation, then deliver US1. Verify concurrent editing, active permission changes, restart durability, and the existing workflow with rollout disabled.