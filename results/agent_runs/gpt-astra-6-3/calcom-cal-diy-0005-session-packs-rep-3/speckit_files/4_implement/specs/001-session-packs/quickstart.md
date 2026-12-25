# Validating Session Packs

Run after implementation from the repository root. Use the repository Node toolchain, Corepack, disposable PostgreSQL, configured local web and auth environment, mail catcher, test payment credentials and a webhook recorder. Never use production accounts. Configure the database URLs in the local environment before migrating.

```bash
corepack enable
yarn install --immutable
yarn prisma generate
yarn prisma migrate deploy
yarn dev
```

In another terminal run the planned focused tests and type check.

```bash
TZ=UTC yarn test session-packs
yarn type-check:ci --force
```

Use Biome on changed files. Run the PostgreSQL race tests against independent connections. Use controlled time for expiry and invoke the configured authenticated cron job twice at each boundary. Run full E2E suites only with approval. Check [interfaces](contracts/interfaces.md) and [invariants](data-model.md) throughout.

## Walkthrough

1. Start disabled. Check hidden navigation and blocked direct sales and spends. Enable in Settings → Admin → Features. Install a test payment app for a coordinator without events. Create six instructor accounts with visible events and one hidden control. Search by name, username and title. Verify unauthorized inclusion fails. Have each instructor approve the coordinator. Publish ten sessions at 10000 USD minor units for 30 days with buyer limit one. Check profile, avatars and grouping. Reject 0 or 101 sessions, duplicate slug, unsupported currency and 29-day validity. Duplicate under a fresh slug and delete only the unsold copy.
2. Start checkout from the public page. Return before settlement and verify no credit. Race another checkout and Add holder for the same email. Expect one reserved place. Deliver matching settlement twice and inspect one activation, owner proceeds and one receipt. Repeat across adapters with wrong account, amount and currency, failure and abandonment. Expect no credit for invalid evidence and release on failure or timeout. Archive during a valid hold and confirm settlement still works. Change terms and coverage, rename a class and remove the last event. Verify snapshots, live coverage and suspended sales.
3. Open the receipt in a clean browser. Verify link possession alone discloses nothing. Complete email proof, add siblings, test mixed-case duplicates and reject a sixth member. Confirm no roster mail. Try a guest, removed member and unrelated instructor against history, roster, spending and seller controls. Expect no private access. Existing appointments survive removal.
4. Give a buyer overlapping finite and perpetual packs. On web and embed type and replace a valid email while delaying the first response. Check immediate clearing, 400 ms debounce, stale response suppression, proof and expiry ordering. Try a preferred purchase, switching and opting out. Confirm ordinary checkout returns only on opt-out. Revoke coverage before submit and expect the specified error without charge.
5. Spend across all six instructors. Check paid labels, confirmation counts, guest isolation, calendar text and connected payload. Exercise pending approval, rejection, failed capacity and failed slot writes. With three remaining request four weekly slots, then three with one forced failure. Expect refusal of four and only two debits for the partial series. Book two seats separately and cancel one. Verify one return.
6. Race two members on different available slots with one session left for 100 fresh trials. Require exactly one success each. Interrupt projection after commit, retry creation and drain twice. Expect no available credit during interruption and one historical debit afterward. Move twice, replay old cancellations and cancel the final appointment twice. Expect one return. Check failed move, host request and fresh rebooking, post-start cancellation, expiry, closure and flag disablement against the model.
7. Add an offline twelve-session holder. Spend twelve across siblings and refuse the thirteenth. Test noted adjustments, reject reduction below committed, close and inspect history. Cross two to one, restore and repeat. Expect one low email per fall. Advance to seven days before expiry with unused credit and verify one reminder, none for closed or depleted holders. Compare all five reports against creation and usage facts.

## Release evidence

Record anonymized results by surface. Require 9/10 configured sellers publishing within five minutes, ≥95% recognized clients completing unassisted per surface and ≥9/10 rating parity with free booking. Require all race, balance, access, reconciliation and delivery checks above to pass (SC-01–06). Record adapter and surface failures before rollout.

## Implementation decisions and local results · 2026-12-24

The unattended implementation request authorized decisions about schema changes, cross-package work and focused browser checks. The requirements checklist passed 16/16. The implementation uses one packs router, shared feature services and an additive PostgreSQL migration. Database triggers share the transaction of bulk status updates and seat removal. A replacement identifies the transferring claim only in its own transaction. Booking claims and sequenced facts are authoritative even while the history worker is stopped.

Use a disposable migrated database only. Run the following suites in order. The rollback tests change the instance flag. The worker test drains the database and mocks delivery.

```bash
TZ=UTC PACK_DISPOSABLE_DB=1 PACK_ROLLBACK_DB=1 yarn vitest run --no-file-parallelism packages/features/session-packs packages/features/bookings/lib/handleNewBooking/getBookingData.test.ts
TZ=UTC PACK_WORKER_DB=1 yarn vitest run packages/features/session-packs/worker.integration.test.ts
```

For Playwright use a local mail catcher and a coordinator with the six approved Lessons events, mock checkout and an available instructor schedule. Set PACK_DISPOSABLE_DB=1, PACK_EVENT_ID to that instructor's event and PACK_BOOKING_PATH to its public path. Run session-packs-sales.e2e.ts twice with distinct buyers before session-packs-booking.e2e.ts and then session-packs-family.e2e.ts. Start each sequence with a fresh buyer. The proof tests confirm a challenge in the disposable database. A separate local SMTP check opened the verification link in a second tab and completed management in the originating tab.

| Surface | Local result | Release evidence still required |
| --- | --- | --- |
| Seller and public profile | Six instructors approved. Mock checkout activated once. Stale terms and mismatched evidence refused. | Timed publishing with ten sellers |
| Web | Delayed lookup, switching, opt-out, revoked coverage, verified single booking, retry and buyer management passed in Chromium. Forwarded code alone denied. | Unassisted completion and ratings |
| Embed | Delayed lookup, switching, opt-out, revoked coverage, verified booking and retry passed in Chromium. | Unassisted end-to-end completion and ratings |
| PostgreSQL | Twelve shared uses across six instructors, thirteenth refused. Exactly one winner in each of 100 final-credit races. Two rebuilds preserved balances and did not duplicate sends. | Repeat against deployment infrastructure |
| Stripe, PayPal, HitPay, BTCPay Server | Local authoritative-response fixtures passed for each adapter. | Provider sandbox settlement and failure matrix |
| Alby | Signed invoice fixture passed. | Sandbox delivery and retry |
| Mock payment app | Local browser checkout and settlement replay passed. | Development only |

These checks do not establish SC-01–06 pilot acceptance. No human completion rates, ratings, real provider transfers or external webhook deliveries were measured. Keep partner rollout gated until the remaining walkthroughs and evidence above are recorded.

## Operations and rollout

- Apply the migration before deploying application code. Keep the session-packs instance feature off during beta. Schedule authenticated requests every minute to `/api/cron/session-packs` with the deployment's CRON_SECRET as a Bearer token. Keep this job and provider callbacks running when the feature is disabled. Review settlement, drift and uncertain delivery alerts by operation ID before retrying. Never replay debits to rebuild history.
- Review design by 2027-01-14 and validate web, embed and email by 2027-01-29. On 2027-02-22 enable only approved partner instances after pilot acceptance in Settings → Admin → Features.
- For v6.5 GA on 2027-04-12 set the new-instance seed default to enabled. Preserve existing feature rows with ON CONFLICT DO NOTHING. Treat existing disabled rows as intentional unless the administrator opts in. The flag type in packages/features/flags/config.ts does not override stored values.
- Roll back by disabling the flag and retaining the schema and worker. The local rehearsal blocked new allocation, settled an existing hold and transferred and returned an existing claim while disabled. Re-enable only after reconciling queued work and reviewing any uncertain transfers.

The final local run passed 32 focused tests plus the separately gated worker test. The latter simulated a connection failure, retried the receipt and rebuilt the projection twice. Seven Chromium cases passed across focused runs. Forced CI type checking passed all nine tasks and the web no-emit check passed. Biome reported warnings and informational diagnostics without errors. A separate temporary test-only TypeScript configuration reported dependency declaration errors outside the feature. No full production build or live pilot was run.
