# Account Move data model

Proposed PostgreSQL additions through Prisma. Use opaque IDs, UTC instants, foreign keys and constrained enums. Keep binary content outside the database.

| Record | Fields and invariants |
|---|---|
| MoveExport | ownerId, createdAt, expiresAt (creation + 7 days), state, byteSize, private object ID, token digest and encrypted token for owner copy. Unique active owner slot via nullable unique activeOwnerId. |
| MoveImport | route, optional batchId, starterId or anonymous session digest, immutable targetId once bound, source identity, masked label, createdAt, state, current revision, retention deadline (+30 days), optional parent retry reference. Index starter and creation time. |
| MoveRevision | importId, revision, encrypted object and URL handles, normalized digest, policy version, actual counts, conflict fingerprint, reviewed choices, approval time. Unique import and revision. Never store passwords or upstream keys here. |
| MoveAttempt / MoveStage | importId, attempt number, revision, actor, lease and fencing generation, timestamps. Unique stage per attempt and stage name with status, counts, safe warnings and recovery code. |
| MoveMapping | Unique targetId, source origin, source user ID, entity kind and source ID. Store destination ID, assigned name, last applied digest and source snapshot time. Verify ownership again on lookup. |
| MoveOutbox | Unique operation key, kind, record ID, delivery state and timestamps. Commit job and mail intents with state changes. Use stable provider idempotency keys and reconcile uncertain delivery before resending. |

## State and concurrency

- Serialize export creation on owner. Revoke the old slot and queue object removal in the same commit. Pending becomes ready only by conditional active-slot update after upload, or failed. Delete, replacement and expiry invalidate access immediately, then purge bytes and tokens with retry. Discard stale worker output.
- Collection produces preview or a safe failure. Cancellation discards staging. Confirmation locks revision and destination, rechecks conflicts and creates a queued attempt once. For signup or batch, profile creation binds the unique email and target atomically with the checkpoint. Convert signup session ownership to that user. On collision stop before binding. Never adopt an existing account by email.
- Queued → running → completed, completed with warnings or failed. Serialize attempts per target. Use expiring leases with generation checks at commit. Each stage commits records, mappings, report and checkpoint together. Roll back on failure and record failure separately. Fetch and stage external assets before database transactions, publish pointers atomically and sweep orphans.
- Retry keeps the original target and deadline. Resume unchanged input from the first incomplete stage, revisit warned items on request. Recompute dependent stages after changed input and review. Reject stale overwrites from older snapshots. Purge staged content, previews and original URLs at deadline even on failure. Later replacement gets fresh review and transient processing storage only.

## Scheduling graph

Project User portable fields through a typed classification of every stored field. Fail coverage tests on new unclassified fields. Exclude auth, tenant, billing authority and access fields from self-service writes. Preserve destination email and verification for existing users. New self-service users receive normal user role and cannot clear a source lock.

Map Schedule → Availability including overrides, default schedule, TravelSchedule and OutOfOfficeEntry with local reasons. Remap personal EventType schedule, EventTypeTranslation, questions, locations, constraints and sanitized app metadata. Prefer saved mapping, then owned personal slug, then free slug or first free numbered suffix. Apply the same suffix rule to unavailable usernames. Never write source foreign keys directly.

Map personal Credential → SelectedCalendar and DestinationCalendar before resolving app and BookingReference links. Booking.uid is global. Match only target userId, replace owned attendee and answer sets, times, status, references and event association together. Preserve series, iCal and reschedule identifiers. Missing event maps to null with warning. Skip foreign or unowned UIDs. Preserve unrelated rows and omitted bookings. Use mapped Webhook identity with active=false even on replay. Leave unrelated live subscriptions untouched. Store only local image pointers or placeholders.
