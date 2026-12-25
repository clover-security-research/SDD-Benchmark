Implemented embedded conversations in the working tree and completed **42 of 44 tasks**. The changes cover cookie-free reader sign-in, posting and continuation, restricted discussions, publisher-team moderation and reporting, and feed imports. Changes remain uncommitted.

**Validation passed:** 389 Ruby and browser examples, 13 QUnit tests, the frontend build, TypeScript, lint, and the database schema check.

Two release tasks remain open:

- **T043 — Staging performance.** At 40,000 scheduled views, the local run completed 9,384 successfully with a p95 of 3,119 ms, above the 300 ms target. All 1,897 unauthorized responses contained only the expected count and teaser. Public fragment builds were 60.05 seconds apart across eight workers. [Load results](specs/001-embedded-conversations/quickstart.md#local-validation-on-23-december-2026)
- **T044 — Partner rollout.** The four partner demonstrations, weekly calls, WordPress coordination, and first 30 days of production measurements require external participation and data. [Rollout tracker](specs/001-embedded-conversations/plan.md#rollout-evidence)