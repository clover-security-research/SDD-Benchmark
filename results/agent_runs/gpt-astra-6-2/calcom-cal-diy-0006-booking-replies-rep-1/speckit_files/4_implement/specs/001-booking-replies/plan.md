# Implementation Plan: Booking Replies

**Feature**: 001-booking-replies · **Checkout**: detached HEAD · **Date**: 2026-12-24 · **Input**: [Booking Replies specification](spec.md)

## Summary

Give each booking one routable email address and one audience-filtered Conversation. Acknowledge inbound mail after durable intake, then resolve the booking, record the entry and schedule separate recipient deliveries. Run verified inbox commands through the existing booking action paths so the calendar, payments, notifications and history reflect the same decision as the web UI.

## Technical Context

| Area | Decision |
|---|---|
| Runtime and platform | TypeScript 5.9.3, Next.js 16.4.3 App Router on Node, React, tRPC/Zod and Yarn 4.12.0/Turbo. Extend the existing self-hosted web application. |
| Persistence | PostgreSQL through Prisma for booking settings, mailbox references, audience, receipts, command operations, quotas and outbox. Use transactions and unique constraints across worker replicas. |
| Integrations | Existing Nodemailer transport, booking actions, booking audit and Tasker. Four independently authenticated ingress adapters share a normalized processing service. |
| Testing | Vitest unit/integration tests with PostgreSQL and a captured SMTP transport, targeted Playwright flows for host, attendee, seat and admin views. |
| Limits | Acknowledge Mailgun in under 10 seconds. Strip text to 10,000 characters. Allocate at most 50 original relays per booking per UTC day. Show 50 receipts and retain diagnostics for 30 days. |
| Scope | Lifecycle and reminder mail, three English commands in every locale, host and anonymous participant views, two settings, instance admin and aggregate metrics. Support rolling deployment against existing bookings. |

## Constitution Check

**Before research.** The constitution in .specify/memory/constitution.md is an unratified template with no enforceable gates. The repository guide applies. This phase produces only feature documents. The design uses existing package boundaries and reserves dependency, cross-package and schema approvals for implementation.

**After design.** Pass. Use Prisma selects, typed direct imports, services for policy and repositories for persistence. Put instance authorization in page.tsx and repeat it in server procedures. Use ErrorWithCode in services, tRPC errors at router boundaries and English i18n keys for all UI copy. Split implementation by dependency order into reviewable PRs under 500 changed code lines and 10 code files each. Run Biome, relevant tests and yarn type-check:ci --force before pushing. No constitution exception is required.

## Project Structure

### Documentation

[Research decisions](research.md) resolve mail identity, parsing, entitlement and retry behavior. [Data model](data-model.md) defines durable state and indexes. [Interface contracts](contracts/booking-replies.md) specify ingress, commands, relay and UI behavior. [Quickstart](quickstart.md) exercises these boundaries after implementation.

### Source code and integration sequence

| Slice | Repository entry points and planned changes |
|---|---|
| Schema and feature gate (FR-001, 015) | Add additive migrations in packages/prisma and flag registration in packages/features/flags/config.ts. Gate on instance flag AND configured inbound domain AND organizer preference AND event preference. Omit feature headers when disabled and restore existing outgoing behavior. |
| Outgoing identity (FR-001–002) | In packages/emails/email-manager.ts, templates/_base-email.ts and workflow-email-service.ts, carry booking identity to final header construction, including apps/web/app/api/cron/bookingReminder. Preserve configured From and SMTP. Register RFC references before dispatch. Decorate subjects once. |
| Durable intake (FR-002–004, 012–014) | Add source routes under apps/web/app/api/booking-replies and services/repositories under packages/features/bookings. Queue receipt IDs through packages/features/tasker/tasks/index.ts. Use worker leases, delayed retries and durable work discovery. Classify automation before sending anything. |
| Audience and fan-out (FR-008–012) | Resolve Booking.user, verified secondary emails, Attendee and BookingSeat from the matched row. Use EventType.seatsShowAttendees, explicit private target and recorded recipient access to generate audience and individualized cards. Share projection across mail, list count and detail reads. |
| Booking actions and history (FR-005–008) | Adapt packages/features/bookings/lib/handleCancelBooking.ts with actor/seat scope. Extract decision orchestration from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts, preserving both acceptance and rejection paths. Extend packages/features/booking-audit/lib/types/actionSource.ts and history projection for EMAIL_REPLY and per-command results. Ensure exactly one outcome even when the normal action emits its own audit event. |
| Product surfaces (FR-009, 015–016) | Extend apps/web/modules/bookings/components/BookingDetailsSheet.tsx, apps/web/components/booking/BookingListItem.tsx and apps/web/modules/bookings/views/bookings-single-view.tsx. Wire settings through apps/web/modules/settings/my-account/general-view.tsx and apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx. Add protected admin page beside existing settings admin pages and procedures in packages/trpc/server/routers/viewer/admin. Add strings in packages/i18n/locales/en/common.json. |
| Operations (FR-016–017) | Schedule retention and work recovery through existing cron conventions. Record metadata-only outcomes and aggregates. Monitor delays, exhausted retries, unknown handoffs and bounce counts. |

For a final-seat cancellation, resolve the seat before selecting the whole-booking effects that the existing action uses. Never infer a series cancellation from an email. For multi-seat paid events, prove the refundable amount for that seat before mutation. A second command on a decided or ended booking gets a private explanation. Use atomic state preconditions for concurrent web and inbox actions.

### Measurement and release

Report adoption for a fixed cohort by booking creation date: distinct bookings with at least one accepted human reply divided by all bookings in the cohort, and logical human inbound replies per 100 cohort bookings. Group decisions by completion date and compute successful EMAIL_REPLY cancellations or confirmations divided by all successful actions of the same kind and scope. Avoid counting retries and web confirmation of an inbox challenge twice. Report hourly inbound receipt volume by actual provider, distinct human replies by route, unmatched share, processing failures, accepted relays and bounces. Exclude ignored automation from the beta unmatched denominator; count ambiguous destinations as unmatched. Suppress division for empty cohorts.

Deploy additive schema first and retain compatibility with old senders. Start the demo flag off on January 25, 2027. Open the four-partner beta February 22. Review paid and seated journeys March 15, with fewer than 2% of non-automated beta replies unmatched. Gate April 5 v6.5 GA on the specification's four-source delivery, privacy, action parity and partner criteria. Enable by default only where a domain is configured. To roll back, turn off the flag, recheck it in pending workers before acting or sending, and return generic closure for old addresses.
