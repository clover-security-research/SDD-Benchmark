# Research: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

This file records the decisions taken in the planning step. Nobody was available to answer questions, so each open point was decided here with the reasoning shown. Reviewers should confirm the decisions marked **Confirm** before merge. Nothing in this file was checked against the source PRD, which is not in the repository.

## Codebase findings that constrain the design

- **No file storage exists.** `grep` finds no S3 client and no upload store. Avatars are fetched from URLs (`packages/features/auth/signup/utils/prefillAvatar.ts`). The feature therefore introduces storage from scratch.
- **Booking field types are a Zod enum** (`fieldTypeEnum` in `packages/prisma/zod-utils.ts`, around line 892), with per-type config in `packages/features/form-builder/fieldTypes.ts`. It is not a Prisma enum, so a new value needs no migration.
- **SSRF rules** (`packages/lib/ssrfProtection.ts`, `validateUrlCore`): cloud metadata hosts are always blocked. Self-hosted instances (`IS_SELF_HOSTED`) allow HTTP and private IPs and restrict only the protocol. Cloud instances require HTTPS and block private ranges. `validateUrlForSSRF` (async) adds DNS-rebinding checks. `validateUrlForSSRFSync` is for Zod schemas only.
- **Webhook signing** (`packages/features/webhooks/lib/sendPayload.ts`): `createWebhookSignature` is HMAC-SHA256 over the body, keyed by the webhook secret.
- **Tasker** (`packages/features/tasker`): `InternalTasker` runs from a cron that fires every minute and takes up to 100 tasks per run. Retries default to 3 attempts. Task types are registered in `packages/features/tasker/tasks/index.ts`, with retry settings in `tasksConfig`.
- **Cron pattern**: `apps/web/app/api/cron/calendar-subscriptions-cleanup/route.ts` authenticates with `CRON_API_KEY` or `Bearer CRON_SECRET`.
- **Rate limiting**: `checkRateLimitAndThrowError` (`packages/lib/checkRateLimitAndThrowError.ts`) throws `HttpError` 429.
- **Audit**: `BookingAudit` with `BookingAuditAction` (`schema.prisma`, around line 2396) and `AuditActor`. Consumers live in `packages/features/booking-audit` and the `bookingAudit` task.
- **Feature flags**: `Feature` model (`schema.prisma`, line 1369). `FeaturesRepository.checkIfFeatureIsEnabledGlobally(slug)` checks them. Seed migrations use `ON CONFLICT ("slug") DO NOTHING`.
- **Webhook triggers** are the `WebhookTriggerEvents` enum (`schema.prisma`, line 1120). Payload builders are versioned under `packages/features/webhooks/lib/factory/versioned/`.

---

## Decision 1: Schema changes in PR 1 (Confirm)

- **Decision**: Add `BookingAttachment`, `BookingAttachmentBlob`, two enums for source and status, a Postgres sequence for file numbers, and the new `WebhookTriggerEvents` and `BookingAuditAction` values. Put the schema change in the first PR, with its migration.
- **Rationale**: Every later PR depends on these tables. A single schema PR gives reviewers one place to check the data model.
- **Alternatives considered**: Adding tables per PR. Rejected because each migration would need to be revised later. CLAUDE.md lists `schema.prisma` changes under "Ask first", so the change is marked for confirmation rather than assumed approved.

## Decision 2: External object store deferred (Confirm)

- **Decision**: Ship the `BlobStorage` port and the Postgres adapter (`PrismaBlobStorage`) in this release. Do not implement the external object-store adapter in this plan. Its design is fixed by the port: `put`, `get`, `delete`, `size`.
- **Rationale**: FR-031 requires an external store as an option. Any S3-compatible adapter needs an SDK dependency, and CLAUDE.md requires approval for new dependencies. The default meets the "no extra setup" requirement without a dependency.
- **Alternatives considered**: (a) Implement S3 now with `@aws-sdk/client-s3`. Rejected until a dependency is approved. (b) Local disk as default. Rejected because it breaks on multi-instance and serverless hosting, and the cloud product runs in that mode.
- **Impact**: FR-031 is met only for the default store until the adapter is approved. The spec's "operator chooses external store" path is open.

## Decision 3: Bytes in Postgres `bytea`, metadata separate

- **Decision**: Store bytes in `BookingAttachmentBlob.bytes` (`Bytes`/`bytea`). Keep metadata in `BookingAttachment`, which points at the blob by id. Listing selects metadata only.
- **Rationale**: Zero setup. Backups and deletes stay in one system. Listing never reads bytes, which keeps the `select` rule and keeps queries cheap. The 25 MB limit keeps rows within practical `bytea` size.
- **Alternatives considered**: Local filesystem (rejected: multi-instance and serverless). Storing bytes on the metadata row (rejected: loads bytes on every list query).
- **Risk**: Database size and backup size grow with usage. Retention (FR-029) bounds this. Recorded for operators in quickstart.md.

## Decision 4: Uploads staged, numbered only when claimed

- **Decision**: `POST /api/booking-attachments/stage` (multipart) writes a `BookingAttachment` row with `status = STAGED`, `bookingId = NULL` and `number = NULL`, plus its blob. It returns an opaque staged id (128-bit random, stored hashed). A daily cleanup deletes staged rows older than 24 hours (FR-005).
- **Rationale**: FR-005 says an unclaimed file must never get a number. A null number until claim meets that without a separate staging table.
- **Alternatives considered**: A separate `BookingAttachmentStaging` table. Rejected as an extra table with the same columns. Assigning numbers at staging. Rejected because it breaks FR-005.

## Decision 5: Claim is a conditional update inside the booking transaction

- **Decision**: On booking creation, claim each staged id with one conditional update: `UPDATE ... SET bookingId = ?, number = nextval(...), status = READY WHERE id = ? AND status = STAGED AND bookingId IS NULL`. The booking creation fails if the claim count does not match the requested ids.
- **Rationale**: The conditional update makes a double submit safe (spec edge case). Two requests claiming the same staged id cannot both succeed, so no file attaches twice. The sequence call sits inside the transaction, so a rolled-back booking consumes a number, which the spec allows (numbers are unique, not contiguous).
- **Alternatives considered**: Read-then-write with an application lock. Rejected because it is racy across instances.

## Decision 6: File numbers from a Postgres sequence

- **Decision**: `CREATE SEQUENCE booking_attachment_number_seq`. Display as `F-<n>` (`fileNumber.ts`). Store the integer in `number` with a unique index.
- **Rationale**: One instance-wide sequence matches FR-011. Sequences never reuse values, even after deletion.
- **Alternatives considered**: `MAX(number) + 1`. Rejected because it races and can reuse a value after a deletion.

## Decision 7: Link import in-process, with a Tasker fallback

- **Decision**: After the booking commits, `LinkImportService` fetches each `PENDING_IMPORT` link in-process. Each hop is checked with `validateUrlForSSRF`. Requests time out at 60 seconds and stop at 25 MB. Booking emails wait up to 90 seconds in total for imports to settle (`Promise.race` against a poll of the rows). Any import still pending after that is enqueued as a `bookingAttachmentImport` Tasker task, which retries it.
- **Rationale**: FR-010 wants emails to wait for imports, and the InternalTasker runs once a minute (`packages/features/tasker/README.md`). Pure Tasker would delay the first email by up to a minute. The fallback keeps imports from being lost when a process restarts mid-import.
- **Alternatives considered**: Tasker only. Rejected because of the cron delay above. In-process only. Rejected because a restart would drop imports.
- **Confirm**: Emails wait up to 90 seconds for a slow link. That is what FR-010 asks for, but it makes the booking response slower when a link is slow.

## Decision 8: SSRF rules for link imports

- **Decision**: Reuse `validateUrlForSSRF` for the initial URL and for every redirect hop, not the sync variant. Allow redirects up to 5 hops. Use the same URL rules as webhook subscribers, as FR-007 requires, which means the self-hosted private-network allowance applies to self-hosted instances only.
- **Rationale**: Redirect targets are attacker-controlled, so each one must be checked. The async variant resists DNS rebinding. The sync variant does not, so it is not enough at fetch time.
- **Alternatives considered**: Following redirects automatically with `fetch` and validating only the first URL. Rejected because a redirect to `169.254.169.254` would pass.
- **Note**: The 5-hop limit is a choice, not from the spec. It is recorded here.

## Decision 9: Share-link conversion

- **Decision**: `shareLinks.ts` converts these forms to direct-download URLs before fetching. Google Drive `/file/d/<id>/view` and `open?id=` become `uc?export=download&id=<id>`. Dropbox `?dl=0` becomes `?dl=1`. OneDrive and Box share links are converted to their documented direct-download forms. Anything else is fetched as given (FR-006).
- **Rationale**: The conversion is pure string work, so it is easy to test and needs no network call. Unknown forms fall through, as FR-006 says.
- **Alternatives considered**: Calling provider APIs. Rejected: they need OAuth and add dependencies.
- **Risk**: Provider URL formats change. SC-006 (90% first-attempt success) must be measured per provider after launch. Each provider's conversion needs test fixtures.

## Decision 10: Inline display rule and response headers

- **Decision**: The content type comes from the server-side extension map in `fileTypes.ts`, never from the uploader or the remote server. Only PDF, PNG, JPEG, GIF and WebP are displayed inline. Every other type, including SVG, HTML and ZIP, is served with `Content-Disposition: attachment`. All responses set `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox`, `Cache-Control: private, no-store`, and an RFC 5987 encoded file name.
- **Rationale**: FR-016 forbids using the browser-sent type to decide display, and forbids inline SVG and HTML. Deriving the type from the extension and sending `nosniff` closes the gap where a browser guesses differently.
- **Alternatives considered**: Trusting `File.type`. Rejected by FR-016. Allowing SVG inline with a sandbox CSP. Rejected: the spec forbids it and the risk is not worth the preview.

## Decision 11: File-name sanitizing

- **Decision**: `fileName.ts` strips path separators and control characters, collapses whitespace, caps length, and falls back to the last URL path segment, then to `file`. The extension is kept only if it is on the allowlist. Remote names are sanitized before storage, not only before display.
- **Rationale**: Edge case in the spec. Sanitizing once, at storage, means every later use (download header, email, calendar description) is safe.
- **Alternatives considered**: Sanitizing only on output. Rejected because emails and calendar text would each need their own rule.

## Decision 12: Field value shape in booking responses

- **Decision**: The `attachments` question's entry in `Booking.responses` stores only a count of attached items, plus the question label. Staged ids and link URLs travel as separate fields of the booking create request (`attachmentStagedIds`, `attachmentLinks`) and are validated in the service. Links are not written to `responses`.
- **Rationale**: `responses` feeds webhook payloads, the existing custom-input emails and the bookings list. Putting URLs there would expose them through paths that do not check access (FR-015). Counts are safe there.
- **Alternatives considered**: Storing staged ids in `responses`. Rejected because they would leak through those paths. Storing links in `responses`. Rejected for the same reason.

## Decision 13: Resources copied per booking, with blob reuse

- **Decision**: A resource is a `BookingAttachment` with `source = EVENT_TYPE_RESOURCE`, `eventTypeId` set, and `bookingId = NULL`. When a booking is created, each resource is copied as a new `BookingAttachment` row bound to the booking, with a new file number, pointing at the same blob. Blob bytes are deleted only when no attachment row references the blob.
- **Rationale**: FR-021 needs a copy per booking, and FR-011 needs a new number per stored file. Sharing the blob avoids storing 5 files again for every booking. The reference rule keeps retention correct.
- **Alternatives considered**: Copying bytes. Rejected: 5 × 25 MB per booking. Referencing the resource row from bookings. Rejected: FR-021 says later changes must not alter existing bookings.

## Decision 14: Seat attribution and visibility

- **Decision**: Each attachment stores `uploaderEmail` and `attendeeId` (nullable). The seat-attendee view filters on the seat's own email plus `EVENT_TYPE_RESOURCE` rows. The host view returns all rows for the booking. The per-seat limit is counted by uploader email and booking.
- **Rationale**: FR-023 and FR-024 need per-seat attribution and filtering. Storing the uploader's email matches FR-013 and is needed after the attendee row changes.
- **Alternatives considered**: One booking-level list with client-side filtering. Rejected: the server would send other seats' files to the browser.

## Decision 15: Access control

- **Decision**: `GET /api/booking-attachments/[number]?booking=<uid>` returns the file only when the attachment's `bookingId` matches the booking whose uid is given. A host session is checked by the service: the signed-in user is the booking organizer or an assigned host of the event type. Missing files, wrong-booking files and unauthorized requests return the same 404 body, so responses reveal nothing about a file. A request with a file number and no uid or session is refused.
- **Rationale**: FR-015, SC-007. The booking uid is the attendee's existing capability (spec Key Entities).
- **Alternatives considered**: Signed download URLs. Rejected for this release: more machinery, and the uid already serves the purpose the spec describes.

## Decision 16: Feature flag and rollout

- **Decision**: Seed `booking-attachments` as `OPERATIONAL`, `enabled = false`. Check it with `FeaturesRepository.checkIfFeatureIsEnabledGlobally`. Read paths stay on when the flag is off (existing files remain visible, FR-032). Write paths (stage, claim, replace, reuse, resource upload) are refused when it is off.
- **Rationale**: Matches the spec's edge case for the flag and the `data-prisma-feature-flags` rule.
- **Alternatives considered**: A per-team flag. Rejected for beta; the spec asks for a flag, not a team scope.

## Decision 17: Retention

- **Decision**: A daily route at `apps/web/app/api/cron/bookingAttachmentsCleanup/route.ts` deletes: staged rows older than 24 hours; attachments 90 days after booking end; attachments 30 days after cancellation or rejection; and blobs with no remaining attachment row. Resources stay until removed (FR-029).
- **Rationale**: Follows the existing cron pattern. The rules are fixed by FR-029.
- **Alternatives considered**: Tasker scheduled tasks. Rejected for consistency with the existing cleanup routes.

## Decision 18: Admin Storage section

- **Decision**: Add a Storage section on `settings/(admin-layout)/admin/users/[id]`. It shows the total size and a list of metadata for bookings the user organizes. It has a Delete action and no Open or Download control. The admin check is in `page.tsx`.
- **Rationale**: FR-030, SC-009. Metadata and delete only, as the spec decided.
- **Alternatives considered**: Read access for admins. Rejected by the spec's own decision.

## Decision 19: Webhook and audit outputs

- **Decision**: Add `BOOKING_ATTACHMENTS_CHANGED` to `WebhookTriggerEvents`. Add an optional `attachments` array to the `BOOKING_CREATED` and `BOOKING_RESCHEDULED` payloads, and to the new event. Each entry has number, name, size, content type and an attendee link. Sign the payload as other webhooks are (`createWebhookSignature`). Add `BookingAuditAction` values for add, replace, remove and reuse, with the actor's email (FR-028).
- **Rationale**: Matches FR-027 and FR-028. New fields are optional, so the change is not breaking (`api-no-breaking-changes`).
- **Confirm**: The enum changes need approval (CLAUDE.md "Ask first"), and they go in PR 8.

## Decision 20: Rate limits and request size

- **Decision**: Stage and import requests use `checkRateLimitAndThrowError` keyed by client IP, with a request-size cap enforced before reading the body (`Content-Length` plus a streamed limit). The exact thresholds are set in PR 2 and reviewed there.
- **Rationale**: FR-033. The spec does not give numbers, so the thresholds are left to PR 2 with a note.
- **Alternatives considered**: Per-email limits. Rejected: attendee emails are not verified (spec Assumptions).

## Decision 21: Emails and calendar output

- **Decision**: The calendar event description lists file numbers and names, with no links (FR-026). Emails list number, name, size and an Open link (FR-025). Attachments are never uploaded to Google or Microsoft calendars.
- **Rationale**: Spec Assumption on Zoom and Google Meet descriptions. Links in invites reach people who were never meant to see them.
- **Alternatives considered**: Adding links to calendars. Rejected by the spec's own decision.

## Decision 22: Out of scope in this plan

- API v2, platform atoms, Routing Forms, file previews beyond the inline list, per-user quotas, and in-app editing (spec Scope). No design here depends on them.
