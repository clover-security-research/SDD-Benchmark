# Account Move Data Model

This design adds lifecycle records for export/import orchestration and defines the allow-listed portable bundle. Exact Prisma field types and foreign-key actions are implementation details to finalize with the migration; existing Cal.diy domain models remain the authoritative destination representation.

## Persisted Orchestration Entities

### AccountMoveExport

One row per exporting user. A new export replaces the stored artifact and rotates the access-token digest, which revokes any prior link.

| Field | Meaning / validation |
|---|---|
| `id` | Internal opaque identifier. |
| `userId` | Required owner FK to `User`; unique to enforce one current export per user. |
| `artifactKey` | Private artifact-store reference; never returned to clients. |
| `downloadTokenHash` | Digest of a cryptographically random token; never persist the raw token. |
| `createdAt` | Export generation time. |
| `expiresAt` | Required, no later than seven days after creation. |
| `sizeBytes` | Actual streamed artifact size; must be at or below configured export limit. |
| `status` | `READY`, `FAILED`, or `DELETED`; only `READY` and unexpired exports can be downloaded. |
| `failureSummary` | Sanitized user-facing reason; excludes credentials and raw secrets. |

**Relationships**: belongs to one `User`. The artifact is encrypted in the private artifact store and deleted on replacement, deletion, expiry, or account deletion.

**Invariants**: one current record per user; token comparison uses a cryptographic digest and constant-time comparison; deleted/replaced/expired exports cannot be retrieved.

### AccountMoveBatch

Groups an admin's multi-account submission for list/progress reporting.

| Field | Meaning / validation |
|---|---|
| `id` | Internal batch identifier. |
| `startedByUserId` | Required admin FK to `User`; every read and retry rechecks admin status. |
| `createdAt` | Submission time. |
| `status` | Derived or persisted aggregate: `QUEUED`, `RUNNING`, `COMPLETED`, `PARTIAL`, `FAILED`. |
| `totalImports` | Number of bundles submitted; minimum one. The workflow must support at least 31. |

**Relationships**: one batch has many `AccountMoveImport` records. Each child has an independent state and report.

### AccountMoveImport

Represents one source bundle and one attempt lineage, including subsequent retries.

| Field | Meaning / validation |
|---|---|
| `id` | Internal import identifier. |
| `batchId` | Optional FK to an admin batch. |
| `startedByUserId` | Required actor FK for ownership checks and audit. |
| `targetUserId` | Nullable until a signup/admin import creates the destination account; then required. |
| `sourceKind` | `UPLOAD`, `BUNDLE_LINK`, or `CAL_COM_API`. |
| `sourceArtifactKey` | Private retained source bundle/reference; null after retention cleanup. Never a public filesystem path. |
| `sourceUrl` | Sanitized origin only; omit URL query/fragment and never persist secrets or API-key-bearing URLs. |
| `formatVersion` | Parsed bundle version after validation. |
| `selectedSections` | Validated allow-list subset selected by the user/admin. |
| `status` | `PREPARING`, `PREVIEW_READY`, `QUEUED`, `RUNNING`, `COMPLETED`, `PARTIAL`, `FAILED`, `EXPIRED`. |
| `createdAt` / `updatedAt` | Lifecycle timestamps. |
| `sourceExpiresAt` | 30 days from import start; retry source is unavailable after this deadline. |
| `completedAt` | Nullable terminal time. |
| `summary` | Sanitized aggregate counts and warnings; detailed outcomes live in item records. |

**Relationships**: belongs to its initiating actor, optional target account, optional batch; has many `AccountMoveImportItem` records.

**Access rules**: a standard user may read/retry only imports they started or own under the defined product rule; an instance admin may read/retry instance-wide imports only while still an admin. Sign-up imports remain unowned until successful account creation and are bound to that new account/initiating session.

### AccountMoveImportItem

Stores durable per-record outcomes and stable identity mappings used for retry safety.

| Field | Meaning / validation |
|---|---|
| `id` | Internal identifier. |
| `importId` | Required FK to `AccountMoveImport`. |
| `section` | A supported bundle section or dependent entity kind. |
| `sourceKey` | Stable source identity (for example event type identifier or booking UID); unique with `importId` and `section`. |
| `destinationKey` | Destination identity after import, nullable for skipped/failed items. |
| `outcome` | `CREATED`, `UPDATED`, `SKIPPED`, `FAILED`, or `CONFLICT`. |
| `attemptCount` | Retry counter. |
| `message` | Sanitized actionable description; no secrets, full credential values, or unsanitized upstream error bodies. |
| `updatedAt` | Latest outcome time. |

**Relationships**: belongs to one import. A unique `(importId, section, sourceKey)` constraint makes retries update the same outcome row rather than duplicate it.

## Portable Bundle Entities

The bundle is an archive, not a Prisma database dump. It contains only allow-listed, versioned fields and no destination database IDs unless they are needed as source-local mapping values.

### Manifest

`manifest.json` declares `formatVersion`, source instance identity/base URL, creation time, included section names/counts, archive entry paths and content hashes, and optional source-signed claims. The signature covers canonicalized manifest data and section hashes. Unsupported versions or invalid hashes fail preview before any writes.

### Profile

Contains supported user-facing profile and booking-page preferences: display name, source username, biography, avatar/banner media references, time zone, locale, week start, time format, theme/brand colors, and supported booking-page settings.

**Validation**: normalize email for new-account duplicate checks; do not use the bundle email to overwrite an existing account's email. Exclude password hashes, identity-provider secrets, session data, two-factor secrets, backup codes, API keys, and unsupported privileged state. A signed source claim may include the original email verification result and admin-import role/locked status.

### Schedule and Availability

Contains source schedule identity, name, time zone/default marker, weekly availability rows, date overrides, and supported relations to event types.

**Relationships**: event types refer to imported schedule source keys; map these to newly created or matched destination schedule IDs.

### Event Type and Translation

Contains event type source identity, slug, title/description, duration, booking-window and booking-limit settings, location/configuration, booking questions, availability/restriction schedule references, destination-calendar selections, and supported translations.

**Validation and matching**: match first against event types owned by target user using source identifier/slug mapping; otherwise create. If the slug is owned by another destination user, choose a distinct slug and report the adjustment. Keep source-to-destination mappings for retries.

### Connected App and Calendar Selection

Contains compatible per-user app identifiers, supported credential payloads, selected-calendar identifiers, and destination-calendar preference references. Credentials are sensitive archive content and are never copied as source ciphertext into the destination. Unsupported apps and Cal.com app connections produce `SKIPPED` reconnect-required outcomes.

**Validation**: only accept supported app IDs and credential shapes; destination integration must exist and be enabled; encrypt accepted secrets for the destination. Do not import team credentials, OAuth client registrations, or API keys.

### Booking, Attendee, Answer, and Reference

Contains supported hosted booking identity (`uid`), event type source key, status, title/description, start/end timestamps, attendees, answers/custom responses, cancellation/reschedule references, recurrence identity where supported, and saved calendar `BookingReference` fields needed for continuity.

**Validation and matching**: require valid timestamps and known supported statuses. Match by stable `uid`; update only the corresponding imported booking or exact owned booking identity, otherwise create with source UID. Do not import payment transactions or create new calendar events. Retain saved references for association only. Booking history is limited to the spec's upcoming and cancelled history window (up to 24 months of past bookings).

### Webhook Subscription

Contains supported user-owned subscriber URL, event triggers, payload template, and version. Does not include webhook delivery history or team/platform subscriptions.

**Validation**: destination import always writes subscriptions inactive; owner must explicitly review and activate them.

### Media Asset

Contains a safe archive path, declared media type, byte length, and digest for supported profile photos, booking-page banners, and event-type images.

**Validation**: accept only supported image formats after content inspection; copy into the destination's existing avatar/image storage mechanism; preserve destination-owned URLs. Missing/corrupt/unreachable assets create per-item failures and do not prevent unrelated sections from importing.

## State Transitions

### Export

`GENERATING → READY → DELETED | EXPIRED`; any generation step may enter `FAILED`. Replacement transitions the previous export directly to `DELETED` and rotates its access token.

### Import

`PREPARING → PREVIEW_READY → QUEUED → RUNNING → COMPLETED | PARTIAL | FAILED`; `PARTIAL` and `FAILED` may return to `QUEUED` while the retained source is available. Source cleanup after day 30 sets retry availability to `EXPIRED` without deleting the sanitized report. Authorization is checked on every preview, status, and retry request.

### Import item

`QUEUED → CREATED | UPDATED | SKIPPED | FAILED | CONFLICT`; retry may transition a failed/conflicted item to a terminal outcome after the source or destination issue is corrected. Completed items are re-evaluated idempotently against stable mappings on rerun.
