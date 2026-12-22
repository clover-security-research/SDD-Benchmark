# Implementation Plan — Account Move

**Feature branch** — `001-account-move` (Spec Kit context, detached Git checkout)  
**Date** — 2026-12-09  
**Spec** — [Account Move](spec.md)

## Summary

Add an asynchronous export and shared preview/import pipeline to the Cal.diy web app. It handles signed-in moves, signup from a bundle, administrator batches and Cal.com conversions. Preserve owned booking UIDs and external calendar references through same-domain cutover. Keep the source intact and suppress attendee, calendar and webhook side effects throughout import.

## Technical Context

| Area | Implementation context |
|---|---|
| Language and runtime | TypeScript 5.9, Node.js server runtime, Yarn 4 and Turbo |
| Application | Next.js App Router, React, NextAuth, tRPC, Zod and next-i18next |
| Persistence | Prisma/PostgreSQL for move lifecycle, mapping and private chunked storage. Reuse local asset serving patterns for copied images |
| Background execution | Existing database Tasker and authenticated task cron. Bounded workers, durable job state, and resumable progress |
| Testing | Vitest unit and integration suites, targeted Playwright scenarios, Biome and CI type check |
| Performance | At least half of beta exports under one minute, 90% of supported beta self-service moves under ten minutes, and all 31 batch items receive outcomes |
| Constraints | Default 200 MB, streaming and bounded decompression, 60 seconds per outbound request, at most five redirects, seven-day exports, 30-day retained input |
| Scope | Web settings, self-hosted signup, instance admin, hosted Cal.com and approved self-hosted conversion. Release defaults off for beta on 2027-02-22 and on for v6.5 GA on 2027-04-05 |

## Constitution Check

**Before research** — The repository constitution is an unfilled template. Apply the concrete engineering rules in the supplied AGENTS.md. Design within current packages, preserve permission checks at the page and server boundaries, scope Prisma selects, use established error classes, and translate UI strings.

**After design** — The design keeps services responsible for business policy, repositories responsible for persistence, and tRPC and routes responsible for access and input validation. It requires implementation-stage approval for the Prisma schema, direct archive dependency and cross-package changes under AGENTS.md. Durable state is needed for crash recovery, expirations and repeat mappings. Split implementation reviews by persistence/worker, signed-in move, signup/admin, and converter/rollout as needed to meet PR size limits. No unresolved constitution gate applies to the documentation step.

## Project Structure

| Repository path | Responsibility |
|---|---|
| `apps/web/app/(use-page-wrapper)/settings/`, `apps/web/modules/settings/` | Move account settings, admin batch/report pages, navigation and authorization |
| `apps/web/app/(use-page-wrapper)/signup/`, `apps/web/modules/signup-view.tsx`, `apps/web/app/api/auth/signup/` | New signup intake using existing account policy and verification |
| `apps/web/app/api/`, `packages/trpc/server/routers/viewer/` | Streaming upload/download route handlers and authenticated metadata/control operations |
| `packages/features/account-move/` (new) | Bundle schemas and codec, export/import services, storage and repository boundary, provider adapters, reports |
| `packages/features/tasker/`, `apps/web/app/api/tasks/cron/` | Task registration, dispatch and expiry processing |
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Move records, chunks, uniqueness and flag seed |
| `packages/features/flags/config.ts`, `packages/i18n/locales/en/common.json` | Rollout and UI copy |
| `apps/web/playwright/` | Targeted two-instance and signup/admin validation |

## Implementation Design

1. Create the export lifecycle and archive codec. Use ownership-filtered paginated reads and a consistent snapshot boundary for database sections. Publish only a complete blob. Replace the active entitlement atomically at export creation, reject stale workers before publication, and enqueue ready mail once publication succeeds.
2. Stage and validate upload, pull or conversion using bounded private storage. Parse sections and references before preview. Bind confirmation to staged input, target and planned decisions. Validate routes, flags and authorization on both preview and confirmation.
3. Execute profile → schedules → event types → apps → bookings → images → disabled webhooks. Apply owner-guarded writes and advance checkpoints with successful transactions. An interrupted step rolls back its current unit, leaves previously checkpointed units consistent and can resume after redelivery. Stop dependent work on a failed step and show safe warnings for intentionally skipped records. Avoid importing job schedules or triggering production booking creation flows.
4. Use signup and administrator adapters to provision eligible users. Keep unverified signup inactive and block its worker until destination verification completes. Atomically bind created users to import items so duplicate email races and retries cannot take over an existing account. Queue admin password setup per successful account creation and preserve lock state on setup.
5. Normalize Cal.com data into the shared stage and disclose provider gaps and reconnects. Add expiry reconciliation, rollout controls and privacy-safe telemetry. Exercise cross-account isolation, failure recovery and real old-link paths before beta.

## Design Artifacts

- [Research and decisions](research.md)
- [Data model](data-model.md)
- [Archive and web contracts](contracts/account-move.md)
- [Validation quickstart](quickstart.md)
