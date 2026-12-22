Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0001-assistant-access-speckit-20261208-162942-a21ef4/specs/001-assistant-access/tasks.md) with **32 tasks**. All tasks passed checklist-format validation, and the implementation tasks cite the canonical data-model fields.

| Story | Tasks | Independent check |
|---|---:|---|
| US1 — Invite and manage assistants | 5 | Redeem invitations by link and code, edit a grant, and verify removal takes effect on the next request. |
| US2 — Assistant Inbox | 6 | Filter across principals, decline a request, and verify attribution and calendar privacy. |
| US3 — Act as a principal | 5 | Exercise each grant level, verify an immediate downgrade, and switch back while signed in. |
| US4 — Chat notifications | 7 | Deliver to all seven providers, resolve a request once while signed out, and verify retry and revocation behavior. |
| US5 — Activity and administration | 3 | Verify the 90-day activity window and exercise instance limits and disablement. |

The remaining six tasks cover setup, shared prerequisites, and verification. The task list identifies parallel work in each story, including invitation and email work, inbox and calendar reads, and chat transport and action handling.

The suggested MVP is **US1 plus setup and shared prerequisites**. Its verification uses two email invitations to exercise link and code redemption, following the functional requirements and research. Only task generation was performed.