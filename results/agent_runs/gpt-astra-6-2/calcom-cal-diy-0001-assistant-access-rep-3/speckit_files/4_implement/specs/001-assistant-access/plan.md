# Implementation Plan: Assistant Access

**Feature** `001-assistant-access` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Introduce individual calendar grants with three cumulative levels. Keep the assistant signed in as themselves and resolve an explicit principal at each delegated boundary. The inbox aggregates authorized personal bookings. Existing booking, availability and event-type screens use scoped commands when acting as a principal. Durable activity and queued notifications share the same owner and delegation identifiers.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and runtime | Strict TypeScript 5.9.3, Next.js 16.4.3 App Router, React, NextAuth, Yarn 4.12.0/Turbo |
| Application and storage | Existing Cal.diy web app, tRPC/Zod procedures, feature services, Prisma/PostgreSQL with additive migrations |
| Integrations | Availability Troubleshooter, organizer booking handlers, existing mail presentation, task cron, seven notification adapters |
| Testing | Vitest for service behavior, PostgreSQL integration for concurrent writes, targeted Playwright for sign-in, scopes and browser actions |
| Performance and scale | One cursor-paged inbox query across active principals with owner/status/date filters and stable timestamp/ID order. Check query plan with 14 owners. Default capacity is 10 assistants per owner. Join by code in under one minute. |
| Constraints | Feature disabled by default. Personal web grants only. Revocation applies on the next operation. External appointments expose intervals only. Digest at 07:00 local, cancellations for 30 days, activity for 90 days. |

## Constitution Check

**Before research — pass.** The checked-in constitution contains unratified placeholders. The repository's AGENTS.md governs this design. Planning changes only feature documents. Schema and cross-package implementation will require the repository's approval process.

**After design — pass.** The design keeps authorization in page entry points and services, uses narrow Prisma selects and excludes credential keys from response projections. Use direct source imports, type-only imports, ErrorWithCode in services and TRPCError translation at router boundaries. Translate UI copy in the English common dictionary. Keep each implementation PR under 500 changed code lines and 10 code files by splitting the slices below. No additional dependencies proposed.

## Project Structure

| Area | Existing location and planned change |
| --- | --- |
| Design artifacts | [Research](research.md), [data model](data-model.md), [web and delivery contracts](contracts/assistant-access.md), [validation guide](quickstart.md) |
| Persistence and rollout | Add schema and migrations under packages/prisma. Register the disabled flag in packages/features/flags/config.ts and persist settings alongside Deployment via packages/features/deployment/repositories/DeploymentRepository.ts. Read current deployment-wide enablement for each authorization. |
| Domain and backend | New packages/features/assistant-access services own lifecycle, authorization, projections, delivery and audit. Repositories perform scoped persistence. Add narrow viewer procedures in packages/trpc/server/routers/viewer and admin procedures alongside existing admin handlers. Integrate lifecycle with viewer/admin/lockUserAccount.handler.ts and packages/features/users/lib/deleteUser.ts. |
| Booking decisions | Adapt packages/trpc/server/routers/viewer/bookings/confirm.handler.ts and packages/features/bookings/lib/handleConfirmation.ts behind a shared booking command. Apply equivalent checks to guest/location, cancellation, reschedule and loggedInViewer no-show handlers. Preserve existing payment, validation and side-effect behavior. |
| Web | Add /assistant and settings pages under apps/web/app/(use-page-wrapper). Reuse booking, schedule and event-type modules via owner-scoped adapters. Extend apps/web/modules/shell/user-dropdown/UserDropdown.tsx and shell banner. Extract the server-side schedule and busy projection behind apps/web/modules/troubleshooter/components/LargeCalendar.tsx. Translate in packages/i18n/locales/en/common.json. |
| Delivery and reporting | Integrate packages/features/tasker/tasks and apps/web/app/api/tasks/cron/route.ts, packages/emails/email-manager.ts and packages/features/booking-audit. Use existing protected-storage and outbound validation primitives in packages/lib/crypto.ts and packages/lib/ssrfProtection.ts. |

## Delivery sequence and verification

1. **January 22, invitations and settings (FR-001–004).** Land additive storage and disabled flag, followed by policy/lifecycle services and then admin and user views. Keep policy changes serialized with grant writes. Rotate invitation credentials on resend and use the existing login return flow. Prove capacity, both claims, expiry, locking and permanent revocation before enabling locally.
2. **February 5, inbox and acting as (FR-005–009, FR-014–015).** Build the owner/actor authorization service, paged inbox and private week projection first. Integrate commands individually with durable activity and attendee presentation. The org-oriented audit producer can skip personal bookings. Join delegated activity into existing history by action ID and query it independently for principal settings. Ship scoped navigation after server checks cover each supported resource. Validate the 14-owner fixture, permission matrix and stale open pages.
3. **February 12, notifications (FR-010–013).** Add encrypted per-grant preferences, bounded payload projections, adapters and sample dialog. Use admin-approved destinations validated on every hop. Disallow credential forwarding across origins, enforce response size/time limits and redact sensitive diagnostics. Lease durable jobs and retry transient failures at 0, 2 and 8 minutes with a ten-minute cutoff. Serialize dispatch authorization with termination at handoff, cancel queued retries and avoid holding a database transaction through unbounded network I/O. Deliver daily digests on the existing scheduler with per-local-date deduplication. Add shared pending decisions once ordinary and delegated confirmation use the same atomic transition.
4. **February 15 beta through March 29, 2027 v6.4 target (FR-016).** Capture comparable baseline request/confirmation times before enabling Northgate, Halvorsen & Bjerke and Lumen. Report weekly grants, acceptance by method, daily inbox actions per assistant, chat confirmations divided by all confirmations, and median elapsed time for each four-week cohort. Check SC-001–005 with the validation guide. Roll back access through the instance switch while preserving history. Suppress stale queued deliveries during suspension and validate fresh grants before resuming.

All milestone groups can span multiple independently reviewable PRs. Phase 1 ends with the linked contracts and validation guide.
