# Research: Booking Replies

**Feature**: 001-booking-replies | **Date**: 2026-12-24 | **Plan**: [plan.md](./plan.md)

Each section records one decision: what was chosen, why, and what else was considered. Codebase facts were verified by reading the files named in each section. There was no one to ask, so decisions that a reviewer may want to reverse are marked **(reversible)**.

## 1. Reply address format and matching

**Decision**: Add `Booking.replyToken` (opaque, random, 128 bits, unique). The address is `<replyToken>@<BOOKING_REPLIES_INBOUND_DOMAIN>`. Token is generated lazily the first time an email is sent for a booking (FR-005) with an atomic `updateMany where replyToken IS NULL`.

**Rationale**: The spec says booking numbers are sequential and guessable (spec decision 1). Commands run only when the recipient is the token address, so the token must be unguessable. A per-booking column also gives FR-002: one address for all emails and all seats of a slot, because a seated slot is one `Booking` row.

**Matching order** (FR-004, FR-010): (a) recipient token → booking, command allowed; (b) `[#<bookingId>]` in subject → booking, message only; (c) `In-Reply-To`/`References` matching a stored outgoing message id → booking, message only. Option (c) needs a table of outgoing `Message-ID`s, which the codebase does not keep today (the email send result is discarded). **Decision (reversible)**: ship (a) and (b) in slice 5. Defer (c) and record it as a follow-up; it would need its own schema approval.

**Alternatives considered**:
- Sequential booking id in the address: rejected, guessable, and would let a forged email run CONFIRM.
- Plus-addressing on a shared mailbox (`reply+<token>@`): rejected as the default because not every provider preserves it; the token-as-local-part form works with all four channels.

## 2. Where the reply address is written into emails

**Decision**: Extend `packages/lib/getReplyToHeader.ts` to return the booking's reply address when Booking Replies is effectively on, and add `packages/lib/bookingReplySubject.ts` for the `[#<id>]` suffix. Booking email templates already call `getReplyToHeader`; the subject suffix is added where each booking template builds its subject.

**Rationale**: Reusing the existing `replyTo` path keeps FR-001 in one place. Existing `replyTo` currently points at the organizer; when the feature is effective, the reply address replaces it so a reply cannot bypass the inbound channel.

**Verified**: `getReplyToHeader` (packages/lib/getReplyToHeader.ts) returns `{ replyTo }` built from the organizer and additional emails. Its test file pins the string-type contract (`getReplyToHeader.test.ts`), which must keep passing.

**Open detail for slice 4**: Confirm during implementation that every booking email template calls `getReplyToHeader`; any that does not gets the same call. A grep over `packages/emails/templates/` is the check.

## 3. Confirm and Decline reuse (architecture constraint)

**Decision**: Extract the Confirm/Decline use case from `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` (487 lines) into `packages/features/bookings/lib/confirmOrDecline/`. The tRPC handler keeps auth and input and calls the extracted use case. The reply flow calls the same use case with `source: "REPLY"` and the sender's address.

**Rationale**: `confirm.handler.ts` imports `TRPCError` and takes a tRPC `ctx`. The architecture rules forbid `packages/features` from importing `@calcom/trpc`, and the spec requires the same emails, calendar changes, webhooks, refunds and workflow triggers as the button (FR-014). Duplicating the logic would drift. The file already imports `handleConfirmation` from `packages/features`, so the core is close to extractable.

**Verified**: `handleConfirmation` lives in `packages/features/bookings/lib/handleConfirmation.ts`. Cancel is already in features as `packages/features/bookings/lib/handleCancelBooking.ts`, so CANCEL needs no extraction.

**Open detail (slice 1)**: The confirm path must guard against a double action (spec edge case: web confirm races reply CONFIRM). Confirm in slice 1 that the status change is conditional (`WHERE status = PENDING`) so the second caller gets "already confirmed" and no duplicate effects. If it is not conditional today, add the conditional update in the extraction PR.

**Alternatives considered**: Calling the tRPC router from the reply handler by constructing a fake context. Rejected: it bypasses the layering rules and forges a session.

## 4. Cancel by reply and seat handling

**Decision**: CANCEL calls `handleCancelBooking` for host and non-seated attendees (whole booking). For a seat attendee it calls the seat-cancel path already used by the seat Cancel link, `packages/features/bookings/lib/handleSeats/cancel/cancelAttendeeSeat.ts`, which cancels only that seat (spec decision 4).

**Rationale**: The spec requires CANCEL to do what the Cancel link in that email does (FR-013). Reusing the existing paths is the only way to get identical webhooks and emails.

**Verified**: `cancelAttendeeSeat.ts` exists and sends the cancelled-seat email through `sendCancelledSeatEmailsAndSMS`.

## 5. Sender identification

**Decision**: Pure function `identifySender(from, booking)`. Normalise the From address (trim, lowercase). Host if it equals the host's account email or a verified secondary email (`VerifiedEmail` for the user). Otherwise attendee, guest or seat attendee if it equals a `Attendee.email` on the booking (via `BookingSeat` for seats). Otherwise outside address. Host wins when both match (spec edge case). An address matching more than one seat in the same seated event gets messages but no commands.

**Rationale**: FR-009 and the spec's mixed-match edge case. Keeping it pure makes the rules unit-testable without a database.

**Alternative considered**: Matching on the `Reply-To` header. Rejected: Reply-To is what the sender chose for replies, and it is easier to spoof than From is to read; the spec says From.

## 6. Command grammar

**Decision**: `extractCommand(text)`: take the first non-empty line, strip trailing punctuation, split on the first whitespace; first word compared case-insensitively against `CANCEL`, `CONFIRM`, `DECLINE` only (FR-007, FR-044). Reason is the rest of the first line, trimmed, truncated to 500 characters. No aliases, no AI, no stemming.

**Rationale**: The spec's exact rules, which exclude "reschedule", "CANCLE", "Confirmed, thanks" and "Cancellation please" by construction, because the first word is compared as a whole token.

**Alternative considered**: Regex prefix match. Rejected: `CANCELLATION` would match `CANCEL` by prefix.

## 7. Quoted history, signatures and HTML

**Decision**: Use `node-html-parser` (already a dependency of `apps/web` and `packages/ui`) to convert HTML-only bodies to text (`htmlToText.ts`). Strip quoted history in-house (`stripQuotedHistory.ts`): lines starting with `>`, the `-----Original Message-----` marker, `On <…> wrote:` lines, and the RFC signature delimiter `-- `. Mailgun's `stripped-text` and Postmark's reply text are used when the provider supplies them.

**Rationale**: No new dependency is needed for HTML. Quote-stripping rules are short and their behaviour is what the spec pins down (FR-006), so an in-house version with tests is preferable to an opaque library.

**Verified**: `node-html-parser` appears in `apps/web/package.json` and `packages/ui/package.json`. `html-to-text`, `email-reply-parser` and `mailparser` are not in any `package.json`.

## 8. Raw MIME parsing for the operator MTA channel

**Decision**: Parse the raw RFC 5322 body in `rawMime.ts`. Provisional library: `postal-mime` (zero runtime dependencies, parses headers, text and HTML). **This is a new dependency and needs approval** (`CLAUDE.md` "Ask first"). If it is not approved, slice 5 ships without the raw channel and the spec's fourth channel (FR-034) is deferred and recorded as such.

**Rationale**: Hand-parsing MIME (encodings, multipart, charsets) is error-prone and is exactly the kind of security-sensitive code the repo asks humans to review. A maintained parser is the lower-risk choice.

**Alternatives considered**: `mailparser` (larger, pulls many transitive packages); hand-rolled parser (rejected above).

## 9. Provider verification

**Decision**:
- **Postmark**: HTTP basic auth, credentials in `BOOKING_REPLIES_POSTMARK_USER` / `_PASSWORD`, compared in constant time.
- **Mailgun**: verify the HMAC-SHA256 signature over `timestamp + token` using the signing key (`BOOKING_REPLIES_MAILGUN_SIGNING_KEY`), reject timestamps older than 15 minutes, and reject replayed tokens for the window.
- **SendGrid**: Inbound Parse has no request signature. Use HTTP basic auth configured on the Inbound Parse URL, plus a high-entropy path segment; both are checked.
- **Raw MTA**: `Authorization: Bearer <BOOKING_REPLIES_RAW_INBOUND_KEY>`, constant-time compare.

All four enforce FR-035. SPF, DKIM and DMARC results are read and stored on `InboundEmailRecord` only (FR-040); they never decide acceptance.

**Rationale**: Spec decision 13 keeps provider authentication enforced while relaxing sender checks. Mailgun's signature and Postmark's basic auth are what each provider documents for inbound webhooks.

**Alternative considered**: Trusting SPF/DKIM to accept mail. Rejected by the spec (FR-040) and because DMARC is deliberately not enforced.

## 10. Idempotency

**Decision**: `InboundEmailRecord` has a unique key on `(provider, providerMessageId)`. For raw MIME, the key is the `Message-ID` header, or a SHA-256 of the raw body when absent. A duplicate insert is treated as "already processed" and returns without saving or relaying (FR-029).

**Rationale**: Providers retry on timeout. The unique key makes the write itself the dedupe gate, which is safer than a read-then-write race.

## 11. Background processing and retries

**Decision**: The route verifies, parses to `InboundEmailDto`, inserts the `InboundEmailRecord` as `RECEIVED`, enqueues `bookingReplyInbound` through the existing Tasker (`packages/features/tasker`), and returns 200. The task does matching, command/message handling, persistence and relay. The tasker's retry (`attempts`, `maxAttempts`, `retry`) covers FR-037's exponential backoff. With `ENABLE_ASYNC_TASKER=false`, the existing sync fallback runs the same task inline.

**Confirmed (T004)**: the Tasker task registry is `packages/features/tasker/tasks/index.ts`, with payload types in `packages/features/tasker/tasker.ts` (`TaskPayloads`). The cron route is `apps/web/app/api/tasks/cron/route.ts` and the cleanup route is `apps/web/app/api/tasks/cleanup/route.ts`.

**Verified**: `packages/features/tasker/repository.ts` has `attempts` / `retry` support and `task-processor.ts` retries with `attempt` counters. Trigger.dev config patterns (`patterns-trigger-dev`) apply only if the Trigger.dev path is used; the Tasker path is the default here.

**Alternative considered**: Processing in the webhook request. Rejected: provider timeouts cause retries and duplicates.

## 12. Reply retention and cleanup

**Decision**: `inboundEmailCleanup` Tasker task deletes `InboundEmailRecord` rows older than 30 days (FR-039). It runs from the existing cron runner that already drives due tasks (`packages/features/tasker/api/cron.ts`).

**Verified**: `apps/web/app/api/tasks/cron/route.ts` runs `packages/features/tasker/api/cron.ts` every minute.

**Conversation retention**: `BookingConversationMessage` rows are deleted with their booking (`onDelete: Cascade`), matching spec decision 12.

## 13. Daily relay cap

**Decision**: Count relayed messages for a booking in the last 24 hours (`BookingConversationMessage` where `relayed = true` and `createdAt >= now - 24h`) using an indexed query on `(bookingId, createdAt)`. Over 50, store the message with `relayed = false` and `notRelayedReason = CAP_EXCEEDED` and show it to the host (FR-027).

**Rationale**: A count-based window needs no separate counter table and stays correct across retries. The index keeps it cheap.

**Alternative considered**: A Redis counter. Rejected: adds infrastructure, and the cap is a correctness backstop, not a rate limiter.

## 14. Relay construction and privacy

**Decision**: `relayRecipients(sender, participants, showAttendees)` is pure and returns the recipient list (excludes the sender, applies FR-024 and FR-020 rules). Each recipient receives a separate `BaseEmail` send (FR-022). The relayed email's "In this conversation" line uses only the names and emails the recipient is allowed to see (FR-042).

**Relay email**: `from` is `"<sender name> via Cal.diy"` on `serverConfig.from` (FR-021). `replyTo` is the booking's reply address. Headers: `Auto-Submitted: auto-generated` so auto-responders do not loop.

**Alternative considered**: One email with all recipients in `To`. Rejected by FR-022.

## 15. Loop and auto-reply handling

**Decision**: Drop auto-replies, out-of-office and bounces before any matching (FR-028): `Auto-Submitted` other than `no`, `X-Autoreply`, `Precedence` of `bulk`, `junk` or `auto_reply`, multipart/report content, and sender `mailer-daemon` or `postmaster`. Log as `IGNORED` with a reason. Replies with no reference at all also get no notice (spec decision 6).

## 16. Feature flag and instance gate

**Decision**: Add `"booking-replies": boolean` to `AppFlags` in `packages/features/flags/config.ts`. Seed it disabled in a migration following `data-prisma-feature-flags`. The effective check is `checkIfFeatureIsEnabledGlobally("booking-replies")` plus `BOOKING_REPLIES_INBOUND_DOMAIN` set plus host and event-type toggles (FR-030 to FR-032).

**Verified**: `FeaturesRepository.checkIfFeatureIsEnabledGlobally` (packages/features/flags/features.repository.interface.ts) is already used by `BaseEmail.sendEmail` for the `emails` kill switch.

**Feature flag type**: `RELEASE` (rollout gate). **(reversible)**

## 17. Audit source for command history

**Decision**: Add `REPLY` (`@map("reply")`) to `BookingAuditSource` in `packages/prisma/schema.prisma`, and `"REPLY"` to `ActionSourceSchema` / `ValidActionSourceSchema` in `packages/features/booking-audit/lib/types/actionSource.ts`. The actor is `GUEST` for outside addresses and `ATTENDEE` or `USER` where a record exists (existing `AuditActor` types).

**Rationale**: FR-015 needs source "reply". The existing enum has `WEBHOOK`, `SYSTEM` and `UNKNOWN`, and none fits.

**Verified**: `BookingAuditSource` enum and `ActionSourceSchema` both exist as read above. Adding an enum value is a schema change and needs approval (slice 2).

## 18. Settings, event type and admin placement

**Decision**:
- Host toggle: `User.bookingRepliesEnabled Boolean @default(true)`, shown in `apps/web/modules/settings/my-account/general-view.tsx` with `SettingsToggle` (existing pattern in the same file).
- Event-type toggle: `EventType.bookingRepliesEnabled Boolean @default(true)`, in `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`.
- Admin page: `apps/web/modules/settings/admin/booking-replies-view.tsx`, with the permission check in the route's `page.tsx`, never `layout.tsx` (CLAUDE.md rule).

**Verified**: `general-view.tsx` already uses `SettingsToggle` for several toggles; `EventAdvancedTab.tsx` exists under `apps/web/modules/event-types/components/tabs/advanced/`.

**Rationale for columns not metadata**: Metadata JSON would avoid a migration but cannot be filtered or indexed, and the reply path must check it per message.

## 19. Testing approach

**Decision**:
- Pure functions (parse, sender, command policy, relay recipients, cap math): Vitest unit tests beside the source, covering every rule in the spec's edge cases.
- Repositories: `*.integration-test.ts` against the test database, following `features.repository.integration-test.ts`.
- Route handlers: tests for auth rejection (FR-035) and for the 200 acknowledgement without processing.
- Relay and command services: tests with repository mocks (no `mockDeep`, per `testing-mocking` rule: simple fakes).
- Run with `TZ=UTC yarn vitest run <path>`. Type check with `yarn type-check:ci --force` before each push.

## 20. Unresolved items

None block planning. Items that need a person before tasks are generated are listed in plan.md under "Decisions that need a human".
