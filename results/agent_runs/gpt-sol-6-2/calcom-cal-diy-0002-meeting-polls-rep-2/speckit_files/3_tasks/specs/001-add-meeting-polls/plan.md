# Implementation Plan: Meeting Polls

**Feature**: `001-add-meeting-polls` | **Checkout**: detached at `ae027bb70e` | **Date**: 2026-12-08 | **Spec**: [Meeting Polls](spec.md)

## Summary

Add group polls and capacity-limited sign-up sheets to the existing Cal.diy web app. Persist participant identity and booking operations in PostgreSQL, share authorization and response projections between page and embed, and integrate poll bookings with the existing calendar, booking history, email and webhook lifecycle.

## Technical Context

- **Language and platform** — TypeScript 5.9, Next.js 16 App Router, React, Node.js and Yarn 4/Turbo. Browser UI uses current Cal.diy controls, Tailwind and next-i18next.
- **Application interfaces** — tRPC with Zod validation, NextAuth sessions and poll-scoped guest authorization. Reuse the existing calendar, mail and webhook services and the installed calendar parser.
- **Storage** — Prisma/PostgreSQL. Use database uniqueness and short transactions to enforce identity, capacity and booking invariants. Deploy additive migrations before exposing the routes.
- **Testing** — Vitest for policies and projections, PostgreSQL integration coverage for competing writes, focused Playwright scenarios for browser and embed, and a separate claim latency run.
- **Targets** — 50 open polls per owner and 500 participants per poll by default. Measure p95 under 300 ms across 400 attempts over two minutes. Apply a shared 10-second and 5 MB feed request budget. Target beta April 5, 2027 and v6.6 GA May 10, 2027.

## Constitution Check

**Before research** — The checked-in constitution contains template placeholders only. Apply the repository's AGENTS.md conventions as the design gates. Plan for direct imports, explicit Prisma selections, page-level access checks, localized UI, and business rules in services.

**After design** — The design uses existing packages and dependencies, scopes concurrency and privacy tests to the new behavior, and leaves existing booking callers on their current policies. Schema and cross-package edits are planned only. Review implementation in dependency order with small changesets, running Biome, relevant tests and the required CI type check.

## Project Structure

- `apps/web/app/` — Bookings poll list, organizer creation, public share and embed pages. Add event-type creation and profile discovery to existing route groups.
- `packages/features/meeting-polls/` — Proposed feature home for service policies, identity, DTO projection, calendar suggestions and job orchestration.
- `packages/trpc/server/routers/` — Viewer, admin and guest procedures using existing router conventions.
- `packages/prisma/` — Models, constraints and additive migration.
- `packages/features/bookings/`, `packages/features/webhooks/`, `packages/emails/` — Poll booking origin, cancellation synchronization and notifications.
- `packages/i18n/locales/en/common.json` — UI translations, including vote labels and specified error text.

## Delivery Sequence

1. Establish storage, instance settings, role checks and public/manager projections. Build editor, list, invitations, votes and activity on those contracts (FR-001–009, FR-016, FR-019–020).
2. Integrate group finalization, deadlines, sign-up claims and cancellation through one booking integration. Verify accepted booking semantics, capacity under contention and side-effect recovery (FR-010–012, FR-017).
3. Add calendar suggestions, profile discovery and embeds, then exercise all visibility modes, operational reporting and beta benchmarks (FR-013–015, FR-018).

## Design Artifacts

- [Research decisions](research.md)
- [Data model and lifecycle](data-model.md)
- [Web and service contracts](contracts/meeting-polls.md)
- [Validation quickstart](quickstart.md)
