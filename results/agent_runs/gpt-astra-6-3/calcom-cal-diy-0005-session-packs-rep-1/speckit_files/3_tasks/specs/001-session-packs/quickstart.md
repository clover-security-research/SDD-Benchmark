# Session Packs validation guide

Use after implementation with a disposable PostgreSQL database, repository-supported Node and Yarn 4.12, a local mail catcher, a provider sandbox with callback forwarding, a webhook recorder and a second origin hosting the embed. Configure database URLs, local web URL, auth and encryption secrets, cron authentication and mail transport in the local environment. Use test credentials only.

From the repository root, initialize a fresh environment. Skip copying if already configured.

```bash
cp -n .env.example .env
# Configure the local environment before database commands.
yarn install --immutable
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

In another terminal run the planned focused suites against isolated fixtures. The session-packs filters assume future test files use that name. Require nonzero collected cases.

```bash
TZ=UTC yarn test session-packs
TZ=UTC VITEST_MODE=integration yarn test session-packs
yarn e2e session-packs
yarn e2e:embed session-packs
yarn type-check:ci --force
```

## Walkthrough

1. Start with the beta flag off. Confirm hidden navigation and denied direct writes. Enable in Settings → Admin → Features. Connect a sandbox app to a seller with no appointments. Create six public events across six instructors and one hidden event. Include paid, approval, recurring and seated examples. Publish ten sessions for 10000 USD minor units valid 30 days. Check profile grouping, hidden exclusion, rename persistence, duplicate slug rejection and independent copies.
2. Buy through the public link. Pause callback delivery and visit the return page. Expect pending, no credit and blocked deletion. Replay a mismatched callback then deliver the valid one twice. Expect one activation, one seller payment and one buyer confirmation. Repeat across supported adapters. Race online and offline sale at limit one using mixed-case addresses. Verify abandoned attempts release capacity after provider reconciliation and completed sales still count after closure.
3. Archive and confirm checkout stops. Edit coverage and confirm existing purchases follow it while previous appointments remain. Issue a second, perpetual pack offline. On web and embed verify through email, check earliest expiry, explicit selection, exhausted state and opt-out. Change email during a delayed lookup. Expect no stale results. Compare ordinary paid checkout with pack checkout using [the contract](contracts/session-packs.md).
4. Spend the ten-session pass across all six hosts. Verify ten independent uses, zero extra charges, refusal on the eleventh and correct receipts, instructor labels and booking-created references. Check guest mail, calendar text and unauthorized links for disclosure.
5. With a fresh twelve-credit purchase add two members. Book ten occurrences and two seats across members. Reject a third seat, over-budget series and a sixth member. Remove a member with an open form. Verify immediate denial on read and submit. Test forwarded links, strangers, guests, other instructors and member edits. Require zero leaks and zero unauthorized changes.
6. Move a booking twice, retry obsolete cancellation and then cancel the latest before start. Expect one return. Repeat with host request, rejection, individual seat and series cancellation. Simulate failed replacement and confirm original remains. Advance the test clock to exact expiry and test closure and feature disablement separately. Block new spending while preserving moves and returns.
7. From Holders issue an offline purchase, adjust with a note, reject a decrease below commitments and close. Check [ledger invariants](data-model.md). Advance the clock through one credit, return and re-spend, then seven days before expiry. Run delivery twice. Expect one reminder per qualifying transition, none for closed purchases. Compare all five metrics with fixture counts.

## Release evidence

Run 100 independent PostgreSQL races using two verified clients and one remaining credit, synchronized before commit. Require exactly one success for otherwise valid requests, no charge and no negative balance. Inject crashes before commit, between occurrences and after commit before delivery. Reconcile twice and verify no orphan debit, duplicate use or reclaimed committed credit.

Time ten connected sellers publishing unaided. At least nine must finish within five minutes. Observe ten clients per surface. At least nine per surface must book unaided and report the correct balance. Count mandatory actions against free booking for verified clients. Record trial counts, timings and failures without personal data.
