# Implementation Plan — Assistant Access

**Feature branch** — `001-assistant-access` (Spec Kit identifier, detached checkout)  
**Date** — 2026-12-08  
**Spec** — [Assistant Access](spec.md)

## Summary

Add rollout-controlled delegation between individual accounts, a cross-principal inbox and scoped reuse of existing calendar pages. Authorize requests with current grant state, retain booking ownership and attribute actions to the authenticated assistant or delegated chat source. Deliver invitation, chat and digest notifications through existing mail and worker infrastructure.

## Technical Context

- **Language and dependencies** — Strict TypeScript 5.9, React, Next.js 16 App Router, NextAuth, tRPC and Zod, Prisma and PostgreSQL, next-i18next, Yarn 4 and Turbo.
- **Target** — Node.js 22 self-hosted Cal.diy web app and background tasks. Use existing dependencies.
- **Testing** — Vitest policy and projection tests, PostgreSQL integration tests for concurrent transitions, and targeted browser scenarios.
- **Performance** — Paginate inbox and history with stable ordering. Filter authorized principals and time windows in the database. Batch metadata reads. Deliver chat asynchronously except for explicit sample sends.
- **Constraints** — Disabled by default, 14-day invites, 24-hour decision links, up to three chat attempts in ten minutes, 07:00 local digest and 90 days of activity history.
- **Scope** — Default 10 assistants per principal and validation against an inbox covering 14 principals. Personal ownership only. API-key delegation, team and organization scheduling, shared event types and new booking creation are outside V1.

## Constitution Check

The constitution file is an unfilled template. Before research, the design was evaluated against the operative repository guide. Use Prisma selects, typed direct imports, repository/service separation, page-level permission checks, translated UI strings and small reviewable changes. Planning requires no source, schema or dependency changes.

After design, these gates still pass. Proposed schema work and coordinated multi-package changes are future implementation work subject to repository approval boundaries. Keep authorization in services and page entry points and reuse shared booking validation. Verify changed code with Biome, targeted tests and `yarn type-check:ci --force` during implementation.

## Project Structure

- `apps/web/app/` for page guards, admin and assistant surfaces, join and decision landing routes.
- `packages/features/assistant-access/` (new) for policy, delegation lifecycle, data projections, orchestration and tests.
- `packages/trpc/server/routers/` for authenticated UI contracts and scoped integration with existing routers.
- `packages/features/bookings/`, `packages/features/booking-audit/` and `packages/features/troubleshooter/` for shared booking actions, attribution and availability reuse.
- `packages/features/tasker/` and `packages/emails/` for delivery workers and existing email styling.
- `packages/prisma/schema.prisma` and `packages/prisma/migrations/` for typed persistence and database constraints.
- `packages/i18n/locales/en/common.json` for interface copy.
- `specs/001-assistant-access/` for [research](research.md), [data model](data-model.md), [contracts](contracts/assistant-access.md) and [validation](quickstart.md).

## Design and Integration Sequence

1. **Policy and lifecycle (FR-001–005)** — Add disabled instance policy and admin settings, invite/grant persistence and transactional lifecycle. Use current account status and minimum of stored level and rollout ceiling. Invalidate work on lifecycle changes. Preserve stable audit identifiers where account deletion requires nullable user references.
2. **Scheduling surfaces (FR-006–009)** — Add a single action-to-level map. Reuse booking forms and domain validation in the inbox. Each server operation rechecks scope and ownership, including related records and resource IDs. Only supported individual-owned resources can be reached. Acting-as context is explicit on supported calls, and omitted context operates on the assistant's own data. Page gates, sidebar and banner consume the same policy. Project only busy intervals at the calendar boundary.
3. **Communication (FR-010–013)** — Save per-grant preferences with encrypted credentials, centrally approved destinations and provider-specific payload adapters. Queue delivery after booking commit. Recheck current grant, preferences, feature state and destination approval before each attempt. Generate decision authorizations per delivery and validate current booking state on submit. Deliver lifecycle emails with the instance sender and share the same payload projection between chat and email digest.
4. **History and rollout (FR-014–015)** — Add delegate actor and source metadata to booking audit and applicable attendee email templates. Query recent history by principal independent of current grant state. Record operational lifecycle and delivery timing without attendee data or credentials in telemetry. Track weekly grants created, acceptance channel, daily inbox actions per assistant, chat-confirmed share of confirmations and time-to-confirm cohort medians. Use each beta partner's four complete weeks before and after rollout.

Review boundaries follow persistence, lifecycle, scheduling surfaces, communications and attribution. Existing non-delegated entry points keep their current authorization path. See the validation guide for behavior and rollout checks.
