# Implementation Plan: Session Packs

**Branch**: `001-session-packs` (Spec Kit identifier, detached checkout) | **Date**: 2026-12-25 | **Spec**: [Session Packs](spec.md)

## Summary

Let a seller collect payment once and let a verified buyer or family member spend the resulting sessions across selected instructors. Separate purchase settlement from booking payment. Commit each session against the actual accepted booking or seat before confirming it, then finish bookkeeping and notifications through durable work.

## Technical Context

| Area | Design |
| --- | --- |
| Language and dependencies | Strict TypeScript 5.9.3, Next.js 16.4.3 App Router, React, tRPC with Zod, Yarn 4.12 and Turbo. Use existing dependencies. |
| Storage | PostgreSQL and Prisma 6.16.1. Additive tables, constraints and indexes. Existing bookings and offers require no backfill. |
| Platform and scope | Cal.diy web application, shared embedded Booker, seller payment adapters, email and background jobs. Scope excludes API v2, Platform atoms, subscriptions, coupons and provider refunds. |
| Testing | Vitest for policy and adapter contracts, PostgreSQL integration tests for atomicity, targeted Playwright web and embed flows. |
| Performance | Indexed entitlement and coverage lookups, bounded cursor-based picker results and paginated history. No provider I/O inside a transaction. Async processing cannot block booking confirmation. |
| Acceptance scale | Under five minutes to publish, at least 90% unaided first bookings in beta trials, six instructors per trial, up to five additional members and 1–100 initially allocated sessions. Zero overdraw or disclosure to unrelated parties. |

## Constitution Check

**Before research.** The checked-in constitution contains only template placeholders and establishes no ratified gates. Apply repository engineering rules. This step produces design documents only.

**After design.** Pass. The design stays within existing packages and frameworks, uses narrowly selected Prisma projections, keeps policy in services, places route permission checks in pages and repeats authorization server-side. Use direct source and type-only imports, ErrorWithCode in services, tRPC error translation at boundaries, English translations and Biome. Review schema and cross-package changes under repository approval rules at implementation. Split code reviews by layer and component below the repository's 500-line and 10-code-file limits.

## Project Structure

| Path | Planned responsibility |
| --- | --- |
| `specs/001-session-packs/` | This plan, [research](research.md), [data model](data-model.md), [interface contracts](contracts/session-packs.md) and [validation guide](quickstart.md). |
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Purchase and claim persistence, indexes and flag seed. |
| `packages/features/session-packs/` (new), `packages/trpc/server/routers/` | Offer, checkout, entitlement and ledger services. Typed public, verified and seller procedures. |
| `packages/types/`, `packages/app-store/` | Add purchase support in provider source adapters and dispatch verified callbacks by subject. Preserve existing booking adapter calls. |
| `packages/features/bookings/lib/`, `packages/features/bookings/Booker/`, `apps/web/modules/bookings/` | Select and submit a purchase across web and embed. Integrate regular, recurring, seat, reschedule and cancellation mutations. |
| `apps/web/app/`, `apps/web/modules/` | Public profile and sales routes, purchase management, seller Packs and Holders, labelled booking details. |
| `packages/features/flags/`, `packages/features/tasker/`, `packages/emails/`, `packages/i18n/locales/en/common.json` | Instance rollout, asynchronous settlement history, reminders, email templates and translations. |

### Delivery sequence

1. Land additive storage and flag behind a beta-off default. Add seller policy, live coverage and profile search. Provide draft editing, duplication, archive and guarded deletion.
2. Add quota reservation, snapshotting, manual activation and payment adapters. Implement provider contract tests before enabling public sale for a supported app. Add buyer receipts and sales pages.
3. Connect verified lookup and shared Booker. Add claim transactions to ordinary and seated creation, recurring admission, cancellation, rejection of unconfirmed requests and both types of reschedule. Ship selection and settlement together behind the flag.
4. Connect holder/member administration, instructor views, notifications and metrics. Exercise [validation scenarios](quickstart.md) before enabling beta partners on 2027-02-22. Change the installation default at v6.5 GA on 2027-04-12, preserving explicit administrator choices. Record explicit overrides separately from seeded defaults so an intentional off survives the transition. If disabled after launch, suppress new sales and selections and continue processing outstanding payments, returns, moves, history and access to existing obligations.

### Measurement

Count distinct created offer IDs (retain an event for a deleted offer) and activated purchases per offer, including manual sales. For adoption, record whether any current offer covered the booked event at acceptance and whether the booking unit spent a session. Divide pack-paid units by all covered units over the same window, counting each seat or occurrence once. Record first claim time minus activation time per purchase. Snapshot unused allocation at expiry as of the expiry instant from ordered balance events, even if a later cancellation returns credit. Publish aggregate counts and durations without buyer addresses or manage codes.
