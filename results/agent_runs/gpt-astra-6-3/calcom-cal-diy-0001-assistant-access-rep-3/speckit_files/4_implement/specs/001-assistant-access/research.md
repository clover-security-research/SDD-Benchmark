# Phase 0 research

All choices below use the checked-out application. The constitution is an unfilled template. The specification and AGENTS.md supply the applicable constraints.

## Identity and rollout

**Decision** — Register assistant-access in packages/features/flags/config.ts and seed a disabled Feature row. Use viewer/admin/toggleFeatureFlag.procedure.ts with an instance-admin check and exclude this slug from targeted assignments. Read global state directly for enforcement. Pass explicit grant context from each tab, keeping NextAuth identity unchanged.

**Rationale** — Feature has user overrides and the viewer router exposes unrelated privileged procedures. Neither an override nor an effective user substitution can safely represent cumulative calendar rights.

**Alternatives considered** — Session impersonation risks chaining and changes other tabs. A navigation-only check misses direct requests.

## Invitation and lifecycle

**Decision** — Serialize capacity changes per owner in PostgreSQL. Use a random opaque link and uniform zero-padded code, separate keyed lookup digests and encrypted code for owner display. Use shared persistent attempt counters per account and IP. Treat resend as rotation within the original reservation. Permit existing reserved seats to activate after count reduction, with rights capped and disclosed at claim.

**Rationale** — The accepting account can differ from the mailbox. Only activation establishes pair uniqueness. Reservations already count against the limit.

**Alternatives considered** — Email matching prevents alias joins. Unlocked counts race. Checking User.locked alone would revive relationships on unlock.

## Booking and availability

**Decision** — Extract common state transitions from packages/trpc/server/routers/viewer/bookings/confirm.handler.ts for all entry paths. Persist delegated activity alongside changes because packages/features/booking-audit/lib/service/BookingAuditTaskerProducerService.ts skips individual bookings. Reuse the working hours, overrides and busy calculation behind viewer.availability.user in apps/web/modules/troubleshooter/components/LargeCalendar.tsx with a separate server projection.

**Rationale** — Existing organizer callers need identical concurrency protections. The calendar component can render titles before any visual masking.

**Alternatives considered** — Copying organizer flows risks divergent rules. Client filtering leaks raw response fields.

## Delivery and reporting

**Decision** — Use PostgreSQL due rows with packages/features/tasker/tasks and a minute scheduler modeled on apps/web/app/api/cron/bookingReminder/route.ts. Extend packages/emails/email-manager.ts and templates under packages/emails. Carry attribution through packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts and trigger/notifications payload schemas. Use the existing timezone-aware date utilities for civil dates.

**Rationale** — A durable cursor survives downtime and clock changes. A fixed UTC schedule drifts. Synchronous sends couple provider failure to booking success.

**Alternatives considered** — Generic webhooks lack native formats. packages/lib/ssrfProtection.ts allows private addresses on self-hosted installations, so augment it with explicit operator policy and connection-time checks. Use built-in Node networking and crypto without new dependencies.
