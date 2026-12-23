# Data Model: Community Links

This is a logical model for planning. Exact column types and indexes are implementation decisions, but the stated uniqueness and lifecycle guarantees are required.

## Site settings

| Setting | Type / default | Validation and behavior |
|---|---|---|
| `community_links_enabled` | Boolean / `false` | Gates all new link and bridge activity. Existing mirrored content remains local if disabled. Admin UI explains the dependency on category group moderation. |
| `community_links_max_links` | Integer / `10` | Enforced transactionally when creating an invitation/link. |
| `community_links_upload_max_mb` | Integer / `25` | Positive value no greater than 100; applied during import, not only after download. |
| `community_links_backfill_topic_count` | Integer / `30` | Non-negative; zero skips backfill. Includes closed topics. |

## Entities

### CommunityLink

One accepted relationship between this site and one partner site.

- Identity: local primary key plus a shared link UUID negotiated at invitation time, and stable local and partner community UUIDs.
- Partner details: normalized base URL, display name, declared upload hosts, protocol/capability version, last metadata refresh time.
- State: `invited`, `active`, `removed`, or `rejected`; invitation creation/expiry/consumption times; removal time and initiating side.
- Credentials: current key identifier and encrypted signing secret; previous key identifier and encrypted secret with `previous_secret_valid_until`; separate versioned identity-match key material. Return secret values only once during the invite/rotation flow.
- Health: last successful inbound and outbound delivery, last failure summary, bridge count (derived or cached).
- Rules: partner community UUID unique per site; active link count cannot exceed the current setting; no new events after removal; accept only eligible pre-removal deliveries through removal time + 72 hours.

### CategoryBridge

The mutually accepted agreement for one category subtree on each linked site.

- Identity/relationship: belongs to one `CommunityLink`; local root category ID; partner root category stable UUID; proposer side and proposer user; acceptance actor/time for each side.
- Direction: `two_way`, `send_only`, or `receive_only`, always defined relative to the local site (`send_only` means local-to-partner).
- State: `proposed`, `active`, `paused`, or `ended`; pause/resume/end timestamps and actor; proposal expiry if defined by implementation.
- Backfill: activation time, configured topic count snapshot, completion status and retry/error summary.
- Rules: both sides' category managers must accept; local authorization uses Guardian; only one active bridge can own a topic at a time. Pausing blocks send and apply and sets event expiry no later than seven days.

### CategoryBridgeMapping

Maps each category in the covered subtree to its counterpart.

- Keys: bridge ID, local category ID, partner category UUID, and optional parent mapping.
- State: `active`, `provisioning`, or `unavailable`, plus last reconciliation time and error summary.
- Rules: unique local category and partner category within a bridge. Create/update mappings idempotently as children appear. Never infer a counterpart from category name alone. A missing mapping delays sharing rather than routing content to a different category.

### MirroredConversation

The stable correspondence between a local topic and its partner copy.

- Keys: bridge ID, local topic ID, partner topic UUID, origin community UUID, origin topic UUID.
- Ordering: last applied local and remote sequence numbers; latest event time.
- State: active, moved outside the bridge, deleted, or ended with the link; preserve mapping through move-out/move-back and recoveries.
- Rules: unique `(link, partner_topic_uuid)` and no more than one active bridge association per topic. A move outside a bridge pauses content transfer but does not discard the mapping.

### MirroredObjectMapping

Maps individual mirrored posts and supported moderation/flag objects.

- Keys: link ID, object kind, local object ID, partner object UUID, origin community UUID, origin object UUID, parent object UUID for reply dependency tracking.
- State: last applied sequence and deleted/recovered state where relevant.
- Rules: unique mapping per local object and peer; preserve original IDs across retries and recovery. Defer replies until the mapped parent exists.

### RemoteAuthorIdentity

Partner-scoped record associating an incoming remote author with a local identity.

- Keys: link ID, remote author UUID, local `User` ID, and identity kind (`matched` or `partner_shadow`).
- Display data: remote username/name, avatar reference, partner profile URL, partner-origin badge data, partner moderator status, last refreshed time.
- Matching data: versioned keyed email token only when needed for comparison; never the raw remote email. Match only active local accounts.
- Rules: unique `(link, remote_author_uuid)`. A `partner_shadow` maps to a staged user created with a synthetic non-routable address and no interactive credentials; no unrelated group membership. A `matched` user remains the local account and is visibly marked as posting through the partner.

### BridgeModerator

Tracks partner moderator access for a bridge.

- Keys: bridge ID, partner remote user UUID, local user ID, category moderator group ID (or equivalent scoped grant).
- State: active/inactive, last remote status, last reconciled time.
- Rules: access exists only while both bridge and partner moderator status are active, and applies only to the bridge category subtree. Reconciliation removes stale grants.

### CommunityLinkEvent

Durable outgoing event or received event receipt. Payload contains the minimum content and metadata needed to apply a supported change.

- Identity: immutable event UUID, link ID, bridge ID, direction, event type, origin community UUID, origin topic/post UUIDs, per-conversation sequence, created time, expiry time.
- Payload: raw source text and supported metadata, author UUID plus optional keyed identity token, category/tag mapping references, and local media references as applicable; never partner-rendered HTML or raw email.
- Delivery state: pending, delivering, delivered, deferred, failed, expired, rejected; attempt count, next attempt time, last response summary, created/applied timestamps, measured latency.
- Rules: unique event UUID per link and unique sequence per conversation/direction. Receiver inserts a receipt before application, returns duplicate acknowledgement for replays, and applies events in sequence. Reject unsupported event types.

### CommunityLinkDeliveryAttempt

Append-only record of each HTTP attempt for operational history.

- Fields: event ID, request direction, attempt number, started/completed time, HTTP result, summarized failure reason, latency, retry time.
- Rules: do not retain secrets in request/response logs. Keep event identity and attempt outcomes available for administrator activity review.

### CommunityLinkDailyAggregate

Optional rollup of event records for admin activity queries.

- Keys: link ID, UTC date, direction.
- Metrics: accepted/sent count, failure count, and latency distribution sufficient to report median delivery latency.
- Rules: aggregate is rebuildable from event/attempt records; it is not the source of truth.

### Staff action history

Use the existing `StaffActionLogger` / staff activity history for administrator and bridge-manager actions rather than creating a parallel audit log. Record link invitation, acceptance, removal, secret rotation, and bridge acceptance, pause, resume, and removal with actor, target link/bridge, action, and timestamp. Never include invitation codes, signing secrets, or raw email values.

## Key transitions

- Link: `invited → active → removed`; invalid, expired, or consumed invitation codes cannot be reused. A partner may reject an invitation. Rotation overlaps signing keys for 24 hours.
- Bridge: `proposed → active ↔ paused → ended`; acceptance from both authorized category managers is required before active. Ended bridges do not restart; a new proposal is required.
- Conversation: active sharing can become out-of-bridge while retaining IDs, then resume on a move back into the mapped subtree. Link removal ends sharing but retains local topics and mappings for attribution/history.
- Event: `pending → delivering → delivered`; transient failure retries, pause defers, missing sequence/parent defers, and eligibility expiry or removal policy eventually produces `expired` or `rejected`. A repeated event UUID never reapplies content.
