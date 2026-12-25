# Data Model: Service Desk

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Research**: [research.md](research.md)

Names follow the spec's Key Entities. Table and column names are proposals for the migration in `modelmigration/v1_27/v343.go`. Types follow Gitea's XORM conventions (`int64` IDs, `timeutil.TimeStamp` for times).

## Existing models reused

| Model | Use |
|---|---|
| `Issue` (`models/issues`) | A request and an escalated issue are ordinary issues. No new columns. |
| `Comment` (`models/issues`) | Public comments use existing types. Internal notes use the new type `CommentTypeDeskInternalNote` (no schema change; `CommentType` is an integer). |
| `RepoUnit` (`models/repo`) | Service Desk unit row holds desk settings in its config (research R7). |
| `TeamUnit` (`models/organization`) | Agent grants: a team holds a `TypeServiceDesk` row. |
| `User`, user emails | Reporter attribution by primary and activated secondary address (research R4). |
| `Attachment` (`models/repo`) | Attachments on requests and images stored from email (research R12). |
| `audit.Event` (`models/audit`) | Desk configuration changes (research R16). |

## New tables

### `desk_request`

One row per request. Created in the same transaction as the request issue and its first comment.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `issue_id` | bigint, unique | The request issue. |
| `repo_id` | bigint, index | Desk repository; denormalized for queue queries. |
| `source` | smallint | `email` or `web_form` (enum). |
| `reporter_email` | varchar, index | Lowercased sender address. |
| `poster_user_id` | bigint, index, zero when none | Account the request is attributed to (research R4). |
| `waiting_on_customer` | bool | Set on public agent reply; cleared on customer comment. |
| `first_response_unix` | timestamp, nullable | First public agent reply; source of the median first-response counter. |
| `customer_reopens` | int | Incremented when a customer comment reopens a closed request (edge case). |
| `created_unix` | timestamp, index | |
| `updated_unix` | timestamp | |

### `desk_participant`

Reporter and CC participants.

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `request_id` | bigint, index | `desk_request.id`. |
| `email` | varchar | Lowercased. |
| `user_id` | bigint, zero when none | Account when the address matches one. |
| `role` | smallint | `reporter` or `cc`. |
| `added_by` | smallint | `intake`, `thread` or `agent` (spec Key Entities). |
| `created_unix` | timestamp | |

Unique on `(request_id, email)`. Exactly one `reporter` per request.

### `desk_message`

Every Message-ID Gitea sends or receives for a request. Used for duplicate deliveries and for threading (research R3).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `message_id` | varchar, unique | RFC 5322 Message-ID including angle brackets, as received or generated. |
| `request_id` | bigint, index | |
| `comment_id` | bigint, nullable | Comment created from the message, when there is one. |
| `direction` | smallint | `inbound` or `outbound`. |
| `created_unix` | timestamp | |

### `desk_escalation`

Link between a request and an engineering issue (research R5, R17).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `request_id` | bigint, index | `desk_request.id`. |
| `target_repo_id` | bigint, index | Repository the issue was opened in. |
| `target_issue_id` | bigint, index | Escalated issue; kept even after deletion so the request can show "unavailable". |
| `created_by_user_id` | bigint | Agent who escalated. |
| `created_unix` | timestamp | |

### `desk_portal_link`

Single-use sign-in link (research R13).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `email` | varchar, index | Lowercased. |
| `token_hash` | varchar, unique | SHA-256 of the random token; the token itself is only in the email. |
| `expires_unix` | timestamp, index | Created time + portal link lifetime (7 days by default). |
| `used_unix` | timestamp, nullable | Set on first successful open. |
| `created_unix` | timestamp | |

### `desk_portal_session`

Portal session after a link is opened (research R13).

| Column | Type | Notes |
|---|---|---|
| `id` | bigint pk | |
| `email` | varchar, index | |
| `token_hash` | varchar, unique | SHA-256 of the session cookie value. |
| `expires_unix` | timestamp, index | 7 days after creation. |
| `created_unix` | timestamp | Deleted when the visitor ends the session. |

## Configuration (no table)

Desk settings are the config of the Service Desk `RepoUnit`:

| Field | Type | Default |
|---|---|---|
| `Enabled` | bool | `false` |
| `AutoReplyTemplate` | string | Default text from the spec requirements, with the request number and portal link. Empty falls back to the default. |
| `WebFormEnabled` | bool | `false` |
| `DownloadImages` | bool | `true` |

Instance settings (`modules/setting`, not per desk):

| Setting | Default | Source |
|---|---|---|
| Portal link lifetime | 7 days | Spec FR-022, FR-032 |
| Maximum images per message | 20 | Spec assumptions |
| Maximum image size | 5 MB | Spec assumptions |
| Image download timeout | 10 seconds | Spec assumptions (fixed, not configurable in 1.27) |

## Enumerations

- **Request source**: `email`, `web_form`.
- **Participant role**: `reporter`, `cc`.
- **Participant added by**: `intake`, `thread`, `agent`.
- **Message direction**: `inbound`, `outbound`.
- **Comment type** (new): `CommentTypeDeskInternalNote`. Visible to desk agents only.
- **Audit actions**: see `contracts/audit-events.md`.

## Relationships

- `desk_request.issue_id` → `issue.id` (one to one).
- `desk_request.repo_id` → `repository.id` (many to one). The repository must have an enabled Service Desk unit to accept intake.
- `desk_participant.request_id`, `desk_message.request_id`, `desk_escalation.request_id` → `desk_request.id` (many to one).
- `desk_escalation.target_issue_id` → `issue.id` (many to one; may be dangling after deletion).
- `desk_portal_session.email` and `desk_portal_link.email` → address matching participants, not to a user row.

## Validation rules

From the spec's requirements:

- Reporter email must be a syntactically valid address after lowercasing. An invalid sender drops the message and is logged at debug level (FR-034).
- Subject becomes the request title. A missing subject uses a fixed fallback title; the spec does not define one, so this plan uses the first line of the body truncated to 255 characters.
- Attachments: same size and type limits as the web interface (`setting.Attachment`), FR-002.
- Images: at most the instance image count and size (FR-004, spec assumptions); failures become text attachments.
- Quick actions only from desk agents (FR-016).
- Title edits only by agents (spec open question 1).
- Public reply requires desk agent access; the check is repeated at submit time so an access removal mid-reply refuses the action (spec edge case).
- Escalation target: same owner as the desk, must be an organization-owned desk (FR-021), target must exist.

## State transitions

**Request** (issue state plus `desk_request` flags):

```text
new (email or web form)
  → open, waiting_on_customer = false
open
  ├─ agent public reply         → waiting_on_customer = true
  ├─ customer comment           → waiting_on_customer = false
  ├─ agent /close               → closed (customer is emailed)
  └─ agent escalates            → escalation row, internal note on request

closed
  ├─ customer comment           → open, customer_reopens += 1, waiting_on_customer = false
  └─ agent /reopen              → open (customer is emailed)
```

**Escalation** (`desk_escalation` plus target issue state):

```text
opened in target repository
  ├─ target comment             → internal note on request (copied, not echoed back)
  ├─ target closed              → internal note on request
  ├─ target reopened            → internal note on request
  └─ target or repository deleted → shown as unavailable; history kept
```

**Portal link**: `issued → used` (single use) or `issued → expired` (7 days). Both states reject the link with the same "request a new link" response.

**Desk**: `disabled ↔ enabled` (intake stops or resumes; requests remain).
