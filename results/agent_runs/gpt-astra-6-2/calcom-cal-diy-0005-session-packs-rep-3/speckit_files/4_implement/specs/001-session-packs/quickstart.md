# Validate Session Packs

Use this guide after implementing the [contracts](contracts/session-packs.md). Use a disposable PostgreSQL database, the repository's supported Node/Yarn environment, local email capture, the mock payment app and the task processor. Configure the root environment from `.env.example` with the local database URLs, auth secrets and web URL. Enable `MOCK_PAYMENT_APP_ENABLED` as in `apps/web/playwright/payment.e2e.ts`. Configure cron/task delivery in the test environment or invoke the scheduled handlers through the test harness with a controlled UTC clock.

From the repository root, initialize the configured development database and start the web app:

```sh
corepack enable
yarn install --immutable
yarn prisma generate
yarn workspace @calcom/prisma db-deploy
yarn db-seed
yarn dev
```

Use a coordinator with the payment app installed and no classes, six instructors with one public class each, one hidden class, a verified holder, a family member and an unrelated browser. Include a paid class, a seat-based class and a recurring class. Capture mail and existing booking-created payloads locally.

| Walkthrough | Expected result |
| --- | --- |
| Start with beta defaults. Enable Session Packs in admin. Time the coordinator publishing a six-session pack for the six classes. Search by instructor name, username and title. | Disabled initially. Once enabled, seller sees Packs. Hidden class excluded. Publish in under five minutes. Public sales page groups classes under all six instructors. |
| Start checkout as a signed-out buyer. Inspect pending purchase, complete mock checkout and replay provider confirmation. Repeat with failed/expired checkout. Race online checkout and Add holder for the final per-email place using differently cased addresses. | Pending has zero spendable sessions. Exactly one activation and receipt with title, allocation, expiry/validity and manage link. Offline sale activates immediately. Cap holds across both flows. Failed attempts grant nothing. |
| Edit price, allocation, validity and covered events, including a seventh class. Rename a covered class, duplicate and archive the offer, try deleting original and unused copy. | Existing terms persist. New coverage is immediately usable. Duplicate has its own slug and no buyers. Delete only the unused copy. Archive hides sales/tab and leaves holders able to book. |
| Follow the management link in unrelated, holder and member browsers. Try a forwarded link, guest-only email, unverified address and revoked member. Add five members, attempt duplicates, holder email and a sixth member. | Only verified current participants see shared history. Holder alone edits membership. No member notification. Linked bookings retain their normal access rules. |
| Book from web and embed. Try two dated packs, an unlimited pack, an exhausted pack and a preselection. Switch, opt out, change email during lookup, and submit a stale pack. Repeat with third-party cookies blocked. | Default order and labels match the contract. Opt-out restores normal checkout. Prior email data disappears. A selected eligible pack pays with zero extra charge. Stale selection produces the specified error. Event verification, confirmation and capacity rules still apply. |
| Book an event requiring confirmation. Retry submission and finalize jobs twice. Race two browsers for one remaining seat. With three remaining, request four recurring dates, then three with one unavailable occurrence. | Pending host approval spends once. Only one last claim succeeds. Four rejected before spending. Failed occurrence spends nothing. Accepted units stay unavailable to others while the worker is paused. |
| Move twice, replay the original cancellation and cancel the replacement at its start. Repeat after start, with one seat cancelled from a mixed-payment booking, with bulk series cancellation and a host request to reschedule. | Moves preserve one claim and a paid replacement. Only eligible current units return, once. Late cancellation gives no credit. Host request releases immediately. Compare ledger and remaining balance using the [model](data-model.md). |
| Credit two with a note, try reducing below committed usage, close, then return an eligible booking. Advance the clock past expiry on another purchase. | Only owner can adjust/close. History includes actor, note, booking and balance deltas. Expired/closed cannot spend. Return preserves status and booked appointments survive expiry. |
| Inspect organizer/attendee/guest messages and instructor booking view. Trigger transitions to one, advance to seven days before expiry and repeat scheduled processing. | Correct labels and post-booking balances. Manage access restricted by entitlement. Buyer receives one reminder per qualifying transition/window. Existing booking-created trigger includes purchase ID. |
| Compare the five metrics to fixture records. Run beta trial separately on web and embed. | Reconcile created offers, activated purchases, covered-booking share, time to first booking and unused at expiry. Record unaided first bookings / recognized participants on each surface, targeting at least 90%. Verify all six instructors see only ordinarily authorized bookings. |

Run the focused suites once the implementation adds the session-packs test cases (including a PostgreSQL concurrency suite under the feature directory and Playwright cases named for the feature):

```sh
TZ=UTC yarn test packages/features/session-packs
TZ=UTC yarn test packages/features/bookings/lib/handleCancelBooking/test/handleCancelBooking.test.ts
yarn e2e --grep 'Session Packs'
yarn e2e:embed --grep 'Session Packs'
yarn type-check:ci --force
```

For each payment app, exercise its sandbox or adapter fixtures for confirmed, duplicate, pending, expired, wrong-account and mismatched-amount confirmations. Verify ordinary paid bookings still complete their existing checkout.

## Local validation results

| Measure | Observed |
| --- | --- |
| Coordinator publishing | 24.317 seconds in Chromium from the editor to publication. The sales page displayed the six selected instructors. |
| Studio booking visibility | The six-instructor browser walkthrough displayed one authorized pack-paid booking per instructor, committed all six units to the same purchase and published a seventh covered class. |
| Web redemption | Automated Chromium walkthrough completed with a verified buyer. It switched packs, opted out, changed identity and confirmed a paid-with-pack booking with no booking payment. |
| Embedded redemption | Chromium completed the signed-out first redemption in a cross-site inline embed with third-party cookies blocked. A separate tab confirmed the email proof. The iframe exercised pack switching and clearing the former identity. The verified buyer saw two remaining sessions and a management link on confirmation. |
| Overspend and access | The competing final-session transaction test admitted one claim. The tested unrelated and removed member identities had no purchase access. |
| Reporting fixture | One new offer, one offline activation, one pack-paid booking out of two covered units, 300 seconds to first use and two unused sessions at expiry. |
| Unaided beta completion, web | 0 completions / 0 participants. The rate is undefined, so the 90% target remains unmeasured. |
| Unaided beta completion, embed | 0 completions / 0 participants. The rate is undefined, so the 90% target remains unmeasured. |

The focused Vitest run passed 53 tests in 12 files, including the existing recurring-booking and cancellation suites. Both web Playwright walkthroughs and the cross-site embed walkthrough passed. The migration applied against both empty and populated baseline schemas. The forced CI type check passed all nine tasks. Scoped Biome checks completed with warnings and no errors.

Provider validation used local adapter responses and a disposable PostgreSQL database. No live merchant accounts were used.
