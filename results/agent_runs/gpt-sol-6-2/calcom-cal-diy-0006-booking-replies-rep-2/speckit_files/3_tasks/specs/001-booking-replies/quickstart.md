# Booking Replies validation

Run these checks after implementing the [plan](plan.md). Use an isolated development database, a test SMTP sink and test mailboxes you control. Consult the [contracts](contracts/booking-replies.md) for ingress and user-facing expectations and the [data model](data-model.md) for state and retention.

## Local setup

1. Use the repository Node version and enable Corepack. Copy `.env.example` to `.env` if needed. Configure the development database, local application URLs, and SMTP sink. The provided PostgreSQL compose service listens on port 5450. MailHog accepts SMTP on 1025 and shows received mail on 8025.
2. Start services and apply the feature's migrations.

   ```bash
   corepack enable
   yarn install --immutable
   docker compose -f packages/prisma/docker-compose.yml up -d
   docker compose -f packages/emails/docker-compose.yml up -d
   yarn prisma generate
   yarn db-deploy
   yarn db-seed
   yarn dev
   ```

3. Set up one provider with a reachable HTTPS test endpoint or a local mTLS gateway, as appropriate. Configure the test inbound domain and accepted provider credentials and enable the instance rollout in admin flags. Run the existing task cron with the configured task authentication and short polling described in the plan. Keep the app, scheduler and SMTP sink active during tests.
4. Create a normal booking, a pending approval booking, a paid cancellable booking backed by the payment provider's test mode, and a seated event with two distinct seats. Use separate host, attendee, guest and outside mailboxes. Keep a booking created before enablement for lazy issuance.

## Acceptance scenarios

| Case | Actions | Expected |
| --- | --- | --- |
| Conversation and migration of old bookings | Send confirmation, request, reschedule, cancellation and both kinds of reminder. Reply to an enabled reminder, then reply to its relay. Repeat an eligible send for the older booking. | Same Reply-To per booking, number at subject end and configured From. Entries and one mail per eligible non-sender. The old booking gets its address at the first eligible send. |
| Routing and text | Send with a recognized token and conflicting subject. Then send to the fallback mailbox with subject only or known parent only. Repeat with an unknown token, ambiguous parent references, attachment-only mail, and HTML with signatures, quoted content and a long reply. | Routing follows precedence. Verified fallback reaches the correct Conversation. Ambiguous references yield no disclosure. Unknown tokens get at most the safe generic notice. Text and attachment notice match FR-003. |
| Commands and permissions | Cancel the paid booking with a reason. Confirm and decline separate pending requests as the verified host. Retry as attendee, outside sender, and with insufficient mailbox evidence. Try a missing required reason, a stale request, a misspelling and RESCHEDULE. | Compare state, audit, calendar, payment, notification, workflow and webhook effects against the existing flows. Wrong-role commands are ordinary messages with a denied audit. Failure notices reveal only permitted actions. |
| Seat privacy | Host posts and a seat replies with Show attendees on, then off. Inspect both seat pages and each SMTP message, including its roster and links. Cancel one seat. Toggle sharing back on and inspect private history again. | Shared entries appear only for eligible audiences. Private replies remain private. Slot survives single-seat cancellation. |
| Retry and daily quota | Submit the same authorized mail concurrently and via overlapping providers. Inject transient worker failure, then ambiguous mail submission. Send 51 ordinary entries on one UTC date and one after midnight. | One entry and at most one command effect and mail per recipient. Transient retries increase in delay and stop at three. Ambiguous submission is reconciled. Entry 51 is visible without email and the next day resets quota. |
| Provider acceptance | Repeat authenticated delivery with Postmark, Mailgun, SendGrid and direct Postfix or Exim forwarding. Keep the old adapter authorized during a primary switch. Submit an unauthenticated request separately. | Accepted requests acknowledge before processing, recent admin receipts show actual providers and outcomes, and unauthenticated mail never reaches a Conversation or action. |
| Disable and retention | Switch event off, then separately host off. Replay a previously queued reply after changing permissions. Reply to the old address and send another lifecycle email. Feed a bounce, an automatic reply and a blank reply. Age diagnostic fixtures past 30 days and run cleanup. | Current permissions control worker and views. Disabled mail lacks the reply address and safe historical mail gets only the generic notice. Automated and blank mail cause no outbound response. Aged diagnostics disappear and app logs omit bodies. |

## Automated checks and pilot measurements

Use the feature's test paths once implemented. The proposed naming gives targeted commands.

```bash
TZ=UTC yarn test bookingReplies
VITEST_MODE=integration TZ=UTC yarn test bookingReplies
yarn e2e booking-replies
yarn type-check:ci --force
```

For pilot validation, compare receipt timestamps to committed entries and successful SMTP submissions. Check that at least 95% of eligible normal-path replies meet 60 seconds. Compare legitimate pilot input counts with token, subject, parent and unmatched outcomes and verify fewer than 2% unmatched. Record first-attempt send-and-find success with design partners and check the 90% threshold. Verify all four inbound setups and record any permission, duplication or seat-disclosure failure as an acceptance failure.
