# Implementation Plan — Booking Replies

**Spec Kit branch** — `001-booking-replies` (detached Git checkout)  
**Date** — 2026-12-09  
**Input** — [Booking Replies specification](spec.md)

## Summary

Make booking emails replyable through stable booking-specific addresses, asynchronous verified intake and a shared Conversation view. Route ordinary messages through one audience policy and delegate authorized email commands to the same booking services as existing controls. Provide instance diagnostics and host and event-type overrides while preserving the configured outgoing mail setup.

## Technical Context

| Area | Design |
|---|---|
| Language and tooling | TypeScript, Node.js 22 CI baseline, Yarn 4.12 and Turbo |
| Dependencies | Next.js App Router, tRPC, Prisma/PostgreSQL, Zod, Nodemailer, existing feature flags and Tasker, Node crypto |
| Storage | Additive PostgreSQL records for routing, messages, diagnostic receipts, daily allowance and durable work. Existing Booking and BookingSeat are the canonical booking and seat entities. |
| Testing | Vitest with database integration where transactions matter, targeted Playwright or manual booking-page checks, staging mail-provider deliveries and existing booking action suites |
| Target platform | Existing Linux/container and self-hosted Next.js deployments with configured SMTP and an HTTPS or private MTA ingress |
| Project type | Existing Cal.diy web application and shared monorepo packages |
| Performance | Durable Mailgun acknowledgement under 10 seconds. At least 95% of eligible replies appear and are sent within 60 seconds in normal operation. Track queue delay, fanout and transport separately. |
| Constraints | 10,000 code points of new text, zero retained attachments, 50 relayed messages per booking per UTC day, 30-day diagnostics, existing action and booking visibility, body-free application logs |
| Scale and scope | Four concurrently available inbound options, individual fanout for 20-seat workshops, legacy and current bookings, host and attendee Conversation, and instance administration |

## Constitution Check

The repository constitution is an unfilled template. The applicable engineering gates come from the supplied Cal.diy development guide.

| Gate | Before research | After design |
|---|---|---|
| Existing stack and layer boundaries | Use the web monorepo and existing actions. | Pass. Use selected Prisma fields, typed services for policy/work, and route/API adapters for authentication and validation. Preserve callers. |
| Data and permissions | Reuse existing booking and seat scope. | Pass. Check server-side permissions before projection, action or relay, use page-level settings guards, and keep secrets in server configuration. |
| Review and verification | Plan only, with implementation checks documented. | Pass for this step. Schema and coordinated package changes require the implementation-stage approvals in the development guide. Split implementation into small dependency-ordered changes. Use direct imports, type imports, English translations and Biome. |

## Project Structure

```text
specs/001-booking-replies/
├── plan.md
├── research.md
├── data-model.md
├── contracts/booking-replies.md
└── quickstart.md
```

| Existing location | Planned integration |
|---|---|
| `packages/prisma/schema.prisma` and `packages/prisma/migrations/` | Additive persistence and indexes. Leave existing bookings compatible with lazy initialization. |
| `packages/features/bookings/` | Add a booking-replies feature slice for application services, repositories, routing, sender and audience policy and operation orchestration. Share canonical action services. |
| `packages/features/tasker/` and `apps/web/app/api/tasks/` | Durable work registration, short-interval processing, retries and cleanup. |
| `packages/emails/email-manager.ts`, `packages/emails/templates/_base-email.ts`, `packages/lib/getReplyToHeader.ts` and booking workflow/reminder callers | Typed booking envelope decorator, stable outbound references and relay template. Preserve transport and unrelated templates. |
| `apps/web/app/api/` and `packages/trpc/server/routers/viewer/` | Provider intake handlers and protected host/admin procedures. Keep public Conversation reads behind existing booking page validation. |
| `apps/web/modules/bookings/components/BookingDetailsSheet.tsx` and `apps/web/modules/bookings/views/bookings-single-view.tsx` | Host and attendee Conversation surfaces. Apply permission checks before serialization, including direct page access. |
| `apps/web/modules/settings/my-account/general-view.tsx`, `apps/web/modules/event-types/components/tabs/advanced/EventAdvancedTab.tsx`, `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/` | Host preference, event type preference and instance-admin diagnostics/setup. Add English UI strings in `packages/i18n/locales/en/common.json`. |
| `packages/features/booking-audit/` and `packages/trpc/server/routers/viewer/bookings/confirm.handler.ts` | Email-reply actor and outcome auditing plus confirmation/decline extraction. Cancellation stays in `packages/features/bookings/lib/handleCancelBooking.ts`. |

Keep the orchestration in the bookings feature package and use existing deployment and web routes. No separate public booking action API is needed.

## Implementation design

1. **Persistence and outbound integration (FR-001–002, FR-014).** Add schema and default-on preference semantics behind the off-by-default rollout flag. At send time, resolve the actual booking, decorate its subject and eligible Reply-To, and persist outgoing Message-ID mappings. Cover default and workflow reminders, request/decision mail, cancellations and reschedules for hosts, guests and attendees. Use the booking represented by the outgoing email when a reschedule creates a new booking row.
2. **Intake and worker (FR-002–003, FR-011–013).** Verify each adapter at the transport boundary, normalize only bounded fields, and commit the receipt and processing reference together. Detect automated messages before routing, parse new text before commands and use strict precedence across routing tiers. Process with leases and retry isolated transient work. Increment the UTC relay counter and persist recipient work transactionally.
3. **Actions and visibility (FR-004–010).** Resolve claimed sender, verified identity and exact scope independently. Serialize action eligibility with the canonical state update or guarded operation claim and checkpoint side effects so retries resume the same operation. Use a shared audience policy for history, fanout and feedback. Recheck pending status before sending organizer action links. Render text as escaped content and keep unverified attempts private. Display authorized action outcomes in Conversation and audit all resolved recognized attempts.
4. **Settings and observability (FR-014–016).** Reuse instance admin flag and protected settings patterns. Present selected provider setup plus recent bounded diagnostic metadata. Schedule daily deletion of records older than 30 days. Instrument normalized counters for distinct replied booking IDs, accepted conversation replies per 100 bookings created in the measurement cohort, email-reply cancellations and confirmations divided by all successful corresponding actions, routing method/unmatched, hourly inbound by provider, retries/terminal failures, sends, suppression and correlated bounces. Use consistent time windows. Keep raw sender addresses out of metric labels.
5. **Validate and stage rollout.** Verify action parity, seat isolation, duplicate and ambiguous outcomes, provider transitions, enablement, and the latency target. Use staging credentials and redacted diagnostics. Measure legitimate unmatched rate and first-attempt usability with design partners. Preserve 2027-02-22 beta and 2027-04-05 v6.5 GA targets.

## Complexity Tracking

No constitution exceptions. Durable work and an explicit audience policy address the retry/concurrency and visibility requirements. See [research decisions](research.md) for the SMTP ambiguity and trusted sender evidence constraints.
