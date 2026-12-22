# Implementation Plan for Booking Replies

**Feature** `001-booking-replies` · **Date** 2026-12-09 · **Spec** [Booking Replies](spec.md)

## Summary

Add a booking-specific reply address and Conversation to Cal.diy. Normalize inbound email from four supported setups into a durable inbox. Resolve booking, sender authority and audience separately. Reuse booking services for eligible commands and the configured mail transport for recipient-specific relays. Add host and event preferences, operator setup and diagnostics, and rollout controls.

## Technical Context

| Area | Selection |
| --- | --- |
| Languages and runtime | Repository TypeScript and Node.js runtime, Yarn 4 and Turbo |
| Web and validation | Next.js App Router ingress, existing booking views, tRPC/Zod for authenticated procedures, existing translation catalog |
| Storage and delivery | Prisma/PostgreSQL for reply routes, conversations, diagnostics, command and delivery state. Existing Tasker cron and Nodemailer transport. |
| Tests | Scope Vitest to parser, provider fixtures, permission matrices, booking action parity and transactional integration cases. Browser/mailbox validation in [quickstart](quickstart.md). |
| Platform | Existing Cal.diy deployments, including self-host with Postfix or Exim behind authenticated HTTP ingress |
| Performance | Acknowledge after durable intake within provider deadlines, including Mailgun's 10 seconds. Target at least 95% eligible replies delivered and visible within two minutes in the trial. Measure queue age and worker/SMTP time separately. |
| Constraints | 10,000 characters, 50 relayed entries per booking per UTC day, three retries, latest 50 admin submissions in a 30-day window, no attachment delivery or new booking access |
| Rollout | Four configured partner cohorts from 2027-02-22. Configured instances default enabled at GA in v6.5 on 2027-04-05. |

## Constitution Check

The repository constitution contains template placeholders and defines no ratified gates. The initial check applies the supplied AGENTS.md guidance. Use Prisma selects, explicit types and direct imports, service-layer business rules, page-level permission checks, and translated copy. Treat the schema and cross-package proposal as planning output under this request. Carry the repo's implementation approval requirements into the implementation phase.

The post-design check passes under those constraints. The design reuses existing packages, queue and transport. Database changes are additive. Preserve existing action and notification behavior through shared services, with unique operation keys and a transactionally recorded effect schedule for commands. Keep review units below the repository's limits by sequencing schema/inbox, domain actions and audit, transport/providers, and UI/admin work. Validate the completed change with focused Vitest, Biome and `yarn type-check:ci --force`.

## Project Structure

| Existing path | Planned integration |
| --- | --- |
| `packages/prisma/schema.prisma` and `packages/prisma/migrations/` | Additive entities, flags/preferences and audit source |
| `packages/features/bookings/` | New reply-specific services and persistence under the booking feature. Reuse `lib/handleCancelBooking.ts`, `lib/handleConfirmation.ts` and booking access services. |
| `packages/features/booking-audit/` | Typed reply attempt records and authorized booking history projection |
| `packages/features/tasker/` and `apps/web/app/api/tasks/cron/route.ts` | Authenticated wake-up and due-work recovery, retries and retention |
| `packages/emails/email-manager.ts`, `packages/emails/templates/`, `apps/web/app/api/cron/bookingReminder/route.ts` | Booking email metadata, existing transport reuse, recipient projections and reminder coverage |
| `apps/web/app/api/` | Dedicated provider ingress with shared normalization contract |
| `packages/trpc/server/routers/viewer/bookings/` and `apps/web/modules/bookings/` | Shared booking action integration, host detail and public/seat view projections |
| `packages/trpc/server/routers/viewer/admin/` and `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/` | Operator diagnostics and setup |
| `packages/i18n/locales/en/common.json` | Conversation, preferences, notices and operator strings |

## Design sequence

1. Implement storage, enablement and reply header metadata. Inventory booking email producers, including reminders, reschedules, cancellations, workflows and per-seat variants. Preserve disabled mail behavior and existing booking links. Validate lazy initialization on historical bookings. Covers FR-001, FR-013 and FR-016.
2. Implement inbound adapters, durable acceptance, reference routing and plain-text extraction. Separate provider delivery identity, logical message identity and claimed sender. Filter automated traffic before scheduling effects. Covers FR-002, FR-003, FR-011, FR-012 and FR-015.
3. Extract and reuse action services with auditable operation IDs. Share lifecycle preconditions and existing cancellation/payment/seat rules with web actions. Ensure the action transition and effect intents commit together and give every effect a stable key. Reuse existing notification, calendar, refund, webhook and workflow integrations with idempotent dispatch or reconciliation. Covers FR-004 through FR-007 and FR-010.
4. Integrate Conversation permissions with the host details sheet and existing public/seat booking route. Use one server-side projection for UI, notices and each relay. Reserve the daily message quota atomically. Cover disablement while work is pending and concurrent submissions. Covers FR-008 through FR-011.
5. Add provider setup, feature controls, troubleshooting and measurement. Calculate reply adoption and command shares against distinct eligible bookings and existing completed-action counts over the same window. Report routing outcomes, source/hour volume, latency, terminal failures, sends and observable bounces with bounded labels. Validate beta and GA gates and the five success criteria. Covers FR-013 through FR-015.

## Design artifacts

- [Research and decisions](research.md)
- [Data model and processing states](data-model.md)
- [Inbound mail and provider contract](contracts/inbound-mail.md)
- [Conversation and settings contract](contracts/conversation.md)
- [Quickstart validation](quickstart.md)
