# Data Model: Gitea Apps

This is the proposed persistence model. Fields that contain maps/lists may use the project's existing JSON serialization convention; large or indexed relationships use separate rows. Persisted models belong under `models/app/`, with registration through `models/db`.

## Entities

### App

An app registration and the identity used by its integrations.

- `id`: primary key.
- `owner_id`: `models/user.User.ID`; the referenced user record is either an individual or organization.
- `bot_user_id`: unique `User.ID` with `UserTypeBot`; created with `ProhibitLogin` enabled and no interactive credential.
- `client_id`: unique OAuth client identifier for user-to-server consent.
- `client_secret_hash`: one-way hash of the app's client secret, which is shown once at creation/rotation.
- `slug` / `lower_slug`: globally unique canonical app identifier; normalized and validated before persistence.
- `name`, `description`, `homepage_url`, `logo_storage_path`.
- `callback_urls`: validated list of exact callback addresses.
- `visibility`: public or private.
- `requested_permissions`: permission-category to `none|read|write` map, with metadata fixed at read and organization-members limited to read.
- `event_subscriptions`: app-wide list of supported repository events.
- `webhook_url`, `webhook_secret_encrypted`.
- `state`: active, suspended, or deleted; instance-wide feature enablement is separate configuration.
- `permission_version`, `event_version`: monotonically increasing versions for install notices and pending approval views.
- `replaced_bot_user_id`: nullable bot user explicitly selected by a site administrator for FR-029 replacement reporting.
- `created_at`, `updated_at`, `deleted_at`.

Relationships: one owner owns many apps; one app has one bot identity, one or more keys over time, many installations, user authorizations, conversion records, and deliveries. Slug uniqueness is instance-wide and case-insensitive. Enforce the configured owner app limit transactionally with a conditional/locked count so concurrent registrations cannot exceed it.

### AppKey

The app's public verification key metadata. Gitea does not persist the private key.

- `id`, `app_id`.
- `public_key`: PEM-encoded public key.
- `fingerprint`: stable SHA-256 fingerprint shown to the owner.
- `created_at`, `revoked_at`.

At most two non-revoked keys may exist per app. New private key material is displayed once on creation and omitted from all future reads. Removing a key immediately makes app JWTs signed by it invalid.

### AppInstallation

An account's grant to one app.

- `id`, `app_id`, `account_id`: account owner `User.ID` (individual or organization).
- `repository_selection`: `all` or `selected`.
- `suspended_at`, `uninstalled_at`.
- `granted_permissions`: owner-approved permission snapshot.
- `approved_permission_version`: app permission request version explicitly approved by this account.
- `seen_permission_version`, `seen_event_version`: versions last acknowledged by this account, used to highlight changed items after notification.
- `created_at`, `updated_at`.

Unique key: `(app_id, account_id)` for non-uninstalled installations. Only account owners may create or change this grant. A private app can be installed only on its owner's account.

### AppInstallationRepository

Join rows for the `selected` repository set.

- `installation_id`, `repository_id`.

Unique key: `(installation_id, repository_id)`. For `all`, access is determined from repository ownership at authorization time so newly created repositories are included. Deleted or moved repositories are excluded by current repository state even if a stale join row remains; cleanup can remove stale rows asynchronously.

### AppInstallationCredential

An issued, revocable bearer credential for one installation.

- `id`, `installation_id`, `app_id`.
- `token_hash`, `token_salt`, `token_last_eight` using the existing token lookup pattern; never persist the clear credential.
- `issued_at`, `expires_at`, nullable `revoked_at`.
- `repository_selection`: all or selected; selected subsets are stored in join rows.
- `permissions`: optional credential-specific subset; never exceeds the current installation grant at issuance.

The row is the grant snapshot for the credential. Authentication rejects revoked/expired credentials, global feature disable, and uninstalled installations. App/installation suspension prevents new issuance and delivery; credentials issued before suspension remain usable only until expiry. Uninstall and explicit credential revocation reject immediately. Retain issuance timestamps long enough for the hourly issuance measure and security audit requirements, then clean up expired records according to bounded retention.

### AppInstallationCredentialRepository

Join rows for a credential-specific repository subset.

- `credential_id`, `repository_id`.

Unique key: `(credential_id, repository_id)`. An `all` credential selection uses the installation's current coverage; a `selected` selection can only name repositories covered at issuance.

### AppUserAuthorization and AppUserCredential

The user consent and tokens for acting as a user through an app.

`AppUserAuthorization`:

- `id`, `app_id`, `user_id`, `created_at`, nullable `revoked_at`.
- `callback_url` and consent metadata needed to validate the authorization-code flow.

`AppUserCredential`:

- `id`, `authorization_id`, hashed access token and expiry.
- hashed, rotating refresh token and refresh expiry (up to 30 days).
- issuance and revocation timestamps.

At request time, effective access is the intersection of the user's current repository read access, active installation coverage, app permission, and the action requested. User-attributed content records the user as author and includes app attribution. Revocation or expiry rejects the credential.

### AppAuthorizationCode

A short-lived code for the standard user consent flow.

- `id`, `app_id`, `user_id`, `code_hash`, `callback_url`, `state_hash`, `expires_at`, `used_at`.

Codes are single-use and consumed atomically. Callback URL must exactly match a registered app callback. Codes and refresh tokens are stored only as hashes.

### AppManifestConversion

A single-use exchange created after manifest review and app confirmation.

- `id`, `app_id`, `code_hash`, `redirect_url`, `state_hash`, `expires_at`, `used_at`.
- `private_key_encrypted`, `client_secret_encrypted`: encrypted credentials retained only between confirmation and the single exchange; clear them on successful exchange or expiry.

Expiration is ten minutes. The redirect is validated against the newly created app's callback list. Exchange is transactional and single-use; the response carries the one-time private key, client secret, webhook secret, and app identity. Store the exchange code as a hash and keep one-time private key and client secret encrypted at rest only for this short conversion window; clear them after exchange and delete them when the code expires.

### AppDelivery and AppDeliveryAttempt

The app-scoped record of an event delivered to an app endpoint.

`AppDelivery`:

- `id`, `app_id`, nullable `installation_id`, `event_type`, `delivery_uuid`.
- `payload_version`, serialized event payload, `created_at`, current status.
- nullable `redelivery_of_id` for a manually retried delivery.

`AppDeliveryAttempt`:

- `id`, `delivery_id`, attempt timestamp, HTTP status, success flag, bounded request/response metadata and body sample.

The app receives one event per matching active installation; lifecycle events are generated regardless of ordinary subscriptions. Delivery attempts are queued asynchronously, signed over the exact transmitted body with HMAC-SHA256, and use the configured webhook egress policy. Delivery records support recent-history pagination and redelivery; retention follows bounded webhook-history settings.

## Validation and access rules

- Owner is an individual or organization. Organization changes and installation actions re-check current ownership immediately before commit.
- Slug is canonicalized, validated, and unique across apps; keys, callback URLs, webhook URLs, event names, permissions, and repository IDs are validated before persistence.
- App registration checks the enablement setting, owner eligibility, and per-owner limit. Organization owners may register apps for that organization.
- Metadata is always read-only; organization-member access is read-only; other permission categories are limited to `none`, `read`, or `write`.
- Public app listing exposes only fields intended for installation review. Private apps are visible/installable only to their owner account.
- Installation approval records the selected repositories and current approved permissions. All-repository selection includes future repositories owned by that account.
- Permission reductions immediately constrain subsequently issued credentials by intersecting the installation grant with the app's current requested permissions. Permission additions are pending until the installation owner approves them. Existing credentials keep their immutable issued subset until expiry, subject to uninstall/revocation/global disable.
- A user credential requires both user read access and active installation coverage for the target repository; neither condition alone is sufficient.
- Logo retrieval uses the configured egress policy, a five-redirect limit, ten-second total timeout, configured byte limit (one megabyte by default), image validation/resizing to 256-by-256, and local configured storage. Failure detail is bounded to response status, media type, and the first two kilobytes; secret values remain masked.

## Existing system integrations

- Record app registration/update/deletion, key operations, installation lifecycle/repository-selection changes, and credential issuance through `models/audit` action definitions and `services/audit`. Audit entries include the acting user and relevant app/installation/credential IDs, never private keys or bearer values.
- On permission or event-subscription changes, use existing in-app notification and mail services for affected installation account owners. Compare the app's requested versions with each installation's approved versions so the installation page can highlight changed items.
- Use the app bot's `UserTypeBot` identity in current author, allowlist, and status/check flows. Carry app ID in credential context so status/check records can identify the app while user-to-server content remains attributed to the consenting user.
- Compute admin measures from app/install rows, credential issuance timestamps, delivery outcomes, and explicit replacement links. Do not infer machine-user replacement from names or email addresses.

## State transitions

| Entity | Transition | Effect |
|---|---|---|
| App | active → suspended | Block new credentials and event deliveries; existing installation credentials remain until expiry. |
| App | suspended → active | Resume issuance and delivery if instance Apps are enabled. |
| App | active/suspended → deleted | Revoke app keys, authorizations, and installations; reject credentials. Preserve required audit history. |
| AppKey | active → revoked | Reject new app JWTs signed by that key immediately. |
| AppInstallation | active → suspended → active | Stop new credentials and delivery while suspended; keep previously issued credentials until expiry. |
| AppInstallation | active/suspended → uninstalled | Immediately reject all installation credentials and stop delivery. |
| AppInstallation | permission update pending → approved | Replace the approved grant/version after account-owner approval. |
| AppManifestConversion | pending → used/expired | Permit one exchange before expiry; reject replay and expiry. |
| AppUserAuthorization | active → revoked | Reject access and refresh credentials immediately. |
| AppDelivery | queued → delivered/failed → redelivered | Preserve attempt history; redelivery creates a linked delivery/attempt history entry. |
