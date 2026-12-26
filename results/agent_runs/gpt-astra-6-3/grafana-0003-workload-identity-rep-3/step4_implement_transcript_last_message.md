Implemented workload identity across Grafana’s backend and service-account UI. Changes remain uncommitted in the working tree.

**Validation passed**
- OSS backend build and TypeScript checking
- 22 frontend tests
- SQLite, MySQL, and PostgreSQL integration tests
- All five issuer presets, organization isolation, replica restart, and key rotation

**Remaining limitations**
- 50 of 51 Spec Kit tasks are complete. T051 requires unavailable human usability results.
- The migration golden-file test requires human regeneration.
- The live load comparison reported zero failures for both credential types, but sustained completion at 2,000 requests/s remains unverified.

The feature remains disabled by default. No commits or pushes were made.