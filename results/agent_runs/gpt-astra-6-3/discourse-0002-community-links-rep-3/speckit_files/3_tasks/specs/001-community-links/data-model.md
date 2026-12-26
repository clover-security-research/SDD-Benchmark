# Phase 1 data model

Use plugin-owned community_links_ tables per tenant, bigint local keys, random public UUIDs, UTC timestamps and database constraints. Never interpret peer identifiers as local primary keys.

| Record | Fields and invariants |
|---|---|
| Site and link | Stable installation UUID, peer UUID, normalized base URL, title, logo, unique handle, protocol, discovery URL, declared and approved origins, last success each way. Lock site for capacity checks. Unique live pair and pending address. Pending → active → removed, expired pending cannot activate. |
| Invitation and keys | Link, invitation ID, encrypted seed, intended addresses, expires_at, consumed_at, proof state, encrypted current and previous key versions and rotation time. Consume once under lock, erase seed after derivation. Keep matching key independent of rotation. |
| Bridge | Link, local and peer roots, proposer and approver references, direction relative to proposer, generation, group, backfill limit, snapshot watermark and cursors per sender. Proposed → accepted/backfilling → live ↔ paused, any state → terminal removed with reason and cutoff. Preserve interrupted phase. |
| Category mapping | Bridge and unique source path IDs map to local category IDs. Lock tree changes and reject intersecting reserved roots at proposal and acceptance. Recheck reparenting, suspend conflicting scope. Create missing descendants under mapped parent with inherited local restrictions. |
| Topic and post mappings | Unique local topic, immutable bridge, origin site and topic UUID, source URL, last shared path, canonical revision and sequence. Unique origin post within topic, local post ID, parent UUID, canonical position, remote author, provenance and deletion state. Retain tombstones across recovery and moves. |
| Identity and grant | Unique (link, remote user ID), staged user ID, current resolved user, username, name, avatar and profile. Separate nonunique (link, fingerprint) index with user ID. Per-bridge author grant and role revision. Reconcile old and new user on rematch or withdrawal, remove membership only after last applicable grant. |
| Media | Source upload identity, post revision, resolved owner, local Upload ID, secure status, outcome and sanitized error. Reuse only within equivalent access scope. |
| Flag | Unique shared flag UUID, mapped post, local Reviewable and score reference, outcome, actor site, decision revision. Pending → decided once under topic authority lock. |
| Delivery and attempts | Unique (link, event UUID, flow), bridge generation, topic, per-sender sequence, canonical revision, encrypted payload, queued/received/due/applied times, retries and state. Index due work and unique stream positions. Append attempts with status, duration and redacted error. |
| Removal | Link cutoff, retired bridge snapshots including prior directions, verified outstanding event commitments, expiry. Independent bridge removal never qualifies. Retain partner label and date for history. |

Queued → claimed with expiring lease → applied/acknowledged, held, retryable or terminal. Commit inbox effects, mappings and cursor together. Keep deduplication receipts for 30 days from processing and activity for 30 days from occurrence. Purge payloads on completion or expiry, preserve mapping uniqueness. Wipe retired verification material after grace. Record lifecycle actions in UserHistory separately.

Persist weekly aggregate counts before pruning. Count each original regular reply once by origin site versus starter site. Compare median creation-to-first-eligible-reply time for same-site bridged and unbridged starts in the same cohort, reporting unanswered counts separately. Retain aggregate counts only for adoption reporting.
