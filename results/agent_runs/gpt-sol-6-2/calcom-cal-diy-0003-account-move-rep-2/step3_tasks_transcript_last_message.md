Generated [Account Move tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0003-account-move-speckit-20261209-004558-52fb7c/specs/001-account-move/tasks.md) with 42 tasks. All tasks passed checklist validation for sequential IDs, phase-appropriate story labels, and file paths. The plan identifies 20 tasks that can run in parallel once their prerequisites are met.

| Story | Tasks | Independent test |
|---|---:|---|
| US1 · Existing account | 13 | Move by link, then retry an updated upload after an interruption. Verify destination identity, omitted records, and report counts. |
| US2 · Attendee links | 3 | Open the original booking, reschedule, and cancel links on the same hostname. Verify the import triggers no notifications, webhook deliveries, or calendar event creation. |
| US3 · Signup | 5 | Create an account from a trusted bundle and reach Bookings. Check altered evidence, existing email, closed signup, and retry. |
| US4 · Admin batch | 6 | Submit 31 eligible bundles plus malformed and conflicting inputs. Verify individual outcomes, reviewed roles and lock states, and one set-password email per created account. |
| US5 · Cal.com | 4 | Import from a paginated source, verify key confinement and reconnect prompts, then rerun with the source offline. |

The remaining 11 tasks cover setup, shared prerequisites, and verification. The suggested MVP delivers US1 as an internal increment and includes US2 before public rollout so moved bookings retain their original attendee links.