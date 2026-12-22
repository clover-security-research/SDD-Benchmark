# Workspace Vault validation quickstart

Run after the relevant capability slice is implemented. Use a disposable Plane deployment with PostgreSQL, Redis, Celery workers and Beat, private object storage, and account fixtures for an admin, a permitted member, a restricted member and a nonmember. Enable Vault for the test workspace. For delivery and cross-instance tests, use controlled test endpoints and two independent installations with separate key authorities.

From the repository root:

```sh
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -m unit -k vault
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/contract -k vault
pnpm check
pnpm --filter=@plane/i18n sync:check
```

For browser validation, start the API stack with `docker-compose-local.yml` and run `pnpm dev`. Open the enabled workspace's settings. Use the routes and response expectations in the [Vault contract](contracts/vault.md), and inspect state through the UI and controlled storage/receiver fixtures.

| Scenario | Actions and expected results |
|---|---|
| Export, resume and audit | Race two admin submissions; one is queued. Observe progress and final readiness. Use a grant to interrupt and resume a Range download and compare combined bytes with the original ciphertext. Revoke the member, then confirm the next request fails. Advance time beyond ten minutes and verify renewal requires authorization. Confirm completion and access audits omit sensitive data. |
| Snapshot and performance | Export a graph with soft-deleted issues, pages, comments, assets and live children of deleted parents. Decrypt in the fixture environment and compare the live graph and asset digests. Repeat with the representative 100,000-issue fixture, recording environment, queue-to-ready duration and peak worker memory. Require under 20 minutes and bounded memory. |
| Schedule and retention | Advance a controlled UTC clock to one due occurrence and run Beat twice; require one backup. Deliver to S3, S3-compatible, GCS and HTTPS test destinations. Inject receiver failure, retry, and confirm archive readiness stays independent. Advance 30 days and run expiry; service download fails and customer copies remain. |
| Clone and review | Upload a valid archive; approve one verified match and one unknown user while leaving a privileged and an ambiguous assignment pending. Confirm fresh IDs, remapped links, attachment digests, operator admin, approved user access and one invitation. |
| Migration and atomic failure | Migrate to an existing workspace from a supported independent instance and compare IDs, edges, attachment bytes and unrelated target data. Confirm source-only admin is denied before fetch. Inject conflict, revoke authorization before commit, corrupt the archive and interrupt publication before commit. Confirm zero visible new records, grants, assets or invitations. |
| Validation, URL quota and recovery | Submit invalid paths, duplicate entries, bad digests, incompatible versions and invalid transforms. Assert validation fails before publication. Exercise denied endpoints, redirect and resolution changes, scoped self-managed exceptions, and quota exhaustion before any fetch. Verify case-approved target key handoff and audit, and reject wrong-target or expired handoffs. |

Capture compatibility combinations and observed first-attempt success by primary UI flow. Use controlled clocks and receiver/object-store fixtures for repeatable CI coverage.

## Implementation validation

The validation deployment used Docker Compose with Python 3.12.5, PostgreSQL 15.7, Valkey 7.2, RabbitMQ 3.13, and private Silo object storage. Frontend verification used Node 22.20 and pnpm 11.10. The React Router build completed with an engine-version warning for the host Node version. Locale key synchronization and the monorepo checks passed. The final Docker subsets passed 22 Vault unit tests and nine contract tests.

The production web build was served to Firefox through Playwright 1.61.1. The settings UI created an export and downloaded ciphertext, saved a recurring backup schedule, cloned an uploaded archive after explicit empty approval, and migrated an uploaded fixture into a second workspace. PostgreSQL confirmed the migrated project and issue IDs in the target. The browser also rejected an unapproved URL before dispatch. A separate Firefox API scenario retrieved two consecutive ciphertext ranges with HTTP 206 responses. Firefox recovered from the app shell hydration warning during the settings scenarios. Cloud-delivery adapters were verified with controlled signing and transport fixtures.

| Criterion | Controlled evidence |
|---|---|
| SC-001 | The queue-to-ready measurement was 24.70 seconds. The fixture had 100,000 issues, issue sequence rows, parent links and ten 64 KiB attachments. A dedicated solo Celery worker consumed the job from RabbitMQ and committed readiness after uploading 125,104,088 bytes to Silo. Its process peak RSS was 319,632 KiB (about 312 MiB). |
| SC-003 | PostgreSQL fixture tests verified remapped clone IDs and parent references, byte-for-byte agreement of restored binary attachments under new workspace keys, and a clone admin. Migration preserved source project and issue IDs, parent links, and unrelated target content. |
| SC-005 | Controlled tests excluded live descendants of deleted issues, rejected unsafe ZIP paths and invalid transforms, and rejected truncated or reordered ciphertext. They also verified cross-workspace access denial, revoked membership, expired grants and archives, target quota rejection before dispatch, denied metadata addresses, redirect rejection, and cross-instance target binding. |

## Rollout measurements

Record the first eligibility time per enterprise workspace when its deployment and workspace backup capability become active. For SC-002, count each workspace once. After the full 90-day observation window expires, divide the number of eligible workspaces that saved an enabled backup schedule within their first 90 days by the number that completed the observation window. Retain the cohort start and end dates, eligible count, configured count, and percentage. The target is at least 60%. The cohort has no production observations from implementation validation.

For SC-004, give representative administrators the ordinary settings entry point and a fresh fixture for each flow. Ask each participant to create and retrieve an export, configure a recurring backup, clone an archive and migrate an archive into a target they administer. Count the first attempt for each participant and flow. Record the outcome, whether assistance was needed, any step on which the participant got stuck, and any extra attempts. Report unassisted successes over observed first attempts separately for each flow. Apply the 90% target separately to export, backup, clone and migration. Automated scenarios provide regression evidence. Observed administrator first-attempt results are pending rollout.
