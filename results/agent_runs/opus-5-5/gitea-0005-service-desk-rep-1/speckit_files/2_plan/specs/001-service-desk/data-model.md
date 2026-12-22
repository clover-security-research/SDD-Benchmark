# Data Model: Service Desk

**Feature**: [spec.md](./spec.md) | **Research**: [research.md](./research.md)

All new tables are created by migration `v343` (`modelmigration/v1_27/v343.go`). The models live in `models/servicedesk` (package `servicedesk`) and are registered with `db.RegisterModel`. Emails are stored lowercased, and every lookup lowercases its input first (case-insensitive matching).

## Changed tables

### `issue`

| Column | Type | Notes |
|---|---|---|
| `is_desk_request` | bool `NOT NULL DEFAULT false` | Composite index `(repo_id, is_desk_request, is_closed)`. Set once at intake and never changed. |

- `IssuesOptions.DeskRequests` (`DeskRequestsExclude` = zero value, `DeskRequestsOnly`) drives the filter. See research R3.
- The repository counters `num_issues`/`num_open_issues` count only `is_desk_request = false`.

### `repo_unit`

- No schema change. A row with `type = 11` (`unit.TypeServiceDesk`) exists only while the desk is enabled. `anonymous_access_mode` and `everyone_access_mode` are always 0 for this type.

## New tables

### `service_desk` (Desk)

| Column | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `repo_id` | int64 | UNIQUE |
| `owner_id` | int64 | INDEX. Used for the bot and agent-team scope. |
| `is_enabled` | bool | Mirrors the existence of the repo unit. The row is kept when disabled, so the address key and settings survive. |
| `address_key` | varchar(64) | UNIQUE, lowercase, `desk-…`. See R4. |
| `ack_text` | TEXT | Admin-written acknowledgement text. Max 4000 chars. Rendered as markdown in the ack mail. |
| `web_form_enabled` | bool | default false |
| `download_remote_images` | bool | default **true** |
| `created_unix` / `updated_unix` | timestamp | |

Agent teams are not stored here. They are the owner's teams with Service Desk write that are linked to the repository through `team_repo` (R2).

### `service_desk_bot`

| Column | Type | Rules |
|---|---|---|
| `owner_id` | int64 pk | One bot per owner. |
| `bot_user_id` | int64 | UNIQUE. A `user` row with `type = UserTypeBot` and `prohibit_login = true`. |

### `service_desk_request` (Desk request)

| Column | Type | Rules |
|---|---|---|
| `issue_id` | int64 pk | 1:1 with an `issue` where `is_desk_request = true` |
| `repo_id` | int64 | INDEX |
| `source` | int (`email=1`, `web=2`, `portal=3`) | Portal-created requests are reserved. 1.27 only creates requests from email and the web form. |
| `reporter_email` | varchar(320) | lowercase |
| `reporter_name` | varchar(255) | optional |
| `reporter_user_id` | int64 | INDEX. 0 when the address is not an activated email of an account. |
| `reply_secret` | varchar(32) | UNIQUE, 26 base32 chars, never changes |
| `first_message_id` | varchar(998) | Message-ID of the customer's first mail, used in `In-Reply-To`. Empty for the web form. |
| `last_public_by_agent` | bool | Drives the "waiting on customer" filter (true while open = waiting). |
| `last_public_unix` | timestamp | Last activity column in the queue |
| `first_response_unix` | timestamp | First public agent reply. 0 = none yet. |
| `customer_reopen_count` | int | |
| `created_unix` | timestamp | |

### `service_desk_participant` (Participant)

| Column | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `issue_id` | int64 | UNIQUE(`issue_id`, `email`) |
| `email` | varchar(320) | lowercase. Never an instance or desk address. |
| `name` | varchar(255) | |
| `role` | int (`reporter=1`, `cc=2`) | Exactly one reporter per request. |
| `added_by` | int (`intake=1`, `thread=2`, `agent=3`) | |
| `user_id` | int64 | INDEX. Linked account, 0 if none. |
| `created_unix` | timestamp | |

- Index `(email)` for portal lookups across all desks.
- An agent can remove a CC participant but not the reporter.

### `service_desk_message` (public message ledger)

Every public message of a request, in order. A comment is public **only** when a row here references it (R6).

| Column | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `issue_id` | int64 | INDEX(`issue_id`, `id`) |
| `comment_id` | int64 | UNIQUE when non-zero. 0 = the request body (initial message). |
| `from_agent` | bool | |
| `sender_email` / `sender_name` | varchar | The customer side. Empty for agents. |
| `sender_user_id` | int64 | Agent or authenticated account |
| `mail_message_id` | varchar(998) | The incoming Message-ID (dedupe) or the outgoing secret id |
| `created_unix` | timestamp | |

- Unique `(issue_id, mail_message_id)` when non-empty. This makes re-polled or duplicated mail idempotent.
- Deleting a comment deletes its row. Editing a comment does not re-send mail.

### `service_desk_escalation_target`

| Column | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `repo_id` | int64 | desk repo, UNIQUE(`repo_id`, `target_repo_id`) |
| `target_repo_id` | int64 | INDEX |
| `added_by_id` | int64 | Must have been able to create issues in the target at the time it was added. |
| `created_unix` | timestamp | |

### `service_desk_escalation` (Escalation)

| Column | Type | Rules |
|---|---|---|
| `id` | int64 pk | |
| `request_issue_id` | int64 | INDEX |
| `target_repo_id` | int64 | |
| `target_issue_id` | int64 | INDEX (mirroring lookup) |
| `doer_id` | int64 | escalating agent |
| `is_unavailable` | bool | Set when the target issue is deleted or its repository is deleted or transferred. Mirroring stops. |
| `created_unix` | timestamp | |

### `service_desk_portal_token` (Portal sign-in link)

| Column | Type | Rules |
|---|---|---|
| `id` | varchar(32) pk | random public id |
| `email` | varchar(320) | lowercase |
| `token_hash` | varchar(64) | SHA-256 hex of the secret. The secret only exists in the mail. |
| `expires_unix` | timestamp | INDEX. now + `PORTAL_LINK_LIFETIME`. |
| `used_unix` | timestamp | 0 = unused. Set by a conditional UPDATE. |

- A cron task (existing `DeleteExpired…` cron pattern) purges expired rows.

## Derived concepts

- **Agent**: `perm.CanWrite(TypeServiceDesk) || perm.CanWrite(TypeIssues)` on an enabled desk repo, with `[service_desk] ENABLED = true`.
- **Internal note**: any comment on a desk request without a `service_desk_message` row.
- **Waiting on customer**: `is_closed = false AND last_public_by_agent = true`.
- **Escalated** filter: an `EXISTS` subquery on `service_desk_escalation WHERE is_unavailable = false`.

## State transitions

```text
Desk:     (none) --enable--> enabled --disable--> disabled --enable--> enabled
          enabled --transfer to other owner--> disabled (agent teams dropped)
          any --regenerate address--> same state, new address_key

Request:  open --agent /close or button--> closed      [status mail to participants]
          closed --agent /reopen--> open                [status mail]
          closed --public customer message--> open      [customer_reopen_count++, bot-authored reopen]

Escalation: active --target deleted/transferred--> unavailable (terminal)

Portal token: unused --POST continue (not expired)--> used (terminal)
              unused --expiry--> expired (purged)
```

## Validation rules (from FRs)

- `ack_text` ≤ 4000 chars. The web form subject is 1–255 chars, the description ≤ 65535 chars, and the email must be valid (`net/mail`), lowercased.
- Participant add (API/UI): a valid address that is not an instance or desk address, unique per request.
- An escalation target must not be the desk repo itself, must have issues enabled, and must not be archived.
- Quick actions are parsed only from lines matching `^/(close|reopen|label|assign|escalate)\b.*$`, and only from agents through the web UI, the API or a personal reply token.
