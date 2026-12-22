Implemented Account Move for signed-in accounts, signup, admin batches, and Cal.com imports. T001–T035 are checked off in [tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0003-account-move-speckit-20261209-004558-e1b49f/specs/001-account-move/tasks.md). All changes are in the working tree, with no commits or pushes.

CI type checking, the Biome error-level check, and 17 focused tests passed. A local HTTP cutover between two PostgreSQL databases preserved the original booking UID. The old booking and cancellation pages opened, the reschedule URL redirected to the imported event, and cancellation changed only the destination booking.

T036 remains open for deployed beta acceptance and cohort measurements. T037 remains scheduled for v6.5 GA. The beta flag defaults off.