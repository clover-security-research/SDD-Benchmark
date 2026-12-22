Implemented Team Accounts in the working tree, including conversion and reversion, delegated publishing and review, account switching, shared notifications, scoped integrations, and reporting. The beta default is off, with a cap of 10 active teams.

Verified the migrations and fresh schema restore. All 403 RSpec examples and 6 QUnit tests passed, along with the frontend build, TypeScript checks, and lint.

**38 of 39 tasks are complete.** T038 remains open because end-to-end push delivery requires the DiscourseHub partner build. Local tests verified device eligibility and revocation. [Tasks](specs/001-team-accounts/tasks.md) · [Verification and Hub handoff](specs/001-team-accounts/quickstart.md)