# Account Move data model

Proposed Prisma additions in packages/prisma/schema.prisma with additive migrations. Use opaque IDs, UTC timestamps and indexed owner, expiry and work-state lookups. Foreign keys to User must never silently retarget a move. Revoke work on principal deletion.

| Record | Fields and invariants |
|---|---|
| MoveExport | Owner, generation, createdAt, expiresAt, state, size, artifact, token digest and sealed token for owner copy. One current generation per owner under row lock. Pending → ready or failed. Any state → revoked on replace, delete or age seven days. Publish only if current and live. |
| MoveArtifact | Purpose, owner or signup session, digest, encrypted original URL or upload label, expiry, wrapped key. Chunks unique by artifact and ordinal with independent authenticated nonces. Purge temporary files, chunks, URLs and keys on expiry. Published local images have separate ownership and lifetime. |
| MoveImport | Immutable initiator, entry path, optional batch ID, target User or reserved normalized email digest, createdAt, artifact, source namespace, revision, state, lease epoch and report. Signup session is bound to the new user once. Admin rows bind only to users they create. Invalid rows without identity require a new submission. |
| MovePreview | Import and revision, content digest, resolved names, affected row fingerprints, reviewed role and lock choices, challenge digest, expiry and consumedAt. Protect detailed proposals like input. A changed proposal invalidates confirmation. |
| MoveAttempt / MoveStage | Unique import and attempt number, actor, timestamps, revision. Unique revision and stage checkpoint with counters, safe error code, warnings and recovery actions. Keep attempt history separately from committed checkpoints. |
| MoveMapping | Unique target, canonical origin, source user ID, entity kind and stable source ID → local ID and chosen slug where relevant. Validate ownership on every use. Never accept a supplied destination ID. |
| MoveOutbox | Unique operation, recipient and purpose, dispatch state and delivery receipt. Reuse delivery idempotency key across retries. Reconcile ambiguous acknowledgements before resend. |

## Lifecycle

Receiving → validating → awaiting review → queued → running → succeeded or succeeded with warnings. Cancel before confirmation discards staging. Validation or execution failure records failed stage. Stale ownership or changed decisions return to review. Missing input enters input required. Retry unchanged bytes at first incomplete stage, including retryable image warnings. Changed bytes create a new reviewed revision with existing mappings. Keep reports and mappings after removing protected inputs at creation + 30 days. Replacement after that deadline uses attempt-only staging. Never extend the original deadline.

## Domain writes

1. User profile uses an explicit portable settings allowlist. Normalize email using signup rules. Bind new accounts and consume verification proof atomically with creation. Existing identity fields remain protected.
2. Schedule owns Availability rules and overrides. Map travel, OutOfOfficeEntry, reasons and default schedule. Personal EventType maps schedule, translations and settings. Prefer an existing mapping, then the same user's personal slug, then allocate deterministic -2, -3 etc. for distinct collisions in stable source ID order. Apply the same free-name search to unavailable usernames.
3. Credential mappings drive selected and destination calendars, provider settings and BookingReference links. Resolve deferred app references during app publication. Never bind foreign credentials.
4. Booking.uid is global. Skip foreign or ownerless matches. Replace only included owned bookings and their attendee, response and reference sets atomically. Preserve iCalUID, sequence, recurring group relationships, fromReschedule and required link tokens. Scope group identifiers against unrelated series. Resolve event IDs only through included personal types, otherwise clear and warn.
5. Map images by owning entity and slot. Use local defaults on failure. Map Webhook by source ID, scope subscriptions to target or mapped type, force active false and skip orphaned event scopes with warning. Omission never removes unrelated rows.
