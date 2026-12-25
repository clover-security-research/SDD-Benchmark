# Phase 0 research and decisions

## Booking boundary

**Decision** — Extend eventTypeBookingFields in packages/prisma/zod-utils and the bookingFieldsManager in packages/features/eventtypes/lib. Send a separate validated attachment envelope. Snapshot question policy at creation.

**Rationale** — Generic answers flow to many recipients. Keeping claims and remote addresses separate limits disclosure. Under packages/features/bookings/lib, handleNewBooking/createBooking.ts has a transaction, but service/RegularBookingService.ts creates the first seat separately and handleSeats/handleSeats.ts handles joins. Finalization must cover each boundary.

**Alternatives considered** — A post-email listener misses pending payment and approval. Replaying one claim per recurring occurrence breaks single use.

## Storage and identity

**Decision** — Choose private PostgreSQL byte chunks by default for zero setup across web and worker replicas. Offer private S3-compatible storage through an optional adapter using the official client, subject to dependency approval during implementation. Use immutable shared bytes with independent file records.

**Rationale** — Shared workbooks avoid duplicate writes. Chunks bound memory and allow streaming with Prisma. Physical and logical usage need separate accounting.

**Alternatives considered** — Local disk needs persistent shared volumes. Public object URLs prevent immediate revocation. Inline booking JSON inflates every booking read.

## Access

**Decision** — Resolve ordinary UID or BookingSeat.referenceUid server-side, independently check real host identity and deny impersonation. Adapt packages/features/auth/lib/verifyCodeUnAuthenticated.ts verification flow with a distinct reuse purpose and short-lived server grant. Use a sandboxed viewer and force unsafe formats to download.

**Rationale** — A typed email, session UID for seated events or sequential number proves no private entitlement. A booking link proves access but cannot prove authorship.

**Alternatives considered** — Account-only access excludes guests. Inline same-origin SVG exposes active content. Treat the submitting attendee as contributor on creation. For later guest additions or replacements verify the claimed participant mailbox for reuse eligibility, otherwise mark authorship unverified and disallow reuse of those versions.

## Imports and delivery

**Decision** — Use packages/features/tasker with durable database work records and prompt dispatch. Apply packages/lib/ssrfProtection.ts validateUrlForSSRF on each hop, preserving configured self-hosted behavior. Require an approved subscription and configured signing secret for attachment payloads.

**Rationale** — InternalTasker needs a scheduled processor. A slow cron alone cannot meet the email deadline. Existing sendPayload can fall back to no-secret-provided. Explicit signing checks prevent distributing delegated links through that path.

**Alternatives considered** — Synchronous fetch delays confirmation. Automatic redirects skip destination checks. A fixed email delay wastes time for ready bookings. Use a due-time worker plus immediate completion signals.

## Product defaults

**Decision** — Interpret 25 MB as 25,000,000 bytes, use UTC elapsed days and measure the email wait from each creation, join or reschedule. Treat a ready reused copy as a completed submission. Keep failed slots until corrected or removed.

**Rationale** — These choices give deterministic boundaries across time zones and prevent retries exceeding limits.

**Alternatives considered** — Calendar-day rounding may shorten retention. Releasing failed slots can make correction impossible at capacity.
