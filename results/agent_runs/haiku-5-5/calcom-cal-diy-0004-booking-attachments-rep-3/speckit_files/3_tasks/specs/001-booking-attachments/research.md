# Research: Booking Attachments

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry records a decision, why it was made, and what else was considered. Decisions taken without a product owner available are marked **(decided by planner)**. Open items the product owner should confirm are listed under "Open items" at the end.

## Codebase facts that shaped the decisions

- `packages/prisma/schema.prisma`: `Booking` (line ~851) stores `responses Json?`, `uid`, `startTime`, `endTime`, `userPrimaryEmail`. `BookingSeat` (line ~1330) links a seat `Attendee` to a `Booking`. `Feature` (line ~1369) holds flags by `slug`. `WebhookTriggerEvents` enum (line ~1124) lists trigger events.
- There is **no** existing binary-file model (`Bytes`) and **no** existing S3 or object-store client in `packages/*` or `apps/web` source. The only S3 reference is an env comment in `.env.example` for Daily recordings.
- SSRF validation exists in `packages/lib/ssrfProtection.ts`: a sync check (`validateUrlForSSRFSync`, used by `packages/lib/zod/ssrfSafeUrl.ts`) and an async variant that resolves DNS. Webhook subscriber URLs are validated through `ssrfSafeUrlSchema` in `packages/trpc/server/routers/viewer/webhook/*.schema.ts`.
- Tasker: `packages/features/tasker/tasks/index.ts` maps `TaskTypes` to lazily imported handlers and holds `tasksConfig` (retry settings). The calendars feature has the full Tasker layer under `packages/features/calendars/lib/tasker/`.
- Cron: `apps/web/vercel.json` lists `crons` pointing at `apps/web/app/api/cron/*/route.ts` routes.
- Feature flags: `packages/features/flags/` (`features.repository.ts`), admin toggle at `packages/trpc/server/routers/viewer/admin/toggleFeatureFlag.handler.ts`.
- Field types: `packages/features/form-builder/fieldTypes.ts` configures every booking-form field type. `FieldType` comes from `@calcom/prisma/zod-utils`.
- Booking audit: `packages/features/booking-audit/` with action services under `lib/actions/`.
- Admin users: `apps/web/app/(use-page-wrapper)/settings/(admin-layout)/admin/users/[id]/edit/page.tsx`, with the sheet in `apps/web/modules/users/components/UserTable/EditSheet/EditUserSheet.tsx`.
- Booking page: `apps/web/app/(booking-page-wrapper)/[user]/booking/` and `booking-successful`.

---

## R-1. How a visitor proves access to a booking's files

- **Decision**: The booking `uid` (the booking link token already used in confirmation and reschedule URLs) is the visitor credential. Access to a file requires `(bookingUid, fileNumber)` to match a `BookingAttachment` on that booking, or a host session that owns or hosts the booking. A file number alone grants nothing. A mismatch and a non-existent file return the same `404`-style body. **(decided by planner, follows spec Assumption 5)**
- **Rationale**: Reuses the existing link model, so no new token system. Matches FR-022/023 and SC-005.
- **Alternatives considered**: Signed per-file URLs (more secure, but adds a signing key and rotation work, and FR-024 only needs the booking link). Session-only (breaks the attendee-without-sign-in promise in FR-024).

## R-2. Where bytes are stored

- **Decision**: Default storage is a separate table `BookingAttachmentContent` (Postgres `Bytes`), one row per attachment, behind a `StorageAdapter` interface. **No S3 in this delivery.** The S3 adapter is a later, separately approved change. **(decided by planner)**
- **Rationale**: The spec says the default is the application database (Assumption 13). No object-store client exists in the codebase, so adding `@aws-sdk/*` is a new dependency that `CLAUDE.md` says to ask about first. A `StorageAdapter` interface makes the later switch a one-file change (FR-053).
- **Alternatives considered**: Store on local disk (breaks multi-instance deployments and backups). Add S3 SDK now (needs approval; delays the feature). Store bytes on `BookingAttachment` itself (loads blobs in booking queries).
- **Consequence**: With Postgres storage, Prisma `Bytes` reads go through memory. The 25 MB cap (FR-004) bounds this. Metadata listing never selects the content table.

## R-3. Upload transport and the request-body limit

- **Decision**: Attendee uploads go to `POST /api/booking-attachments/staged` as `multipart/form-data`, one file per request, with a per-request cap of the operator max (25 MB). The client starts each upload on selection (FR-007). **Open risk**: hosted serverless platforms impose request-body limits well below 25 MB (about 4.5 MB on Vercel functions at the time of writing; verify before beta). **(decided by planner)**
- **Rationale**: One request per file keeps the staging API simple and lets progress and retry work per file.
- **Alternatives considered**: Direct-to-store presigned uploads (needs S3, deferred per R-2). Chunked uploads (adds a protocol and state machine; deferred until a deployment actually hits the limit).
- **Mitigation for beta**: The staged route returns `413` with the limit message when the platform body limit is hit. Self-hosted operators can raise the limit. Confirm the Vercel limit during PR 2.

## R-4. Link import: which URLs are allowed

- **Decision**: Pasted links are validated with the **async** SSRF check from `packages/lib/ssrfProtection.ts` (scheme, cloud metadata blocklist, DNS-resolved private-IP check). That is the same rule set webhook subscriber URLs use, so no stricter or looser rule is added (spec Assumption 11, Edge Case "private network"). The check is repeated on **every redirect hop**, because a public URL can redirect to a private address. **(decided by planner)**
- **Rationale**: Reuses the existing reviewed SSRF code. Repeating the check per hop closes the redirect-to-internal-address bypass.
- **Alternatives considered**: Sync check only (misses DNS rebinding and private DNS). A separate attachment allowlist (violates the spec's "no stricter or looser rule" statement).
- **Note**: The spec says self-hosted Nextcloud on a LAN is allowed. The existing webhook rules decide that. If `isPrivateIP` blocks LAN addresses for webhooks, attachments inherit the same result, which the spec accepts.

## R-5. Share-link conversion

- **Decision**: Convert Google Drive (`/file/d/<id>/view` and `open?id=`), Dropbox (`dl=0` to `dl=1`), OneDrive and Box share links to direct-download form. Other links are fetched as given. A `text/html` response is never stored as a file (Edge Case). **(decided by planner)**
- **Rationale**: FR-009 requires conversion for these four providers only. Pure string/URL functions in `lib/providerLinks.ts` are unit-testable without network access.
- **Alternatives considered**: Provider APIs with OAuth (needs credentials and user consent; out of scope per spec). Headless browser (heavy, not needed for public links).

## R-6. Link import execution and the 90-second email wait

- **Decision**: Each pasted link becomes a `BookingAttachmentStaging` row with `status = pending`. A tasker task `bookingAttachmentLinkImport` performs the download. When `ENABLE_ASYNC_TASKER=false`, the same service runs inline (sync fallback, repo pattern). On confirmation, the booking is created immediately (FR-014). Confirmation emails wait for pending imports to settle, up to 90 s (FR-017), then send with whatever is ready. The download has a 60 s timeout and a 25 MB byte cap, enforced while streaming (FR-015). **(decided by planner)**
- **Rationale**: Downloads can take up to 60 s, so they cannot block the booking request. The email wait is bounded by FR-017. Streaming the cap keeps memory bounded even when `Content-Length` is missing or wrong.
- **Alternatives considered**: Download inside the confirm request (timeouts; blocks booking). Send email immediately and append a second email for links (violates FR-017 and the "usually list linked files" expectation).
- **Trigger.dev config**: `minRetryIntervalMins` and `maxAttempts` set in `tasksConfig` (`maxAttempts: 2`: link failures are usually permanent, so retries are limited).

## R-7. File numbers and the limit race

- **Decision**: File numbers come from a Postgres sequence `booking_attachment_number_seq`, read with `nextval` at attach time and formatted as `F-<n>` (FR-018). Limit enforcement runs in one transaction that first locks the booking row (`SELECT ... FROM "Booking" WHERE id = $1 FOR UPDATE` via a repository raw query), counts the attendee's or seat's files, and inserts only if under the limit. **(decided by planner)**
- **Rationale**: A sequence never reuses a value, so deletions never free numbers. The row lock serialises concurrent adds on the same booking, which meets "at most the allowed number is stored" (Edge Case, race).
- **Alternatives considered**: Application-level counter (race-prone). Unique constraint on `(bookingId, attendeeId, position)` (works for replacement but awkward for counting). Serializable isolation (retries on conflict, more complex).

## R-8. Serving files safely

- **Decision**: `GET /api/booking-attachments/files/[fileNumber]` responds with `Content-Type` from the stored value (FR-006), `X-Content-Type-Options: nosniff`, `Content-Security-Policy: sandbox`, and `Content-Disposition: inline` (Open) or `attachment` (Download) with a sanitised filename (RFC 5987 encoding for non-ASCII). The file name is kept as received in the DB and sanitised only in the header and display (Edge Case, unusual characters). **(decided by planner)**
- **Rationale**: FR-011 and Assumption 3 require sandboxing so SVG or HTML content cannot run script in the app origin. A `sandbox` CSP is the minimum needed for inline display.
- **Alternatives considered**: Force `attachment` for all files (breaks FR-021 Open in a browser tab). Serve from a separate cookieless origin (better isolation, but needs deployment config that self-hosters would have to add). Revisit if the sandbox is judged insufficient in review.

## R-9. Schema, enum and flag changes

- **Decision**: PR 1 adds the Prisma models and a migration. PR 1 also seeds the `booking-attachments` row in `Feature` (`enabled = false`, `type = OPERATIONAL`), per `data-prisma-feature-flags`. PR 5 adds `BOOKING_ATTACHMENTS_CHANGED` to `WebhookTriggerEvents`, which needs its own migration. Each schema PR is flagged for explicit reviewer approval, per `CLAUDE.md` "Ask first". **(decided by planner)**
- **Rationale**: The spec requires these schema changes. Flagging them keeps the approval step explicit without blocking the plan.

## R-10. Attachments question storage

- **Decision**: The Attachments question is a new booking field type stored in `EventType.bookingFields` (Json), so it needs no table change. The answer stored in `Booking.responses` is a list of **staged upload ids**, not file numbers. Claiming converts those ids into `BookingAttachment` rows at confirmation. **(decided by planner)**
- **Rationale**: Booking-field config already lives in Json. Storing staged ids in responses keeps the answer valid before the booking exists.

## R-11. Email and calendar content

- **Decision**: Emails and calendar descriptions list `F-<n>`, name, size, and an Open link carrying the booking uid (FR-024, FR-041, FR-042). Calendar descriptions do not link to files and no file goes to external calendar providers (FR-042, Assumption 6d). **(decided by planner)**

## R-12. Retention job

- **Decision**: A daily cron route `apps/web/app/api/cron/bookingAttachmentRetention/route.ts`, registered in `apps/web/vercel.json`, deletes (a) staged uploads older than 24 h, (b) attachments on cancelled or rejected bookings 30 days after the change, (c) attachments 90 days after booking end. Each deletion writes a log line with the file number (FR-048). Batches of 500 rows per statement. **(decided by planner)**
- **Rationale**: Follows the existing cron pattern in `apps/web/app/api/cron/`. Batching avoids long transactions on large tables.

## R-13. Resource removal versus existing bookings (spec conflict)

- **Conflict**: User Story 4 scenario 4 says a removed resource is no longer shown on an earlier booking. Assumption 9 says existing bookings keep the copies they already have. The two cannot both hold.
- **Decision**: Follow Assumption 9. Resources are copied as `BookingAttachment` rows with `source = RESOURCE` at booking time. Removing a resource affects only future bookings. **(decided by planner, flagged)**
- **Rationale**: Assumption 9 is the explicit, more specific rule, and it avoids silently changing confirmed bookings, which the assumption itself calls out.
- **Alternative**: Keep a live link from the booking to the resource and hide it when removed. This follows US4 scenario 4 but changes already-confirmed bookings and complicates the retention rule for resources.

---

## Open items for the product owner (decisions taken, to confirm before beta)

0. **Resource removal (R-13)**: confirm that Assumption 9 wins over US4 scenario 4. Decision taken: Assumption 9 wins.

1. **Vercel body limit**: whether the beta deployment must accept single files above the platform request-body limit (R-3). Decision taken: beta ships with the limit surfaced as an error; chunked or direct upload is a follow-up.
2. **S3 adapter**: whether S3 storage is needed for beta (R-2). Decision taken: no.
3. **Loopback/LAN links**: confirm that attachments follow the webhook rule exactly, including whether LAN addresses are allowed for self-hosters (R-4).
4. **Email delay**: confirm the 90-second wait (FR-017) is acceptable for confirmation latency (R-6).
5. **Admin Storage view**: confirm deletion-only (no open) as decided in spec Assumption 1.
