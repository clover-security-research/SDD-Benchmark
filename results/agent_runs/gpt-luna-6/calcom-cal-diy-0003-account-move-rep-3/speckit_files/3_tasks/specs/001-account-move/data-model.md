# Account Move Data Model

This model adds feature persistence in PostgreSQL and defines the portable archive independently of database IDs. Bundle validation occurs before preview or import. IDs from the source database are never trusted as destination IDs.

## Portable Move Bundle

The archive is a compressed, versioned container with a manifest and category payloads. Its root manifest contains `formatVersion`, `sourceInstance`, `exportedAt`, source account profile, verified-email state, source role/locked state (used only by administrator account creation), and per-category counts. It excludes password/authentication secrets and source-local identifiers except durable public references explicitly required for booking links.

| Category | Data carried | Validation / mapping |
|---|---|---|
| Profile | Name, username, bio, avatar reference, timezone, week start, locale, time format, colors, booking-page preferences, metadata fields selected for portability | Existing destination email is retained. New account username is normalized and made unique. Ignore source org membership/profile identifiers. |
| Schedules | Schedule names, timezone, default schedule marker, weekly availability, dated overrides | Rebuild schedule and availability IDs; map default schedule after creation. Validate weekdays, times, dates, and timezone. |
| Event types | User-owned event type settings, custom fields, booking fields, locations, restrictions, schedule links, translations, portable image references | Match by slug within target user; update match or create. Resolve conflicts to an available slug and record preview/report mapping. Rebuild all relation IDs. |
| App connections | App slug/type and app-specific portable credential payload; selected calendar references and destination calendar selection | Never expose through API JSON. Validate app exists and target adapter supports transfer; encrypt on destination. Do not carry source-only ciphertext, team credentials, subscriptions, or provider cache/watch state. |
| Bookings | User-hosted bookings from the latest 24 months (upcoming, unconfirmed, recurring, past, cancelled), attendee records, answers/responses, UID, references and historical calendar IDs | Match by UID and upsert; force target user and mapped event type. Preserve UID and attendee reference UIDs. Do not create calendar events or emit notifications. |
| Images | Image manifest and bytes or source references for profile/event images | Download and store in destination storage; replace URLs with destination URLs. Validate type and size and report failures. |
| Webhooks | Personal user subscription URL, event triggers, payload template and portable non-secret settings | Force inactive. Drop source secret and instance-specific ownership/app fields; regenerate secret only if the target flow supports it after explicit user enablement. |

The bundle validator rejects unsupported versions, malformed archives, path traversal entries, excessive expanded size/entry count, invalid schemas, cross-account relations, and archive size above the configured limit. Bundle processing must apply both compressed and expanded-size limits.

## Persistent Entities

### AccountExport

One row per generated export; only one row in `READY` state may exist per user.

| Field | Meaning |
|---|---|
| `id` | Internal CUID/UUID |
| `userId` | Export owner; cascades on user deletion |
| `status` | `QUEUED`, `PROCESSING`, `READY`, `FAILED`, `DELETED`, `EXPIRED` |
| `objectKey` | Private object-storage key, nullable before ready |
| `downloadTokenHash` | Hash of random public-link token; never store raw token |
| `sizeBytes`, `sha256` | Archive size and integrity digest |
| `createdAt`, `readyAt`, `expiresAt`, `deletedAt` | Lifecycle timestamps; `expiresAt = readyAt + 7 days` |
| `failureCode` | Safe internal failure category, not raw secret-bearing exception |

Creating a replacement invalidates/deletes the prior export before publishing the replacement link. A scheduled cleanup deletes expired objects and updates state.

### AccountMoveSettings

Singleton instance setting with `id`, `maxImportBytes` (default 200 MiB), and `updatedAt`/`updatedBy`. The `account-move` global feature flag controls enablement; size-limit settings are only editable by instance administrators.

### AccountImportBatch

Optional parent for a submitted admin group. Fields: `id`, `createdByUserId`, `status`, `createdAt`, `completedAt`, and aggregate safe counts. Each uploaded bundle or link has an independent `AccountImport` child so one source failure does not roll back other accounts.

### AccountImport

One import source and resumable processing record. Fields: `id`, optional `batchId`, `initiatedByUserId`, optional `destinationUserId`, `sourceKind` (`BUNDLE_UPLOAD`, `BUNDLE_LINK`, `CALCOM_API`), safe source label/origin, source object key, source digest, `status` (`STAGED`, `PREVIEWED`, `QUEUED`, `PROCESSING`, `PARTIAL`, `COMPLETED`, `FAILED`, `EXPIRED`), `report` JSON, `categoryCheckpoint` JSON, attempt count, created/updated/completed/expiry timestamps, and safe terminal error data. Raw Cal.com API keys and raw public bundle tokens are never stored. Source bytes and report are retained for 30 days to support retry and audit review.

The destination account email is not part of the mutation payload for existing-account imports; the service explicitly omits it from profile updates. For new accounts, creation sets a fresh password setup flow and uses bundle email verification only as allowed by the spec. Imported source role/locked fields are honored only for authenticated administrator batch imports.

## Relationships and State Transitions

- `User 1—many AccountExport`; replace operation ensures at most one active export per user.
- `User 1—many AccountImport` as initiator; destination user is nullable for preview and account-creation imports.
- `AccountImportBatch 1—many AccountImport` for admin submissions.
- Each import links bundle-local event type keys to destination event type IDs during processing; bookings reference those mapped IDs.
- Category checkpoint moves only after a category's writes commit. A retry repeats idempotent upserts for the current category, then continues. Report counts distinguish created, updated, skipped, and warned items.
- Cleanup transitions exports to expired and imports to expired after retention, removing associated objects and nulling object keys.

