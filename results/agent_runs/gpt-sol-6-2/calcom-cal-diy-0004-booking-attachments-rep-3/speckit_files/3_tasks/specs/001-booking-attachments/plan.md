# Implementation Plan for Booking Attachments

**Spec Kit feature** `001-booking-attachments` · **Checkout** detached at `ae027bb70e` · **Date** 2026-12-09 · [Specification](spec.md)

## Summary

Add an Attachments booking question, owner-managed event resources, and a Files card on attendee and host booking details. Stage uploads as soon as files are selected. At booking creation, claim uploads and snapshot resources for each occurrence. Import share links asynchronously. Use a shared attachment service for authorization, lifecycle changes, delivery projections, and storage cleanup.

## Technical Context

| Area | Design |
| --- | --- |
| Language and runtime | TypeScript 5.9.3 on the repository's Node.js runtime |
| Frameworks | Next.js 16.4.3, React 18.2, Zod, tRPC, NextAuth, Prisma 6.16.2, Yarn 4 and Turbo |
| Storage | PostgreSQL lifecycle records, transactional queue records, and built-in byte storage. Optional private S3-compatible byte storage behind the same adapter. |
| Testing | Vitest for policy and service behavior, database integration tests for transactions, targeted web Playwright acceptance |
| Target | Cal.diy web app and existing booking workers on self-hosted and hosted deployments |
| Performance | Stream bounded payloads, batch file summaries and counts, and support 40 seats × 5 submissions plus 5 resources. Each import has a 60-second deadline. Initial email waits at most 90 seconds for imports. |
| Constraints | Default 25 MB per file, 24-hour staging, 90-day active booking retention from end, 30-day cancelled or rejected retention from status change. Private bytes and recipient-scoped access. |
| Scope | Web booking and management flows, delivery, storage operations, and reporting for FR-001–015. Existing booking records begin with an empty attachment set. |

## Constitution Check

**Before research.** The constitution is an unfilled template and defines no ratified gates. Apply the repository's actual AGENTS.md conventions to design and review. Plan the schema and cross-package boundaries here. Apply the repository approval rules when making source or schema changes in implementation.

**After design.** The design uses existing package boundaries and tooling, Prisma `select`, business logic in services, typed schemas, direct imports, and localized UI strings in `packages/i18n/locales/en/common.json`. Authorization lives in page entry points, API handlers and services. Security and correctness gates cover seat isolation, transport authorization, immutable snapshots, transaction races, cleanup and retry behavior. Review implementation as dependency-ordered slices within repository PR limits. No constitution exceptions are needed.

## Project Structure

```text
specs/001-booking-attachments/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── booking-attachments.md
└── quickstart.md

apps/web/                          # Web screens and streaming route handlers
packages/features/bookings/        # Booking lifecycle, access, attachment services and worker integration
apps/web/modules/bookings/         # Host booking list and details
packages/features/bookings/lib/    # Booking creation, rescheduling and email dispatch
packages/features/eventtypes/      # Question schema and event resource management
packages/features/webhooks/        # Subscription scope, projections and signed delivery
packages/prisma/                   # Additive schema and migration
packages/trpc/server/routers/      # Typed metadata commands with authenticated entry points
packages/emails/                   # Recipient-specific file lists
packages/i18n/locales/en/common.json
```

Keep attachment business rules in a booking feature module. Reuse event-type configuration, worker dispatch, and authenticated surfaces. Keep byte streams out of JSON/tRPC payloads and general booking projections. See [research](research.md), [data model](data-model.md), [contracts](contracts/booking-attachments.md), and [quickstart](quickstart.md).

## Existing Integration Points

| Surface | Repository entry point |
| --- | --- |
| Public booking question | `packages/features/eventtypes/lib/bookingFieldsManager.ts` and `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx` |
| Booking persistence | `packages/features/bookings/lib/handleNewBooking/createBooking.ts`, `packages/features/bookings/lib/handleSeats/create/createNewSeat.ts`, and `packages/features/bookings/lib/service/RecurringBookingService.ts` |
| Seat reschedule | `packages/features/bookings/lib/handleSeats/reschedule/` for seat moves and merges |
| Attendee file view | `apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx` and the booking single-view loader |
| Communications | `packages/features/bookings/lib/BookingEmailSmsHandler.ts`, `packages/features/bookings/lib/EventManager.ts`, and `packages/features/webhooks/lib/service/BookingWebhookService.ts` |
| Admin storage | `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx` and `packages/trpc/server/routers/viewer/admin/_router.ts` |
| Audit and rollout | `packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts` and `packages/features/flags/config.ts` |

## Implementation Sequence

1. **Storage and policy foundation.** Add the disabled-by-default beta flag, configured byte cap, storage adapter, additive tables, transaction helpers, and participant policy. Enforce per-attempt staging ownership and private delivery from an isolated origin.
2. **Configuration and booking creation.** Extend booking field schemas and renderer, add Resources under event-type management, and integrate attachment finalization at persistence for regular and seated bookings. Apply the same rules per recurring occurrence. Snapshot at first creation for paid and pending bookings. Leave normal question answers and booking responses compatible.
3. **Booking management.** Add role-filtered counts and Files cards. Serialize attendee mutations with per-scope limits, preserve the F-number on successful replacement, and use verified one-time identity grants for cross-booking reuse.
4. **Imports and communication.** Schedule post-commit imports and bounded email release. Project scoped ready files into initial and reschedule mail, shared calendar/conference metadata, and explicitly authorized signed webhooks with a dedicated change event.
5. **Operations and rollout.** Add cron cleanup, accounting, admin cleanup controls, audit and telemetry. Validate both storage backends and release acceptance. Enable beta for designated operators on 9 February 2027. Ship v6.4 default-on on 16 March 2027 with explicit disable taking precedence. Disabling stops feature entry points and new writes while cleanup continues.

## Complexity Tracking

No constitution violations identified.
