Implemented Booking Replies and marked all 51 tasks complete in `specs/001-booking-replies/tasks.md`.

The changes include inbound email adapters, verified booking commands, conversation history, seat privacy, delivery recovery, preferences, and admin diagnostics. Rollout defaults to disabled.

**Validation**
- Forced CI type checking passed all nine tasks.
- 55 tests passed, two skipped.
- PostgreSQL integration testing passed.
- Local SMTP testing confirmed reply delivery, verification, cancellation, confirmation, and decline.

Biome completed with warnings. Live provider testing, the full build, browser E2E, and partner acceptance remain unverified.

All changes remain in the working tree, uncommitted and unpushed.