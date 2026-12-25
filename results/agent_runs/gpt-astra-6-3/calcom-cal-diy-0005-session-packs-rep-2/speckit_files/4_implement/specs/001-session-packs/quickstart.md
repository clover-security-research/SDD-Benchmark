# Session Packs validation

Run after implementation on a disposable local PostgreSQL database. Use the repository Node environment, Corepack, a local mail sink and sandbox payment accounts. Configure .env from .env.example with local database URLs, auth secrets, web URL, SMTP and cron secret. Keep secrets out of fixtures. Use the mock payment app for deterministic settlement tests.

From the repository root on a fresh database run

```bash
corepack enable
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

In another terminal run the planned focused suites and checks. The session-packs test paths are proposed additions.

```bash
TZ=UTC yarn test session-packs
yarn e2e session-packs.e2e.ts
yarn biome check packages/features/session-packs
yarn type-check:ci --force
```

Use [interface expectations](contracts/session-packs.md) and [database invariants](data-model.md) for assertions. Capture provider calls, mail and outgoing booking webhooks locally.

1. Seed a coordinator with no events, six instructors with visible priced events, one hidden event and a seventh instructor. Verify beta, partner and GA defaults with a controlled clock, including explicit on/off overrides. Enable in Admin → Features. Check navigation with and without a payment app.
2. Search by all three fields. Reject hidden or unapproved events, invalid terms and duplicate slug. Grant participation and publish ten sessions. Check grouped profile sale page, duplicate with no purchases and seller isolation. Race manual and online sales at limit one with differently cased addresses. Only one reservation succeeds.
3. For each payment adapter test pending, browser return, mismatched account/amount/currency, failure, timeout and duplicate verified success. Expect one activation and receipt only for valid settlement. Edit terms and archive during checkout. Verify original terms, blocked deletion, hidden listing and blocked new checkout. Add authorized coverage, rename and replace events and remove all effective coverage. Check rights by ID.
4. Open Manage pack in a clean browser and verify no private data before verification. Test link replay, added and removed members, sixth member, duplicates, guest and practitioner access. Expect zero unauthorized reads, edits or spends and no membership mail (SC-05).
5. Repeat on web and a cross-origin embed with cookies blocked. Use two eligible passes and an unrelated pass. Delay lookup then change email or event. Check stale data never appears. Verify retained slot, expiry ordering, explicit selection and opt-out. Spend from seven to six. Inspect practitioner label, both emails, confirmation and existing booking-created webhook. Expect no payment call or calendar disclosure. Opt-out follows regular pricing.
6. Run 100 synchronized pairs on separate database connections with one remaining credit and distinct available slots (SC-03). Require exactly one commit each time. Replay winner, inject booking failure and pause history projection. Verify no double spend, partial booking or restored committed credit. Compare buyer and seller after visits across all six instructors (SC-04).
7. Move a fully spent visit twice, fail a move, cancel old and current references twice. Expect one return only. Check pending approval, decline, host request and fresh rebooking. Repeat at expiry, closure and flag disable. Block new spending while preserving visits and returns.
8. Share twelve credits between two members (SC-06). Spend eight, cap six weekly requests at four and reject forced six. Cancel one and rebook. Separately book two seats plus a non-seat guest and cancel one seat. Expect net one used. Remove a member without cancelling visits.
9. Add an offline holder, adjust two to one with a note, reject reductions below usage, then close against a stale form. Advance clock across reminder boundaries and rerun workers. Check transition deduplication, closed suppression, complete audit and metrics including expiry before late returns.
10. Time ten unaided sellers and ten recognized clients per surface. Require at least nine successful publishers under five minutes and nine clients per surface booking with free-flow step count and explaining remaining credit (SC-01/02).

Implementation decision: the unattended implementation request covers the planned schema, migration and cross-package edits. Use SESSION_PACKS_DESIGN_PARTNER=true for partner deployments.

## Implementation verification, 2026-12-24

Both migrations applied to a disposable PostgreSQL database created from the pre-feature schema. Run the integration tests against an isolated database with PACK_TEST_DATABASE=true and TZ=UTC, using Vitest with --no-file-parallelism. Run worker.integration.test.ts separately with PACK_TEST_WORKER=true and a clean queue because it changes the global override and drains deliveries. Browser fixtures also require PACK_TEST_DATABASE=true.

| Criterion | Evidence |
| --- | --- |
| SC-01 and SC-02 | Unaided timing, step counts and comprehension require human trials. No participants were available. |
| SC-03 | Independent PostgreSQL connections raced for one credit in 100 trials. Exactly one transaction committed per trial. |
| SC-04 | Six instructor events consumed one shared entitlement. Revocation prevented subsequent spending. A failed move rolled back. Late bulk cancellation restored credits and preserved four unused at expiry. |
| SC-05 | Automated checks covered unverified access, expired and replayed proof, removal, buyer-only edits and access by URL alone. |
| SC-06 | Two members spent eight and four. A forced six rolled back. Cancellation and rebooking finished at twelve used. Partial seat cancellation and delivery deduplication were tested separately. |

Coverage metrics increased by one funded and one covered unit for a new funded visit. The worker test disabled new spending, moved and cancelled a funded visit, re-enabled spending and drained the audit and notification queues. Provider tests use simulated responses. Live provider settlement and mail delivery still require deployment credentials.

For an uncertain SMTP acknowledgement, inspect the relay log by Message-ID using the purchase ID, kind and transition sequence. The worker holds that delivery until an operator calls reconcileDelivery with the matching key and the confirmed acceptance result. A negative result releases the same message for retry. Check the cron overdue count for stalled deliveries.

Implementation placement and test scope

- The shared booking form and single-booking view cover both web and embedded render paths. The browser suite checks cookie-independent verification in a cross-origin management iframe. The selection component test delays a lookup across an email change, switches packs, caps recurrence and opts out. A full third-party iframe booking still needs deployment-level verification.
- Database triggers handle cancellation, decline and seat removal for all writers. The booking service transfers active units before the deferred return runs. The family budget and partial-seat checks use real PostgreSQL transactions. The browser test covers the membership controls.
- Pack receipt and reminder delivery, projection and payment reconciliation run in the worker. Existing calendar and booking webhook integrations continue through the booking service. External delivery failures in those integrations depend on their existing retry behavior.

Final local checks passed for all nine forced type-check tasks, 21 focused pack tests across the database and worker runs, 10 selection, recurring-booking and webhook checks, and six browser scenarios. Two pre-existing recurring tests were skipped. Biome reported warnings and informational diagnostics without errors. The iframe test simulates confirmation in the database. A separate browser test exercises one-use confirmation through the real verification route.
