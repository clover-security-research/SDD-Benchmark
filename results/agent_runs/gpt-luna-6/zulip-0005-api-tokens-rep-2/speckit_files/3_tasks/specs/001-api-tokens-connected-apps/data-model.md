# Data Model: API Tokens and Connected Apps

This is the planning model for the entities in [spec.md](spec.md). Field names are descriptive; final Django names and migration details belong to implementation. Secret values never appear in this document or in persistent activity metadata.

## API token

Represents one credential and its effective grant for a human or bot account.

| Field | Type / constraint | Purpose |
| --- | --- | --- |
| `id` | Primary key | Stable internal identity. |
| `realm` | Foreign key, indexed | Organization that owns the credential. Must match the credential owner's organization. |
| `user_profile` | Foreign key, indexed | Human or bot account the credential acts as. |
| `name` | Bounded text | Owner-visible token name. |
| `secret_digest` | Unique indexed digest | Lookup key for the active secret; raw secret is not stored. |
| `previous_secret_digest` | Nullable indexed digest | Prior rotation secret while overlap remains. |
| `previous_secret_valid_until` | Nullable timestamp | End of the 24-hour overlap. |
| `scopes` | JSON array validated against the fixed catalog | Selected scope names. Unknown or empty scope sets are rejected. |
| `channels` | Many-to-many relation | Optional allowlist. Empty allowlist means unrestricted by channel, still subject to scopes and current access. |
| `created_at`, `expires_at` | Timestamps | Creation and effective expiry; expiry is capped by organization policy. |
| `revoked_at` | Nullable timestamp | Revocation state; non-null means authentication fails immediately. |
| `rotation_interval_days` | Nullable integer, 1–90 | Automatic rotation schedule when configured. |
| `delivery_destination` | Nullable HTTPS URL | Validated endpoint receiving signed replacement-secret delivery. |
| `delivery_signing_key_ciphertext` | Nullable encrypted value | Per-token callback signing key, disclosed once when delivery is configured and stored encrypted for callback signing. |
| `next_rotation_at` | Nullable timestamp, indexed | Durable schedule for rotation worker. |
| `created_by` | Foreign key | Actor who created the token; bot tokens require ownership authorization. |

**Validation and invariants**:

- Human accounts have at most 50 active tokens; bots have at most 10. Enforce the limit in a transaction to handle concurrent creation.
- Token owner must be active, belong to `realm`, and remain subject to current API permissions. Token owner may not be a guest during beta.
- Every scope is one of the nine catalog values in FR-003. The API-operation mapping is server-owned and fail closed.
- A non-empty channel allowlist contains only currently accessible channels in the token owner's organization. Deactivated or newly inaccessible channels cease to authorize on the next request.
- Expiry is required and cannot exceed the configured organization maximum. Changes to policy do not extend an existing token; updates/recreation must validate against the current maximum.
- Only the token's owner or an authorized organization administrator can manage/revoke it. Secret digest and encrypted delivery data are excluded from API listings, logs, activity, exports, and audit metadata.
- Rotation atomically promotes the new digest, retains the old digest only until the overlap deadline, then clears it. Revocation invalidates both digests.

## Connected app

Represents an approved app connection and points to its credential.

| Field | Type / constraint | Purpose |
| --- | --- | --- |
| `id` | Primary key | Stable connection identity. |
| `realm` | Foreign key, indexed | Organization where the app is connected. |
| `app_name` | Bounded text | Name reviewed by requester and approver. |
| `requester` | Foreign key to user | User who initiated the connection; remains visible even when a different user owns the token. |
| `credential_owner` | Foreign key to user | User whose current permission set authorizes the token. |
| `approver` | Nullable foreign key | User who approved elevated access; same as credential owner when that user approved. |
| `token` | One-to-one relation to API token | The connected app's credential and live grant. |
| `created_at`, `disconnected_at` | Timestamps | Active/disconnected lifecycle. |

**Invariants**: One active connection has one token; the token owner is the credential owner. A disconnected connection is absent from active inventory and deletes its token activity and related delivery envelope as required by FR-024. Adding approved access updates the existing token grant and leaves its secret unchanged.

## Connection request

Represents a mutable app proposal and its approval/claim state.

| Field | Type / constraint | Purpose |
| --- | --- | --- |
| `id` | Primary key | Internal identifier. |
| `public_id` | Unique high-entropy opaque identifier | Non-secret identifier used in the browser approval link and polling request. |
| `app_secret_digest` | Unique indexed digest | Proof that the polling/claiming app owns this request. Raw app secret is shown only when request creation succeeds. |
| `realm` | Foreign key, indexed | Organization selected at request creation. |
| `app_name` | Bounded text | Current app label. |
| `requester` | Foreign key | Signed-in user who initiated approval. |
| `requested_scopes` | Validated JSON array | Current requested scope snapshot. |
| `requested_channels` | Many-to-many relation | Current requested channel snapshot. |
| `requested_expires_at` | Nullable timestamp | Requested expiry, capped at approval. |
| `rotation_interval_days`, `delivery_destination` | Nullable validated values | Requested optional rotation settings, reviewed before approval. |
| `state` | Enum | `awaiting_user`, `awaiting_approval`, `approved_unclaimed`, `claimed`, `declined`, `expired`, or `cancelled`. |
| `created_at`, `updated_at`, `expires_at` | Timestamps | Request lifetime; unresolved requests expire after 24 hours. |
| `connection` | Nullable foreign key | Existing connected app for an additional-access request; null for an initial connection. |
| `approver` | Nullable foreign key | Person deciding an elevated request. |
| `decision_at` | Nullable timestamp | Approval/decline time. |
| `claimed_at` | Nullable timestamp | One-time app credential claim time. |
| `delivery_envelope` | Nullable one-to-one relation | Short-lived encrypted secret awaiting initial app claim/delivery. |

**State transitions**:

```text
awaiting_user ──> awaiting_approval ──> approved_unclaimed ──> claimed
      │                    │                    │
      ├──> declined        ├──> declined        └──> expired (delivery lifetime ends)
      ├──> expired         └──> expired
      └──> cancelled
```

An in-permission request can move directly from `awaiting_user` to `approved_unclaimed`. Only a request whose latest version was reviewed can be approved. Requested access may be updated while pending and the app's proof remains the same. Decisions and claims use a row lock or conditional state update; only one concurrent claimant can receive the credential. A later claim returns an already-claimed outcome without returning the secret again. A claim requiring recovery is handled by revoking and reconnecting rather than redisclosing the same secret.

## Credential delivery envelope

Stores a replacement secret only while a one-time external delivery is pending.

| Field | Type / constraint | Purpose |
| --- | --- | --- |
| `id` | Primary key | Delivery identity. |
| `token` | Foreign key | Credential being delivered. |
| `connection_request` | Nullable foreign key | Initial app-claim delivery, when applicable. |
| `ciphertext` | Encrypted binary/text | Authenticated ciphertext containing the generated secret; never included in a model/API serializer. |
| `purpose` | Enum | `initial_claim` or `rotation`. |
| `created_at`, `expires_at` | Timestamps | Short delivery lifetime. |
| `attempt_count`, `next_attempt_at` | Integer/timestamp | Bounded retry tracking for signed rotation callbacks. |
| `delivered_at`, `consumed_at` | Nullable timestamps | Successful delivery and one-time consumption. |

Envelopes have a strict expiry and are deleted after successful delivery, exhausted retries, or credential revocation. The callback signing key is distinct from the API credential and is not included in callback payloads; its one-time setup display and rotation follow token secret handling. Ciphertext encryption keys are server-managed and are not stored in the application database. Creation and callback attempt state are updated atomically to prevent duplicate rotations or uncontrolled retry loops.

## Token activity

Represents token/connection lifecycle and sampled use.

| Field | Type / constraint | Purpose |
| --- | --- | --- |
| `id` | Primary key | Activity identity. |
| `realm` | Foreign key, indexed | Organization for visibility checks. |
| `token` | Nullable foreign key | Credential involved; nullable for pre-credential request activity. |
| `connection_request` | Nullable foreign key | Request event when no credential exists yet. |
| `actor` | Nullable foreign key | Person performing the action; null for automated worker/system actions. |
| `event_type` | Enum | Created, approved, claimed, access changed, rotated, delivery outcome, revoked, disconnected, or sampled use. |
| `event_time` | Timestamp, indexed | Event time and retention basis. |
| `ip_address` | Nullable address | Client address for user-driven activity; omitted for worker actions. |
| `endpoint` | Nullable normalized path | Endpoint for sampled usage; do not store query/body values. |
| `sample_hour` | Nullable timestamp bucket | Hour bucket for sampled usage. |
| `details` | JSON object | Non-secret scope/channel/expiry summaries and delivery status; never secrets, callback authorization, or full response bodies. |

**Constraints and retention**: A unique constraint on `(token, endpoint, sample_hour)` prevents more than one usage record per token/endpoint/hour. Sampled usage is deleted after 90 days. A revoked token and its activity are deleted after 30 days. Disconnect immediately deletes that connection's credential and activity. Activity list queries must enforce viewer relationship/role permissions before returning rows.

## Organization token policy

Policy fields live on the existing `Realm` organization model; rollout availability remains a server-level setting.

| Field | Type / constraint | Purpose |
| --- | --- | --- |
| `token_creation_policy` | Existing role-policy style enum | Lowest eligible organization role allowed to create tokens for self/owned bots; guests are always excluded during beta. |
| `connection_approval_policy` | Existing role-policy style enum | Lowest role eligible to approve elevated access; interpreted as the beta approver set. |
| `maximum_token_lifetime_days` | Nullable enum: none, 30, 90, 180, 365 | Organization maximum expiry; default none. |

Policy updates are admin-only and activity/audit logged. A server-level `ENABLE_API_TOKENS` setting defaults false and gates token and connected-app features without changing the behavior of legacy API keys.
