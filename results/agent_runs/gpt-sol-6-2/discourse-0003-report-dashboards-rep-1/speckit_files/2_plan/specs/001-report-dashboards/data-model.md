# Data Model — Report Dashboards

All records are site-local. Use plugin tables with foreign keys where the target is persisted and indexes for dispatch and group reads.

| Entity | Fields and relationships | Invariants |
|---|---|---|
| Dashboard | group ID, layout revision, timestamps | Unique per group. Empty layout can be represented without creating a row on GET. |
| Appointment | group ID, user ID, appointing actor | Unique pair. Owner/admin may appoint only current members. Remove on membership loss and check effective membership at use time. |
| Report grant policy | existing QueryGroup, external publication approval, definition export approval, approver and approved definition revision | Admin-only approvals. Require the current destination grant for all actors. Invalidate approval when definition changes or the grant is removed. |
| Tile | dashboard and report references, title, normalized saved parameter object, visualization, size, position, editor, result revision, last refresh requested/attempted timestamps | Title at most 120 characters. Enum and position validation. Full reorder has unique members and contiguous positions. Enforce tile cap under dashboard lock. Changes to editor, report or parameters invalidate the execution context. |
| Snapshot | tile ID, execution revision, definition fingerprint, bounded typed columns and rows, truncation metadata, refreshed timestamp | One current snapshot per tile. No serialized cards or executor-visible presentation metadata. Successful empty result has zero rows. Separate failure state preserves a compatible prior result and its true age. |
| Subscription | dashboard ID, optional tile ID, creator ID, self/team kind, default cadence, local time, timezone, weekly day, format, skip-empty setting, external approval and retirement state | Manager owns team authorization. A member self-subscription has one account recipient. Tile scope must belong to dashboard. |
| Recipient | subscription, account ID or normalized email, status, schedule/format overrides, next due UTC, private management digest, invitation digest and expiry | Exactly one target. Unique normalized external address or account per subscription. Pending and confirmed external addresses count under a subscription lock. Private management link remains stable across edits. |
| Delivery occurrence | recipient, local occurrence date, due instant, claim/lease state, message identity, delivery reference | Unique per recipient/local occurrence date. Indexed due/claim status. States queued, working, delivered, skipped, failed and uncertain. Retry only when delivery state can be safely resolved. |
| Share | tile, issuer, secret digest, expiry, revoked timestamp, view count | Unique digest. Expiry is optional for Never. Permanent revocation. Increment only successful page views. |
| Embed permission | tile, enabling manager, enabled state, publication revision | One per tile. Host keys reference existing EmbeddableHost records. Challenge replay state is short-lived and site-scoped. |
| Import preview | actor, destination, file digest, dashboard revision, explicit admin options, expiry | Temporary opaque confirmation handle. Revalidate file and policy on confirmation. |

## Lifecycle

- Tile refresh moves pending to ready or failed. Execute outside write locks, then publish only if the tile, editor authority, grant and definition still match. Configuration or report edits discard incompatible snapshots immediately. Refresh failure and legitimate empty are distinct.
- Manager role or membership removal immediately fails current policy and retires affected creator-dependent publication and team schedules. Permission restoration alone cannot revive them. Editing under authorized management establishes tile refresh ownership again. Reissue public links and explicitly re-enable embeds or recreate team schedules. Persist revocation at grant, membership and role mutation boundaries, including bulk changes. Check persistent revocation even if a grant or membership has since returned.
- Recipient transitions are pending to confirmed, withdrawn or expired. Confirmed recipients may pause, resume or unsubscribe. Cancel outstanding occurrences on changes that invalidate a claim. Removal invalidates the management credential.
- Tile removal or dashboard replacement retires tile-scoped subscriptions and publication and clears tile snapshots. Dashboard subscriptions continue against the latest committed layout. Write activity with actor IDs and non-sensitive labels in the same mutation transaction where possible.
