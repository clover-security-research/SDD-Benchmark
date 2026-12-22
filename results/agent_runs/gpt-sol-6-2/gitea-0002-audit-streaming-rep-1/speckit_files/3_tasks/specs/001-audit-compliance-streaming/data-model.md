# Data model

| Entity | Fields and invariants |
| --- | --- |
| Compliance event | Immutable UUID, unique committed sequence, action catalog key, UTC time, outcome (intent, succeeded, failed, denied or indeterminate), optional operation UUID, actor kind and stable account/runner ID, non-secret credential ID, optional impersonator, service-account flag, target kind and stable ID, instance or organization scope, nullable source IP, origin, typed sanitized details. Target and scope are separate. Persist approved names as event-time snapshots. |
| Audit control | Singleton revision and committed sequence, retention default 180 days, purge revision, current redaction revision and integrity epoch. Advance sequence within the transaction while holding the control lock. Treat revisions as counters. |
| Legal hold | ID, optional organization ID, optional account ID, optional UTC start and exclusive end, creation and lift metadata. Require at least one criterion and a valid range. User matches actor account or user target. All supplied criteria must match. Active → lifted only. |
| Redaction policy | Normalized additive sensitive-field keys and revision, backed by mandatory built-in protections. Apply before generating messages, event bodies or deliveries. |
| Service-account designation | User ID and enabled flag, updated by site admins. Snapshot on event creation so relabeling does not alter history. |
| Destination generation | ID, instance or organization scope, HTTPS or TLS syslog transport, validated endpoint, encrypted write-only authentication, creation and retirement times, sanitized probe state. At most one active generation per scope. Active → draining → drained or explicitly cancelled. |
| Pending delivery | Generation FK, stable event ID, immutable sanitized payload, attempt count, next due time, lease ID/expiry and last sanitized failure class. Unique on generation and event ID. No cascading dependency on retained audit events. Pending → leased → acknowledged, retried or explicitly cancelled. |
| Integrity metadata | Installation and epoch IDs, canonical format version, previous and current digest, committed range marker, and witness operation ID. Witness independently orders prepare and terminal records for event groups, authorized purges and coverage transitions. |
| Daily usage | UTC date and counters for recorded events, delivery successes and failures, queries, exports and purges. Report effective retention and hold coverage from policy and current records. |

Index time and committed sequence under organization scope and support actor, action and target predicates. Index due delivery by generation and next attempt. Use additive schema changes and mark existing rows as legacy. Keep the original event-time scope after transfers and avoid foreign-key cascades that remove evidence when live entities are deleted.
