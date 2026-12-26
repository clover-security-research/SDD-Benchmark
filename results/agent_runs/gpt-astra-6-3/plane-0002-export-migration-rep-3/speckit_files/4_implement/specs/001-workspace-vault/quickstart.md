# Vault validation after implementation

Use disposable installations with PostgreSQL, broker, worker, Beat and private versioned storage. From the repository root with Docker Compose, pnpm and the pinned uv installed, run setup once on a fresh checkout. The Vault tests and integration fixtures described here are planned.

```bash
./setup.sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest plane/tests/unit plane/tests/contract/app -k vault
docker compose -f docker-compose-test.yml down -v
pnpm check
pnpm --filter=@plane/i18n sync:check
```

For browser validation configure test Grants and verified identity providers, two trusted instance identities, managed test keys, audit receiver, approved public HTTPS test destinations and [published limits](contracts/api.md). Enable Vault on source and clean target only. Start each backend with `docker compose -f docker-compose-local.yml up --build` and run `pnpm dev` in another terminal. Use separate hosts for cross-instance checks. Open workspace settings → Exports on port 3000.

1. Seed two admins, member, outsider, custom role, projects, linked issues, pages, comments, a deleted parent and shared and exclusive assets. Save expected live IDs, links and checksums. Submit simultaneous exports and edit after snapshot. Expect one active manual job and an independent second workspace job. Compare recovered [inventory](contracts/archive.md) to baseline. Interrupt a worker and omit a segment in separate runs. Expect no partial publication or completion webhook and successful retry after lease cleanup.
2. Resume a range on another device as the same member at minute nine. Check unchanged expiry, denial at minute ten, after revocation, under stricter policy and across scopes. Verify scoped recovery succeeds only with customer request, operator and case. Inspect sanitized audit history and one logical completion event.
3. Set UTC `0 2 * * *` with 30 days. Pause, resume and advance fixture clock through 31 daily completions including a concurrent manual run and replayed tick. Expect 30 accessible scheduled backups. Check all four destination types, bad credentials, local retrieval, overdue deletion alert and independent customer retention against [state transitions](data-model.md).
4. Clone twice from upload. Compare fresh IDs, caller admin, rewritten links and independent bytes. Reject existing name. Migrate by upload and URL into separate clean targets. Compare preserved IDs, unrelated data, reviewed grants, older schema conversions and pending invitations. Replay publication and check for duplicates.
5. Exercise source-only and target-only approvals, lost rights before commit, conflicting identities, roles and IDs, altered bytes, extra entries, unsafe paths and excessive helper depth or work. Expect safe errors and zero visible changes. With instrumented transport assert zero prohibited connections on mixed DNS, address changes and redirects. Verify sixth rolling-hour start and simultaneous target fetch are blocked, then retry after indicated delay. Exceed each streaming and unpacking limit separately.
6. Record hardware, worker count, fixture seed, comment count, asset sizes and queue delay for 100,000 issues. Require readiness under 20 minutes and zero fidelity or authorization failures. Have ten representative admins export, schedule and identify delivery outcome unaided. Require nine successes. At day 90 measure distinct eligible enterprise workspaces with active schedules divided by all eligible enterprise workspaces, target at least 60%.

## Deployment and rollback

The feature defaults to off. Apply db migration 0126 before enabling the workers. Set VAULT_ADAPTER to a dotted Python factory for the deployment's managed services. The in-memory adapter under plane/tests is for disposable tests only. Never configure it in a deployment. Configure VAULT_SCOPES with comma-separated workspace UUIDs. The separate clones entry enables account-level creation subject to creation policy. Leave VAULT_UPGRADES empty unless the exact canonical JSON digest of a reviewed conversion chain and helper map has been registered.

The factory must return a service whose ready() checks dependency health. The adapter must provide current Grants decisions with a changing authorization epoch, creation entitlement, verified identity resolution, transactional revision locks and invitation effects. Provision origin-bound credential versions, a source release and trust registry, workspace and separate recovery key wraps, managed Ed25519 signing, private create-only versioned storage and authenticated audit receivers. The job's actor is the frozen schedule principal for scheduled jobs. Grant tokens are derived by HMAC from random grant IDs and the shared Django secret. Rotating that secret invalidates existing links. Account for managed bytes by summing db_archive.byte_count grouped by source_workspace where removal_state differs from 'removed'.

Set positive VAULT_BYTES, VAULT_SECONDS, VAULT_MEMBER, VAULT_ENTRIES, VAULT_EXPANDED and VAULT_RATIO limits consistently across API and worker deployments. Provision private temporary disk for encrypted and plaintext quarantine streams. At ingress cap multipart requests at VAULT_BYTES plus 65536 bytes and disable body capture. Suppress access logs and query recording for /api/vault/ and /api/workspaces/*/vault/ at every proxy, tracing collector and error reporter. Strip full paths, headers, local variables and bodies before sampling. Disable worker argument and result capture. Confirm with unique canary values in a denied download and an invalid upload, then search all sinks. Reject deployment if any canary survives.

Roll out to design partners, then self-managed 1.11, then Cloud. Gate each phase on the live provider, two-instance and browser exercises above, zero fidelity, access or connection failures, encrypted readiness below 1200 seconds including real broker delay and at least nine successful unaided administrators out of ten. To roll back, clear VAULT_SCOPES on APIs and workers, restart them and pause schedules. Keep the adapter, Beat, expiry, staging collection and audit dispatch operational. Preserve managed key versions until the last dependent archive is removed.

At day 90 supply eligible enterprise UUIDs from the entitlement service as a PostgreSQL UUID array. Report only the aggregate. The adoption target is 60 percent. A null result indicates an empty cohort.

```sql
WITH eligible AS (SELECT DISTINCT unnest($1::uuid[]) AS workspace)
SELECT 100.0 * count(*) FILTER (WHERE EXISTS (
    SELECT 1 FROM db_schedule s WHERE s.workspace = e.workspace AND NOT s.paused
)) / nullif(count(*), 0) AS active_schedule_percent
FROM eligible e;
```

## Local validation record

Run the opt-in benchmark with `pytest -s plane/tests/vault_benchmark.py` inside the test stack. The baseline on an x86_64 Xeon Platinum 8488C used PostgreSQL 15, one inline worker, in-memory test storage, 100,000 numbered issues in one project and no comments or assets. The encrypted archive was 71,892,849 bytes. Readiness took 9.16 seconds (10,913 issues/s), including 0.011 seconds for inline enqueue, 4.33 seconds in the snapshot transaction, 4.13 seconds packaging, 0.11 seconds encryption, 0.09 seconds decryption and 0.19 seconds verification. Peak process RSS was 387,552 KiB. This was a synthetic baseline before the final asset-reference changes. Real broker delay, large attachments and provider latency remain unmeasured.

The representative fixture added 10,000 comments (one per ten issues) and 100 attachments of 65,536 bytes each (one per thousand issues). The same hardware, test storage and inline worker produced 84,536,436 encrypted bytes in 10.79 seconds, 9,270 issues/s, with peak RSS 331,932 KiB. Enqueue took 0.011 seconds, the read-only transaction 5.98 seconds, packaging 3.93 seconds, encryption 0.135 seconds, decryption 0.141 seconds and verification 0.247 seconds. The benchmark passed its 1,200-second threshold. This run preceded the final separation of workspace and recovery key wraps.

The Docker pytest run passed 42 tests. The expanded focused pytest suite passed 58 tests using the Compose PostgreSQL and Redis services and the pinned local uv environment. The web production build, all 56 pnpm check tasks, five Node tests and synchronization of 22 locales passed. The web tests run from apps/web with `../../packages/i18n/node_modules/.bin/tsx --test store/vault.store.test.ts components/vault/*.test.tsx`.

The local contract tests simulate target isolation by releasing source IDs in the disposable database. No production adapter, external provider credentials, independent live target or human study participants were available. Live two-instance fidelity, browser workflows, upstream log filtering, authenticated provider receipts and administrator success remain unverified. Keep rollout disabled.
