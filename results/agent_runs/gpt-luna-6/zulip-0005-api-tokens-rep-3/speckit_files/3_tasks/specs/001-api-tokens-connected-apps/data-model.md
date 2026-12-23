# Data Model: API Tokens & Connected Apps

This is the proposed relational design for the requirements in [spec.md](spec.md). Exact Django field types and migration details are implementation work. Secrets and callback signing material are never stored as plaintext.

## ApiToken

Represents a personal scoped token or a credential belonging to a connected app.

| Field | Purpose / validation |
|---|---|
| `id` | Internal primary key. |
| `public_id` | Random public lookup identifier; unique and not an authentication secret. |
| `realm` | Organization that owns the credential; must match the owner's organization. |
| `owner` | `UserProfile` whose current permissions bound effective access. May be a human or bot. |
| `kind` | Personal token or connected-app credential; app credentials have a corresponding `ConnectedApp` through the reverse side of its optional one-to-one token relation. |
| `name` | Required, trimmed, maximum 60 characters. |
| `secret_digest` | Unique indexed digest of the current high-entropy secret. |
| `previous_secret_digest` | Optional digest accepted only during a rotation overlap. |
| `previous_secret_valid_until` | UTC instant exactly 24 hours after rotation. Null unless previous digest exists. |
| `scopes` | Non-empty set of documented scope identifiers; validated against the server's scope registry. |
| `allowed_channels` | Optional set of channels. Null means no token-level channel restriction; otherwise every channel must be active and accessible to the owner when selected. |
| `created_by` | Actor who created or approved the token. |
| `created_at`, `updated_at` | Lifecycle timestamps. |
| `expires_at` | Required UTC instant; bounded by Realm policy. |
| `revoked_at`, `revoked_by` | Revocation state and actor; revoked credentials are rejected immediately. |
| `last_used_at` | Optional operational timestamp, updated with bounded write frequency. |
| `rotation_interval_days`, `next_rotation_at` | Optional automatic rotation configuration; interval is 1–90 days. |
| `rotation_destination` | Optional validated HTTPS URL. |
| `rotation_signing_secret_ciphertext` | Optional encrypted callback signing secret; encryption key is configured at server level. |

**Invariants**: Active-token counts are limited to 50 per human and 10 per bot. Expiration, owner active status, organization state, and revocation are checked at authentication time. If an owner loses a permission or channel membership, the token's effective access shrinks on the next use. A previous secret cannot remain after its overlap deadline.

## ConnectedApp

Represents an approved app connection and is visible to its requester, credential owner, and authorized organization administrators.

| Field | Purpose / validation |
|---|---|
| `id` | Internal primary key. |
| `realm` | Organization in which the app is connected. |
| `name` | App display name from the reviewed request; trimmed and bounded. |
| `requester` | User who submitted the request for approval. |
| `token_owner` | User whose permissions bound the app credential; may differ from requester. |
| `approver` | User who approved the request; required for both self-approval and elevated approval. For self-approval, this equals `requester`. |
| `approved_at` | Approval time. |
| `token` | Optional one-to-one `ApiToken` credential. Created and attached when the app claims the approved connection. |
| `status` | Awaiting claim, active, or disconnected. Disconnected rows are removed from active views immediately and deleted according to the disconnect policy. |
| `created_at`, `disconnected_at`, `disconnected_by` | Lifecycle timestamps and actor. |

**Invariants**: The approver must be eligible for the organization policy and have the permissions needed for all approved grants. A self-approved connection has requester, approver, and token owner equal. Disconnecting revokes the token in the same transaction.

## ConnectionRequest

Represents an app's pending initial request or request for additional access. It does not itself authenticate API calls.

| Field | Purpose / validation |
|---|---|
| `id` | Internal primary key; exposed only as a non-secret public identifier. |
| `realm` | Organization where the user began approval. |
| `connection` | Null for an initial request; existing `ConnectedApp` for an additional-access request. |
| `request_kind` | Initial connection or additional access. |
| `app_name` | Current name supplied by the app; maximum length bounded. |
| `requested_scopes` | Non-empty set of supported scopes. |
| `requested_channels` | Optional channel set, validated against the requester's or eventual approver's permissions at decision time. |
| `requested_expiry` | Requested expiry, capped by organization policy when granted. |
| `requester` | User who first submits the request in Zulip; null until an authenticated user starts approval. |
| `request_capability_digest` | Digest of a random app capability for request updates and claim; never the raw capability. |
| `status` | Pending, approved, declined, expired, or claimed. State transitions are validated transactionally. |
| `created_at`, `updated_at`, `request_expires_at` | Pending request expires 24 hours after creation. |
| `claim_expires_at` | Set at approval to 24 hours after approval; null for pending, declined, or expired requests. |
| `decided_by`, `decided_at`, `decision_reason` | Approval/decline actor and timestamp; optional decline reason. |
| `connected_app` | Resulting connection after initial approval; null for declined, expired, or unapproved requests. |

**Invariants**: Request updates replace the requested values atomically and reviewers always see the latest values. The request capability is separate from the user approval link. A declined, expired, already claimed, or superseded request cannot create another credential. For additional access, approval updates the existing token's grants without replacing its secret.

## ApiTokenActivity

Stores token and connected-app lifecycle events plus sampled API usage for owner and administrator history.

| Field | Purpose / validation |
|---|---|
| `id` | Internal primary key. |
| `realm` | Organization for scoped access and retention cleanup. |
| `token` | Nullable reference; becomes null when the revoked credential record is deleted. |
| `connection` | Optional connection reference for app-related events. |
| `actor` | Nullable `UserProfile`; null for app actions or system jobs. |
| `event_type` | Created, requested, approved, claimed, changed, rotated, delivery result, revoked, disconnected, or sampled use. |
| `event_time` | UTC event timestamp, indexed for timelines and cleanup. |
| `endpoint` | Normalized API endpoint identifier for sampled usage; never includes query values or secrets. |
| `ip_address` | Request IP for sampled usage only; deleted according to usage retention. |
| `details` | Allowlisted structured non-secret metadata such as changed scope identifiers or delivery outcome. |

**Retention**: Sampled usage data is retained for 90 days. Revoked token lifecycle records are visible for at most 30 days and then deleted or detached as specified in [research.md](research.md). Disconnection removes the connection from active lists immediately; its record is deleted after disconnect according to FR-025.

## Realm Token Policy

Extend `Realm` with settings consistent with existing group-backed policies:

| Field | Purpose / validation |
|---|---|
| `api_token_creation_group` | UserGroup allowed to create personal tokens and initiate app requests; defaults to Members. |
| `connected_app_approval_group` | UserGroup allowed to approve elevated app requests; defaults to Administrators. |
| `api_token_max_lifetime_days` | Null means no organization maximum; otherwise one of 30, 90, 180, or 365 days. |

The server-level feature switch and callback-encryption key are deployment settings, not Realm data. Token operations check group membership and the global switch on the server, regardless of UI state.

## Lifecycle

```text
Personal token: created -> active -> rotated (current + 24h previous) -> active -> expired/revoked -> retained -> deleted

Initial app request: pending -> approved (connection awaiting claim) -> claimed/active -> disconnected
                   \-> declined or expired

Additional access: pending -> approved (existing credential grants updated)
                 \-> declined or expired
```

All state-changing transitions are atomic with their activity record. Expiration is checked during authentication and does not depend on scheduled cleanup.

