Implemented the default-off Support Desk plugin and completed **35 of 36 tasks**. The changes are in the working tree, uncommitted and unpushed.

All 24 plugin tests passed, including browser tests for inbox conversion and the customer portal. Mail and URL regression tests, QUnit, TypeScript, lint, and a clean migration also passed.

The 20-minute load test served **5,200 authenticated requests at 99.44 ms p95**. All response-ownership, private-note exclusion, and cache-header checks passed.

**T036 remains open** for hosted-proxy validation, partner pilot measurements, and deployment-owner sign-off. The [validation record and release handoff](specs/001-support-desk/quickstart.md#implementation-validation-and-release-handoff) documents what was measured and what remains.