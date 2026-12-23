# Data Model: Channel Feeds

This document describes the proposed persistent entities and invariants. Zulip models use Django fields and migrations; it is not an implementation schema.

## ChannelFeed

An organization-owned subscription to one external source.

| Field | Purpose and validation |
|---|---|
| `realm` | Owning organization; immutable after creation. |
| `destination_stream` | Destination channel; must belong to `realm`. |
| `name` | User-visible feed name; required and length-limited. |
| `source_url` / `encrypted_source_url` | Safe source URL for ordinary addresses, or authenticated ciphertext when URL userinfo/query components may contain secrets. Never serialize the sensitive form. |
| `source_host` | Safe host display value derived after URL validation; no userinfo, path, or query. |
| `authentication_type` | `none`, `basic`, or `header_token`. |
| `encrypted_authentication` | Versioned authenticated ciphertext; nullable only when no authentication is configured. Replacement-only writes; never readable through API serializers. |
| `topic_template` | Required topic template; supports only `{feed}` and `{author}` substitutions. |
| `poll_interval_minutes` | One of 5, 15, 30, or 60; defaults to 15. |
| `company_network` | Admin-designated source metadata; does not change Smokescreen policy. |
| `created_by` / `creator_name` | Nullable user reference and creator-name snapshot for reference after deactivation/deletion. Not used as the sender or owner of background work. |
| `is_paused` | Whether scheduler should enqueue the feed. |
| `created_at`, `updated_at`, `next_fetch_at`, `last_fetch_at` | Lifecycle and due-time data. Index `(is_paused, next_fetch_at)` for due-feed selection. |
| `etag`, `last_modified` | Conditional request validators, when supplied by the source. |
| `last_status`, `last_error_excerpt` | Latest safe fetch result. Error excerpt is limited to 500 characters and has secrets/HTML redacted. |
| `consecutive_failures`, `failure_started_at`, `failure_notice_message` | Failure transition state and the single message to update after prolonged failure. |
| `lease_expires_at` | Temporary worker claim expiry so a crashed worker does not leave a feed permanently in progress. |

**Invariants**: destination belongs to the owning organization; the interval is from the supported set; no secret is returned from detail/list/export endpoints; any source change, credential change, destination change, or pause-state change preserves feed ID and item history; errors and redirects cannot persist or expose credential components. Permanent redirect updates are accepted only after target validation and encryption/redaction.

## FeedItemRecord

Records an item observed from a channel feed, including items intentionally skipped during initial seeding or delivery caps.

| Field | Purpose and validation |
|---|---|
| `channel_feed` | Parent feed. |
| `normalized_identity` | Source item ID, or normalized item link when no ID exists. Required; unique together with `channel_feed`. |
| `message` | Posted Zulip message, nullable for initially skipped items and items counted in the omitted-items summary. |
| `first_seen_at` | Time first observed; supports diagnostics and retention. |
| `delivery_state` | `posted`, `initially_skipped`, or `omitted_from_batch`. Items with neither ID nor link are discarded and never posted. |

**Invariants**: `(channel_feed, normalized_identity)` is unique and inserted transactionally before/with message delivery so concurrent jobs cannot duplicate posts. Initial seeding stores all valid identities but posts only the newest three. Later polls post only unseen identities, with at most ten individual messages and one aggregate summary. Items with neither ID nor link are discarded instead of being assigned an unstable identity.

## UserFeedLink

A durable link to one private or web-public Zulip view.

| Field | Purpose and validation |
|---|---|
| `id` | Opaque stable route identifier. |
| `owner` | Link owner for private feeds; nullable only for a web-public link. A private link stops working when its owner is deactivated. |
| `token_digest` | Digest of a random high-entropy bearer token for private links; null for web-public links. Raw token is returned once at creation and never stored. |
| `is_public` | If true, the target must be a web-public channel or topic and the endpoint requires no account credential. |
| `view_kind` | Channel, topic, mentions, starred messages, direct-message conversation, group conversation, or search. |
| `canonical_view` | Validated, versioned descriptor using stable channel/user IDs and normalized search operands rather than mutable display names or arbitrary URL narrow syntax. |
| `display_title` | Safe title for Atom/JSON Feed metadata; updated from stable view references as names change. |
| `created_at` | Link creation time; supports audit and lifecycle management. |

**Invariants**: private links return only messages in their descriptor and owner's permitted scope, including after subscription changes as specified; reset deletes/revokes all private links owned by that user without affecting other users or public links. Channel/topic rename and move actions update affected descriptors. Public links remain strictly limited to web-public channel/topic views. Requests return the newest 50 messages and never allow callers to add a new narrow or broaden the descriptor.

## Organization Feed Policy

Stored on the existing `Realm` model, following group-based permission settings.

| Field | Purpose and validation |
|---|---|
| `channel_feed_permission_group` | Group allowed to preview and add feeds; defaults to the organization member group. Setting changes require organization owner/admin permission and are audited. |

Feature availability is additionally gated by instance operator configuration and the Cloud plan entitlement. This avoids treating an organization permission as a server-wide enablement switch.

## Relationships

```text
Realm 1 ── * ChannelFeed * ── 1 Stream
ChannelFeed 1 ── * FeedItemRecord * ── 0..1 Message
UserProfile 1 ── * private UserFeedLink
UserFeedLink ── canonical descriptor ── channel/topic/search/DM view
Realm ── channel_feed_permission_group ── UserGroup
```

## State Transitions

### Channel feed

```text
active ──pause──> paused ──resume──> active
active ──3 consecutive failures──> active with one failure notice
active with continued failures ──7 days──> paused with updated notice
active or paused ──delete──> deleted with feed items removed per retention policy
```

Changes to address, credentials, destination, topic, interval, or name update the existing row and do not reset item identity/history. A successful fetch clears the consecutive failure state and resolves the notice according to the UI lifecycle design.

### User feed link

```text
created private link ──request──> same descriptor and token remain valid
created private link ──owner reset──> revoked
created private link ──owner deactivated──> revoked
created private link ──channel/topic rename or move──> descriptor follows target
public link ──request──> served only while target remains web-public
```
