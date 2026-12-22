# Meeting Polls research

## Architecture and settings

- **Decision** — Add a vertical slice under `packages/features/meeting-polls`, thin tRPC procedures and Next.js App Router pages, and PostgreSQL models in the existing Prisma package. Use operational features for instance switches and validated instance configuration for the two limits. Seed both switches on using an idempotent migration that preserves existing overrides.
- **Rationale** — The existing booking surfaces, feature repositories in `packages/features/flags`, and feature-seed migrations already establish these integration patterns. The branch label returned by setup is 001-meeting-polls and the worktree is detached.
- **Alternatives considered** — Standalone service, user flags, and API v2. Instance-wide settings and existing application entry points cover the required scope.

## Identity, lifecycle and visibility

- **Decision** — Normalize email with trim and case folding, preserve the display address, and enforce uniqueness in PostgreSQL. Store pending actions separately until proof, with durable invited rows created by managers. Redeem scoped, revocable personal link secrets into remembered sessions using secure cookies. Use 180 days for each issued personal credential and grant, capped by the source grant where applicable. Resolve the current role on every authorized request. Require the owner for publication because it updates their public profile. Co-organizers can duplicate into a private draft owned by the original owner, with ownership checks and that owner's open-poll quota enforced on publication.
- **Rationale** — Existing auth supplies verified account identity where available. Guest email verification and poll-bound sessions cover signed-out and cross-device use while keeping the shared slug separate from credentials. Projection in the service prevents private fields leaking through tRPC, server rendering, previews or embeds.
- **Alternatives considered** — Email-only row matching, client-side filtering, and embedding roles in tokens. These fail revocation or privacy requirements.

## Booking, concurrency and delivery

- **Decision** — Use the existing regular booking and cancellation lifecycle with a server-internal poll adapter and durable operation keys. Add a transaction-aware persistence path so the accepted booking and poll state commit together. Dispatch booking side effects after commit using durable, deduplicated work. Reuse existing conferencing, provider and integration adapters. Group deliveries for Hidden and Anonymous use single-recipient messages and calendar representations that do not disclose other guests, while the internal booking retains the complete attendee set.
- **Rationale** — The existing booking flow owns the booking lifecycle and provider integrations. Availability and payment overrides require explicit service-only authorization. Database invariants and deterministic booking identities handle races and retries independently of worker delivery.
- **Alternatives considered** — Public booking calls, independent poll appointments, provider calls while holding row locks, and a shared invitation containing the complete attendee list. These compromise consistency, latency or privacy.

## Deadline processing and reporting

- **Decision** — Use PostgreSQL time for write-time eligibility. Schedule durable reminder and auto-finalization work through the existing tasker and cron infrastructure with deadline revision keys. Recheck eligibility and the feature switch in the worker. Report from poll lifecycle data, bounded outcome counters and timestamped committed claims. Send PII-free structured telemetry through existing application logging and analytics plumbing.
- **Rationale** — Existing task processing supports self-host deployments and retries. The write boundary must enforce deadlines even if the worker runs late.
- **Alternatives considered** — Request-triggered deadlines, in-process timers, and reporting on participant email or feed URLs. These fail unattended operation, restart safety or data minimization.

## Calendar checks

- **Decision** — Use the existing `node-ical` dependency to parse bounded content in memory and the calendar integrations to query connected-calendar busy intervals for the signed-in user's selected calendars. Put feed requests behind a server-only outbound policy that checks each hop, validates resolved destinations and binds the connection to an allowed address. Require explicit administrator approval for eligible private calendar destinations. Keep loopback, link-local metadata and local instance services denied regardless of approval. Apply a single ten-second budget and a streamed 5 MB ceiling across redirects and parsing.
- **Rationale** — This keeps scheduling data temporary and restricts server egress. Use busy intervals, including supported recurring events, with half-open overlap semantics. Return only suggested votes and safe diagnostics.
- **Alternatives considered** — Browser-only retrieval, a persistent subscription, and direct parser URL fetching. Browser CORS reduces provider coverage, and direct fetching or persistence forfeits the required controls.

## Integration details

- **Decision** — Share transaction-aware persistence with `packages/features/bookings/lib/handleNewBooking/createBooking.ts` and reuse trusted availability and event-limit bypasses in `RegularBookingService.ts`. Preserve direct cancellation through `handleCancelBooking.ts` and both webhook payload paths. Carry explicit privacy through create, update and cancel calendar events. For providers without safe guest isolation, use an organizer-only provider event and individual attendee invitations with stable calendar identifiers.
- **Rationale** — Existing provider calls can finish after the booking commit or fail independently. Return durable accepted booking confirmation synchronously, and track provider delivery and reconciliation separately. Measure SC-003 against the non-mocked HTTP write path and verify actual provider visibility through separate integration checks. Record owner WEBAPP creation in booking audit and the actual delegate or system actor in poll activity.
- **Alternatives considered** — Provider-specific booking implementations and reusing existing seat privacy implicitly. Seat behavior alone does not make recipient isolation reliable across providers and email renderers.

- **Decision** — Extend the existing tasker registry and reconcile due work via `apps/web/app/api/tasks/cron/route.ts`. Reuse the calendar overlay authorization pattern and `CalendarManager` for connected calendars. Use logger and existing metrics plumbing for redacted operational measurements.
- **Rationale** — These paths support self-hosted operation. The webhook-focused `packages/lib/ssrfProtection.ts` does not establish the strict calendar transport boundary required here.
- **Alternatives considered** — Adding a mandatory hosted scheduler and reusing webhook URL validation without strengthening the transport checks.

- **Decision** — Serve public and embed surfaces from the same participant projection. If iframe storage is unavailable, open verification in a first-party context and allow continuation at the top-level poll.
- **Rationale** — The existing `WithEmbedSSR` wrapper supports embedding, while session storage availability depends on the browser.
- **Alternatives considered** — Putting a personal link in embed markup or passing a role assertion from a parent frame. Both would weaken credential isolation.
