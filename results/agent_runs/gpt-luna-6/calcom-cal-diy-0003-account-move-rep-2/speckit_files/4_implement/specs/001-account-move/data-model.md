# Account Move Data Model

This document describes the logical records required by the feature. Existing Cal.diy account entities remain authoritative; the bundle is a portable representation and import mappings connect source identities to destination database IDs.

## Move bundle (version 1)

Portable gzip-compressed NDJSON stream. The manifest is the first record; following records have a `kind`, source identifier, and allowlisted `data` object.

| Field | Description / validation |
| --- | --- |
| `formatVersion` | Required integer; version 1 only for this release. Reject unknown versions before applying data. |
| `sourceInstance` | Origin identifier and, for link imports, HTTPS base URL. Validate URL before server-side requests. |
| `exportId` | Opaque ID for matching the bundle to the source export record. |
| `createdAt` | UTC export creation timestamp. |
| `sourceEmail` | Source account email, used for signup and matching the signed verification claim. |
| `sourceEmailVerifiedAt` | Source verification time if confirmed; an unsigned value is informational only. |
| `categories` | Present category names; subsets are allowed. |
| `recordCounts` | Count by category, checked against parsed records. |
| `streamDigest` | SHA-256 over all canonical record lines after the manifest, checked before import. |
| `signingKeyId`, `signature` | Optional signature over source origin, export ID, email, verification timestamp, and stream digest. The destination accepts the key only from its operator-configured trusted issuer list, never from the bundle itself. |
| `records[]` | Typed profile, schedules/availability, event types/translations, credential connections/calendar choices, hosted bookings/attendees/answers/references, webhook subscriptions, and media assets. |

Bundle validation rejects malformed JSON, duplicate source IDs, out-of-range dates, invalid enum values/URLs, unknown required record kinds, oversized assets, compressed input over the configured maximum (200 MB by default), and decompressed streams over the configured expansion limit. Optional/unknown record kinds are reported as skipped if the version permits them. IDs from the source are identifiers only and are never used as destination database primary keys.

The profile payload is an allowlist of portable preferences. It excludes destination email during signed-in import, password, MFA state, backup codes, API keys, sessions, team membership, organization data, feature assignments, and administrative audit records. Admin group import may separately use source `role` and `locked` values as requested by the spec; these values are never applied by self-service import.

Credential connection records are privileged bundle payloads, not preview/report data. They contain only supported connection material needed by the app adapter and destination calendar selections. The exporter must normalize/decrypt supported source values in a dedicated service and omit unsupported credentials with warnings. The destination validates each app type and uses destination-side credential encryption before storing. API keys, OAuth clients, source encryption ciphertext, and raw Prisma credential fields are not portable values.

## Export

Logical Prisma record for one user's active or historical export.

| Field | Description / validation |
| --- | --- |
| `id` | Opaque unique export ID. |
| `ownerUserId` | Required source user; authorization scope for status, delete, replace, and download. |
| `status` | `QUEUED`, `RUNNING`, `READY`, `FAILED`, `DELETED`, or `EXPIRED`. |
| `objectKey` | Private storage key; never a public URL. Present only after artifact write. |
| `downloadTokenHash` | Hash of random bearer token; never persist the raw token after link creation. |
| `createdAt`, `expiresAt` | `expiresAt` is seven days after ready. |
| `manifestDigest` | Digest of canonical manifest claims (excluding `signature`) plus the record stream, used to validate the signed bundle. |
| `signingKeyId` | Key identifier used to sign the email-verification claim, if signing is configured. |
| `progress` | Current stage and completed/total record counts. |
| `failureCode`, `failureDetail` | Sanitized actionable error; no credentials or bundle contents. |

At most one active export per owner. Creating a replacement revokes its predecessor's token and storage object. Cleanup removes the artifact and invalidates its token at expiry.

## Import

Logical record for a bundle upload/link, signup import, admin group member, or Cal.com source fetch.

| Field | Description / validation |
| --- | --- |
| `id` | Opaque import ID. |
| `startedByUserId` | Actor who initiated it; nullable only during new-user signup until the target account is created. |
| `targetUserId` | Destination account, assigned before apply. |
| `sourceKind` | `BUNDLE_UPLOAD`, `BUNDLE_LINK`, `CALCOM_API`, `SIGNUP_BUNDLE`, or `ADMIN_BUNDLE`. |
| `sourceObjectKey` | Private staged normalized source; retain at most 30 days for retry. |
| `sourceInstance`, `sourceDigest` | Sanitized origin and verified digest for deduplication/integrity; never store API keys. |
| `status` | `VALIDATING`, `PREVIEW_READY`, `QUEUED`, `RUNNING`, `PARTIAL`, `SUCCEEDED`, `FAILED`, or `EXPIRED`. |
| `progress` | Stage and completed/total counts. |
| `createdAt`, `updatedAt`, `expiresAt` | Source retention and report lifecycle. |
| `failureCode`, `failureDetail` | Sanitized, user-actionable error. |

Existing-account import is restricted to `startedByUserId === targetUserId`; an instance admin may read/rerun other users' imports. Signup creates one target account from the validated profile before the import job is applied. Skip destination email confirmation only when the bundle's email-verification claim and record digest have a valid signature from a destination-configured trusted issuer. Otherwise the destination follows its ordinary email-verification path.

## Import category result

One result per import and category, updated as bounded work units complete.

| Field | Description / validation |
| --- | --- |
| `importId`, `category` | Composite unique identity; category is one of profile, schedule, event type, credential, booking, webhook, or media. |
| `createdCount`, `updatedCount`, `skippedCount`, `failedCount` | Non-negative outcome counts. |
| `warnings` | Sanitized list of user-readable warning codes/messages; secret values are forbidden. |
| `errors` | Sanitized item-level errors and next actions; no stack traces, API keys, credential values, or remote response bodies. |
| `completedAt` | Set when category processing reaches a terminal state. |

## Import record mapping

| Field | Description / validation |
| --- | --- |
| `importId` | Parent import. |
| `entityKind` | Source entity type. |
| `sourceId` | Stable source ID from the bundle; unique within an entity kind/import. |
| `targetId` | Destination database ID or external target key. |
| `targetKey` | Stable destination identity when numeric IDs are unavailable, such as event-type slug or booking UID. |

Unique key: `(importId, entityKind, sourceId)`. Use this mapping for relationships and retries. Do not use source numeric IDs as destination IDs.

## Existing domain records and mapping rules

| Existing entity | Transfer and validation rules |
| --- | --- |
| `User` / personal profile | Apply only portable profile preferences; preserve destination email and identity/security state for self-service. Signup may use source name, email (only skip verification with a trusted signature), username when available, time zone, locale, and booking-page settings. Admin import may set source admin/locked status. |
| `Schedule`, `Availability`, exceptions | Copy schedules and availability owned by the source user. Remap all schedule references to created/updated destination rows. |
| `EventType`, `EventTypeTranslation` | Match by slug within destination user; update a matching slug. If occupied by an unrelated destination event type, generate an available deterministic slug. Remap schedule associations and translations; destination creator/updater fields refer to destination user. |
| `Credential`, `SelectedCalendar`, `DestinationCalendar` | Restore only supported personal app connections and calendar choices. Re-encrypt connection material with destination keys. Remap local credential/calendar identifiers; report reconnection if unsupported. |
| `Booking`, `Attendee`, `BookingSeat`, `BookingReference`, `Tracking` | Include only source user's hosted bookings created in the prior 24 months. Match by `uid`; retain UID, one-time attendee link values, attendee answers and available calendar references. Set owner to destination and event type through the mapping. Do not create meetings, send notifications, schedule webhooks, or duplicate calendar events. |
| `Webhook` | Copy user-level subscriptions and event associations; always create with `active = false`. Do not copy scheduled webhook deliveries or platform/team subscriptions. |
| Profile/event images | Include bounded image bytes and media type. Persist destination-owned bytes and rewrite URLs. A missing/unfetchable asset becomes a media warning and does not invalidate other categories. |

## State transitions

```text
Export: QUEUED -> RUNNING -> READY -> (DELETED | EXPIRED)
                         \-> FAILED

Import: VALIDATING -> PREVIEW_READY -> QUEUED -> RUNNING -> SUCCEEDED
                            |                       |       \-> PARTIAL -> RUNNING (retry)
                            |                       \-> FAILED -> RUNNING (retry)
                            \-> FAILED
Any retained import -> EXPIRED after 30 days
```

Every transition is persisted with its timestamp and progress. Retried imports preserve successful mappings and update prior target records rather than creating duplicates.
