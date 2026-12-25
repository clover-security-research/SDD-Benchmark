# Data Model: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

All tables are XORM models registered with `db.RegisterModel`. New tables live in the new package `models/desk`; changes to existing models are listed first. One migration, number 370 in `modelmigration/v29`, creates the tables and adds the column.

## Changes to existing models

### `issue` (`models/issues/issue.go`)

| Field | Type | Notes |
|---|---|---|
| `IsDeskRequest` | `bool`, `INDEX NOT NULL DEFAULT false` | Set once when intake creates the request; never changed afterwards. |

Rules:

- Every list, count and raw query over `issue` excludes rows with `is_desk_request = true` unless the caller asks for requests (`IssuesOptions`, indexer `SearchOptions`).
- `repository.num_issues`, `num_closed_issues`, label counters and milestone counters do not count requests.
- Read and write access to a request is decided by the agent rule, not by the Issues unit (see [Access rules](#access-rules)).

### `comment` (`models/issues/comment.go`)

Two new comment types; no new column.

| Type | Value | Meaning |
|---|---|---|
| `CommentTypeDeskNote` | 39 | Internal note. Written by an agent, or by the desk identity when it mirrors activity of an escalated issue; in that case `RefRepoID`, `RefIssueID` and `RefCommentID` point at the source. Has mail-reply support for agents. |
| `CommentTypeDeskEvent` | 40 | System entry on a request. `Content` is JSON `{"kind": ..., ...}` rendered in the viewer's language. |

Desk event kinds:

| Kind | Fields | Shown as |
|---|---|---|
| `participant_joined` | `email`, `name` | "… joined the conversation by replying" |
| `participant_added` / `participant_removed` | `email` | Agent added or removed a participant (poster is the agent) |
| `recipients_not_added` | `emails[]` | Addresses over the cap, each with an "add" action |
| `files_dropped` | `names[]`, `comment_id` | Attachments refused by type or size |
| `held_message` | `email`, `name`, `body`, `state` (`held`, `accepted`, `discarded`) | Message from a removed participant, with accept and discard actions; its files are attached to this comment until accepted |
| `escalated` | `escalation_id` | "Escalated to …" (poster is the agent) |

On a request, `CommentTypeComment` is by definition a public message. Customer-facing code selects exactly this type.

### `repo_unit` (`models/repo/repo_unit.go`)

New unit type `unit.TypeServiceDesk = 11` with configuration `ServiceDeskConfig` (JSON in `config`).

| Field | Type | Default | Rule |
|---|---|---|---|
| `Enabled` | bool | `true` when created | `false` stops intake by mail and form; existing requests stay available. |
| `AckText` | string | built-in English text | Plain text, at most 2000 characters. Placeholders `%{request_number}`, `%{desk_name}`, `%{portal_url}`. |
| `WebFormEnabled` | bool | `false` | |
| `FetchRemoteImages` | bool | `true` | |
| `AliasAddresses` | []string | empty | Valid addresses, stored in lower case, at most 20. |
| `EscalateAllOwnerRepos` | bool | `false` | Can be set only by an owner of the owning organization, or by the owning user. Reset on transfer. |

The row is created when the desk is first enabled and is kept when the desk is disabled. It is not a default unit and cannot be given anonymous or "everyone" access.

### `user` (system users, `models/user/user_system.go`)

| Constant | ID | Name | Full name |
|---|---|---|---|
| `ServiceDeskUserID` | -6 | `gitea-service-desk` | Service Desk |

No row is stored. The name is added to the reserved user names.

### `webhook.events` (`modules/webhook/events.go`)

Two fields in the stored JSON selection, both `false` when absent: `desk_requests`, `desk_internal_notes`. New event type `desk_request`.

### Audit actions (`models/audit/action.go`)

| Action | Message metadata |
|---|---|
| `repository:desk:enable`, `repository:desk:disable` | — |
| `repository:desk:update` | `setting` (one of `web_form`, `remote_images`, `acknowledgment`, `aliases`, `escalate_all`), `value` where it is not content |
| `repository:desk:target:add`, `repository:desk:target:remove` | `target` |
| `repository:desk:participant:add`, `repository:desk:participant:remove` | `request` (number only) |
| `repository:desk:escalate` | `request`, `target` |

`organization:team:update` gains the metadata key `units` when unit access changed.

## New tables (`models/desk`)

### `desk_address`

Maps the key in a desk address to a repository.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `RepoID` | int64 `UNIQUE` | |
| `AddressKey` | string `UNIQUE` | Lower case; see research R5 for how it is chosen. Never changes. |
| `CreatedUnix` | timestamp | |

### `desk_request`

One row per request.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | Used in portal URLs. |
| `IssueID` | int64 `UNIQUE` | |
| `RepoID` | int64 `INDEX` | |
| `Source` | int | 1 email, 2 web |
| `ReplyToken` | string `UNIQUE` | 26 characters, lower-case base32 of 16 random bytes. |
| `LastPublicBy` | int | 1 customer, 2 agent. Drives "waiting on customer". |
| `LastPublicUnix` | timestamp | |
| `FirstAgentReplyUnix` | timestamp | 0 until the first public reply by an agent. |
| `CustomerReopenCount` | int | |
| `CreatedUnix` | timestamp `INDEX` | |

### `desk_participant`

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `IssueID` | int64 `UNIQUE(issue_email)` | |
| `LowerEmail` | string `UNIQUE(issue_email) INDEX` | The index serves the portal list. |
| `Email` | string | As written by the sender. |
| `Name` | string | Display name from the header or form; may be empty. |
| `Role` | int | 1 reporter, 2 CC. Exactly one reporter per request. |
| `AddedVia` | int | 1 intake, 2 reply to the thread, 3 agent |
| `State` | int | 1 active, 2 removed |
| `CreatedUnix` | timestamp | |

Rules:

- Addresses are validated as single mail addresses; the desk's own addresses, its alias addresses, the instance sender and addresses matching the instance's incoming pattern are never stored.
- At most 10 CC participants are added automatically per request (intake and replies together). Agents can add more.
- A removed participant keeps its row with `State = removed`; automatic adding skips existing rows, so the address is not re-added. An agent can set it back to active.
- The reporter cannot be removed.

State transitions: `(none) → active` by intake, reply or agent; `active → removed` by agent; `removed → active` by agent only.

### `desk_message`

One row per message that came from a participant. Agent replies and notes have no row.

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `RepoID` | int64 `UNIQUE(repo_msg)` | |
| `IssueID` | int64 `INDEX` | |
| `CommentID` | int64 `INDEX` | 0 for the request body. For a held message, the desk event comment. |
| `ParticipantID` | int64 | Author. |
| `Source` | int | 1 email, 2 web form, 3 portal |
| `MessageIDHash` | string(64) `UNIQUE(repo_msg)` | SHA-256 of the mail's `Message-ID`; for form and portal messages a hash of a generated value. Prevents double intake. |
| `MessageID` | text | The mail's `Message-ID`, used for `In-Reply-To` on answers. Empty for form and portal. |
| `CreatedUnix` | timestamp | |

### `desk_escalation_target`

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `RepoID` | int64 `UNIQUE(desk_target)` | The desk repository. |
| `TargetRepoID` | int64 `UNIQUE(desk_target) INDEX` | |
| `AdderID` | int64 | Who allowed it; must administer the target at that time. |
| `CreatedUnix` | timestamp | |

Rules: the target has the same owner as the desk repository, is not the desk repository itself and has the Issues unit enabled. Rows are deleted when either repository is deleted and when the desk repository is transferred. A target that has moved to another owner is ignored at escalation time.

### `desk_escalation`

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `IssueID` | int64 `INDEX` | The request. |
| `TargetRepoID` | int64 | |
| `TargetIssueID` | int64 `UNIQUE` | An issue is the escalation of at most one request. |
| `DoerID` | int64 | The agent. |
| `CreatedUnix` | timestamp | |

The row stays when the target issue is deleted; the request then shows the escalation as no longer available.

### `desk_portal_token`

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `TokenHash` | string(64) `UNIQUE` | SHA-256 of the secret in the link. |
| `LowerEmail` | string `INDEX` | |
| `Purpose` | int | 1 portal sign-in, 2 prove an address of an account |
| `UserID` | int64 | Set for purpose 2. |
| `ExpiresUnix` | timestamp `INDEX` | Creation plus `PORTAL_LINK_LIFETIME`. |
| `UsedUnix` | timestamp | 0 until consumed. |
| `CreatedUnix` | timestamp | |

State transitions: `issued → used` by `UPDATE ... WHERE id = ? AND used_unix = 0 AND expires_unix > now`; one affected row means success. `issued → expired` by time. Expired rows are deleted when new tokens are issued.

### `desk_verified_email`

| Field | Type | Notes |
|---|---|---|
| `ID` | int64 pk | |
| `UserID` | int64 `UNIQUE(user_email)` | |
| `LowerEmail` | string `UNIQUE(user_email) INDEX` | |
| `VerifiedUnix` | timestamp | |

An address is proven for a user when this row exists and `email_address` has an activated row with the same user and address. Rows are deleted with the user.

## Relationships

```text
repository 1 ── 0..1 repo_unit(type=service_desk, config=ServiceDeskConfig)
repository 1 ── 0..1 desk_address
repository 1 ── *    desk_escalation_target ── 1 repository (target)
issue(is_desk_request) 1 ── 1 desk_request
issue(is_desk_request) 1 ── * desk_participant
issue(is_desk_request) 1 ── * desk_message ── 0..1 comment
desk_message * ── 1 desk_participant
issue(is_desk_request) 1 ── * desk_escalation ── 1 issue (target, ordinary issue)
desk_participant.lower_email ··· desk_verified_email.lower_email ── user   (derived link, FR-010)
```

Spec entities map as follows: Desk → `repo_unit` configuration with `desk_address` and `desk_escalation_target`; Request → `issue` with `desk_request`; Participant → `desk_participant`; Message → `comment` (public: type comment, internal: desk note) with `desk_message` for customer authorship; Escalation → `desk_escalation`; Portal sign-in link → `desk_portal_token`; Desk identity → system user -6.

## Access rules

One predicate, used by every layer:

- **Agent of a repository**: `Permission.CanWrite(TypeServiceDesk) || Permission.CanWrite(TypeIssues)`. False for everybody while the feature is switched off for the instance.
- **Read or write a request, its comments, attachments and participants**: agent of its repository.
- **Read or write any other issue**: today's unit rule, unchanged. Holding only the Service Desk unit gives no access.
- **Desk admin**: repository admin.
- **Participant view** (portal session or proven address): request body, `CommentTypeComment` entries and their attachments of requests where the address is an active participant. Nothing else.

## Deletion and lifecycle

- Deleting an issue deletes its `desk_request`, `desk_participant`, `desk_message` and `desk_escalation` rows, also those where it is the target.
- Deleting a repository deletes all desk rows of its issues, its `desk_address` and its target rows in either role.
- Transferring a desk repository deletes its targets and clears `EscalateAllOwnerRepos`; escalations stay.
- Renames change nothing in these tables.
- Deleting a user deletes the user's `desk_verified_email` rows and open tokens.
