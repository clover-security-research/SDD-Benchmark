# Data Model: Service Desk

All new tables use the `service_desk_` prefix and are created in `modelmigration/v29/v370.go`. Emails are stored lowercased (`email`) with the original form kept in `display_name` where needed. Timestamps are `timeutil.TimeStamp`.

## Changes to existing tables

| Table | Column | Type | Notes |
|-------|--------|------|-------|
| `issue` | `is_service_desk` | bool NOT NULL DEFAULT false, INDEX | Set only at request creation |
| `comment` | `is_internal` | bool NOT NULL DEFAULT false | Agent-only comment |
| `repo_unit` | (existing `config` JSON) | `ServiceDeskConfig` | Desk configuration, no schema change |
| `team_unit` | (existing rows) | `type=11`, `access_mode` | Agent team marker |

## service_desk_request (1:1 with desk issue)

| Field | Type | Rules |
|-------|------|-------|
| `id` | pk | |
| `issue_id` | int64 UNIQUE | FK `issue.id` |
| `repo_id` | int64 INDEX | Denormalized for desk filters |
| `channel` | varchar(10) | `email` or `web` |
| `reporter_name` | varchar(255) | From display name |
| `reporter_email` | varchar(255) INDEX | Lowercased |
| `reporter_user_id` | int64 INDEX | Linked account, 0 if none; keeps value if email later changes |
| `first_message_id` | varchar(255) | Message-ID of the first message (empty for web form) |
| `reply_secret` | varchar(40) UNIQUE | Base32 of 16 random bytes, used in request address |
| `reopen_count` | int | Customer-triggered reopens |
| `last_public_by` | varchar(10) | `agent` or `customer`; drives "waiting on customer" |
| `created_unix` | | |

## service_desk_participant

| Field | Type | Rules |
|-------|------|-------|
| `id` | pk | |
| `request_id` | int64 | UNIQUE with `email` |
| `email` | varchar(255) | Lowercased; unique per request |
| `display_name` | varchar(255) | |
| `role` | varchar(10) | `reporter` or `cc` |
| `user_id` | int64 | Linked account or 0 |
| `added_via` | varchar(20) | `intake_cc`, `reply_address`, `agent`, `web` |
| `added_by_user_id` | int64 | Agent, if added manually |
| `added_unix` | | Visible to agents |

Rules: at most `MAX_CC_PER_REQUEST` (20) cc rows per request; the reporter row cannot be removed; removal is by agents only and recorded as an internal note.

## service_desk_message

| Field | Type | Rules |
|-------|------|-------|
| `id` | pk | |
| `message_id` | varchar(255) UNIQUE | Inbound or outbound Message-ID, case-sensitive as received |
| `request_id` | int64 INDEX | |
| `comment_id` | int64 | 0 for the initial body |
| `participant_id` | int64 | Sender for inbound, 0 for outbound |
| `direction` | varchar(3) | `in` or `out` |
| `created_unix` | | |

Used for dedupe (FR-007), header threading (FR-012) and attributing a comment to a participant (display name of customer comments, since the poster is the service identity or account).

## service_desk_escalation

| Field | Type | Rules |
|-------|------|-------|
| `id` | pk | |
| `request_issue_id` | int64 INDEX | Desk request issue |
| `target_issue_id` | int64 UNIQUE | Escalated issue |
| `target_repo_id` | int64 | Must belong to the desk owner |
| `created_by_user_id` | int64 | Agent |
| `created_unix` | | |

A request may be escalated more than once; each escalation has its own row.

## service_desk_portal_link

| Field | Type | Rules |
|-------|------|-------|
| `id` | pk | |
| `token_hash` | varchar(64) UNIQUE | SHA-256 hex of the token |
| `email` | varchar(255) INDEX | |
| `expires_unix` | int64 | Now + `PORTAL_LINK_VALIDITY` |
| `used_unix` | int64 | 0 until used; single-use |

State: `issued → used` or `issued → expired`. Expired and used rows are purged by a cron task.

## service_desk_image (queue payload, plus placeholder attachments)

Not a table. The queue item holds `{request_id, comment_id|0, url, content_id}`. Results are written as `repo_attachment` rows; failed ones are recorded as an attachment with a `placeholder` name and the URL and reason in the name/comment text only (no content).

## Desk configuration (`repo_unit` config JSON)

```text
ServiceDeskConfig {
  Enabled            bool
  AutoReplyText      string   // template placeholders: {{.Number}}, {{.PortalURL}}, {{.Title}}
  WebFormEnabled     bool
  DownloadImages     bool     // default true
  AgentTeamIDs       []int64  // mirrored from team_unit for display; team_unit is authoritative
}
```

## Owner service identity

`user` row: `type = UserTypeBot`, `name = <owner>-desk`, `prohibit_login = true`, `must_change_password = false`, random unusable password, `visibility = private`. Created at first desk enable per owner (FR-034).

## Validation summary

- Participant emails are lowercased and syntactically validated; invalid `Cc` addresses are ignored.
- Titles: empty → `(no subject)`; truncated to 255 chars.
- Request creation: sender rate limit, desk enabled, not an automatic mail, not a duplicate Message-ID.
- Escalation: doer is agent; target repo owner == desk owner; target not archived/deleted; issues unit enabled.
- Quick actions: author must be agent and verified channel.

## Audit actions (added to `models/audit/action.go`)

`repository_service_desk_enable`, `repository_service_desk_disable`, `repository_service_desk_agent_teams_update`, `repository_service_desk_web_form_toggle`.
