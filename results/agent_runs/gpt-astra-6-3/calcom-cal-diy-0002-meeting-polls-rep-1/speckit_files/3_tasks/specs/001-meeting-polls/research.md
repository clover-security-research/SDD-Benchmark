# Phase 0 research — Meeting Polls

## Booking boundary
**Decision** — Extract transaction-aware persistence from the creation path used by packages/features/bookings/lib/service/RegularBookingService.ts and cancellation in packages/features/bookings/lib/handleCancelBooking.ts. Commit the accepted Booking, attendees, poll transition, audit intent and durable delivery work together. Reuse normal effects via packages/features/tasker after commit.

**Rationale** — Booking.eventTypeId is nullable and idempotencyKey unique in packages/prisma/schema.prisma. A copied meeting can survive source deletion. A database commit gives a definitive reservation within the latency budget. Provider delivery is eventually consistent and must be monitored separately.

**Alternatives considered** — Calling the ordinary public booking endpoint would require live event configuration and risk exposing waivers. Holding locks across provider requests cannot make remote writes transactional.

## Concurrent allocation
**Decision** — Use PostgreSQL shared poll locks for claims, exclusive poll locks for configuration, closure and finalization, then lock participant and slot in that order. Recount after waiting under READ COMMITTED. Use unique constraints and persisted operation results.

**Rationale** — Both dimensions can race independently. Different families and slots can progress together. Use database wall time after waiting for locks.

**Alternatives considered** — Client counters race. One exclusive poll lock per claim would serialize the entire rush.

## Identity and presentation
**Decision** — Combine verified NextAuth email or opaque mailbox proof with current membership. Use the same server projection across publicViewer, App Router and WithEmbedSSR. Keep draft recovery separate from saved answers.

**Rationale** — Invitations create rows before the recipient arrives. A matching typed address cannot authorize edits. Role and visibility changes must affect the next request.

**Alternatives considered** — Client filtering exposes serialized data. Long-lived role claims outlive demotion. Third-party cookies alone fail in restricted embeds, so offer a first-party continuation.

## Calendar inputs
**Decision** — Use packages/lib/ssrfProtection.ts address checks, ipaddr.js and Node HTTPS with vetted connection addresses. Adapt ical.js parsing from packages/app-store/ics-feedcalendar/lib/CalendarService.ts in packages/lib. Use existing selected-calendar busy queries for account calendars.

**Rationale** — These dependencies already exist. Subscription URLs contain secrets. Validation must cover the actual socket and every redirect.

**Alternatives considered** — The stored feed integration retains credentials. Automatic redirects and separate DNS preflight cannot enforce destination policy.

## Operations and rollout
**Decision** — Seed an instance Feature through migration and fresh-install setup, preserve explicit overrides, and schedule authenticated minute sweeps following apps/web/app/api/cron/bookingReminder/route.ts. Use existing web qrcode for local rendering.

**Rationale** — Inactive tabs cannot enforce deadlines. Durable unique work keys tolerate overlapping runs. Local QR generation keeps links first party.

**Alternatives considered** — Browser timers miss deadlines. Remote QR generation discloses links. A seed-only flag misses upgrades.
