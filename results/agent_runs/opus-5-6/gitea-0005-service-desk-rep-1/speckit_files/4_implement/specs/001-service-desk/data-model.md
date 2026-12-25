# Data Model: Service Desk

**Feature**: [spec.md](./spec.md) | **Decisions**: [research.md](./research.md) | **Date**: 2026-12-24

New tables live in `models/servicedesk`. All times are `timeutil.TimeStamp`. "Lower" means stored trimmed and in lower case. Every table has an `id` primary key.

## Overview

```text
repository 1──0..1 service_desk 1──* service_desk_address
                        └──────────* service_desk_escalation_target ──> repository
issue (is_desk) 1──1 desk_request
                1──* desk_participant
                1──* desk_message 0..1── comment (is_internal)
                1──* desk_remote_image ──> attachment
                1──* desk_escalation ──> issue (target)
                         └──* desk_mirrored_comment (source comment → internal note)
user (owner) 1──0..1 desk_bot ──> user (bot)
desk_portal_link, desk_portal_session: by email address only
```

## Changes to existing tables

| Table | Column | Type | Notes |
|-------|--------|------|-------|
| `issue` | `is_desk` | bool, not null, default false | Set at creation, never changed. Never true for pull requests. |
| `comment` | `is_internal` | bool, not null, default false | Set at creation, never changed. Only on comments of a request. |

New index on `issue`: `(repo_id, is_desk, is_closed, updated_unix)`. The issue indexer gains `is_desk`.

`repo_unit` and `team_unit` use the new unit type `11` (Service Desk) with no other change. Agent teams are read from there and not stored elsewhere (FR-005).

## Desk configuration

### `service_desk`

| Field | Type | Rules |
|-------|------|-------|
| `repo_id` | int64, unique | |
| `is_enabled` | bool | |
| `ack_text` | text | Markdown added to the acknowledgement; at most 4,000 characters |
| `support_addresses` | JSON list | Lower; valid addresses; at most 20; never added as participants |
| `is_form_enabled` | bool, default false | |
| `is_image_download_enabled` | bool, default true | |
| `escalation_mode` | int | 0 none (default), 1 all repositories, 2 selected |
| `created_unix`, `updated_unix` | time | |

**State**: absent → enabled ⇄ disabled. A transfer sets it to disabled, with `escalation_mode` none and no targets.

### `service_desk_address`

| Field | Type | Rules |
|-------|------|-------|
| `repo_id` | int64, index | |
| `lower_key` | varchar(255), unique | The part after `desk-` |
| `is_current` | bool | One current key per desk |
| `created_unix` | time | |

A key that is not current resolves only while Gitea redirects the old repository name. Another desk may take over a key that no longer resolves.

### `service_desk_escalation_target`

`repo_id` and `target_repo_id`, unique together. Used only when the mode is "selected". The target must have the same owner; the rows are deleted when either repository changes owner or is deleted.

### `desk_bot`

`owner_id` (unique) and `user_id` (unique). The account is of type bot, has no tokens or keys, and belongs to no team.

## Request

### `desk_request`

| Field | Type | Rules |
|-------|------|-------|
| `issue_id` | int64, unique | Issue with `is_desk` |
| `repo_id` | int64, index | |
| `source` | int | 1 email, 2 web |
| `reporter_name` | varchar(255) | May be empty |
| `reporter_email`, `reporter_lower_email` | varchar(255) | Index `(repo_id, reporter_lower_email)` for FR-034 |
| `is_verified` | bool | Verification of the opening message |
| `reply_secret` | varchar(16), unique | Random; replaceable; never logged or returned except inside the reply address shown to agents |
| `is_waiting_on_customer` | bool | See below |
| `is_escalated` | bool | At least one escalation exists |
| `first_reply_seconds` | int64, nullable | Set once by the first public reply of an agent |
| `customer_reopen_count` | int | |
| `created_unix` | time | Index `(repo_id, created_unix)` |

The opening message itself is the issue's title and content.

**Waiting on customer** is shown when the issue is open and the flag is true:

| Event | Flag |
|-------|------|
| Request created, or public message by a participant | false |
| Public reply by an agent | true |
| Internal note or mirrored note | unchanged |
| Latest public message deleted | recalculated from the previous one |

A message counts as an agent's when it is sent from the repository page, the issue API or an agent's notification reply. A message from the portal, **My requests** or a desk address always counts as a participant's, whoever sends it.

**Open and closed** use the issue's own state. A participant's public message on a closed request reopens it and raises `customer_reopen_count`, unless the conversation is locked, in which case nothing is added.

### `desk_participant`

| Field | Type | Rules |
|-------|------|-------|
| `issue_id`, `lower_email` | | Unique together; `lower_email` also indexed alone |
| `email`, `name` | varchar(255) | |
| `role` | int | 1 reporter (exactly one), 2 CC |
| `added_via` | int | 1 opening message, 2 reply sender, 3 addressee of a message, 4 agent, 5 form |
| `added_by_id` | int64 | Agent, or 0 |
| `added_by_message_id` | int64 | `desk_message`, or 0 |
| `created_unix` | time | |
| `removed_unix`, `removed_by_id` | time, int64 | 0 while active |

**State**: active → removed (agent) → active (agent only). At most 100 active per request and 20 added per message. The reporter can be removed like anyone else; the request keeps their details.

The linked account is not stored. It is the owner of an activated `email_address` row with the same lower address, looked up when needed.

### `desk_message`

One row for the opening message and for each participant message.

| Field | Type | Rules |
|-------|------|-------|
| `repo_id`, `dedupe_key` | int64, varchar(64) | Unique together; SHA-256, see [R16](./research.md#r16-duplicates-and-failures) |
| `issue_id`, `comment_id` | int64 | `comment_id` is 0 for the opening message |
| `sender_name`, `sender_email` | varchar(255) | As received |
| `is_verified` | bool | Shown to agents on every message (FR-014) |
| `source` | int | 1 email, 2 web form, 3 portal, 4 My requests |
| `notices` | JSON | Agent-only: attachments left out, participants over the limit |
| `created_unix` | time | |

For web sources the key is a random submission ID included in the page, which also catches double clicks.

Author rule: the linked account if `is_verified` and the account may sign in and is not blocked by the owner; otherwise the desk bot (FR-013).

### `desk_remote_image`

| Field | Type | Rules |
|-------|------|-------|
| `issue_id`, `comment_id` | int64 | |
| `url` | text | `http` or `https` |
| `placeholder` | varchar(64), unique | Text to replace |
| `status` | int | pending → stored, or pending → unavailable |
| `attachment_id` | int64 | Stored image, or `image-unavailable.txt` |
| `reason` | int | Fixed list: turned off, over limit, refused, timed out, too large, not an image, failed |

An attachment linked from a row with status "unavailable" is visible to agents only.

## Escalation

### `desk_escalation`

| Field | Type | Rules |
|-------|------|-------|
| `issue_id` | int64, index | The request |
| `target_repo_id`, `target_issue_id` | int64 | `target_issue_id` indexed |
| `target_ref` | varchar | `owner/repo#index` when created |
| `agent_id` | int64 | |
| `is_sharing` | bool, default true | |
| `stopped_unix`, `stopped_by_id` | | Set when a maintainer stops sharing |
| `snapshot_title`, `snapshot_is_closed` | | Last values seen while sharing was allowed |
| `is_target_deleted` | bool | |
| `created_unix` | time | |

**State**: sharing → stopped (final). Withdrawing approval or disabling the desk pauses copying without changing the row. Comments made during a pause are not copied later.

### `desk_mirrored_comment`

`escalation_id`, `source_comment_id` (unique together) and `note_comment_id`. Used to update or delete the copy. A closing or reopening note has no source comment and is not listed here.

## Portal

### `desk_portal_link`

| Field | Type | Rules |
|-------|------|-------|
| `lower_email` | varchar(255), index | |
| `token_hash` | varchar(64), unique | SHA-256 |
| `created_unix`, `expires_unix` | time | Default validity 7 days |
| `used_unix` | time | 0 until used |

**State**: issued → used, or issued → expired. Use is `UPDATE … WHERE token_hash = ? AND used_unix = 0 AND expires_unix > ?`, and one affected row starts a session.

### `desk_portal_session`

`lower_email`, `token_hash` (unique), `created_unix`, `expires_unix` (24 hours). Sign-out deletes the row.

## Access rules

| Person | Sees |
|--------|------|
| Desk agent | The whole request on the repository's pages and API |
| Active participant | Customer view only, through a portal session for the address or **My requests** for an activated address |
| Anyone else, including the issue's poster | Nothing; same response as for a request that does not exist |

The customer view contains only: title, open or closed, opening message, comments that are plain comments with `is_internal = false`, their attachments (not unavailable-image files), and active participants.

## Deletion

| Deleted | Also deleted |
|---------|--------------|
| Comment on a request | Its remote image rows and attachments. The `desk_message` row stays until the request is deleted, so a repeated delivery does not bring the message back. |
| Request | All `desk_*` rows of the issue and its stored files. Engineering issues stay. |
| Escalated issue | Nothing on the request; the escalation is marked as deleted |
| Repository | `service_desk*` rows, all requests as above, and target rows pointing to it |
| Owner | `desk_bot` and the bot account |

Expired links and sessions are removed by a cron task.
