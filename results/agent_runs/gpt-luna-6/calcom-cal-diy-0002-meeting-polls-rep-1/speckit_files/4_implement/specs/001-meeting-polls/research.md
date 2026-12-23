# Meeting Polls Research

## 1. Feature boundary and application integration

- **Decision**: Implement the poll domain in `packages/features/meeting-polls`, with Zod-validated tRPC handlers and Next.js pages in existing web route groups. Owner procedures use authenticated access and verify poll ownership or co-organizer grants. Participant procedures use narrowly scoped, opaque personal access tokens. The poll is available through the web UI and embed; no stable developer-facing REST or public API is added.
- **Rationale**: The repository separates feature services, persistence, tRPC routers, and Next.js experiences. The feature spec explicitly rules out an additional developer integration surface.
- **Alternatives considered**: A standalone application/service would duplicate Cal.diy authentication, page routing, and booking behavior. A public REST API would exceed the stated release scope.

Relevant patterns: `packages/features/bookings/`, `packages/trpc/server/routers/viewer/`, `apps/web/app/(use-page-wrapper)/(main-nav)/`, and `apps/web/app/(booking-page-wrapper)/`.

## 2. Booking creation, cancellation, and finalization

- **Decision**: Create poll bookings through `RegularBookingService.createBooking` and cancel sign-up bookings through the existing normal booking cancellation service. Store a unique poll-to-booking association and make finalization idempotent. Do not write `Booking` rows directly from poll code.
- **Rationale**: The regular booking service drives the existing calendar, email/SMS, webhook, activity/history, and audit pipeline. The cancellation service performs the corresponding cancellation behavior. Direct Prisma writes would bypass those effects.
- **Alternatives considered**: Directly creating or cancelling a booking in a poll repository was rejected because it would create a second incomplete booking lifecycle and violate normal notification/history expectations.

Relevant patterns: `packages/features/bookings/lib/service/RegularBookingService.ts`, `apps/web/pages/api/book/event.ts`, and `packages/features/bookings/lib/handleCancelBooking.ts`.

## 3. Capacity, participant limits, and idempotency

- **Decision**: Represent each successful sign-up claim separately from group-poll answers. Reserve capacity and participant claim allowance atomically in a short PostgreSQL transaction using conditional counter updates or row-level locks, then create the booking through the standard service. Give claim creation an idempotency key/state so retries cannot create another booking. If booking creation fails, release the reservation and expose a failed/unconfirmed state; never report a pending claim as confirmed. Run concurrent-claim tests against PostgreSQL.
- **Rationale**: Application-level “read count, then insert” checks race under concurrent requests. Database constraints and atomic updates are the enforcement boundary. Separating reservation from the booking side-effect pipeline avoids holding a database lock while calendar or email providers run.
- **Alternatives considered**: A preflight count without a lock or database constraint was rejected because it can overbook. Holding a serializable database transaction through all booking side effects was rejected because it increases lock duration and risks transaction conflicts/timeouts.

The 300 ms p95 target includes end-to-end claim confirmation, not only reservation. The booking path must be measured at the specified load; if the normal synchronous pipeline misses the target, implementation should preserve a durable pending state and use an idempotent background completion path without presenting the claim as booked before confirmation.

## 4. Participant identity, tokens, and visibility

- **Decision**: Normalize participant email with trim plus lowercase and enforce a per-poll unique constraint on `(pollId, normalizedEmail)`. Use opaque, high-entropy personal links and store only token hashes. A remembered browser uses its personal token; an existing participant arriving from another device via the plain poll URL must receive a personal access link at their email before an existing row can be changed. Derive signed-in participant identity from their account email. Apply visibility rules in service/query projections and never return other participants' email addresses to participant procedures.
- **Rationale**: Email normalization and single-row behavior are explicit requirements. A one-time email link preserves cross-device return while avoiding response takeover by someone who only knows an address. Token hashing limits the impact of database disclosure, while server-side projections avoid relying on client-side hiding for privacy.
- **Alternatives considered**: Matching on raw email was rejected because casing and whitespace would create duplicate rows. Allowing an existing row to be changed using only an entered email was rejected because email is an identifier, not proof of link possession. Fetching all participant fields and hiding addresses in the UI was rejected because it still exposes them in responses.

## 5. Calendar checking and SSRF controls

- **Decision**: Use the existing `ical.js` parser and connected-calendar integrations for signed-in users. Implement a dedicated ephemeral URL-check service for participant-provided subscriptions. Apply instance policy before fetching, disable redirects or revalidate every redirect target and resolved address, enforce protocol and destination restrictions, timeout and response-size limits, and return only overlap-derived answers plus a sanitized preview capped at 300 characters for parse failures. Do not persist or log the supplied URL or raw calendar body. Self-hosted private-network access must be explicitly administrator-authorized and narrowly scoped.
- **Rationale**: Existing connected calendar adapters handle authenticated provider calendars, but the ICS feed adapter fetches configured URLs directly and is not safe to reuse for untrusted user input. `validateUrlForSSRF` performs DNS resolution but allows DNS lookup failures; its self-hosted behavior is broad. The synchronous SSRF schema helper skips DNS checks, so none alone fully implements this feature's network policy.
- **Alternatives considered**: Reusing the ICS feed adapter was rejected because it is not designed for participant-controlled URLs. Relying only on `validateUrlForSSRF` was rejected because the current DNS-failure and self-hosted rules do not meet the feature's explicit requirements. Sending the URL to the browser was rejected because it would expose credentials and depend on CORS and the participant's network.

Relevant patterns: `packages/lib/ssrfProtection.ts`, `packages/features/calendar-subscription/`, `packages/features/calendars/lib/CalendarManager.ts`, and `packages/app-store/ics-feedcalendar/lib/CalendarService.ts` (parser reference only).

## 6. Notifications, recurring actions, administration, and localization

- **Decision**: Add poll-specific invitation/lifecycle email templates using existing email sender conventions; route resulting booking notices through the booking service. Use the existing background task/cron conventions for deadline reminders and automatic finalization. Add admin configuration for feature enablement, owner open-poll cap, participant cap, and permitted calendar-check policy; seed the feature enabled by default for new and upgraded installations. Add all UI copy to `packages/i18n/locales/en/common.json` and follow normal translation propagation.
- **Rationale**: The feature calls for invitation, promotion, finalization, and deadline messages, plus deployment-wide administration. Existing integrations provide established notification, scheduled-work, feature-setting, and translation patterns.
- **Alternatives considered**: Sending email inline from route handlers was rejected because it couples user requests to delivery and bypasses existing email conventions. Per-poll custom “Maybe” wording was rejected because the spec requires localization-standard wording.

## 7. Persistence and test strategy

- **Decision**: Use Prisma models/enums and a migration for poll state, with database uniqueness and claim reservation invariants. Keep domain logic in services, queries in repositories with explicit `select`, schemas next to tRPC handlers, Vitest unit/integration coverage, and Playwright coverage for public pages and embed behavior. Add no new dependencies for the planned functionality.
- **Rationale**: These choices match repository conventions and let correctness-critical rules be tested at service/database boundaries. Existing Prisma, Zod, `ical.js`, Vitest, and Playwright dependencies cover the needed work.
- **Alternatives considered**: An external poll database or new API service was rejected because the product requires native booking history, notifications, event-type integration, and administration in the existing installation.

All technical choices required by the plan are resolved; there are no remaining `NEEDS CLARIFICATION` items.
