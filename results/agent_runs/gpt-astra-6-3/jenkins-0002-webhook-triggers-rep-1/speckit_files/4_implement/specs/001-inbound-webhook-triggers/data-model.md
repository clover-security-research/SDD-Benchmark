# Webhook data model

All IDs are opaque strings. Use independent random UUIDs for hooks and arrivals. Keep external IDs case-sensitive and scoped to a hook.

| Record | Fields and invariants |
|---|---|
| Source | Full job name, generation, ordered hook IDs. Serialize mutations per source, including conversion. Maximum 20 active or disabled definitions combined. Maintain unique reverse ID index. |
| Hook | ID, revision, name, preset, enabled, nonempty event set, optional glob, ordered mappings, distinct additional full names, optional approved callback, encrypted secret, creator, owner, last editor and timestamps. Required name and valid preset. Only explicit transfer changes owner. |
| Audit entry | Hook ID, revision, actor, time, operation, changed field names. Append with the configuration change. Never store secret values here. |
| Mapping | Unique nonempty target, compiled path per contract. Reject malformed paths and duplicate targets on save. Reserve callback_url. |
| Arrival | Internal key, hook ID, external ID, received time, peer IP, authenticated flag, event, ref, original ordered headers/query/body in protected storage, safe preview, mapped values and truncation flags, decision, reason, processing revision, optional parent key and replay actor. Discard proof and credential headers before storage. Unverified bodies have no replay blob. |
| Reservation | Hook and external ID, first authenticated key, visible authenticated count, outstanding count. Release only when both counts reach zero. Maintain replay suffix counter and check collisions atomically. |
| Target | Arrival and distinct full name, bound job generation, dispatch UUID, owner ID, authorized revision, validated parameters, queue ID, run externalizable ID, number, URL, result, times and reason. Unique per arrival and target. |
| Callback | One per arrival, selected destination protected at rest, frozen report, next due time and ordered attempts with time, safe destination, status/error, latency and sanitized response prefix. |
| Settings | Positive worker count 4, visible records per hook 500, timeout seconds 10, initially empty approval list. Separate system property defaults true. |

## State transitions

1. Unknown hooks have no record. Failed proof records rejected without reservation. Invalid envelopes never enter dispatch. Valid authenticated admission atomically creates a duplicate, disabled or waiting record in that order of precedence. Replays allocate fresh IDs in the same transaction.
2. Waiting becomes processing, then disabled, filtered, rejected if no target scheduled, or triggered. Persist individual decisions. Freeze target set at dispatch. If configuration changes before enqueue, revalidate scope and deny stale authority. Deleted hooks cannot start new work.
3. Target moves from planned to skipped or dispatch intent, then queued, running and completed. Cancellation terminates queued work. A run can appear before queue ID capture. Correlate by dispatch UUID and make updates idempotent. Preserve terminal snapshots after run deletion.
4. Close scheduling before testing the all-terminal condition. No runs or no address means skipped. Otherwise transition to blocked or due, sending, retry due, succeeded or failed. Aggregate only completed runs with Result.combine. Persist deadlines across restarts.
5. Evict oldest visible arrivals per hook independently. Pin unfinished work, callback state and reservations outside that window. Compact unreferenced blobs after durable checkpoint replacement. Preserve replay linkage by key without extending original visibility. Redeliver creates a new record and never rewrites the original.
