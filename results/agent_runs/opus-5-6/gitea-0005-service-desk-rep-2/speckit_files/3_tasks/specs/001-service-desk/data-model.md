# Data Model: Service Desk

Phase 1 output for [plan.md](./plan.md). Reasons are in [research.md](./research.md). Column types follow existing Gitea models; times are Unix timestamps. New tables live in `models/servicedesk/`, with schema changes in `modelmigration/v29/v370.go`.

## Changes to existing models

| Model | Change |
|---|---|
| `issue` | `is_desk_request` boolean, not null, default false. Set on creation, never changed. Never true for a pull request. |
| `comment` | New type `CommentTypeInternalNote` (39), valid only on requests. The type never changes after creation. |
| `repo_unit` | New type `TypeServiceDesk` (11), no configuration. Not a default unit; no anonymous or public access. |
| `milestone`, `label`, `repository`, `project` counts | Exclude requests, also when recalculated by `doctor` and the test consistency checks. |

Existing rows need no data changes: no issue is a request before this feature.

## Entities

### Desk (`service_desk`)

One per repository; created on first enable, kept when disabled.

| Field | Rules |
|---|---|
| `id`, `repo_id` | `repo_id` unique |
| `is_enabled` | Accepts mail and forms only if this is set, the instance switch is on and the repository is not archived |
| `confirmation_text` | Optional Markdown, at most 5000 characters; rendered without references |
| `public_addresses` | List of valid email addresses, at most 20, stored in lower case. This instance's desk and reply addresses are rejected |
| `is_form_enabled` | Default false |
| `download_images` | Default true |
| `created_unix`, `updated_unix` | |

### Desk address (`service_desk_address`)

| Field | Rules |
|---|---|
| `id`, `desk_id` | |
| `token` | Part that replaces `%{token}`, e.g. `desk-acme-shop`. Lower case, unique across all desks, retired ones included |
| `is_current` | Exactly one current address per desk |

The complete local part has at most 64 characters. A changed operator prefix that makes stored addresses too long is reported as a startup configuration problem.

### Desk bot (`service_desk_bot`)

`owner_id` (unique), `user_id` (unique). The user has type bot and login prohibited. After a transfer, new messages use the new owner's bot; existing messages keep their author. The bot is removed with its owner; its messages then show the existing "deleted user".

### Request (`service_desk_request`)

One per issue with `is_desk_request`.

| Field | Rules |
|---|---|
| `id`, `desk_id`, `repo_id` | |
| `issue_id` | Unique |
| `public_id` | Unique, random; used in customer links |
| `reporter_name` | At most 255 characters, control characters removed |
| `reporter_email`, `reporter_lower_email` | As written, and in lower case for matching (indexed) |
| `source` | `email` or `web` |
| `is_verified` | Whether the first message's sender was verified |
| `last_public_by_agent` | "Waiting on customer" when true and the request is open |
| `first_public_reply_unix` | Set once, by the first public reply of an agent |
| `reopened_count` | Reopened by customers |
| `skipped_participants` | Number of CC addresses over the limit |

The linked account is not stored. It is looked up from activated addresses, so changes to a user's addresses apply immediately (FR-066, FR-067). The account that authored a verified message is the issue's or comment's poster.

### Participant (`service_desk_participant`)

| Field | Rules |
|---|---|
| `id`, `request_id` | |
| `name`, `email`, `lower_email` | `(request_id, lower_email)` unique |
| `role` | `reporter` (exactly one, cannot be removed) or `cc` |
| `added_via` | `message`, `copied` (listed in another person's message) or `agent` |
| `added_by_email`, `added_by_user_id` | Who caused it |
| `removed_unix`, `removed_by_user_id` | 0 while current. The row stays so that the address cannot rejoin |

### Message details (`service_desk_message`)

Details of a request body (`comment_id` 0) or a comment. `(issue_id, comment_id)` unique.

| Field | Rules |
|---|---|
| `channel` | `email`, `form`, `portal`, `web`, `agent_email`, `api`, `escalation` or `system` |
| `sender_name`, `sender_email` | Empty for agents and system messages |
| `is_verified` | |
| `is_customer` | Distinguishes participants from agents, also for people who are both |

`system` notes are written by the bot for added or removed participants and skipped attachments. They notify nobody.

### Reply key (`service_desk_reply_key`)

`id`, `request_id`, `secret` (20 base32 characters, unique), `retired_unix` (0 for the current key). Exactly one current key per request. The secret is stored readable because every outgoing email needs it. It is never shown in the UI, API, webhooks or logs.

### Mail reference (`service_desk_mail`)

| Field | Rules |
|---|---|
| `desk_id`, `message_hash` | Unique together; SHA-256 of the message ID, or of the raw message if it has none |
| `direction` | `in` or `out` |
| `request_id`, `comment_id`, `reply_key_id` | |
| `message_id` | Original value for `References`; cleared when the request is deleted |

After deletion the row remains with `request_id` 0, so replies to a deleted request and repeated messages are recognized and dropped.

### Remote image (`service_desk_image`)

| Field | Rules |
|---|---|
| `id`, `issue_id`, `comment_id` | A placeholder is resolved only within the issue it belongs to |
| `url` | At most 2048 characters; longer ones are marked not allowed |
| `state` | `pending`, `stored`, `failed` |
| `reason` | `unreachable`, `too_large`, `not_image`, `not_allowed`; empty unless failed |
| `attachment_id` | Set when stored |
| `attempts` | Interrupted jobs are queued again at startup, at most 3 attempts |

### Escalation scope (`service_desk_escalation_scope`, `service_desk_escalation_repo`)

Scope: `desk_id` (unique), `owner_id`, `mode` (`none`, `selected`, `all`), `granted_by_user_id`, `updated_unix`. Selected repositories: `(desk_id, repo_id)`, unique. A scope is valid only while `owner_id` is still the desk repository's owner.

### Escalation (`service_desk_escalation`)

`id`, `request_id`, `target_repo_id`, `target_issue_id` (unique), `target_index`, `escalated_by_user_id`, `created_unix`, `is_target_gone`. A request may have several.

### Copied comment (`service_desk_copied_comment`)

`escalation_id`, `source_comment_id` (unique together), `note_comment_id`, `source_updated_unix`.

### Portal token (`service_desk_portal_token`)

`token_hash` (unique), `lower_email`, `return_public_id`, `expires_unix`, `used_unix`. The token has 256 random bits.

### Portal session (`service_desk_portal_session`)

`session_hash` (unique), `lower_email`, `expires_unix` (at most 24 hours after creation, not extended). Access is computed from current participants on every page view.

### Rate limit (`service_desk_rate_limit`)

`scope`, `key_hash`, `window_unix` (unique together), `count`. Expired rows, tokens and sessions are removed by a scheduled task.

## Relations

```text
repository 1─0..1 service_desk ─┬─1..n address
                                ├─0..1 escalation scope ─0..n selected repository
                                ├─0..n mail reference
                                └─0..n request 1─1 issue ─┬─0..n comment
                                         │                └─0..n message details, remote images
                                         ├─1..n participant
                                         ├─1..n reply key
                                         └─0..n escalation ─0..n copied comment
owner 1─0..1 service_desk_bot 1─1 user
email address 1─0..n portal token, portal session
```

## State transitions

**Desk**

| From | Event | To |
|---|---|---|
| none | Admin enables it | enabled; unit, address and bot are created |
| enabled | Admin disables it | disabled; intake, public replies and copying stop; access rules stay |
| disabled | Admin enables it | enabled with the same address and data |
| any | Repository renamed | new current address, old one retired |
| any | Repository transferred | as renamed; escalation scope reset to `none`, new owner's bot |
| any | Repository deleted | desk data and addresses deleted |

**Request**

| From | Event | To |
|---|---|---|
| new | Accepted message | open; reporter, CC participants and reply key created |
| open | Agent closes it | closed; participants are emailed |
| closed | Agent reopens it | open; participants are emailed |
| closed | Public message from a participant | open; `reopened_count` increases |
| any | Agent's public reply | `last_public_by_agent` true |
| any | Participant's message | `last_public_by_agent` false |
| any | Internal note | no change to these fields |
| any | Admin deletes it | all rows and files deleted; mail hashes remain without content |

**Participant**: added → removed by an agent → added again only by an agent. Each removal retires the current reply key, creates a new one and ends access and email at once.

**Sign-in token**: issued → used (after confirmation) or expired. Marking it used is one conditional update; if no row changes, sign-in is refused.

**Remote image**: pending → stored or failed. Both are final.

**Escalation**: active → paused when the scope, owner or desk state no longer allows it → active again if allowed again. Comments made in between are not copied later. A deleted target sets `is_target_gone`.

## Customer view

The only fields a participant can receive, on any channel:

- request number, title, state, creation time and desk name
- the request body and comments of type `CommentTypeComment`: text without quick actions, time, and author shown as the desk's name for agents and as name or address for participants
- attachments of those messages

It is built by a query that names these fields and comment types. It never filters a loaded agent view.
