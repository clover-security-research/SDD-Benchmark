# Data Model: Access Requests

The feature persists application state in tables owned by `files_sharing`. All timestamps use the server's database-compatible date/time representation and are read/written through the Nextcloud DB abstraction. No request row is stored in the ordinary share table; a share is created or updated only after approval.

## Access Request

One submitted request for access to a local file or folder.

| Field | Type | Rules |
|---|---|---|
| `id` | integer primary key | Server generated. |
| `file_id` | integer | Required; resolve to an existing local file/folder at submission and decision. Indexed. |
| `owner_uid` | string | Owner at submission for context/history; current owner and eligibility are re-resolved before a decision. |
| `requester_type` | enum/string | `local`, `email`, or `federated`. |
| `requester_id` | string | Local user ID, normalized email address, or normalized Federated Cloud ID. Required; omitted from metrics. |
| `requester_name` | string | Required, bounded to the existing display-name limit. |
| `requester_uid` | nullable string | Local user ID for local requesters; null for external requesters. |
| `message` | nullable string | At most 1,000 Unicode characters. |
| `requested_level` | enum/string | `view`, `edit`, or `edit_share`. |
| `state` | enum/string | `pending`, `approved`, `declined`, `withdrawn`, `expired`, or `superseded`. Only `pending` can transition to another state. |
| `decision_level` | nullable enum/string | Required for approval and cannot exceed the requested level. |
| `decision_note` | nullable string | Optional decline note or decision message; shown to the requester. |
| `decider_uid` | nullable string | Local identity of the deciding person, when applicable. |
| `created_at`, `updated_at` | datetime | Required. `updated_at` changes on every state or request-content update. |
| `expires_at` | datetime | Required for pending requests; computed from the configured 1–90 day expiry, default 30. |
| `decided_at` | nullable datetime | Set for approved/declined; unset for other states. |
| `upgrade_share_id` | nullable string | Existing share being upgraded; required only for a local requester who already has an eligible share. |
| `resulting_share_id` | nullable string | Ordinary share ID created or updated on approval. |
| `status_token_hash` | string | Unique hash of the private status/withdraw bearer token; never store the raw token. |
| `status_token_expires_at` | datetime | No later than request expiry plus the configured post-decision status retention. Retention is a feature setting selected during implementation; default plan is 90 days after terminal state. |

**Validation and state rules**

- Only local file and folder nodes outside group folders and external storage are accepted.
- A local requester must be authenticated; email and federated requester forms are accepted only when both the master feature switch and the requester-type setting permit them.
- Email addresses are validated with the existing email validator and normalized case-insensitively for matching. Federated IDs are parsed through the existing Cloud ID manager.
- Pending requests expire when `expires_at <= now`; the expiry job transition is idempotent.
- A replacement submission for the same requester/item supersedes its previous pending request and creates a new request snapshot. The prior status URL reports `superseded`.
- Decisions use a conditional pending-state transition in a transaction. If another decision or withdrawal already committed, the new attempt returns a conflict and creates no share.
- Approved level is one of the three supported levels and must be equal to or lower than the requested level.
- An upgrade request must ask for a level above the requester's current effective share level. Approval updates `upgrade_share_id` in place and records that same ID as `resulting_share_id`.

## Requester-Item Slot

Serializes request replacement and enforces at most one current pending request for the same requester identity and item across concurrent submissions.

| Field | Type | Rules |
|---|---|---|
| `file_id` | integer | Required; composite key component. |
| `requester_key_hash` | string | Hash of requester type plus normalized identity; composite key component. Do not place raw PII in an index key. |
| `current_request_id` | integer | Current request snapshot for the pair. |
| `updated_at` | datetime | Updated in the same transaction as pointer replacement. |

The composite key `(file_id, requester_key_hash)` is unique. A transaction locks or creates this slot before superseding a pending request and assigning the new request ID. The slot is an implementation coordination record, not a user-visible entity.

## Notified Decider

One eligible local decider snapshot for a request. The snapshot supports notifications and the status page; it does not grant permanent decision rights.

| Field | Type | Rules |
|---|---|---|
| `id` | integer primary key | Server generated. |
| `request_id` | integer | Required, indexed, references the request. |
| `user_id` | string | Required local user ID. Unique with `request_id`. |
| `display_name` | string | Snapshot shown on the requester's status page. |
| `source` | enum/string | `owner`, `direct_share`, `group_share`, or `last_modified_out_of_office_fallback`. |
| `notified_at` | nullable datetime | Set when the notice is sent. |
| `action_token_hash` | nullable string | Per-decider email capability hash; no raw token stored. |
| `action_token_expires_at` | nullable datetime | At or before request expiry. |
| `action_token_used_at` | nullable datetime | Set once an email action is consumed. |

At creation, include the owner and eligible direct/group/team share recipients. When the owner has an active out-of-office period, also include the last modifier if distinct. At every action, recompute current eligibility and require that the request remains pending and unexpired. Dismiss outstanding notifications and invalidate unused action tokens after a terminal transition.

## Automatic Approval Rule

One folder-level View rule.

| Field | Type | Rules |
|---|---|---|
| `id` | integer primary key | Server generated. |
| `folder_id` | integer | Required local folder ID; indexed. |
| `rule_type` | enum/string | `group` or `email_domain`. |
| `rule_value` | string | Existing local group ID or normalized exact email domain. |
| `created_by` | string | Local user ID of the creating decider. |
| `created_at`, `updated_at` | datetime | Required. |

The unique key `(folder_id, rule_type, rule_value)` prevents duplicate rules. A rule is valid only while the target folder remains eligible and the feature/admin automatic-rule setting remains enabled. A matching rule grants View only and uses the ordinary share provider. Domain comparison is case-insensitive and exact; `example.org` does not match `badexample.org` or subdomains unless separately configured.

## Share

The existing Nextcloud share entity remains the source of truth for granted access. For approval, create a standard share for a local account, email address, or Federated Cloud ID, or update the existing share for an access upgrade. Store its resulting share ID on the request. Requested permissions are mapped by item kind and capped by the approved level and current instance policy.

## Request Activity and Audit Event

Use the existing Nextcloud Activity and admin audit systems; do not add a duplicate event table for the initial implementation.

Each create/replacement, decision, automatic approval, withdrawal, expiry, and rule change emits an activity/audit event with the event type, request or rule ID, item ID, requester type and identifier, level, decider where applicable, automatic rule/creator where applicable, and resulting share ID where applicable. Keep capability tokens, token hashes, and client IP addresses out of these records. Activity visibility follows existing sharing/activity recipient rules; audit records are admin-visible.

## Aggregate Usage Measures

Expose only opt-in aggregate counters/histograms through the existing OpenMetrics registration. Dimensions are limited to requester type, terminal outcome, and action channel. Record request counts, time to decision, email-decision share, automatic-approval share, and the not-found rate for `/f/` links. Do not use email, user ID, item ID, token, IP, or request ID as a metric label.
