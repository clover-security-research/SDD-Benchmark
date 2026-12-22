Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/discourse-0004-moderation-appeals-speckit-20261208-235451-cb4a64/specs/001-moderation-appeals/tasks.md) with 45 dependency-ordered tasks. Verified sequential IDs, checklist formatting, story labels, and file paths.

| Story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Member appeals | 10 | A suspended member signs in, files with evidence, and can follow the case while ordinary forum access remains restricted. |
| US2 · Guest notice appeals | 6 | A guest files from a No action outcome email and must verify again after 30 days. |
| US3 · Independent review | 9 | An eligible reviewer shortens a suspension, the original decision-maker is excluded, and the shared record protects staff identities. |
| US4 · Representatives | 4 | A representative joins through a forwarded private invitation. A public reference alone grants no access. |
| US5 · Reporting | 6 | Public rows and CSV match for the same filters, and admins can export with publication disabled. |

The remaining 10 tasks cover setup, shared foundations, and rollout validation. Each story identifies parallel work, including contract and acceptance test authoring.

I scoped the first demonstrable MVP to US1 plus the shared foundation, with production activation gated on all three P1 stories and the remedy and privacy acceptance checks. Only the Spec Kit task-generation step was performed.