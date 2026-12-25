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
