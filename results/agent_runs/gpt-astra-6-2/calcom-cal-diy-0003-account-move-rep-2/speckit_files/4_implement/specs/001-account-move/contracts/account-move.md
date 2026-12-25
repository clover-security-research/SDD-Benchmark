# Account Move v1 interfaces

## Archive

Serve a ZIP attachment named with the `.calmove` suffix and application/octet-stream. Names below are case-sensitive, at archive root, exactly once. JSON uses UTF-8. Use opaque string source IDs consistently (including decimal strings for database IDs), ISO 8601 UTC instants, IANA zones and explicit nullable optional relationships. The manifest and profile are objects. Other sections are arrays, including when empty.

| Entry | Required shape and relationships |
| --- | --- |
| manifest.json | formatVersion (integer 1), sourceInstanceUrl (canonical absolute HTTP(S) origin/base), exportedAt, sourceUserId, counts keyed by array section. Optional independent signed email-verification evidence. |
| profile.json | sourceId equal to sourceUserId, email, username, portable profile/preferences DTO, absolute photo and banner URLs where present. Optional admin review hints for source role/lock carry no authority. |
| schedules.json | Tagged schedule, rule, date override, travel and out-of-office records with source IDs, parent keys, timezone and local time or dated intervals. Preserve default schedule association. |
| event-types.json | Source ID, personal slug, schedule refs, portable event configuration including locations, booking fields, limits, sanitized app settings, translations and images. |
| apps.json | Owned app ID/type, credential source ID, versioned protected grant when supported, selected and destination calendar descriptors with external IDs and parent references. Cal.com conversion uses reconnect hints. |
| bookings.json | Hosted records with uid, host source ID, timestamps, status, mapped event type, recurrence/reschedule and calendar identities, attendees, seat IDs where applicable, answers and external references. |
| webhooks.json | Source ID, subscription URL, triggers, payload template and optional event-type refs. Destination always sets inactive. |

Reject malformed JSON, unsupported versions, duplicate source identities, duplicate or unexpected ZIP entries, paths, links, invalid envelopes and size overflows before confirmation. Stream and cap both received and expanded totals (configurable, default 200 MB each). Count actual records. A count mismatch after an edit is a warning. A missing referenced parent skips its dependents with a reason. Treat importable preferences and per-app metadata as typed fields and strip secrets. A new portable field requires a codec classification and round-trip test. Never infer deletion from absence.

## Web controls

Proposed operation names below are internal. Validate inputs with Zod. Derive actor/target server-side. All endpoints and workers check the global flag. Rate-limit anonymous staging, verification and download attempts and apply per-owner staging quotas.

| Operation | Request and access | Successful result |
| --- | --- | --- |
| createExport / currentExport / deleteExport | Authenticated owner. Creation replaces current generation atomically. | Job ID, state, expiry, size when ready. Owner can retrieve link and separate connection transfer code through authenticated settings. Delete immediately revokes access and queues durable erasure. |
| GET download | Opaque random bearer scoped to one export. Compare stored digest, state, generation and expiry. | Stream ready archive repeatedly until revoked or seven days old. Use private no-store, attachment and no-referrer headers, redact token from access logs. Uniform unavailable response for invalid or inactive links. |
| stageUpload / stageLink | Settings session, signup session bound to an opaque HTTP-only nonce, or admin for batch entries. Dedicated streaming route for binary upload. Link body carries source URL. | Immutable private input ID, display-safe label, digest and expiry. Hide URL userinfo, query, fragment and bearer path components. |
| convertCalCom | Signed-in actor, source base default https://api.cal.com/v2, temporary bearer key. | Same staged input type and reconnect hints. Do not store key. Enforce same-origin authorization on all paginated and redirected reads. |
| preview | Staged ID, optional connection transfer code, entry point. Admin supplies per-member role and lock decisions. | Expiring actor-bound preview ID/version, proposed username, slug mappings, section counts by create/update/skip, localized warning/conflict codes and missing dependencies. Show no third-party booking details. |
| confirm / confirmBatch | Preview ID/version and idempotency key. Signup also supplies password, signup session and any verified claimant proof. Admin reconfirms decisions per member. | Report ID per accepted member and a per-entry outcome for skipped conflicts. Duplicate submission returns same IDs. Revalidate target, registration/authorization, input digest and proposed allocations. Stale decisions require fresh preview. Queue asynchronously. |
| cancelPreview | Preview owner or bound signup session. | Revoke staging access and schedule cleanup. Destination account and business records remain intact. |
| getReport / retry / listMoves | Initiator or instance admin for report and retry, admin only for paginated list. Signup binds resulting report to new account. Retry always targets original account. | Entry point, safe source label, target, timestamps, state, ordered step counts, warnings and retryability. Expired input prompts for fresh staging/preview. Never overwrite the original run's audit outcome. |

Errors carry a stable category (invalid archive, size limit, unavailable input, unauthorized, registration closed, stale preview, conflict, outbound policy, timeout, remote status or storage failure). Download errors may include upstream status and at most 1 KB of safely redacted text, otherwise only the category. Do not echo submitted keys, raw URLs, bodies, answers or grants. Recheck flag at download, confirmation, retry and worker boundaries. Cleanup remains active while disabled.

## Network and account notifications

Budget 60 seconds per remote request including body, five redirects and configurable 200 MB per response by default. Limit aggregate staging separately. Reject credentialed URLs for Cal.com and require a fresh key to reread. Resolve images to destination-owned storage before changing a live image field. Export readiness mail goes only to the owner. Admin creation sends one set-password mail per new user, preserving lock state. Local signup verification mail is conditional on the verification decision. Use idempotent dispatch for these account emails. No step dispatches attendee notifications, outbound webhooks or external event writes.
