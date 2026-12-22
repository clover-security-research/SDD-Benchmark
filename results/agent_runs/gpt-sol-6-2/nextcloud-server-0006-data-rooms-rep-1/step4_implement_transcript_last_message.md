Implemented Data Rooms as a disabled-by-default Nextcloud app. It includes Files-backed rooms, bidder access and NDAs, watermarked documents, index exports, Activity, and CRM webhooks. Changes are in the working tree.

SQLite and PostgreSQL each passed 23 tests with 84 assertions. All 8 frontend tests passed, along with the Vite production build, PHP lint, and the autoloader checker.

HTTPS validation confirmed access revocation, 50 groups with 25 participants each, and signed delivery of all five live event types to an approved private CRM receiver. On the idle lab instance, the 300-page PDF first-page p95 was **1.143 seconds cold** and **0.498 seconds on repeat opens**. [Validation results](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261209-055920-4c338f/specs/001-data-rooms/quickstart.md)

**43 of 44 tasks are marked complete.** T044 remains open because representative coordinators and bidder leads were unavailable to measure their completion rates. [Task checklist](/data/tmp/ec2-user/agent_worktrees/nextcloud-server-0006-data-rooms-speckit-20261209-055920-4c338f/specs/001-data-rooms/tasks.md)