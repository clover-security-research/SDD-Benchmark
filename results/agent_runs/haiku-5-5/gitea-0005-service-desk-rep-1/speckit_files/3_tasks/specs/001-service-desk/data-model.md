# Data Model: Service Desk

**Feature**: `001-service-desk` | **Date**: 2026-12-24 | **Research**: [research.md](research.md)

Schema changes are made through a new migration under `modelmigration/` (see `docs/development.md`, "Database migrations"). New tables are created by that migration. The new issue column is added by the same migration. Models live in a new package `models/servicedesk`, except for the unit config, which lives in `models/unit`.

## Entities

### Desk (repository unit config)

A desk is a repository with the `TypeServiceDesk` unit enabled. There is no separate desk table.

| Field | Type | Notes |
|---|---|---|
| `enabled` | derived | Unit present on the repository. Enabling and disabling add and remove the unit (FR-031, FR-037). |
| `auto_reply` | text | Acknowledgement body text. Empty uses the built-in text. Desk admin only (FR-031). |
| `web_form_enabled` | bool | Enables `/{owner}/{repo}/desk/new` (FR-023). Desk admin only. |
| `download_images` | bool | Default true. Controls FR-028. Desk admin only. |
| Agent teams | derived | Teams with write on the ServiceDesk unit of the repository (FR-032). Not stored in the config. |

Validation: the desk repository must have the issues unit enabled. Enabling the desk also creates the desk bot for the owner (FR-036). Email intake is optional per instance; a desk without incoming mail still serves the web form and portal (spec Assumptions), so no check ties enabling to incoming mail.

### Request

A request is an issue in a desk repository. The issue row holds the title, body, state and labels, and gets one new column. The desk-specific fields are in `service_desk_request`.

**`issue` (new column)**

| Column | Type | Notes |
|---|---|---|
| `is_service_desk_request` | bool, indexed | True for desk requests. Used by the issue search to hide requests from non-agents (FR-034). |

**`service_desk_request`**

| Column | Type | Notes |
|---|---|---|
| `issue_id` | bigint, unique | Primary key of the link to `issue`. |
| `source` | int | 0 = email, 1 = web form. Source for metrics (FR-042). |
| `reporter_email` | varchar | Address from `From` (or the form's email field), lowercased for lookup. |
| `reporter_name` | varchar | Display name from `From` or the form. |
| `reporter_user_id` | bigint, indexed, nullable | Set when the sender is a registered account (FR-004). 0 means the desk bot authored the request. |
| `first_message_id` | varchar | Message-ID of the first inbound message, kept for audit. |
| `first_public_reply_unix` | bigint | Set on the first public reply by an agent. Basis for the median metric (FR-042). |
| `reopened_by_customer_count` | int | Incremented on each customer reopen (FR-042). |
| `created_unix`, `updated_unix` | bigint | Standard. |

Validation: `reporter_email` is required. An empty subject becomes a placeholder title equal to the sender address (edge case). Attachments follow the instance's limits (FR-003).

State transitions: the request's open/closed state is the issue's `is_closed`.

- Open → Closed: an agent closes (web or `/close`). Closing an escalated engineering issue does not close the request; it posts an internal note (FR-017).
- Closed → Open: an agent reopens (web or `/reopen`), or the reporter or a CC participant sends a reply (edge case). A customer reopen increments `reopened_by_customer_count` and notifies agent watchers.
- Automatic processes never close a request (spec edge case).

### Participant

**`service_desk_participant`**

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `issue_id` | bigint, indexed | Request. |
| `email` | varchar | Lowercased. |
| `role` | int | 0 = reporter, 1 = CC. Exactly one reporter per request. |
| `added_by` | int | 0 = intake (`From`, `To`, `Cc`), 1 = threading, 2 = agent. |
| `user_id` | bigint, nullable | Linked account when the address is an activated address of a Gitea account (FR-011, edge case). |
| `created_unix` | bigint | |

Constraints: unique (`issue_id`, `email`) (spec: "Unique per request and address"). The same address in `To` and `Cc` produces one row.

### Portal Sign-in Link

**`service_desk_portal_signin`**

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `email` | varchar | Lowercased address the link was sent to. |
| `token_hash` | varchar, unique | SHA-256 of the link secret. The secret is never stored (spec). |
| `expires_unix` | bigint | Creation time plus the configured lifetime (default 7 days, FR-019, FR-035). |
| `used_unix` | bigint | 0 until used. Set with a conditional update (single use). |
| `created_unix` | bigint | |

Validation: a link is accepted only when `used_unix = 0` and `expires_unix > now`. Otherwise access is refused and the visitor is offered a new link (US5). Expired rows are deleted by a periodic task.

### Escalation Link

**`service_desk_escalation`**

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `request_issue_id` | bigint, indexed | Desk request. |
| `target_repo_id` | bigint, indexed | Repository of the same owner. |
| `target_issue_id` | bigint, unique (indexed) | Issue opened in the target. Used by the notifier to find the request. |
| `escalated_by_user_id` | bigint | Agent who escalated. |
| `created_unix` | bigint | |

Constraint: one escalation per request at a time (spec: one reference shown). Re-escalation to another repository is refused in 1.27 with a clear message (decision: keeps the one-reference display; flagged).

### Desk Bot

A `user.User` row with `Type = UserTypeBot` and `ProhibitLogin = true`, one per owner. Created when a desk is first enabled for that owner. It authors requests from non-account senders (FR-004) and escalated issues (FR-016). It has no separate table.

### Agent Team

An ordinary organization team with write on the ServiceDesk unit. No new table (FR-032).

## Comment

| Change | Notes |
|---|---|
| New `CommentType` value for an internal note | Appended to `models/issues/comment.go`. Stored as an integer, so no migration is needed beyond the one above. Visible to agents only (FR-013). |

## Relationships

- Desk (repo) 1 — N Request (issues with `is_service_desk_request`).
- Request 1 — 1 `service_desk_request` row.
- Request 1 — N Participant.
- Request 1 — 0..1 Escalation (one active escalation, see above).
- Escalation target issue 1 — 1 Escalation, used to route engineer comments back to the request.
- Owner 1 — 1 Desk Bot.

## Indexes summary

- `service_desk_participant`: unique (`issue_id`, `email`); index on `email` for portal listing (FR-020).
- `service_desk_portal_signin`: unique `token_hash`; index on `expires_unix` for cleanup.
- `service_desk_escalation`: unique `target_issue_id`; index `request_issue_id`.
- `service_desk_request`: unique `issue_id`; index `reporter_email` (portal listing joins participants, this index serves reporter-only lookups).
- `issue`: index `is_service_desk_request`.

Portal listing (FR-020) joins `service_desk_participant` by `email` to `issue` and returns requests across all desks. The index on `service_desk_participant.email` keeps this to one index lookup per session.
