Implemented Booking Replies in the working tree and marked 35 of 36 tasks complete. The feature includes four inbound mail adapters, seat-scoped conversations and relays, audited booking commands, and host and admin controls. Rollout defaults to off.

All 13 local tests passed, including PostgreSQL and MailHog integration tests. The migration, Biome error checks, and `yarn type-check:ci --force` also passed.

T036 remains open for live provider, payment, browser, and design-partner acceptance. The local results and remaining checks are recorded in the [quickstart](/data/tmp/ec2-user/agent_worktrees/calcom-cal-diy-0006-booking-replies-speckit-20261209-060957-96bc3e/specs/001-booking-replies/quickstart.md:49). All changes are uncommitted.