# Implementation Plan: Session Packs

**Branch** `001-session-packs` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Session Packs](spec.md)

## Summary

Let a coordinator sell prepaid sessions across consenting practitioners. A verified buyer or member can apply one purchase to a web or embedded booking. PostgreSQL commits the booking and its credits together. Payment confirmation activates a separate entitlement. History and email delivery can retry independently.

## Technical Context

- **Language/Version** — Strict TypeScript 5.9.3, Next.js 16.4.3 App Router, React, Node.js, Yarn 4.12.0 and Turbo.
- **Primary dependencies** — Existing NextAuth, tRPC, Zod, Prisma, payment apps, email templates, feature repository and cron routes. No new dependencies planned.
- **Storage** — PostgreSQL. Additive schema, constraints and indexes in [data model](data-model.md). No historical booking conversion.
- **Testing** — Vitest with real PostgreSQL for concurrency, Playwright for web and cross-origin embed, provider fixtures, fake clock, Biome and TypeScript.
- **Platform and scope** — Self-hosted web application and embed. Up to 100 original sessions, five members and instance-wide coverage. Exclude API v2, Platform atoms, coupons, member caps, subscriptions, gifts, cash balances and automated refunds.
- **Performance goals** — Publish in under five minutes, no additional steps for recognized clients, exactly one winner in 100/100 last-credit races. Index normalized lookup and batch upcoming visits. Paginate history and search. Keep provider calls and history projection outside booking transactions.
- **Constraints** — Account-free verification, least privilege, explicit practitioner consent, no additional payment for covered seats, current rights checked at commit. [Research](research.md) records decisions and alternatives.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains unratified placeholders only. No enforceable constitutional gates. Apply AGENTS.md engineering rules. Planning changes documentation only.

**After design — pass.** Reuse existing packages and direct source imports, typed select projections, service-owned rules, ErrorWithCode mapped to TRPCError at router boundaries, page.tsx permission checks and server authorization. No generated file edits or credential exposure. Obtain repository-required schema and cross-package approval before implementation. Split code reviews by dependency below, subdividing to stay below 500 changed lines and ten code files each. No exceptions required.

## Project Structure

### Documentation

specs/001-session-packs/ contains spec.md, plan.md, [research.md](research.md), [data-model.md](data-model.md), [contracts/session-packs.md](contracts/session-packs.md) and [quickstart.md](quickstart.md).

### Source code and delivery sequence

1. **Storage and rollout (FR-01).** Add packages/prisma migrations and regenerate Prisma. Register session-packs in packages/features/flags/config.ts and Settings → Admin → Features. Default off in beta, on for configured design partners on 2027-02-22 and all instances at v6.5 GA on 2027-04-12. Apply defaults idempotently at release/startup and scheduled boundaries, preserving explicit choices. Invalidate cached flags on changes. Use authoritative instance state on writes. Show apps/web/modules/shell/SideBar.tsx Packs for enabled users with installed payment apps.
2. **Offers and sales (FR-02–08, FR-21).** Add packages/features/session-packs services and narrow repositories, viewer and publicViewer tRPC handlers, authenticated Packs editor and Holders pages under apps/web/app. Add profile tab and [user]/packs/[slug] under (booking-page-wrapper). Filter public reads on live availability and invalidate listings on changes. Implement provider adapters in separate reviews with shared settlement tests. Persist pending before provider calls and retry with the same provider key. Allow reconciliation and existing holder support after app removal.
3. **Identity and sharing (FR-09–13).** Implement verification, private management page and membership controls per contract. Share lookup and selection in apps/web/modules/bookings/components/Booker.tsx and BookEventForm/BookingFields.tsx across web and embed. Ensure the embed never sends private state through parent messages.
4. **Atomic booking (FR-14–16).** In packages/features/bookings/lib extend bookingCreateBodySchema.ts and service/{RegularBookingService,RecurringBookingService}. Preserve ordinary validation, round-robin assignment, notice, limits, verification, availability and approval. Prepare all occurrences before opening the shared transaction. Revalidate changed constraints under locks. Thread transaction through handleNewBooking/createBooking.ts, first-seat creation and handleSeats/handleSeats.ts. Insert paid units and reserve pending capacity together. Skip handlePayment only on authorized settlement. For mixed seats derive paid state per seat and preserve unrelated payment obligations. Defer calendar, notification and webhook effects until commit. Retry failed effects without repeating booking writes.
5. **Lifecycle (FR-18–20).** Integrate handleCancelBooking.ts, packages/trpc/server/routers/viewer/bookings/{confirm,requestReschedule}.handler.ts and shared status/seat mutations. Return each affected live unit on cancellation, decline or host request, including bulk paths before seat deletion. Approval never spends again. Distinguish ordinary same-event moves by authorized original booking lineage. Transfer before cancellation effects in one transaction even if exhausted, expired, closed or coverage changed. A failed move rolls back both sides. A request to reschedule ends lineage and requires fresh selection.
6. **Communication and operations (FR-17, FR-22–24).** Update booking success and practitioner views, packages/emails/email-manager.ts and templates, packages/features/webhooks/lib/sendPayload.ts and packages/i18n/locales/en/common.json. Add authenticated apps/web/app/api/cron worker for pending reconciliation, operation projection and delivery. Schedule Pack expiring at expiry minus seven days with positive balance check. Send Pack running low per transition. Lease bounded batches, monitor overdue work and reconcile uncertain deliveries before retry.
7. **Measurement and release.** Count distinct offer creations and activated purchases per offer. Snapshot effective coverage at creation for all booked units so later edits cannot skew the covered share (pack-funded units / covered units, excluding transfers). Measure activation to first committed spend and reconstruct unused entitlement at expiry from ordered operations before the cutoff. Use internal IDs without emails or codes. Validate [acceptance scenarios](quickstart.md) before rollout. Disable sales and fresh spending for rollback while retaining reads, settlement, moves, returns and audit data. Keep additive tables intact.
