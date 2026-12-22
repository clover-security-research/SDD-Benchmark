Generated [Meeting Polls tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0002-meeting-polls-speckit-20261208-164753-2f32fb/specs/001-add-meeting-polls/tasks.md) with **49 tasks**, including 9 shared tasks and 22 marked for parallel execution. The document records dependencies, parallel work examples, and the implementation sequence.

| User story | Tasks | Independent verification |
|---|---:|---|
| US1 · Group poll | 11 | Create and share a poll, edit a vote from another device, and verify that racing finalization attempts produce one accepted booking. |
| US2 · Sign-up sheet | 10 | Reject early claims, race two guests for one place, and verify that cancellation restores capacity. |
| US3 · Invitations and delegation | 6 | Verify invited access, Hidden and Anonymous views, and immediate demotion in an existing session. |
| US4 · Calendar suggestions | 6 | Check recurring events and an approved feed, edit suggestions before saving, and verify manual voting after a feed failure. |
| US5 · Discovery and management | 7 | Create from an event type, verify publication fallback and embed privacy, then duplicate and export. |

**Suggested MVP** is US1 after setup and foundation. Add US2 for the full P1 release scope.

All tasks use sequential checklist IDs, story labels where required, and concrete file paths. No extension hooks were configured. Only `tasks.md` was created.