# Implementation Plan: Account Move

**Branch** `001-account-move` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Account Move](spec.md)

## Summary

Build one server-side move service for owner exports and four reviewed import paths. Stage immutable input, compare the proposed changes against current destination state, then commit ordered steps in background jobs. Preserve booking identity through direct scoped writes. Keep attendee communications and provider event creation outside the import path.

## Technical Context

- TypeScript 5.9.3, Node.js, Next.js App Router, React, NextAuth, tRPC, Zod, Yarn/Turbo and Tasker.
- PostgreSQL via Prisma, private encrypted shared files, local images, credential keyring and streaming ZIP processing.
- Vitest unit and database integration tests plus focused Playwright journeys on hosted and self-hosted web deployments.
- Target 31 independent batch entries with bounded worker concurrency, 200 MB default per bundle, 24 months of booking history plus future bookings. Stream files and process entries independently. More than half of exports ready within 60 seconds and 90% of beta self-service moves usable within ten minutes.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md is an unratified placeholder with no active gates. Apply AGENTS.md for scoped selects, direct imports, service-owned logic, typed errors, translations and page-level permissions.

**After design — pass for planning.** No code changes. Obtain repository approval before schema, dependency or cross-package implementation and full E2E runs. Split delivery by layer into reviews below 500 changed code lines and ten code files each. Use ErrorWithCode in services and translate to TRPCError at router boundaries. Never select credential.key or edit generated files.

## Project Structure

### Documentation

[Research](research.md), [data model](data-model.md), [bundle contract](contracts/bundle.md), [web contract](contracts/web.md) and [validation guide](quickstart.md) live beside this plan in specs/001-account-move/.

### Source code at repository root

| Location | Responsibility |
| --- | --- |
| packages/prisma/schema.prisma and packages/prisma/migrations/ | Durable jobs, constraints, maps and delivery intents |
| packages/features/account-move/ (new) | Validators, source adapters, scoped repositories, preview and ordered services, colocated tests |
| packages/features/flags/ and packages/features/tasker/ | Global settings, dispatch, recovery and retention |
| packages/trpc/server/routers/viewer/ and publicViewer/ | Authenticated controls and restricted signup session procedures |
| apps/web/app/api/ | Streamed transfers, transient key exchange and reuse of auth/signup policies |
| apps/web/app/(use-page-wrapper)/settings/ | Personal and admin pages with page.tsx guards |
| packages/i18n/locales/en/common.json | All UI and report messages |
| apps/web/playwright/ | Multi-user move and original-link journeys |

Keep transport thin. Deliver persistence and policy first, then owner export (FR-001–004), common intake and personal restore (FR-005–009, 012–015), signup, batch and API adapters (FR-010–011, 016). Build reporting and retention alongside each path (FR-017–020). Enable rollout only after validation.

## Measurement

Count committed exports and successful downloads, confirmed imports by path, median confirmation-to-terminal duration, retry attempts divided by total attempts and per-step durations. Use internal cohort joins for Cal.diy movers reconnecting within 14 days and 30-day missing booking views via keyed UID fingerprints captured before lookup. Count misses even when the booking row is absent. Emit aggregate counts only. Use timed consented walkthroughs for cross-instance duration and comprehension. Track SC-001–006 in [quickstart](quickstart.md).
