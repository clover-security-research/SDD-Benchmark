# Data Model: Embedded Conversations

**Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

New columns are nullable or have defaults, so running code is unaffected during deploy. Follow `.skills/discourse-migration`: generated timestamps, concurrent indexes on existing tables, annotations and `db/structure.sql` updated.

## Relationships

```text
Group 1──* EmbeddableHost 1──* EmbeddableHostKey
                          1──* EmbedReaderLink *──1 User
                          1──* EmbeddableHostFeedEntry
                          1──* TopicEmbed *──1 Topic
                          1──* EmbedComment 1──1 Post
User 1──0..1 EmbedCreatedAccount
```

## EmbeddableHost (existing `embeddable_hosts`)

| New column | Type | Notes |
|---|---|---|
| `team_group_id` | integer, indexed | Set to null when the group is deleted |
| `commenting_enabled` | boolean, default false | |
| `sign_in_url` | string(2000) | `http` or `https` only |
| `feed_url` | string(2000) | `http` or `https` only |
| `intranet` | boolean, default false | |
| `embed_session_epoch` | integer, default 0 | Increased by immediate revocation |
| `feed_checked_at` | datetime | |
| `feed_http_status` | integer | Null if no response |
| `feed_entry_count` | integer | |
| `feed_error` | string | Error code, translated when shown |
| `feed_response_excerpt` | text | First 2,000 characters, shown as plain text |

**Validation**

- Team: not automatic, not open to self-joining, no email-domain admission (FR-028).
- `intranet` and an internal `feed_url` require an approved address (FR-041).
- A category chosen by a team member must be one where the *team group* can create topics (FR-034). This is checked in the service, because admins keep today's choice.

**Derived**

- *Sign-in active*: feature on and a usable key exists.
- *Commenting active*: sign-in active and `commenting_enabled`.

**On delete**: keys, links and feed entries are deleted. `topic_embeds.embeddable_host_id` and `embed_comments.embeddable_host_id` become null, then the assignment job runs in case another entry covers those articles.

## EmbeddableHostKey (new `embeddable_host_keys`)

| Column | Type | Notes |
|---|---|---|
| `embeddable_host_id` | bigint | |
| `public_id` | string, unique | The token's `kid` |
| `encrypted_secret` | text | Never serialized |
| `created_by_id` | integer | |
| `expires_at` | datetime | Null for the current key |

Partial unique index on `embeddable_host_id` where `expires_at` is null: one current key per host.

```text
(none) ──generate──> current ──rotate──> previous (1 hour) ──> expired
                        └──────revoke now──────┴──> deleted, epoch + 1
```

Rotating again within the hour deletes the older previous key. "Revoke now" deletes every existing key; the caller may generate a replacement in the same action.

## EmbedReaderLink (new `embed_reader_links`)

| Column | Type | Notes |
|---|---|---|
| `embeddable_host_id` | bigint | |
| `user_id` | integer, indexed | |
| `external_id` | string(255) | Token `sub`, compared exactly |
| `host_created` | boolean | This host's sign-in created the account |
| `approved_at` | datetime | Set when the owner approves |
| `approved_for_all_hosts` | boolean, default false | |
| `suspended_at` | datetime | FR-009 |
| `last_avatar_url` | string(2000) | Detects avatar changes |
| `last_signed_in_at` | datetime | Written at most once an hour |
| `last_continued_at` | datetime | |

Unique on `(embeddable_host_id, external_id)`.

*Usable* when `suspended_at` is null and either `approved_at` is set or `host_created` is true.

```text
new email      ──> host-created ──ownership proven elsewhere──> suspended
                        └──────────owner approves────────> approved <──┘
existing email ──owner approves──────────────────────────> approved
any state      ──removed by member, host or account deleted──> deleted
```

Removing a link clears `approved_for_all_hosts` on all of that member's links.

## EmbedCreatedAccount (new `embed_created_accounts`)

| Column | Type | Notes |
|---|---|---|
| `user_id` | integer, unique | |
| `embeddable_host_id` | bigint | Null after the host is deleted |
| `host_name` | string | Kept for tracing |
| `ownership_proven_at` | datetime | Until set, the email counts as unconfirmed |

Outlives links and hosts on purpose ([R9](./research.md#r9-creating-accounts-from-a-token)).

## TopicEmbed (existing `topic_embeds`)

| New column | Type | Notes |
|---|---|---|
| `embeddable_host_id` | bigint | Index on `(embeddable_host_id, topic_id)` |

A topic is a **host's article** when it has a non-deleted `TopicEmbed` with that host and is a regular topic, not a message.

## EmbeddableHostFeedEntry (new `embeddable_host_feed_entries`)

| Column | Type | Notes |
|---|---|---|
| `embeddable_host_id` | bigint | |
| `url_hash` | string(64) | Unique with the host |
| `fingerprint` | string(64) | Null until imported |
| `failed_fingerprint` | string(64) | The version `failed_attempts` counts for; without it a changed entry could not be told from a failed one |
| `last_seen_at` | datetime | Entries unseen for 90 days are purged |
| `failed_attempts` | integer, default 0 | Stops after 3 until the entry changes |

## EmbedComment (new `embed_comments`)

| Column | Type | Notes |
|---|---|---|
| `post_id` | bigint, unique | |
| `embeddable_host_id` | bigint, indexed | Null after the host is deleted |
| `embed_reader_link_id` | bigint | Null after the link is removed |
| `host_name` | string | Kept for tracing |

## Not stored in the database

| Item | Where | Lifetime |
|---|---|---|
| Embed session | Signed value in iframe memory | Until the token expires |
| Account ticket | Encrypted value in the address | 1 hour for confirming; session expiry for continuing |
| Emailed confirmation | Redis, hashed | 1 hour, single use |
| Visitor fragment | Redis | Fresh 60 seconds, kept up to 5 minutes |

## Site settings (area `embedding`)

| Setting | Default | Limits |
|---|---|---|
| `embed_conversations_enabled` | false | |
| `embed_reader_token_max_age_hours` | 24 | 1 to 168 |
| `embed_comment_box_min_trust_level` | 0 | 0 to 4 |
| `embed_feed_poll_minutes` | 15 | minimum 5 |
| `embed_approved_internal_addresses` | empty | Validated list; an operator can fix it with a global setting |
| `embed_sign_ins_per_host_per_minute` | 6000 | hidden |
| `embed_accounts_per_host_per_hour` | 500 | hidden |
| `embed_comments_per_host_per_minute` | 300 | hidden |

## Staff action log

New `UserHistory` actions, all staff-visible: `embeddable_host_team_change`, `embeddable_host_key_generate`, `embeddable_host_key_rotate`, `embeddable_host_key_revoke`, `embeddable_host_settings_change`, `embeddable_host_commenters_export`, `embeddable_host_post_hidden`, `embeddable_host_topic_status`. Entries hold changed field names and values, never key material.

## Account lifecycle

- **Deleted**: links and the created-account record are deleted.
- **Anonymized**: the same, because `external_id` identifies the person.
- **Merged**: links move to the target account; if the target already has a link for that host and reader id, the source's is deleted. Moved links lose approval unless the target had approved that host.
