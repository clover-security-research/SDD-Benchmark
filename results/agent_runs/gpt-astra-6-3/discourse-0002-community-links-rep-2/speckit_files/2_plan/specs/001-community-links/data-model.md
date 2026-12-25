# Community Links data model

Use plugin-prefixed PostgreSQL tables scoped to the current Discourse database. Use native integer references locally and opaque UUIDs for protocol identities. Store all times in UTC. Never reuse a removed generation's identifiers.

| Record | Fields, relationships and invariants |
| --- | --- |
| Site identity | Persist one stable site UUID and protocol version per site. Reissue identity for an independent clone before enabling. |
| Link | UUID, local and peer site IDs, normalized base URL including subfolder, display name, verified title/logo/upload origins, local private grants, version, state, verified_at, last_success_in/out, removed_at. Partial unique current peer by URL and by known ID. Lock site capacity while reserving or activating. |
| Invitation and keys | Link, code digest, target origin, issued/expires/consumed times, confirmation ID, encrypted current and previous keys with key IDs and expiry. Never store plaintext codes. Pending reservations expire after seven days. |
| Bridge | UUID, link, local category, remote root ID, proposed direction relative to proposer, approvals and actors, generation, state, history cutoff/cursors per sender, moderation group ID, removal snapshot. Unique current root per site and unique pair per link generation. |
| Path | Bridge, origin site and descendant ID unique together, parent mapping, local category. Create in parent order under the approved root with receiving ACLs. Disambiguate slug collisions without adopting unrelated categories. |
| Topic and post maps | Unique local topic across bridges, unique (origin site, origin topic) and unique local post plus (origin site, origin post). Store bridge, original URL, counterpart IDs, last valid placement, outside marker, per-field order keys, post parent identity, source raw, author association, order key and deletion marker. Retain tombstones through recovery. |
| Media mapping | Post, source revision, attachment identity, original reference, local Upload, outcome and error. Unique per revision and reference. Reject stale completions. |
| Fingerprint | Local user ID unique, indexed SHA-256 of UTF-8 lowercased primary email. Batch backfill, update on primary change/removal and recheck active status and current address at match. Never serialize addresses. |
| Author and role | Unique (link, remote user ID), handle, profile URL, avatar, partner name, optional stable shadow user ID, current match. Snapshot credited user per post. Unique (bridge, author) declaration with latest order key and granted user ID. Revoke stale membership on rematch. |
| Review pair | Shared flag UUID unique, post map, origin, unique local Reviewable ID, peer ID, pending proposal, accepted decision ID, action, actor, resolved_at. Lock pending row for first commit. |
| Delivery | Unique (link, flow, event UUID), bridge, topic key, stream sequence, queue time, kind, payload digest, protected payload, status, attempts, parent retries, next_due, received/applied/ack times and sanitized failure. Unique sender sequence per stream. Index due work and topic order. Persist contiguous cursor and watermark per stream. |
| Audit and aggregates | Append actor/site, action, object IDs and time for lifecycle transitions. Keep daily link/flow counts, latency distribution and weekly attribution/reply cohorts separately from short-lived delivery details. |

## Transitions

- Pending → verifying → active only after mutual confirmation. Cancel preview leaves invitation usable. Failed lookup never extends expiry. Retry incomplete confirmation by ID. Removed is terminal. Rotation swaps keys atomically with the peer at an agreed instant. Reject overlapping rotations during grace.
- Proposed → backfilling → live, with pause preserving the prior phase and cursors. Zero history skips backfill. Removal from any state cancels work and detaches the ownerless staff-visible group named `<slug>-partner-mods` (suffix on collision). Never reuse an unrelated group. Snapshot eligibility before link removal for late deliveries only.
- Queued → in flight → acknowledged or retry → exhausted. Paused work ages from original enqueue. Inbox received → waiting → applied or terminal failure. Commit dedupe, map changes and local effects together, enqueue dependent jobs after commit. Retain history and dedupe for 30 days, discard sensitive payloads when no longer required. Keep durable stream cursors, maps and removal notices.
- On removal, retain local content and author display, deny new remote participation and revoke partner roles. Purge remaining verification material after the inbound window and notice processing. Late work cannot grant roles.
