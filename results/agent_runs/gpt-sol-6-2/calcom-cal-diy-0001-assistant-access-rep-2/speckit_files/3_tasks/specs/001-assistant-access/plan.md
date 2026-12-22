# Implementation Plan — Assistant Access

**Feature branch** — `001-assistant-access` (Spec Kit identifier, checkout at detached HEAD)  
**Date** — 2026-12-08  
**Specification** — [Assistant Access](spec.md)

## Summary

Implement same-instance scheduling delegation with invitation redemption, per-request authorization and least-privilege acting-as. Reuse existing booking operations, calendar visualization, email and audit infrastructure. Add the Assistant Inbox and per-grant chat delivery with narrowly scoped signed-out request actions.

## Technical Context

| Area | Approach |
|---|---|
| Language and tooling | Repository TypeScript and Node.js runtime, Yarn 4.12 and Turbo |
| Frameworks | Next.js App Router, React, NextAuth, tRPC and Zod |
| Storage | PostgreSQL through Prisma, existing Tasker and instance encryption configuration |
| Testing | Vitest for policy and service tests, PostgreSQL integration for transactional guarantees, targeted Playwright and manual channel verification |
| Platform | Self-hosted Cal.diy web app and its existing background worker |
| Performance | Page inbox results across 14 principals using indexed queries and stable cursors. Deliver chat asynchronously within the retry window and query activity by principal and timestamp. |
| Scope | Personal web bookings, schedules, event types and conflict calendar selection. Instance admin policy, per-grant preferences, chat actions and reporting. See spec assumptions for exclusions. |

## Constitution Check

**Before research** — The constitution file contains unfilled template fields. Apply the engineering rules in `AGENTS.md`. Schema and multi-package implementation require the repository's implementation-stage approval. This planning step makes documentation changes only.

**After design** — Pass for planning. Use Prisma selects, service-owned business rules, page-level permission guards, server mutation authorization, direct imports and translated UI strings. Use focused review slices for schema, authorization and booking integration, UI, and notifications. Keep implementation PRs within repository size limits and run Biome, type checks and relevant tests before pushing. No new dependency is assumed.

## Project Structure

| Repository path | Planned responsibility |
|---|---|
| `apps/web/app/`, `apps/web/modules/` | Settings, join flow, inbox, page guards, switcher and banner, admin policy and signed-out action page |
| `packages/features/assistant-access/` | Delegation policy, invitations, resource scoping, inbox projection, preferences and dispatch orchestration |
| `packages/trpc/server/routers/viewer/` | Authenticated procedures and integration with existing personal scheduling operations |
| `packages/features/bookings/`, `packages/features/booking-audit/` | Shared transitions, event production, historical attribution and actor rendering |
| `packages/features/tasker/`, `packages/emails/` | Dispatch and digest processing, existing email sender and presentation |
| `packages/prisma/`, `packages/i18n/locales/en/common.json` | Models and migration, UI translations |

## Design sequence

1. Establish policy, lifecycle persistence and capability resolution. Serialize redemption and policy/cap changes appropriately. Introduce invitation and account settings flows with owner-only administration.
2. Apply an explicit capability allowlist to page access and each delegated read or mutation. Derive actor from authentication, enforce resource ownership, and validate scope at the point of use. Reject unsupported operations from an acting-as context. Keep resource identifiers, caches and pagination scoped to the selected principal or approved inbox grants.
3. Reuse booking action forms and validators in the inbox. Enable existing allowed pages behind acting-as guards. Project busy blocks server-side. Add durable history attribution and 90-day activity filtering.
4. Dispatch committed events through Tasker, check grant and policy before every send, and limit signed-out actions to their bound request. Instrument grant activations, redemption method, inbox action volume, request confirmation source and request-to-confirmation latency. Record operational lifecycle and delivery outcomes without payloads or secrets.
5. Validate policy, concurrency, UI, notifications and attribution using the quickstart. Compare beta confirmation metrics against the pre-beta baseline separately from local verification.

## Design artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Interface contracts](contracts/assistant-access.md)
- [Validation quickstart](quickstart.md)
