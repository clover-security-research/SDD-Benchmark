# Validate Booking Replies after implementation

Use an isolated checkout database, local SMTP sink and test-mode calendar/payment integrations. From the root, configure .env from .env.example with development PostgreSQL URLs, NEXTAUTH_SECRET, CALENDSO_ENCRYPTION_KEY, EMAIL_FROM and SMTP host 127.0.0.1 port 1025. Set proposed INBOUND_EMAIL_DOMAIN to replies.example.test. Configure fixture credentials for each hosted adapter and isolate the local mail pipe to the MTA account.

```bash
yarn install --immutable
docker compose -f packages/emails/docker-compose.yml up -d
yarn prisma generate
yarn db-deploy
yarn db-seed
yarn dev
```

Run the configured Tasker processor/cron alongside the web server. Inspect MailHog at http://localhost:8025. Enable the Booking Replies flag for the test host and use the default-on host and event settings. Create a standard booking with a guest, two pending requests, a paid cancellable booking and two workshop slots. Use separate browser profiles for the host, individual seat links and a generic link.

| Exercise | Observable pass condition |
|---|---|
| Reply above a reminder quote, answer in the host panel, then send from a forwarded reminder. Inspect raw headers and each booking page. Repeat on a legacy booking. | Token stable across sends, subject number equals Booking.id, sender receives no copy, each eligible recipient gets one card. Only host sees outside mail. Legacy booking acquires one token even on concurrent sends. |
| Remove token, then remove subject marker and reply using only a known thread reference. Try an unknown token with a valid number, conflicting references and a disabled address. | Routes record number, thread or unmatched as appropriate. Closed destinations send the exact closed-address notice once. After host disablement new mail omits the booking Reply-To even when event permission is on. |
| Submit HTML-only, quote-only, signature-only, attachment-only, oversized text, automated response, bounce, typo and quoted CANCEL samples. | New text is bounded and escaped. Omitted attachments are counted. Empty/automatic mail generates no mail. Only a first-word command can enter verification. |
| Compare CANCEL with reason, CONFIRM and DECLINE with matching UI control runs. Try missing required reason, attendee CONFIRM, stale decision, forwarded host From, expired proof and double-click. Race an authorized POST with the UI action. | Only independently verified entitled actors change state. Observe normal calendar, payment/refund, notification, webhook and configured workflow effects once. Host history includes each attempt, actor, source and outcome. Unauthorized text is audience-limited and sender receives safe guidance. |
| Broadcast to 20 seats, reply from one seat and answer its parent. Repeat with visible attendees; cancel a paid seat. Inspect addresses, audience line, cards, list count, second slot and generic link. | Hidden seats receive individual broadcasts and cannot discover another seat’s question or identity. Visible discussion stays in the slot. Only the cancelled seat and its payment change. |
| Deliver the same logical mail via all four configured sources during a provider switch. Try wrong credentials and an unauthorized local caller. Interrupt the worker after enqueue and simulate transient failures and uncertain SMTP acceptance. | Accepted requests acknowledge within 10 s, each receipt identifies actual source, one logical entry exists. Increasing retries stop after three retries. Uncertain handoff awaits reconciliation. No body in worker logs. |
| Send 51 distinct entries including host posts and duplicates in one UTC day, then send after UTC midnight. As admin inspect latest receipts, advance test clock beyond 30 days and run cleanup. | First 50 entries eligible, entry 51 visible but suppressed, new day restores capacity. Admin sees newest 50, expired receipts disappear, non-admin access denied. Validate aggregate rates against fixture counts. |

Run focused tests from the root (the booking-replies test group is proposed), then the repository type check:

```bash
TZ=UTC yarn test booking-replies
TZ=UTC yarn test handleCancelBooking.test confirm.handler.test email-manager.test
yarn type-check:ci --force
```

Use the [interface contracts](contracts/interfaces.md) for ingress formats and access expectations and the [data model](data-model.md) for durable outcome checks.
