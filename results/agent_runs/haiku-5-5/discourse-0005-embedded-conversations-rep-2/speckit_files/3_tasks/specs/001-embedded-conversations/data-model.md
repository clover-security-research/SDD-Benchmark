# Data Model: Embedded Conversations

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Research**: [research.md](./research.md)

This document lists the schema changes and the rules that govern them. Migrations are written under the `discourse-migration` skill and are not written here.

## Existing entities used as they are

| Entity | Table | Use in this feature |
|---|---|---|
| Embeddable host | `embeddable_hosts` | Extended (below). `host`, `allowed_paths`, `category_id`, `user_id` (import author), `class_name` unchanged. |
| Topic embed | `topic_embeds` | Extended with `embeddable_host_id`. |
| Topic / Post | `topics`, `posts` | Reader comments are ordinary replies. Moderation uses existing flags and states. |
| User / email | `users`, `user_emails` | Reader accounts are normal accounts. Email lookup for linking. |
| Group / group user | `groups`, `group_users` | Host team is a group. `group_users.owner` manages membership. |
| Category moderation | `category_moderation_groups` | One row per (host category, team) pair while the host uses that team and category. |
| Staff log | `user_histories` (via `UserHistory`) | New action ids for host team and key actions. |

## Changed: `embeddable_hosts`

| Column | Type | Null | Default | Notes |
|---|---|---|---|---|
| `team_group_id` | bigint (FK `groups`) | yes | null | Host team (FR-017). One team per host; a group may be the team of many hosts. Index. |
| `embed_comments_enabled` | boolean | no | false | Commenting on or off (FR-020, FR-038). Only takes effect when `embed_conversations_enabled` is on and a team is set. |
| `sign_in_url` | string | yes | null | Where "Sign in to comment" goes (FR-006). Validated as an `https` URL or an absolute `http` URL on the host. |
| `sign_in_key` | text (encrypted) | yes | null | Current key, encrypted at rest (FR-041). Never serialized after the one-time display. |
| `previous_sign_in_key` | text (encrypted) | yes | null | Previous key during its one-hour window (FR-019). |
| `previous_sign_in_key_expires_at` | timestamp | yes | null | Set to `now + 1 hour` on rotation. Previous key is ignored after this time. |
| `sign_in_key_generated_at` | timestamp | yes | null | Shown to the team as "key created at". |
| `feed_url` | string | yes | null | Article feed (FR-020). |
| `feed_intranet` | boolean | no | false | "Intranet host" (FR-030). Only honoured when `embed_conversations_allow_intranet_hosts` is on. |
| `feed_checked_at` | timestamp | yes | null | Last check time (FR-029). |
| `feed_check_http_status` | integer | yes | null | HTTP status of the last fetch, or null for a non-HTTP failure. |
| `feed_check_error` | string | yes | null | Failure reason when the check did not succeed (for example "response too large", "redirect to disallowed address"). |
| `feed_check_entry_count` | integer | yes | null | Entries found in the last check. |
| `feed_check_imported_count` | integer | yes | null | New topics created or updated in the last check. |
| `feed_check_truncated` | boolean | no | false | True when the check stopped at the 5 MB or 100-new-entry limit (FR-027). |
| `feed_check_excerpt` | text | yes | null | First 2,000 characters of the response (FR-029). Team-only. |

Indexes: `team_group_id`; partial index on `feed_url IS NOT NULL` for the scheduler, if the table is large enough to need it (decide with `EXPLAIN` in the migration review).

## Changed: `topic_embeds`

| Column | Type | Null | Notes |
|---|---|---|---|
| `embeddable_host_id` | bigint (FK `embeddable_hosts`, on delete nullify) | yes | Set on import from the matching host (research R6). Backfilled once after deploy. Index. |

Deleting a host nulls this column and keeps the topic (existing behaviour: topics survive host deletion). Reporting then excludes those articles, which is the intended result.

## New: `embed_host_reader_links`

Links one host reader identifier to one forum account, per host (FR-003, FR-004).

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `embeddable_host_id` | bigint (FK) | no | |
| `user_id` | bigint (FK `users`) | no | |
| `reader_identifier` | string(255) | no | The token's `sub` claim (host reader identifier). |
| `last_avatar_url` | string(2048) | yes | Last avatar URL taken from a token (FR-005). |
| `created_at` / `updated_at` | timestamp | no | |

Constraints:
- Unique (`embeddable_host_id`, `reader_identifier`): a host reader identifier links to at most one account per host (FR-004).
- Unique (`embeddable_host_id`, `user_id`): an account links to at most one host reader identifier per host (spec assumption; edge case "second link refused").
- `user_id` FK with `ON DELETE CASCADE` is not used; deletion and anonymisation clear links in application code so the event trail can be written (research open verification 6).

State: a link is created on first valid token use and never changes its `reader_identifier` or `user_id`. Only `last_avatar_url` and `updated_at` change on later tokens.

## New: `embed_host_events`

Team-visible activity for a host (FR-004 "the team is told why", feed notes). Not staff-only.

| Column | Type | Null | Notes |
|---|---|---|---|
| `id` | bigint PK | no | |
| `embeddable_host_id` | bigint (FK) | no | |
| `kind` | string(64) | no | One of `link_refused_identifier_in_use`, `link_refused_account_has_other_identifier`, `link_refused_account_inactive`, `feed_check_failed`, `feed_truncated`. |
| `details` | jsonb | yes | Small, non-personal context. Never an email or IP address (FR-033). |
| `created_at` | timestamp | no | |

Retention: rows older than 90 days are deleted by a scheduled job (research decision 9). Index: (`embeddable_host_id`, `created_at`).

## Site settings (`config/site_settings.yml`, area `embedding`)

| Setting | Type | Default | Constraints |
|---|---|---|---|
| `embed_conversations_enabled` | bool | false | Client exposed. Enabling requires `enable_category_group_moderation` (research R3). |
| `embed_conversations_reader_token_max_age_hours` | integer | 24 | 1 to 168 (FR-002, US8-4). |
| `embed_conversations_feed_check_interval_minutes` | integer | 15 | Minimum 5 (FR-026, US8-4). |
| `embed_conversations_comment_min_trust_level` | trust level | 0 | Comment box minimum (FR-009, FR-036). |
| `embed_conversations_allow_intranet_hosts` | bool | false | Admin gate for intranet hosts (spec assumption). |

## Derived and computed (no storage)

- **Reader token**: verified per request and never stored (spec Key Entities). Claims in `contracts/reader-token.md`.
- **Embed reader view state**: one of `open`, `members_only`, `commenting_off`, `no_team`, `host_disabled` (see state rules below).
- **Commenter list**: computed per host and period from `posts` (not deleted, `post_type` regular, `user_id` present) joined to `topic_embeds` on `embeddable_host_id`, and to `embed_host_reader_links` for readers. Columns: the admin export's identity and activity columns, minus email and IP (FR-032, FR-033), plus `comments_count` and `last_commented_at`.
- **Comments per article and active commenters (30 days)**: computed from the same join, in the site time zone (spec assumption).

## Entity rules and validation

### Embeddable host
- `host` format and `allowed_paths` validation remain as they are.
- `team_group_id` may be set only by an admin, or by a team member when the group is one they are in and it is not the host's current team (team changes are an admin action only if they widen the group; the spec gives team members host-page settings, not team assignment). Decision: only admins name or change the team (FR-017 wording "an admin MUST be able to name"); team members change settings, not the team.
- `embed_comments_enabled` can be true only when `team_group_id` is set (US4-7, FR-038).
- `category_id` changed by a team member must be a category in which the team can create topics (US4-4). The category must also be one the team can read.
- `sign_in_url` must be an `https://` URL, or `http://` on a host that is in `EmbeddableHost` (validated at save).
- `feed_url` must be `http` or `https`. `feed_intranet` may be set only when `embed_conversations_allow_intranet_hosts` is on (spec assumption).
- Deleting a host removes its moderation rows for (category, team) unless another host still has both (FR-022).

### Host reader link
- Created only by `EmbedReaderLink` (service) on a valid token.
- Refused creation writes an `embed_host_events` row and never changes an existing link (FR-004, US2-6).

### Sign-in key
- Generation: 32 random bytes, base64url. If a key exists, it moves to `previous_sign_in_key` with `previous_sign_in_key_expires_at = now + 1 hour`. The new key is returned once in the response (201) and never again.
- Verification uses `sign_in_key`, then `previous_sign_in_key` if `previous_sign_in_key_expires_at > now` (FR-019).
- The key value is never written to `UserHistory`, `embed_host_events`, logs, or serializers (FR-037, FR-041).

### Comment (existing post)
- Created through `PostCreator` as the linked user, with the normal length, rate-limit, spam and watched-words rules (FR-010).
- Shown in post order. No `reply_to_post_number` is used, so there is no nesting (FR-013).
- Editing and deleting use `PostRevisor` and `PostDestroyer` under the linked user's guardian (FR-012).

## State rules

### Host commenting state (computed)
```text
host_disabled   : feature off, or host not found                      -> endpoints refuse with reason
no_team         : team_group_id is null                               -> read only, commenting off
commenting_off  : embed_comments_enabled = false                      -> read only, no comment box
open            : commenting on, reader can see category              -> comment box for signed-in readers
members_only    : commenting on, reader cannot see category           -> count + teaser only
```
Visitors (no valid token) see `open` or `members_only` for reading only; no comment box.

### Reader link state
```text
none      : no link for (host, identifier)
linked    : link exists; account active and not suspended             -> may comment
inactive  : link exists; account suspended or inactive                -> read only; message "cannot comment"
cleared   : account deleted or anonymised; link removed on that event -> next valid token creates or links anew
```

### Feed check state
```text
never     : feed_checked_at is null
ok        : feed_check_http_status 200 and no feed_check_error
failed    : feed_check_error set (fetch, parse, size, redirect or disallowed address)
truncated : feed_check_truncated true (still ok, with a notice)
```

## Relationships

```text
groups 1 ---- * embeddable_hosts            (team_group_id; null allowed)
categories 1 ---- * embeddable_hosts        (category_id; existing)
users 1 ---- * embeddable_hosts             (user_id; existing import author)
embeddable_hosts 1 ---- * topic_embeds      (embeddable_host_id; new)
embeddable_hosts 1 ---- * embed_host_reader_links
users 1 ---- * embed_host_reader_links      (at most one per host)
embeddable_hosts 1 ---- * embed_host_events
categories 1 ---- * category_moderation_groups * ---- 1 groups   (team rows derived from hosts)
```

## Migrations overview (for `tasks.md`)

1. Add `embeddable_hosts` columns and index on `team_group_id`.
2. Add `topic_embeds.embeddable_host_id` (nullable, indexed, FK nullify).
3. Create `embed_host_reader_links` with both unique indexes.
4. Create `embed_host_events` with (`embeddable_host_id`, `created_at`) index.
5. Post-deploy backfill of `topic_embeds.embeddable_host_id` in batches (`find_each` or `in_batches`), using `EmbeddableHost.record_for_url`.
