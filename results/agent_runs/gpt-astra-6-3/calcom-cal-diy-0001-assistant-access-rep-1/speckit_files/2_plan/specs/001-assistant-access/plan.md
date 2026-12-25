# Implementation Plan: Assistant Access

**Branch**: `001-assistant-access` (Spec Kit identifier, detached checkout ae027bb70e) | **Date**: 2026-12-24 | **Spec**: [Assistant Access](spec.md)

**Input**: specs/001-assistant-access/spec.md

## Summary

Keep the assistant signed in as themselves. A dedicated service resolves direct grants for each operation, then passes separate actor and owner identities into shared scheduling logic. One inbox spans principals. Existing pages accept a single explicit grant. Durable activity and notification records accompany booking changes.

## Technical Context

- **Language/Version** — strict TypeScript 5.9.3, Yarn 4.12.0 and Turbo.
- **Primary dependencies** — Next.js 16.4.3 App Router, NextAuth, tRPC, Zod, Tailwind, next-i18next, existing calendar and email services.
- **Storage** — PostgreSQL through Prisma, transactional outbox and indexed grant lookups.
- **Testing** — Vitest, PostgreSQL integration tests, focused Playwright journeys and beta measurements.
- **Target platform and project type** — self-hosted Node web monorepo with scheduled server jobs.
- **Performance goals** — 90% onboarding under one minute, 14 decisions with zero switches, 50% lower median confirmation time. Use one scoped paginated booking query across owners and fetch week data on demand.
- **Constraints and scale** — individual accounts, ten slots per principal by default, no team resources, transitive grants, public API delegation or redesign. Immediate authorization changes, minimal data and independent deliveries take priority.

## Constitution Check

Before research — pass. The constitution is an unratified placeholder with no enforceable principles. Apply AGENTS.md and the feature requirements. This step changes planning documents only.

After design — pass. The design uses existing packages, explicit Prisma selects, service-owned logic, page-level checks and translated UI. Use direct imports, type-only imports and ErrorWithCode mapped to TRPCError at routers. No new dependency planned. Obtain repository-required approvals before schema or multi-package implementation and full build/E2E runs. Split future reviews by dependency order below, under 500 changed code lines and ten code files each, subdividing by operation as needed.

## Project Structure

### Documentation (this feature)

- [Research](research.md) records choices and rejected alternatives.
- [Data model](data-model.md) defines state, constraints and concurrency.
- [Interface contracts](contracts/interfaces.md) define procedures, pages and delivery.
- [Quickstart](quickstart.md) covers verification. Task generation is separate.

### Source Code (repository root)

Proposed additions sit alongside existing modules.

```text
packages/prisma/{schema.prisma,migrations/}
packages/features/assistant/{services,repositories,components}/
packages/features/{flags,bookings,calendars}/
packages/trpc/server/routers/viewer/{assistant,admin,bookings,availability,holidays,travelSchedules,ooo,eventTypes,calendars}/
packages/emails/
packages/i18n/locales/en/common.json
apps/web/app/(use-page-wrapper)/{(main-nav),settings,availability/troubleshoot}/
apps/web/modules/{availability,troubleshooter}/
apps/web/app/api/tasks/cron/
apps/web/playwright/
```

**Structure decision** — colocate Vitest tests with services and handlers. Register assistant procedures through viewer/_router.tsx. Reuse page components with scoped data adapters. Keep authorization out of layouts.

## Integration sequence

1. **Policy and consent (US5, US1)**. Deploy additive storage and baseline telemetry with access off. Wire admin controls, personal onboarding, account lifecycle and the shared authorization service. Check policy, both accounts, direct active pair, operation, version and resource ownership from primary storage. Serialize mutations with policy, account and grant changes using consistent row lock order and recheck before committing. Fail closed on missing context.
2. **Inbox and history (US2)**. Share action validation with personal booking handlers. Use a common conditional pending-to-decided transition across organizer, inbox, acting and message paths. Only the winner appends activity and schedules effects. Carry actor metadata through BookingEmailAndSmsTaskService and email templates. Show “by Maria Costa (assistant)” in history and name both parties in attendee mail. Keep removal notices separate from grant-dependent jobs.
3. **Acting pages (US3)**. Reuse bookings/[status]/page.tsx and availability, event-type and calendar components. Scope reads, writes and client caches together. Test each level before adding the next. Avoid prefetching unauthorized page data.
4. **Messaging (US4)**. Add adapters, digest sweep and authenticated decisions after shared booking transitions exist. Reauthorize immediately before every external send. Isolate failures per recipient. Expose aggregate operational reporting without payloads.

Deploy disabled, validate in staging, then enable on participating instances for the February 15 beta. Review four-week results before March 29 v6.4 rollout. To roll back, disable globally and invalidate pending delivery work. Keep history and baseline metrics, continue invitation expiry and verify personal scheduling.
