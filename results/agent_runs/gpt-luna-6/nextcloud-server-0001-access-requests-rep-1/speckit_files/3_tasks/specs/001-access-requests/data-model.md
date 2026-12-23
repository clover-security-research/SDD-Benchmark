# Data Model: Access Requests

The feature stores request state separately from ordinary shares. A granted share remains authoritative in the existing share system and is referenced by ID from the request record.

## Access request

**Purpose**: Retain one current request lifecycle for a requester identity and file/folder, including decision and any resulting ordinary share.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/opaque identifier | Primary key; not used as guest authorization. |
| `file_id` | integer | Existing file-cache node ID; must resolve to an eligible file or folder when created and before any mutation. |
| `owner_uid` | string | Owner whose root contains the item; must resolve to an active user. |
| `requester_type` | enum | `user`, `email`, or `federated`. |
| `requester_key` | fixed string | HMAC/normalized identity key used for matching and active-request uniqueness; no raw email or Federated Cloud ID in indexes. |
| `requester_uid` | nullable string | Required for `user`; null for public requesters. |
| `requester_name` | string | Trimmed, non-empty display snapshot; maximum length follows account display-name constraints. |
| `requester_email` | nullable string | Required for `email`; validated and normalized for comparisons, while preserving display form. For `user`, snapshot the account's configured email and require one at submission time. For `federated`, derive the delivery address from the validated Federated Cloud ID. |
| `requester_federated_id` | nullable string | Required for `federated`; normalized by the federation cloud-ID service. |
| `requester_avatar` | nullable string | Optional safe avatar reference/snapshot; never an arbitrary external URL. |
| `message` | nullable string | Maximum 1,000 characters. |
| `requested_permissions` | integer bit mask | Exactly one of View, Edit, or Edit & share presets; validated against server share capabilities. |
| `status` | enum | `pending`, `approved`, `declined`, `withdrawn`, or `expired`. |
| `active_key` | nullable fixed string | Unique key derived from `file_id` and `requester_key` while pending; set to null on a terminal state. Enforces at most one pending request for the identity and item. |
| `requested_at` | timestamp | UTC creation or replacement time. |
| `expires_at` | timestamp | UTC deadline calculated from the current configured expiry when the pending lifecycle starts. |
| `decided_at` | nullable timestamp | UTC time of first winning decision. |
| `decider_uid` | nullable string | Current human decider, or null for automatic rule decision. |
| `rule_id` | nullable integer | Automatic rule that granted access, if applicable. |
| `rule_creator_uid` | nullable string | Snapshot of the rule creator for attribution if the rule is later removed. |
| `decision_note` | nullable string | Optional decline note; bounded and escaped at output. |
| `granted_permissions` | nullable integer bit mask | Actual approved permission preset; may be lower than requested. |
| `share_id` | nullable string | Ordinary share identifier returned by `IShare`; null until a successful approval. |
| `created_at` / `updated_at` | timestamp | UTC persistence metadata. |

**Relationships**: One request has many notified decider snapshots and capability tokens. One request may reference one ordinary share. A request can reference one automatic rule. Rule deletion does not cascade into historical request attribution.

**Validation and state rules**:

- Creation is allowed only for a live, non-trash file/folder on supported local storage and while the relevant category/master settings are enabled.
- Edit and Edit & share are distinct presets mapped to ordinary Nextcloud permission masks. For files, Edit includes read and update; folders follow the corresponding existing permission semantics.
- Creation or replacement never creates a share.
- A new submission for the same identity/item updates the existing pending request, refreshes its deadline and identity/message/level fields, revokes capabilities, and re-notifies current deciders. It does not create a second pending row.
- Decision is valid only from `pending`, before `expires_at`, and after rechecking the decider's current direct/group Share permission or ownership. A last modifier included because the owner is out of office is a request-scoped delegated decider only while the owner remains out of office and the user remains the item's last modifier. This delegated eligibility is checked before calling the ordinary share manager and does not create a general Share permission.
- Approval validates the ordinary share operation first. On success, update/create the ordinary share and atomically set the request terminal state, actual permission mask, and resulting share reference. If share policy rejects the operation, leave the request pending and return a failure outcome.
- Only one conditional transition from `pending` can succeed. After the winner commits, stale actions return an already-decided result and notifications are dismissed.
- `withdrawn`, `declined`, `approved`, and `expired` clear `active_key`. An already terminal request cannot transition again.

## Notified decider snapshot

**Purpose**: Record which deciders were notified at request creation/replacement, for status rendering and notification dismissal.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `request_id` | integer | Foreign key to request. |
| `decider_uid` | string | Local Nextcloud user ID. |
| `reason` | enum | `owner`, `share_permission`, or `last_modified_out_of_office`. |
| `notified_at` | timestamp | UTC dispatch time. |
| `notification_id` | nullable string | Notification object identifier when the API provides one. |

Unique `(request_id, decider_uid)` prevents duplicate notification records. This table is an informational snapshot only; it does not authorize later decisions.

## Capability token

**Purpose**: Grant narrow access to public request/status/withdraw/decision flows without sign-in.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `request_id` | nullable integer | Required for requester/decider purposes; null for item-target capability. |
| `file_id` | nullable integer | Required for item-target capability; null otherwise. |
| `purpose` | enum | `item_target`, `requester_status`, or `decider_action`. |
| `decider_uid` | nullable string | Required for a decider action and must match current eligibility when posted. |
| `secret_hash` | fixed string | Hash of a cryptographically random secret; raw bearer secret is never persisted. |
| `created_at` / `expires_at` | timestamp | UTC issuance and expiry. |
| `used_at` / `revoked_at` | nullable timestamp | One-time decision consumption or explicit revocation. Requester status/withdraw capability is reusable until revocation/expiry; withdrawal is POST-only. |

Capabilities are unguessable, purpose-bound, expire, and are revoked when a pending request is replaced or reaches a terminal state. A status capability cannot decide a request; an item-target capability cannot submit a decision. Email link GET renders a confirmation form only. The decision POST atomically consumes the matching decider capability.

## Folder automatic approval rule

**Purpose**: Configure an automatic View-only approval matcher for a folder and its descendants.

| Field | Type | Rules |
|---|---|---|
| `id` | integer | Primary key. |
| `folder_file_id` | integer | Must resolve to an eligible local folder. |
| `owner_uid` | string | Folder owner. |
| `rule_type` | enum | `group` or `email_domain`. |
| `matcher` | string | Existing group ID or normalized lower-case email domain; validated by type. |
| `created_by` | string | Eligible folder decider at creation time. |
| `created_at` | timestamp | UTC. |

Unique `(folder_file_id, rule_type, matcher)` prevents duplicate active rules. Any current decider may list or remove rules. Removal deletes the active matcher but emits Activity/audit with its creator snapshot. Group membership and rule ancestry are evaluated at submission time. An ancestor rule is considered only when the target node and ancestor are on eligible storage.

## Public submission quota

**Purpose**: Enforce the 20-submission-per-IP-per-UTC-hour quota without storing raw IP addresses.

| Field | Type | Rules |
|---|---|---|
| `ip_hour_key` | fixed string | Primary key; HMAC of the normalized remote IP and UTC-hour bucket. |
| `submission_count` | integer | Atomic count; requests after 20 are rejected. |
| `hour_start` | timestamp | UTC bucket start; used for retry timing and cleanup. |

Use a multi-node-safe atomic increment. Do not use process-local counters or untrusted forwarding headers. Delete expired buckets after the hour window.

## State transitions

```text
pending ── approve + share succeeds ──> approved
pending ── decline ──────────────────> declined
pending ── requester withdraws ──────> withdrawn
pending ── expiry job ───────────────> expired
```

Replacement updates the existing pending row and resets its deadline and capabilities; it is not a terminal state. A failed share-policy check leaves the request pending. Every transition and rule add/remove emits Activity and audit data with the relevant actor, item, outcome/permission, and resulting share where applicable; no secret token is included.
