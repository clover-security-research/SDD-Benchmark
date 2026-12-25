# Phase 0 research — Meeting Polls

All planning choices below are resolved. Performance remains an acceptance test.

## Booking boundary

**Decision** — Extract a trusted snapshot input at the orchestration boundary of `packages/features/bookings/lib/service/RegularBookingService.ts`. Resolve the original owner, destination and conferencing server-side. Force free, accepted, availability-exempt scheduling only for authorized poll operations. Use EventManager, standard delivery and `packages/features/bookings/lib/handleCancelBooking.ts`.

**Rationale** — Skipping availability alone still leaves confirmation dependent on event settings. A source can disappear. Copy questions and location at creation and resolve provider access at booking time.

**Alternatives considered** — Mutating the source affects unrelated bookers. Direct Booking inserts omit calendar, notifications and audit.

## Contention and recovery

**Decision** — Use short PostgreSQL transactions with a poll row lock and durable operation records. Reserve capacity before external work. Use the unique Booking.idempotencyKey and a stable provider reference for reconciliation. Persist delivery work with success and dispatch through tasker.

**Rationale** — Different devices and workers must agree on the last place. An uncertain provider response requires reconciliation before retry. Measure actual provider latency separately and within the end-to-end target.

**Alternatives considered** — Process locks fail across replicas. Holding locks over calendar I/O serializes the rush. A queued response cannot count as confirmation.

## Identity and privacy

**Decision** — Exchange random one-use mailbox proofs for revocable poll sessions. Offer fresh recovery when a link has been consumed. Use a top-level return flow when third-party cookies are blocked. Project each response on the server.

**Rationale** — Verified account email or mailbox possession can restore a row. An email string cannot. Invite-only visitors get a challenge until verified.

**Alternatives considered** — Persistent role claims survive demotion. CSS masking exposes data in network responses. Public QR codes must contain only the unlisted URL.

## Calendar comparison

**Decision** — Use BusyTimesService in `packages/features/busyTimes/services/getBusyTimes.ts` for members and the existing ical.js dependency in packages/lib for feeds. Build a bounded Node HTTPS transport around the address policy in `packages/lib/ssrfProtection.ts`. Configure internal exceptions as operator-approved exact host, port and address pairs.

**Rationale** — DNS validation alone does not guarantee which address the socket uses. One-time processing avoids storing subscriptions. Expand recurrence only across proposed intervals with bounded work.

**Alternatives considered** — Browser fetching depends on provider CORS. Automatic redirects lose per-hop policy checks. Persistent sync retains secrets.

## Delivery and rollout

**Decision** — Use the web qrcode package, shared App Router poll view and embed route, boolean flags in packages/features/flags/config.ts, separate numeric settings, and authenticated cron plus tasker for reminders and closure. Use short periodic revision checks and immediate invalidation on local changes.

**Rationale** — Existing flag types are boolean. Server time enforces deadlines even during delayed cron runs. On re-enable process overdue deadlines once and skip stale reminders.

**Alternatives considered** — Client timers miss unattended polls. A separate embed API risks divergent privacy decisions. No new runtime dependency is planned.
