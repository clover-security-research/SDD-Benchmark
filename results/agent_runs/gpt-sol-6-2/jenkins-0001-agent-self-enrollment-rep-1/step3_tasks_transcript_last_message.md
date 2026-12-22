Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/jenkins-0001-agent-self-enrollment-speckit-20261208-174054-74499b/specs/001-agent-pool-enrollment/tasks.md) with **32 tasks**. All entries passed checklist validation for sequential IDs, phase-appropriate labels, and file paths. No extension hooks were configured.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 — Boot a machine and run a build | 7 | Bootstrap over HTTPS, run matching Freestyle and Pipeline builds within 60 seconds, and verify unlabeled work stays queued and a spent token is rejected. |
| US2 — Delegate pool operations | 7 | Verify administrator, maintainer, and reader access across two pools, including revocation, removal by token, and pool deletion. |
| US3 — Rebuild, promote, and retire agents | 2 | Verify identity and workspace survive re-enrollment, authorized moves update both pools, and retention honors Keep. |
| US4 — Apply admission rules during scale-out | 5 | Verify hook decisions and failure policies, independent enrollment during a stalled hook, and consistent accounting under contention. |

The remaining 11 tasks cover setup, shared prerequisites, and cross-cutting verification. The checklist marks parallel work within each story, including enrollment parsing and scheduling, CLI and export projections, identity reuse and retention, and admission parsing and hook settings.

**Suggested MVP** is Setup, Foundation, and US1 with a preconfigured pool. I proposed filenames for new components and derived field citation names from the data model’s prose definitions.