# Data Model: Service Desk

All tables are created by one migration (`modelmigration/v29/v370.go`) and declared as XORM models under `models/servicedesk/` (new package), except the two new columns on existing tables. Timestamps are `timeutil.TimeStamp`. Email addresses are stored lowercased and trimmed; display names are stored as received.

## Changes to existing tables

| Table | Column | Type | Notes |
|---|---|---|---|
| `issue` | `is_desk_request` | bool, NOT NULL, default false, index | Set at creation of a desk request; never cleared. Drives visibility filters (FR-024). |
| `comment` | `is_internal` | bool, NOT NULL, default false | Internal note (FR-020/021). Also set on mirrored escalation notes and quick-action failure notes. |

Also: `unit.TypeServiceDesk = 11` (stored in `repo_unit.type` and `team_unit.type`, no schema change).

## ServiceDesk (`service_desk`)

One row per repository that has ever enabled a desk.

| Field | Type | Rules |
|---|---|---|
| `id` | int64 PK | |
| `repo_id` | int64, UNIQUE | Desk repository. |
| `owner_id` | int64, index | Repository owner, for bot lookup and escalation-target scope. |
| `is_enabled` | bool | FR-002. Disabled desks accept no mail/form; requests stay hidden (FR-018, Story 8.5). |
| `ack_text` | TEXT | Desk acknowledgement text (plain text, max 4000 runes). |
| `web_form_enabled` | bool, default false | FR-034. |
| `remote_images_enabled` | bool, default true | FR-009. |
| `bot_id` | int64 | Desk bot of the owner (shared by all desks of that owner). |
| `created_unix`, `updated_unix` | | |

Validation: enabling requires instance `[service_desk] ENABLED`, Issues unit enabled on the repo, and the desk address token not resolving to another enabled desk (edge case "hyphens").

Agent teams are not stored here: they are the teams with Service Desk write linked to the repository (research R2).

## ServiceDeskRequest (`service_desk_request`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 PK | Used in reply token (base36). |
| `issue_id` | int64, UNIQUE | The request's issue. |
| `desk_id` | int64, index | |
| `source` | int (enum) | `1 = email`, `2 = web_form`. |
| `reply_secret` | VARCHAR(32) | 16 random bytes, lowercase base32. Never exposed to non-participants; never derivable (FR-014). |
| `last_public_by_agent` | bool, index | "Waiting on customer" filter (FR-019). Updated on each public message. |
| `customer_replied_while_closed` | bool, index | "Customer replied" state for closed requests (Story 3.5). Cleared when an agent replies or reopens. |
| `customer_reopen_count` | int | FR-039 "reopened by customers": incremented each time a customer message arrives while the request is closed (customers cannot change state, see Story 3.5). |
| `first_response_unix` | timestamp, default 0 | Time of first public agent reply (FR-039). |
| `last_activity_unix` | timestamp, index | Queue sort and "last activity" column. |
| `created_unix` | | |

Deleting the issue deletes this row, its participants, messages and escalations (cascade in the issue deletion service), which invalidates the reply address (FR-018).

## ServiceDeskParticipant (`service_desk_participant`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 PK | |
| `request_id` | int64 | UNIQUE(`request_id`, `email`). |
| `email` | VARCHAR(255), index | Lowercased. Never a desk or incoming address (FR-011). |
| `name` | VARCHAR(255) | Display name from header or form. |
| `role` | int | `1 = reporter`, `2 = cc`. Exactly one reporter per request. |
| `added_via` | int | `1 = intake`, `2 = thread`, `3 = agent`, `4 = portal`, `5 = web_form`. |
| `added_by_message_id` | int64 | `service_desk_message.id` that added a threaded participant (FR-016); 0 otherwise. |
| `added_by_user_id` | int64 | Agent who added the participant manually; 0 otherwise. |
| `user_id` | int64, index | Linked account when the address is the primary or an activated secondary email of a user (FR-030); recomputed on add and when a user activates/removes an email. |
| `created_unix` | | |

Removing a participant deletes the row: no more mail, no portal or My requests access; their past messages remain (edge case).

## ServiceDeskMessage (`service_desk_message`)

Records the external origin of a request body or comment.

| Field | Type | Rules |
|---|---|---|
| `id` | int64 PK | |
| `request_id` | int64, index | |
| `comment_id` | int64, index | 0 for the request's original body. |
| `from_email` | VARCHAR(255) | Sender address (attribution only, never identity — FR-017). |
| `from_name` | VARCHAR(255) | |
| `channel` | int | `1 = email`, `2 = portal`, `3 = web_form`. |
| `mail_message_id` | VARCHAR(255), index | Incoming `Message-ID`, used to ignore duplicates delivered twice. |
| `skipped_attachments` | TEXT (JSON) | Names and reasons of attachments not stored. |
| `created_unix` | | |

## ServiceDeskEscalationTarget (`service_desk_escalation_target`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 PK | |
| `desk_id` | int64 | UNIQUE(`desk_id`, `target_repo_id`). |
| `target_repo_id` | int64 | Must belong to the desk's owner (FR-005), must not be the desk repo, must have Issues enabled. |
| `added_by` | int64 | Org owner (any org repo) or admin of the target repo. |
| `created_unix` | | |

## ServiceDeskEscalation (`service_desk_escalation`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 PK | |
| `request_issue_id` | int64, index | |
| `target_issue_id` | int64, index | Follows issue transfers because it references the issue ID. |
| `escalated_by` | int64 | Agent. |
| `last_title` | VARCHAR(255) | Last known title/state, shown when the target is unreachable (edge case). |
| `last_is_closed` | bool | |
| `created_unix` | | |

Escalation is refused unless the target repo is currently a target of the desk, not archived, and Issues enabled (FR-005, Story 4.6). Mirroring stops when the target issue is deleted or the request is deleted.

## ServiceDeskPortalToken (`service_desk_portal_token`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 PK | |
| `token_hash` | VARCHAR(64), UNIQUE | SHA-256 hex of a 32-byte random token; the token itself only exists in the emailed link. |
| `email` | VARCHAR(255), index | |
| `expires_unix` | timestamp, index | `created + PORTAL_LINK_LIFETIME` (default 7 days). |
| `used_unix` | timestamp, default 0 | Set by conditional `UPDATE … WHERE used_unix = 0` (single use). |
| `created_unix` | | |

State: `issued → used` or `issued → expired`. Expired and used rows are purged by a cron task. Requesting a new link does not invalidate earlier unused ones (edge case).

## ServiceDeskRateLimit (`service_desk_rate_limit`)

| Field | Type | Rules |
|---|---|---|
| `id` | int64 PK | |
| `key` | VARCHAR(255), UNIQUE | `ack:<email>`, `portal:addr:<email>`, `portal:ip:<ip>`, `form:ip:<ip>`. |
| `window_start` | timestamp | Start of the current hour window. |
| `count` | int | Incremented with a conditional `UPDATE` (research R9). |

## Desk bot (existing `user` table)

`type = UserTypeBot`, `prohibit_login = true`, `is_active = true`, name `<owner>-service-desk` (suffix if taken), no email notifications, no repository or team membership (FR-028).

## Relationships

```text
repository 1─1 service_desk ─* service_desk_escalation_target ─1 repository (target)
service_desk 1─* service_desk_request 1─1 issue (is_desk_request = true)
service_desk_request 1─* service_desk_participant ─0..1 user
service_desk_request 1─* service_desk_message ─0..1 comment
issue (request) 1─* service_desk_escalation *─1 issue (target)
service_desk *─1 user (bot, per owner)
```

## Request state transitions

| From | Event | To / effect |
|---|---|---|
| — | intake email / form | open; reporter + CC participants; ack mail; agents notified |
| open | public agent reply | `last_public_by_agent = true`; mail to participants; sets `first_response_unix` if 0 |
| open | customer message (email/portal) | `last_public_by_agent = false` |
| open | internal note | no customer mail; agents notified |
| open | close / reopen by agent | state mail to participants (Story 2.6) |
| closed | customer message | stays closed; `customer_replied_while_closed = true`; `customer_reopen_count++` |
| any | escalate | escalation row; internal note; webhook `service_desk_request` `escalated` |
| any | delete issue | all desk rows removed; reply address dead |

## Visibility rule (summary)

A viewer V sees request R (and its comments, participants, attachments) iff V is site admin, or V is a desk agent of R's repository (research R2). Portal/My requests sessions for address A see R iff A is a current participant of R, and then only R's original body, comments with `is_internal = false`, and their attachments.
