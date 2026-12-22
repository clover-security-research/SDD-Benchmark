# Validation Quickstart — Booking Replies

Run after implementation in a disposable development or staging instance. Use Node.js 22, the repository Yarn version, PostgreSQL, and an SMTP capture server or isolated test inboxes. Provider deliveries need an HTTPS staging hostname and an inbound test domain, plus provider-specific test credentials. The direct test needs a private mutually authenticated MTA handoff. Use environment-specific secrets and existing SMTP configuration.

From the repository root, install dependencies and use the repository [development setup](../../README.md#quick-start-with-yarn-dx):

```sh
corepack enable
yarn install --immutable
yarn dx
```

Apply the feature's migrations using the repository database setup if the disposable database already exists. Start the short-interval reply worker configured by the implementation, enable the rollout flag, and configure the inbound domain. Use the admin setup screen and [interface contract](contracts/booking-replies.md) to configure the adapters. Use a seeded admin, a host with a verified alias, test attendees and guests, and separate visible/hidden seated event types. Keep domain, provider and SMTP settings stable during each case except when explicitly testing migration.

```sh
TZ=UTC yarn test packages/features/bookings packages/features/tasker packages/emails packages/trpc/server/routers/viewer/bookings
yarn type-check:ci --force
```

Run relevant route and UI tests from their integration locations as part of feature verification. Use Biome on changed files before pushing. Run a targeted browser suite only under the repository's implementation-stage approval rules.

| Exercise | Expected result |
|---|---|
| Book before enabling replies. Enable, then generate organizer and attendee confirmation, reminder, cancellation and reschedule test messages. Reply from an attendee and then through the relay. | Stable address on mail for the same booking, numeric suffix, original SMTP sender, one copy per eligible recipient excluding sender, chronological authorized history. Strip To/Cc alias to test suffix fallback, then remove suffix to test parent fallback. Conflicting known destinations at the selected step do not route. |
| Forward a reminder to an assistant and reply as the assistant. Repeat with HTML-only text, quoted commands, signature commands, attached files, and an attachment-only message. | Outside content and identity appear only for the host. The fresh text alone is parsed, clipped and escaped. Attachments are omitted and counted. An empty reply with no omissions produces no message. A typo and RESCHEDULE remain ordinary messages. |
| Send trusted direct submissions for host CONFIRM and DECLINE on separate pending bookings, then authorized whole-booking and seat CANCEL on appropriate fixtures. Compare to the matching existing web action, including required reasons, payments/refunds, calendars, workflows, webhooks and notices. | Exact existing side effects, audit entries with email-reply source and successful Conversation outcomes. Repeat as a guest without required scope, as attendee CONFIRM, with an ambiguous seat, with spoofed From, and after the status changes. Verify no changes for those attempts and entitlement-filtered feedback. |
| Use 20-seat visible and hidden workshops. Post from the host, reply from a seat, then open the host and each seat view and inspect captured relay bodies, cards and participant lines. | A host announcement reaches eligible seats individually. Visible seat replies reach other eligible seats. Hidden seat exchanges stay within the seat and host, including on refresh, embed and direct page access. A shared UID alone cannot read seat exchanges. |
| Send the same identifiable email concurrently and through two configured providers. Restart the worker mid-process, simulate temporary worker and SMTP failures, then submit a new distinct command message. Inject a bounce and out-of-office message. | One logical conversation/audit operation and one relay per permitted recipient. Up to three increasingly delayed retries, no blind resubmission after uncertain transport acceptance, separately evaluated new command and suppression of automatic replies. |
| Send 51 eligible email and web messages in one UTC day, including concurrent arrivals at the limit. Send another after UTC midnight. | All eligible content remains available in Conversation, 50 messages at most relay, suppression is observable and the next UTC date has a fresh allowance. |
| Send via all four trusted setups, change the displayed provider during an in-flight delivery, and replay older replies after disabling the host or event type. | Verified deliveries keep working across provider transition. Forged intake fails. New disabled mail omits the feature address. Earlier replies only qualify for one generic unavailable notice when return identity is verified. |
| Inspect the admin screen and server logs, then use aged records and run diagnostics cleanup. Measure delivery in staging under normal load. | Admin sees the latest 50 statuses and safe context, older-than-30-day diagnostics expire, logs contain no bodies. Mailgun intake stays under 10 seconds and at least 95% of eligible replies are stored and sent within 60 seconds. |

For the direct smoke test, configure the Postfix transport or Exim pipe to invoke the operator gateway helper with the staging intake URL. Configure its client certificate and trust store centrally. Send one ordinary message through inbound SMTP and one command through authenticated submission from the host mailbox. Inspect the audit, captured mail and booking status. Repeat the command from unauthenticated SMTP with the same From header and verify that it cannot change booking state. Run each hosted provider's actual route against the same staging domain in turn so the test exercises its delivery signature and payload format.

Use beta telemetry and design-partner exercises to validate fewer than 2% legitimate unmatched replies and at least 90% first-attempt success sending and understanding audience visibility.
