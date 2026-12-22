Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0004-offboarding-handover-speckit-20261209-004148-98cf96/specs/001-offboarding-handover/tasks.md) with **57 tasks**, including 17 for setup, shared prerequisites, and final verification. All tasks passed checklist validation for sequential IDs, story labels, and file references.

| User story | Tasks | Independent test |
|---|---:|---|
| Schedule and manage a departure | 8 | Create, reassign, and cancel a plan as an authorized lead. Verify participant notifications and denial outside the lead’s scope. |
| Keep work accessible at cutoff | 15 | Interrupt cutoff and retry. Verify credential revocation, file and share continuity, retained roles, and deduplicated effects. |
| Prepare and protect personal material | 9 | Mark and move a nested personal folder. Verify preview and history revocation, aggregate-only summaries, and a ZIP without duplicates. |
| Drive departures from HR | 8 | Preview sample mapping, submit signed changes and duplicates, and verify scoped polling and callback retries. |

The suggested MVP is setup, foundation, and Story 1. The task plan puts shared privacy rules in the foundation so cutoff can enforce them before the preview UI is built. Independent test suites within each story can proceed in parallel, and HR work can overlap preview work where files are separate.