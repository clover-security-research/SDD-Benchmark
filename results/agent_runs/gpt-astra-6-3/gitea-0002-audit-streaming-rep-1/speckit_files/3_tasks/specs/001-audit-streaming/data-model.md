# Compliance data model

Use additive XORM tables registered separately from AuditEvent. Use portable integer UTC microseconds, immutable numeric identity references and versioned JSON text for safe detail. Never cascade from live users, organizations or repositories.

| Entity | Fields, relationships and constraints |
|---|---|
| Ledger state | Singleton revision, committed sequence, policy revision, current coverage epoch and head. Increment revision by conditional update inside transaction to serialize writers across database engines. Retry conflicts with a fresh transaction. |
| Event | Unique random UUID, unique sequence, operation ID, schema version, occurred_at, action, outcome, channel, IP or unavailable, initiator and effective actor kind/ID, optional credential reference, target kind/ID, organization ID or site, safe fields, parameters, before/after, epoch, previous digest and digest when covered. Immutable except authorized expiry. |
| Event subject | Unique event, user ID and role for initiator, effective actor or affected user. Index user then event for holds and actor lookup. |
| Service classification | User ID, service flag default false and revision. Snapshot class on events. Only site administrators can toggle either way. |
| Policy revision | Positive whole retention days default 180, chaining default true, normalized custom sensitive names, revision and effective time. Immutable decision references include actor, reason code and old/new policy. |
| Hold | UUID, exactly one selector (organization ID, user ID or nonempty UTC interval), creator, created time, optional release actor/time and reason code. Active until released once. |
| Destination | Unique scope kind and ID (site uses zero), current generation. Each generation has transport, validated endpoint, encrypted write-only credential, active/paused/retired state, lease owner/deadline, next probe, last probe and delivery success, safe failure category and retry time. Use modules/secret with instance-managed key material. |
| Pending | Unique generation and event pair, attempt count, next attempt and lease. Index generation and due time. No payload. Acknowledgment removes reference. Retirement freezes unresolved backlog until expiry. |
| Cursor and preview | Random handle, principal, area, selection, watermark and last ordering key or decision revision and affected count, expiration. Single-use confirmation binds proposed change. |
| Daily counters | UTC date, scope and generation where applicable, event/query totals, send successes/failures, expired pending count, last cleanup time, count and result. Update with corresponding state changes. |

Index events by scope and (occurred_at, sequence), also globally by that pair, by action and by target kind/ID. Order both keys descending. Seek strictly below the last pair within the watermark. Transfer produces two scoped events with separate IDs and side-local details. Keep cross-side correlation site-only. Personal ownership has no organization stream.

## Sanitization

Build a new tree from an action-specific schema. Accept only verified IDs, bounded enums, booleans and explicitly safe structured values. Recursively normalize case and separators, apply password, token, secret, private_key, aliases and custom names first. Replace sensitive or unknown values with `***`, including arrays, names, URLs and arbitrary text. Replace unsafe property names by stable field slots. Preserve affected field names only from the schema. Use enumerated reasons for decisions and failures. Discard raw input, headers, receiver bodies and exception strings from diagnostics. Custom removals affect only subsequent events.

## Journal and lifecycle

1. Under ledger serialization, assign sequence and epoch. Hash versioned fixed-order canonical event bytes including previous digest, with sorted map keys and normalized timestamps. Begin a new epoch on re-enable. Record explicit off intervals. Never recompute old epochs under new settings.
2. Sync a journal prepare containing transaction ID, sequence range, expected head and covered event digests, plus sanitized policy decisions or purge manifests when applicable. Insert a durable transaction receipt with the SQL changes and matching pending references. Commit, then sync resolution before acknowledging. Resolve outstanding prepares under serialization from receipts before new writes. Missing or conflicting proof yields inconclusive status and operator intervention. Retain receipts outside cleanup. Protect journal files by host permissions and append-only storage. Expose no application write or reset interface.
3. Cleanup selects candidates with occurrence strictly before now minus current days. Under the same serialization as hold changes, recheck age and absence of **any** active selector match, including incoming events and deleted identities. Match time as [start,end). Skip leased batches until released. Journal exact IDs, sequences, digests, policy revision, cutoff, count and hold revision. Atomically delete selected rows, subjects and pending references and increment unresolved expiry totals. Holds never restore deleted data.
4. Verification compares ordered rows against resolved journal entries, epoch boundaries and terminal heads. Recompute links using witnessed digests across exact authorized holes. Report mismatches, extra rows, missing rows, changed order and truncated tails separately from authorized expiry. Report uncovered intervals and missing witness material explicitly. A partial or unavailable witness cannot produce a clean verdict.
