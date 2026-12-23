# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-booking-replies/spec.md`

## Summary

Add booking-scoped email reply addresses and a shared Conversation to booking records. Normalize provider inbound messages into a booking reply service that resolves the booking, classifies the sender, parses commands or ordinary text, enforces recipient and visibility rules, persists the result, and dispatches relays. Reuse existing booking action flows and add explicit email-reply attribution. Expose account/event-type controls, a protected operator status view, and Conversation access on the existing host and participant booking surfaces.

## Technical Context

**Language/Version**: TypeScript, strict mode; repository Node.js/Yarn toolchain

**Primary Dependencies**: Next.js (App Router webhook and admin route; existing booking page surfaces), tRPC, Prisma, React, existing Cal.com email manager and tasking/notification services; no new package is assumed

**Storage**: PostgreSQL through Prisma; add models for booking reply addresses, conversation messages, and metadata-only inbound processing records; add default-enabled host and event-type preferences

**Testing**: Vitest unit/integration tests following `packages/features` and `packages/trpc` conventions; existing repository type-check and Biome commands

**Target Platform**: Cal.diy self-hosted and hosted web application, server-side Node.js runtime, supported inbound email providers

**Project Type**: TypeScript web monorepo with shared feature packages, Next.js app, and tRPC API

**Performance Goals**: Persist accepted messages and enqueue/send relays within one minute; cap relayed messages at 50 per booking per day; bound inbound processing to provider request and message-size limits

**Constraints**: No body content in retained inbound troubleshooting records; retain those records for 30 days; do not trust sender authentication as participant identity or reject solely on SPF/DKIM/DMARC results; verify provider webhook credentials/signatures; preserve existing booking access and visibility rules; use Prisma `select` projections; avoid logging message bodies or reply tokens

**Scale/Scope**: One conversation per booking/time slot, including all seat attendees on that slot; one stable reply address per booking; recent inbound status view limited to 50 rows

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains template placeholders and no ratified principles or gates. The repository's supplied Cal.diy Development Guide is therefore used for this plan: TypeScript type safety, Prisma `select`, service-owned business logic, direct imports, translations for UI text, and established Biome/Vitest conventions.

| Gate | Result | Evidence / action |
|---|---|---|
| Preserve domain boundaries | PASS | Provider routes only authenticate/normalize requests; booking reply services own processing and policy. |
| Data access and security | PASS | Explicit projections, opaque token hashes, provider signature checks, existing booking access checks, and metadata-only troubleshooting records are specified. |
| Reuse booking workflows | PASS | Cancellation and confirmation/decline use shared domain behavior rather than duplicating effects. |
| Scope and dependencies | PASS WITH IMPLEMENTATION NOTE | Prisma schema/migration and several package surfaces are necessary for the specified feature. The plan adds no dependency; schema changes are documented for the separate implementation step and no schema is changed here. |

## Project Structure

### Documentation (this feature)

```text
specs/001-booking-replies/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── booking-replies.md
└── tasks.md              # Phase 2 output; not created by this plan
```

### Source Code (repository root)

```text
apps/web/
├── app/api/webhooks/booking-replies/[provider]/route.ts  # provider adapter boundary
├── app/(use-page-wrapper)/settings/(admin-layout)/admin/booking-replies/ # operator status view
└── modules/bookings/components/                         # Conversation presentation

packages/features/booking-replies/
├── services/                                             # routing, parsing, authorization, persistence
├── repositories/                                         # Prisma select-based persistence
├── inbound/                                              # provider normalizers and verification
└── lib/                                                  # token, MIME/text and command utilities

packages/features/bookings/                               # shared booking action service integration
packages/features/booking-audit/                          # actor/source attribution extension
packages/trpc/server/routers/viewer/bookings/             # host/participant Conversation endpoints
packages/prisma/schema.prisma                             # reply, message and inbound status models
apps/web/modules/event-types/                             # event-type preference form
apps/web/modules/settings/                                # account preference form
packages/i18n/locales/en/common.json                      # UI strings
```

**Structure Decision**: Follow the existing feature-package/domain-service pattern. Keep provider-specific parsing at the Next.js route edge, normalized booking reply policy and orchestration under `packages/features/booking-replies`, booking lifecycle effects in existing booking services, authenticated host operations in tRPC, and participant view integration on the existing booking page. Admin configuration/status uses the existing protected settings admin route group. The schema and migration belong to `packages/prisma`.

## Phase 0: Research

Completed decisions and repository findings are recorded in [research.md](research.md). No unresolved clarification remains: the repository has no inbound provider implementation, so provider adapters normalize Postmark, Mailgun, SendGrid, and operator-managed server input into one internal envelope.

## Phase 1: Design

- Persistence and validation details: [data-model.md](data-model.md)
- Webhook and application interfaces: [contracts/booking-replies.md](contracts/booking-replies.md)
- Validation flow: [quickstart.md](quickstart.md)

The post-design gate remains PASS: the design keeps provider verification separate from sender identity, persists no inbound body in troubleshooting records, uses existing access policies for Conversation reads/writes, and routes state changes through shared booking actions. The implementation will require Prisma schema and migration work; the actual migration is outside this planning step.

## Complexity Tracking

No constitution violations require an exception. The database additions and feature package are directly required by the conversation, stable-address, retention, and preference requirements.
