# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` (name reserved; no git branch exists yet) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

**Note**: This plan was produced by `/speckit-plan` with no one available to answer questions. Every choice that the spec or skill left open is recorded in [research.md](./research.md) under "Decision", with the reason and the alternatives considered. Items that need a human sign-off before tasks are generated are listed in the last section of this file.

## Summary

Booking Replies lets a host or attendee reply to any booking email. The reply is captured, saved to a per-booking Conversation, and relayed by email to the other people on the booking. A reply whose first word is `CANCEL`, `CONFIRM` or `DECLINE` also runs the same action as the matching button, but only when it arrives at the booking's own reply address and the sender is allowed to run that command.

Technical approach, in short:

1. **Reply address per booking.** Add an opaque, unguessable `replyToken` to `Booking`. Every booking email carries `Reply-To: <token>@<BOOKING_REPLIES_INBOUND_DOMAIN>` and a `[#<bookingId>]` subject suffix. Commands run only when the token address is the recipient; the subject and the `References` header are fallbacks that can create messages but never run commands (FR-004, FR-010).
2. **Inbound channels.** Four HTTP route handlers under `apps/web/app/api/booking-replies/inbound/` (Postmark, Mailgun, SendGrid, raw MIME). Each verifies its provider's request authentication, normalises the message into one internal DTO, persists an `InboundEmailRecord` (no bodies) and acknowledges quickly. All processing runs in a Tasker task with retries and exponential backoff.
3. **Framework-agnostic feature slice.** All logic lives in a new `packages/features/booking-replies/` slice (parsing, sender identification, command rules, relay, repositories, services), wired with the repo's `@evyweb/ioctopus` DI moduleLoader pattern. Prisma is touched only from repositories.
4. **Reuse of existing actions.** CANCEL reuses `handleCancelBooking` (already in `packages/features`). CONFIRM and DECLINE currently live in `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, which `packages/features` may not import. So the first slice extracts the Confirm/Decline use case into `packages/features/bookings/`, and the tRPC handler becomes a thin caller. The reply flow then calls the same use case.
5. **Conversation and relay.** New `BookingConversationMessage` table. Relayed mail is a new `BaseEmail` template sent once per recipient, with `from` = `"<name> via Cal.diy"` on the platform sender and `replyTo` = the booking's reply address.
6. **Settings, flag and admin.** Host toggle in Settings → General (`User.bookingRepliesEnabled`), event-type toggle on the Advanced tab (`EventType.bookingRepliesEnabled`), feature flag `booking-replies`, and an instance admin page listing the provider, domain, setup steps and the last 50 inbound records.
7. **Audit.** Each command is recorded in `BookingAudit` with a new source value `REPLY`.

## Technical Context

**Language/Version**: TypeScript (strict), Node.js as pinned by the repo; Yarn 4 workspaces monorepo with Turbo.

**Primary Dependencies**: Next.js App Router (`apps/web`), Prisma (`@calcom/prisma`), zod, `@evyweb/ioctopus` DI (`packages/features/di`), the Tasker (`packages/features/tasker`), `BaseEmail` + nodemailer (`packages/emails`), tRPC only in `packages/trpc` (not used by the new slice), `node-html-parser` (already used in `apps/web` and `packages/ui`) for HTML to text. **No new runtime dependency is planned yet**; see the MIME parser decision in research.md (it needs approval).

**Storage**: PostgreSQL via Prisma. New enum values, new columns on `Booking` and `EventType` and `User`, and two new tables (`BookingConversationMessage`, `InboundEmailRecord`). Migrations under `packages/prisma/migrations/`.

**Testing**: Vitest for unit tests (`TZ=UTC yarn vitest run <path>`), `*.integration-test.ts` for Prisma-backed repositories (pattern already used by `features.repository.integration-test.ts`), and Playwright E2E only for the settings and conversation UI, and only if the `ready-for-e2e` label is added.

**Target Platform**: Self-hosted and hosted Cal.diy (Linux server running Next.js). Inbound email arrives from Postmark, Mailgun, SendGrid, or an operator's own MTA.

**Project Type**: Web application monorepo. The feature is a domain slice in `packages/features` plus route handlers and UI in `apps/web`.

**Performance Goals**: Inbound webhook acknowledged without waiting for processing (FR-037). SC-001: a genuine reply is saved, or acted on, within 2 minutes of reaching the operator's mail system. SC-004: a CONFIRM or DECLINE reply takes effect within 1 minute. The per-recipient relay loop is linear in the number of people on the booking, with no O(n²) matching; seat-visibility filtering uses a precomputed set (CLAUDE.md performance rule).

**Constraints**:
- Commands run only at the booking's own reply address (FR-010). A forged From can only create a message (spec decision 1 and 2).
- Provider verification is enforced; SPF, DKIM and DMARC are logged only (FR-035, FR-040).
- No message bodies in `InboundEmailRecord` or application logs (FR-039, FR-041).
- Stored text ≤ 10,000 characters; CANCEL/DECLINE reason ≤ 500 characters; ≤ 50 relayed messages per booking per day (FR-026, FR-027, FR-007).
- The feature is inert unless the `booking-replies` flag is on, `BOOKING_REPLIES_INBOUND_DOMAIN` is set, the host setting is on and the event-type setting is on (FR-030 to FR-032).
- `packages/features` must not import `@calcom/trpc` (architecture rule). Repositories are the only Prisma users; DTOs cross boundaries (data rules).
- Never use `as any`; `select` instead of `include`; `ErrorWithCode` (not `TRPCError`) in non-tRPC code; `import type`; direct source imports, no barrels; UI strings through `t()` and `packages/i18n/locales/en/common.json`.

**Scale/Scope**: Beta from 2027-02-22, GA in v6.5 on 2027-04-05. Per booking, a few dozen messages at most; the daily relay cap bounds fan-out. Inbound volume is that of operators' booking mail, and the 30-day retention keeps `InboundEmailRecord` bounded.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template** (placeholders such as `[PRINCIPLE_1_NAME]`). It ratifies no principles, so no constitution gate can be evaluated. As the effective gates, this plan uses the repository's own rules in `CLAUDE.md` and `agents/rules/`.

| Gate (source) | Status | How the plan meets it |
|---|---|---|
| Architecture: feature logic in `packages/features`, no `@calcom/trpc` import (`architecture-features-modules`, `quality-error-handling`) | PASS | New slice is framework-agnostic. Confirm/Decline extraction removes the only tRPC coupling. |
| Dependency direction lib → app-store → features → trpc → web (`architecture-circular-dependencies`) | PASS | Routes live in `apps/web`, depend on features; features do not import web. |
| Repository pattern and DI moduleLoader; no Prisma in services (`data-repository-pattern`, `patterns-dependency-injection`) | PASS | Three repositories plus DI modules and containers. Services receive repositories. |
| DTOs at boundaries; no Prisma types in UI (`data-dto-boundaries`) | PASS | Normalised `InboundEmailDto`, `ConversationMessageDto`, string-literal enums. |
| `select` not `include`; never return `credential.key` (`data-prefer-select-over-include`) | PASS | Explicit `select` in every new query. No credential reads are needed. |
| Non-breaking API changes (`api-no-breaking-changes`) | PASS | Only new routes and new optional fields. No v2 API surface changes. |
| Feature-flag seeding through a migration (`data-prisma-feature-flags`) | PASS | Seed migration inserts `booking-replies` disabled. |
| Tasker pattern with schemaTask, retry and OOM config (`patterns-trigger-dev`) | PASS | Tasker task `bookingReplyInbound` with retry policy; sync fallback via `ENABLE_ASYNC_TASKER=false`. |
| Small PRs: <500 lines and <10 code files each (`CLAUDE.md` PR size, `quality-review-checklist`) | PASS WITH SPLIT | The whole feature exceeds this. The plan splits it into six ordered PRs (see "Delivery slices"). |
| Schema changes require approval (`CLAUDE.md` "Ask first") | NEEDS APPROVAL | Schema changes are designed here but not applied. Approval is recorded as a pre-task gate. |
| New dependencies require approval (`CLAUDE.md` "Ask first") | NEEDS APPROVAL | Plan adds none unless the raw-MIME decision in research.md is approved. |
| Permission checks in `page.tsx`, never `layout.tsx` (`CLAUDE.md`) | PASS | Admin page checks instance-admin in its `page.tsx`. |
| Translations for UI strings (`CLAUDE.md`) | PASS | All notice text and settings labels go into `common.json`. |
| No secrets committed; env vars documented in `.env.example` only | PASS | Provider secrets are env-only; `.env.example` gets placeholder names. |
| Test coverage for new code near 80% (`testing-coverage-requirements`) | PASS (planned) | Unit tests for parsing, sender rules, command rules, relay recipients, cap; integration tests for repositories; route tests for auth. |
| No O(n²) (`performance-avoid-quadratic`) | PASS | Seat and recipient sets via Map/Set. |

**Result**: No unjustified violations. Two gates need human approval before task generation (schema changes, new dependency), and the plan splits the work to satisfy the PR size rule.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── spec.md                  # Specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions, rationale, alternatives
├── data-model.md            # Phase 1 output: entities, fields, state transitions
├── quickstart.md            # Phase 1 output: validation guide
├── contracts/
│   ├── inbound-email.md     # HTTP contract for the four inbound channels
│   └── reply-commands.md    # Command grammar, sender rules, outcomes and notices
├── checklists/
│   └── requirements.md
└── tasks.md                 # Phase 2 output (/speckit-tasks; NOT created here)
```

### Source Code (repository root)

```text
packages/features/booking-replies/             # NEW vertical slice (framework-agnostic)
├── lib/
│   ├── address/
│   │   └── replyAddress.ts                    # build/parse <token>@<domain>; token generation
│   ├── inbound/
│   │   ├── types.ts                           # InboundEmailDto (normalised)
│   │   ├── adapters/
│   │   │   ├── postmark.ts                    # payload → InboundEmailDto
│   │   │   ├── mailgun.ts
│   │   │   ├── sendgrid.ts
│   │   │   └── rawMime.ts                     # operator MTA: raw RFC 5322 → InboundEmailDto
│   │   └── verifyProviderRequest.ts           # basic auth / HMAC signature / bearer key
│   ├── parse/
│   │   ├── htmlToText.ts
│   │   ├── stripQuotedHistory.ts              # quoted lines, "On … wrote:", signatures
│   │   └── extractCommand.ts                  # FR-007 keyword rules, 500-char reason
│   ├── sender/
│   │   └── identifySender.ts                  # FR-009 host / attendee / guest / seat / outside
│   ├── commands/
│   │   ├── commandPolicy.ts                   # FR-011 who may run what; pure function
│   │   ├── ReplyCommandService.ts             # runs CANCEL/CONFIRM/DECLINE via existing use cases
│   │   └── commandNotices.ts                  # FR-016 notice reasons
│   ├── relay/
│   │   ├── relayRecipients.ts                 # FR-020, FR-024 recipient set (pure)
│   │   ├── dailyRelayCap.ts                   # FR-027
│   │   └── RelayMessageService.ts             # one BaseEmail per recipient
│   ├── service/
│   │   ├── InboundReplyService.ts             # orchestrates one inbound message end to end
│   │   └── ReplyAddressService.ts             # backfills replyToken (FR-005)
│   ├── repositories/
│   │   ├── BookingReplyRepository.ts          # booking lookup by token/id, token backfill
│   │   ├── ConversationMessageRepository.ts   # save/list messages, daily relayed count
│   │   └── InboundEmailRecordRepository.ts    # dedupe, status, 30-day delete
│   ├── di/
│   │   ├── tokens.ts
│   │   ├── *.module.ts                        # bindModuleToClassOnToken per class
│   │   └── *.container.ts                     # getInboundReplyService(), etc.
│   └── types.ts                               # DTOs and string-literal unions
└── tests/                                     # *.test.ts beside sources; *.integration-test.ts for repos

packages/features/bookings/lib/confirmOrDecline/   # NEW (refactor slice 1)
├── confirmOrDeclineBooking.ts                 # use case moved from trpc confirm.handler.ts
└── confirmOrDeclineBooking.test.ts

packages/features/tasker/tasks/
├── bookingReplyInbound.ts                     # NEW schemaTask body; dispatches InboundReplyService
├── inboundEmailCleanup.ts                     # NEW 30-day retention delete
└── index.ts                                   # register tasks (existing file)

packages/features/tasker/tasks/…               # cron entry: packages/features/tasker/api/cron.ts already runs due tasks

packages/emails/templates/
├── booking-reply-relay-email.ts               # NEW relayed message template
└── booking-reply-notice-email.ts              # NEW: "no longer accepts replies" and "command not carried out"
packages/emails/email-manager.ts               # add sendBookingReplyRelayEmail / sendBookingReplyNoticeEmail

packages/lib/
├── getReplyToHeader.ts                        # MODIFY: return the reply address when feature is effective
└── bookingReplySubject.ts                     # NEW: "[#<id>]" subject suffix helper (used by booking email templates)

packages/features/flags/config.ts              # MODIFY: add "booking-replies" to AppFlags
packages/features/booking-audit/lib/types/actionSource.ts   # MODIFY: add "REPLY" to action source schemas

packages/prisma/schema.prisma                  # MODIFY (approval gate): see data-model.md
packages/prisma/migrations/<ts>_booking_replies_schema/migration.sql     # NEW
packages/prisma/migrations/<ts>_seed_booking_replies_feature/migration.sql # NEW (flag row, disabled)

apps/web/app/api/booking-replies/inbound/
├── postmark/route.ts                          # NEW POST handler, basic auth
├── mailgun/route.ts                           # NEW POST handler, HMAC signature
├── sendgrid/route.ts                          # NEW POST handler, basic auth or secret path
└── raw/route.ts                               # NEW POST handler, bearer key, raw MIME body
apps/web/app/api/cron/… or tasks cron          # reuse existing cron runner; no new cron route

apps/web/modules/settings/my-account/general-view.tsx            # MODIFY: host toggle
apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx  # MODIFY: event-type toggle
apps/web/modules/settings/admin/booking-replies-view.tsx         # NEW instance admin view (page.tsx checks admin)
apps/web/modules/bookings/…                                      # NEW Conversation panel in booking details
apps/web/modules/booking/…                                       # NEW Conversation section on the attendee booking page (exact file confirmed in tasks)

packages/i18n/locales/en/common.json           # MODIFY: all new UI and notice strings
.env.example                                   # MODIFY: placeholder names only
```

**Structure Decision**: Use the existing vertical-slice layout. New domain code goes in `packages/features/booking-replies/`, following the `booking-audit` slice as the reference (its `di/`, `lib/repository`, `lib/service` split). Routes stay in `apps/web/app/api/` because they are HTTP-specific. The Confirm/Decline extraction is a refactor PR placed before the feature, per the "refactor vs feature" split rule.

## Delivery slices (PR plan)

The whole feature is far above the 500-line and 10-file limits, so it ships as an ordered chain. Each slice is mergeable on its own. Everything stays behind the `booking-replies` flag, which is off by default.

| # | Slice | Contents | Gate |
|---|---|---|---|
| 1 | Refactor: extract Confirm/Decline | Move the use case out of `confirm.handler.ts` into `packages/features/bookings/lib/confirmOrDecline/`. tRPC handler becomes a thin caller. No behaviour change. | None beyond review |
| 2 | Schema and flag | Prisma changes, seed migration, `AppFlags` entry, `BookingAuditSource.REPLY`. | **Schema approval** |
| 3 | Pure reply library | `parse/`, `sender/`, `commands/commandPolicy.ts`, `relay/relayRecipients.ts`, `dailyRelayCap.ts`, `address/`. Unit tests only, no I/O. | None |
| 4 | Outgoing address and relay email | `getReplyToHeader` change, subject suffix, reply-address backfill, relayed and notice templates, `sendBookingReply*` in email-manager. | Feature flag off by default |
| 5 | Inbound channels and persistence | Four route handlers, `verifyProviderRequest`, adapters, `InboundEmailRecord`, Tasker task, retention cleanup. Messages saved and relayed; **no commands yet**. | **Dependency approval** if the raw-MIME parser is used |
| 6 | Commands and settings UI | `ReplyCommandService` (CANCEL, CONFIRM, DECLINE), command notices, host and event-type toggles, Conversation panel, admin page, i18n. | PM sign-off on spec decision 3 before 2027-03-15 |

Slices 3 and 4 can be developed in parallel after slice 2 is merged. Slice 5 must not enable commands. Slice 6 is the first to change booking state from email, so it ships last and only after the security review flagged in spec decision 2.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| Large feature across many files | Spec scope covers inbound channels, commands, relay, settings and admin | Single PR would breach the repo's PR size rule; slices keep each reviewable |
| Four inbound channels | The spec requires Postmark, Mailgun, SendGrid and a raw MTA path, plus migration overlap (FR-036) | Supporting one provider loses replies for operators on the others; a shared adapter interface keeps the cost to one parser each |
| Separate `InboundEmailRecord` and `BookingConversationMessage` | Inbound log must hold no bodies and expire after 30 days, while conversation messages live as long as the booking | One table would either keep bodies for 30 days only or never expire the log |
| Tasker-backed processing with a sync fallback | FR-037 requires quick acknowledgement with retries and backoff | Processing inline in the webhook risks provider timeouts and retry storms |

## Decisions that need a human before tasks are generated

These are the items the spec or the plan defers. None was answered by a person, so each has a provisional decision recorded in research.md.

1. **Schema changes** (slice 2) — `CLAUDE.md` requires approval. Provisional: proceed with the design in data-model.md.
2. **New dependency for raw MIME parsing** (slice 5) — `CLAUDE.md` requires approval. Provisional: use `postal-mime` if approved; otherwise slice 5 ships without the raw channel and FR-034's fourth channel is deferred.
3. **Spec decision 3** (Show attendees off versus Flow D) — needs PM confirmation before 2027-03-15. Provisional: follow G5 as written in the spec.
4. **Spec decision 2** (forged sender with a known reply address) — flagged for security review before GA. Slice 6 must not merge before that review.
