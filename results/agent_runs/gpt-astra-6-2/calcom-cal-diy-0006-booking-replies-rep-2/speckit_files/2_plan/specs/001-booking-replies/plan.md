# Implementation Plan: Booking Replies

**Branch**: `001-booking-replies` (Spec Kit feature identifier, detached Git checkout) | **Date**: 2026-12-25 | **Spec**: [Booking Replies](spec.md)

## Summary

Give each enabled booking a stable reply address. A trusted ingress adapter accepts the email into PostgreSQL, then a worker resolves the booking, cleans the text and selects its audience. Email and the host composer write to the same Conversation. State-changing replies enter the existing booking action flow after independent proof of authority. A single audience policy governs delivery, history, counts, rosters and private continuations.

## Technical Context

| Area | Design target |
|---|---|
| Language and runtime | TypeScript 5.9, Node.js, Next.js 16 App Router and React in the Yarn 4.12/Turbo monorepo |
| Dependencies | Existing Prisma 6, PostgreSQL, tRPC, Zod, Nodemailer, Tasker, feature flags and i18n |
| Platform | Cal.diy web deployment with cron and existing outbound transport. Direct inbound must run entirely on premises. |
| Scale and latency | Commit receipt before acknowledging ingress, within ten seconds for Mailgun. Bound fan-out by booking membership, index history and diagnostics, project the latest 50 receipts, expire diagnostics at 30 days. |
| Correctness | At most 50 distinct relayed messages per booking per UTC day. Retry transient processing failures three times after initial acceptance. Preserve seat scope across actions, queries and links. |
| Testing | Vitest for policy, parser and adapter fixtures, PostgreSQL for races and migration, MailHog and focused Playwright browser journeys for access and action parity. |

## Constitution Check

**Before research — pass.** The constitution in this checkout is an unratified template with no defined gates. Apply the repository's AGENTS.md rules. The planning step touches only feature documentation. Implementation spans packages and requires additive Prisma migrations. Secure the prescribed schema, cross-package and any new-dependency approvals when those implementation changes are made.

**After design — pass.** Retain shared action services, narrow Prisma selects, typed boundaries and page-level authorization backed by service checks. Use ErrorWithCode below tRPC, direct source imports and English translation keys for all new UI copy. Stage each implementation slice in reviewable PRs within repository size limits. No constitutional exceptions identified.

## Project Structure

| Repository location | Responsibility |
|---|---|
| `packages/prisma/schema.prisma`, `packages/prisma/migrations/` | Add settings, routing and mail references, receipts, audience, attempts, outbox and quota persistence |
| `packages/features/bookings/`, `packages/features/booking-audit/` | Routing, identity, audience policy, shared cancellation and decision execution, command attribution |
| `packages/emails/`, `packages/features/ee/workflows/` | Decorate booking notifications and workflow reminders, render recipient-specific relays and links |
| `apps/web/app/api/`, `packages/features/tasker/` | Verified provider adapters, private MTA handoff, durable processing, relay and retention jobs |
| `packages/trpc/server/routers/viewer/`, `apps/web/modules/bookings/`, `apps/web/components/booking/` | Authorized history and count projections, host detail sheet and composer |
| `apps/web/app/(booking-page-wrapper)/booking/[uid]/`, `apps/web/modules/settings/`, `apps/web/modules/event-types/` | Account-free participant reads, general preference, admin diagnostics and event Advanced setting |
| `packages/features/flags/`, `packages/i18n/locales/en/common.json` | Operational gate and translated controls |

Phase 0 decisions are in [research.md](research.md). Phase 1 defines [persistence and lifecycle](data-model.md), [interface contracts](contracts/) and [validation](quickstart.md).

## Integration sequence

1. Deploy additive schema and dormant flag first. Default both preferences on for new and existing records. Allocate the unique token lazily and atomically on the next enabled outbound message. Record outgoing Message-ID before dispatch. Exercise old and new bookings during mixed-version deploys.
2. Introduce per-source trust configuration and durable receipts. The selected provider controls setup guidance. Keep other explicitly configured sources valid during a switch. Bind private MTA delivery outside the public listener. Store only receipt identifiers in Tasker payloads because Tasker logs payloads. Make claims atomic inside the worker because the current batch reader can return the same work to overlapping cron runs.
3. Activate cleaned correspondence, audience-scoped reads, per-recipient rendering and the host composer together. Resolve a reply's parent across both inbound and outgoing references. For a host replying to a private question, constrain delivery to the parent audience. When private scope cannot be established, require explicit audience selection in booking details before sending a host answer.
4. Share action validation and conditional transitions with the current button paths. Serialize competing web and mail decisions on the same booking or seat. Journal downstream operations durably with stable keys. Reconcile uncertain external outcomes before retrying financial, calendar or notification effects. An independently verified completion must resume the original attempt with its audit origin.
5. Enable settings, diagnostics, aggregate metrics and release controls. Disabling a gate restores existing headers for future sends and closes earlier addresses. Check the effective gates again before worker dispatch. Keep already committed history subject to normal booking access.

## Measurement and rollout

Use deduplicated logical entries and successful transitions for adoption. For each reporting cohort of eligible bookings, divide bookings with at least one human inbound reply by eligible bookings, and divide total human replies by eligible bookings and multiply by 100. For each action, divide successful EMAIL_REPLY cancellations or confirmations by all successful instances of the same action over the same period and scope. Count seat cancellations consistently across both channels. Report the period, scope and denominator alongside each rate.

Count genuine inbound replies by routing method and report unmatched / genuine replies; exclude loops and provider duplicates. Track hourly ingress by actual adapter, terminal processing failures, confirmed relay sends and correlated bounces. Keep volume by receipt distinct from adoption by logical message. Use aggregate dimensions without addresses, tokens or body text.

| 2027 milestone | Evidence to advance |
|---|---|
| Jan 25 demo | Exercise the flow on a test instance with rollout off by default; verify legacy notification behavior. |
| Feb 22 partner beta | Enable four design partners. Record unaided host/attendee exchanges and operator diagnosis. Monitor unmatched rate against the <2% target. |
| Mar 15 review | Verify hidden and visible workshops, seat isolation, concurrent decisions and paid cancellation parity. Compare beta reply shares with pilot baselines of 38% cancellations and 71% confirmations. |
| Apr 5, v6.5 GA | After acceptance across all four transports, enable by default on configured instances. Roll back via the operational flag if privacy, action parity or delivery checks fail. |
