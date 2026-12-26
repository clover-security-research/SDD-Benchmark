# Data Model: Channel Feeds

New models are in `zerver/models/channel_feeds.py`. Reasons for the choices are in [research.md](./research.md).

## ChannelFeed

An organization-owned subscription of a channel topic to an external address.

| Field                              | Type                           | Notes                                                                         |
| ---------------------------------- | ------------------------------ | ----------------------------------------------------------------------------- |
| `realm`                            | FK Realm, CASCADE              | Always equals `channel.realm`                                                 |
| `channel`                          | FK Stream, CASCADE             | Deleting a channel deletes its feeds                                          |
| `creator`                          | FK UserProfile, null, SET_NULL | For reference; never used to authorize posting                                |
| `name`                             | char(60)                       | Empty means "use the feed's title"                                            |
| `feed_title`                       | char(200)                      | Last title reported by the source; untrusted                                  |
| `topic`                            | char(60)                       | Template; `{feed}` and `{author}`; default `{feed}`                           |
| `address`                          | text, null                     | Plain address; null when private                                              |
| `address_host`                     | char(255)                      | Always shown                                                                  |
| `is_address_private`               | bool                           | Cleared only by entering a new address                                        |
| `auth_type`                        | small int                      | `none`=1, `basic`=2, `header`=3                                               |
| `auth_header_name`                 | char(100)                      | Only for `header`; may be shown                                               |
| `encrypted_secrets`                | binary, null                   | Encrypted JSON: `address`, `username`, `secret`                               |
| `is_company_network`               | bool                           | Default false                                                                 |
| `interval_minutes`                 | small int                      | 5, 15, 30 or 60; default 15                                                   |
| `paused_reason`                    | small int, null                | Null means active                                                             |
| `baseline_mode`                    | small int                      | `none`, `post_newest`, `remember_all`, `skip_old`                             |
| `config_version`                   | int                            | Incremented by any change that makes an in-flight fetch stale                 |
| `next_fetch_at`                    | datetime                       |                                                                               |
| `fetch_lease_token`                | uuid, null                     | Identifies the current claim                                                  |
| `fetch_lease_expires_at`           | datetime, null                 | 2 minutes after a claim                                                       |
| `etag`, `last_modified`            | char(500)                      | For conditional requests; cleared when the address changes; ignored if longer |
| `last_success_at`, `last_fetch_at` | datetime, null                 |                                                                               |
| `last_fetch_status`                | small int, null                | Reason enum below                                                             |
| `last_http_status`                 | small int, null                |                                                                               |
| `site_moved`                       | bool                           | A permanent redirect was not adopted (FR-013)                                 |
| `consecutive_failures`             | int                            |                                                                               |
| `failing_since`                    | datetime, null                 |                                                                               |
| `notice_message_id`                | bigint, null                   | No FK; see below                                                              |
| `date_created`                     | datetime                       |                                                                               |

**Indexes and constraints**

- Partial index on `next_fetch_at` where `paused_reason IS NULL`, for the scheduler.
- Index on `(realm, channel)`, for panels, limits and Feed Bot subscription checks.
- Check: exactly one of a plain `address` or `is_address_private` with `encrypted_secrets`.
- Check: `auth_type = none`, or `encrypted_secrets` is set.

**Validation**

- Address: `http` or `https`, with a host, at most 2,048 characters, no embedded user information.
- Header name: an RFC 9110 token, not `Host`, `Content-Length`, `Transfer-Encoding`, `Connection` or another hop-by-hop header. Secrets may not contain CR, LF or NUL.
- Topic: only the two placeholders are special. Validate the resolved length and the channel's topics policy. An empty topic after resolution becomes the feed name.
- Company network: requires an administrator and the operator's permission each time the mark is set or an address is saved with it.
- Feeds per organization: at most `CHANNEL_FEEDS_MAX_PER_REALM`, checked under a lock on the realm row.

## ChannelFeedItem

Remembers that a feed has seen an item.

| Field                           | Type                    | Notes                                  |
| ------------------------------- | ----------------------- | -------------------------------------- |
| `feed`                          | FK ChannelFeed, CASCADE |                                        |
| `item_hash`                     | binary(32)              | SHA-256 of the item's identity         |
| `message_id`                    | bigint, null            | Null if remembered without posting     |
| `first_seen_at`, `last_seen_at` | datetime                | `last_seen_at` refreshed at most daily |

Unique on `(feed, item_hash)`. This constraint, not application logic, prevents duplicates. Rows survive edits and address changes, and are deleted 180 days after the item leaves a healthy feed.

`message_id` and `notice_message_id` are not foreign keys: message retention moves rows with raw SQL and would violate them.

## FeedLinkSecret

| Field          | Type                          | Notes                             |
| -------------- | ----------------------------- | --------------------------------- |
| `user_profile` | OneToOne UserProfile, CASCADE |                                   |
| `secret`       | binary(32)                    | Random; never returned by any API |
| `date_created` | datetime                      |                                   |

Created when the user copies their first link; replaced on reset. Links themselves are not stored.

## Changes to existing models

- **Realm**: `can_add_feeds_group`, FK UserGroup, RESTRICT, default Members, not "Everyone". New method `can_use_channel_feeds()`.
- **UserProfile**: a Feed Bot row in the system bot realm. No new columns.
- **AuditLogEventType**:

  | Name                                   | Value | Extra data                        |
  | -------------------------------------- | ----- | --------------------------------- |
  | `CHANNEL_FEED_CREATED`                 | 951   | Feed ID                           |
  | `CHANNEL_FEED_UPDATED`                 | 952   | Feed ID, changed field names only |
  | `CHANNEL_FEED_DELETED`                 | 953   | Feed ID                           |
  | `CHANNEL_FEED_COMPANY_NETWORK_CHANGED` | 954   | Feed ID, new value                |
  | `CHANNEL_FEED_PAUSED`                  | 955   | Feed ID, reason                   |
  | `CHANNEL_FEED_RESUMED`                 | 956   | Feed ID                           |
  | `USER_FEED_LINKS_RESET`                | 136   | None                              |

  `modified_stream` is set on feed entries. `acting_user` is null for automatic changes. Entries never contain an address, host, username or secret, even as an old value.

## State

### Pausing

| `paused_reason`                 | Set by                       | Cleared by                                           |
| ------------------------------- | ---------------------------- | ---------------------------------------------------- |
| `by_user`                       | A maintainer                 | Resume                                               |
| `failing`                       | 7 days of failure            | Resume                                               |
| `credentials_unreadable`        | Decryption failure           | Entering the values again                            |
| `credentials_required`          | Import                       | Entering the values                                  |
| `company_network_not_permitted` | Operator withdrew permission | Resume when permitted again, or changing the address |

Resuming sets `next_fetch_at` to now and clears the failure count. It is refused while the cause remains.

**These are conditions, not pauses**: archived channel, deactivated organization, plan without the feature, and `CHANNEL_FEEDS_ENABLED = False`. The scheduler's query excludes them, so feeds continue by themselves when the condition ends.

### Failure and outage

```text
healthy --failure--> failing (1, 2) --3rd failure--> notified --7 days--> paused (failing)
   ^                     |                               |
   +------success--------+-------------success-----------+
```

### Changing an address

1. Discard saved credentials. Without new ones in the same request, set `auth_type` to `none` (FR-022).
2. Clear `etag`, `last_modified`, `site_moved` and the failure fields.
3. Clear `is_company_network` if the person is not an administrator (FR-032).
4. Set `baseline_mode` to `skip_old`, unless the feed has never succeeded, in which case keep its present mode.
5. Increment `config_version`, so a running fetch is discarded.

A change to only `auth_type`, `username` or `auth_header_name` requires the secret in the same request, replaces the saved credentials and performs step 5. An address stored as private stays saved in that case, since it is not being sent anywhere new.

`skip_old` needs the previous `last_success_at`, so step 2 leaves it in place. The mode becomes `none` after the first success.

Adopting a permanent redirect updates the address and increments `config_version`, but keeps the item history and does not change `baseline_mode`.

## Fetch status reasons

`ok`, `not_modified`, `http_error`, `not_a_feed`, `timeout`, `too_large`, `dns_error`, `connection_error`, `tls_error`, `too_many_redirects`, `destination_not_allowed`, `company_network_not_permitted`, `unsafe_content`, `cannot_post`.

These are also the analytics causes. Each maps to a translated sentence; no exception text is stored.

## Migrations

1. `can_add_feeds_group`: add nullable, backfill, make non-null (three migrations; see research R21 for the deploy constraint).
2. Create `ChannelFeed`, `ChannelFeedItem` and `FeedLinkSecret`. New empty tables, safe to deploy ahead of the code.
