# Implementation Plan: Assistant Access

**Branch** `001-assistant-access` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Assistant Access](spec.md)

## Summary

Keep the signed-in user as the authenticated identity. Resolve every delegated operation against a live, owner-scoped grant. Share booking transitions across the inbox, existing calendar pages and notification decisions. Commit activity and delivery intents with the domain change. Roll out disabled by default.

## Technical Context

| Area | Choice |
|---|---|
| Language and dependencies | Strict TypeScript 5.9.3, Next.js 16.4.3 App Router, React 18.2, NextAuth, tRPC, Zod, Tailwind, next-i18next |
| Storage | PostgreSQL and Prisma, additive migrations and indexed queries |
| Testing | Vitest, PostgreSQL integration fixtures, focused Playwright flows and captured mail/chat |
| Platform and type | Self-hosted Node web application and scheduled workers in Yarn 4/Turbo |
| Performance | One paginated booking query across 14 principals plus bounded grant lookup, no calendar fan-out. Samples synchronous, live retries within ten minutes, digest due at local 07:00 |
| Scope | Individual web calendars, default ten seats per owner. Exclude teams, shared/round-robin events, new bookings, bulk actions, public delegation API and redesigns |
| Constraints | Immediate withdrawal, private timing only, separate authentication and 2FA, existing instance sender and network policy |

## Constitution Check

**Before research — Pass.** No ratified principles appear in .specify/memory/constitution.md. Apply repository security, review and test rules. Planning writes only feature documents.

**After design — Pass.** Use explicit Prisma selects excluding credential keys, services for policy, typed direct imports, ErrorWithCode mapped to TRPCError at routers, page guards and English translations. No new dependencies. Future schema and cross-package edits require repository approval. Split implementation by layer and capability into reviews below 500 changed code lines and ten code files. Run focused tests, Biome and type checks before pushing. No exceptions required.

## Project Structure

### Documentation (this feature)

Under `specs/001-assistant-access/` this plan accompanies [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md).

### Source Code (repository root)

Proposed additions sit beside existing integration points.

```text
packages/prisma/{schema.prisma,migrations/}
packages/features/{assistants/,flags/,bookings/,booking-audit/,tasker/tasks/}
packages/trpc/server/routers/viewer/{assistants/,admin/,bookings/,availability/,eventTypes/,calendars/}
apps/web/app/(use-page-wrapper)/(main-nav)/assistant/page.tsx
apps/web/app/api/cron/assistantAccess/route.ts
apps/web/modules/{assistants/,settings/,shell/,bookings/,troubleshooter/}
packages/emails/templates/
packages/i18n/locales/en/common.json
apps/web/playwright/
```

**Structure decision** — Keep repositories limited to persistence. Put grant resolution, action policy, attribution and delivery in feature services shared by page loaders, routers and workers. Use the existing shell and editors with scoped data adapters.

## Phase 0 and Phase 1 design

1. **Rollout and relationships (US6, US1, US3)**. Deploy additive tables and disabled flag before readers. Implement admin limits, invitation lifecycle, preferences and termination together with account lock and deletion hooks. Invalidate affected clients on policy changes. Recheck on focus, navigation and every server operation. Disable the flag for rollback, invalidate outstanding actions and suppress queued work while preserving history.
2. **Shared booking services (US2, US3)**. Scope by individual owner and resource at query time. Apply the [transaction rules](data-model.md) to organizer and delegated writes. Integrate history and attendee attribution before exposing actions. Use stable cursor pagination and load only the selected calendar week.
3. **Web contexts (US2, US4)**. Use a tab-specific grant selector propagated in page URLs and typed queries. Partition caches by real user, grant and context. Clear them on exit or loss. Use page.tsx guards on every acting route and a shell banner for presentation. Scope availability, holidays, travelSchedules, ooo, eventTypes and calendars mutations individually. Reject foreign nested IDs and fields outside the allowlist.
4. **Delivery (US5)**. Capture committed request, cancellation and reschedule events from shared booking paths, including organizer changes. Add adapters, digest scheduler and unsigned decisions per [interfaces](contracts/interfaces.md). Verify retry suppression, attribution and reporting before enabling beta.

Use [validation scenarios](quickstart.md) for release evidence. Beta starts 2027-02-15 at Northgate, Halvorsen & Bjerke and Lumen. Review SC-001–005 before the v6.4 target on 2027-03-29.
