# Implementation Plan: Booking Replies

**Feature** `001-booking-replies` · **Checkout** detached HEAD · **Date** 2026-12-25 · **Input** [Booking Replies specification](spec.md)

## Summary

Give each booking a stable reply address. Receive and queue mail durably, resolve its booking and audience, and publish the same conversation to mail recipients and authorized booking-page viewers. Email actions require independent proof of authority and use the same booking decision paths as existing controls. Roll out behind an instance flag, with host and event-type preferences.

## Technical Context

| Area | Choice or constraint |
|---|---|
| Runtime | Existing Yarn 4.12/Turbo monorepo, strict TypeScript 5.9, React 18 and Next.js 16 web app, tRPC and Zod for UI procedures, Node handlers for mail adapters. |
| Storage and jobs | PostgreSQL via Prisma, durable inbox/outbox, existing Tasker cron, receipt-ID-only jobs. Keep transport and permission logic in services and data access in repositories. |
| Delivery | Existing Nodemailer transport. Each SMTP envelope carries one recipient. Acknowledge intake within 10 seconds; schedule initial processing plus three transient retries at 1, 5 and 15 minutes. |
| Scale | 10,000 characters of new text, 50 relay-eligible messages per booking per UTC day before fan-out, 20-seat pilot, latest 50 receipts and 30-day receipt retention. |
| Verification | Vitest parser, policy and adapter fixtures; PostgreSQL integration tests for races and cleanup; focused Playwright booking flows and MailHog inspection. |
| Target | Existing hosted and self-managed web deployments, including installations with Postfix or Exim. No new public API v2 surface. |

## Constitution Check

Pre-research gate passed. The file .specify/memory/constitution.md contains an unratified template. The applicable engineering rules come from AGENTS.md. Planning is documentation-only. Implementation requires coordination before schema, dependency or cross-package edits. Use additive migrations, Prisma select, direct imports, translated UI strings, page-level permission checks and service-layer ErrorWithCode with tRPC boundary mapping.

Post-design gate passed. The design fits the existing mail, booking, worker and settings layers. Review implementation in dependency-ordered slices below, subdividing at the repository’s 500-line and 10-code-file review limits. Each slice includes its focused checks and passes Biome and type checking before push.

## Project Structure

| Area | Implementation location and responsibility |
|---|---|
| Design | This plan, [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation guide](quickstart.md) under specs/001-booking-replies/. |
| Persistence and enablement | packages/prisma/schema.prisma and migrations; packages/features/flags/config.ts; User/EventType settings and existing permission-aware update procedures. |
| Core and worker | Proposed booking-replies services and repositories under packages/features/bookings/. Register receipt/relay/cleanup processing under packages/features/tasker/. |
| Mail and intake | packages/emails/email-manager.ts and booking template dispatch; apps/web/app/api/cron/bookingReminder/route.ts; proposed hosted routes under apps/web/app/api/inbound-email/ and local MTA command under scripts/. |
| Actions and history | packages/features/bookings/lib/handleCancelBooking.ts, packages/trpc/server/routers/viewer/bookings/confirm.handler.ts and packages/features/booking-audit/; share operation guards with existing callers. |
| Conversation | Extend apps/web/modules/bookings/components/BookingDetailsSheet.tsx, bookings-single-view and apps/web/components/booking/BookingListItem.tsx. Serve public reads through the existing booking/[uid] page and seat-link resolution. |
| Preferences and operations | Settings → General (“Let people reply to booking emails”), EventAdvancedTab (“Booking Replies”), new Settings → Admin → Booking Replies page. Authorize page and procedure separately. Put English strings with the existing common translations. |

### Integration sequence

1. Establish schema, effective enablement, migration and lazy token assignment. With flag off, deploy workers and verification support before emitting any new reply addresses.
2. Add booking-context headers and record outbound Message-IDs across request, confirmation, reminder, reschedule and cancellation paths. Preserve normal sender and unrelated transport options. Inventory organizer, attendee, guest and workflow-generated booking mail in parity tests.
3. Connect authenticated adapters and local pipe to durable intake. Claim work, suppress loops, route and normalize before applying the shared audience policy. Persist entries and recipient intents before dispatch.
4. Share action guards and effects with booking controllers. Extend audit source and host history projection. Never create a host session from inbound fields. Exercise paid, pending, seated and stale cases before enabling actions.
5. Wire owner posting, participant reads, scoped counts, private thread responses, preferences and admin receipts. Team booking read access alone cannot authorize a host post or expose outside mail.
6. Exercise retries, privacy, billing parity and provider migration; inspect pilot counters at each rollout gate. Turning off the flag closes inbound destinations and removes the reply address from subsequent mail. Recheck enablement on queued relays and pending commands.

### Measurement and release

Use the same eligible booking cohort and time window for bookings with replies (%) and distinct genuine inbound replies per 100 bookings. Divide successful EMAIL_REPLY cancellations and confirmations by all successful actions of the corresponding kind. Count logical messages once for routing share (token, number, thread, unmatched); count physical receipts by actual provider per UTC hour. Report terminal processing failures, relay handoffs, suppressed deliveries and correlated bounces. Preserve aggregate facts beyond receipt cleanup.

Keep demo disabled January 25, 2027. Open the four-design-partner beta February 22 and verify the four independent journeys, unmatched rate below 2%, per-recipient copy counts and zero unauthorized transitions. Review seated privacy and payment effects March 15. Compare cancellation/confirmation shares with 38%/71% pilot baselines. Enable configured instances by default for v6.5 on April 5 after acceptance and provider-switch reconciliation.

## Complexity Tracking

No constitution exception required. Durable recipient and action records address crash boundaries that a single worker retry cannot resolve. Ambiguous external handoffs require reconciliation, including with self-hosted SMTP.
