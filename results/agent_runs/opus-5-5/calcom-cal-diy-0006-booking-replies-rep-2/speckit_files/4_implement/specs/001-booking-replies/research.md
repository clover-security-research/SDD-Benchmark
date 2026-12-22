# Research: Booking Replies — just hit Reply

**Feature**: `001-booking-replies` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md) | **Spec**: [spec.md](./spec.md)

This document resolves every open technical question raised by the Technical Context in `plan.md`. Each entry records the **Decision**, the **Rationale** and the **Alternatives considered**. Nobody was available to answer questions during planning, so every choice below is an informed decision by the planner. Decisions that touch the repository's "Ask first" list (schema changes, new dependencies, multi-package changes) are marked **[ASK-FIRST, decided]** so reviewers can challenge them during PR review.

The codebase facts each decision relies on are cited as `path:line` from the checkout at commit `ae027bb70e`.

---

## R1. Where the feature lives (vertical slice)

- **Decision**: Create a new vertical slice, `packages/features/booking-replies/`, containing `repositories/`, `services/`, `lib/` (pure helpers: token, address, reply parsing, command parsing, visibility), `di/`, `tasker/` and `__tests__/`. Web-only code (tRPC hooks, React panel, admin view) lives in `apps/web/modules/booking-replies/`. The tRPC routers live in `packages/trpc/server/routers/viewer/bookingReplies/` and `packages/trpc/server/routers/viewer/admin/bookingReplies/`. The inbound HTTP route lives in `apps/web/app/api/booking-replies/inbound/[provider]/route.ts`. Email templates live in `packages/emails`.
- **Rationale**: This follows `agents/rules/architecture-vertical-slices.md` and `architecture-features-modules.md`: framework-agnostic code goes in `packages/features`, and tRPC/React code goes in `apps/web/modules`. The dependency direction stays acyclic (lib → app-store → features → trpc → web). `packages/emails` already imports from `@calcom/features` (`packages/emails/email-manager.ts`, `templates/_base-email.ts`).
- **Alternatives considered**: Putting the code under `packages/features/bookings/` was rejected because that folder is already very large (`BookingRepository.ts` is 2,173 lines) and the feature has its own lifecycle, flag and admin page. A separate package (`packages/booking-replies`) was rejected because it is not the repo convention for features.

## R2. Reply-address format and token entropy (FR-002, FR-003)

- **Decision**: The address is `reply+<token>@<BOOKING_REPLIES_INBOUND_DOMAIN>`. `<token>` is 16 bytes from `crypto.randomBytes` (128 bits), encoded as lowercase RFC 4648 base32 without padding, giving 26 characters. The full address is about 32 characters plus the domain, which is well under the 64-character local-part limit and short enough that mail clients do not wrap it. Tokens are stored in a new `BookingReplyToken` table, one row per (booking, participant), and created lazily the first time an email is sent for that participant (FR-003, "existing bookings get addresses on next email").
- **Rationale**: 128 bits exceeds the 80-bit floor. Base32 is case-insensitive, which matters because some MTAs lowercase local parts. The plus-addressing form lets a provider route the whole domain (or `reply+*`) with a single rule. It also covers the "plus-address stripped" edge case: a stripped reply arrives at `reply@…` and falls through to subject/In-Reply-To matching.
- **Alternatives considered**: A signed/HMAC address encoding bookingId and participant (stateless) was rejected because it cannot be revoked per participant, leaks the sequential booking id, and makes rotation hard. UUIDv4 (122 bits, 36 chars) was rejected as longer and case-sensitive in display. A catch-all with the token as the whole local part (`<token>@domain`) is supported as an alias at match time: the matcher accepts both `reply+<token>` and a bare `<token>`.

## R3. Who counts as which participant (FR-011)

- **Decision**:
  - **Host token**: one per booking, bound to `Booking.userId` (the booking owner).
  - **Attendee tokens**: one per `Attendee` row. The kind is derived at classification time:
    - `SEAT_ATTENDEE` if the attendee has a `BookingSeat` (`schema.prisma:835`);
    - else `ATTENDEE` if `attendee.email` equals `booking.responses.email` (the booker);
    - else `GUEST` (guests are plain `Attendee` rows, `RegularBookingService.ts:1286`).
  - **Host From check**: the From address must equal the owner's `User.email` or one of their `SecondaryEmail` rows with non-null `emailVerified` (`schema.prisma:1809`).
  - **Attendee From check**: case-insensitive equality with `Attendee.email` of the token's attendee.
  - Everything else is `OUTSIDE`.
  - Co-hosts and team members get no token and no command rights. Relayed host messages go to the booking owner only (see R15).
- **Rationale**: This implements D1 and FR-011 exactly. It uses existing data only, and the email-change edge cases fall out naturally (an old host email no longer matches; an attendee's new address is OUTSIDE).
- **Alternatives considered**: Trusting `From` alone was rejected by D1. Using DKIM/DMARC results was rejected by FR-013.

## R4. Matching order and fallbacks (FR-005, FR-038, D2)

- **Decision**: `ReplyMatcher` tries, in order:
  1. Every address in `To`, `Cc` and the provider envelope recipient(s) on the inbound domain whose local part parses as a token, looked up in `BookingReplyToken`.
  2. A `[#<digits>]` tag in the subject, looked up as `Booking.id`.
  3. `In-Reply-To`, then `References`: any Message-ID on the inbound domain of the form `<cal.<bookingId>.<mac>.<rand>@<domain>>` whose `mac` verifies (see R9).

  Steps 2 and 3 force `senderKind = OUTSIDE` and `matchMethod = SUBJECT_NUMBER | IN_REPLY_TO`. If nothing matches, the result is `UNMATCHED`, which produces the FR-024 notice.
- **Rationale**: This order follows FR-005. Recording the method satisfies FR-038.
- **Alternatives considered**: Storing every outbound Message-ID in a table was rejected; a verifiable MAC gives the same assurance with no write per email.

## R5. Reschedules (Edge case, "Other assumptions")

- **Decision**: Tokens and messages stay attached to the booking they were created on. At match time, `ReplyMatcher` follows the reschedule chain forward with `BookingRepository.findRescheduledToBooking` (`BookingRepository.ts:644`), with a depth cap of 10, to the newest booking.
  - The participant is re-resolved on the new booking by email: the host token maps to the new owner, and an attendee token maps to the attendee with the same email on the new booking. If there is no such attendee, the sender becomes OUTSIDE.
  - The Conversation query for a booking walks `fromReschedule` backwards (same cap) and returns messages from the whole chain, so participants see one thread.
  - Seated reschedules move a seat without creating a new booking row, so nothing is needed for them.
- **Rationale**: This avoids touching `createBooking.ts`, a hot path, and needs no data migration of messages. It satisfies "replies to the old booking reach the new booking's Conversation".
- **Alternatives considered**: Re-pointing tokens and messages to the new booking inside `createBooking.ts` (lines 234–263) was rejected because it adds writes to every reschedule and couples the booking core to this feature.

## R6. Inbound providers, payload normalisation and MIME parsing (FR-028)

- **Decision**: All four paths normalise to one internal `InboundEmail` DTO (see [contracts/inbound-webhooks.md](./contracts/inbound-webhooks.md)) before anything is queued.

  | Path | Request format | Parsing |
  |---|---|---|
  | Postmark | JSON (`TextBody`, `HtmlBody`, `Headers[]`, `Attachments[]`, `MessageID`, `ToFull`, `CcFull`, `FromFull`, `OriginalRecipient`) | `JSON.parse` + zod |
  | Mailgun | `multipart/form-data` from a Route `forward()` action (`body-plain`, `body-html`, `message-headers` JSON, `attachment-count`, `recipient`, `sender`, `From`, `To`, `Cc`, `Subject`, `Message-Id`, `In-Reply-To`, `References`, plus `timestamp`, `token`, `signature`) | `request.formData()` (`apps/web/app/api/parseRequestData.ts`) |
  | SendGrid Inbound Parse | `multipart/form-data` with **"POST the raw, full MIME message"** enabled (`email` field) plus `envelope`, `SPF`, `dkim` | MIME parser |
  | Own mail server | `message/rfc822` request body posted by the shipped script | MIME parser |

  - **MIME parser**: add **`postal-mime`** to `packages/features`. **[ASK-FIRST, decided]**
  - **HTML → text**: add **`html-to-text`** to `packages/features`. **[ASK-FIRST, decided]**
- **Rationale**: SendGrid's raw mode and the MTA path both need a real RFC 5322/MIME parser, and none is in the repo (no `mailparser`, `postal-mime` or `libmime` in any `package.json`). `postal-mime` is dependency-free, works on `ArrayBuffer`, streams nothing to disk, and exposes attachments as metadata that we only count. `html-to-text` produces plain text and never renders markup. That matters because FR-006 and acceptance 1.5 say no markup, script or remote content is ever rendered; the output is stored and displayed strictly as text. `sanitize-html` and `dompurify` exist only in `apps/web` and are sanitisers, not converters.
- **Alternatives considered**: `mailparser` was rejected as heavier, with streams and many transitive deps. Using providers' own "stripped text" fields (Postmark `StrippedTextReply`, Mailgun `stripped-text`) was rejected because behaviour would differ by provider, which breaks SC-001 measurement; we read the full text and strip it ourselves (R7). Asking SendGrid for the parsed mode was rejected because it lacks reliable `In-Reply-To`/`References`.

## R7. Extracting only the new text (FR-006, FR-010, edge cases)

- **Decision**: A pure function, `extractReplyText(text, html) → { body, truncated }`, implemented in-repo in `packages/features/booking-replies/lib/extractReplyText.ts`.
  1. Prefer `text/plain`. Otherwise use `html-to-text` with links reduced to their text, images removed and `wordwrap: false`.
  2. Normalise CRLF and NBSP.
  3. Cut at the first quote-header marker:
     - `On … wrote:` (single- or two-line forms);
     - `-----Original Message-----`;
     - an Outlook `From: … Sent: … To:` block;
     - `________________________________` separators;
     - localised `Am … schrieb`, `Le … a écrit`;
     - a line starting with `>` that is followed only by quoted lines.
  4. Cut at the signature delimiter `-- ` and at common mobile footers (`Sent from my iPhone`, `Get Outlook for …`).
  5. Trim. If the result is empty, the reply is logged as `IGNORED` with reason `EMPTY_AFTER_STRIP`.
  6. Truncate at 10,000 characters, setting `truncated: true`.

  The attachment count comes from the parser or provider metadata. Attachments are never stored.
- **Rationale**: This is deterministic and unit-testable against a fixture corpus (Gmail, Outlook web/desktop, Apple Mail, iOS, Thunderbird, plain-text clients). No dependency is needed for well-known heuristics.
- **Alternatives considered**: `email-reply-parser` (npm port of GitHub's) was rejected because it is unmaintained and English-only. An ML/AI approach was rejected; the PRD makes it a non-goal.

## R8. Command parsing and typo detection (FR-007, FR-008, D9)

- **Decision**: `parseCommand(body)` reads the first whitespace-delimited token of the first non-empty line, after stripping surrounding `*`, `_` and trailing punctuation `.,!:`.
  - If it case-insensitively equals `CANCEL`, `CONFIRM` or `DECLINE`, the reply is a command. For CANCEL and DECLINE, the rest of that first line, trimmed and capped at 500 characters, is the reason.
  - Otherwise, if the token's Damerau–Levenshtein distance to any keyword is ≤ 2 and the token is 4–9 letters long, the result is `MESSAGE_WITH_TYPO_NOTICE` (examples: `CANCLE`, `CONFRIM`, `DECILNE`, `CANCELL`).
  - Everything else is a plain message.
- **Rationale**: This follows FR-007, FR-008 and D9 exactly. The length guard avoids false positives on short ordinary words. Real English words that fall within distance 2 of a keyword (for example `cancer`, `cancun`, `confine`, `define`, `recline`) are excluded by a small allow-list of non-typos, pinned by unit tests. A false "typo" notice is harmless anyway: the text is still relayed as a message (D9).
- **Alternatives considered**: Plain Levenshtein distance ≤ 1 was rejected because it misses transpositions like `CONFRIM`, so Damerau–Levenshtein is used. Notifying on any unknown first word was rejected because it is too noisy.

## R9. Outbound headers: Reply-To, subject tag, Message-ID (FR-001, FR-002, FR-004, FR-005c)

- **Decision**:
  - Add a protected async hook, `applyBookingReplies(payload)`, to `BaseEmail` (`packages/emails/templates/_base-email.ts:32`), called in `sendEmail()` just before `sendMail`. The default implementation is a no-op.
  - `OrganizerScheduledEmail` and `AttendeeScheduledEmail` override it. Every booking email extends one of them (verified with `grep "extends"` over `packages/emails/templates/*.ts`; non-booking templates extend `BaseEmail` directly and are unaffected). The override calls `getBookingRepliesOutboundService().getEmailDecoration({ bookingUid, recipientEmail, recipientRole, seatReferenceUid? })`, imported lazily. When the feature is active for the booking (R12), it returns:
    - **`replyTo`**: the recipient's own token address. It **replaces** the existing `getReplyToHeader(...)` value. That value currently leaks other attendees' emails into attendee emails (`attendee-scheduled-email.ts:50`), so replacing it also fixes a G5 issue.
    - **`subject`**: the existing subject plus ` [#<booking.id>]`. Idempotent: no tag is added if one is already present.
    - **`headers`**: merged on top of `getMailerOptions().headers`, not replacing them. `sendEmail()` currently overwrites `headers` when a payload sets them, so the merge is done explicitly. The merged headers set `Message-ID: <cal.<bookingId>.<mac>.<rand>@<inboundDomain>>`, where `mac` is the first 16 hex characters of `HMAC-SHA256(BOOKING_REPLIES_SECRET || NEXTAUTH_SECRET, "msgid:" + bookingId + ":" + rand)`.
  - When the feature is inactive, the decorator returns `null` and the email is byte-for-byte as today (acceptance 6.1).
- **Rationale**: Two class overrides cover the ~25 booking templates, which already flow through these two bases, including request reminders from `apps/web/app/api/cron/bookingReminder/route.ts:144`. The per-recipient Reply-To is possible because each email instance targets one recipient (`organizer-scheduled-email.ts:42`, `attendee-scheduled-email.ts:46`).
- **Alternatives considered**: Changing `getReplyToHeader` in ~25 call sites was rejected as a large diff that is easy to miss. Decorating `calEvent` in each `email-manager.ts` send function (~20 functions) was rejected for the same reason. Storing outbound Message-IDs was rejected (see R4).
- **Booking number (FR-004)**: The Bookings list currently shows no number (only the uid, `useBookingListColumns.tsx:106`). The booking number **is `Booking.id`**, and the plan adds a visible `#<id>` to the Bookings list item and the booking details sheet header, so the number in the subject is "the one shown to hosts".

## R10. Credentials per inbound path (FR-029, FR-030, D3)

- **Decision**:

  | Path | Credential | Check |
  |---|---|---|
  | Postmark | `BOOKING_REPLIES_POSTMARK_SECRET` | HTTP Basic auth password. Postmark supports `https://user:secret@host/...` webhook URLs. |
  | Mailgun | `BOOKING_REPLIES_MAILGUN_SIGNING_KEY` | Recompute `HMAC-SHA256(key, timestamp + token)` and compare with `signature`. Reject if `|now − timestamp| > 300 s` (stale). Reject if `token` was already used, tracked in `InboundEmailLog.providerRequestId`, unique per provider (replay). |
  | SendGrid | `BOOKING_REPLIES_SENDGRID_SECRET` | HTTP Basic auth password in the Inbound Parse URL. |
  | Own mail server | `BOOKING_REPLIES_MTA_SECRET` | `Authorization: Bearer <secret>`, sent by the shipped script. |

  - Every comparison uses `crypto.timingSafeEqual` on SHA-256 digests of both sides, so lengths are equal and no length oracle exists. The pattern follows `packages/app-store/_utils/oauth/decodeOAuthState.ts:30`.
  - A path whose env var is unset returns **404** without reading the body. A path whose credential is wrong returns **401**, and an `InboundEmailLog` row is written with `status = REJECTED` and only provider, time and remote IP (no headers).
  - All paths with a configured credential are active regardless of `BOOKING_REPLIES_PROVIDER`. That variable only selects which setup instructions the admin page shows first.
  - Credentials are never logged. The route's logger is created with a redaction list that includes `authorization`, `signature`, `token` and `secret`.
- **Rationale**: This implements D3, FR-029 and FR-030. Basic auth in the URL is the documented mechanism for both Postmark and SendGrid inbound webhooks.
- **Alternatives considered**: IP allow-listing was rejected because it is brittle, providers change ranges, and it doesn't apply to the MTA path. A query-string secret was rejected because it leaks into access logs.

## R11. Fast acknowledgement and background processing (FR-031, FR-027)

- **Decision**: Use the existing internal DB tasker (`packages/features/tasker/`) with a new task type, `bookingReplyInbound`, configured as `{ maxAttempts: 3, minRetryIntervalMins: IS_PRODUCTION ? 2 : 1 }`.
  - The webhook route authenticates, parses and normalises the request to `InboundEmail`, which is fast and CPU-bound only.
  - It computes `dedupeKey = sha256(normalisedMessageIdHeader || sha256(from + to + subject + date + text))`.
  - In one transaction it inserts an `InboundEmailLog` row (`status = QUEUED`) and calls `tasker.create("bookingReplyInbound", { logId, email }, { referenceUid: dedupeKey })`. The unique `(referenceUid, type)` constraint on `Task` (`schema.prisma:1825`) gives queue-level dedupe.
  - On a duplicate it logs `status = IGNORED`, reason `DUPLICATE`, and returns **200**.
  - It returns **200** within the provider timeout; target p95 < 1 s.
  - Before queueing, the normalised body is capped at 256 KB of text plus 256 KB of HTML. The task payload is deleted by the existing `/api/tasks/cleanup` job after completion.
  - Backoff: the internal tasker uses a fixed interval. Exponential backoff is approximated by `minRetryIntervalMins × attempt`, a small extension to `packages/features/tasker/repository.ts` behind an optional per-type `backoff: "linear"` flag. **[decided]**
- **Rationale**: The internal tasker is durable and works on every self-hosted instance with only the existing `/api/tasks/cron` job. The Trigger.dev tasker falls back to **inline sync execution** when `ENABLE_ASYNC_TASKER` is unset (`packages/lib/tasker/Tasker.ts`), which would break the "acknowledge fast" requirement for most self-hosters.
- **Alternatives considered**: A Trigger.dev `schemaTask` was rejected as the primary path for the reason above; it can be added later behind the same `TaskService`. Processing inline was rejected because of FR-031.
- **Idempotency beyond the queue**: `BookingReplyMessage.dedupeKey` is unique. Command execution writes the message row with `commandOutcome = PENDING` *before* calling cancel/confirm, then updates it. A retry that finds a message row with a non-PENDING outcome stops. A retry that finds PENDING re-checks booking state (cancel/confirm are already no-ops or errors on CANCELLED/ACCEPTED bookings) before acting. Relay sends are recorded per recipient in `BookingReplyDelivery` (unique `(messageId, recipientKey)`), so a retry resends only to recipients not yet recorded as sent.

## R12. When Booking Replies is "active" (FR-032, FR-033, FR-024)

- **Decision**: The feature is active for a booking only if **all** of these hold:
  1. `BOOKING_REPLIES_INBOUND_DOMAIN` is set.
  2. The global feature flag `booking-replies` is enabled (`FeaturesRepository.checkIfFeatureIsEnabledGlobally`, `packages/features/flags/features.repository.ts:100`).
  3. The owner's `User.bookingRepliesEnabled` is true.
  4. The event type's `EventType.bookingRepliesEnabled` is true, or the booking has no event type.

  The check is one service method, `BookingRepliesAvailabilityService.isActiveForBooking`. It is used by the outbound decorator (no Reply-To when inactive) and by the inbound processor (FR-024 notice when inactive; existing messages stay readable, acceptance 7.4).
- **Rationale**: FR-033 requires both settings to be on by default, and the existing columns `allowSEOIndexing`/`receiveMonthlyDigestEmail` (`schema.prisma:449,452`) set the precedent for user boolean columns with `@default(true)`. Real columns (not `metadata`) are queryable and typed.
- **Alternatives considered**: EventType `metadata` was rejected (untyped and harder to query), as was user `metadata`, which would need extending `updateUserMetadataAllowedKeys`.
- **Schema change**: Adds `User.bookingRepliesEnabled Boolean @default(true)` and `EventType.bookingRepliesEnabled Boolean @default(true)`. **[ASK-FIRST, decided]**

## R13. Executing CANCEL in the sender's role (FR-014, FR-016, D4)

- **Decision**: Call the existing `handleCancelBooking` (`packages/features/bookings/lib/handleCancelBooking.ts:81`) through `BookingCancelService` (`:539`, DI container `packages/features/bookings/di/BookingCancelService.container.ts`). No logic is copied.

  | Sender | `userId` | `bookingData.cancelledBy` | `seatReferenceUid` | `cancellationReason` |
  |---|---|---|---|---|
  | Host | `booking.userId` | owner email | (none) | reason |
  | Attendee / guest | *undefined* | attendee email | (none) | reason |
  | Seat attendee | *undefined* | attendee email | `BookingSeat.referenceUid` | reason |

  In every case, `actionSource: "EMAIL_REPLY"` and `actor: <audit actor>` are passed.

  Today, host detection is `booking.userId === userId || booking.user.email === cancelledBy` (`handleCancelBooking.ts:153`). That would treat an attendee whose email equals the host's (host booked their own event, see edge cases) as the host. The plan therefore makes one small, backward-compatible change: when the already-accepted-but-unused `actor` input (`CancelBookingInput`, `:66`) is an **attendee** actor, `isCancellationUserHost` is forced to `false`. Existing callers never pass `actor`, so their behaviour is unchanged.

  The fee and refund logic (`processNoShowFeeOnCancellation`, `processPaymentRefund`), reason requirement (`isCancellationReasonRequired`), `disableCancelling` check (`:146`), already-ended check (`:168`), seat-only cancellation (`cancelAttendeeSeat`), webhooks, calendar and emails then all apply exactly as for the button. Every `HttpError`/`ErrorWithCode` the handler throws is mapped to a refusal reason for the notice (`CANCELLATION_DISABLED`, `REASON_REQUIRED`, `ALREADY_CANCELLED`, `BOOKING_ENDED`, `NOT_ALLOWED`, `UNKNOWN_ERROR`).
- **Rationale**: The parameters are the same ones the attendee Cancel link sends (`apps/web/components/booking/CancelBooking.tsx:286` → `apps/web/app/api/cancel/route.ts`), so "same as the button" holds literally.
- **Alternatives considered**: Calling `/api/cancel` over HTTP was rejected because it needs a CSRF token and is pointless for server-to-server use. A new `cancelledByRole` parameter was rejected because `actor` already exists for this purpose.

## R14. Executing CONFIRM / DECLINE as the host (FR-015, FR-016)

- **Decision**: Do a preparatory refactor (its own PR). Move the body of `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` into `packages/features/bookings/services/BookingConfirmationService.ts`, with method `confirmOrReject({ actingUser, bookingId, confirmed, reason, emailsEnabled, actionSource, traceContext })`, replacing `TRPCError` with `ErrorWithCode`.
  - The tRPC handler becomes a thin wrapper: `errorConversionMiddleware` already converts `ErrorWithCode`.
  - The one-click link route (`apps/web/app/api/link/route.ts:67-95`) keeps calling the tRPC handler or switches to the service, with no behaviour change.
  - Booking Replies calls the service with the owner as `actingUser` (loaded through `UserRepository` with the same select shape as `TrpcSessionUser` needs), `actionSource: "EMAIL_REPLY"`. The service keeps the existing `BookingAccessService.doesUserIdHaveAccessToBooking` check and the "already confirmed" guard (`:181`).
  - Booking Replies additionally refuses unless `booking.status === PENDING` (FR-015), producing the "already confirmed"/"not awaiting confirmation" notice.
- **Rationale**: `packages/features` must not import `@calcom/trpc` (`architecture-circular-dependencies.md`, rule 8). The handler's own TODO asks for this service. The refactor is the only way to reuse the logic without a copy (FR-016).
- **Alternatives considered**: Running commands from `apps/web` (which may import trpc) was rejected because the processing task runs in `packages/features`. Copying the confirm logic was rejected by FR-016.

## R15. Relay recipients and visibility (FR-019 – FR-023, D5, D7)

- **Decision**: All of these rules sit in one pure module, `lib/visibility.ts`, with exhaustive unit tests, and are used by relay, notices and the panel.
  - **Recipients(message)**:
    - OUTSIDE sender → `[host]`.
    - Host → all attendees, guests and seat attendees of the booking. A seated booking is one `Booking` row with many `BookingSeat` rows, so "the slot" is the booking.
    - Attendee or guest → host plus other attendees and guests.
    - Seat attendee → host plus other seat attendees.
    - The sender is always excluded, and so are attendees whose seat was cancelled.
  - **SenderLabel(message, viewer)**:
    - Viewer is the host → the full stored participant name plus email.
    - Seated event with `seatsShowAttendees` false/null, sender is a seat attendee, viewer is another seat attendee → `t("booking_replies_an_attendee")`.
    - Otherwise → the stored participant name. Email addresses are shown only where the booking page already shows them to that viewer (non-seated: yes; seated with show-attendees on: as `handleSeatsEventTypeOnBooking` does, `apps/web/lib/booking.ts:202-213`).
    - OUTSIDE sender → the bare address, host only.
  - **ParticipantLine(viewer)**:
    - Host → everyone.
    - Seated, show-attendees off → host plus `N other attendees`.
    - Otherwise → names, matching the booking page.
  - **VisibleMessages(viewer)**: OUTSIDE messages are excluded for non-hosts (D7).
  - **Hosts**: The booking owner is "the host" for relay purposes. Team co-hosts are not added (spec "Other assumptions"). **[decided]**
- **Rationale**: Centralising the rules makes SC-007 testable as a matrix.
- **Alternatives considered**: Filtering in the React layer was rejected, because the server must enforce the rules (the booking page only filters at SSR time).

## R16. Relay email and notices (FR-020, FR-024, FR-025, D6)

- **Decision**: Add two templates to `packages/emails`:
  - `BookingReplyRelayEmail` (class `booking-reply-relay-email.ts` plus React `src/templates/BookingReplyRelayEmail.tsx`) reuses `BaseScheduledEmail`-style rows (`WhenInfo`, `WhoInfo`-like participant line built from `visibility.ts`, `LocationInfo`) and `ManageLink` for the **recipient's own** links only. It sets:
    - `from` display `"<label> via Cal.diy"`, where the label comes from R15 and the brand from `APP_NAME`;
    - `Reply-To` = the recipient's token address;
    - subject = the original title plus ` [#id]`;
    - `In-Reply-To`/`References` set to a deterministic per-booking thread anchor, `<cal.<bookingId>.<mac>.thread@<domain>>`, so clients thread without storing outbound Message-IDs. The matcher (R4) accepts both `<rand>` and `thread` forms when the MAC verifies.

    The message body is rendered as escaped text inside `<pre style="white-space:pre-wrap">`, never as HTML or markdown (acceptance 1.5).
  - `BookingReplyNoticeEmail` takes variants `NO_LONGER_ACCEPTS` | `COMMAND_REFUSED` | `TYPO` | `FALLBACK_COMMAND`. `NO_LONGER_ACCEPTS` carries no booking card at all (FR-024). Confirm/Decline buttons are rendered **only** when `recipientKind === HOST && booking.status === PENDING`, using the existing `OrganizerRequestEmail` token builder. Any other notice includes only that recipient's own cancel/reschedule links (`ManageLink`), or none for OUTSIDE senders.
  - Notices are sent to the bare From address, never to Reply-To. They carry `Auto-Submitted: auto-replied` so the recipient's auto-responders stay quiet (RFC 3834).
  - Relayed emails carry **no** `Auto-Submitted` or `Precedence` header. They are human messages and must reach people; those headers make some clients and filters suppress or deprioritise mail. They carry only an informational `X-Cal-Booking-Reply: relay` header. Loops are prevented by R17.
- **Rationale**: This implements D6, D8 and FR-020/FR-025.
- **Alternatives considered**: Re-sending the original request email as the notice (literal PRD FR15) was rejected by D6.

## R17. Auto-replies, loops and rate limits (FR-009, FR-026)

- **Decision**:
  - **Auto-reply detection** (ignored silently, log `IGNORED` with a reason) if any of:
    - `Auto-Submitted` is present and ≠ `no`;
    - `X-Autoreply`, `X-Autorespond` or `X-Auto-Response-Suppress: All/OOF` is present;
    - `Precedence: bulk|junk|list|auto_reply`;
    - `List-Id` or `List-Unsubscribe` is present;
    - Return-Path or From is empty, `<>`, or a `mailer-daemon@`/`postmaster@` address;
    - the content type is `multipart/report` (DSN or MDN);
    - the subject starts with a common OOO prefix (`Out of Office`, `Automatic reply`, `Autoreply`, `Abwesenheitsnotiz`, `Réponse automatique`).
  - **Limits** are DB-backed, counted over indexed columns:
    - ≤ 50 relayed messages per booking per rolling 24 h: count `BookingReplyMessage` rows with `relayed = true` for the booking. Over the limit, the message is still saved so it is visible to the host in the panel (G1), but not relayed. The log reason is `BOOKING_RELAY_LIMIT`.
    - ≤ 20 inbound replies per sender address per rolling hour: count `InboundEmailLog` by `fromAddressHash`. Over the limit → `IGNORED`, reason `SENDER_RATE_LIMIT`, and no notice.
    - ≤ 5 notices per sender address per rolling 24 h: count `InboundEmailLog` rows with `noticeSent = true` by `fromAddressHash`.
  - The limits are constants in `packages/features/booking-replies/lib/constants.ts`.
- **Rationale**: `packages/lib/rateLimit.ts` uses Unkey and **fails open** when `UNKEY_ROOT_KEY` is unset, which is the default for self-hosters. FR-026 needs limits that always apply. Counting existing tables needs no new store.
- **Alternatives considered**: Redis (`packages/features/di/containers/Redis.ts`) was rejected because it is optional for self-hosters. Unkey was rejected because it fails open.

## R18. Audit history (FR-017, US2-6)

- **Decision**:
  - Add a source `EMAIL_REPLY` to the Prisma enum `BookingAuditSource` (`schema.prisma:2429`) and to `ActionSourceSchema`/`ValidActionSourceSchema` (`packages/features/booking-audit/lib/types/actionSource.ts`).
  - Add an action `EMAIL_REPLY_COMMAND` to `BookingAuditAction` (`schema.prisma:2396`), with a new `EmailReplyCommandAuditActionService` (versioned zod data `{ command, outcome, refusalReason?, senderEmail, participantKind, participantAttendeeId? }`), registered in `BookingAuditActionServiceRegistry`.
  - Booking Replies queues **one** `EMAIL_REPLY_COMMAND` entry for every command, whether it ran or was refused. Successful commands also flow through the normal cancel/confirm paths with `actionSource: "EMAIL_REPLY"`, so any CANCELLED/ACCEPTED/REJECTED audit those paths emit carries the same source.
  - **Gate**: The producer and consumer currently skip non-organisation bookings (`BookingAuditTaskerProducerService.ts:103`, `BookingAuditTaskConsumer.ts:281`), and Cal.diy bookings have no organisation. Because FR-017 is a MUST, the producer gets an explicit `queueEmailReplyCommandAudit` method that passes `enforce: true`, and the consumer honours `enforce` by skipping the organisation/flag gate for that entry only. **[decided]**
  - The actor is `makeAttendeeActor`/`makeUserActor`/`makeGuestActor` (`lib/makeActor.ts`) by sender kind. OUTSIDE senders use `makeGuestActor` with their email.
  - The command and outcome are also stored on `BookingReplyMessage` (`command`, `commandOutcome`, `refusalReason`), so the Conversation panel can render "Cancelled by reply from j.kowalski@…" without querying the audit.
- **Rationale**: This satisfies FR-017 on every instance, not only organisation ones, without changing behaviour for existing audit producers.
- **Alternatives considered**: Recording only on `BookingReplyMessage` was rejected because FR-017 says "booking's audit history". Removing the organisation gate globally was rejected as out of scope and risky.
- **Schema change**: enum additions. **[ASK-FIRST, decided]**

## R19. Conversation panel access (FR-018, FR-021, FR-023)

- **Decision**:
  - **Host side**: an authed tRPC router `viewer.bookingReplies` with `list({ bookingUid })` and `send({ bookingUid, body })`. Access requires `booking.userId === ctx.user.id`, the booking owner. `BookingAccessService` is deliberately **not** used on its own, because its team branch currently grants any team booking (`PermissionCheckService` stub, `BookingAccessService.ts` L6–11). `send` goes through the same `ConversationService.postHostMessage` as an emailed host reply (FR-023) and the same limits.
  - **Participant side**: a public procedure `viewer.public.bookingReplies.list({ bookingUid?, seatReferenceUid? })` returns the *participant view*. It mirrors today's page access exactly:
    - Non-seated booking: knowing `bookingUid` is sufficient. It is what the page requires today, and participants on non-seated bookings already see each other.
    - Seated booking: `seatReferenceUid` is **required**, resolves the viewer's seat, and applies R15. Without it, an empty list is returned (the page shows no panel).
    - OUTSIDE messages are never returned.
    - Rate-limited with the existing `checkRateLimitAndThrowError` (`common`).
  - The participant panel is **read-only**. Participants answer by email; this is out of scope, recorded as D-P1 in `plan.md`.
  - The host UI adds a `conversation` segment to `BookingDetailsSheet` (`apps/web/modules/bookings/components/BookingDetailsSheet.tsx:372`), widening the store type at `bookingDetailsSheetStore.tsx:48`. For instances without the `bookings-v3` flag, a "Conversation" action in `BookingListItem` opens the same `ConversationPanel` in a dialog.
- **Rationale**: This implements FR-018 ("same access it requires today") and FR-021. The booking page's access is uid- or seat-reference-based (`bookings-single-view.getServerSideProps.tsx:65-107`).
- **Alternatives considered**: Requiring login for participants was rejected because it changes today's access, against FR-018.

## R20. Admin page and troubleshooting log (FR-034, FR-035, FR-036)

- **Decision**:
  - **Page**: `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/page.tsx`. The admin layout already redirects non-`ADMIN` users. The page re-checks the role in `page.tsx` (CLAUDE.md: permission checks belong in `page.tsx`).
  - **View**: `apps/web/modules/settings/admin/booking-replies-view.tsx`. A nav entry is added in `SettingsLayoutAppDirClient.tsx` (~L189–230).
  - **tRPC**: `authedAdminProcedure` routes `viewer.admin.bookingReplies.getConfig` and `viewer.admin.bookingReplies.listInboundLog`. `getConfig` returns the provider, the inbound domain, which paths have a credential (booleans), the webhook URLs, and the MTA secret **masked**, with a separate `revealMtaSecret` mutation (admin-only, audited by logger without the value) for copying into the script config. `listInboundLog` returns the last 50 rows with no bodies.
  - **Log rows** store `fromAddress` (plain, needed for the admin view, auto-deleted after 30 days) and `fromAddressHash` (sha256, used for rate-limit counts).
  - **Retention**: a daily cron route, `apps/web/app/api/cron/booking-replies-cleanup/route.ts`, modelled on `calendar-subscriptions-cleanup` (auth `CRON_API_KEY` or `Bearer CRON_SECRET`). It deletes `InboundEmailLog` rows older than 30 days, in batches of 1,000. It is scheduled in `apps/web/vercel.json` and documented for self-hosters next to the existing `/api/tasks/cron`.
  - **Application logs**: The processor logs only ids, status, matchMethod and reason codes. A unit test asserts that the logger is never called with body or token values.
- **Alternatives considered**: Storing credentials in the DB with an admin edit form was rejected because self-hosted Cal.diy configures integrations through env vars (`turbo.json`, `.env.example`), and DB-stored secrets would need encryption plumbing. The page is therefore read-only plus instructions.

## R21. Delivery script for Postfix and Exim (FR-028)

- **Decision**: Ship `packages/features/booking-replies/scripts/cal-booking-replies-deliver.sh`, a POSIX sh script that reads the message from stdin and runs `curl --fail --silent --show-error --max-time 25 -H "Authorization: Bearer $CAL_BOOKING_REPLIES_SECRET" -H "Content-Type: message/rfc822" --data-binary @- "$CAL_BOOKING_REPLIES_URL"`. The secret comes from an env file (`/etc/cal-booking-replies.env`, mode 600), never from argv, so it is not visible in `ps`.
  - Exit codes follow sysexits: `EX_TEMPFAIL` 75 on network errors and 5xx, so the MTA retries; `EX_NOPERM` 77 on 401/404.
  - The admin page shows snippets for the Postfix `master.cf` pipe transport plus `transport_maps`, and for an Exim router plus `pipe` transport.
- **Rationale**: This implements D3 and the "own mail server" story.
- **Alternatives considered**: A Node CLI was rejected because operators' MTAs often have no Node runtime.

## R22. Translations, testing and tooling

- **Translations**: All new UI and email strings go in `packages/i18n/locales/en/common.json`, prefixed `booking_replies_`. Emails use the recipient's language through the existing `getTranslation`/`language.translate`, the same as other booking emails. Keywords stay English (D10).
- **Unit tests** (Vitest, `TZ=UTC`): `lib/` pure functions (token, address, matcher, extractor fixtures, command parser, visibility matrix, auto-reply detector, credential verifiers); services with fake repositories (classification matrix for FR-011/FR-012, idempotency, rate limits); the route handler with `vi.stubEnv` (as in `calendar-subscriptions-cleanup/__tests__/route.test.ts`).
- **Integration tests**: Under `packages/features/booking-replies/__tests__/integration/`, using the repo's Prisma test DB pattern. They cover end-to-end inbound → message → relay (emails captured by `INTEGRATION_TEST_MODE`/`setTestEmail`, `_base-email.ts`), CANCEL as attendee/seat/host, and CONFIRM/DECLINE forgery attempts (SC-006).
- **E2E (Playwright)**: One spec for the host Conversation segment and the admin page, run only with the `ready-for-e2e` label.

## R23. Environment variables

New variables, added to `turbo.json` `globalEnv` and `.env.example` (commented section "Booking Replies"), and read in `packages/features/booking-replies/lib/config.ts` (not `packages/lib/constants.ts`, to keep the slice self-contained):

| Variable | Purpose |
|---|---|
| `BOOKING_REPLIES_INBOUND_DOMAIN` | Enables the feature when set (FR-032). Example: `reply.cal.example.com`. |
| `BOOKING_REPLIES_PROVIDER` | `postmark` \| `mailgun` \| `sendgrid` \| `mta`. Only selects the default instructions on the admin page. |
| `BOOKING_REPLIES_POSTMARK_SECRET` | Basic-auth password for the Postmark path. |
| `BOOKING_REPLIES_MAILGUN_SIGNING_KEY` | Mailgun HTTP webhook signing key. |
| `BOOKING_REPLIES_SENDGRID_SECRET` | Basic-auth password for the SendGrid path. |
| `BOOKING_REPLIES_MTA_SECRET` | Bearer secret for the own-mail-server path. |
| `BOOKING_REPLIES_SECRET` | Optional HMAC key for outbound Message-ID MACs. Falls back to `NEXTAUTH_SECRET`. |

## Summary of decisions needing reviewer attention

| ID | Decision | Rule touched |
|---|---|---|
| R6 | Add `postal-mime` and `html-to-text` to `packages/features` | Ask first: new dependencies |
| R12 | Add `bookingRepliesEnabled` columns to `User` and `EventType` | Ask first: schema |
| R18 | Add enum values `EMAIL_REPLY` and `EMAIL_REPLY_COMMAND`; audit `enforce` flag | Ask first: schema |
| data-model | New tables `BookingReplyToken`, `BookingReplyMessage`, `BookingReplyDelivery`, `InboundEmailLog` | Ask first: schema |
| R13 | `handleCancelBooking` honours an attendee `actor` for host detection | Multi-package change |
| R14 | Extract `BookingConfirmationService` from the tRPC confirm handler | Multi-package change |
| R9 | `BaseEmail` hook plus two base-class overrides | Multi-package change |
| R11 | Optional linear backoff in the internal tasker | Shared infra change |
