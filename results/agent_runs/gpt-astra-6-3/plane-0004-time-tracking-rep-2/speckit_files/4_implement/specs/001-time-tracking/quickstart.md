# Time tracking validation guide

Run after implementation from the repository root with Docker Compose, Node ≥22.22.0, pnpm 11.10.0 and configured test email and private storage. Use isolated demo data and a controlled published ICS fixture.

```sh
./setup.sh
pnpm install --frozen-lockfile
docker compose -f docker-compose-local.yml up -d --build
pnpm dev
```

Open web on localhost:3000 and admin on localhost:3001. Confirm API on :8000, migrations complete and worker and Beat running. In a second shell run

```sh
docker compose -f docker-compose-test.yml run --rm --build api-tests pytest -k time_tracking
pnpm --filter @plane/services test
pnpm --filter=@plane/i18n sync:check
pnpm check
docker compose -f docker-compose-test.yml down -v
```

Use time_tracking in planned pytest module names. Exercise the [contract](contracts/time.md) with session and API key clients. Verify [invariants](data-model.md) using independent PostgreSQL connections.

1. On both deployments enable two projects with distinct leads, a guest contractor, member, admin and billing manager. Keep a third project private. Log 90m on a closed two-hour item and expect 30m remaining. Repeat on archived work. Check v1 edits, guest denial on another person's work, admin attribution, disabled error and preserved history.
2. Switch timers from two devices concurrently. Expect one prior interval. Cross Sunday midnight and a DST transition, lock one segment and confirm no partial save. Retry after unlocking. Verify stored dates survive timezone changes.
3. Add one row by URL, UUID and code, reload and import a private reference. Expect one persistent row and no private details. With 30 timer minutes set totals to 90 then 75. Expect 45 grid minutes. Reject 29. Unpin without losing work.
4. Submit 6h/4h, move 3h to second project, check first lead's notifications and stale approval failure. Reject with reason and resubmit to second lead. Exercise tie and empty fallback. Race corrections with bulk approval of 15 weeks. Each eligible unchanged week locks once. Check individual failures, deletion refusal, revoked reviewer and admin access.
5. Sync recurring busy, free and all-day fixtures twice, convert one matched chip twice and expect one conversion. Check ambiguous choice, login HTML versus expired diagnostics, throttling, limits, ten failures, manual recovery and disconnect. Confirm owner privacy and converted work retention.
6. Approve 2 billable and 1 nonbillable contractor hours at 100 bill and 40 cost with 4 submitted hours excluded by approved filter. Expect 200 value, 120 cost, 80 margin, 2 billing and 3 payout hours. Repeat across currencies, effective dates and month boundary. Compare each CSV line to approved inputs and Xero profile. Reopen before sending and expect stale refusal. Race send against reopen and verify only one succeeds. Change rates after send and confirm original bytes and whole-week protection.
7. Warm a saved link as finance, then open as leads with different projects and a guest. Inspect JSON, choices and totals. Revoke finance and retry link and emailed download. Expect no unauthorized rows, money or file access.
8. Load two million synthetic entries through planned test factories. Replay built-in and saved opens with 60 lead sessions over several minutes, including cold starts and Monday repeats. Verify P95 <1.5 s, Monday reuse >80%, lag ≤10 minutes and matching equivalent snapshots. During beta require median approval <24 h, 90% of pilots under ten seconds unaided on each capture path and at least four of five reviewers per deployment explaining routing and identifying edits.

## Local validation record

The isolated Docker suite passed 42 focused tests. Service Vitest passed 29 tests. Locale synchronization passed for 22 locales. Treat translations as machine translated pending native review. The local tools were uv 0.12.21, pnpm 11.10.0 and Node 22.20.0, below the recommended Node version. Django loaded the S3 and SMTP backends and registered the three scheduled Celery tasks. This checks configuration only. Live email delivery and production storage remain unverified.

The session contract exercised cloud denial without a plan and acceptance of an allowed plan. Set PLANE_DEPLOYMENT=cloud and supply PLANE_CLOUD_PLAN from the deployment. This adapter assumes one plan per deployment. The default self-managed path was exercised with project tracking enabled and disabled. These automated checks cover parts of the two walkthroughs. Full browser walkthroughs remain outstanding.

- SC-001 requires pilot timing on all three paths. No pilot observations were available.
- SC-002 covered the 15-week bulk decision and competing corrections in PostgreSQL. The beta approval median still needs live observations.
- SC-004 covered local CSV formatting, currency separation and settlement races. Require receiving-team reconciliation of both currencies across a rate change before finance rollout.
- SC-005 passed the tested role, shared-report and permission-change cases. Repeat with real deployment identities and emailed links.
- SC-006 requires five reviewers per deployment. No reviewer results were available.

For rollback disable the instance feature and project switches, then stop scheduled time jobs. Retain the migrated tables, private objects and encryption material. Verify existing entries against their original IDs and confirm sent weeks still reject reopening after re-enabling in isolation. Automated coverage checks disabled history and sent protection separately. A full deployment rollback rehearsal is pending.

### SC-003 workload

Run `docker compose -f docker-compose-test.yml run --rm api-tests pytest plane/tests/time_tracking_load.py`. The final run spread two million entries over 104 weeks and mixed built-in and saved one-day queries from 60 concurrent leads. PostgreSQL selected db_timeentr_workspa_d10816_idx for the date, workspace and project filter. Cold P95 was 1.458 s with 59/60 hits. Monday and repeat P95 were 1.095 s and 1.067 s, both with 60/60 hits. Totals and timestamps matched within each batch and snapshot age stayed within 600 seconds. These measurements cover server calls only. Browser route-to-render timing remains unverified. An earlier stress case concentrating all two million entries on one date took 3.287 s cold and exceeded the target.

The final pnpm check passed all 56 tasks. Web and admin production builds passed all 11 tasks. The timing calculation sorts a private copy because the web TypeScript target lacks Array.toSorted.
