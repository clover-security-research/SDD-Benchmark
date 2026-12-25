# Implementation Plan: Meeting Polls

**Branch** `001-meeting-polls` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Meeting Polls](spec.md)

**Input** — specs/001-meeting-polls/spec.md

## Summary

Build a poll panel shared by owners and delegated guests, plus a viewer-specific voting grid for pages and embeds. Group polls produce one meeting. Each sign-up claim creates an independent appointment. Keep authority, deadlines and capacity in server services and commit booking state with poll state.

## Technical Context

- **Language/Version** — Strict TypeScript 5.9.3, Next.js 16.4.3 App Router on Node, React.
- **Primary dependencies** — Yarn/Turbo, NextAuth, tRPC/Zod, Prisma, Tailwind, Cal UI, next-i18next, Tasker, ical.js and qrcode.
- **Storage** — PostgreSQL, additive migration and durable jobs. Never persist feed URLs.
- **Testing** — Vitest, real PostgreSQL concurrency tests, targeted Playwright and timed user trials.
- **Target platform and type** — Self-hosted web application, desktop and mobile browsers including embedded clients.
- **Performance** — Claim p95 below 300 ms for 400 families in 120 seconds. No duplicate bookings or unauthorized disclosure.
- **Constraints and scale** — Default 50 open polls per owner and 500 rows per poll. Calendar checks bounded to 10 seconds and 5 MB. No API v2, new webhook triggers, paid, recurring, collective or round-robin polls.

## Constitution Check

**Before research — pass.** The constitution is an unratified placeholder with no enforceable articles. Apply AGENTS.md. Planning requires no database edits, dependencies or application changes.

**After design — pass.** Keep policy in services, Prisma select projections in repositories, page checks in page.tsx and independent checks on every procedure. Use direct imports, type-only imports, ErrorWithCode internally and TRPCError at transport boundaries. Obtain repository-required approvals before schema or cross-package implementation. Split by layer into reviews below 500 changed code lines and 10 code files each. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

- [Research](research.md) records integration choices.
- [Data model](data-model.md) defines constraints and transitions.
- [Contracts](contracts/polls.md) define screens, procedures and effects.
- [Quickstart](quickstart.md) defines release checks.

### Source Code (repository root)

```text
packages/prisma/{schema.prisma,migrations/}
packages/features/{polls,flags,bookings,booking-audit,tasker}/
packages/lib/                         calendar transport and parsing
packages/trpc/server/routers/{publicViewer,loggedInViewer,viewer}/
apps/web/app/(use-page-wrapper)/(main-nav)/bookings/polls/
apps/web/app/(booking-page-wrapper)/polls/[uid]/    including embed/
apps/web/app/api/cron/polls/
apps/web/playwright/
packages/emails/
packages/i18n/locales/en/common.json
```

**Structure decision** — Add polls to existing workspaces. Register static routes ahead of dynamic booking status and username matches. Check reserved names and existing user routes before rollout. Reuse the event menu, public event cards, Bookings and Settings admin navigation.

## Delivery sequence

1. Establish additive tables, flag, admin limits and access projections first (FR-003, 007–010, 019–020, 023). Exercise fresh install and upgrade with populated bookings.
2. Deliver the editor, invitations, guest recovery and group grid (FR-001–006, 011). Share typed forms and validation across manager and participant views. Verify privacy on raw responses.
3. Integrate booking persistence, delivery, history and cancellation before enabling finalization or claims (FR-012–016, 021). Run concurrency and fault tests against PostgreSQL.
4. Complete comparison, publication, embeds, operational reporting and localized flows (FR-005, 017–019, 022). Validate all six stories before beta at Westbrook, Graz, Harbourside and Brightwater on 2027-04-05. Gate v6.6 on 2027-05-10 on the quickstart criteria.

Disable polls through Features to halt access and scheduling while preserving existing appointments and their normal booking lifecycle. Retain additive data during rollback. Reconcile pending delivery against committed bookings before replay.
