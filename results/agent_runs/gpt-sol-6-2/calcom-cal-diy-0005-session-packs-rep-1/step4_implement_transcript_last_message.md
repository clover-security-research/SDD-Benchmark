Implemented Session Packs in the working tree, including Stripe checkout, shared pack management, booking and seat redemption, cancellation and reschedule accounting, reminders, and reporting.

The forced CI type check and 43 focused tests passed. On PostgreSQL, the 100-attempt race accepted exactly one booking against a one-session balance. The migration preserved an existing booking and produced no schema drift.

[41 of 44 tasks are complete](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0005-session-packs-speckit-20261209-060337-cc943f/specs/001-sell-session-packs/tasks.md). The open tasks cover remaining payment adapters and live sandbox validation, web and embed acceptance and usability measurements, and the GA flag change. Session Packs remain disabled by default for beta.