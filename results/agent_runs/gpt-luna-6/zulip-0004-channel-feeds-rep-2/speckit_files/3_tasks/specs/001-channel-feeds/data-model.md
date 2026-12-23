# Channel Feeds Data Model

This design adds three application records and one organization permission setting. Existing `Stream`, `UserProfile`, `Message`, `RealmAuditLog` and analytics records remain the authoritative Zulip entities they are today.

## ChannelFeed

An organization-owned subscription from an external source to a Zulip channel and topic.

| Field | Meaning |
| --- | --- |
| `realm` | Owning organization; immutable after creation. |
| `channel` | Destination `Stream`; changed only through an authorized edit. |
| `creator` | `UserProfile` that created the feed; retained on deactivation or role changes. |
| `name` | User-facing feed name, defaulted from the source title. |
| `source_url` | Current HTTP(S) address, updated after a permanent redirect. |
| `topic_template` | Topic with `{feed}` and `{author}` substitutions; defaults to the source title. |
| `polling_interval_minutes` | One of 5, 15, 30 or 60; defaults to 15. |
| `auth_type` | None, Basic, or named-header token. |
| `encrypted_authentication` | Authenticated ciphertext for username/password or token; absent for unauthenticated feeds. Never returned by an API. |
| `on_company_network` | Marks feeds that use the separately configured company-network transport. Admin-only. |
| `is_paused` | Prevents scheduled fetches and posting until resumed. |
| `created_at`, `updated_at` | Lifecycle timestamps. |
| `next_fetch_at`, `fetch_lease_expires_at` | Durable polling schedule and short worker claim lease. Indexed with active state for due-feed selection. |
| `initialized_at` | Indicates the first successful baseline fetch has remembered existing items. |
| `etag`, `last_modified` | Conditional-request validators for unchanged source responses. |
| `consecutive_failures`, `failure_started_at` | Health tracking for the three-failure notice and seven-day pause rule. |
| `last_fetch_at`, `last_fetch_status`, `last_http_status`, `last_error_summary` | Latest status displayed in channel settings; summaries are bounded and exclude secrets. |
| `failure_notice_message` | Optional reference to the existing Feed Bot health notice, so later failures update one notice. |

**Validation and relationships**:

- `realm` must match the destination channel's organization.
- The channel must be able to accept Feed Bot messages. Reject a create or move that cannot satisfy this.
- URL scheme must be HTTP or HTTPS; reject userinfo, unsupported ports if deployment policy requires it, and addresses disallowed by the selected outbound transport.
- Header-auth names must pass a strict header-name validator and disallow hop-by-hop or routing headers. Credentials are encrypted before persistence and never included in audit metadata or returned payloads.
- Changes to destination, source, authentication or topic preserve the feed primary key and all `FeedItem` history.

## FeedItem

One previously observed item from a `ChannelFeed`, including items deliberately not posted during initial setup.

| Field | Meaning |
| --- | --- |
| `feed` | Parent `ChannelFeed`. |
| `identity_digest` | SHA-256 digest of the normalized identity chosen from feed ID/GUID, item link, or unchanged normalized item content. |
| `identity_source` | Which fallback produced the identity (`id`, `link`, or `content`), for diagnostics. |
| `first_seen_at` | First retrieval that observed the item. |
| `posted_message` | Nullable `Message` reference; null means remembered but not posted (including baseline items). Preserve the record if the Zulip message is deleted. |

**Validation and relationships**:

- Unique constraint on `(feed, identity_digest)` provides the final duplicate-posting guard across worker retries and concurrent polls.
- At initial setup, persist all discovered identities and associate messages only with the newest three.
- On later polls, post no more than ten newly observed individual items; if more exist, associate one additional summary message with the retrieval and remember every item in that retrieval.
- Message creation and item association must be coordinated so a worker restart cannot send a duplicate for an already committed item.

## FeedViewLink

A saved, server-validated view with an Atom and JSON Feed endpoint. It separates a personal bearer link from a web-public link.

| Field | Meaning |
| --- | --- |
| `realm` | Organization whose messages are serialized. |
| `owner` | `UserProfile` for a personal view; null for a public-channel view. A deactivated owner invalidates the personal endpoint. |
| `view_type` | Allowlisted descriptor type: channel, topic, mentions, starred, direct conversation, group conversation or search. |
| `view_descriptor` | Server-validated stable identifiers and saved search terms. Never accept executable or arbitrary API narrowing syntax from the reader request. |
| `token_digest` | Digest of the high-entropy personal bearer token; null for public links. |
| `public_id` | Opaque, non-secret route identifier for a web-public channel/topic link; null for a personal link. |
| `created_at`, `revoked_at` | Creation and invalidation state. |

**Validation and relationships**:

- A personal view can be saved only when its owner can open it. Its URL token is shown at creation and never stored in plaintext. Reset revokes all the user's personal links; account deactivation also makes them fail before message lookup.
- Public links are limited to web-public channel/topic views and use the existing spectator access rules on each request.
- Store channel and conversation IDs rather than mutable names. The topic descriptor must be updated by the existing topic rename/move actions so the link follows the same topic through those operations.
- Message selection is evaluated from the current `Message` rows at request time and ordered newest first. Thus edits are reflected and deleted messages disappear without storing feed-entry snapshots.
- Link identifiers/tokens must be redacted from access logs and excluded from referrer-bearing page content. The endpoint returns no view content for invalid, revoked, deactivated or malformed links.

## Organization Feed Permissions

Add a nullable-to-model, required-in-application `Realm` group permission field, `can_create_channel_feeds_group`, following existing group permission settings. Its default is the built-in organization-members group. Only owners and administrators can change it or mark/unmark company-network feeds. A feed creator, organization administrator, or current destination-channel subscriber can maintain that feed. This creation permission does not replace the explicit maintenance checks.

## State Transitions

### Channel feed

```text
Created -> Baseline pending -> Active <-> Paused -> Deleted
                              |        |
                              |        +-> 3 consecutive failures: active with one failure notice
                              +----------> 7 days failing: paused, existing notice updated
```

- An edit preserves `ChannelFeed.id`, `creator`, and `FeedItem` rows. Resuming schedules the next fetch without re-baselining.
- Successful retrieval resets the consecutive-failure window and updates validators/status.
- Deletion removes future polling and encrypted credentials. The audit event contains only changed-field names and safe identifiers.

### Feed-view link

```text
Created -> Active -> Revoked by owner reset / owner deactivation
```

An invalid or revoked personal link is indistinguishable from a missing link at the endpoint and returns no message content.
