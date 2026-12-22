# Implementation Plan for Booking Replies

**Feature branch identifier** `001-booking-replies` (detached checkout)  
**Date** 2026-12-09  
**Spec** [Booking Replies](spec.md)

## Summary

Add reply-by-email to existing booking notifications and booking pages. Authenticate and queue incoming mail from four supported ingress sources, resolve it against a booking or seated slot, and project its Conversation for each authorized viewer or email recipient. Reuse existing booking actions with independently verified authority and durable operation tracking.

## Technical Context

| Area | Design |
| --- | --- |
| Language and runtime | TypeScript 5.9, Node.js and Next.js App Router in the Yarn 4/Turbo monorepo |
| Primary dependencies | Prisma/PostgreSQL, tRPC/Zod, existing feature flags and tasker, Nodemailer and existing email templates, React and next-i18next |
| Storage | Account and event preferences, slot Conversations, references, delivery ledger, action checkpoints and outbox in PostgreSQL |
| Testing | Vitest unit and integration suites, targeted Playwright and authenticated provider setup scenarios |
| Target | Self-hosted web app with HTTPS ingress, SMTP transport and a recurring worker |
| Performance | Durable acknowledgement within provider limits. At least 95% of eligible messages appear and reach recipients within 60 seconds under normal conditions. Target sub-five-second work pickup and measure end-to-end latency. |
| Constraints | 50 ordinary relays per Conversation per UTC day, 10,000 characters, 30 days of delivery diagnostics, three transient retries, individual emails and no hidden-seat leakage |
| Scope | Booking lifecycle mail, booking host/participant views, account/event settings, admin diagnostics, four ingress modes and telemetry. Rollout defaults off. Beta target 2027-02-22 and v6.5 GA target 2027-04-05. |

## Constitution Check

The constitution file contains the unfilled template. Apply the repository's Cal.diy development guide as the active project guidance.

| Gate | Before research | After design |
| --- | --- | --- |
| Existing architecture and dependency discipline | Use the repository stack and locate current integration paths | Feature services own policy. Repositories use Prisma select projections. Routes validate inputs and authorize entry. Proposed schema and cross-package implementation follow the repository's approval boundaries during implementation. |
| Data and access | Preserve existing action scopes and privacy | Provider authorization, mailbox evidence and action authorization are distinct checks. Booking pages and mail use recipient-specific projections. Admin checks sit in page and procedure. No secrets or bodies in logs. |
| Quality and review | Plan targeted verification and small changes | Stage focused reviews by persistence, ingress/processing, action integration, outbound mail, and UI. Use direct imports, type imports, ErrorWithCode outside routers, existing translation conventions, Biome and CI type checks. |

Planning gates pass. No constitution exception is required.

## Project Structure

### Documentation

- [Research](research.md)
- [Data model](data-model.md)
- [Mail and booking surface contracts](contracts/booking-replies.md)
- [Validation quickstart](quickstart.md)

### Source integration

| Area | Repository location |
| --- | --- |
| Persistence and defaults | `packages/prisma/schema.prisma`, `packages/prisma/migrations/`, `packages/features/flags/config.ts` |
| Reply domain | Proposed `packages/features/bookings/lib/bookingReplies/` for service, repository, parser, provider adapters, authorization and worker integration |
| Ingress and tasks | New routes under `apps/web/app/api/booking-replies/`, existing `packages/features/tasker/` and `apps/web/app/api/tasks/cron/route.ts` |
| Existing actions and audit | `packages/features/bookings/lib/handleCancelBooking.ts`, `packages/features/bookings/lib/handleSeats/cancel/`, `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts`, `packages/features/booking-audit/lib/` |
| Outbound and threading | `packages/emails/email-manager.ts`, `packages/emails/templates/`, `packages/emails/src/templates/`, `apps/web/app/api/cron/bookingReminder/route.ts` and the existing booking email task paths |
| Booking UI | `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`, `packages/features/bookings/services/BookingDetailsService.ts`, `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx` and its view |
| Settings and admin | Account `general-view.tsx`, event `EventAdvancedTab.tsx`, settings admin page alongside `admin/flags`, `packages/trpc/server/routers/viewer/admin/_router.ts`, `packages/i18n/locales/en/common.json` |

## Implementation approach

1. **Persistence and gating (FR-001, FR-007, FR-012, FR-014).** Add default-on host and event settings and default-off instance gate. Design additive migrations and lazy address allocation so existing notifications, bookings and seat links continue working. Add bounded diagnostic retention and pending-content cleanup.
2. **Acceptance and routing (FR-002–005, FR-010, FR-013).** Authenticate and normalize each provider into one contract, acquire dedupe ownership and enqueue by opaque ID. Process token, subject and parent routing in precedence order, reject ambiguous matches and parse bounded new text. Classify claimed identity separately from verified identity. Use trusted metadata for auto-reply and bounce exclusion.
3. **Actions and audit (FR-004–006, FR-010–011).** Resolve verified actor and scoped credentials before calling existing booking action policy. Require a conditional pending transition for confirm/decline. Preserve cancellation reason validation and seat reference. Thread operation IDs through side effects and audit attempts. Use failure cards for verified eligible recipients with links generated by current action policy.
4. **Mail and views (FR-001, FR-007–009, FR-011–012).** Trace lifecycle and reminder entry points across both template paths. Decorate enabled mail just before send with Reply-To, final subject number and persisted message reference. Apply the same escaped-text projection to host post, history and individual relay fanout. Filter seat details, recipient roster and booking links at render time.
5. **Operations and rollout (FR-010, FR-013–015).** Add admin setup and the last 50 accepted delivery diagnostics in descending receipt order. Capture provider and route classes, statuses, retry outcomes, relay sends/bounces and turnaround. Use durable aggregates for unique bookings with replies, replies per 100 bookings (same reporting cohort), cancellations and confirmations by email, and hourly inbound volume. Preserve self-hosted visibility and external telemetry opt-out. Pilot with all providers, use route counts to evaluate the unmatched target, and measure first-attempt completion with design partners before GA.
