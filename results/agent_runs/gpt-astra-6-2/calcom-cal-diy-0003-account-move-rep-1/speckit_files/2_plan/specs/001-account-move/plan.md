# Implementation Plan: Account Move

**Feature identifier** `001-account-move` · **Checkout** detached HEAD · **Date** 2026-12-24 · **Input** [spec.md](spec.md)

## Summary

Build one native snapshot format and one preview/restore engine for signed-in imports, signup, admin batches and Cal.com conversion. Export a consistent snapshot of one host, restore it into an independently authorized destination, and preserve booking and seat identifiers so original attendee links resolve after domain cutover. Separate validation from mutation and commit each of seven ordered steps together with its checkpoint.

## Technical Context

| Area | Design |
| --- | --- |
| Application | Strict TypeScript 5.9.3, Next.js 16.4.3 App Router, React, NextAuth, private tRPC and Zod. Use the existing Yarn 4.12.0/Turbo workspaces. Target self-hosted Node web and worker processes. |
| Persistence | PostgreSQL/Prisma for metadata, source mappings, domain records and durable queue. Encrypted private shared volume for bounded archive streams and retained inputs. Use the existing destination image storage pattern for public local images. |
| Workloads | One active export per user, 24 calendar months of hosted history plus all future bookings, 31 eligible advisers in one batch. Limit parallel staging per instance and serialize apply per target. Process large sections from staged data using set-oriented writes in one step transaction. |
| Budgets | Default input limit 200 MB, aggregate expanded cap 400 MB, seven-day export expiry and 30-day input retention. Target a majority of exports ready within one minute and a majority of self-service native moves completed within ten minutes. |
| Testing | Vitest for codecs, mappings, Safe URL policy and transaction/lease tests with PostgreSQL. Playwright for permission boundaries, original attendee links, signup and admin journeys. Provider test tenants exercise actual post-import calendar, video and payment behavior. |

## Constitution Check

**Before research — pass.** The checked-in constitution is an unratified template. Apply the supplied Cal.diy engineering rules. Planning changes are confined to feature documents.

**After design — pass.** Use explicit Prisma selects, direct imports and type-only imports. Use ErrorWithCode in services and TRPCError at the router boundary. Admin access checks belong in page.tsx and server handlers. Keep domain decisions in services, translate UI strings in English common.json and test classification of portable user fields. Credential reads use an owner-scoped encrypted-only projection. The implementation stage requires approval for schema changes, a direct ZIP dependency and edits spanning packages. Split implementation PRs by layer and component, under 500 changed code lines and 10 code files each. Run Biome, focused tests and the CI type check before pushing.

## Project Structure

| Location | Responsibility |
| --- | --- |
| specs/001-account-move/ | [Research](research.md), [data model](data-model.md), [archive contract](contracts/bundle-v1.md), [web and worker contracts](contracts/web.md), [validation guide](quickstart.md). |
| packages/prisma/schema.prisma and packages/prisma/migrations/ | Proposed move ledger, claim, expiry and mapping constraints. Keep existing booking UID uniqueness. |
| packages/features/account-move/ (new) | Codec, staging, export, preview, restore orchestration, provider transfer adapters and report services. Reuse auth, calendar and event type domain types via direct paths. |
| packages/features/tasker/tasks/ and packages/features/flags/ | Durable job registration, retention sweeps and instance flag. Flag decisions apply at server entry, including anonymous signup and reruns. |
| packages/trpc/server/routers/ and apps/web/app/api/ | Protected control plane and bounded byte streams. Apply outbound policy from packages/lib/ssrfProtection.ts. |
| apps/web/app/(use-page-wrapper)/ and apps/web/modules/settings/ | Account and admin pages, signup entry and reports. Reuse existing forms, navigation, mail and session handling. |
| packages/i18n/locales/en/common.json and apps/web/playwright/ | User-visible labels, warnings and journey coverage. Place focused Vitest tests beside feature code. |

## Implementation sequence

1. **Native move, January 25, 2027 (FR-001–008, FR-011–013).** Establish persistence, uniqueness, expiry, protected storage and flag first. Export under a consistent database snapshot, publish with a generation check and notify the owner. Stage file or link, validate [v1](contracts/bundle-v1.md), generate preview decisions and retain the input. Prove one signed-in vertical slice before expanding section adapters. Enforce ordered transactions and domain ownership in [the data model](data-model.md). Re-host profile/banner/event images locally. Use database-only restore paths for bookings and explicitly disabled webhooks.
2. **Signup and bulk, February 8 (FR-005, FR-009, FR-013).** Reuse the same preview and apply services with a signup claim or per-account admin authorization. Keep password handling in the destination auth boundary. Enqueue one set-password invitation per newly created admin-import user. Verify lock preservation and acceptance of a mixed 31-adviser batch.
3. **Cal.com, February 15 (FR-010–012).** Normalize paginated me, schedules, event types and host-filtered bookings via the existing v2 response contracts. Key use ends at conversion. Mark unknown integrations and per-app reconnect actions. Send normalized records through the same signed-in import and retained-input rerun path.
4. **Rollout and measurement (FR-014, SC-001–006).** Ship the instance flag off by default for the February 22 beta. Set the release default on in v6.5 on April 5, preserving explicit admin overrides. Disabling rejects new exports, previews, confirmations and reruns. Existing report access, revocation and cleanup remain available. Collect only opaque scoped IDs, path, stage, status, counters and timings. Compare creation-to-ready latency and native journey times using export ID correlation, count successful downloads, compute median import duration and rerun share by entry path. Measure native reconnections within 14 days and original-link lookup misses over 30 days using private keyed UID correlations, never raw attendee URLs. Evaluate partner journeys for Brightwater, Kessler & Voigt, Northfield and Tidepool using [quickstart.md](quickstart.md).

## Complexity Tracking

No constitution exceptions. The private shared volume, source trust configuration and worker scheduling are deployment prerequisites. Native connection continuity depends on sealed grant availability, compatible provider configuration and valid authorization. Measure coverage for all five named integrations before rollout.
