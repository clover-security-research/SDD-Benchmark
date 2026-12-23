Implemented the Session Packs feature and marked all 31 tasks complete in [tasks.md](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0005-session-packs-speckit-20261221-233744-4952ba/specs/001-session-packs/tasks.md).

The implementation includes the Prisma models and migration, feature flag, offer and purchase flows, holder/member management, booking redemption and cancellation accounting, host dashboards, emails, and scheduled reminders.

**Verification:** `corepack yarn type-check:ci --force` passed. Biome formatting, JSON parsing, and `git diff --check` completed. Tests were not run. Changes remain uncommitted and unpushed.