# Research: Booking Attachments

**Feature**: `001-booking-attachments` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

This document resolves every open technical question in the plan's Technical Context. Each entry records the decision, the rationale and the alternatives considered. Nobody was available to answer questions, so every decision below was made by the planner from the spec, the PRD refinements recorded in spec.md → Assumptions, and the current code base (commit `ae027bb70e`). Items marked **(needs sign-off)** should be confirmed in plan review.

---

## R1. Where file bytes live (storage backend abstraction)

**Decision**: Introduce an `AttachmentStorage` port with two adapters:

- `DatabaseAttachmentStorage` (default) keeps bytes in a dedicated `StoredFileContent` table with one `Bytes` (`bytea`) column per file, separate from all metadata tables.
- `S3AttachmentStorage` targets any S3-compatible bucket.

`BOOKING_ATTACHMENTS_STORAGE=database|s3` selects the adapter. Metadata lives in `StoredFile`, which records `backend` + `objectKey`, so files written under one backend stay readable after an operator switches the setting.

**Rationale**:
- FR-045 requires zero-setup database storage by default, plus S3 as an option.
- Keeping bytes in their own table means listing, counting and admin views never pull `bytea` through Prisma.
- 25 MB per row is well within Postgres limits (1 GB per `bytea`).
- The only binary precedent in the repo is `Avatar.data`, a base64 `String` (`packages/prisma/schema.prisma:1636`). That adds 33% overhead and is not byte-exact by construction, so it is not reused.

**Alternatives considered**:
- Base64 in a `String` column, like avatars: rejected for size overhead and the FR-004 byte-exactness risk.
- Local filesystem: rejected because it breaks on multi-instance and serverless deployments and needs volume setup.
- Postgres large objects: rejected because Prisma has no support for them, and they need raw SQL plus `lo_unlink` bookkeeping.

**Dependency note (needs sign-off)**: no S3 client exists in the repo; the only S3 reference is env-only, `CAL_VIDEO_BUCKET_*`. The S3 adapter needs `@aws-sdk/client-s3`. Per CLAUDE.md "Ask first: adding new dependencies", the S3 adapter ships in its own PR after approval. The database adapter needs no new dependency, and the feature is complete without S3.

---

## R2. File content sharing, copying and deletion (FR-029, FR-040, US10-4)

**Decision**: `StoredFile` rows are immutable once written and may be referenced by several rows: `BookingAttachment`, `EventTypeResource` and `BookingAttachmentUpload`.

- **Copying** a resource onto a booking, or reusing a file, creates a new attachment row that points to the **same** `StoredFile`.
- **Replacing** writes a new `StoredFile` and repoints the attachment.
- **Deleting** an attachment removes only the attachment row.
- A garbage-collection step in the daily clean-up deletes `StoredFile` rows, along with their bytes or S3 objects, once nothing references them and they are older than a 1-hour grace period.

**Rationale**:
- Copying up to 5 × 25 MB of resource bytes inside the booking-creation transaction would make booking slow, and would make FR-007 atomicity expensive. Pointer copies are O(1) inside the transaction.
- The spec's invariant is that deleting one attachment never removes bytes another attachment depends on (Key Entities → Stored File Content, FR-040). Reachability-based GC guarantees that without a refcount column that could drift.
- "Replace → previous content no longer retrievable" (US3-2) holds per attachment: the old bytes are no longer reachable through F-1042, only through other attachments that legitimately share them.
- The grace period avoids a race in which GC deletes a just-written `StoredFile` before its referencing row commits.

**Alternatives considered**:
- Physical byte copy per attachment: simplest semantics, but heavy transactions and storage amplification. With 40 seats × resources, resources are copied once per booking, not once per seat, so the copy count is lower, but still heavy.
- A refcount column: rejected because of drift risk under concurrent failures.
- Content-addressed dedupe by sha256: rejected because the cross-attendee dedupe it adds is an information leak, since timing reveals that someone else uploaded identical content.

---

## R3. Upload transport: route handler vs tRPC

**Decision**: binary uploads and downloads use **App Router route handlers** under `apps/web/app/api/booking-attachments/**`. JSON operations go through tRPC:

| Operation | Transport |
|---|---|
| list | tRPC |
| remove | tRPC |
| add-link | tRPC |
| reuse | tRPC |
| admin views | tRPC |
| resources list/remove | tRPC |

The upload request body is the raw file (`Content-Type: application/octet-stream`). The original name goes in the percent-encoded `X-Attachment-Filename` header. The handler streams `req.body`, counts bytes, and aborts with 413 once the limit is exceeded, so it never relies on `Content-Length` alone. The client uses `XMLHttpRequest` so that `upload.onprogress` can drive the progress bar (US1).

**Rationale**:
- tRPC runs on Pages API routes (`apps/web/pages/api/trpc/<router>/[trpc].ts`) with Next's default 1 MB body limit. Base64 over JSON also inflates size by 33%.
- `apps/web/proxy.ts` matchers don't cover `/api/booking-attachments`, so request bodies are not buffered by the proxy.
- The existing `parseMultiFormData` (`apps/web/app/api/parseRequestData.ts:20`) buffers whole multipart bodies. A raw body is simpler, easier to stream, and avoids a multipart parser dependency.

**Alternatives considered**:
- Multipart via `req.formData()`: rejected because it buffers everything and makes the limit harder to enforce early.
- Presigned S3 PUT URLs: rejected because they only work for the S3 backend, and the server cannot enforce size, type or emptiness before the bytes land.
- tRPC with base64: rejected because of the 1 MB limit.

---

## R4. Upload references, claiming and atomicity (FR-005–FR-007, edge cases)

**Decision**:

- **Staging upload**: creates a `BookingAttachmentUpload` row and a `StoredFile`.
  - The client receives an opaque **upload reference**: 32 random bytes, base64url.
  - Only `sha256(ref)` is stored, so a database leak does not let anyone claim files.
  - Unclaimed rows expire 24 h after creation.
- **Booking submission**: carries the references in the attachments field value.
- **Claim**: `RegularBookingService` → `createBooking.ts` already wraps booking creation in `prisma.$transaction` (`packages/features/bookings/lib/handleNewBooking/createBooking.ts:139`). A new `BookingAttachmentClaimService.claimInTransaction(tx, …)` runs **inside that same transaction** after `tx.booking.create`. It:
  1. Marks staging rows `claimedAt = now()` with a conditional update: `WHERE refHash IN (...) AND claimedAt IS NULL AND expiresAt > now() AND eventTypeId = $eventTypeId AND fieldName = $fieldName`. Requiring the affected-row count to equal the requested count is what enforces "claimable by exactly one booking". On a mismatch it throws an `ErrorWithCode`, the transaction rolls back, and the response names the failed file.
  2. Inserts `BookingAttachment` rows for uploads and for event-type resources (R2 pointer copy).
  3. Inserts `IMPORTING` rows for links.
- **Failed booking**: if creation fails (slot taken, payment setup), the transaction rolls back. Staging rows stay unclaimed until they expire, so the attendee can retry without re-uploading.
- **Payment**: `handlePayment` runs after `createBooking` (`RegularBookingService.ts:2293`), so attachments exist before the attendee is redirected to payment.
- **Requires-confirmation**: PENDING bookings are created through the same path.

**Rationale**: FR-007 atomicity at minimal cost, by reusing the transaction that already exists.

**Alternatives considered**:
- Claiming after the booking commits: rejected because it can leave a booking without its files.
- Claiming before the transaction: rejected because it can leave claimed files with no booking.

**Recurring series (spec edge case, decision 11)**: `RecurringBookingService` (`packages/features/bookings/lib/service/RecurringBookingService.ts`) creates one `Booking` per occurrence, each with its own call to `RegularBookingService`.

- Attachments are claimed only by the **first occurrence** (the anchor `bookingId`). The rows also store `recurringEventId`.
- Listing for any occurrence uses `bookingId = anchor OR recurringEventId = booking.recurringEventId`.
- After the loop finishes, `expiresAt` is updated to last occurrence `endTime` + 90 d.
- The recurring service is not atomic across occurrences today, and that is unchanged. If later occurrences fail, the anchor's files remain on the anchor booking.

---

## R5. File numbers (FR-014)

**Decision**: `BookingAttachment.number Int @unique @default(autoincrement())` on a non-id column. Prisma on PostgreSQL backs this with a dedicated sequence, and Postgres sequences never hand out a value twice, even after a rollback or delete. Display as `F-${number}`. Staging uploads have no number. A number is assigned when an attachment row is created: on claim, resource copy, reuse or Files-card add.

**Rationale**: instance-wide, monotonic and never reused, using only native Postgres. Gaps from rolled-back transactions are acceptable. The repo has no other `SEQUENCE` usage, and a sequence via `autoincrement()` needs no raw SQL beyond what `prisma migrate` generates.

**Alternatives considered**:
- A counter table: contention and more code.
- `dbgenerated(nextval(...))` with a hand-written sequence: equivalent, but more migration boilerplate.

---

## R6. Access model and authorization (FR-015, FR-019, FR-021–FR-026, FR-042, FR-048)

**Decision**: one new `BookingAttachmentAccessService` resolves a **principal** for every request and returns a capability set. It is used by every route and tRPC procedure, never by the UI alone.

| Principal | How proven | Can see | Can change |
|---|---|---|---|
| `host` | NextAuth session and (`booking.userId === user.id` **or** user is a host/user on the event type **and** user's email is among the booking's attendees, i.e. assigned co-host) | all attachments on the booking (all seats) | remove any |
| `bookingLink` | `bookingUid` of a **non-seated** booking | all attachments on the booking | add/replace/remove non-resource files while editable |
| `seatLink` | `seatReferenceUid` resolving to a `BookingSeat` on the booking | own seat's attachments + resources | add/replace/remove own seat's non-resource files while editable |
| `fileLink` | HMAC file token (R7) | that one attachment | nothing |
| `admin` | `user.role === ADMIN` on admin procedures only | metadata (no names, no content) | delete |

Rules:
- A `bookingUid` of a **seated** booking without a seat reference grants **nothing** (FR-022).
- A bare file number grants nothing (FR-015).
- Errors are uniform 404s, so existence is not revealed (US2-7).

**Rationale**:
- The existing `BookingAccessService.doesUserIdHaveAccessToBooking` (`packages/features/bookings/services/BookingAccessService.ts:56`) falls back to team PBAC and org/team-admin checks. In this repo `PermissionCheckService.checkPermission` is a stub that always returns `true`, which would grant any signed-in user access to every team booking's files. It is also broader than FR-026 by design: it gives round-robin hosts not on the booking, and team admins, access.
- The new rule mirrors `isUserAHost` (`BookingAccessService.ts:22`): organizer, or event-type host whose email is an attendee of the booking (that is how collective co-hosts are represented). It deliberately omits the PBAC and admin fallbacks.
- "Editable" means `now < booking.startTime` and `status ∉ {CANCELLED, REJECTED}` (FR-021), evaluated server-side on every mutation.

**Alternatives considered**:
- Reusing `BookingAccessService`: rejected for the security reasons above.
- Fixing the PBAC stub: out of scope and affects other features.

---

## R7. File-specific links for emails and webhooks (FR-019, decision 7)

**Decision**: file links have the form `${WEBAPP_URL}/api/booking-attachments/files/F-${number}?token=${t}`, where:

```
t = base64url(HMAC-SHA256(K, "booking-attachment-link:v1:" + attachment.id + ":" + number))
K = HKDF-SHA256(CALENDSO_ENCRYPTION_KEY, info="booking-attachment-links")
```

Verification recomputes the token from the row found by `number` and compares with `crypto.timingSafeEqual`.

- **Deletion**: deleting the row invalidates the link, because no row means 404.
- **Replace**: keeps `id` and `number`, so the link serves the new content (FR-019).
- **Rotation**: the `v1` label allows rotation.

**Rationale**:
- Emails are generated at different times: deferred confirmations (R9), reschedules months later, webhook retries. A derivable token needs no stored secret and cannot be read from the database.
- The token binds the internal cuid `id`, which never appears in URLs, so knowing a number cannot produce a valid token.
- `CALENDSO_ENCRYPTION_KEY` is already a required instance secret (`.env.example:76`).

**Alternatives considered**:
- A random token stored hashed: cannot be re-rendered into later emails.
- A random token stored in plaintext: a database read would leak capabilities.
- Signed expiring URLs: links in emails must keep working for the file's lifetime.

**Leakage controls**:
- `Referrer-Policy: no-referrer` on file responses (FR-018).
- Logs record the path without the query string.

---

## R8. Safe delivery of untrusted content (FR-016–FR-018, SC-006, decision 1)

**Decision**: `GET /api/booking-attachments/files/F-<n>` responds with:

- **`Content-Type`**: taken from a fixed extension table (data-model.md → Accepted kinds), never from the stored reported type.
- **`Content-Disposition`**:
  - `inline` only for PDF, PNG, JPEG, GIF, WebP and TXT, and only when `?download=1` is absent.
  - `attachment` for everything else, including SVG, Office files, CSV, HEIC and ZIP.
  - The filename is an ASCII-sanitized fallback plus an RFC 5987 `filename*=UTF-8''…` value. CR, LF, quotes, path separators and control characters are stripped from the fallback (FR-037).
- **`X-Content-Type-Options: nosniff`**.
- **`Referrer-Policy: no-referrer`**.
- **`Cache-Control: private, no-store`**.
- **`Cross-Origin-Resource-Policy: same-origin`**.
- **`Content-Security-Policy`**:
  - `default-src 'none'; style-src 'unsafe-inline'; img-src 'self'; sandbox` for images and text.
  - `default-src 'none'; object-src 'none'` for PDFs (see below).
  - `default-src 'none'; sandbox` for downloads.
- **`X-Frame-Options: DENY`**.

**Rationale**:
- With a fixed type and `nosniff`, an HTML page renamed `.pdf` is handed to the PDF viewer, not the HTML parser.
- SVG, which can contain script, is never rendered inline.
- CSP `sandbox` gives inline images and text an opaque origin, so even a browser bug cannot reach session cookies or same-origin APIs.
- PDFs are the exception because Chromium and Firefox refuse to start their built-in PDF viewer in a CSP-sandboxed document. PDF safety instead relies on:
  - the fixed `application/pdf` type with `nosniff`, so the bytes are never parsed as HTML;
  - browser PDF viewers running outside the page's origin (Chromium's viewer extension, Firefox's pdf.js with its sandboxed scripting, Safari's PDFKit), so PDF JavaScript cannot touch cal.diy's DOM or cookies.

  quickstart.md includes a scripted-PDF check (SC-006).

**Alternatives considered**:
- A separate cookie-less delivery origin, e.g. `files.example.com`: the strongest isolation, but it requires extra DNS and TLS for every self-hoster. It is recorded as a future optional hardening (`BOOKING_ATTACHMENTS_DELIVERY_ORIGIN`) and is not required for FR-018 given the controls above.
- Always download: rejected because US2-2 requires PDF and image preview in the browser's built-in viewer.

---

## R9. Link imports: fetcher, scheduling and the 90-second email window (FR-008–FR-013, FR-033, FR-047)

### R9a. Strict fetcher

**Decision**: add a new `StrictLinkFetcher` in `packages/features/booking-attachments/lib/link-import/`. It uses `node:http` / `node:https` `request` with a **custom `lookup` function**.

- **Address check inside the connect path**: the `lookup` function resolves the host and rejects the connection if **any** resolved address fails `isPrivateIP` (re-exported from `packages/lib/ssrfProtection.ts:62`) or matches the cloud-metadata list. Because the check happens inside the connection's own DNS resolution, the address that is validated is the address that is connected to, which defeats DNS rebinding and TOCTOU.
- **Redirects**: handled manually, up to 5 hops. Each hop is re-validated: scheme `http`/`https`, no credentials in the URL, port 80/443 or an allow-listed `host:port`, plus the lookup check.
- **Limits**: a 60 s overall deadline via `AbortSignal.timeout`, and a streaming byte counter that aborts as soon as the size limit is exceeded, whatever `Content-Length` says (FR-011).
- **Allow-list**: `BOOKING_ATTACHMENTS_LINK_IMPORT_ALLOWED_HOSTS` is a comma-separated list of exact hostnames, optionally with `:port`.
  - Listed hosts skip the private-address check only.
  - Cloud metadata IPs and hostnames stay refused even when listed (FR-010).
  - `IS_SELF_HOSTED` grants no exemption here.
- **Failure handling**: the response body of a failed fetch is discarded unread. Only the status code and a reason category are recorded (FR-013).
- **Logging**: each import is logged as `{ host, status, reason, durationMs, bytes }`, never the URL or query (FR-047).

**Rationale**: `validateUrlForSSRF` (`ssrfProtection.ts:172`) is not suitable here:
- It permits private IPs when `IS_SELF_HOSTED` is true.
- It allows URLs whose DNS lookup fails.
- It checks resolution separately from the connection, which leaves a rebinding window.
- It never sees redirects.

The PRD's "reuse webhook rules" would therefore violate FR-010 (decision 2). Node's built-in `fetch` (undici) needs a custom `dispatcher` from the `undici` package, which is not a direct dependency, to hook `lookup`. `node:https` supports `lookup` natively with no new dependency.

**Alternatives considered**:
- Extending `validateUrlForSSRF`: it changes webhook and logo behaviour for self-hosters.
- An egress proxy: an operator burden.
- `undici` `Agent({ connect: { lookup } })`: equivalent, but it adds a dependency.

### R9b. Provider share-link rewriting (FR-009)

**Decision**: a pure `toDirectDownloadUrl(url)` function with unit-tested rules:

| Provider | Rewrite |
|---|---|
| Google Drive | `drive.google.com/file/d/{id}/view…` or `open?id=` → `https://drive.usercontent.google.com/download?id={id}&export=download&confirm=t` |
| Google Docs/Sheets/Slides | export endpoints for `/document/d/{id}` → `export?format=pdf`; sheets → `format=xlsx`; slides → `format=pptx` |
| Dropbox | set `dl=1` (both `www.dropbox.com/s/…` and `/scl/fi/…` forms, keeping `rlkey`) |
| OneDrive / SharePoint | `1drv.ms/…` and `onedrive.live.com/…`: append `download=1`. For `*.sharepoint.com/:x:/…` share links, append `download=1` |
| Box | `app.box.com/s/{id}` → `https://app.box.com/shared/static/{id}` |

Anything else is fetched as given. If, after rewriting, the response is `text/html` and the host is a known provider, the import fails as `PERMISSION_DENIED` rather than storing the provider's sign-in page. An HTML body is also rejected by the extension rule unless the name ends in an accepted extension, and `.html` never does.

**Rationale**: covers the four providers named in FR-009.

**Alternatives considered**: provider APIs with OAuth, rejected because attendees have no accounts.

### R9c. File name and type of fetched files (FR-011, FR-012)

**Decision**: the name comes from `Content-Disposition` `filename*` (RFC 5987), then `filename`, then the last decoded path segment of the **final** URL. If the name has no accepted extension, the import fails with `TYPE_NOT_ACCEPTED`. The remote `Content-Type` is stored only as `reportedContentType`.

### R9d. Running imports without delaying the booking

**Decision**: after the booking transaction commits, `RegularBookingService` starts imports through two paths:

- **In-process (fast path)**: un-awaited and error-isolated, inside the existing post-booking section. This keeps typical imports within seconds.
- **Durable fallback**: an internal-tasker task, `bookingAttachmentLinkImport` added to `TaskPayloads` in `packages/features/tasker/tasker.ts`, scheduled at `now + 2 min` with `maxAttempts: 2`.

Each attachment row has `importLeaseUntil`. A runner claims a row with a conditional update (`status = IMPORTING AND (importLeaseUntil IS NULL OR importLeaseUntil < now())`), so the two paths never import the same row twice.

If the entry was removed, or the booking cancelled, while an import was running, the result is discarded: the final update requires `status = IMPORTING` and the row to still exist, and the new `StoredFile` becomes unreferenced and is collected by GC.

**Rationale**:
- FR-008 requires that the booking is not delayed.
- `/api/book/event` is a Pages API route, so Next's `after()` is not available. Fire-and-forget works on long-running Node servers, which is the self-hosted default. The tasker fallback covers serverless freezes and crashes.

**Alternatives considered**:
- Tasker only: `/api/tasks/cron` runs once a minute, which risks the 90 s email window (SC-003).
- trigger.dev only: optional infrastructure that most self-hosters lack.

### R9e. The 90-second email hold (FR-033)

**Decision**: when the booking has at least one `IMPORTING` attachment and the `booking-attachments` flag is on, `RegularBookingService` does **not** send the confirmation, request or reschedule emails synchronously. Instead it:

1. Inserts a `BookingAttachmentEmailHold { bookingId, action, payload, releaseAt = now + 90 s }` in the post-commit section.
2. Schedules the internal tasker task `bookingAttachmentEmailRelease` at `releaseAt`.
3. Has the in-process import runner try to release the hold as soon as no `IMPORTING` rows remain.

Release is idempotent: `UPDATE … SET releasedAt = now() WHERE bookingId = ? AND releasedAt IS NULL` must affect exactly one row before sending. Sending reuses `BookingEmailAndSmsTaskService.confirm/request/reschedule` (`packages/features/bookings/lib/tasker/BookingEmailAndSmsTaskService.ts`), which rebuilds the `CalendarEvent` from the database by `bookingId`, so the deferred email sees the current attachment states. Bookings without links keep today's synchronous path unchanged.

**Rationale**:
- Waiting 90 s inside the booking request would violate FR-008 and SC-001.
- The existing email task service already sends from a `bookingId`.

**Caveat**: the tasker fallback fires within about 60 s after `releaseAt`, so the worst case is about 150 s. The in-process path normally releases within the import time. This is documented in quickstart.

**Alternatives considered**:
- Send immediately, then send a second "files ready" email: rejected because it doubles emails, and the spec says a single email after ≤ 90 s.

---

## R10. Booking form field type (FR-001–FR-003)

**Decision**: add `"attachments"` to `fieldTypeEnum` (`packages/prisma/zod-utils.ts:892`). Add optional `maxFiles` (int 1–5, default 3) and `allowLinks` (boolean, default true) to `baseFieldSchema` (`zod-utils.ts:954`). Register the type in `packages/features/form-builder/fieldTypes.ts` (`configMap`) with a new propsType. Render it with a new `AttachmentsInput` in `apps/web/modules/form-builder/components/Components.tsx`, and expose its settings in `apps/web/modules/event-types/components/tabs/advanced/FormBuilder.tsx`. The type only appears in the "Add question" list when the `booking-attachments` flag is on.

**Submitted value**: `{ uploads: string[], links: string[] }`. It is validated in `getBookingResponsesSchema.ts` (`superRefineField` :88):
- `uploads.length + links.length ≤ maxFiles`;
- `links` empty unless `allowLinks`;
- `required` ⇒ at least one item;
- each upload reference has the right shape (43-char base64url);
- each link is `http(s)` and ≤ 2048 characters.

Server-side enforcement continues in the claim (R4), where references are checked against the event type and field.

**Persisted value**: the attachments field is **removed** from `Booking.responses` / `BookingSeat.data.responses` before saving. Upload references are bearer secrets, and attachment state lives in `BookingAttachment`. Email, booking-page and webhook renderers that iterate booking fields skip `type === "attachments"` and render the dedicated Files section instead.

**Rationale**: reuses the form-builder pipeline, so the type is available on every event-type kind (FR-001).

**Alternatives considered**:
- A separate "attachments" setting outside the form builder: rejected because the PRD requires it to be a question with a label and a required flag.

**Risk**: API v2 and platform atoms are out of scope, but they share `fieldTypeEnum`.
- `packages/platform/enums/event-types/field-type.ts` mirrors the enum, and API v2 input/output transformers may reject unknown types.
- Mitigation: API v2 output transformers drop `attachments` fields, and API v2 booking creation for an event type with a **required** attachments field is rejected with a clear 400 ("attachments not supported via API").
- This is tracked as a task. It is not a breaking change, because no existing event type has the field.

---

## R11. Per-attendee limits under concurrency (FR-003, edge case "concurrent edits")

**Decision**: Files-card add, reuse and link-add run in a transaction that first takes a row lock:
- `SELECT id FROM "Booking" WHERE id = $1 FOR UPDATE` for non-seated bookings;
- `… "BookingSeat" WHERE "referenceUid" = $1 FOR UPDATE` for a seat.

It then counts non-resource attachments for the scope (`seatReferenceUid` or the booking) and inserts. This mirrors `createNewSeat.ts:41`, which already uses `SELECT … FOR UPDATE`. The limit is read from the event type's current field definition, so lowering the limit later affects only new additions.

The resources limit uses the same locking on `EventType` (max 5, FR-028).

---

## R12. Retention and clean-up (FR-006, FR-039, FR-040, US10, SC-008)

**Decision**: `BookingAttachment.expiresAt` is set explicitly at lifecycle events.

| Event | `expiresAt` |
|---|---|
| Claim / add on booking | `booking.endTime + 90 d` |
| Recurring series (R4) | `lastOccurrence.endTime + 90 d` |
| Booking cancelled (`handleCancelBooking.ts` :375/:399; for "cancel all remaining" on a series, when the anchor is cancelled) | `now + 30 d` for that booking's attachments |
| Booking rejected (`confirm.handler.ts` :403/:427 path) | `now + 30 d` |
| Seat cancelled (`handleSeats/cancel/cancelAttendeeSeat.ts:62`) | `now + 30 d` for attachments `WHERE seatReferenceUid = ?`. The `BookingSeat` row is hard-deleted, which is why the column is a plain string, not a foreign key |
| Rescheduled (R13) | `newBooking.endTime + 90 d` |
| Booking hard-deleted (e.g. user deletion cascade) | FK `onDelete: SetNull` → orphan, `bookingId IS NULL` ⇒ eligible immediately |

The daily cron `apps/web/app/api/cron/booking-attachments-cleanup/route.ts` runs at `30 3 * * *` in `apps/web/vercel.json`, plus a GitHub Actions workflow for self-host parity. It is modelled on `calendar-subscriptions-cleanup` and uses the same `CRON_API_KEY` / `CRON_SECRET` auth. It deletes, in bounded batches of 500:

1. attachments with `expiresAt < now()` or `bookingId IS NULL`;
2. staging uploads with `expiresAt < now()`;
3. email holds older than 7 days;
4. unreferenced `StoredFile` rows older than 1 h (GC, R2), deleting S3 objects before rows.

Event-type resources have no `expiresAt` (FR-039).

**Rationale**:
- `Booking` has no `cancelledAt` or `rejectedAt` column, and `updatedAt` changes for unrelated reasons, so retention cannot be derived reliably at sweep time.
- An explicit timestamp is indexable, testable, and correct for seats and reschedules.
- Daily runs keep SC-008's 24 h bound.

**Alternatives considered**:
- Adding `cancelledAt` to `Booking`: it touches a hot model across many flows.
- Computing retention at sweep time: needs complex joins, and is wrong for seats.

---

## R13. Reschedule carry-over (FR-038, decision 10)

**Decision**:
- **Non-seated reschedule**: `createBooking.ts` already updates the original booking to CANCELLED/rescheduled and creates the new booking inside one transaction (`:139–144`). The claim step (R4) also runs `UPDATE "BookingAttachment" SET bookingId = $new, expiresAt = $newEnd + 90d WHERE bookingId = $original`, so numbers, ids and therefore links are unchanged.
- **Seated reschedule** (`handleSeats/reschedule/*`): when a seat moves to another booking, update `bookingId` for `seatReferenceUid = $seat`. When a whole seated booking moves, update by `bookingId`.
- **Reschedule form**: the attachments question is shown read-only, as "Your files move with this booking; manage them from the booking page". Any upload references submitted on a reschedule are rejected, so the per-attendee limit cannot be bypassed.
- **Notifications**: reschedule emails and `BOOKING_RESCHEDULED` list the moved files (FR-032, FR-035).

---

## R14. Webhooks (FR-035, FR-036)

**Decision**:
- **New trigger**: add `BOOKING_ATTACHMENTS_CHANGED` to `enum WebhookTriggerEvents` (migration `ALTER TYPE … ADD VALUE`). Also add it to:
  - `packages/features/webhooks/lib/constants.ts` (`WEBHOOK_TRIGGER_EVENTS_GROUPED_BY_APP.core`, `:45`);
  - the UI list `WEBHOOK_TRIGGER_EVENTS_GROUPED_BY_APP_V2` (`apps/web/modules/webhooks/components/WebhookForm.tsx:46`);
  - i18n key `booking_attachments_changed`.
- **Existing payloads**: `BOOKING_CREATED` / `BOOKING_RESCHEDULED` gain `attachments: [{ number, name, size, contentType, url }]` by adding an optional `attachments` property to `CalendarEvent` (`packages/types/Calendar.d.ts:164`). That property flows through the legacy `sendPayload` path (`EventPayloadType = CalendarEvent & …`, `sendPayload.ts:81`). It is also added to the versioned `BookingPayloadBuilder` (`factory/versioned/v2021-10-20/BookingPayloadBuilder.ts:171`).
  - The field is additive and optional, so no breaking change (api-no-breaking-changes rule).
  - `contentType` is the delivered type (R8). `url` is the file link (R7). Importing or failed entries are listed with `status` and `url: null`.
- **Firing `BOOKING_ATTACHMENTS_CHANGED`**: through `handleWebhookTrigger` / `sendGenericWebhookPayload`, with signing unchanged (`X-Cal-Signature-256`). It fires after add, replace, remove, reuse, import completion (success or failure) and admin deletion. The payload is `{ bookingId, bookingUid, eventTypeId, attachments: [...] }`. Subscribers are resolved with the same `getWebhooks` options as booking webhooks (user, team, event type, org).
- **Seated bookings**: webhooks go to host-controlled subscribers, so all seats' files are listed.

---

## R15. Emails and calendar descriptions (FR-032, FR-034, FR-037)

**Decision**:
- **Where attachments are loaded**: `CalendarEvent.attachments` is populated by a `BookingAttachmentService.listForCalendarEvent(bookingId)` call at the points where the booking `CalendarEvent` is built for notifications:
  - `RegularBookingService`
  - `handleConfirmation.ts`
  - `BookingEmailAndSmsTaskService`
  - the reschedule flows
- **Emails**: a new `<AttachmentsList>` React email component, in `packages/emails/src/components/`, is rendered in `BaseScheduledEmail.tsx` after `UserFieldsResponses` (:137). It shows number, name, size, status and an "Open" link. React email escapes text by default, and file names are never passed through `dangerouslySetInnerHTML`.
  - Attendee emails for seated bookings filter to `seatReferenceUid === attendee's seat || source === RESOURCE`.
  - Plain-text bodies use the same list.
- **Calendar description**: `getRichDescription` / `getRichDescriptionHTML` (`packages/lib/CalEventParser.ts:469/:558`) add a "Files" block of `F-n name` lines **without links** (decision 8).
  - Names are passed through the existing text escaping for the HTML variant.
  - CR/LF are replaced with spaces, so a name cannot inject ICS lines or headers.
  - For seated bookings, the calendar event is shared with attendees, so the description lists **resources only**. The host sees all files in the app and in their emails. This is the safe reading of FR-034 + US8-5 for a single shared calendar event (**needs sign-off**).

---

## R16. Activity log (FR-046)

**Decision**:
- **New audit actions**: add `ATTACHMENT_ADDED`, `ATTACHMENT_REPLACED`, `ATTACHMENT_REMOVED` and `ATTACHMENT_REUSED` to `enum BookingAuditAction` (migration). Each gets an `*AuditActionService` in `packages/features/booking-audit/lib/actions/` (template: `LocationChangedAuditActionService.ts`), registered in `BookingAuditActionServiceRegistry.ts`, `BookingAuditActionSchema` and `IBookingAuditRepository`.
  - Data: `{ fileNumber, source }`. No file name is recorded, to keep the audit PII-free.
- **Actors**:
  - attendee or seat: `makeAttendeeActor(attendeeId)`;
  - host or admin: `makeUserActor(uuid)`;
  - import completion and retention: `makeSystemActor`.

  The history view resolves an actor to an email, as it does today.
- **Processing gate**: `BookingAuditTaskConsumer.shouldProcessAudit` (`:274`) currently drops every non-organization booking. It gets one narrow extension: when `action` is one of the four attachment actions and the global `booking-attachments` flag is on, the audit is processed for non-org bookings too. All other actions keep current behaviour (**needs sign-off**).
- **History page access**: the booking history page is host-only today. It is unchanged.

**Rationale**: FR-046 requires logging in the existing activity log for every booking, and most cal.diy instances have no organizations.

---

## R17. Rate limiting and upload abuse (FR-005, FR-024, decision 12)

**Decision**: two layers:

1. **Unkey limits**: `checkRateLimitAndThrowError` (`packages/lib/checkRateLimitAndThrowError.ts:5`)
   - uploads: identifier `booking-attachments-upload:${ipHash}`, type `common`;
   - reuse: identifier `booking-attachments-reuse:${ipHash}`, type `core` (10/min);
   - Files-card mutations: type `common`.
2. **Database-backed caps** that work when `UNKEY_ROOT_KEY` is unset, because `checkRateLimitAndThrowError` then allows everything (`rateLimit.ts` ~:34):
   - at most `BOOKING_ATTACHMENTS_MAX_STAGED_PER_CLIENT` (default 30) unclaimed staging rows per `clientKeyHash` in a rolling hour;
   - at most `BOOKING_ATTACHMENTS_MAX_STAGED_BYTES` (default 5 GB) of unclaimed staged bytes instance-wide.

   Above either cap, the upload returns 429 / 503 with a retryable error code.

`clientKeyHash = HMAC(K, getIP(req))`, using `packages/lib/getIP.ts`, so raw IPs are not stored.

Uploads are accepted only when all of these hold (FR-005):
- the flag is on;
- the event type exists;
- the event type has a field with `type === "attachments"` and the given `fieldName`.

Failed reuse returns one generic `NOT_FOUND`-style message, "File reference not valid for this booking" (FR-024), with the "File no longer available" exception required by US7-4. That exception is only shown **after** proof of the earlier booking and an email match have both succeeded, so it leaks nothing.

---

## R18. Feature flag (FR-044) and configuration (FR-045)

**Decision**:
- **Flag**: add `"booking-attachments"` to `AppFlags` (`packages/features/flags/config.ts:5`) and to the client defaults in `apps/web/modules/feature-flags/hooks/useFlags.ts`. Seed it via migration (`INSERT … ('booking-attachments', false, 'OPERATIONAL', …) ON CONFLICT DO NOTHING`, pattern from `20260226000000_seed_sink_shortener_feature`). GA flips the default with a second migration (`UPDATE … SET enabled = true` only where the row was never toggled) or with an operator toggle, which is a release-time decision.
- **Server checks**: `FeaturesRepository.checkIfFeatureIsEnabledGlobally("booking-attachments")`.
- **Flag off**: when the flag is off, read, open, download, remove, admin and retention paths **keep working** (spec edge case). Upload, link, resource add/replace, reuse and Files-card add/replace return 403 `FEATURE_DISABLED`.

**Environment variables** (declared in `.env.example`, `turbo.json` `globalEnv` and `packages/types/environment.d.ts`; see contracts/configuration.md):

| Variable | Default |
|---|---|
| `BOOKING_ATTACHMENTS_MAX_FILE_SIZE_MB` | 25 |
| `BOOKING_ATTACHMENTS_STORAGE` | `database` |
| `BOOKING_ATTACHMENTS_S3_BUCKET`, `_S3_REGION`, `_S3_ENDPOINT`, `_S3_ACCESS_KEY_ID`, `_S3_SECRET_ACCESS_KEY`, `_S3_FORCE_PATH_STYLE` | — |
| `BOOKING_ATTACHMENTS_LINK_IMPORT_ALLOWED_HOSTS` | empty |
| `BOOKING_ATTACHMENTS_MAX_STAGED_PER_CLIENT` | 30 |
| `BOOKING_ATTACHMENTS_MAX_STAGED_BYTES` | 5 GB |

---

## R19. Admin storage view (FR-041–FR-043, decision 5)

**Decision**: new admin tRPC sub-router `viewer.admin.bookingAttachments` using `authedAdminProcedure` (`packages/trpc/server/procedures/authedProcedure.ts:30`):

- `userStorage({ userId, cursor })` returns `{ totalBytes, fileCount, items: [{ attachmentId, number, category, size, bookingStartTime }] }`. `category` comes from the extension: Document, Spreadsheet, Presentation, Image, Text or Archive. File names are **never selected** by the repository method behind it.
- `deleteAttachment({ attachmentId })` removes the attachment, audits it with an admin user actor, and fires `BOOKING_ATTACHMENTS_CHANGED`.
- `instanceStorage()` returns physical `SUM(StoredFile.size)` and a count.

The UI is a "Storage" section in `apps/web/modules/users/views/users-edit-view.tsx`, plus an instance total card on the same admin page. Content access stays governed by R6, where admin is not a principal for content.

**Totals**: the per-user total is the logical sum of attachment sizes on bookings the user organizes. Shared pointers (R2) can make the instance's physical total smaller.

---

## R20. Event type resources UI and permissions (FR-028–FR-030)

**Decision**:
- **Tab**: a new event-type tab, "resources". Register it in:
  - `packages/platform/atoms/event-types/hooks/useTabsNavigations.tsx`;
  - `apps/web/modules/event-types/components/EventTypeWebWrapper.tsx` (`tabMap`, `querySchema` enum);
  - `apps/web/modules/event-types/components/EventType.tsx:31`;
  - the `TabMap` type (`packages/features/eventtypes/lib/types.ts:424`).
- **Visibility**: the tab is shown only when the flag is on.
- **Endpoints**: upload/replace through a route handler (`POST /api/booking-attachments/event-types/{id}/resources[/{resourceId}]`); list/remove through tRPC `viewer.eventTypes.resources.*`.
- **Permission**: `eventType.userId === user.id`, or for team event types, an accepted `Membership` with role `ADMIN`/`OWNER` on `eventType.teamId`. This is checked directly through `MembershipRepository` rather than through the PBAC stub (R6 rationale).
- **Managed event types**: resources are managed on the parent. Children, which are the bookable ones, resolve resources from `parentId` when they have none of their own.
- **Public exposure**: resources are never included in public booking-page data (`getPublicEvent`) (FR-030).

---

## R21. Testing strategy

**Decision**:
- **Vitest unit tests** (`TZ=UTC yarn test`) next to each service and repository, as `*.test.ts`. These cover:
  - extension table and content-type mapping;
  - share-link rewriting;
  - `Content-Disposition` encoding;
  - token derivation and verification;
  - access-service matrix: host, co-host, round-robin non-assignee, admin, seat, booking link, file link;
  - limit and editability rules;
  - retention computation;
  - fetcher behaviour against a local HTTP server, including redirects to `127.0.0.1`, DNS names resolving to private IPs (mocked `lookup`), oversize without `Content-Length`, timeout, and 403/404.
- **Integration tests** against the test database, for claim atomicity and double-claim.
- **Playwright E2E** (`apps/web/playwright/booking-attachments.e2e.ts`) for US1–US3 and US5, which run only with the `ready-for-e2e` label.
- **Coverage**: target ≥ 80% on new code (testing-coverage-requirements rule).
