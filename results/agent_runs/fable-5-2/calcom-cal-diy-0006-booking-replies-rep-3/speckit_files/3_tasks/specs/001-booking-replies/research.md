# Research: Booking Replies

**Date**: 2026-12-25 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

Nobody was available to answer questions. Every open point was decided here. Decisions that depart from the spec or from a repository rule are marked **Needs confirmation**.

Sources: the code in this checkout (paths given), and the public documentation of Postmark (inbound webhook), Mailgun (receiving by HTTP) and SendGrid (Inbound Parse), read on 2026-12-25.

## What the codebase looks like today

These facts shape most decisions below.

- **One send point.** Every email goes through `BaseEmail.sendEmail()` in `packages/emails/templates/_base-email.ts`. All booking templates extend `OrganizerScheduledEmail` or `AttendeeScheduledEmail`. Each template builds its own `subject` and `replyTo` inline; there is no shared builder. In test mode the payload is captured before the final payload is assembled.
- **Reply-To today** lists the other people on the booking (`packages/lib/getReplyToHeader.ts`), or the event type's `customReplyToEmail`.
- **`calEvent.uid` is reliable, `calEvent.bookingId` is not** (set in only three call sites).
- **No workflows in this fork.** The only reminder email is the organizer's pending-request reminder (`apps/web/app/api/cron/bookingReminder`), which is a normal `BaseEmail` template.
- **Cancel** is `handleCancelBooking` (`packages/features/bookings/lib/handleCancelBooking.ts`). It treats the caller as host when `userId` equals the booking's owner or `cancelledBy` equals the owner's email. `cancelledBy` is an unchecked string. A seat is cancelled when `seatReferenceUid` is passed. The no-show fee is skipped only when `userId` is the owner.
- **Confirm/decline** is `confirmHandler` in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, also called by the email buttons (`apps/web/app/api/link/route.ts`, `apps/web/app/api/verify-booking-token/route.ts`). Its own comment says it should become a service.
- **Guests get no Cancel link.** `packages/emails/src/components/ManageLink.tsx` renders links only for the first attendee, the organizer and team members.
- **Reschedule creates a new `Booking` row** (`fromReschedule` = old uid; old row set to `CANCELLED` with `rescheduled = true`), except a host moving a seated booking to an empty slot, which updates the row in place.
- **`booking-audit` exists but nothing writes to it**, it only records for organizations, and the history view in `BookingDetailsSheet.tsx` has been removed.
- **Async work**: the internal tasker (`packages/features/tasker`) stores tasks in the `Task` table and is driven by `GET /api/tasks/cron` (`Bearer CRON_SECRET`). It retries (`maxAttempts`), does not lock rows, and logs full payloads with `console.info`. Its cleanup is a no-op.
- **Rate limiting** (`packages/lib/rateLimit.ts`) is Unkey and does nothing when Unkey is not configured. Redis is also optional.
- **Public booking page** (`/booking/<uid>`) opens for anyone who knows the uid. On seated events, attendees are hidden unless the event type's `seatsShowAttendees` is on or the viewer is the host (`apps/web/lib/booking.ts`).
- **Webhook routes** use `defaultResponderForAppDir`. No route in `apps/web/app/api` uses a timing-safe comparison, there is no body size limit anywhere, and one existing route skips its signature check in test mode. None of these habits is copied.

---

## R-01 Reply address and booking number

- **Decision**: The address is `reply+<token>@<BOOKING_REPLIES_DOMAIN>`. `<token>` is 20 characters of lower-case base32 from `crypto.randomBytes` (100 bits). It is stored on a `BookingConversation` row (one per booking). The subject suffix is ` [#<Booking.id>]`. Outgoing Message-IDs are `<br.<conversation id>.<random>@<reply domain>>`; the conversation id is not a secret.
- **Rationale**: Plus-addressing is supported by all four inbound options. Lower-case base32 survives mail systems that change the case of the local part, and 20 characters keep the whole address well under one header line (FR-002). The token never appears in a Message-ID because Message-IDs travel further than addresses (forwards, `References`).
- **Alternatives considered**: A signed token derived from the booking uid (no storage, but cannot be revoked and is long). Using `Booking.uid` itself (the uid already appears in links and calendar invites, so it is not a secret from guests). One subdomain per booking (needs wildcard MX and breaks Postmark's single inbound address).

## R-02 Where the Conversation lives; reschedule carry-over

- **Decision**: `BookingConversation.bookingId` is a unique foreign key to `Booking` with `onDelete: Cascade`; messages cascade from the conversation (FR-039). `BookingReplyAddressService.resolveCurrent()` follows the reschedule chain forward (`Booking.fromReschedule`, at most 10 steps) and re-points the conversation to the newest booking. It runs both when an email is sent and when a reply arrives. On a seated event the booking row is the time slot, so "per time slot" (FR-027) needs nothing extra. **Needs confirmation** (schema change).
- **Rationale**: One row to re-point keeps the token and all messages (FR-005). Bookings created before the feature get their conversation the first time an email is sent (FR-003). Booking deletion only happens by cascade from the owner, and the cascade continues to messages.
- **Alternatives considered**: A `conversationId` column on `Booking` (adds a column to the hottest table and needs copying at every reschedule path, of which there are five). Messages keyed by `bookingUid` without a foreign key, like `BookingAudit` (would not be deleted with the booking).

## R-03 Adding Reply-To and the subject suffix to every booking email

- **Decision**: Add one protected async hook, `decoratePayload(payload)`, to `BaseEmail`. `sendEmail()` calls it on the result of `getNodeMailerPayload()` before both the test-mode capture and the real send. `OrganizerScheduledEmail` and `AttendeeScheduledEmail` override it once: they ask `BookingReplyAddressService` (by `calEvent.uid`) whether Booking Replies is enabled for this booking and, if so, replace `replyTo`, append the subject suffix, set `messageId`, and merge headers. If the service says no, the payload is returned untouched (FR-036, US4.1, US7.2).
- **Rationale**: About 22 templates inherit from those two classes, and templates are also created outside `email-manager.ts` (cron route, platform library). One hook covers them all and cannot be forgotten by a future template. Running before the test capture lets tests assert the result.
- **When enabled, Reply-To is only the booking's reply address.** The other attendees and `customReplyToEmail` are dropped from Reply-To, otherwise replies would bypass the Conversation. A host who wants their custom reply address keeps it by turning Booking Replies off for that event type.
- **Alternatives considered**: Editing each template (22 places to keep in sync). Decorating in `email-manager.ts` entry functions (misses templates created elsewhere). Changing `getReplyToHeader` (not used by six templates, and cannot change the subject).

## R-04 Inbound entry points and how each proves its source

- **Decision**: One route, `POST /api/booking-replies/inbound/[provider]`, with `provider` one of `postmark`, `mailgun`, `sendgrid`, `smtp`. A provider is live only while its secret is set; with no secret the route answers 404 for that provider (FR-007). Several can be set at once (FR-008). Secrets shorter than 32 characters are treated as not set.

  | Provider | Proof | Why |
  |----------|-------|-----|
  | Postmark | HTTP Basic credentials in the webhook URL, compared with `BOOKING_REPLIES_POSTMARK_SECRET` | Postmark does not sign inbound webhooks |
  | SendGrid Inbound Parse | HTTP Basic credentials in the webhook URL, compared with `BOOKING_REPLIES_SENDGRID_SECRET` | The Inbound Parse documentation describes no signature |
  | Mailgun | Mailgun's own `timestamp` + `token` + `signature` (HMAC-SHA256 with the webhook signing key, `BOOKING_REPLIES_MAILGUN_SIGNING_KEY`); timestamp must be within 5 minutes | Native, per-request, cannot be replayed later |
  | Own mail server | `X-Cal-Timestamp` and `X-Cal-Signature` = HMAC-SHA256(`BOOKING_REPLIES_SMTP_SECRET`, timestamp, envelope sender, envelope recipient and raw body joined by "."); timestamp within 5 minutes | Needs only `openssl` and `curl` on the mail server |

  All comparisons hash both sides and use `crypto.timingSafeEqual`. There is no test-mode bypass. The recipient domain must equal `BOOKING_REPLIES_DOMAIN`.
- **Rationale**: Each provider gets the strongest proof it supports. A shared secret for the own-mail-server option is what the spec's Assumptions ask for.
- **Alternatives considered**: IP allow-lists (provider ranges change; useless for self-hosted). One secret for all providers (cannot rotate one provider during a migration). Polling a mailbox over IMAP (new long-running process; the PRD chose push).

## R-05 Own mail server

- **Decision**: Ship `deploy/booking-replies/calcom-reply-pipe.sh` and a Postfix example (`master.cf` pipe transport and `transport` map for the reply domain). The script posts the raw RFC 822 message as `message/rfc822`. The app parses it with `mailparser`. The operator sets `BOOKING_REPLIES_SMTP_AUTHSERV_ID` to the name their mail server writes in `Authentication-Results` (OpenDKIM, OpenDMARC or Rspamd).
- **Rationale**: No third party is involved (FR-006, US4.5). A raw post keeps the script trivial and puts all parsing in tested application code.
- **Alternatives considered**: An SMTP listener inside the app (cannot run on serverless hosting; a new exposed port). A richer script that parses mail itself (untested code on the operator's server).

## R-06 What "verified" means for each inbound option

- **Decision**: A sender is verified when the receiving system reports one of the following for the message, and the domain it reports is **aligned** with the From domain (equal, or one is a subdomain of the other, and the shorter has at least two labels):
  - DKIM pass for an aligned signing domain, or
  - SPF pass with an aligned envelope sender, or
  - DMARC pass for the From domain.

  A From line with more than one address, or none, is never verified.

  | Provider | Where the assessment is read | Status |
  |----------|-----------------------------|--------|
  | SendGrid | Form fields `dkim` (for example `{@example.com : pass}`), `SPF`, and `envelope.from`. These are fields of the HTTP form, not headers of the message | Ready |
  | Own mail server | Only `Authentication-Results` headers whose first token is the configured authserv-id, taken from the top of the header block and stopping at the first header that is not one of them. If the authserv-id is not configured: never verified | Ready |
  | Postmark | `X-Spam-Tests` in the `Headers` array: `DKIM_VALID_AU` (valid signature of the author's domain). `SPF_PASS` alone is not used because the envelope sender is not given | **Gated**, see below |
  | Mailgun | `X-Mailgun-Dkim-Check-Result` and `X-Mailgun-Spf` in `message-headers`, with `sender` as the envelope sender. A DKIM pass counts only if every `DKIM-Signature` in the message has an aligned `d=`, because Mailgun does not say which signature passed | **Gated**, see below |

- **Gate for Postmark and Mailgun. Needs confirmation.** Both put their assessment among the message's headers, and their documentation does not say what happens when the sender's message already carries a header with the same name. If a sender could plant `X-Spam-Tests: DKIM_VALID_AU`, a made-up From line would be verified, which is the exact failure SC-006 forbids. So each adapter has a constant `SENDER_AUTH_TRUSTED`, initially `false`, that makes it report every sender as unverified. It is switched to `true` in a PR that adds captured fixtures from a real account showing (a) a normal authenticated message, (b) a message that carries a planted copy of the header. Even when trusted, the adapter accepts the header only if it occurs exactly once.
- **Rationale**: FR-013 says only the receiving system's own assessment counts. Failing towards "unverified" loses no mail (FR-014) and costs one click for a command (FR-015). In the pilot about 14% of genuine replies failed authentication anyway, so the one-click path must be good regardless.
- **Alternatives considered**: Verifying DKIM ourselves with `mailauth` (possible for the raw option only; providers do not hand over the unmodified message by default, and SPF cannot be checked without the connecting IP). Using the public suffix list for alignment (`tldts` is only a transitive dependency; the simple rule is stricter in the cases that differ, because sibling subdomains never align).

## R-07 Acknowledge quickly, process afterwards, process once

- **Decision**: The route does: check proof → enforce size → parse into a normalised envelope → compute a dedupe key → insert an `InboundEmail` row (`QUEUED`) → create a `processBookingReply` task whose payload is only `{ inboundEmailId }` → answer 200. A unique index on the dedupe key makes a repeated delivery a no-op that also answers 200. The task claims the row with a conditional update (`QUEUED` → `PROCESSING`), because the tasker can hand the same task to two runs. `maxAttempts` is 5 with a one-minute minimum interval; after the last failure the row is `FAILED` with the reason.
  - Dedupe key: provider + the provider's message id when there is one (Postmark `MessageID`, Mailgun `token`), else the `Message-ID` header, else a SHA-256 of from, to, date, subject and body.
  - The text body is kept on the `InboundEmail` row only until processing ends, then set to null. The task payload never contains text, because the tasker logs payloads (FR-039).
  - Processing writes two checkpoints on the row, `commandAttemptedAt` and (per recipient) `BookingMessageDelivery`. A retry that finds `commandAttemptedAt` set reads the booking's current state to learn the outcome and does not run the command a second time. A retry skips recipients that already have a delivery row.
- **Rationale**: Works on every instance (see Complexity Tracking in the plan). The operator must have `/api/tasks/cron` scheduled every minute; the admin page says so and shows entries that stay `QUEUED`.
- **Alternatives considered**: Processing in the request (provider time-outs cause retries; no retry on our failures). Trigger.dev (not available to self-hosters). Next.js `after()` (no retry, lost on crash).

## R-08 New dependencies

- **Decision**: Add `mailparser` (raw MIME, own-mail-server option), `html-to-text` (HTML-only replies, FR-017) and `email-reply-parser` (text above the quoted history and signature). Versions are pinned to the latest stable release when PR 3 is written; none is in `yarn.lock` today. **Needs confirmation** (repository rule: ask before adding dependencies).
- **Rationale**: All three are inputs to security decisions (what is the first word, what is the From address). Maintained parsers are safer than new regular expressions. `extractReplyText` wraps the reply parser and adds the rules the spec needs: cut at 10,000 characters with a flag, count attachments, treat an empty result as "ignore".
- **Alternatives considered**: Provider-stripped text (`StrippedTextReply`, `stripped-text`): exists for two of four options and would make behaviour differ by provider. `turndown`: outputs Markdown. `postal-mime`: fine, but `mailparser` shares maintainers and conventions with `nodemailer`, which the repository already uses.

## R-09 Reading the reply: commands, typos, automatic mail

- **Decision** (all pure functions in `lib/parse`, exhaustively unit-tested):
  - `parseCommand(text)`: take the first whitespace-separated word of the extracted text, strip leading and trailing punctuation, upper-case it. If it equals `CANCEL`, `CONFIRM` or `DECLINE` it is a command; the reason is the rest of the first line, trimmed, at most 500 characters. For `CONFIRM` the rest is ignored. If the word is at optimal-string-alignment distance 1 from a keyword it is a **typo**: a message plus a notice. (Plain Levenshtein would put the spec's own example "CANCLE" at distance 2, so transpositions count as one edit.) Anything else is a message (FR-018).
  - `detectAutoReply(headers, envelope)`: true for `Auto-Submitted` other than `no`; `Precedence: bulk|junk|list|auto_reply`; `X-Autoreply`, `X-Autorespond`, `X-Auto-Response-Suppress`; `List-Id` or `List-Unsubscribe`; empty envelope sender; `multipart/report`; From local part `mailer-daemon` or `postmaster`; our own `X-Cal-Booking-Reply` header; From equal to the instance's `EMAIL_FROM`. Such mail is logged as `IGNORED` and never answered (FR-032).
  - Outgoing relays and notices carry `Auto-Submitted: auto-generated` and `X-Auto-Response-Suppress: All`, which stops well-behaved responders from answering them.
- **Alternatives considered**: Looser keyword matching anywhere in the first line (the PRD decided against). Treating typos as commands (spec edge case forbids).

## R-10 Carrying out commands with the sender's own rights

- **Decision**:

  | Command, verified sender | Call | Key arguments |
  |--------------------------|------|---------------|
  | `CANCEL`, host | `handleCancelBooking` | `userId = booking.userId`, `cancelledBy = host email`, `allRemainingBookings = false` |
  | `CANCEL`, attendee | `handleCancelBooking` | `userId = -1` (what the public cancel route passes), `cancelledBy = email on the attendee record`, on seated events `seatReferenceUid` of that attendee's seat |
  | `CONFIRM` / `DECLINE`, host | `BookingConfirmService` (extracted from `confirmHandler`) | acting user = booking owner, `confirmed`, `reason`, `recurringEventId` as the button passes it |

  Before calling, `BookingReplyCommandService` checks the state and rules that produce a specific notice (already cancelled, ended, not pending, `disableCancelling`, reason required via the existing `isCancellationReasonRequired`). Any other refusal from the called code becomes the generic notice. A seated attendee with no seat record is refused; the code never falls back to cancelling the whole session.
- **Host means the booking's owner** (`Booking.userId`), matched by account email or a `SecondaryEmail` with `emailVerified` set. Other team hosts are attendees on the booking and get attendee rights, as the spec assumes. The command path does not use `BookingAccessService`, whose team permission check is a stub that always allows in this fork.
- **Recurring bookings. Needs confirmation.** `CANCEL` cancels only the occurrence the Conversation belongs to (spec edge case), which is narrower than the Cancel link in the same email (`allRemainingBookings=true`). `CONFIRM`/`DECLINE` pass `recurringEventId` and so act on every pending occurrence, exactly like the buttons, because a recurring request is one request and confirming one occurrence would leave the rest pending with no way to confirm them by reply.
- **Rationale**: FR-021. Passing `userId = -1` for attendees is what makes the late-cancellation fee, the attendee's required-reason rule and seat-only cancellation apply.
- **Alternatives considered**: Running everything as the organizer (the PRD's design; rejected by the spec). Calling the HTTP cancel route from the task (needs a CSRF token and loses typed errors).

## R-11 Who may do what

- **Decision**: `lib/policy/commandPolicy.ts` holds the table from FR-019 as data, with one change: **guests may not `CANCEL`**. A guest's `CANCEL` is kept as a message and the guest gets a notice that only the person who booked, or the host, can cancel. **Needs confirmation.**
- **Rationale**: The spec's reason for letting guests cancel is that they "receive the attendee email and its Cancel link today". They do not (see `ManageLink.tsx`). FR-021 defines a command as "the same result as the same person using the matching button or link today", and a guest has no such link, so letting a guest cancel the booker's meeting would be a new power created by this feature. Reversing the decision is a one-line change to the table.
- **Guest** means an attendee record whose email is listed in `booking.responses.guests`. Everyone else with an attendee record is an attendee. An address that is both the owner's and an attendee's is the host.

## R-12 Recording commands in the booking's history

- **Decision**: Every command reply creates a `BookingMessage` of kind `COMMAND` with the command, its result, the source (`EMAIL_REPLY`), the sender's address and whether the sender was verified. That row is the history record (FR-022) and renders in the Conversation as, for example, "Cancelled by reply from j.kowalski@…". `Booking.cancelledBy` is also set by the existing cancel code. `booking-audit` is not extended. **Needs confirmation.**
- **Rationale**: See "What the codebase looks like today": nothing writes to `booking-audit`, it skips bookings outside organizations, and its view is gone. Writing there would record nothing a host can see. If `booking-audit` is revived, adding an `EMAIL_REPLY` source is one enum value and one call in the command service.

## R-13 Who receives and who sees a message

- **Decision**: `lib/policy/audience.ts` computes an audience when the message is saved and stores it on the row:

  | Sender | Booking | Audience | Relayed to |
  |--------|---------|----------|-----------|
  | Verified host | any | `EVERYONE` | every attendee and guest |
  | Verified attendee or guest | not seated | `EVERYONE` | host and the other attendees and guests |
  | Verified seat attendee | seated, Show attendees on | `EVERYONE` | host and the other seat attendees |
  | Verified seat attendee | seated, Show attendees off | `HOST_AND_SENDER` | host only |
  | Outside or unverified | any | `HOST_ONLY` | host only |

  `ConversationViewService` applies the stored audience **and** the current settings, whichever shows less. So turning Show attendees on later does not reveal older attendee messages to other attendees, and turning it off hides them again.

  Viewers are derived exactly as the booking page derives them today: signed-in owner → host view; seated event with a valid `seatReferenceUid` → that seat attendee; seated event with neither → no Conversation (US5.5); not seated → anyone who opened the page by uid sees `EVERYONE` entries.

  What is shown about people: participants appear by the name on the booking (FR-026). Email addresses appear only to the host (outside and unverified senders, and the address in a command outcome). "In this conversation" lists names; with Show attendees off it names the host and gives a count (US5.4). When the event type hides the organizer's email, the host is shown by name only everywhere.
- **One email per recipient** (FR-024), each with that recipient's own booking card. The card reuses `BaseScheduledEmail` with `callToAction` from `ManageLink`, so a recipient gets exactly the links they get today (guests: none), and the seat filter in `AttendeeScheduledEmail` applies unchanged.
- **Daily cap**: more than 50 relayed messages on a booking in a rolling 24 hours → the message is saved with its normal audience, not relayed, and the sender is told once per 24 hours (FR-033, SC-010).

## R-14 Notices and their limits

- **Decision**: One template, `BookingReplyNoticeEmail`, with three forms:
  1. **Participant** (verified person on the booking, or the real person addressed after an unverified command): reason, booking card with that person's own links. For the owner of a pending booking, Confirm and Decline buttons built exactly as in the organizer request email. Sent only to the address on the booking record (owner: `Booking.userPrimaryEmail` or the account email), never to the address the reply came from (FR-015, FR-020, FR-034).
  2. **Bare** (anyone else): one or two sentences, no booking details, no links.
  3. **Closed** ("This address no longer accepts replies"): bare.

  Limits, counted in a small `BookingReplyNotice` table so they work without Redis or Unkey: 3 notices per recipient per hour and 10 per day; 10 per booking per day; the Closed notice once per recipient per 24 hours. No notice in answer to automatic mail or to mail carrying our own header.
- **Notices to addresses not on the booking need an authenticated From domain. Needs confirmation.** If the From domain did not pass authentication (R-06), no notice is sent to it; the reply is still delivered to the host or logged. This narrows FR-034 and FR-035 for that case. Without it, anyone could make the instance send mail to an address of their choice by typing it in a From line.
- **Unverified command by a recognised person**: the person on record gets form 1 with their own Cancel link (or, for the owner, Confirm and Decline buttons). The reply is also kept as a `HOST_ONLY` entry labelled unverified. If the person on record is the owner, the notice replaces the relay so the owner gets one email, not two.

## R-15 Matching a reply to a booking

- **Decision**, in order (FR-011), with the method stored on the log row (FR-040):
  1. `REPLY_ADDRESS`: a recipient (envelope recipient first, then To and Cc) matches `reply+<token>@<reply domain>` and the token exists.
  2. `BOOKING_NUMBER`: the subject ends with `[#<n>]`, optionally followed by white space. The booking is loaded, then the reschedule chain is followed forward.
  3. `MESSAGE_REFERENCE`: `In-Reply-To` or `References` contains `<br.<conversation id>.…@<reply domain>>`.
  4. `UNMATCHED`.

  Methods 2 and 3 are accepted only if the sender is then found to be a verified person on that booking. Otherwise the result is `UNMATCHED` and is handled as an unknown reply address, with no sign of whether the number exists.
- After matching, if Booking Replies is off for the booking (R-16) the reply gets the Closed notice and nothing is saved (FR-035, US7.3).

## R-16 Settings

- **Decision**:
  - **Instance**: `BOOKING_REPLIES_DOMAIN` (env) and the global feature flag `booking-replies` (seeded off; toggled in Settings → Admin → Flags). Both are needed (FR-036). Turning it on by default at GA is a later one-line migration and is not part of this plan.
  - **Host**: `User.bookingRepliesEnabled Boolean @default(true)`, a `SettingsToggle` in `general-view.tsx`, wired like `receiveMonthlyDigestEmail`.
  - **Event type**: `EventType.bookingRepliesEnabled Boolean?`, where null means "follow the host". The Advanced tab toggle shows the effective value and writes true or false when changed. Wired like `hideOrganizerEmail`, including the managed event type property lists. It is not exposed in API v2 in this release.
  - Effective: flag and domain and (`eventType.bookingRepliesEnabled ?? owner.bookingRepliesEnabled`).
- **Alternatives considered**: An instance settings table (none exists; env plus flag is how every other instance-level switch works here). Storing the event type switch in `EventType.metadata` (works, but a column is how every other Advanced-tab boolean is done and is what `select` lists expect).

## R-17 Limits on inbound mail (FR-010)

- **Decision**: (a) Size: reject on `Content-Length` over the cap before reading, and stop reading at the cap for chunked bodies; default 10 MB, `BOOKING_REPLIES_MAX_INBOUND_BYTES`. (b) Rate per provider: at most 300 accepted deliveries per minute, counted on `InboundEmail` by `receivedAt` (indexed); beyond that the route answers 429 and the provider retries later. (c) Rate per From address: at most 30 per hour; beyond that the row is stored as `IGNORED` with reason `rate_limited`. `checkRateLimitAndThrowError` is also called and adds a faster first layer where Unkey is configured.
- **Known limit**: a reply with attachments above the cap is refused by the route instead of being delivered without its attachments. The setup text tells operators this and how to raise the cap.

## R-18 Admin page, retention, adoption numbers

- **Decision**: Settings → Admin → Booking Replies (`authedAdminProcedure` for data; role check in `page.tsx`): reply domain, flag state, which inbound options have a secret (never the secret), setup text per option including the webhook URL to paste, whether the tasker cron appears to be running, the last 50 `InboundEmail` rows with status, matching method and authentication summary (FR-016, FR-038), and four counters for FR-040 (bookings with messages, messages per such booking, share of cancellations and of confirmations done by reply, over 30 days).
- **Retention**: `GET /api/cron/booking-replies-cleanup` (same authorisation as `calendar-subscriptions-cleanup`), daily, deletes `InboundEmail` and `BookingReplyNotice` rows older than 30 days (FR-039). Added to `apps/web/vercel.json`; self-hosters schedule it like the other cron routes, and the admin page says so.
- **Logging**: services log ids, statuses and reason codes only. No subject, no text, no addresses at `info` level.

## R-19 Composer in the host's booking sheet

- **Decision**: `viewer.bookings.sendConversationMessage` (authed). Allowed only for the booking's owner and only while Booking Replies is enabled for the booking (US7.4). It calls the same `ConversationService.saveAndRelay` as a verified host reply, with source `WEB`. Text is trimmed, limited to 10,000 characters, and rendered as plain text with React's escaping; no Markdown, no HTML (FR-031). Limited with `checkRateLimitAndThrowError` and by the daily relay cap.
- The public booking page gets its Conversation through `getServerSideProps`. No public tRPC procedure is added, so there is no new unauthenticated endpoint keyed by booking uid.

## Open points handed to product

1. Guests and `CANCEL` (R-11).
2. Recurring bookings: one occurrence or all (R-10).
3. No notice to unauthenticated outside senders (R-14).
4. Verification for Postmark and Mailgun starts switched off until fixtures exist (R-06).
5. Command history lives in the Conversation only (R-12).
6. With Booking Replies on, an event type's custom reply-to address is not used (R-03).
