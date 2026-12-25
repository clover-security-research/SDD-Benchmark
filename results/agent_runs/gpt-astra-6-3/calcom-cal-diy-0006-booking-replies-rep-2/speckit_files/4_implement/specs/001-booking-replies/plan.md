# Implementation Plan: Booking Replies

**Branch** `001-booking-replies` (Spec Kit identifier, checkout at detached HEAD)  
**Date** 2026-12-24 · **Input** [Feature specification](spec.md)

## Summary

Add a booking-scoped Conversation shared by inbox replies and host posts. Keep physical delivery diagnostics separate from logical messages. Apply one server-side audience policy to every surface and require independent proof before delegating commands to existing booking operations.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and dependencies | Strict TypeScript 5.9.3, Node.js, Next.js 16.4.3 App Router, React, tRPC, Zod, Prisma, Nodemailer, Tasker, proposed streaming MIME parser |
| Storage | PostgreSQL transactions, unique keys, durable work and recipient effects |
| Testing | Vitest, PostgreSQL concurrency fixtures, captured mail and targeted Playwright scenarios |
| Target and project | Yarn 4.12/Turbo web monorepo, hosted or self-hosted Node workers with optional local MTA |
| Performance | Acknowledge within 10 seconds, 95% visible and delivered within two minutes. Poll due work every five seconds with bounded recipient concurrency. |
| Scale and constraints | Four sources, 20-seat trial, 50 messages per booking per UTC day, 10,000 characters, 30-day diagnostics. Preserve existing outgoing transport and accountless access. |

## Constitution Check

**Before research — pass.** The repository constitution contains unratified template placeholders only. Apply AGENTS.md review, privacy, type safety and testing rules. Planning changes documentation only.

**After design — pass.** Keep policy in services, persistence in repositories using select, direct type imports, ErrorWithCode outside routers, page-level permission checks and localized UI. Obtain repository approvals for schema, dependency and cross-package work before implementation. Split by layer and integration below into reviews under 500 changed code lines and 10 code files each, subdividing mail families where needed. No constitution exceptions.

## Project Structure

### Documentation (this feature)

- [Phase 0 research](research.md)
- [Phase 1 data model](data-model.md)
- [Mail contract](contracts/mail.md) and [application contract](contracts/application.md)
- [Validation guide](quickstart.md)

### Source code (repository root)

| Integration | Location and responsibility |
| --- | --- |
| Storage | packages/prisma/schema.prisma and migrations/ for additive tables, settings and indexes |
| Domain | New packages/features/booking-replies/ services, repositories, policy, adapters and colocated tests |
| Transport | apps/web/app/api/booking-replies/ hosted routes, local pipe adapter in feature package, packages/features/tasker/tasks/ for ID-only jobs |
| Outbound | packages/emails/email-manager.ts, templates/_base-email.ts and booking workflow/reminder senders |
| Actions | packages/features/bookings/lib/handleCancelBooking.ts, packages/trpc/server/routers/viewer/bookings/confirm.handler.ts and packages/features/booking-audit/ |
| Application | packages/trpc/server/routers/ for viewer, public scoped access and admin procedures. apps/web/modules/bookings/components/BookingDetailsSheet.tsx and views/bookings-single-view.getServerSideProps.ts with the booking page for Conversation and visible count |
| Settings | apps/web/app/(use-page-wrapper)/settings/ for General and admin pages, apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx and packages/i18n/locales/en/common.json |

**Structure decision.** Extend the existing web application and worker infrastructure. Keep transport parsing independent of booking policy.

## Integration sequence

1. Establish storage and effective enablement (instance rollout, configured domain, owner and event switches). Allocate stable routes lazily and register sent mail across all booking families (FR-001, FR-014).
2. Authenticate adapters, persist receipts, normalize and match mail, and deduplicate before any response. Recheck enablement before processing. Schedule retries and retention independently (FR-002–005, FR-015–017).
3. Share projected reads and transactional posting across email and web. Resolve seats through the existing public loader and handleSeatsEventTypeOnBooking. Never authorize from a query email. Reserve quota before fan-out, save excess entries and notify author once (FR-009–013).
4. Extract the decision handler's domain flow for shared use. Pass verified owner ID or resolved seatReferenceUid and derive cancelledBy from verified records. Preserve button validation, reason, charges, refunds, calendar, notices, webhooks and workflows. Fence concurrent button and mail transitions together. Propagate stable effect keys to downstream calls and reconcile uncertain results before retrying (FR-006–008).
5. Add admin diagnostics and aggregate reporting (FR-017–018). Validate with [quickstart](quickstart.md) before widening rollout.

## Measurement and release

For a UTC booking creation cohort report distinct bookings with human replies divided by bookings as a percentage and unique matched human replies per 100 bookings through cutoff. Report successful EMAIL_REPLY cancellations and confirmations over all corresponding successful actions by action time. Count canonical human inbound by address, number, parent or unmatched over all such mail. Separately count physical receipts hourly by actual source, terminal processing failures, accepted relay copies and correlated bounces. Use aggregate labels only and show empty denominators as unavailable.

Start disabled on demo January 25, 2027. Enable four design partners February 22. Gate April 5 configured-instance default on SC-001–005 and transport reconciliation trials. Roll back via instance switch, stop pending relay and command dispatch, retain permitted history and continue handling obsolete addresses safely.
