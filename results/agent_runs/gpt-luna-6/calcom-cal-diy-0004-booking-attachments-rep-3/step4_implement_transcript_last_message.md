Implemented the Booking Attachments feature and marked all 38 tasks complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0004-booking-attachments-speckit-20261221-232934-17296e/specs/001-booking-attachments/tasks.md).

The feature includes private uploads and link retrieval, attendee and host file management, event resources, seat-specific attachments, admin storage controls, retention cleanup, and email, calendar, and webhook integration. Uploads are validated and copied to verified object keys before use.

**Checks passed:** full `yarn type-check:ci --force`, 4 validation tests, Biome check, and `git diff --check`. No commit or push was made.