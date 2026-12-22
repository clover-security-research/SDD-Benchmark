# Data model

| Entity | Fields and relationships | Invariants |
| --- | --- | --- |
| Realm | Creation permission group and Feed Bot relationship | Members default, Everyone forbidden. Bot provisioned for each eligible realm. |
| ChannelFeed | ID, realm, immutable creator, destination stream, resolved name and topic template, interval, company-network mark, sanitized host, portable URL when safe, authentication mode, encrypted secret payload | Realm, stream and creator agree. Interval in 5/15/30/60. Validate topic template and expanded topic against existing topic rules. Protect the full URL whenever safe separation is uncertain. |
| Fetch state | On ChannelFeed: configuration revision, claim identifier and expiry, next due time, validator source identity, ETag, Last-Modified, last attempt and status, failure count and start time, optional notice message ID, pause reason | Indexed active due time. Only a matching claim and revision can commit. Source or credential changes invalidate validators. Notice belongs to the current failure streak. |
| SeenFeedItem | Feed FK, digest of normalized GUID/ID or fallback link, optional posted message FK | Unique on feed and digest, independent of poll revision. Use the same effective identity namespace for each parser. Overflow and older seed items are recorded. Message deletion clears its association. Feed deletion removes seen state. |
| Topic reference | Realm, opaque ID, current stream and subject, optional merge target | Resolve references inside the realm. Whole-topic moves and renames update the current location. Merge references converge on one destination with no cycles. References survive message deletion. Issue a distinct reference when a retired topic name is reused. |
| Account feed generation | Per-user opaque generation | Rotate atomically on reset and deactivation. Reactivation retains the rotated value. |
| Reader link and cache | Signed or spectator URL, authorization scope, canonical narrow, optional stable topic reference, format, authorized result fingerprint | No row per URL. Render cache TTL at most five minutes. Cache eviction has no impact on correctness. |
| OPML entry | Name, portable address, destination name, topic, interval, auth mode and optional replacement-required marker | Transient parsed record. No credentials or company-network approval. Match duplicates against normalized portable settings and resolved destination. |

## Transitions

- **Create** — Validate actor, destination and source. Fetch before writing, then atomically seed up to three newest items in chronological posting order and record older identities. An empty source starts active with no messages.
- **Active delivery** — Claim due work and fetch outside the transaction. Recheck claim, revision and destination before recording seen items and posting. Treat a 304 as success and clear the failure streak. Deliver unseen items from the ten newest eligible items with overflow counted as seen. Update the due timestamp without catch-up bursts.
- **Failure** — Record a finite failure category. On the third consecutive failure, create one notice and persist its message ID. At the first failure check after seven continuous days, pause and update that notice if it remains editable. A blocked destination defers all posts, including notices, without consuming unseen items. Retry eligibility on subsequent due checks.
- **Maintenance** — Edits retain creator and history. A source-affecting edit is verified before replacement and clears stale validators. Pause, resume, delete and edits invalidate outstanding claims. Manual resume starts a fresh failure streak. Missing setup data keeps an imported feed paused until completed.
- **Delete** — Remove subscription state and broadcast an authorized removal. Existing delivered messages follow normal Zulip message retention.
- **Revoke** — Rotate an account's link generation before returning success or completing deactivation. Enforce visibility changes during the next feed query.
