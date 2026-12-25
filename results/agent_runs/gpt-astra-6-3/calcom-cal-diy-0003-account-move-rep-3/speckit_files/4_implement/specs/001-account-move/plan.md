# Implementation Plan: Account Move

**Branch** `001-account-move` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Account Move](spec.md)

## Summary

Build one web migration service for personal exports and four import routes. Stream owner-scoped snapshots to private storage. Convert native files, links and Cal.com responses into a validated immutable preview. Bind confirmation to that revision and apply it through restartable transactional stages. Preserve attendee-facing booking IDs without running booking creation workflows.

## Technical Context

- **Language/Version** — TypeScript 5.9.3 strict, Node 22, Yarn 4.12 and Turbo.
- **Primary dependencies** — Next.js 16.4.3 App Router, React, NextAuth, tRPC, Zod, Prisma, Tasker, existing email, image and keyring services. Proposed ZIP libraries require approval.
- **Storage** — PostgreSQL for state, mappings and checkpoints. Private shared encrypted storage for bundles and staging. Destination image storage for permanent copies.
- **Testing** — Vitest with PostgreSQL integration fixtures, focused Playwright journeys, provider sandboxes and controlled clocks.
- **Platform and scope** — Self-hosted web instances, one-time and repeated moves, 31 valid batch entries plus independent failures. No public migration API, continuous sync or domain routing.
- **Performance** — More than half of exports ready within one minute and at least 90% of beta self-service moves usable within ten minutes. Stream large payloads, page reads, bound worker concurrency and benchmark at configured limits.
- **Constraints** — Seven-day export access, 30-day protected retry inputs, 24-month history, 200 MB default limits. No plaintext credential queries, attendee side effects or cross-owner writes.

## Constitution Check

**Before research — pass.** The constitution is an unratified placeholder with no active gates. Apply AGENTS.md and the specification. Planning changes only feature documents. Future schema, dependency and cross-package work requires approval before editing. Split code reviews by layer below 500 changed lines and 10 code files each.

**After design — pass.** Contracts separate owner, bearer, signup and admin authority. Use explicit Prisma selects, typed direct imports, service-level ErrorWithCode and TRPCError only at router boundaries. Guard page.tsx and server handlers independently. Localize all visible strings. No generated edits or implementation changes in this phase.

## Project Structure

### Documentation

`specs/001-account-move/` contains [specification](spec.md), this plan, [research](research.md), [data model](data-model.md), [bundle](contracts/bundle.md) and [web](contracts/web.md) contracts and [quickstart](quickstart.md).

### Source code

| Proposed area | Responsibility |
|---|---|
| packages/prisma/schema.prisma and migrations/ under packages/prisma | Durable records and uniqueness |
| packages/features/account-move/ | Schemas, adapters, policy, reconciliation services, persistence-only repositories and colocated tests |
| packages/features/flags/config.ts and packages/features/tasker/ | Global rollout, jobs, cleanup and recovery |
| packages/trpc/server/routers/viewer/ and apps/web/app/api/account-move/ | Session operations, streamed transport and signup |
| apps/web/app/(use-page-wrapper)/settings/ and apps/web/modules/signup-view.tsx | My account, admin, registration entry points and shared review screens |
| packages/i18n/locales/en/common.json and apps/web/playwright/ | English copy and browser journeys |

### Delivery sequence

1. Establish persistence, feature policy, protected storage and transport. Expose Account Move under Admin → Features at /settings/admin/flags. Default off for beta 2027-02-22 and on with v6.5 on 2027-04-05 while retaining explicit overrides.
2. Deliver personal export and signed-in native import first. Follow the [state model](data-model.md) for worker fencing, outbox and cleanup. Apply profile → schedules → event types → apps → bookings → images → subscriptions as distinct atomic stages. Resolve deferred app settings in the apps transaction. Use local placeholders until images are decoded, re-encoded via packages/lib/server/imageUtils.ts and copied. Never render remote source URLs.
3. Extend the same preview and report services to signup, admin batches and Cal.com. Keep batch outcomes independent. Reuse the mail pattern in packages/trpc/server/routers/viewer/admin/sendPasswordReset.handler.ts. Validate preserved links through apps/web/app/(booking-page-wrapper)/booking/[uid]/page.tsx and existing reschedule and cancellation paths.
4. Gate rollout on [acceptance trials](quickstart.md). Record export creations, successful downloads, import starts by route, stage timings on both sides, median confirmation-to-finish duration and share of imports retried. Measure 14-day provider reconnects among transferable moves separately from upstream. Use local keyed UID fingerprints for 30-day attendee miss attribution, expiring the lookup afterward. Emit aggregate metrics only, without URLs, tokens, appointment contents or user identifiers. Measure cross-instance elapsed time in consented pilot walkthroughs.

## Complexity Tracking

No constitutional exceptions.

## Implementation decisions
Under the unattended implementation instruction, proceed with cross-package changes, additive Prisma migration, yauzl/yazl and typings. Review separately by persistence, transport, export, reconciliation, workers, routes and UI. Keep beta disabled pending release.
