# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

Add a shared, per-booking conversation to booking emails and booking pages, with inbound email replies and exact `CANCEL`, `CONFIRM`, and `DECLINE` commands. Use a provider-neutral inbound adapter that is independent from the configured outgoing email transport. Persist conversation messages and routing/idempotency metadata in PostgreSQL, reuse existing booking lifecycle services for commands, and expose the conversation through the existing host booking details and attendee booking page with their current access and visibility rules.

## Technical Context

**Language/Version**: TypeScript, current repository Node.js runtime (Node 20+ for supported deployment targets)

**Primary Dependencies**: Next.js App Router, tRPC, Prisma, PostgreSQL, Nodemailer outbound stack, `postal-mime` for RFC822/MIME parsing with bounded parser options; React and existing Cal.diy UI/i18n components

**Storage**: PostgreSQL via Prisma; environment configuration for inbound domain/method/secret, separate from `EMAIL_SERVER` and `EMAIL_FROM`

**Testing**: Existing Vitest unit/integration suites, targeted Playwright flows for host/attendee pages, repository type-check and Biome commands

**Target Platform**: Cal.diy web application and its PostgreSQL database, including self-hosted and hosted deployments

**Project Type**: Yarn/Turbo TypeScript monorepo web application

**Performance Goals**: Associate at least 98% of valid replies; persist and relay 95% of valid ordinary replies within two minutes under normal service operation; cap outbound relays at 50 per conversation per UTC day

**Constraints**: Inbound processing must not change outgoing email configuration; never store attachments or bodies in operational logs; preserve message text only in the conversation; authenticate inbound delivery; prevent duplicate actions/delivery; enforce existing booking and attendee privacy; do not expose credential secrets; bound untrusted MIME parsing; retain operational inbound records for 30 days

**Scale/Scope**: One conversation per booking (including all seats for that booking time slot); one stable random reply address per conversation; host and attendee booking views, instance admin setup/status view, inbound provider/self-host relay endpoint, booking email templates, lifecycle command handling, and retention cleanup

## Constitution Check

The checked-in `.specify/memory/constitution.md` is an unfilled template and contains no ratified principles or gates. The repository `AGENTS.md` supplies the applicable engineering constraints: TypeScript type safety, Prisma `select`, service-layer business logic, direct imports, translated UI strings, conventional validation, and focused changes. This plan follows those constraints.

**Gate result**: PASS. The proposed database migration and new inbound endpoint are required by the feature's persistence and delivery requirements. They remain within the existing web application and feature package boundaries. No unresolved specification questions remain; the selected defaults and their rationale are in [research.md](research.md).

**Post-design gate result**: PASS. The design uses the existing Prisma/PostgreSQL, booking service, email, UI, and i18n layers. The added conversation, idempotency, and diagnostics records have separate purposes and explicit retention/privacy behavior. No extra project or independently deployed service is required.

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── inbound-email.md
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma                         # Conversation, relay/outbox, inbound receipt/log, settings, and email audit actor/source
└── migrations/<timestamp>_booking_replies/ # Schema migration

packages/features/booking-replies/
├── repositories/                         # Prisma persistence and bounded selects
├── services/                             # Routing, authorization, parsing, command, relay, retention
└── lib/                                  # Domain types and pure parsing/recipient helpers

packages/features/bookings/lib/
├── handleCancelBooking.ts                # Existing cancellation lifecycle entry point
└── handleConfirmation.ts                  # Existing confirmation side effects, used by extracted action service

packages/trpc/server/routers/viewer/bookings/
└── bookingReplies.*                       # Authenticated host read/send endpoints and access checks

apps/web/app/api/email/booking-replies/v1/
└── route.ts                               # Authenticated inbound HTTP boundary

apps/web/modules/booking-replies/
└── components/                            # Shared conversation view and host composer

apps/web/modules/bookings/components/      # Host booking detail sheet integration
apps/web/modules/bookings/views/           # Public attendee booking page integration
apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/
└── page.tsx                               # Admin-only setup guidance and recent statuses

packages/emails/
├── templates/booking-reply-email.tsx      # Relayed message email
└── email-manager.ts                       # Shared Reply-To and subject behavior

packages/i18n/locales/en/common.json        # New UI strings
packages/features/tasker/tasks/             # Scheduled 30-day diagnostics cleanup
```

**Structure Decision**: Implement as a feature slice in `packages/features/booking-replies`, with Next.js route/UI adapters, tRPC host procedures, Prisma persistence, and integration into the established booking and email services. Do not place email command business logic in a route or router. Store one conversation against the canonical `Booking` row; the existing seat records and attendee relationships define its participants.

## Complexity Tracking

No Constitution Check violations require justification.
