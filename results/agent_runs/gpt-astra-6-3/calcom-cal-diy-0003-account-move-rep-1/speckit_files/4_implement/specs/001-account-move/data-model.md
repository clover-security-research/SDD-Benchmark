# Account Move persistence

Proposed Prisma records use opaque IDs and UTC timestamps. Portable IDs are untrusted strings scoped to the source. Resolve destination foreign keys exclusively through owner-scoped lookups.

| Record | Fields and constraints |
| --- | --- |
| MoveExport | ownerId, unique nullable activeOwnerId, status, createdAt, expiresAt, token digest, sealed link material, blob key, size, safe error |
| MoveBatch | adminId, createdAt, child imports with unique batch row number |
| MoveImport | batchId?, path, starterId?, signup session digest?, targetId?, source kind, protected blob or sealed URL and transfer material, masked label, source namespace, snapshot digest, review revision, approved decisions, status, createdAt, purgeAt, lease generation and deadline |
| MoveAttempt | importId, sequence unique within import, mode, start/end, state and failure code |
| MoveStep | unique attempt and ordinal, status, counts, safe warning codes, timestamps and checkpoint |
| MoveMapping | unique target, source namespace, entity kind and source ID, local ID and resolved slug where relevant |
| MoveDelivery | unique purpose and export or new account ID, delivery state and provider receipt |

## State and concurrency

- Lock owner, revoke old active row and insert pending export atomically. Pending becomes ready or failed. Publish staged blob and readiness mail intent only if still active and before creation + seven days. Revoke on deletion, replacement or expiry, clear secrets immediately and retry physical removal including orphaned worker files.
- Import proceeds from staging to review to queued, running and successful or failed. Invalid rows fail independently. Abandoned previews expire. Review binds principal, target or new-account reservation, content digest and outcome hash. Serialize confirmation by row lock. Check current destination facts again inside each affected transaction. Return changed proposals to review. Unique normalized email and username constraints settle races.
- Personal target derives from session. Signup and admin create user once in profile transaction with target assignment and unique setup intent for admin creation. Signup transfers report ownership to that user. Never store raw passwords. Use normal password hashes and verification gates. A failed attempt retains its assigned target.
- Lease one worker per import and serialize writes per target. Check lease generation at commit, retry serialization failures with bounded backoff. Commit domain writes, mappings, counts and step success together. Record failure separately after rollback. Resume skips committed steps. Repeat starts a new attempt using the same mappings. Refreshed content requires new review and reconciliation from profile. Never redirect a retry to a new target.
- At creation + 30 days erase staged inputs, original addresses, snapshots and sealed secrets regardless of status. Require fresh input after purge. Keep safe reports, target binding and deduplication records. Check remote availability again for link retries.

## Ordered units of work

1. Profile applies portable preferences through a versioned allowlist with schema drift tests. Protect destination identity, authentication, role and lock on updates. New self-service accounts receive ordinary privileges only.
2. Schedules map rules, overrides, travel, absences and defaults. Never copy foreign user IDs.
3. Event types resolve prior mappings first, then owned matching slugs, then create. Distinct conflicts take first free -2, -3 etc. Persist choices and translations.
4. Apps map supported connections and calendar selections, destination calendars and event settings to local credentials. Validate provider-specific payloads and constrain provider endpoints. Warn on unsupported or unavailable grants.
5. Bookings require matching target ownership for any UID update. Reject unrelated collisions generically. Replace owned child sets and remap references, recurrence, seats and reschedule chains. Preserve original management identifiers and eligibility rules. Use null plus warning for missing type without a safe mapping. Never delete omitted entities.
6. Images stage validated raster copies before atomically switching local references. Keep existing local image or placeholder on failure. Sweep unreferenced staged objects.
7. Webhooks upsert by mapping with active explicitly false. Distinct subscriptions may share a URL. Validate destinations again on deliberate activation.

Namespace mappings by canonical source instance and exporter plus provider kind. Treat this as a deduplication hint only. Confirm ownership of every mapped row before reuse. No booking lifecycle dispatch, calendar writes, attendee messages or webhook sends in any step.
