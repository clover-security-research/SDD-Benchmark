# Implementation Plan: Booking Replies

**Branch** `001-booking-replies` (Spec Kit identifier, detached checkout) | **Date** 2026-12-24 | **Spec** [Booking Replies](spec.md)

**Input** [specs/001-booking-replies/spec.md](spec.md)

## Summary

Route replies to one booking, persist clean messages and deliver individually projected copies through the existing outbound service. Treat email commands as requests for existing authorized actions. Preserve access to prior messages when replies are disabled.

## Technical Context

- Language and platform — TypeScript 5.9.3, Node.js, Next.js 16.4.3 App Router, React, Yarn 4/Turbo on self-hosted web and worker processes. Python 3 standard library only for the direct mail pipe.
- Dependencies — tRPC, Zod, Prisma, PostgreSQL, Nodemailer, node-html-parser, existing UI and i18n.
- Storage — additive nullable booking token, default-on preferences, inbox, references, conversation, work and effect tables, audit and aggregate counters. See [data model](data-model.md).
- Testing — Vitest unit and PostgreSQL integration tests, captured MIME and controlled browser/inbox trials per [quickstart](quickstart.md).
- Performance and scope — four concurrent sources, durable acceptance before provider deadline and under 10 seconds, 95% complete within 60 seconds, 20-seat trial, 50 messages per booking per UTC day, 10,000 characters per message, 30-day diagnostics.

## Constitution Check

Before research — pass. The constitution contains unratified placeholders only. Apply AGENTS.md and the approved specification. Planning changes only feature documentation.

After design — pass. No new runtime package planned. Obtain repository approvals before schema or cross-package implementation and full E2E runs. Split implementation by layer into reviews under 500 changed code lines and 10 code files each. Use explicit Prisma selects, direct imports, typed service errors and router-only TRPCError. Test authorization on server procedures and page.tsx. No generated edits or credential material. No unresolved design decisions.

## Project Structure

### Documentation

[Research](research.md) records decisions. [Data model](data-model.md), [interfaces](contracts/booking-replies.md) and [validation](quickstart.md) accompany this plan in specs/001-booking-replies/.

### Source code and integration sequence

1. **Persistence and policy (FR-001–004).** Extend packages/prisma/schema.prisma and migrations. Place repositories and services in packages/features/bookings/booking-replies/. Resolve domain, operational flag, owner and event preferences at send, receipt, execution and relay dispatch. Missing owner fails closed. For bookings without an event type apply the host default. Allocate tokens on creation and lazily on legacy send.
2. **Mail (FR-002–006, 014–016).** Add Node routes under apps/web/app/api/booking-replies/, a pipe under scripts/ and a worker under apps/web/scripts/. Decorate final booking payloads in packages/emails/templates/_base-email.ts before capture or transport. Thread booking context through packages/emails/email-manager.ts and audit reminder and direct-send callers separately. Cover every lifecycle template with recipient snapshots. Keep normal notifications independent of relay limits.
3. **Processing (FR-003–014).** Worker suppresses loops, resolves routing and gates, classifies sender, cleans content and applies the [contract](contracts/booking-replies.md). Persist outcome and reserve deliveries transactionally. Use the same service for web posts. Rebuild each card from current access before dispatch.
4. **Actions (FR-007–009).** Extract shared decision orchestration from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts. Reuse packages/features/bookings/lib/handleCancelBooking.ts and its eligibility checks. Coordinate web and reply transitions through the same conditional booking or seat write and operation ledger. Move external effects behind committed operation IDs before enabling commands. Preserve calendar, refund, fee, workflow, webhook and notification behavior. Never construct a session from mail.
5. **Views (FR-010–013, 017).** Add procedures under packages/trpc/server/routers/viewer/bookings/ and reuse booking page access in apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx. Mount shared Conversation in bookings-single-view.tsx and components/BookingDetailsSheet.tsx under that module. Extend my-account/general, modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx and settings/(admin-layout)/admin/booking-replies/page.tsx under the web app's existing settings routes and modules. Translate all copy in packages/i18n/locales/en/common.json.
6. **Operations (FR-017–018).** Publish the contract metrics, expire diagnostics daily and alert on oldest queued age, final failures and uncertain effects. Deploy additive migration, worker and routes before enabling outbound decoration. Demo off Jan 25, four-partner beta Feb 22, seated/payment review Mar 15 and v6.5 Apr 5, 2027 subject to SC-001–005. Default on at GA only with domain. Roll back by flag, retaining ingress for inactive notices, authorized reads and completion of committed normal action effects.

## Complexity Tracking

No constitution exceptions. The worker shares the monorepo and database with the web app.
