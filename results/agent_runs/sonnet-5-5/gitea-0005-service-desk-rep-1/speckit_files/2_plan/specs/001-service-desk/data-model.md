# Data Model: Service Desk

All tables are new (migration 370, new tables only). Emails are stored lowercase. Secrets and tokens are stored only as SHA-256 hashes unless noted.

## ServiceDeskConfig (in `repo_unit.config` of the Service Desk unit)

| Field | Type | Notes |
|---|---|---|
| AutoReplyTemplate | string | Placeholders `{number}`, `{title}`, `{portal_url}`; default text provided |
| WebFormEnabled | bool | default false |
| DownloadImages | bool | default true |

The unit exists iff the desk is enabled. Agent teams are the teams with write on the unit (no separate list).

## service_desk_request

| Field | Type | Notes |
|---|---|---|
| IssueID | int64 PK | the request issue |
| RepoID | int64 INDEX | desk repository |
| Source | enum | `email`, `form` |
| ReporterParticipantID | int64 | |
| Escalated | bool INDEX | for the filter |
| WaitingOnCustomer | bool INDEX | true after an agent public reply, false after a customer message |
| FirstResponseUnix | int64 | set on the first agent public reply |
| CustomerReopens | int | |
| CreatedUnix | timestamp | |

Rule: one row marks the issue as a desk request. Deleting the issue deletes dependents.

## service_desk_participant

| Field | Type | Notes |
|---|---|---|
| ID | PK | |
| RequestID | int64 INDEX | |
| Email | string | lowercase; UNIQUE(RequestID, Email) |
| Name | string | |
| Role | enum | `reporter`, `cc` |
| UserID | int64 INDEX | linked account, 0 if none (set only for verified addresses) |
| ThreadSecretVersion | int | input to the HMAC-derived reply address; bump to rotate |
| Anonymized | bool | |

Validation: at most `MAX_CC_PARTICIPANTS` cc rows; desk addresses never stored. Exactly one reporter per request.

## service_desk_message_ref

| Field | Type | Notes |
|---|---|---|
| MessageIDHash | string UNIQUE | SHA-256 of an outbound `Message-ID` |
| RequestID | int64 INDEX | |
| ParticipantID | int64 | recipient the message was sent for |

Written for every outbound mail. A sender who references a hash is attached to the request (FR-012).

## service_desk_comment

| Field | Type | Notes |
|---|---|---|
| CommentID | int64 PK | |
| RequestID | int64 INDEX | |
| Kind | enum | `public`, `internal`, `system` (system is agent-only, e.g. state mirror lines) |
| ParticipantID | int64 | author participant when the author is external, else 0 |
| EmailMessageIDHash | string | inbound id, used to drop duplicates |

Rule: a comment on a request without a row is treated as internal.

## service_desk_escalation

| Field | Type | Notes |
|---|---|---|
| ID | PK | |
| RequestID | int64 INDEX | |
| TargetIssueID | int64 UNIQUE | issue in the engineering repo |
| TargetRepoID | int64 | |
| Summary | text | agent summary (agent-only) |
| LastState | enum | `open`, `closed` |
| CreatedByID | int64 | agent |

Rule: target repository's owner equals the desk's owner; one request may have several escalations.

## service_desk_portal_link

| Field | Type | Notes |
|---|---|---|
| ID | PK | |
| TokenHash | string UNIQUE | |
| Email | string INDEX | |
| ExpiresUnix | int64 | default now + 7 days |
| Revoked | bool | set on use of "sign out everywhere" and on anonymization |

## service_desk_bot

| Field | Type | Notes |
|---|---|---|
| OwnerID | int64 PK | user or org |
| UserID | int64 UNIQUE | bot account (bot type, `ProhibitLogin`) |

## service_desk_stat

UNIQUE(RepoID, Day): `CreatedEmail`, `CreatedForm`, `Escalations`, `CustomerReopens`, `FirstResponseBuckets` (JSON histogram for the median).

## Relationships

`Repository 1—0..1 Desk (unit)` · `Desk 1—* Request (= Issue)` · `Request 1—* Participant` · `Request 1—* Comment(kind)` · `Request 1—* Escalation —1 Issue (other repo)` · `Owner 1—0..1 Bot` · `Email —* PortalLink`.

## State transitions

- Request: `open ⇄ closed` (agent `/close`, `/reopen`, customer reply reopens and increments `CustomerReopens`; engineering state mirrors as system notes only).
- Escalation: `open → closed → open` mirrored from the target issue.
- Portal link: `issued → used (session) → expired|revoked`.
