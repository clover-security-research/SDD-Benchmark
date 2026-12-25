# Implementation Plan: Assistant Access

**Branch** `001-assistant-access` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Assistant Access](spec.md)

**Input** [Approved feature requirements](spec.md)

## Summary

Add individual calendar delegation behind a global switch. Keep NextAuth identity intact. A shared authorization service resolves a grant into an actor, owner and permitted operation. Use it for the combined inbox, existing screens, notification links and delivery. Persist attribution and pending effects alongside booking changes.

## Technical Context

- **Language/Version** — Strict TypeScript 5.9.3, Yarn 4.12, Turbo.
- **Primary dependencies** — Next.js 16.4.3 App Router, React, NextAuth, tRPC, Zod, Prisma, existing mail, tasker and localization infrastructure.
- **Storage** — PostgreSQL with additive migrations, unique constraints and transactional outbox.
- **Testing** — Vitest unit and PostgreSQL integration tests, targeted Playwright flows and local mail/chat captures.
- **Target platform / project type** — Self-hosted Node web application and scheduled workers.
- **Performance goals** — One cursor-paged inbox query across 14 principals without per-owner fetches. Resolve 14 requests without switching. Schedule digest work every minute and bound retries to ten minutes.
- **Constraints** — Live authorization, private conflicts, no password or 2FA changes. No team, organization, shared or round-robin management, delegated booking creation, bulk actions or public delegation API.
- **Scale/scope** — Default ten assistants per owner, independent of owners per assistant. Include all personally owned bookings without event-type exclusions.

## Constitution Check

**Before research — Pass.** .specify/memory/constitution.md contains only unratified placeholders. No additional gates apply. Planning changes only feature documents.

**After design — Pass.** Follow AGENTS.md with narrow Prisma select projections, direct type imports, service-owned rules, ErrorWithCode mapped to TRPCError at routers, page.tsx guards and translated strings. No dependency or generated-file edits planned. Obtain repository approvals for schema and cross-package implementation before those changes. Split implementation by dependency below into reviews under 500 changed code lines and 10 code files each, subdividing by operation where needed.

## Project Structure

### Documentation (this feature)

- [Phase 0 research](research.md)
- [Phase 1 data model](data-model.md), [interfaces](contracts/assistant-access.md) and [validation](quickstart.md)

### Source Code (repository root)

```text
packages/prisma/{schema.prisma,migrations/}
packages/features/{flags,assistant-access,booking-audit,tasker}/
packages/trpc/server/routers/viewer/{_router.tsx,admin/,assistantAccess/,bookings/}
apps/web/app/(use-page-wrapper)/{(main-nav)/assistant/,settings/,availability/troubleshoot/}
apps/web/app/api/cron/assistant-access/
apps/web/modules/{shell/user-dropdown,feature-flags,troubleshooter,assistant-access}/
packages/emails/
packages/i18n/locales/en/common.json
apps/web/playwright/
```

**Structure decision** — Introduce assistant-access services, repositories and tests alongside existing features. Register a dedicated viewer router. Adapt existing page components through scoped data hooks. Keep ordinary account procedures self-only.

## Integration order and release gates

1. **Governance and lifecycle (US6, US1, US3)** — Deploy additive tables and flag first. Wire admin controls, account termination, invitation exchange, settings and lifecycle mail. Check policy, both accounts and grant in the same transaction as writes. Test concurrent redemptions before exposing join.
2. **Decisions and inbox (US2, US3)** — Establish shared booking transitions, actor history and outbox first. Join Booking.userId to current grants before filtering and pagination. Index by owner/status/start/id and verify query plans at pilot scale. Add interval projection to the Troubleshooter and inline actions.
3. **Acting (US4)** — Extend UserDropdown and shell with grant selection and banner. Pass explicit scope to each allowed page and nested query. Partition query keys by viewer, grant and mode. Cancel outstanding requests and purge scoped data on switch, denial or invalidation. Broadcast policy/grant changes to open clients via authenticated invalidation stream, revalidate on focus and reconnect. Never retarget pending forms.
4. **Delivery (US5)** — Connect canonical booking events across all origins to preferences, formatters, restricted transport, decision exchange and digest worker. Keep rollout disabled until all permission, privacy and concurrency scenarios pass.
5. **Measurement (FR-016)** — Instrument request creation and first confirmation for all origins ahead of beta. Report UTC weekly grant activations and acceptance method fractions, daily successful inbox operations by assistant, chat confirmations divided by all confirmations, and median confirmation minus request time for confirmed requests. Compare identical pilot owners across four complete weeks before and after enablement, reporting counts and missing timestamps. Use historic audit timestamps only where verified. Flag incomplete baselines. Record attempt outcomes, status and elapsed milliseconds, lifecycle and switch events with internal IDs only. Exclude secrets, URLs, addresses, bodies and answers from telemetry and tracing.

Target 2027-02-15 beta for Northgate, Halvorsen & Bjerke and Lumen, then v6.4 on 2027-03-29 subject to [pilot checks](quickstart.md). Disable globally for rollback, invalidate clients and suppress outstanding work. Retain history and schema.

## Complexity Tracking

No constitutional exceptions.
