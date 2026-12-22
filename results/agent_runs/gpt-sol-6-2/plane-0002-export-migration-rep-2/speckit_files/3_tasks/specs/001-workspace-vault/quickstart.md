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
