# Data Model: Service Desk

Package `models/servicedesk`, except where stated. Migration 370 creates the tables and adds the column. Every index is also declared on the model, because startup drops undeclared ones. Reasons for the main choices are in [research.md](research.md).

## Changed: `issue`

| Column | Type | Notes |
|---|---|---|
| `is_service_desk` | bool, not null, default false | Set on creation, never changed |

`repository`, `milestone` and `label` counters and the corrections in `models/repostats` count only issues where it is false.

## `service_desk`: one per repository

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `repo_id` | unique | |
| `is_enabled` | bool | |
| `address_key` | varchar(64), unique | Lowercase, `desk-…`. Unchanged by a rename |
| `support_addresses` | JSON text | Validated, lowercase |
| `auto_reply` | text | Plain Markdown, no variables taken from the message |
| `form_enabled` | bool, default false | |
| `fetch_remote_images` | bool, default false | |
| `created_unix`, `updated_unix` | | |

**States**: absent → enabled ⇄ disabled. The row and the repository's `TypeServiceDesk` unit remain when disabled. A transfer disables the desk; the address is generated again when the new owner enables it.

`fetch_remote_images` is off by default because downloading tells a sender that the message arrived.

## `service_desk_request`: one per request

| Column | Type | Notes |
|---|---|---|
| `issue_id` | pk | |
| `repo_id` | index with `created_unix` | |
| `source` | int | 1 email, 2 form |
| `reply_token` | varchar(32), unique | 128 random bits, lowercase base32. Replaceable |
| `last_public_from_agent` | bool | "Waiting on customer" |
| `first_response_unix` | timestamp, 0 = none | First public agent reply |
| `customer_reopen_count` | int | |
| `created_unix` | | |

Name, address and verification of the reporter are on the participant and message rows.

## `service_desk_participant`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `issue_id` | unique with `lower_email` | |
| `lower_email` | varchar(255), index | |
| `email`, `name` | varchar(255) | As received, control characters removed |
| `role` | int | 1 reporter, 2 CC |
| `added_via` | int | 1 original message, 2 later To/Cc, 3 replied through the thread, 4 agent |
| `added_by_participant_id` | int64 | Lets the reporter see addresses they included |
| `status` | int | See below |
| `unsubscribe_token` | varchar(32), unique | Random |
| `auto_replied_unix` | timestamp | Set conditionally before sending, so the auto-reply goes once |
| `created_unix` | | |

| Status | Emails | Portal, My requests | Changes to |
|---|---|---|---|
| active | yes | yes | opted out, removed |
| opted out | no | yes | active (by the person or an agent), removed |
| removed | no | no | active, by an agent only |
| over limit | no | no | active, by an agent while below the limit; removed |

- Default limit is 20 active or opted-out CC participants; the reporter is not counted. Inserts run under a lock on the request.
- Exactly one reporter per request. An agent may remove them; the role stays for the history.
- No account ID is stored. Accounts are found through activated `email_address` rows when needed, so adding or removing an address takes effect at once.

## `service_desk_message`: classification of a body or comment

| Column | Type | Notes |
|---|---|---|
| `id` | pk | Used in outgoing message identifiers |
| `issue_id` | unique with `comment_id` | |
| `comment_id` | 0 = request body | |
| `kind` | int | 1 public, 2 internal, 3 held |
| `from_agent` | bool | Written through an agent channel, regardless of author |
| `sender_email`, `sender_name` | varchar(255) | Empty for agents |
| `is_verified` | bool | |
| `source` | int | 1 email, 2 form, 3 portal, 4 agent, 5 copied from escalation |
| `copied_comment_id` | int64, index | Source comment in the target repository |
| `skipped_files` | JSON text | Name and reason |
| `created_unix` | | |

- A comment without a row is treated as internal.
- `kind` never changes, except held → public when an agent accepts. Discarding deletes the comment.
- An attachment is public only if its message is public. `comment_id` 0 is the body, which is public.

## `service_desk_escalation`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `issue_id` | index | The request |
| `target_repo_id` | index | |
| `target_issue_id` | unique | An issue belongs to one request |
| `target_index` | int64 | Shown when the target is gone |
| `creator_id` | int64 | |
| `created_unix` | | |

## Escalation permission

`user_setting`, key `service_desk.escalation`, on the owning user or organization:

```json
{"mode": "none | selected | all", "repo_ids": [12, 34]}
```

A target is valid only if it has the desk's owner, is allowed here, is not archived and has the Issues unit enabled. This is checked on escalation and on every copied event.

## `service_desk_sign_in_token`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `token_hash` | char(64), unique | SHA-256 of 256 random bits |
| `lower_email` | varchar(255) | |
| `used_unix` | 0 = unused | Consumed by `UPDATE … WHERE used_unix = 0 AND expires_unix > now` |
| `expires_unix` | index | |

## `service_desk_inbound`: duplicate detection

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `repo_id` | unique with `message_hash` | |
| `message_hash` | char(64) | SHA-256 of sender and `Message-ID`; without an ID, of sender, date, subject and text |
| `created_unix` | index | |

Inserted in the same transaction as the request or comment.

## `service_desk_rate_limit`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `limit_key` | char(64), unique with `window_unix` | HMAC of limit type and value |
| `window_unix` | index | Start of the hour |
| `count` | int | Increased atomically |

## Validation

| Input | Rule |
|---|---|
| Subject | Control characters removed, "(no subject)" if empty, shortened to 255 characters with the full subject added to the body |
| Name | Control characters removed, at most 100 characters; quoted by the mail library |
| Address | `user.ValidateEmail`, one address, no control characters |
| Attachments | `[attachment]` size, type and count; the rest go to `skipped_files` |
| Message | Rejected if it has neither text nor a stored attachment |

## Deletion

| Deleted | Also deleted |
|---|---|
| Request | Request, participant, message and escalation rows, comments, attachments, history. The target issue stays |
| Comment | Its message row and attachments |
| Escalated issue | Nothing. The request shows "no longer available" and gets an internal note |
| Repository | All rows by `repo_id`, and its ID in the owner's escalation permission |
| Account | Nothing. Their messages show the recorded sender |

A daily cron task removes expired sign-in tokens, rate limit rows older than a day and inbound rows older than 90 days.
