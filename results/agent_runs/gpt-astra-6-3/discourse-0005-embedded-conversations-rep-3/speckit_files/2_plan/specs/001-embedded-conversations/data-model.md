# Phase 1 data model

All proposed records use tenant-local PostgreSQL IDs and UTC timestamps. Use additive migrations and concurrent indexes for populated tables. Keep new private fields out of generic serializers.

| Record | Fields, relationships and invariants |
|---|---|
| EmbeddableHost | Existing host, allowed_paths, category, tags, author and CSS. Add nullable ordinary group ID, commenting and intranet booleans default false, optional HTTPS login and feed URLs, configuration version, next_due_at indexed for scheduling. Group deletion nulls assignment. Category changes affect creation only. |
| Host credentials | Unique host ID, encrypted current and previous random secrets, rotated_at. Lock for replacement, discard older key immediately and purge previous after one hour. Admin-only issuer public key and approved destination references separate from desk-writable fields. |
| Reader link | Unique (host_id, subject), user_id indexed. Never retarget on email change. Lock first by subject then normalized verified email, recheck inside transaction and retry uniqueness races. Reuse confirmed match, otherwise create confirmed user via core username suggestion. Reject ambiguous or unconfirmed collisions pending confirmation. Preserve existing profile, badges and trust. Track last imported avatar URL digest, queue creation/change fetch and swap only after success. |
| Embed session | Unique opaque token digest, host, link, canonical article key, feature generation, expires_at. Active until assertion expiry or revocation. Purge expired sessions. Redis holds single-use transfer digests bound to session, topic and user for at most 60 seconds. |
| TopicEmbed | Add indexed immutable owner host ID. Null means unbound legacy. Retain retired owner ID on deletion to prevent reassignment. Under shared URL lock bind only unique matches, reject alias conflicts. Preserve topic, opening post and existing revisions. |
| Embedded reply | Unique post_id, host_id, user_id and source submission ID unique within session. Persist origin through queued review approval, use existing Reviewable linkage while pending. Published → edited, hidden or deleted under native rules. Existing forum replies count in reports but lack embed author controls. |
| Feed state | One per host with checked_at, outcome (never, empty, success, failure), optional HTTP status, entry_count, safe preview, failure code and lease expiry. Pending entries unique by host and article key with first_seen_at, source version, last successful digest and retry state. Commit status on failure without replacing good content. Clear obsolete work on feed change. |
| Daily participation | Unique (host_id, forum_date, topic_id, user_id), signed_in and continued flags. Upsert once per event kind, record successful transfer only. Index host/date/topic. Retain rolling window plus boundary day. No raw tokens or email. |
| Audit | Existing staff action log records actor, host ID, timestamp, action, target IDs and changed field names only. Reviewable history retains decisions. No values, credentials, excerpts or private identity fields. |

Host deletion removes credentials, links, sessions, feed state and pending work. Retain forum accounts, topics and audit history. Revalidate active host for delayed jobs. Respect core user deletion and anonymization by dropping affected links, sessions and participation identifiers.

## Aggregation

Use forum timezone midnight through exclusive next midnight, including DST transitions. Rolling window includes today and 29 preceding dates. Scope by current readable owned topics before grouping. Count published non-deleted regular replies excluding opening posts, hidden and held content. Use post creation date for article totals, distinct commenters and CSV maximum timestamp. Count distinct signed-in users across days. Continuation numerator intersects that cohort with successful transfers in window. Conversion intersects it with published embedded authors in window. Divide by cohort size, return null for empty denominator. Keep article-level joins separate to prevent multiplying counts.
