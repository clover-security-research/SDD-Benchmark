# Data Model: Service Desk

Storage is the existing XORM-managed database. New structs live in `models/desk` unless noted. All new tables and columns are added by one migration in `modelmigration/v1_27` and declared in the models (indexes included, because `SyncAllTables` drops undeclared ones).

Decisions behind this model are in [research.md](research.md).

## Changed existing entities

### Repository unit `TypeServiceDesk` (`models/unit`, `models/repo/repo_unit.go`)

A new unit type (value 11, name key `repo.desk`, URI `/desk`). A repository **has a desk** exactly when it has a `repo_unit` row of this type; this is the single "enabled" switch (FR-046) and the thing team permissions attach to (FR-028). The unit is globally disabled when `[service_desk] ENABLED = false` (FR-001). It is not a default unit and is not offered for anonymous/everyone public access.

Its `repo_unit.config` is a new `ServiceDeskConfig`:

| Field | Type | Default | Notes |
|---|---|---|---|
| `AcknowledgementText` | string | built-in locale text | Markdown, max 2000 characters (FR-043, FR-046) |
| `WebFormEnabled` | bool | false | FR-042 |
| `ImageDownloadEnabled` | bool | true | FR-008, FR-046 |
| `EscalationAllowed` | bool | false | Only the repository's owner (user) or an owner of its organization may change it (FR-029) |
| `EscalationAllowedByID` | int64 | 0 | Who allowed it; for the settings page and audit |

Rules:

- Saving desk settings as a repository admin carries `EscalationAllowed*` over unchanged.
- Transferring the repository to another owner resets `EscalationAllowed` to false (the consent was the previous owner's).
- Disabling the desk deletes the unit row; requests and their history stay, hidden from non-agents as before.

### `issue` (`models/issues/issue.go`)

| New column | Type | Notes |
|---|---|---|
| `is_desk_request` | bool, NOT NULL DEFAULT false, INDEX | Marks a request (FR-004). Never changes after creation. |

Every generic issue query excludes rows with this flag unless the caller explicitly asks for requests after an agent check (FR-020). The flag is also indexed in the issue indexer document.

### `comment` (`models/issues/comment.go`)

New comment type `CommentTypeDeskNote` (39): an internal note (FR-022). It supports content and attachments, does **not** support mail reply, and is not counted as conversation. Public replies stay `CommentTypeComment`. Because existing mail, webhook, feed and API-listing code selects `CommentTypeComment`, a note is excluded from them by construction; the timeline shows notes only on the agent view.

Mirrored engineering comments and escalated-issue state changes (FR-032) are `CommentTypeDeskNote` rows authored by the desk identity, with the engineer named in the content.

### System user (`models/user/user_system.go`)

New system user `gitea-service-desk` (`ServiceDeskUserID = -6`, type bot, name reserved). It has no row, no credentials and no entry in the permission system (FR-036).

### Webhook (`modules/webhook/type.go`, `models/webhook`)

New event type `desk` selectable on repository, organization and system webhooks (FR-024).

## New entities

### `desk_request` — one per request, 1:1 with an `issue` row

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | Also the identifier used in portal URLs |
| `issue_id` | int64 UNIQUE | |
| `repo_id` | int64 INDEX | Desk repository; kept in sync on issue move (requests cannot be moved in 1.27) |
| `source` | int | 1 email, 2 web form (FR-004, FR-049) |
| `reply_token` | varchar(32) UNIQUE | 160 random bits, lowercase base32; the unguessable part of the reply address and the HMAC key for message references (FR-014, FR-015) |
| `last_public_by` | int | 0 none, 1 customer, 2 agent; drives "waiting on customer" (FR-025) |
| `first_response_unix` | timestamp | First public reply by an agent; 0 until then (FR-049) |
| `customer_reopen_count` | int | Incremented when a customer reply reopens the request (FR-018, FR-049) |
| `created_unix` | timestamp INDEX | |

State: the request's open/closed state is the issue's. Transitions that touch this table:

```text
created ──agent public reply──▶ last_public_by=agent (first_response_unix set once)
        ──customer message────▶ last_public_by=customer
closed  ──customer message────▶ reopened, customer_reopen_count+1
```

### `desk_participant` — reporter and CC addresses of a request

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `issue_id` | int64 UNIQUE(issue_email) | |
| `email` | varchar(255) UNIQUE(issue_email), INDEX | Lowercased address |
| `name` | varchar(255) | Display name from the message or form; may be empty |
| `role` | int | 1 reporter, 2 CC (FR-006, FR-017) |
| `source` | int | 1 intake, 2 thread, 3 agent (FR-017) |
| `added_by_id` | int64 | Agent who added it, when source is agent |
| `removed` | bool | Set when an agent removes the participant; a removed address gets no mail, sees nothing in the portal and cannot rejoin through the thread until an agent adds it again (FR-017, US4-4) |
| `created_unix` | timestamp | |

Validation: exactly one reporter per request; the reporter cannot be removed; the address must be a syntactically valid email; addresses that are a desk address, a request reply address, any `%{token}` form of the incoming address or the instance's sending address are rejected (mail loops); at most `MAX_CC_PER_MESSAGE` CC rows are created from one message (FR-019).

The **linked account** (FR-013) is not stored. It is resolved at read time by joining `email_address` on `lower_email = desk_participant.email AND is_activated = true`, so an address that stops being verified drops out immediately and an unverified primary address never matches.

### `desk_message` — provenance of each customer-originated message

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `issue_id` | int64 INDEX | |
| `comment_id` | int64 INDEX | 0 for the request's own content |
| `channel` | int | 1 email, 2 web form, 3 portal, 4 account (My requests) |
| `sender_email` | varchar(255) | Lowercased |
| `sender_name` | varchar(255) | |
| `confirmed_user_id` | int64 | Account the sender was confirmed as (FR-011); 0 when unconfirmed |
| `message_id` | varchar(255) INDEX | Incoming `Message-ID`, empty for non-email channels; used to drop a redelivered message |
| `created_unix` | timestamp | |

This is where "received through the desk from *name* <*address*>" is read from (FR-012, FR-021); the issue and comment content never contain contact details. A public comment with no `desk_message` row was written by an agent in Gitea.

### `desk_escalation` — link from a request to an issue opened for it

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `issue_id` | int64 INDEX | The request |
| `target_issue_id` | int64 UNIQUE | The escalated issue; also how an issue is recognised as an escalation (FR-033) and how comments are mirrored (FR-032) |
| `target_repo_id` | int64 | |
| `target_ref` | varchar(255) | Snapshot `owner/repo#index` |
| `target_title` | varchar(255) | Snapshot, refreshed on title change |
| `target_is_closed` | bool | Snapshot, refreshed on close/reopen |
| `doer_id` | int64 | Agent who escalated |
| `created_unix` / `updated_unix` | timestamp | |

The snapshot columns are what an agent sees (FR-031, FR-034); the agent view never loads the target issue under the agent's identity. If the target issue or repository is deleted the row stays with its last snapshot.

### `desk_portal_token` — portal sign-in links

| Column | Type | Notes |
|---|---|---|
| `id` | int64 pk | |
| `email` | varchar(255) INDEX | Lowercased address the link signs in |
| `token_hash` | char(64) UNIQUE | SHA-256 of the 256-bit random token; the token itself is only in the email (FR-037) |
| `expires_unix` | timestamp INDEX | Created + `PORTAL_LINK_LIFETIME` (default 7 days) |
| `created_unix` | timestamp | |

A link is usable any number of times until it expires. Expired rows are removed by a cron task.

## Derived, not stored

| Concept | Derivation |
|---|---|
| Agent of a desk | Repository has the desk unit **and** the doer's repository permission has write on `TypeServiceDesk` or on `TypeIssues` (FR-028). The desk identity and other system users are never agents. |
| Desk admin | Repository admin permission. |
| Agent team | A team assigned to the repository whose `team_unit` access for `TypeServiceDesk` is write or higher. |
| Desk address | `[email.incoming] REPLY_TO_ADDRESS` with `%{token}` replaced by `desk=<owner>=<repo>` (lowercased), or `desk=<repo id>` when the local part would exceed 64 characters. See [contracts/email.md](contracts/email.md). |
| Request reply address | `%{token}` replaced by `req=<reply_token>`. |
| Portal / My requests list | `desk_participant` rows with `removed = false` whose `email` equals the session address (portal) or any activated `email_address` of the signed-in account (My requests). |
| Public conversation | The request content plus comments of type comment, close and reopen. Notes and every other comment type are excluded by an allow-list, not a deny-list. |
| Desk figures (FR-049) | Counts and a median over `desk_request` / `desk_escalation` for the trailing 30 days. |

## Deletion

- Deleting a request (issue) deletes its `desk_request`, `desk_participant`, `desk_message` and `desk_escalation` rows.
- Deleting a repository deletes the rows of all its requests; `desk_escalation` rows that point *to* its issues stay as snapshots.
- Deleting an escalated issue leaves the `desk_escalation` row.
