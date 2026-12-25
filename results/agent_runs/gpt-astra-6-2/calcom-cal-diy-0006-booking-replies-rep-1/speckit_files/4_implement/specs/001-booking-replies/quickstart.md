# Validate Booking Replies after implementation

Use an isolated PostgreSQL database, development SMTP catcher on port 1025, a host, two seat holders, a guest, an outside mailbox and a separate instance admin. Use a payment sandbox and calendar/webhook captures for action parity. Configure .env following the repository README, including database URLs, app/auth secrets, EMAIL_FROM, EMAIL_SERVER_HOST, EMAIL_SERVER_PORT and CRON_SECRET. Configure a test inbound domain, sources and flag as described in the [interface contract](contracts/booking-replies.md).

Implementation uses the cross-package changes, additive schema and streaming mailparser dependency specified in the plan. For local validation use the PostgreSQL and MailHog fixtures in packages/prisma/docker-compose.yml and packages/emails/docker-compose.yml. Use the bookingScenario calendar stub and MockPaymentService for deterministic effect counts, and the webhook capture fixture in apps/web/playwright/webhook.e2e.ts. Use a provider sandbox for actual financial settlement checks.

Set BOOKING_REPLIES_POSTMARK_USER and BOOKING_REPLIES_POSTMARK_PASSWORD for the Postmark source, BOOKING_REPLIES_MAILGUN_SIGNING_KEY for Mailgun and BOOKING_REPLIES_SENDGRID_PUBLIC_KEY for SendGrid. Configure the domain through Settings → Admin → Booking Replies. See [direct MTA setup](../../docs/booking-replies-direct.md) for the private listener and pipe transports.

From the repository root, prepare the development instance:

~~~sh
corepack enable
yarn install --immutable
yarn workspace @calcom/prisma db-deploy
yarn prisma generate
yarn db-seed
yarn dev
~~~

In a second shell with CRON_SECRET loaded, run the queue after each submission (or configure the existing minute cron):

~~~sh
curl --fail -H "Authorization: Bearer ${CRON_SECRET}" http://localhost:3000/api/tasks/cron
~~~

Create a one-on-one event and a two-seat event with two slots. Make one booking before enabling replies and another afterwards. Enable the flag, set the domain and leave both preference switches on. Use the booking mail captured by SMTP to obtain the real reply address and subject.

1. **Lifecycle and routing.** Inspect request, reminder, confirmation, reschedule and cancellation headers for host and participant mail. All mail for one booking has the same Reply-To and numeric suffix; the other booking has a different address. Reply to the confirmation and reminder. Repeat after dropping the token, then after dropping the subject suffix while retaining the original parent Message-ID. Try a parent referencing an inbound turn. Verify the admin method each time. A bad token, conflicting number, ambiguous parent or disabled booking produces only the generic closure.
2. **Providers and retries.** Submit equivalent messages via each configured vendor's actual inbound setup and the private direct route. Switch the selected provider while an old source is delivering. Verify the actual source, one logical message, and acknowledgment under 10 seconds for Mailgun. For direct delivery, run the command below on the allowed mail host. Verify a public direct connection and a hosted request with an invalid credential cannot enqueue. Stop a worker after the first recipient, restart and run cron. Verify one copy per eligible inbox and one entry. Simulate known transient failures at each retry and inspect terminal status after three retries. Simulate ambiguous SMTP acceptance and confirm it is surfaced without automatic resend.
3. **Text and scope.** Reply with HTML only, signature, quoted CANCEL and two attachments. Check escaped fresh text and count, then test attachment-only, blank, auto-reply and bounce mail. Test a 10,001-character message. Forward a reminder to the outside mailbox and reply there. Only the host receives/sees that entry. A private card must never reach the outsider. Check relay From, reschedule link, visible roster and sender exclusion.
4. **Commands.** On equivalent pending bookings compare host CONFIRM and DECLINE with web actions. Try a verified secondary mailbox, lowercase keywords, first-line reasons, missing required reason, expired deadline, repeated and ended-booking decisions. Try attendee CONFIRM and a claimed but unproved host. Verify no unauthorized change, ordinary delivery for disallowed text and private explanation. Complete a recorded-mailbox challenge once, then replay it. Compare calendar, notices, history source, workflows, webhook counts, fees and refunds with web controls. Cancel a paid booking and a single paid seat. Exercise multi-seat and last-seat cases and reject ambiguous seat/charge mapping without mutation.
5. **Audience and pages.** Open host details and each participant's booking page in separate sessions. Compare chronological entries and list counts. Post a host announcement and a private seat response. Toggle Show attendees and repeat in both slots. Hidden peers see no names, mail, links, counts or history belonging to each other. Changing visibility or reusing another participant's shared booking URL cannot expose old private replies. A team administrator without host entitlement cannot post as the host.
6. **Limits and operations.** Send 51 distinct messages to one booking below a fixed test clock on one UTC date. Expect 50 allocated relays independent of fan-out, 51 eligible entries, a limit outcome and a new allowance after midnight. Toggle each preference, flag and domain individually. Check old mail gets closure and new outbound mail lacks booking Reply-To. Verify only instance admins can read the latest 50 deliveries, inspect all four setup instructions, advance the clock 30 days and run cleanup. Check aggregates against fixture counts and inspect logs for absence of bodies and credentials.
7. **Beta acceptance.** Ledgerline decides a pending intake, Northfield cancels a paid booking, Cohort Studio privately announces within one slot and Hartmann & Vogel receives a direct mail reply. Record actual inbox and side-effect counts, forbidden-view checks, hourly provider totals and unmatched rate against SC-001–004.

For a direct smoke test set REPLY_ADDRESS to the captured Reply-To and DIRECT_URL to the private direct endpoint. Use a recorded test attendee as the sender:

~~~sh
printf 'From: %s\r\nTo: %s\r\nSubject: Running late\r\nMessage-ID: <%s@local.test>\r\n\r\nTen minutes late.\r\n' \
  "$ATTENDEE_EMAIL" "$REPLY_ADDRESS" "$(date +%s)" |
  curl --fail -H 'Content-Type: message/rfc822' -H "X-Envelope-To: $REPLY_ADDRESS" -H "X-Envelope-From: $ATTENDEE_EMAIL" --data-binary @- "$DIRECT_URL"
~~~

Run the focused validation suites introduced with the feature and type-check the monorepo:

~~~sh
TZ=UTC yarn test booking-replies
yarn type-check:ci --force
~~~


## Local validation and rollout evidence

The local environment uses PostgreSQL 16, MailHog, a private Postfix pipe and the repository's calendar, webhook and payment fixtures. To run the PostgreSQL and SMTP integration scenarios, set the same application/database/SMTP environment used by the web process, set `BOOKING_REPLY_SMTP_FIXTURE=1`, set `BOOKING_REPLY_MAILHOG_URL` to the catcher's HTTP origin and run `VITEST_MODE=integration TZ=UTC yarn test booking-replies`. The paid-seat tests capture refund and no-show fee calls at the payment service boundary. The mail catcher tests inspect the delivered MIME, including each seat’s roster and links. Browser scenarios cover mailbox proof, chronological pagination, private answers after changing visibility, and administrative diagnostics.

For an interrupted booking action, inspect the operation and its targets in Admin → Booking Replies. Compare each target to its provider receipt, booking record, calendar reference or charge before recording the disposition. An interrupted SMTP handoff can be correlated using its original Message-ID. Do not infer acceptance from the absence of a delivery failure.

The 2027 rollout measurements require partner environments. As of December 24, 2026, the January 25 demo, February 22 beta, March 15 paid/seated review and April 5 GA windows have not opened. Local fixture results do not establish the partner cohort or its unmatched rate.

On December 24, 2026, the fresh-database migration succeeded. The focused regression run passed 67 tests, the PostgreSQL/SMTP integration run passed nine scenarios, and the targeted Chromium run passed four scenarios. The forced CI type check passed all nine tasks. These runs used sandbox fixtures and captured provider calls.
