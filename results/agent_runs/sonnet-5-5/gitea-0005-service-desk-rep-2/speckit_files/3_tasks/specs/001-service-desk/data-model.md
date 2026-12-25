# Data Model: Gitea Service Desk

All tables are created by one migration (`modelmigration`, ID 370). Names follow the existing `snake_case` xorm mapping. All email addresses are stored lower-cased.

## Changes to existing tables

| Table | Column | Type | Notes |
|---|---|---|---|
| `issue` | `is_desk_request` | bool, default false | Index `(repo_id, is_desk_request)`. Also an indexer field. |
| `comment` | `is_internal` | bool, default false | Default-deny in comment finders. |
| `repo_unit` | (none) | | New unit type 11 uses the existing `config` JSON. |

`ServiceDeskConfig` (JSON in `repo_unit.config` for `TypeServiceDesk`):
- `AgentTeamIDs []int64`: teams (with write on this unit) shown as agent teams. Authority is still the team's unit permission.
- `AckTemplate string`: admin-editable acknowledgement text. Empty means the default.
- `WebFormEnabled bool`
- `ImageDownload bool` (default true)
- `EscalationTargetIDs []int64`: permitted repositories. Must belong to the same owner.

## `desk_request`

| Field | Type | Notes |
|---|---|---|
| `id` | pk | |
| `issue_id` | int64, unique | The desk-marked issue. |
| `repo_id` | int64, index | The desk repository. |
| `reporter_name` | varchar(255) | |
| `reporter_email` | varchar(255), index | |
| `reporter_user_id` | int64, index, 0 if none | Set only for authenticated registered senders. |
| `source` | varchar(16) | `email` or `web`. |
| `first_message_id` | varchar(255) | Message ID of the inbound message. |
| `reply_secret` | varchar(64) | Random, used in the request reply token (R-04). Never shown. |
| `created_unix`, `updated_unix` | | |

Rules: created together with its issue in one transaction. `reporter_user_id` is set only when FR-003 authentication passes. Deleting the issue or repository deletes the row.

## `desk_participant`

| Field | Type | Notes |
|---|---|---|
| `id` | pk | |
| `request_id` | int64 | |
| `email` | varchar(255) | Unique per `(request_id, email)` (edge case "same address"). |
| `name` | varchar(255) | |
| `user_id` | int64, 0 if none | Link to a registered user. |
| `role` | varchar(16) | `reporter` or `cc`. |
| `added_via` | varchar(16) | `intake`, `thread` or `agent`. |
| `from_comment_id` | int64, 0 if none | For `agent` and `thread` additions, only later public replies are sent (FR-039). |
| `created_unix` | | |

Rules: the reporter is always a participant with role `reporter`. A duplicate address keeps the strongest existing role. Public replies are emailed to every participant whose row exists at send time.

## `desk_message_ref`

`message_id` (varchar(255), unique), `request_id` (index), `created_unix`. One row per outbound desk email, recording its random `Message-ID` for thread proof (R-05).

## `desk_escalation`

| Field | Notes |
|---|---|
| `id` | pk |
| `request_id` | index |
| `target_repo_id`, `target_issue_id` | The engineering issue. `target_issue_id` is indexed for the mirroring lookups. |
| `created_by_id` | The agent who escalated. |
| `created_unix` | |

Rules: the target repository must be in `EscalationTargetIDs` and have the same owner as the desk repository when the escalation is created. A request may have several escalations. State is read from the target issue, not copied.

## `desk_portal_token`

`id`, `token_hash` (char(64), unique), `email`, `kind` (`link` or `session`), `expires_unix` (index), `used_unix` (0 until consumed), `created_unix`.

State: `link` (unused, unexpired) → consumed on first open → `session` issued. Expired rows are removed by a cron.

## `desk_stat`

Per desk: `repo_id` (unique), `created_email`, `created_web`, `escalations`, `customer_reopens`. First-response samples go to `desk_first_response(request_id unique, repo_id, seconds)`. The median is computed on read.

## Comment-level data

An internal note is a `comment` with `is_internal = true`. A comment that arrived from a participant by email or the portal is a normal comment with a poster of the desk bot and a `desk_comment_author` metadata record:

`desk_comment_author(comment_id unique, participant_id, name, email)`.

This keeps the poster identity for display without exposing it in the issue text. A comment mirrored from an escalated issue is an internal note whose body starts with the engineer's display name.

## Request lifecycle

```text
created (open) ──agent reply──▶ waiting on customer (derived: last public message is from an agent)
open ──/close or close action──▶ closed ──participant public reply──▶ open (customer reopen counted)
open/closed ──escalate──▶ + desk_escalation row; the request shows the target issue state
```

"Waiting on customer" and "escalated" are derived from the last public comment and the escalation rows, not stored.

## Validation summary

- Participants per message are capped (a constant, default 10) and acknowledgements per address per window are capped with cache counters (R-12).
- Titles can be edited only by agents.
- Escalation targets cannot include the desk repository itself or another owner's repositories.
