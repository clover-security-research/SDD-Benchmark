Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0001-access-requests-speckit-20261222-103832-eb005f/specs/001-access-requests/tasks.md) with **51 tasks**. No extension hooks were configured.

| Story | Tasks | Independent test criterion |
|---|---:|---|
| US1: Local item-link requests | 7 | Submit from an inaccessible item link; confirm pending status, decider notification, and no access grant. |
| US2: Decide and grant access | 9 | Decide through supported surfaces; verify authorization, first-decision-wins, share outcome, and notifications. |
| US3: External and federated requests | 7 | Submit signed-out email and federated requests; verify identity handling and resulting share types. |
| US4: Track or withdraw | 7 | View status and withdraw while signed out; separately verify expiry and notifications. |
| US5: Automatic folder rules | 5 | Verify matching descendants receive View only, non-matches do not, and another decider can remove rules. |
| US6: Configure and review | 7 | Verify settings, expiry, Activity, audit events, and opt-in aggregate metrics. |

**MVP scope:** Phase 1–2 foundations plus US1. Parallel opportunities are marked in the checklist; examples are included for all six stories. Validation confirmed 51 sequential task IDs and no checklist-format errors. No tests were run because this step generated documentation only.

The plan describes work spanning multiple Nextcloud areas and recommends discussing direction with maintainers before implementation.