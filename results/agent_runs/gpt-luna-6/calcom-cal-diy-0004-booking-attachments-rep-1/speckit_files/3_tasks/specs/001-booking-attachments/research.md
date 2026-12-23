# Research: Booking Attachments

## Decisions

### Persist attachment metadata in a feature-owned Prisma model

**Decision**: Add normalized booking-file/resource metadata records rather than putting file state or storage URLs into `Booking.responses` or `Booking.customInputs`. Keep the Attachments question configuration in the existing JSON-backed booking-field definition and extend its field schema/configuration.

**Rationale**: The repository stores `EventType.bookingFields` and booking responses as JSON, and the form builder centralizes field types and response validation. However, durable file numbering, status transitions, uploader attribution, retention, storage reports, authorization, and resource snapshots need queryable records. Existing question UI is in `packages/features/form-builder` and `apps/web/modules/event-types`; public booking fields are rendered through `BookEventForm/BookingFields.tsx`.

**Alternatives considered**: Store file metadata in booking responses (does not support safe retention, querying, lifecycle updates, or source/resource copy semantics); introduce a second bespoke question editor (duplicates the existing editor and validation path).

### Use a private object store behind a feature-owned adapter

**Decision**: Keep original bytes in private deployment-configured S3-compatible object storage, accessed through the AWS SDK for JavaScript v3 S3 client behind a feature-owned storage interface. Configure endpoint, region, bucket, and credentials per deployment. Store only opaque object keys and metadata in PostgreSQL.

**Rationale**: The repository has avatar/logo upload helpers but no reusable private document store. Avatar upload transforms image data and returns an externally addressable URL, which conflicts with exact-byte preservation and booking-scoped authorization. PostgreSQL file-byte columns and public object URLs are poor fits for streaming, access control, and retention. The S3 API supports both hosted object stores and self-hosted compatible endpoints; an adapter keeps domain code vendor-neutral. The repository's dependency-change rule applies before adding the SDK if it is not already present.

**Alternatives considered**: Reuse avatar storage (wrong privacy and byte-preservation model); put bytes in booking rows (large database values, poor streaming); implement the S3 signing/protocol from scratch (unnecessary protocol/security surface); couple domain services directly to an S3 SDK (harder to configure and test across deployments).

### Authorize each delivery using the booking link or host membership

**Decision**: Keep objects private and expose booking-aware file operations. An attendee's booking URL is the bearer credential; each attendee operation verifies it maps to the requested booking/seat. Host operations verify organizer or assigned-host access. Use authenticated streaming or a short-lived URL created only after authorization. File number is an identifier only.

**Rationale**: The public booking detail route already resolves booking and seat UIDs, while existing host details have signed-in access. The spec explicitly prohibits access by file number alone and restricts admins from reading content solely because of their role.

**Alternatives considered**: Public or stable signed URLs embedded in metadata (forwardable and difficult to revoke); admin access through host download routes (violates the metadata-only privacy boundary).

### Upload early through expiring upload intents; import links asynchronously

**Decision**: Mint opaque, short-lived upload intents scoped to event type/question and attendee context; upload bytes before booking confirmation and claim the staged item when the booking is created. Delete unclaimed objects after 24 hours. Queue link retrieval after booking creation and expose pending/ready/failed states.

**Rationale**: The form must begin file transfer before confirmation, while link failures must not block an otherwise valid booking. This avoids holding the booking request open for third-party downloads and lets the failure status be recorded on the created booking.

**Alternatives considered**: Upload all bytes in the booking-create request (delays confirmation and risks request/body limits); synchronously fetch external links before confirming (third-party latency or failure can block booking); persist a client-provided object URL (untrusted and not verifiably claimable).

### Validate link retrieval as SSRF-sensitive streaming

**Decision**: Resolve supported provider links with provider-specific download handling; for generic allowed URLs, use `validateUrlForSSRF` before requesting and validate every redirect target. Enforce timeouts, maximum bytes, supported file extension, and safe handling of credentials. Use the repository's self-hosted link policy, but always block cloud metadata endpoints.

**Rationale**: `packages/lib/ssrfProtection.ts` provides asynchronous DNS-aware checks and blocks metadata endpoints. `validateUrlForSSRFSync` explicitly skips DNS checks and is unsuitable for server-side retrieval. Redirect handling and byte limits must be enforced by the downloader, not inferred from the original URL or `Content-Length` alone.

**Alternatives considered**: Trust the submitted URL or only its first response (permits SSRF through DNS changes/redirects); use sync URL validation (does not protect against DNS rebinding); provider-only imports (would not meet the spec's permitted self-hosted links).

### Extend shared booking communication data

**Decision**: Add an authorized file summary to the shared booking/`CalendarEvent` data assembled for booking emails and calendar descriptions. Extend booking webhook data fetch/builders with metadata-only attachment DTOs and an attachment-changed event, while keeping file content behind booking-aware links.

**Rationale**: Booking email/SMS work is assembled in `packages/features/bookings/lib/tasker`, and `CalendarEventBuilder` is reused across email/calendar/webhook workflows. Webhooks use a fetcher plus versioned payload builders; parallel per-template queries would cause inconsistent lists. The public API and embedded booking components remain excluded per FR-025.

**Alternatives considered**: Query files separately inside each email template (repeated authorization and inconsistent formatting); expose storage URLs directly in webhook payloads (breaks privacy); modify only one versioned webhook builder (payload versions would diverge).

### Use the global feature flag and a separate instance setting

**Decision**: Add a typed global release/kill-switch flag for feature availability. Persist maximum file size in a dedicated singleton instance settings record and expose it in the instance admin UI.

**Rationale**: `packages/features/flags/config.ts` and the database-backed flag service support boolean flags, but no general numeric application setting was found. The requested limit must be configurable by the operator, so it should not be encoded as a boolean or process-only constant.

**Alternatives considered**: Use a boolean flag for both controls (cannot represent a limit); environment variable only (not an operator-editable admin setting); add arbitrary flag variants (wider change to the global feature-flag model for one numeric value).

### Use a feature-owned attachment audit trail and idempotent cleanup

**Decision**: Persist attachment add/replace/remove/reuse events with the actor email in a feature-owned audit table, and surface them in booking history. Run an authenticated cron cleanup service for 24-hour orphan uploads and booking retention.

**Rationale**: The current booking audit queue is organization-scoped and cannot alone satisfy history for every booking. Existing app cron endpoints authenticate with `CRON_API_KEY` or `CRON_SECRET` and instantiate a repository/service. Explicit expiries and idempotent deletion make object-store retries safe.

**Alternatives considered**: Rely only on booking audit (misses non-organization bookings); rely on object-store lifecycle configuration alone (cannot apply booking end/cancellation semantics or keep metadata/report counts aligned); synchronous cleanup during booking reads (unreliable and adds request latency).

## Repository Patterns Consulted

- Booking form and question model: `packages/features/form-builder/fieldTypes.ts`, `packages/features/form-builder/schema.ts`, `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`, and `apps/web/modules/bookings/components/BookEventForm/BookingFields.tsx`.
- Booking create and link access: `apps/web/pages/api/book/event.ts`, `packages/features/bookings/lib/handleNewBooking`, and `apps/web/modules/bookings/views/bookings-single-view.getServerSideProps.tsx`.
- Host booking details: `apps/web/modules/bookings/components/BookingDetailsSheet.tsx`.
- Shared communications: `packages/features/CalendarEventBuilder.ts`, `packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`, and `packages/emails/src/templates`.
- Webhook architecture: `packages/features/webhooks/lib/service/data-fetchers/BookingWebhookDataFetcher.ts` and `packages/features/webhooks/lib/factory/versioned`.
- Feature flags: `packages/features/flags/config.ts` and `packages/features/flags`.
- SSRF protections: `packages/lib/ssrfProtection.ts` and `apps/web/app/api/logo/route.ts`.
- Cron cleanup: `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts`.
- The repository has no general private object storage service for booking documents; existing avatar upload is transformation-oriented and is not an appropriate implementation base.
