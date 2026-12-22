Generated [Support Center tasks.md](/data/tmp/ec2-user/agent_worktrees/grafana-0009-support-center-speckit-20261209-030413-c98906/specs/001-support-center/tasks.md) with **42 tasks**, including 12 for shared setup, foundations, and cross-cutting work. I verified that all entries have sequential IDs, exact file paths, and story labels where required. The plan identifies 19 tasks that can run in parallel.

| Story | Tasks | Independent verification |
|---|---:|---|
| US1 · Org diagnostics | 9 | Create, inspect, and download a bundle in a two-org fixture. Verify cross-org access is denied. |
| US4 · Instance workflows | 5 | Verify legacy downloads and automation after upgrade, then check encrypted archive access. |
| US2 · Sharing | 6 | View and download a bundle over 25 MB while signed out. Verify link limits, fixed expiry, and revocation across replicas. |
| US3 · Signed recipes | 10 | Verify and apply a recipe, observe logging restoration and bundle output, and confirm invalid recipes have no effects. |

I placed US1 first as the MVP and gave US4 its own P1 phase. No extension hooks were configured. Only the task-generation step was performed.