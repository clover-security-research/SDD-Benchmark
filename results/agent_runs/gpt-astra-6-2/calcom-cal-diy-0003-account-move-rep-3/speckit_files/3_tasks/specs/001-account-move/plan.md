# Implementation Plan: Account Move

**Feature** `001-account-move` · **Date** 2026-12-24 · **Checkout** detached HEAD · [Specification](spec.md)

## Summary

Build a one-time account transfer into the web app. A background export snapshots one user's personal scheduling records. File upload, server-side pull and Cal.com conversion feed the same validated staging model. All four entry points preview the actual input, confirm a particular revision, apply it to one authorized account, and expose a retryable report. A batch contains independently confirmed target profiles under one admin submission. The source remains operational.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and runtime | TypeScript 5.9, Node.js, Next.js 16 App Router, React 18 in the Yarn 4/Turbo monorepo |
| Application interfaces | NextAuth sessions, server-only tRPC procedures, Zod schemas, streamed Next.js route handlers for binary transfers, translated React views |
| Persistence | PostgreSQL and Prisma for jobs, staged records, identity mappings and reports. Private shared volume for encrypted artifacts. Tasker for durable work dispatch. |
| Test stack | Vitest, PostgreSQL integration tests, targeted Playwright journeys, controlled mail/calendar/conferencing/payment endpoints |
| Limits | Configurable 200 MB default, up to five redirects and 60 seconds per outbound request. Seven days for exports and 30 days for retry inputs. Include bookings starting at the inclusive 24-calendar-month boundary and all future hosted bookings. |
| Scale and targets | One active export per user. Northfield batch of 31. More than half of exports ready in one minute and self-service move under ten minutes in beta trials. |

## Constitution Check

**Before research:** The checkout's constitution is an unratified template. Its examples supply no project-specific gates. Apply AGENTS.md to the design: explicit Prisma selects, no credential.key reads, business logic in services, permission checks in pages and procedures, translated UI, direct imports and small reviewable changes.

**After design:** Pass for planning. The design requires additive schema changes, work across packages and a declared archive dependency. Obtain the repository-required approvals when implementing these changes. Split delivery by layer and capability, keeping each code PR below 500 changed lines and ten code files. No product code or dependency changes are part of this step.

## Project Structure

| Area in this repository | Planned responsibility |
| --- | --- |
| `packages/features/account-move/` (new) | Portable schema, source projection, validation, preview, mapping and apply services, artifact storage, guarded fetch and provider adapters. Keep errors typed with ErrorWithCode. |
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Add job, staging, mapping, checkpoint and retention state described in the data model. |
| `packages/features/tasker/`, `apps/web/app/api/tasks/` | Register ID-only jobs, poll/recover pending work and schedule retention sweeps. |
| `packages/trpc/server/routers/` | Owner-scoped commands and report reads, restricted sign-up session and instance-admin batch/report procedures. Translate service errors at the boundary. |
| `apps/web/app/api/account-move/` (new) | Stream uploads and bearer downloads, enforce byte limits and access before opening files. |
| `apps/web/app/(use-page-wrapper)/settings/`, `apps/web/modules/settings/`, `apps/web/app/(use-page-wrapper)/signup/` | My account export/import, Bring your account, Admin Users batch and Admin Account moves. Check permissions in each page.tsx and on every server action. |
| `packages/features/auth/signup/`, `packages/features/flags/config.ts`, `packages/i18n/locales/en/common.json` | Integrate native registration, instance feature overrides and English UI strings. |
| `apps/api/v2/src/platform/` | Reference for the Cal.com client DTOs, endpoint versions and pagination. This feature ships within the web application. |

Feature documents in this directory comprise [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Phase 0 — Research

[Research decisions](research.md) cover credential portability, verification trust, bounded transfer, worker deployment and database identity. Operators configure the source trust list and explicitly permitted internal origins. Ordinary imports and sign-up email verification work without source trust.

## Phase 1 — Design and delivery boundaries

1. **Stage and export (FR-001–004, FR-014).** Stream a consistent read snapshot through explicit owner-scoped projections. Export personal event types and hosted bookings independently of attendee membership or a team relationship. Issue ready mail only after atomically publishing the current export generation. Revocation and expiry are checked on every request before opening the artifact. Write temporary files exclusively and sweep orphaned generations.
2. **Preview and confirm (FR-004–008).** Freeze the normalized input and its digest. Compare supplied records against the target, show counts, final names and missing dependencies. On confirmation revalidate owner, authority, names and input revision under a lock. Return a refreshed preview if a material decision changed. No scheduling or account writes occur during preview.
3. **Apply and resume (FR-006–010, FR-015–016).** Apply profile, schedules, event types, apps, bookings, images and disabled webhooks in order. Stage expensive reads outside write transactions. Commit each section's merge, mappings, counts and checkpoint together. Use dedicated persistence operations that bypass booking creation/reschedule side effects. Retain stable UID, seat references and iCalendar identity. Resolve foreign IDs only via the target's mappings. Keep reports after input expiry and permit replacement input through a fresh preview.
4. **Onboard (FR-011–012).** Bind anonymous staging to a short-lived sign-up session, recheck registration and email in the creation path, then bind the report to the created user. Preserve native verification and lock enforcement. Batch confirmation records the destination admin's explicit approval of each privileged role and lock value. Issue one set-password message per created account through idempotent dispatch.
5. **Convert Cal.com (FR-013–015).** Default to https://api.cal.com/v2 and allow policy-approved self-hosting. Consume each endpoint's documented version, pagination and status filters. Exclude team-only and attendee-only results. Report incomplete source reads by step and HTTP status, and require fresh credentials for a new read. A complete conversion can be retried from retained input.
6. **Operate and measure (FR-017–018).** Register an instance-wide flag, with disabled beta default on 2027-02-22 and enabled v6.5 default from 2027-04-05. Preserve explicit operator overrides across the release. Check new starts and confirmations server-side. Allow committed jobs to finish and existing exports to be revoked. Record counters by entry point, unique retried imports divided by started imports, median duration and per-step timings. Correlate later app reconnections with moved accounts for 14 days and attendee lookup failures with imported UID/seat cohorts for 30 days using restricted membership lookups and aggregate results. Never put identifiers, pull URLs, payloads or provider secrets into metric labels.

**Delivery order.** Land the persistence and transfer primitives first, followed by export and existing-account import for January 25, 2027. Add sign-up and admin batch by February 8 and Cal.com conversion by February 15. Validate with Brightwater, Kessler & Voigt, Northfield and Tidepool before the default change. Use the quickstart's ownership, continuity, side-effect, retry and batch trials as acceptance evidence.

## Complexity Tracking

No constitution exceptions. The separate staging and mapping records support two distinct lifetimes: short-lived sensitive inputs and durable identity across later imports.
