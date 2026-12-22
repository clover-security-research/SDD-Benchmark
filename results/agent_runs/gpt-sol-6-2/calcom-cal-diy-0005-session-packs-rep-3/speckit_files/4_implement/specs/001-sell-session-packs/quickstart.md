# Quickstart — Validate Session Packs

Run these scenarios after implementation in a development checkout. Use the repository-supported Node version, Yarn via Corepack, a local PostgreSQL database, a test mail inbox, and a compatible installed sandbox payment app. For automated validation use the mock payment adapter. Prepare a coordinator with the payment app and six instructors with public events, plus one hidden event.

## Start the web workspace

From the repository root, populate `.env` for the local database, auth and test email transport using the repository setup guide. Configure sandbox callbacks and run the existing Tasker worker or cron in the test environment.

```bash
yarn install
yarn db-deploy
yarn prisma generate
yarn db-seed
yarn dev
```

Log in as an administrator and verify **Session Packs** starts off for beta defaults. Enable it in Admin Features, then open the coordinator's account.

## Verify the end-to-end flows

| Scenario | Action | Expected result |
| --- | --- | --- |
| Publish and sell | Create a pack covering six instructors. Search by instructor name, username and title. Buy as a guest with a sandbox payment. | Hidden events stay excluded. The profile tab and sales page show current coverage grouped by instructor. The owner's provider account receives funds and one purchase confirmation arrives after settlement. |
| Checkout races and retry | With a limit of one, open simultaneous checkouts for case/whitespace variants of an email. Replay the valid callback, delay another callback, and exercise a terminal failure with a fresh buyer. | At most one payable checkout occupies the limit. Pending purchases cannot spend. Duplicate success yields one activation and email. Verified terminal failure releases quota. |
| Web and embed | Enter a buyer email in both modes, including an iframe on a different origin, and complete email verification. Try different eligible packs and normal checkout. | Unverified input yields no private results. Earliest expiry is selected, pack booking skips payment and reports remaining units, and normal checkout still works. Host confirmation rules still apply. |
| Competing requests | Submit two independent bookings against a one-unit balance. Also submit insufficient recurrence/seat demand through the API and exercise a partially successful series. | Only one competing pack booking succeeds. Insufficient demand creates no funded booking or charge. A partial series consumes only the accepted occurrences and seats. |
| Recovery | Interrupt finalization after acceptance, retry the submission and run reconciliation. Separately simulate known failure before acceptance. | Accepted units stay unavailable and settle once. The pre-acceptance failure releases units. No duplicate booking notification results from redemption recovery. |
| Holder and member access | Issue manually, add a member, share the balance, remove the member, adjust with a note and close the purchase. Try the same operations as a member, guest and unrelated instructor. | Only the buyer changes membership and only the owner administers holders. No invitation is sent. Removed members and guests cannot view or spend. Adjustments, issuance and closure are auditable. |
| Coverage and archive | Add coverage and book it with an existing purchase. Hide/delete events, archive with a payable checkout, and try deleting the definition. | New coverage is immediate. When live coverage runs out sales pause. Archive hides the listing while existing purchases and payable checkouts remain valid. A definition with purchase history cannot be deleted. |
| Reschedule and cancel | Reschedule a funded occurrence, retry cancellation of the predecessor, then cancel the replacement. Exercise host Request reschedule, host rejection, and cancellation of one funded seat. | Transfer preserves paid status and balance. Only the current entitlement returns, once per affected unit. The existing cancellation deadline is enforced. |
| Expiry, email and integrations | Use a controlled clock and drive task retries for reminders. Inspect attendee and organizer emails and a booking-created webhook. | Expired/closed purchases cannot spend and existing appointments stay in place. Qualifying reminders each send once. Management links follow entitlement. Webhook includes only the optional opaque purchase reference for pack funding. |

Use the [contract](contracts/session-packs.md) for interface expectations and the [data model](data-model.md) to check durable balances and audit transitions. In usability sessions record the five-minute publish rate, unaided booking completion by mode, and ease rating. Under representative beta traffic measure verified lookup time from valid entry to rendered panel. Compare to SC-001–006 in the [specification](spec.md).

## Run focused checks

Use the changed test file paths once they exist. The following shell variables are placeholders for those paths.

```bash
TZ=UTC yarn test "$PACK_UNIT_TEST"
VITEST_MODE=integration TZ=UTC yarn test "$PACK_DB_TEST"
yarn e2e "$PACK_WEB_TEST"
yarn e2e:embed "$PACK_EMBED_TEST"
yarn type-check:ci --force
```

## Release the feature flag

From 2027-02-22, use Admin Features to enable Session Packs explicitly on partner instances. The deployed stable web version sets the default on v6.5 and later, starting 2027-04-12. The release default applies to the seeded flag. Admin edits record the updater and take precedence over the release default.

## Local implementation validation

- The additive migration applied successfully to a fresh local PostgreSQL database. The automated checkout scenarios use a mock provider.
- Live HitPay sandbox settlement still needs a sandbox merchant account and a publicly reachable callback URL. The recovery worker polls known requests and searches for the exact merchant reference after ambiguous creation. [HitPay payment status](https://docs.hitpayapp.com/apis/payment-request/get-payment-status) · [HitPay payment request search](https://docs.hitpayapp.com/apis/payment-request/get-payment-requests)
- The local race, return, and identity assertions are regression coverage for SC-004 and SC-006. The representative usability, traffic, and six-instructor design-partner measurements remain outstanding.

The implementation uses HitPay with SGD for launch checkout. It reuses the stable web release version reported by the application and preserves admin edits through the existing updater field.

| Acceptance criterion | Local evidence |
| --- | --- |
| SC-001 | The public sales route and visibility change passed in Playwright. The five-minute host usability target remains unmeasured. |
| SC-002 | A verified web buyer selected the earliest-expiring pack, switched funding, and reached the paid receipt. A cross-origin iframe exchanged proof after confirmation in a top-level tab, and the embedded Booker used it to spend a session and reach the paid receipt. The unaided completion and ease-rating targets remain unmeasured. |
| SC-003 | Lookup uses bounded indexed queries. The percentile target remains unmeasured under representative beta traffic. |
| SC-004 | In the last-unit race, one of two submissions reserved the unit. Partial-series recovery, repeated finalization, seat transfer, duplicate returns, past-booking cancellation, and expired-purchase rejection passed against PostgreSQL. |
| SC-005 | A fixture purchase used coverage across six instructors. Holder access was denied to all six instructor accounts. The design-partner run remains outstanding. |
| SC-006 | Focused tests rejected unmatched proof, mismatched nonce and purpose, removed-member access, and payment-detail disclosure to booking guests. Representative access testing remains outstanding. |

HitPay checkout uses a 30-minute payment request and validates a minimum price of SGD 0.30. [HitPay payment request parameters](https://docs.hitpayapp.com/apis/payment-request/create-request)

Local checks passed for 22 session-pack contract tests, 11 PostgreSQL integration tests, 36 existing booking and feature-flag regression tests, and four focused Playwright journeys. The forced CI type check passed. Biome completed with warnings.
