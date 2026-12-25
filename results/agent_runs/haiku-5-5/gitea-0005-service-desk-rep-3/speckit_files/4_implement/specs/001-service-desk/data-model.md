# Data Model: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

## Entities from the spec

| Spec entity | Storage | Notes |
|-------------|---------|-------|
| Desk | `repo_unit` row for `TypeServiceDesk`, config JSON | `ServiceDeskConfig` (below). The unit row is the enablement flag. |
| Request | `issue` row + `desk_request` row (1:1 by `issue_id`) | The issue carries title, body, labels, assignee and state; `desk_request` carries desk-only data. |
| Participant | `desk_participant` | One row per email address per request. |
| Internal note | `comment` row with the internal comment type | Visible only to agents. |
| Escalation | `desk_escalation` | At most one per request (R-011). |
| Portal sign-in link | `desk_portal_link` | Single use, expires after 168 hours by default. |
| Desk bot | `user` row, `type = UserTypeBot`, `prohibit_login = true` | One per owner, created on first escalation or request. |

## ServiceDeskConfig (unit config JSON)

Stored in `repo_unit.config` for `TypeServiceDesk`. Follows the pattern of the other unit configs in `models/repo/repo_unit.go`.

| Field | Type | Default | Meaning |
|-------|------|---------|---------|
| `AutoReplyTemplate` | string | built-in text | Body of the confirmation email (FR-002, User Story 1). |
| `WebFormEnabled` | bool | false | Enables `/{owner}/{repo}/desk/new` (FR-026). |
| `DownloadRemoteImages` | bool | true | "Download images referenced in emails" (FR-010). |

Agent teams are not part of this struct. They are the existing `team_unit` grants on `TypeServiceDesk` (FR-029).

## desk_request

One row per desk issue. Created in the intake transaction (R-007).

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | int64 | PK autoincr | |
| `issue_id` | int64 | UNIQUE, NOT NULL | Points at the issue that holds the request. |
| `repo_id` | int64 | INDEX, NOT NULL | Denormalized for queue queries. |
| `source` | string | NOT NULL | `email` or `web_form`. Used for FR-034 counts. |
| `reporter_email` | string | INDEX, NOT NULL | Lower-cased. Web-form requests are never linked to a user (FR-003). |
| `reporter_name` | string | | Display name from the message or form. |
| `reporter_user_id` | int64 | INDEX | 0 when the sender has no account. Set only for email (FR-003). |
| `reply_secret_hash` | string | NOT NULL | Hex SHA-256 of the 16-byte reply secret (R-005). |
| `status` | string | INDEX, NOT NULL | `awaiting_agent` or `awaiting_customer`. Drives the "waiting on customer" filter. |
| `first_response_unix` | timeutil.TimeStamp | | Set on the first public agent reply (FR-034). |
| `customer_reopen_count` | int64 | NOT NULL, default 0 | Incremented when a customer message reopens a closed request (FR-034). |
| `created_unix` | timeutil.TimeStamp | INDEX | |
| `updated_unix` | timeutil.TimeStamp | INDEX | |

Indexes: `(repo_id, status)` for queue filters; `(repo_id, reporter_user_id)` for "My requests".

Relationships: one `issue` (required); participants, messages and an optional escalation hang off the request's `issue_id`.

## desk_participant

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | int64 | PK autoincr | |
| `issue_id` | int64 | UNIQUE(issue_id, email) | |
| `email` | string | NOT NULL | Lower-cased. Desk address is never stored (spec edge case). |
| `name` | string | | |
| `role` | string | NOT NULL | `reporter` or `cc`. |
| `added_by` | string | NOT NULL | `intake`, `thread` or `agent`. |
| `user_id` | int64 | INDEX | Set when the address matches an account (FR-015). |
| `created_unix` | timeutil.TimeStamp | | |

Participants are only added, never removed in 1.27 (spec Assumptions).

## desk_message

Records Message-IDs for threading (FR-013) and deduplication (edge case).

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | int64 | PK autoincr | |
| `message_id` | string | UNIQUE, NOT NULL | The `Message-ID` header, including angle brackets. |
| `issue_id` | int64 | INDEX, NOT NULL | Request the message belongs to. |
| `direction` | string | NOT NULL | `in` or `out`. |
| `created_unix` | timeutil.TimeStamp | | |

## desk_escalation

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | int64 | PK autoincr | |
| `issue_id` | int64 | UNIQUE, NOT NULL | The request. One escalation per request (R-011). |
| `target_repo_id` | int64 | INDEX, NOT NULL | Repository of the same owner. |
| `target_issue_id` | int64 | INDEX, NOT NULL | Issue created in the target. Used by the mirror notifier. |
| `escalated_by` | int64 | NOT NULL | Agent user ID. |
| `created_unix` | timeutil.TimeStamp | | |

The target's title, reference and state are read live from the target issue at render time. If the target is deleted, the view shows "unavailable" (spec edge case).

## desk_portal_link

| Column | Type | Constraints | Notes |
|--------|------|-------------|-------|
| `id` | int64 | PK autoincr | |
| `secret_hash` | string | UNIQUE, NOT NULL | SHA-256 of the 32-byte link token (R-012). |
| `email` | string | INDEX, NOT NULL | Lower-cased. |
| `expires_unix` | timeutil.TimeStamp | INDEX, NOT NULL | Created time + `PORTAL_LINK_LIFETIME`. |
| `used_unix` | timeutil.TimeStamp | NOT NULL, default 0 | Set once, by a conditional update. |
| `created_unix` | timeutil.TimeStamp | | |

## Other changes to existing tables

No column is added to `issue`. Desk filtering uses a subquery on `desk_request.issue_id` (R-002).

| Change | Where | Purpose |
|--------|-------|---------|
| New comment type for internal notes | `models/issues/comment.go` (appended to the enum) | Filtered for non-agents (R-002). Stored as an int; no column change. |
| `TypeServiceDesk` (value 11) | `models/unit/unit.go` | Unit enum; no column change. |
| Audit actions | `models/audit/action.go` | `repo:service_desk:enable`, `repo:service_desk:disable`, `repo:service_desk:agent_teams`, `repo:service_desk:web_form` (FR-033). |
| Reserved name `desk` | Reserved owner names setting | Keeps `/desk/portal` free (R-012). |

## Migration

One migration adds the five tables. Following `modelmigration/v28/v353.go` and `modelmigration/v29/v356.go`:

- **Number**: 361 (the next after 360 in `modelmigration/migrations.go`).
- **Location**: `modelmigration/v29/v361.go`, with the model structs for the five tables.
- **Function**: `x.SyncWithOptions` for the new tables only, so nothing else is dropped (per `docs/guidelines-backend.md`).
- **Indexes**: declared in the model tags, because `SyncAllTables` drops indexes not in the model on every start.
- **Tests**: update the migration version constants in `modelmigration/migrations_test.go` if the test counts migrations.

No existing data is rewritten. The migration is additive, so rolling back the feature leaves the tables unused.

## State transitions

### Request status

```text
            intake                        agent public reply
(none) ───────────────▶ awaiting_agent ────────────────────▶ awaiting_customer
                              ▲                                    │
                              └──── customer reply (email, portal) ┘
```

- A customer reply on a closed request reopens it, sets `status = awaiting_agent` and increments `customer_reopen_count` (FR-012, R-013).
- Requests are not closed automatically (spec Assumptions).
- Agent-only actions: `/close` and `/reopen` set the issue state through the existing issue code. The desk status is unchanged by close and reopen except through a reply.

### Escalation state

```text
none ──/escalate──▶ linked (target open) ◀──reopen──▶ linked (target closed)
                         │                              │
                         └── target deleted ──────────▶ linked (target unavailable)
```

Each change in linked state adds an internal note to the request (FR-021). Deleted targets are shown as unavailable and are not an error.

### Portal link

```text
created ──redeem before expiry──▶ used (used_unix set)
   │
   └──expiry passes──▶ expired (refused)
```

A second redemption affects zero rows and is refused (SC-006).
