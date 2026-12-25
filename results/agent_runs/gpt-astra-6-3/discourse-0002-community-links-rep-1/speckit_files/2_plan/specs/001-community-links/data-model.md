# Persistence and invariants

Use plugin-prefixed PostgreSQL tables with local bigint keys, opaque UUIDs on the wire, UTC timestamps, foreign keys and database uniqueness. Retain mappings independently of expiring delivery data.

| Record | Fields and relationships | Constraints and lifecycle |
| --- | --- | --- |
| Site | Persistent UUID, protocol version, local sequence | Singleton per tenant, stable across address changes. Regenerate on independent clones. |
| Link | UUID, partner UUID, normalized base, display name, unique handle, metadata, invitation digest, expiry, encrypted current and previous keys, key IDs, rotation and removal times, directional last success | Pending → verified → active → removed. Expire unused codes at seven days. Partial unique current partner and base indexes. Count pending including verified and active under lock. Reinvite with new UUID. |
| Destination | Link, purpose, host, port, approved addresses, approving admin and time | Intersect current announcements with approval. Newly private targets wait for approval. |
| Bridge | UUID, link, two root identifiers, local direction, acceptance sequence, history watermark, pause flags, group ID, end reason and time | Proposed → active after reciprocal consent ↔ paused while either flag set → removed. Preserve last active scope for unlink only. |
| Category mapping | Bridge, origin site and category ID, local category ID, relative slug path | Unique origin within bridge. Lock parent on first use. Never bind an unrelated same-slug category automatically. |
| Shared topic and post | Bridge, origin site and ID, local ID, topic mapping, parent mapping, canonical sequence, revision, deletion state | Unique local object and unique origin tuple per object kind. Topic owns bridge permanently across moves. Posts and parents must share topic. Keep deletion tombstones for recovery. |
| Email index | Local user ID, SHA-256 of lowercased primary address | Indexed digest, one row per user. Revalidate active status and current primary on lookup. Update on change or removal. |
| Association | Unique link and remote user ID, current resolved user, nullable persistent staged user, profile metadata, attribution kind | Resolve on each declaration. Unique active digest match wins, else reuse staged user. Preserve historical authors. No account merging. |
| Moderation grant | Bridge, association, resolved user, declaration version | Keep newest only. Reconcile old and new memberships by remaining grants. Remove generated assignments and privileges on teardown. |
| Delivery | Link, bridge, direction, event UUID, topic key, sender sequence, queued and received times, digest, receipt, payload, attempts, due time, outcome, latency, sanitized errors | Unique link/direction/event, ordered topic index and partial due-work index. Pending → held or processing → applied, failed, expired or cancelled. Retain dedup and history 30 days, purge terminal bodies promptly. |
| Shared review | Flag UUID, post mapping, local reviewable ID, reporter origin, reason, resolution, actor and version | Unique flag per link. Open → resolved once under topic-home lock. Map multiple reports to native queue grouping. |

Generate an ownerless staff-visible group per bridge using category slug plus `-partner-mods`. Insert a numeric discriminator before the suffix for collisions. Never reuse unrelated groups. Staged accounts use a sanitized partner username, dot and handle with numeric collision suffix, no email, credentials, login, tokens or ordinary memberships. Preserve partner display name and avatar separately.

Store staff audit actor, event, target and time independently of delivery retention. On unlink preserve dated attribution, mappings and minimal verification material. Erase retired secrets when their applicable verification windows end.
