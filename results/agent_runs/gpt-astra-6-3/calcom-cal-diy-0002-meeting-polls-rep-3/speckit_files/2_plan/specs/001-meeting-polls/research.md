# Phase 0 research — Meeting Polls

## Booking boundary and latency

**Decision.** Extract the transaction body in `packages/features/bookings/lib/handleNewBooking/createBooking.ts` for use with a caller-owned Prisma transaction. Factor reusable post-booking operations from `packages/features/bookings/lib/service/RegularBookingService.ts`. Only an authorized poll service can construct a free, accepted, availability-exempt booking from the snapshot. Use nullable Booking.eventTypeId for standalone and detached polls. Keep the public booking input unchanged.

**Rationale.** Acceptance in PostgreSQL is the confirmation boundary. Calendar writes, conferencing, mail and webhooks can exceed the entire 300 ms budget. Persist delivery work atomically, provision conference and calendar before sending the result, and expose sync failures to managers for retry. A failed database write rolls back the entire decision. Reconcile ordinary cancellations through `packages/features/bookings/lib/handleCancelBooking.ts`.

**Alternatives considered.** Calling the public create endpoint then linking a booking leaves crash windows. Holding a database lock across provider requests serializes families behind network latency. External delivery requires provider deduplication or reconciliation of uncertain acknowledgements before replay.

## Identity and privacy

**Decision.** Resolve verified User.emailVerified or poll-specific opaque proofs on every request. Exchange personal secrets from a URL fragment by POST, strip the fragment immediately, and issue revocable hashed sessions. Require proof for any existing address. A manager-created record for an unverified address must never inherit a browser session from the manager.

**Rationale.** Email normalization handles races but proves no ownership. A role lookup inside each mutation makes demotion effective on already open pages.

**Alternatives considered.** Account-only access excludes families. Client filtering or a role stored in a long-lived token exposes private data. A browser blocking embedded cookies needs an in-memory poll proof exchanged from the personal link or a first-party verification handoff.

## Calendar comparison

**Decision.** Reuse ical.js in packages/lib and timezone and recurrence handling from `packages/app-store/ics-feedcalendar/lib/CalendarService.ts`. Isolate one-time retrieval from stored credentials. Extend the checks in `packages/lib/ssrfProtection.ts` locally for approved destinations. Use getBusyCalendarTimes in `packages/features/calendars/lib/CalendarManager.ts` for the signed-in respondent.

**Rationale.** The feed integration reads whole bodies and follows redirects. Poll checks need bounded streaming, explicit destination checks on every hop and no persistence. Parse in a terminable worker under the same deadline, limit occurrence expansion to proposal windows and fail on resource exhaustion.

**Alternatives considered.** Saving a feed integration violates one-time use. Browser fetch cannot reliably enforce transport policy or handle cross-origin feeds.

## Limits and time

**Decision.** Serialize creation on the owner and short writes on the poll. Count commitments under lock using indexed reads. Use database wall time after lock acquisition, UTC instants and IANA zones. Treat 3–10 proposals as guided defaults, allow other positive counts. Require complete booking answers from each selected attendee before confirmation, including manager-entered answers. If automation lacks required data, close and prompt manual completion.

**Rationale.** These choices preserve the stated standard workflow and required questions without guessing answers. A scheduled sheet consumes an open slot until closure or deadline.

**Alternatives considered.** Browser clocks and cron-only closure permit late saves. Unlocked counts permit overbooking. Per-slot locks alone miss the participant limit across columns.

## Web and deployment

**Decision.** Use static App Router routes alongside bookings/[status], WithEmbedSSR for the embed, the existing web qrcode library for printing and the global Feature switch via checkIfFeatureIsEnabledGlobally. Follow apps/web/app/api/cron/bookingReminder/route.ts for an authenticated minute sweep with durable jobs.

**Rationale.** A single server projection supports both renderers. Global controls must cover anonymous traffic and workers. A database sweep catches missed deadlines after downtime.

**Alternatives considered.** Per-user flags cannot disable saved links consistently. Client timers miss unattended polls. No new scheduler or dependency is needed.
