# Implementation Plan: Booking Attachments

**Feature** `001-booking-attachments` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Feature specification](spec.md)

## Summary

Give each booking its own numbered inventory. Device uploads finish before confirmation, link imports run after commit, and host resources are available as soon as the booking exists. Keep private immutable bytes behind a revocable booking-file record. The same inventory drives the Files card, host counts, mail, calendar descriptions and signed webhooks.

## Technical Context

| Area | Design |
| --- | --- |
| Runtime | Cal.diy Yarn 4.12/Turbo monorepo, TypeScript 5.9, Next.js 16.4 web app, React 18, Node server handlers, tRPC and Zod |
| Persistence | PostgreSQL and Prisma 6.16.1. Private database bytes by default, optional S3-compatible adapter. Additive migration and no backfill. |
| Target | Self-hosted and hosted web booking flows. Preserve the current API v2, platform atoms and routing-form scope. |
| Bounds | 1–5 entries per question per contributor, five resource masters per event type, default 25 MB per file. Handle 40 seats × 5 entries with metadata-only paginated queries and bounded import concurrency. |
| Timing | One 60-second deadline per import, first mail eligible within 90 seconds, staging TTL 24 hours, daily reclamation. Enforce access deadlines on request. |
| Verification | Vitest, PostgreSQL integration fixtures, Playwright, mail capture, signed webhook receiver and byte comparisons. See [quickstart](quickstart.md). |

## Constitution Check

**Before research — pass.** The constitution in `.specify/memory/constitution.md` is an unratified template with no operative principles. Apply the repository's AGENTS.md. This step writes design documents only.

**After design — pass.** The design keeps rules in feature services, authorization at page and operation boundaries, Prisma projections explicit and user-facing labels translated. Plan implementation reviews by layer below, with each PR under 500 changed code lines and ten code files. Obtain the repository-required approvals for schema, multi-package changes, any new dependency and full E2E execution during implementation. Generate Prisma artifacts via tooling. No constitution exception is needed.

## Project Structure

Design artifacts are [research.md](research.md), [data-model.md](data-model.md), [contracts/attachments.md](contracts/attachments.md) and [quickstart.md](quickstart.md), alongside this plan and the specification.

| Repository seam | Implementation responsibility |
| --- | --- |
| packages/prisma/schema.prisma and migrations | Blob references, sequence, stages, file versions, resource masters, retention indexes and durable intents |
| packages/features/bookings/ | Attachment services, authorization, projections, copy/claim transactions and lifecycle hooks |
| packages/features/form-builder/fieldTypes.ts and apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx | Extend typed booking fields and event editor. Add owner-only Resources management. |
| apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx | Stage on selection, display progress/errors, collect links or reuse proofs and disclose shared access before selection |
| apps/web/modules/bookings/components/ and apps/web/components/booking/BookingListItem.tsx | Files card on booking/seat link and host details, paperclip with live count in Bookings |
| apps/web/app/api/ and packages/trpc/server/routers/ | Stream upload/content, protected owner and admin commands, booking-link operations, daily cleanup |
| packages/emails/, packages/features/webhooks/, packages/features/tasker/ | Recipient-specific projections, signed trigger registration, durable import and delivery jobs |
| packages/features/booking-audit/, packages/features/flags/, apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/ | Activity, operator flag and user storage UI. Protect admin page.tsx and server procedures. |
| packages/i18n/locales/en/common.json | Labels, consent disclosure, upload states, safe import messages and validation text |

## Integration sequence

1. **Storage foundation (FR-002, 006, 014).** Land additive tables and blob lifecycle first, then database adapter, guarded byte delivery and optional S3 adapter as independently testable slices. Exercise upload aborts, expiry and concurrent last-reference deletion before enabling writers.
2. **Event configuration and booking (FR-001, 003, 007, 010, 011).** Extend persisted booking fields with backwards-compatible defaults. A disabled or missing question accepts no attendee files. Bind claims to the form attempt. Integrate with the transaction in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and subsequent-seat creation in `handleSeats/create/createNewSeat.ts` under the same bookings library. Cover regular, team and instant-event booker inputs. In RecurringBookingService share the submission snapshot across occurrence creation. Retain existing booking idempotency and suppression of side effects on dry runs.
3. **Import and participant workflows (FR-004–009).** Introduce the bounded worker, then Files card, reuse proof and signed-in Bookings controls. Use the current inventory for counts, including pending and failed items. In group sessions the form must tell attendees that all booking and seat link holders can access and edit shared files before start. Retain the rule snapshot and original contribution across replacements.
4. **Outbound delivery (FR-012, 013).** In RegularBookingService build calendar/conference text after commit and before provider dispatch. On reschedule use the transferred inventory. Extend requested/confirmed mail and the awaiting-payment task in `packages/features/tasker/tasks/sendAwaitingPaymentEmail.ts` behind the same persisted initial-mail gate. Honor existing no-email settings. Extend `packages/features/bookings/lib/getWebhookPayloadForBooking.ts`, registered event types, subscriber selection and delivery schemas. Test signing, retries and event ordering.
5. **Operations and launch (FR-014–017).** Record added/replaced/removed/reused and actor email, including admin deletion, through booking activity. In the user editor paginate only the selected organizer's files. Show logical booking-copy bytes per organizer and distinct retained physical bytes instance-wide, with labels explaining shared storage. Run cleanup independently of feature enrollment. Register Booking Attachments in Admin → Flags, opt in design partners on 9 February 2027 and change the shipped default in v6.4 on 16 March 2027 while preserving explicit operator overrides. On disable stop new submissions and resource setup while preserving reads, removal and expiry for existing files.

## Measurement and release validation

Count distinct active event types with a question or resources divided by event types with bookings during the observation period. Record bookings with files, authorized resource-copy downloads, terminal imports by domain/status and import durations for median reporting. Exclude filenames, source query strings, bearer links and email from metrics. Restrict actor emails to booking activity. At day 60 compare adoption to 20%, Fernwood follow-up rate within one day to <5% (baseline 31%), and daily tagged support volume to at most 30% of 212/90. Use partner and support reporting for follow-ups and ticket counts. Validate SC-004–006 before rollout using the quickstart.
