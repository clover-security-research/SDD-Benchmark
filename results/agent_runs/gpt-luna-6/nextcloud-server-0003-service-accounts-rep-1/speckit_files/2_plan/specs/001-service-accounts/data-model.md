# Service Accounts Data Model

This model describes logical records. Physical names should follow core migration naming and DBAL conventions, including platform-safe string lengths, indexes, and foreign-key practices. Existing user, group, share, file, and auth-token records remain the source of truth for their respective data.

## Service Account

Represents the service classification and feature-specific policy for an existing local Nextcloud user UID.

| Field | Type | Rules |
|---|---|---|
| `uid` | string | Primary key; references the existing user UID; immutable after creation. |
| `description` | string | Optional; searchable from service-account and share-recipient search. |
| `enabled` | boolean | Defaults to true; false rejects all credentials and device operations. |
| `created_at` | timestamp | Server-generated UTC time. |
| `created_by` | string | UID of administrator/delegated administrator who created or converted it. |
| `converted_from_personal` | boolean | True for conversion; preserves conversion reporting. |
| `scan_enabled` | boolean | Defaults to false; can only be enabled while the instance feature policy allows it. |
| `scan_recipient_mode` | enum | `all` or `groups`; only meaningful while scan is enabled. |

The account's UID and display name remain in the existing user system. Existing group memberships, shares, files, and app-password token rows are not migrated. Disabling also updates the ordinary account enabled state where supported, while the service-account enabled flag remains authoritative for credential validation.

## Instance Service-Account Policy

Stored in the normal instance app-configuration store rather than duplicated on each account.

| Setting | Type | Default and validation |
|---|---|---|
| `enabled` | boolean | `true` on fresh install and upgrade. If false, account creation, pairing, delivery, and scan operations are unavailable. |
| `maximum_credential_lifetime_days` | integer | Default 90; inclusive range 7–365. Applies to new/renewed credentials; existing expiry timestamps remain unchanged. |
| `manager_eligibility` | enum/config | All users, or members of selected groups. At least one individually assigned eligible user is required per account. |
| `delivery_enabled` | boolean | Instance-wide availability switch; defaults according to the feature requirement (enabled unless administrators disable it). |
| `scan_enabled` | boolean | Instance-wide availability switch; disabling blocks account scan settings and all scan operations. |

## Manager Assignment

Connects a service account to an accountable user and optional manager groups.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/UUID | Primary key. |
| `service_account_uid` | string | References `Service Account.uid`; indexed. |
| `assignment_type` | enum | `user` or `group`. |
| `assignment_id` | string | User UID or group ID, according to type. |
| `assigned_by` | string | Actor UID. |
| `assigned_at` | timestamp | Server-generated UTC time. |

**Constraints and behavior**:

- Unique `(service_account_uid, assignment_type, assignment_id)`.
- A user assignment must resolve to an eligible ordinary user. A group assignment grants management to current eligible members of that group.
- Before create/update/delete, verify that at least one individually assigned user will remain. A group assignment alone never satisfies owner accountability.
- Manager authorization is checked in the service layer for each operation and is limited to assigned accounts. Deleting a manager user removes their assignments; accounts left without an individual manager trigger notification to administrators and delegated service-account administrators.

## Service Credential Metadata

Extends an existing auth token; does not store the active cleartext secret.

| Field | Type | Rules |
|---|---|---|
| `token_id` | integer/string | Primary key and reference to the auth-token provider record. |
| `service_account_uid` | string | References service-account UID; indexed. |
| `credential_kind` | enum | `managed`, `paired`, or `legacy_app_password`. |
| `name` | string | Human-readable credential name; token provider name is canonical where available. |
| `created_by` | string | Manager/admin UID; null/unknown for migrated legacy tokens. |
| `device_name` | string | Optional; required for paired credentials. |
| `last_ip` | string | Most recently observed remote IP; update only on successful auth; excluded from public integration payloads. |
| `lifecycle_state` | enum | `active`, `pending_delivery`, `revoked`, or `failed`; expiry is read from auth-token storage. |
| `replaces_token_id` | integer/string | Optional prior token during delivery rotation. |
| `created_at` | timestamp | UTC creation time. |
| `updated_at` | timestamp | UTC last metadata update. |

The auth-token provider remains authoritative for secret verification, token expiry, API scopes, last activity, and actual token revocation. Credential list responses join metadata and token details to expose name, scope, creator, created/expiry time, last use, last IP, and device label. A credential secret is returned only in the successful create/pair response or delivery payload.

## Pairing Code

One active code at a time per service account. Store a keyed digest of the six-digit value, never the plaintext code.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/UUID | Primary key. |
| `service_account_uid` | string | References service account; unique for the current active code. |
| `code_digest` | string | HMAC/digest using server secret and account context; never returned by reads. |
| `created_by` | string | Manager/admin UID. |
| `created_at` | timestamp | UTC. |
| `expires_at` | timestamp | Exactly seven days after creation. |
| `device_limit` | integer | 1–50 inclusive; default 1. |
| `devices_claimed` | integer | Starts at 0; atomically increments only for successful pairing. |
| `failed_attempts` | integer | Starts at 0; invalidated at five. |
| `state` | enum | `active`, `exhausted`, `expired`, `invalidated`, or `replaced`. |

Pairing attempts must throttle by remote address and account, use generic external failure responses, and update attempts/capacity transactionally. Successful pairing creates one `paired` service credential with default service-account scope, the requested device name, and the instance maximum lifetime.

## Delivery Destination

At most one destination per service account when instance delivery is enabled.

| Field | Type | Rules |
|---|---|---|
| `service_account_uid` | string | Primary key and service-account reference. |
| `url` | string | Validated destination under instance outbound HTTP policy; protect credentials embedded in URL and never log raw secret-bearing URLs. |
| `configured_by` | string | Manager/admin UID or the service account UID for a self-integration update. |
| `configured_at` | timestamp | UTC. |
| `updated_at` | timestamp | UTC. |

Delivery history is a separate append-only attempt record:

| Field | Type | Rules |
|---|---|---|
| `id` | integer/UUID | Primary key. |
| `service_account_uid` | string | Indexed with attempt time. |
| `token_id` | integer/string | Credential being delivered; nullable for test delivery. |
| `attempt_type` | enum | `test` or `rotation`. |
| `destination_snapshot` | string | Sanitized URL snapshot used for this attempt. |
| `attempted_at` | timestamp | UTC. |
| `http_status` | integer/null | Status code if received. Any 2xx is success. |
| `duration_ms` | integer | Non-negative elapsed time. |
| `response_excerpt` | string | Maximum first 4 KiB after redacting any known credential secret and sensitive destination data. |
| `result` | enum | `success`, `retryable_failure`, or `permanent_failure`. |

Test delivery sends a test marker and account identifier without a real credential secret. The history view is manager/admin-only or restricted to the service account's own integration. It never exposes pending secret material.

## Pending Rotation

Durable state for an automatic handoff where the old credential remains usable until delivery succeeds.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/UUID | Primary key. |
| `service_account_uid` | string | Indexed service-account reference. |
| `old_token_id` | integer/string | Current credential to replace. |
| `new_token_id` | integer/string | Pending replacement credential; auth rejected while pending. |
| `encrypted_secret` | binary/text | Replacement secret encrypted with server-managed key; erased after terminal state. |
| `started_at` | timestamp | UTC; new credential lifetime begins at this time. |
| `retry_at` | timestamp | Next durable retry schedule. |
| `deadline_at` | timestamp | 24 hours after rotation begins. |
| `attempt_count` | integer | Non-negative. |
| `state` | enum | `pending`, `delivered`, `failed`, or `cancelled`. |

On a successful 2xx response, activate the new credential and revoke the old one transactionally. After the retry deadline, revoke the pending credential, erase its encrypted secret, record terminal failure, and keep the old credential active. Delivery attempts reference this rotation row.

## Scan Recipient Settings

Per-person settings stored in that person's account preferences/property storage.

| Field | Type | Rules |
|---|---|---|
| `badge_number` | string/null | Optional private identifier, editable by the person and administrators; profile visibility is private by default. Enforce uniqueness only if the account-property contract requires it; otherwise reject ambiguous lookup results. |
| `scans_folder_node_id` | integer/null | Optional folder node within the person's own user folder. Reject a folder outside that user's own files. |
| `updated_at` | timestamp | UTC. |

If no folder is selected, the first eligible delivery creates or reuses `/Scans` in the recipient's user folder. A filename collision must use a non-overwriting unique name.

## Scan Delivery Index

Stores provenance for recent-file listing and print-again authorization. File bytes remain in the recipient's normal file storage.

| Field | Type | Rules |
|---|---|---|
| `id` | integer/UUID | Primary key. |
| `node_id` | integer | File node ID; unique per delivered scan. |
| `recipient_uid` | string | File owner/recipient; indexed with creation time. |
| `service_account_uid` | string | Originating service account. |
| `credential_token_id` | integer/string | Device credential used for upload. |
| `device_name` | string | Snapshot for device attribution. |
| `created_at` | timestamp | UTC scan delivery time. |
| `last_retrieved_at` | timestamp/null | Last successful print-again retrieval. |

Before upload, list, preview, or retrieval, verify instance scan policy, service-account enabled state, token validity, and recipient eligibility. Listing returns no more than five most recent records for that recipient and service account. Missing/deleted files are removed from results and can be cleaned up by a job/listener.

## Relationships and State Summary

```text
User UID ── 0..1 ServiceAccount
ServiceAccount ── 1..* ManagerAssignment (including >=1 direct user assignment)
ServiceAccount ── 0..* ServiceCredentialMetadata ── 1 AuthToken
ServiceAccount ── 0..1 active PairingCode
ServiceAccount ── 0..1 DeliveryDestination ── 0..* DeliveryAttempt
ServiceCredential ── 0..* PendingRotation
ServiceAccount ── 0..* ScanDelivery ── 1 Recipient User + 1 File Node
Recipient User ── 0..1 ScanRecipientSettings
```

State transitions are constrained in core service methods: account `enabled → disabled → enabled`; credential `active → pending_delivery → active/revoked` for rotation or `active → revoked`; pairing code `active → exhausted/expired/invalidated/replaced`; rotation `pending → delivered/failed/cancelled`.
