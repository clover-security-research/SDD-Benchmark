# Implementation Plan: Meeting Polls

**Branch** `001-meeting-polls` (Spec Kit context, detached HEAD) | **Date** 2026-12-24 | **Spec** [Meeting Polls](spec.md)

**Input** `specs/001-meeting-polls/spec.md`

## Summary

Build one owner-hosted scheduling flow with group voting and individual sheet reservations. Share identity, visibility and lifecycle rules across web and embeds. Keep PostgreSQL authoritative for admission and reuse booking services for calendar effects. See [research](research.md), [model](data-model.md), [contracts](contracts/polls.md) and [validation](quickstart.md).

## Technical Context

- **Language/version** Strict TypeScript 5.9.3, Yarn 4.12.0 and Turbo.
- **Primary dependencies** Next.js 16.4.3 App Router, React 18.2, Tailwind, NextAuth, tRPC, Zod, Prisma, next-i18next, qrcode and ical.js.
- **Storage** PostgreSQL with additive migrations, unique constraints and short transactions.
- **Testing** Vitest, real PostgreSQL integration tests, targeted Playwright, Biome and TypeScript.
- **Target platform and project type** Self-hosted Node web application, mobile and desktop browsers, embedded views and cron workers.
- **Performance goals** 400 families in two minutes with submission-to-outcome p95 below 300 ms and zero oversubscription. Keep mail and webhooks off the critical path. Treat provider latency as a release risk.
- **Constraints** No paid, team, recurring or ranked polls, cross-user matching or API v2. No subscription retention. Enforce privacy before serialization.
- **Scale/scope** Defaults of 50 open polls per owner and 500 rows per poll. Batch reads by poll and aggregate totals in SQL. Partner beta 2027-04-05 and v6.6 target 2027-05-10.

## Constitution Check

**Before research — pass.** The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md. This step changes only planning documents.

**After design — pass.** Use explicit Prisma selects, direct type imports, service-owned rules, ErrorWithCode mapped to TRPCError at routers, page-level permission checks and translated strings. No generated edits or new dependency planned. Future schema and multi-package work and full suites follow repository approval boundaries. Split implementation reviews below 500 changed lines and 10 code files each. No exception required.

## Project Structure

### Documentation (this feature)

```text
specs/001-meeting-polls/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/polls.md
└── quickstart.md
```

### Source Code (repository root)

```text
apps/web/app/
  (use-page-wrapper)/(main-nav)/bookings/polls/
  poll/[pollUid]/
  api/cron/meeting-polls/
apps/web/playwright/
packages/
  prisma/{schema.prisma,migrations/}
  features/{polls,flags,bookings,booking-audit,busyTimes,tasker,webhooks}/
  trpc/server/routers/{publicViewer,loggedInViewer}/
  lib/
  emails/
  embeds/
  i18n/locales/en/common.json
```

**Structure decision** — Keep poll repositories, policies, services and shared React views in features/polls. Mount thin routers for session-optional participation and management, signed-in ownership and admin-only controls. Extend existing event editor, public event cards, Bookings navigation and Settings → Admin screens. Keep network parsing in packages/lib and provider operations within bookings.

## Integration and release sequence

1. Introduce additive storage and settings first. Register meeting-polls in Admin → Features and seed enabled for new and upgraded installs without overwriting an explicit disable. Put limits and comparison in Admin → Polls.
2. Establish authorization and response projections before exposing creation, sharing, invitations, management or embeds. Exercise the visibility matrix at transport level.
3. Integrate the booking adapter, claims, cancellation, deadline worker and delivery recovery. Verify real database races before enabling public entry points. Add optional comparison behind both switches.
4. Validate [acceptance scenarios](quickstart.md) and collect beta measurements. Disable through the flag for rollback, retaining tables, bookings and reconciliation records. Drain in-flight work safely before reverting workers.

### Weekly measurement

Persist sanitized creation, finalization, claim and comparison outcomes independently of deleted poll content. Use UTC weeks, pseudonymous poll and participant keys, and anonymous comparison correlation linked on save. Exclude request bodies from tracing. Log only comparison hostname, status or failure class, elapsed milliseconds and bytes alongside outcome. Never log URL paths, parameters, proofs or event contents.

Report successful creates and fraction sourced from events, median elapsed time for groups finalized that week, fraction of responding participants using comparison, fraction of sampled polls with duplicate people from organizer review, and maximum successful claims per UTC minute. Report sample sizes and missing denominators. Track case-folded collisions separately from confirmed duplicates.
