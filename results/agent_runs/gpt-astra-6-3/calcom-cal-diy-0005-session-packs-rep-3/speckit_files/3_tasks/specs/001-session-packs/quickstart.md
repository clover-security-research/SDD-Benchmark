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
