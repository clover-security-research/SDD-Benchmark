# Data Model: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

One migration (next free number, 370 at the time of writing, in `modelmigration/v29`) adds the columns and tables below. New tables are plain `Sync`; the columns added to `issue` and `email_address` use `SyncWithOptions(IgnoreDrop…)`. Every index is declared on the model struct so `SyncAllTables` keeps it.

Models live in a new package `models/desk`, except the columns and comment types added to existing models.

## Changes to existing models

### `issue`

| Column | Type | Notes |
|---|---|---|
| `is_desk_request` | bool, NOT NULL DEFAULT false, indexed | Set at creation, never changed |

### `comment`

No new column. New types:

| Type | Value | Meaning |
|---|---|---|
| `CommentTypeDeskInternalNote` | 39 | Agent-only text. Never converted to or from `CommentTypeComment` |
| `CommentTypeDeskEvent` | 40 | Agent-only system entry; `Content` empty, details in metadata |

`CommentMetaData` gains optional desk fields: `DeskEvent` (`participant_added`, `participant_removed`, `recipients_skipped`, `attachment_skipped`, `escalated`, `escalation_closed`, `escalation_reopened`, `escalation_ended`, `quick_action_failed`, `reply_address_reset`), `DeskParticipantEmail`, `DeskAddedBy`, `DeskMirrorUserID`, `DeskMirrorUserName`, `DeskMirrorCommentID`, `DeskEscalationID`, `DeskDetail` (file name or fixed reason code only).

### `email_address`

| Column | Type | Notes |
|---|---|---|
| `is_verified` | bool, NOT NULL DEFAULT false | See research D13. Not backfilled |

### `repo_unit` (type `TypeServiceDesk` = 11)

A row means the desk is enabled. `config` holds `ServiceDeskConfig`:

| Field | Type | Default | Rule |
|---|---|---|---|
| `AcknowledgementText` | string | built-in text | Max 2000 characters. Only `{request_number}`, `{desk_name}`, `{portal_url}` are replaced; anything else is literal |
| `FormEnabled` | bool | false | |
| `DownloadRemoteImages` | bool | true | |
| `SupportAddresses` | []string | empty | Valid addresses, max 10; never become participants |

Disabling the desk deletes the unit row but keeps every `desk_*` row and the request flags (edge case "desk disabled with open requests").

### `webhook.events` JSON (`HookEvent`)

Adds `desk_data` (bool, default false) and the event key `desk_request`. No schema change.

### System user

`DeskUserID = -6`, name `gitea-desk`, full name "Service Desk", type bot. No row.

## New tables

### `desk_request`

One per request.

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `issue_id` | int64, UNIQUE | |
| `repo_id` | int64, INDEX | Follows the issue's repository |
| `source` | smallint | 1 email, 2 web form |
| `reply_secret` | VARCHAR(32), UNIQUE | 160 random bits, base32 lower case. Never logged |
| `waiting_on_customer` | bool, INDEX | True when the latest public message is from an agent |
| `first_response_unix` | timestamp | 0 until the first public agent reply |
| `customer_reopen_count` | int | |
| `created_unix` | timestamp, INDEX | |

### `desk_participant`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `issue_id` | int64, UNIQUE(`issue_id`,`lower_email`) | |
| `lower_email` | VARCHAR(255), INDEX | Lookup key for portal and history |
| `email` | VARCHAR(255) | As received |
| `name` | VARCHAR(255) | Display name from `From` or the form |
| `role` | smallint | 1 reporter, 2 CC. Exactly one reporter per request |
| `added_by` | smallint | 1 intake, 2 thread (wrote to the reply address), 3 agent, 4 form |
| `added_by_user_id` | int64 | Agent who added, else 0 |
| `state` | smallint | 1 active, 2 unsubscribed, 3 removed |
| `created_unix` | timestamp, INDEX | Also used for intake rate limits |

Rules:

- Addresses are validated with the existing email validation and stored lower-cased for matching.
- An address handled by the instance's incoming mail (matches `REPLY_TO_ADDRESS`, equals the mailer's `FROM`, or is one of the desk's support addresses) is never inserted.
- At most the configured number of CC participants is added from one message; the rest are reported in a `recipients_skipped` desk event with a count only.
- The reporter cannot be removed. A removed CC participant stays as a `removed` row.
- The account link is not stored: a participant is linked to the account that holds `lower_email` as a verified address, evaluated when read.

State transitions:

```text
active ──unsubscribe link──▶ unsubscribed ──writes to reply address or portal reply──▶ active
active ──agent removes────▶ removed      ──agent adds again──▶ active
```

Mail from a `removed` address to the reply address is dropped.

### `desk_message`

One per public message and one for the request body. Internal notes have none.

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `issue_id` | int64, INDEX | |
| `comment_id` | int64, UNIQUE(`issue_id`,`comment_id`) | 0 for the request body |
| `participant_id` | int64 | Sender for customer messages, else 0 |
| `user_id` | int64 | Agent or signed-in customer account, else 0 |
| `direction` | smallint | 1 from customer, 2 from agent |
| `channel` | smallint | 1 email, 2 form, 3 portal, 4 account, 5 web, 6 API |
| `message_id` | VARCHAR(255), INDEX | Inbound `Message-ID`; empty for non-mail and for longer IDs |
| `repo_id` | int64, INDEX(`repo_id`,`message_id`) | For duplicate detection per desk |
| `created_unix` | timestamp | |

### `desk_remote_image`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `issue_id` | int64, INDEX | |
| `comment_id` | int64 | 0 for the request body |
| `url` | TEXT | As referenced by the message |
| `state` | smallint | 1 pending, 2 stored, 3 unavailable |
| `reason` | smallint | 0 none, 1 refused, 2 failed, 3 too large, 4 not an image |
| `attachment_uuid` | VARCHAR(36) | Set when stored |

No response data is kept.

### `desk_escalation_target`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `repo_id` | int64, UNIQUE(`repo_id`,`target_repo_id`) | Desk repository |
| `target_repo_id` | int64, INDEX | Same owner as the desk repository; not the desk repository itself |
| `added_by_id` | int64 | |
| `created_unix` | timestamp | |

### `desk_escalation`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `issue_id` | int64, INDEX | The request |
| `target_repo_id` | int64 | |
| `target_issue_id` | int64, UNIQUE | The escalated issue; lookup key for mirroring and the banner |
| `creator_id` | int64 | Agent |
| `state` | smallint | 1 active, 2 ended |
| `created_unix` | timestamp | |

```text
active ──target removed | escalated issue deleted | either repository deleted or moved to another owner──▶ ended
```

A request may have several escalations. The request's displayed status is read from the escalated issue (`R#N — open/closed`) while active and shown as ended otherwise.

### `desk_portal_link`

| Column | Type | Notes |
|---|---|---|
| `id` | pk | |
| `lower_email` | VARCHAR(255), INDEX | |
| `token_hash` | VARCHAR(64), UNIQUE | SHA-256 of the token; the token is never stored |
| `created_unix` | timestamp, INDEX | Also used for the per-address limit |
| `expires_unix` | timestamp, INDEX | |
| `used_unix` | timestamp | 0 until confirmed |

Consuming a link is a conditional update (`used_unix = 0 AND expires_unix > now`) so two confirmations cannot both succeed. A cron task `cleanup_desk_portal_links` deletes expired rows (FR-055).

## Relationships

```text
repository ─1:0..1─ repo_unit(TypeServiceDesk)
repository ─1:n── desk_escalation_target ──n:1─ repository (target)
issue(is_desk_request) ─1:1─ desk_request
issue ─1:n─ desk_participant
issue ─1:n─ desk_message ─0..1:1─ comment(Comment)
issue ─1:n─ desk_remote_image
issue ─1:n─ desk_escalation ─1:1─ issue (escalated)
email_address(is_verified) ┄ computed ┄ desk_participant.lower_email
```

## Deletion

- Deleting a request (`issue_service.DeleteIssue`) deletes its `desk_request`, `desk_participant`, `desk_message`, `desk_remote_image` and `desk_escalation` rows in the same transaction; attachments are already removed with the issue (FR-055).
- Deleting a repository deletes all of the above for its issues, its escalation targets in both directions, and ends escalations pointing into it.
- Deleting an escalated issue ends its escalation.

## Derived values

| Value | Source |
|---|---|
| Is agent | `CanWrite(TypeServiceDesk) || CanWrite(TypeIssues)` on the request's repository |
| Desk address | `REPLY_TO_ADDRESS` with the token `desk-<repoID>-<slug>` |
| Reply address | `REPLY_TO_ADDRESS` with the token `deskreq-<reply_secret>` |
| Previous public message | Latest earlier `CommentTypeComment` of the request, else the request body |
| Requests created by source | `COUNT` on `desk_request` by `repo_id`, `source` |
| Median first response | Ordered offset query on `first_response_unix - created_unix` where set |
| Requests escalated | `COUNT(DISTINCT issue_id)` on `desk_escalation` joined to the desk |
| Reopened by customers | `SUM(customer_reopen_count)` |
