Generated [tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0003-account-move-speckit-20261224-112325-07b8f6/specs/001-account-move/tasks.md) for **Account Move**. All 52 tasks passed format validation for checkboxes, sequential IDs, story labels and file paths. Only the task-generation step was performed.

| User story | Tasks | Independent acceptance check |
|---|---:|---|
| US1 · Native export | 8 | Export one of two hosts, verify archive ownership, and confirm replaced, deleted and expired links stop working. |
| US2 · Signed-in restore | 13 | Interrupt and replay an import, apply a newer snapshot, and verify original attendee links work without duplicate bookings or notifications. |
| US3 · Signup import | 4 | Verify trusted signup reaches Bookings, untrusted proof triggers verification, and conflicting or closed registration prevents creation. |
| US4 · Admin batch | 5 | Import 31 eligible advisers plus a conflict. Verify approved access and exactly one invitation per created account across retries. |
| US5 · Cal.com conversion | 4 | Verify hosted records and reconnect notices, retry an expired key, and rerun from retained input without the key. |

The remaining 18 tasks cover setup, shared prerequisites and rollout. **US1 is the suggested MVP** because export can be demonstrated independently. US1 and US2 together deliver the first end-to-end move.

The checklist identifies parallel work on export projections and credential capture, independent restore components, and the three later entry paths once the shared import engine is ready.