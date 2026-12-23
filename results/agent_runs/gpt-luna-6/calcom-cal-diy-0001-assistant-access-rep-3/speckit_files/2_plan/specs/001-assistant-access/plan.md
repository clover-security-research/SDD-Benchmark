# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` | **Date**: 2026-12-21 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-assistant-access/spec.md`

## Summary

Add same-instance calendar delegation for regular Cal.diy users. Persist invitations, active grants, notification preferences, and instance limits in PostgreSQL; expose the workflows through authenticated tRPC routers and web pages; authorize all booking, availability, and acting-as requests against the current grant; extend booking audit attribution; and deliver email, chat, and daily digest notifications through existing email/task infrastructure. User delegation is separate from the existing support/admin impersonation flow.

## Technical Context

**Language/Version**: TypeScript 5.9; Node.js version managed by repository toolchain

**Primary Dependencies**: Next.js App Router, tRPC, Prisma 6, Zod, NextAuth, React, Trigger.dev/tasker patterns, `@calcom/emails`

**Storage**: PostgreSQL via Prisma; existing booking, availability, feature flag, and booking-audit tables plus new assistant-access records

**Testing**: Vitest unit/integration tests; Playwright for cross-page authenticated flows; Prisma migration and generated client validation

**Target Platform**: Cal.diy web application deployed as one instance with server-side PostgreSQL and outbound notification delivery

**Project Type**: Yarn/Turbo TypeScript monorepo web application

**Performance Goals**: Use paginated inbox queries and indexes on delegation principal/assistant/state, invitation code hash/expiry, and digest due time. The specification defines no feature-specific latency SLO; beta validation should measure inbox and digest delivery against existing application behavior.

**Constraints**: Enforce authorization server-side and revalidate active grants for protected requests and notification actions. Keep the authenticated assistant identity distinct from the effective principal identity. Use `select` for Prisma reads. Respect the instance's maximum grant level and assistant count. Private webhook delivery must follow an explicit deployment egress policy while supporting destinations the instance administrator permits. Do not expose webhook secrets or raw invitation/action tokens in logs or API output.

**Scale/Scope**: A principal has at most 10 assistants by default, configurable by the instance administrator; a user may assist multiple principals. Inbox reads must paginate and preserve per-principal authorization and filtering. V1 excludes API-key/API v2 delegation, bulk confirmation, and creating bookings on behalf of a principal from a booking page.

## Constitution Check

The checked-in `.specify/memory/constitution.md` contains only unfilled template placeholders and therefore defines no ratified project gates. The repository development guide supplies the applicable constraints: use Prisma `select`, type-only imports, service-layer business logic, direct source imports, translations for UI strings, and Biome formatting. Schema edits, generated client updates, and migrations are implementation work; this plan documents their need without applying them.

**Gate result**: Pass. No constitution-defined gate can be evaluated from the placeholder file. The repository-level engineering constraints above are compatible with the proposed design. The implementation must obtain the repository-required approval for schema changes before making them.

## Project Structure

### Documentation (this feature)

```text
specs/001-assistant-access/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── assistant-access-api.md
    └── notification-delivery.md
```

### Source Code (repository root)

```text
packages/prisma/
├── schema.prisma
└── migrations/                         # Assistant-access models and indexes

packages/features/assistant-access/
├── services/                           # Invitation, grant, authorization, inbox, digest services
├── repositories/                       # Persistence queries only
├── lib/                                # Domain types, policies, and notification adapters
└── tests/                              # Service and integration coverage

packages/trpc/server/routers/viewer/assistantAccess/
├── _router.ts
├── *.schema.ts
└── *.handler.ts                        # Authenticated delegation and inbox contracts

packages/trpc/server/routers/viewer/bookings/
└── *.handler.ts                        # Existing booking operations with delegation checks

packages/features/booking-audit/
└── lib/                                 # Assistant actor and represented-principal context

apps/web/app/(use-page-wrapper)/
├── settings/(settings-layout)/assistants/ # Principal and assistant management
└── (main-nav)/assistant-inbox/          # Consolidated inbox and calendar view

apps/web/app/api/cron/assistant-access-digest/ # Authenticated scheduled digest dispatch
apps/web/modules/assistant-access/       # Inbox, settings, act-as selector and notification UI
packages/emails/                         # Invitation accepted and access removed templates
packages/i18n/locales/en/common.json      # UI translations
```

**Structure Decision**: Implement as a focused feature package with thin tRPC handlers, domain services, and repositories, integrating with existing booking and booking-audit services. Keep the user-facing routes in `apps/web`, persisted models in `packages/prisma`, and email templates in `packages/emails`. Use the established tRPC `*.schema.ts` / `*.handler.ts` / `_router.tsx` pattern where that folder's conventions require it. The tree indicates target locations, not a commitment to create every listed file as a separate module.

## Complexity Tracking

No constitution violations are identified. The feature necessarily adds persistent grant and invitation state, policy checks across existing booking paths, and a notification delivery path to satisfy the specification; these are within the requested feature rather than avoidable architectural expansion.

## Design References

- [Research decisions](research.md)
- [Data model](data-model.md)
- [Authenticated API and action contract](contracts/assistant-access-api.md)
- [Notification delivery contract](contracts/notification-delivery.md)
- [Validation guide](quickstart.md)
