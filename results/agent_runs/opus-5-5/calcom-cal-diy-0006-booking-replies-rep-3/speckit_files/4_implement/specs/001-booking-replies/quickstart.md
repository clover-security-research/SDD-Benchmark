# Quickstart: validating Booking Replies

**Feature**: `001-booking-replies` | **Plan**: [plan.md](./plan.md)

This guide proves the feature works end to end. It only references contracts and the data model and contains no implementation. Payload shapes are in [contracts/inbound-endpoints.md](./contracts/inbound-endpoints.md) and [contracts/inbound-email.md](./contracts/inbound-email.md). Entities are in [data-model.md](./data-model.md).

## Prerequisites

- Local dev set up per `agents/rules/reference-local-dev.md` (Postgres, `.env`, `yarn`, `yarn workspace @calcom/prisma db-migrate`).
- `yarn prisma generate` after pulling the migrations.
- A local SMTP catcher for outgoing mail: `packages/emails/docker-compose.yml` (MailHog), with `EMAIL_SERVER_HOST=localhost`, `EMAIL_SERVER_PORT=1025`.
- Test users `free` / `pro` (password = username).

## Configure an instance (local, own-mail-server route, no third party)

Add to `.env`:

```
BOOKING_REPLIES_INBOUND_DOMAIN=replies.localhost
BOOKING_REPLIES_PROVIDERS=mta
BOOKING_REPLIES_MTA_SECRET=<openssl rand -hex 32>
BOOKING_REPLIES_MTA_AUTHSERV_ID=mx.replies.localhost
BOOKING_REPLIES_PROCESS_INLINE=1
```

Enable the flag as instance admin: **Settings → Admin → Features → `booking-replies` on**. Start the app with `yarn dev`.

Create the pipe-script config file:

```
printf 'URL=http://localhost:3000/api/booking-replies/inbound/mta\nSECRET=%s\n' "$BOOKING_REPLIES_MTA_SECRET" > /tmp/br.conf && chmod 600 /tmp/br.conf
```

Simulate a reply. This is a fixture `.eml` with `To: reply+<token>@replies.localhost`, plus an optional `Authentication-Results: mx.replies.localhost; dmarc=pass header.from=<domain>` as its **first** header:

```
CALCOM_BOOKING_REPLIES_CONF=/tmp/br.conf sh packages/features/booking-replies/mta/calcom-booking-replies-pipe.sh < reply.eml; echo "exit=$?"
```

To get the token, book an event as an attendee, open the confirmation email in MailHog and read the `Reply-To` header.

## Automated test suites

```
TZ=UTC yarn vitest run packages/features/booking-replies            # unit: parsing, auth, matching, classification, recipients, sanitising, state machine
TZ=UTC yarn vitest run packages/emails/templates                     # BaseEmail Reply-To/subject/Message-ID injection
VITEST_MODE=integration TZ=UTC yarn vitest run booking-replies     # *.integration-test.ts (DB): endpoint → task → message/deliveries, idempotency
yarn type-check:ci --force
yarn biome check --write .
```

Playwright E2E (ask before running the full suite): `apps/web/playwright/booking-replies.e2e.ts`. It covers US1, US2, US3 and US6 through the `mta` route with signed fixtures.

## Validation scenarios

Each row maps to a spec acceptance scenario. The **Expected** column is what must be observed in MailHog, in the database, or in the UI.

| # | Scenario (spec ref) | Steps | Expected |
|---|---|---|---|
| 1 | Reply-To and subject (FR-001/004, US6-4) | Book any event | Every booking email: `Reply-To: reply+<16 base32>@replies.localhost`, subject ends `[#<id>]`, `From` unchanged. Turn the account toggle off and book again → no reply address, subject unchanged |
| 2 | Message relay (US1-1/2/3) | Booking with host, attendee and 2 guests. Pipe a reply from the attendee | One relay to the host and one to each guest (separate emails), none to the attendee. From is `"<Name> via Cal.diy"`. Message shows in host sheet and on `/booking/<uid>`. Host reply via pipe → attendee and guests receive it |
| 3 | Conversation line (US1-4, FR-024) | Inspect the relay in #2 | "In this conversation" lists only people on the booking |
| 4 | Outside sender (US1-5, D9) | Pipe with `From: sam@example.org` + valid token | Relay to the host only. Host panel shows "(not on this booking)". Attendee page doesn't show it |
| 5 | Web panel (US1-6) | Host sends from the booking details sheet | Same relay as #2 |
| 6 | Quote / attachment / HTML (US1-7/8) | Pipe fixtures with quoted history, an attachment, and HTML only | Only the new text is saved. "1 attachment was not included". No markup |
| 7 | CANCEL authenticated (US2-1/2) | Attendee pipes `cancel feeling unwell` with trusted `dmarc=pass` | Booking CANCELLED, reason "feeling unwell", normal cancellation emails, "Cancelled by reply from …" line |
| 8 | CANCEL unauthenticated (US2-6, D1) | Same as #7 without a trusted A-R header (or with a forged one *below* the top) | Booking unchanged. Action-link email to the attendee's on-file address with their Cancel link. "awaiting confirmation" line |
| 9 | Seat CANCEL (US2-4, D4) | Seated event, 3 seats. Seat 2 pipes CANCEL (auth) | Only seat 2 removed. The session and other seats unchanged |
| 10 | Fee parity (US2-3, D7) | Paid event with no-show fee hold. Attendee CANCEL inside the window | Same fee/refund outcome as the attendee Cancel link |
| 11 | CONFIRM / DECLINE (US3-1/2) | Event requiring confirmation. Host pipes `CONFIRM` (auth) | ACCEPTED, normal confirmation emails. Repeat with `DECLINE fully booked` on a new booking → REJECTED with the reason |
| 12 | Non-host CONFIRM (US3-3, G4) | Attendee pipes `CONFIRM` (auth) | Still PENDING. Relayed as a message. Notice `host_only` without buttons |
| 13 | Forged host (US3-4) | `From: <host>` without trusted auth, `CONFIRM` | Still PENDING. Confirm/Decline email to the host's **account** email |
| 14 | Hidden attendees (US4-3/4, D3) | Seated event, "Show attendees" off. Seat 1 pipes a message | Host only receives it. Seat 2's page doesn't show it. Seat emails say "<host> and the other attendees of this session" |
| 15 | Host broadcast (US4-1/5) | Host message on the same session | Every seat gets a separate email |
| 16 | Automatic mail (US5-1) | Pipe fixtures with `Auto-Submitted: auto-replied`, a `multipart/report` bounce, an OOO subject | Log `IGNORED/automatic`. Nothing saved or sent |
| 17 | Cap (US5-2) | Pipe 51 messages to one booking | 50 relayed, the 51st saved with `CAPPED`. Host sees "relaying paused" |
| 18 | Misspelt (US5-3) | `CONFRIM` from host (pending) | Relayed as a message. Host notice with Confirm/Decline buttons |
| 19 | Unknown token / disabled (US5-4, FR-033) | Pipe twice to `reply+aaaaaaaaaaaaaaaa@…` from the same sender | Exactly one "no longer accepts replies" email, no booking data |
| 20 | Duplicate (FR-027) | Pipe the same `.eml` twice | Second response `{"status":"duplicate"}`. One message |
| 21 | Endpoint auth (US7-4, FR-038/039) | `curl` without/with a wrong Bearer. Set `BOOKING_REPLIES_MTA_SECRET=` empty. Call `/inbound/postmark` while only `mta` is listed | 401, 401, 401, 404. No message rows |
| 22 | Provider migration (US7-5) | `BOOKING_REPLIES_PROVIDERS=mta,mailgun` and a signed Mailgun fixture (HMAC with a test key) | Both routes accepted. Replay of the same Mailgun token → 401 |
| 23 | Admin page (US7-2, FR-035) | As `pro` (non-admin) open `/settings/admin/booking-replies` → redirect. As admin → page | Admin page shows provider, domain, steps, and the last 50 rows with no bodies |
| 24 | Retention (FR-042) | Backdate a log row by 31 days. `curl -H "authorization: $CRON_API_KEY" localhost:3000/api/cron/booking-replies-cleanup` | Row deleted |
| 25 | Logs (FR-044) | `grep` app logs for a unique phrase used in the message bodies of #2–#18 | No match |

## Done when

All 25 scenarios pass, the automated suites are green, and `yarn type-check:ci --force` reports no new errors compared with `main`.

## Validation record (implementation run, 2026-12-12)

No full local instance (Next.js server + MailHog + MTA) was started during implementation. Starting one needs a full build, which requires sign-off. Each scenario was checked against the closest automated coverage instead: integration tests run against a real Postgres through the `mta` endpoint service and the DB tasker, with emails captured in `INTEGRATION_TEST_MODE`. Paste this table into the PR description and re-run the manual walkthrough on a staging instance before merging step 12.

| # | Result | Evidence |
|---|---|---|
| 1 | Pass (automated) | `packages/emails/templates/booking-reply-emails.test.ts`, BaseEmail reply-context tests, US6 settings tests |
| 2, 3, 5 | Pass (automated) | `BookingReplyMessageFlow.integration-test.ts`, `BookingReplyConversationService.test.ts`, tRPC handler tests |
| 4 | Pass (automated) | `BookingReplyMessageFlow.integration-test.ts` (outside sender), conversation visibility tests |
| 6 | Pass (automated) | `lib/text/*.test.ts`, adapter fixture tests |
| 7, 8, 9 | Pass (automated) | `BookingReplyCancelFlow.integration-test.ts` (real cancel service) |
| 10 | Not verified | Same `handleCancelBooking` path as the Cancel link. Needs a paid-event manual check |
| 11, 12, 13 | Pass (automated) | `BookingReplyConfirmFlow.integration-test.ts` |
| 14, 15 | Pass (automated) | `BookingReplySeatedFlow.integration-test.ts` |
| 16–20 | Pass (automated) | `BookingReplySafety.integration-test.ts`, `InboundEndpointService.integration-test.ts` |
| 21, 22 | Pass (automated) | `InboundEndpointService.test.ts` / `.integration-test.ts`, Mailgun adapter replay tests |
| 23 | Partially automated | Admin `getStatus` handler + `BookingReplyAdminService.test.ts`. The page redirect needs a manual check |
| 24 | Pass (automated) | cron route test + `BookingReplyAdminService.test.ts` (cleanup) |
| 25 | Pass (manual review) | Log statements audited (T176): only provider, IP, ids and reason codes are logged |

Playwright: `apps/web/playwright/booking-replies.e2e.ts` covers US1, US2, US3, US4 and US6. It skips itself unless the web server runs with `BOOKING_REPLIES_PROVIDERS` including `mta`, `BOOKING_REPLIES_MTA_SECRET` and `BOOKING_REPLIES_PROCESS_INLINE=true`. It was not run locally: running E2E needs sign-off.
