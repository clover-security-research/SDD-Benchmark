# Vault validation after implementation

Use an isolated checkout with Docker Compose, pnpm and the exact uv version in apps/api/pyproject.toml. Prepare disposable PostgreSQL, broker, private object storage, worker and Beat, two trusted test instances, test key providers and a webhook/mail sink. Enable Vault on source and target only. Configure controlled public TLS test endpoints for each delivery type. Use simulated DNS and time in automated tests.

From repository root run once for a fresh environment, then run the planned Vault suites.

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k vault
pnpm check
pnpm --filter=@plane/i18n sync:check
```

Require collected passing unit, contract and smoke cases. For interactive checks start the local stack and web app in separate terminals.

```bash
docker compose -f docker-compose-local.yml up --build
pnpm dev
```

Open localhost:3000 and use workspace exports and the [HTTP contract](contracts/api.md). Seed an admin, ordinary member, outsider, authorized creator, target admin, verified and unmatched identities, custom grants, linked issues/pages and live and deleted attachments. Capture expected rows, hashes, grants, target inventory and mail count before each run.

1. Race two manual starts and a scheduled occurrence. Expect one manual 202, one 409 and an independent backup. Interrupt a worker and verify lease recovery, no published partial copy and successful retry. Compare [inventory](contracts/archive.md) against live records and verify one logical completion notification.
2. Download in two sessions and compare status URL and resumed bytes. At minute nine expect reuse, at minute ten expect expiry and replacement. Revoke membership and check denial while the original link still has its fixed lifetime. Check disabled and outsider denials, audit events and redaction. At less than ten minutes before managed expiry expect no new lease.
3. Set daily `0 2 * * *` UTC and 30 days. Advance 31 days with duplicate ticks. At first expiry expect 30 managed and 31 customer copies after 31 successful runs. Check usage and eight-day manual expiry. Repeat with each destination, rotated secrets, rejected delivery and no destination. Verify managed access survives delivery failure.
4. Clone twice and compare disjoint IDs, remapped graphs, caller administration and asset hashes. Retry an occupied slug. Migrate signed v1 and v2 fixtures across instances using each authorized key route. Check preserved IDs, ordered conversions, verified bindings, invitation acceptance, recovery audit and counts against [model](data-model.md).
5. Exercise source-only authority, revocation before commit, missing approval, ambiguous identity, excessive grants, altered files, invalid helpers, path conflicts, unsupported versions and interrupted publication. Require unchanged source and target, no sent invitations or orphan objects after reconciliation. Simulate prohibited DNS changes and redirects for every transport and assert zero prohibited connections. Vary operators and targets independently, verify sixth URL start returns 429 before fetch and retry after the rolling window succeeds.
6. Run a fixed 100,000-issue fixture on identical hardware and record elapsed request-to-ready time, peak memory and batch sizes. Require under 20 minutes and bounded memory. Require zero fidelity defects or unauthorized disclosures/changes. Observe ten pilot admins without coaching and require nine to schedule and interpret delivery correctly. At day 90 measure distinct eligible enterprise workspaces scheduling a backup divided by eligible enterprise workspaces, targeting at least 60%.

Tear down the disposable test stack with `docker compose -f docker-compose-test.yml down -v`.

## Release gates and rollback

Deploy the additive migrations and compatible readers to every API and worker before enabling producers. Keep entitlements off while provisioning the private bucket, bucket lifecycle cleanup for abandoned multipart uploads, protected outbound TLS, the broker, Beat, mail, and webhook sinks. Verify session and CSRF behavior, Range requests, clock synchronization and the storage provider's signing lifetime. Exclude Vault request bodies, query strings, authorization headers and redirect locations from proxy logs and tracing.

Set VAULT_ISSUER, VAULT_SIGNING_KEY_ID, VAULT_SECRET_KEY_ID and VAULT_RECOVERY_KEY_ID. Use a separate KMS key reference on each entitlement. Set VAULT_PROVIDER_MODULE to a deployment-owned Python module exposing an Ed25519 signer, a trust mapping indexed by issuer, workspace UUID string and signing key ID, and grants, recovery and rewrap callbacks. Never obtain trust keys from an archive. Grants must return allowed and the current policy revision. Recovery must verify the operator, reason, customer approval and exact wrapped archive before returning key material. Rewrap must check source authority. Configure VAULT_TRUSTED_PROVIDERS only for shared trusted identity namespaces. Exercise all denial paths before admission.

Run the benchmark with the following command.

```bash
docker compose -f docker-compose-test.yml run --rm -e VAULT_BENCHMARK=1 api-tests pytest -s -k test_reference
```

The 2026-12-25 Docker reference run took 40.06 seconds from enqueue through archive publication with 100,000 issues in batches of 500. Peak process RSS was 244,132 KiB including fixture setup. This test used direct worker invocation, test keys and a file-backed multipart sink. Repeat with the release broker, managed keys and object store before declaring the end-to-end 20-minute gate met.

Require zero fidelity defects, unauthorized changes and disclosures. Expand from design partners only after 9 of 10 uncoached admins configure a nightly backup and correctly interpret the last delivery. Gate self-managed 1.11 and Cloud separately on cross-instance recovery and rollback drills. At day 90 capture the enterprise eligibility snapshot and run adoption with that workspace ID set and the GA timestamp. Count each eligible workspace with at least one schedule created by the cutoff once, even after pause or removal. Target 60% or more.

On rollback disable admission, stop new schedules and drain or fence pending jobs before reverting producers. Retain additive tables, compatible readers, historical trust and wrapping keys, audit events, usage accounting and retryable cleanup through the last managed expiry. Do not delete customer copies.


## Implementation validation notes

The compatible v1 reader uses the same authenticated frame layout and business inventory as v2. The HTTPS adapter rejects redirects at the first response. Bucket delivery uses individual signed requests above 64 MiB with 8 MiB parts. The local grant catalog permits workspace.read, project.read, issue.read and page.read. Other permissions require an authoritative provider decision. A recovery provider returns approved, actor_id, archive_id, approval_id, reason and key. Only customer_restore, customer_migration and key_loss are accepted reason codes. Keep key bytes inside the worker process.

Run the web component tests with `pnpm --filter web exec vitest run --config vitest.vault.config.ts`. The Chromium checks used simulated API replies for member and admin panels. The storage and identity providers in automated tests are controlled fixtures. Production provider interoperability and the live two-instance drill remain release gates. New locale entries are machine_translated and need native review.

The final focused Docker regression run passed 90 tests with the opt-in benchmark run separately. A subsequent 15-test run covered delivery retry, clone input and workspace invitation updates. The component suite passed all four tests. The web production build, all 56 pnpm check tasks, locale parity and Django migration drift checks passed. Cross-instance tests used a separately signed source fixture and simulated source authorization. These results cover the test environments only. No customer destinations, production key providers or pilot users participated.
