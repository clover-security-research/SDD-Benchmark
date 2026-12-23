# Data Model: API Tokens and Connected Apps

This model is an implementation proposal for the current feature spec. Use additive Django migrations and follow the repository's safe migration guidance in `docs/subsystems/schema-migrations.md`.

## API token

One credential owned by a human user or bot. The token owner's existing Zulip permissions remain authoritative; this record only narrows them.

| Field | Type / constraint | Meaning |
| --- | --- | --- |
| `id` | primary key | Internal credential identifier. |
| `realm` | FK, indexed | Organization containing the credential. |
| `owner` | FK to `UserProfile`, indexed | User identity for API actions and access checks. |
| `name` | string, max 60 | User-visible token or app name. |
| `secret_digest` | unique indexed digest | Verifier for the current API secret; never store its plaintext. |
| `credential_type` | enum | Personal token, bot token, or connected-app credential. |
| `scopes` | JSON list of catalog identifiers | Granted permissions from FR-003. Validate against the canonical catalog. |
| `allowed_streams` | many-to-many to `Stream` | Optional channel restriction; an empty relation means no token-specific channel restriction, not access beyond the owner's existing access. |
| `created_by` | nullable FK to `UserProfile` | Actor who created or approved the credential. |
| `created_at`, `last_used_at` | indexed timestamps | Creation and last successful use. |
| `expires_at` | timestamp, indexed | Absolute expiry, bounded by organization policy. Personal token creation always sets an expiry. |
| `revoked_at` | nullable timestamp, indexed | Immediate revocation marker. |
| `previous_secret_digest` | nullable digest | Prior automatic-rotation secret during overlap. |
| `previous_secret_valid_until` | nullable timestamp | End of the 24-hour automatic rotation overlap. |
| `rotation_interval_days` | nullable integer, 1–90 | Automatic rotation schedule. |
| `rotation_destination` | nullable HTTPS URL | User-configured callback destination. |
| `encrypted_rotation_signing_secret` | nullable encrypted text | Secret used to sign callbacks; only revealed when enabled. |
| `encrypted_pending_secret` | nullable encrypted text | Candidate replacement retained only while delivery retries are pending. |

**Validation and lifecycle**:

- Personal credentials: at most 50 active credentials per user. Bot credentials: at most 10 per bot. Enforce limits under a transaction/lock so concurrent creations cannot exceed the limit.
- Names are at most 60 characters; at least one valid catalog permission is required.
- Selected channels must be active and accessible to the token owner at creation/approval. Every use also checks current owner membership and permissions.
- `expires_at` must conform to the selected duration/date and organization maximum. Expired/revoked credentials fail in the shared auth resolver, independent of cleanup jobs.
- Password change and owner deactivation revoke all owned tokens. Full-access-key regeneration does not touch these records.
- Manual rotation replaces the digest and invalidates the old secret immediately. Automatic rotation retains the previous digest for at most 24 hours only after successful delivery. Revocation and expiry invalidate current, previous, and pending candidates.
- Digest lookup is indexed; token secret plaintext is returned only at creation, manual rotation, or app claim. The callback signing secret and pending delivery value require encryption because they must be recovered for signing/retry.

## Connected app

An approved app installation that can be listed for both the requester and credential owner.

| Field | Type / constraint | Meaning |
| --- | --- | --- |
| `id` | primary key | Internal connection identifier. |
| `realm` | FK, indexed | Organization boundary. |
| `name` | string, max 60 | App display name, editable by requester and token owner. |
| `requester` | FK to `UserProfile`, indexed | Person who initiated the connection. |
| `token` | one-to-one FK to API token | Credential and approved access for this connection. Its owner may be the requester or an approver. |
| `approver` | nullable FK to `UserProfile` | Approver when elevated access was required. |
| `connected_at` | timestamp | Time of approval/connection. |
| `disconnected_at` | nullable timestamp | Disconnect immediately revokes the token and removes the connection from active lists. |

Connected-app rows are visible to requester, token owner, and authorized organization administrators. Deleting a disconnected connection cascades to its app activity as required by FR-026.

## Connection request

The stateful request initiated by an app and reviewed by a signed-in Zulip user or approver. For an access upgrade, link the request to its existing `ConnectedApp` and preserve that connection's token secret.

| Field | Type / constraint | Meaning |
| --- | --- | --- |
| `id` | primary key / opaque public identifier | Request reference used by the approval URL and claim API. |
| `realm` | FK, indexed | Organization selected by the app's organization-specific endpoint. |
| `connected_app` | nullable FK | Null for a new connection; set for an access-upgrade request. |
| `requester` | nullable FK to `UserProfile` | Set when the request is opened by a user. |
| `app_name` | string, max 60 | Name supplied by the app. |
| `requested_scopes` | JSON list | Full requested access set, never silently reduced. |
| `requested_streams` | many-to-many to `Stream` | Requested channel IDs. |
| `requested_expires_at` | nullable timestamp | Requested expiry, capped by organization policy at approval. |
| `requested_rotation_interval_days` | nullable integer | Optional automatic rotation setting. |
| `requested_rotation_destination` | nullable HTTPS URL | Optional signed delivery destination. |
| `claim_secret_digest` | unique indexed digest | Private app capability for updates/status/claim. |
| `request_version` | positive integer | Incremented on each update; approver must approve this version. |
| `approval_state` | enum | Awaiting user, awaiting approver, approved, declined, expired. |
| `claim_state` | enum | Not claimed, claimed. Kept separate from approval state. |
| `created_at`, `expires_at`, `claimed_at` | indexed timestamps | Request lifetime is 24 hours; claim time is recorded once. |
| `reviewed_version` | nullable positive integer | Version an approver approved or declined. |

Updates and approval are serialized by a row lock. Approval requires `reviewed_version == request_version`; a stale review returns a conflict and no credential is issued. Repeat claims return status but never reveal the issued secret again.

## Token activity

An append-oriented per-credential record of lifecycle and sampled use events.

| Field | Type / constraint | Meaning |
| --- | --- | --- |
| `id` | primary key | Activity entry. |
| `realm` | FK, indexed | Organization boundary and admin query key. |
| `token` | nullable FK | Credential affected; nullable for pre-issuance request actions. |
| `connected_app` | nullable FK | Connection context; cascade with connection deletion. |
| `connection_request` | nullable FK | Request context for activity before a connected-app row exists. |
| `actor` | nullable FK to `UserProfile` | User who created, requested, approved, claimed, changed, rotated, or revoked. |
| `action` | enum | Lifecycle event or sampled API action. |
| `occurred_at` | indexed timestamp | Event time; prune after 90 days. |
| `ip_address` | nullable IP field | Source IP required by FR-025; access is limited to authorized audit views. |
| `details` | JSON object | Safe metadata such as action class, request version, status, and delivery result. Must exclude all secrets and authorization headers. |

For API use, enforce a uniqueness/deduplication key for one sampled entry per credential, action, and hour. Keep lifecycle actions unsampled. Prune old entries with durable cleanup work.

## Rotation delivery

Persisted callback attempt state for automatic rotations and explicit test deliveries.

| Field | Type / constraint | Meaning |
| --- | --- | --- |
| `id` | primary key | Delivery attempt sequence. |
| `token` | FK, indexed | Credential being rotated. |
| `delivery_type` | enum | Test or automatic rotation. |
| `candidate_digest` | nullable digest | Verifier for replacement candidate; activated only on successful callback delivery. |
| `attempt_count` | integer, 0–5 | Bounded retries. |
| `next_attempt_at` | indexed timestamp | Durable due-work schedule. |
| `state` | enum | Pending, delivered, failed, cancelled. |
| `last_status_code` | nullable integer | HTTP result for admin/owner display. |
| `last_response_body` | nullable bounded text | Truncated response for the explicit test-delivery result; redact credentials and cap size. |
| `created_at`, `completed_at` | timestamps | Delivery lifecycle. |

Use the encrypted pending secret on the token or a dedicated encrypted field on the delivery row so every retry sends the same candidate. Each worker execution rechecks token revocation, expiry, rotation settings, and request state. A 2xx response completes delivery; redirects and non-2xx responses fail the attempt. After five attempts over two hours, retain the old credential if still valid and notify the owner.

## Organization token policy

Add Realm policy fields using existing group-setting conventions:

- Token-creation group, defaulting to members.
- Connected-app approval group, defaulting to administrators.
- Maximum token lifetime, one of 30, 90, 180, 365 days, or no maximum.

Register the group values through `Realm.REALM_PERMISSION_GROUP_SETTINGS`, update them through realm-setting actions, and record changes in `RealmAuditLog`. Keep the server-wide default-on feature switch in operator configuration rather than the Realm model. Guests remain ineligible regardless of group membership.
