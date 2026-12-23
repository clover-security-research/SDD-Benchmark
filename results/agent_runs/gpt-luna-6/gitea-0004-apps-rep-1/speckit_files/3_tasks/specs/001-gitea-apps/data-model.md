# Data Model: Gitea Apps

The records below describe persistent domain data and its validation. Table and Go type names are proposed; implementation should use XORM model registration and the repository's migration conventions. Secrets are never returned by ordinary read/list operations.

## App

One integration registered by a user or organization.

| Field | Meaning / validation |
|---|---|
| ID | Primary key. |
| OwnerID | User row ID for the owning user or organization. |
| Slug | Instance-wide unique, normalized identifier; also determines the associated bot account name. |
| Name, Description | User-facing details; apply existing Gitea text length and content validation conventions. |
| HomepageURL | Optional validated URL. |
| LogoPath | Reference to the locally stored normalized 256×256 image; never use the source URL for display. |
| CallbackURL | Registered OAuth redirect target; require exact callback match during authorization. |
| WebhookURL | Optional single destination, validated before save and again before delivery according to outbound request policy. |
| WebhookSecretEncrypted | Encrypted secret used for HMAC-SHA-256 delivery signatures. |
| Visibility | Public or private. Private apps are installable only on the owner's account. |
| Permissions | Current app permission map with none/read/write levels where supported. |
| Events | Set of ordinary event subscriptions. Lifecycle events are implicit and cannot be disabled. |
| ClientID | Public OAuth client identifier, unique to the instance. |
| ClientSecretHash | Verifier for the confidential OAuth client secret; never expose through app settings after issuance. App clients are confidential and require PKCE for authorization-code exchange. It is initially unset only while a manifest-created app awaits its first successful conversion exchange. |
| CredentialsIssuedUnix | Optional timestamp; unset while a manifest-created app awaits first credential exchange. |
| BotUserID | Associated `UserTypeBot` account used for app-attributed actions. Keep the bot identity for historical attribution after app deletion. |
| SuspendedAt | Optional instance-wide suspension timestamp. |
| DeletedAt | Optional soft-delete timestamp. Deleted apps cannot authenticate, install, or deliver events. |
| CreatedUnix, UpdatedUnix | Standard Gitea timestamps. |

**Relationships**: An App has one bot identity, zero or more keys, installations, user authorizations, conversion records, and event deliveries. It belongs to one user or organization account. Slug and client ID are unique.

**Invariants**: Owner's app count must remain below the configured maximum on create; creation must atomically reserve the slug and create/link the bot. Because the bot is named from the slug, the slug must also be available in Gitea's user/organization name namespace. Public directory queries exclude private and deleted apps. App delete disables installations and access in one transaction and retains the app/bot records needed by content and audit history.

## AppKey

An active or removed public key used to verify app proof.

| Field | Meaning / validation |
|---|---|
| ID, AppID | Primary key and owning App. |
| KeyID | App-visible key identifier, unique within the App; carried in the JWT header. |
| PublicKey | PEM-encoded RSA public key and validated fingerprint. Require a supported RSA key of at least 2048 bits. |
| Fingerprint | Stable display value for key identification. |
| CreatedUnix, RemovedUnix | Key lifecycle timestamps; a removed key is rejected immediately. |

**Invariants**: At most two keys without `RemovedUnix` per App. Enforce this within a transaction to avoid concurrent create races. Generate private material only as part of the visible key-creation or manifest-exchange response, and do not persist it. Removing one key does not invalidate credentials signed by another active key.

## AppInstallation

An owner's consent for an App to access an account.

| Field | Meaning / validation |
|---|---|
| ID, AppID | Primary key and installed App. |
| AccountID | User or organization row on which the app is installed. |
| InstalledByUserID | Account owner who confirmed installation. |
| RepositoryMode | `all` or `selected`; `all` includes future repositories owned by AccountID. |
| Status | Active, suspended, or uninstalled. |
| SuspendedAt, UninstalledAt | Optional lifecycle timestamps. |
| GrantedPermissions | Permission levels approved at install time, used as the upper bound for the installation. |
| CreatedUnix, UpdatedUnix | Standard Gitea timestamps. |

**Relationships**: One AppInstallation has zero or more selected `InstallationRepository` rows and zero or more installation credentials. AccountID must identify an account where the installer is an owner. The AccountID/RepoID pair in selected coverage must identify an extant repository owned by that account.

**State transitions**:

```text
active ⇄ suspended → uninstalled
```

Uninstalled installations are not reactivated; a new installation creates a new record. Suspending blocks new credentials and event delivery. Existing credentials remain subject to their issued expiry, capped at one hour.

## InstallationRepository

Normalized selected repository coverage.

| Field | Meaning / validation |
|---|---|
| InstallationID, RepositoryID | Composite unique key. |
| AddedUnix | Time the repository was granted. |

Only selected-mode installations use these rows. `all` mode is represented on AppInstallation rather than by enumerating current repositories, so future repositories are included automatically. Changing coverage updates rows atomically and creates a lifecycle event.

## InstallationCredential

A short-lived app credential scoped to one installation.

| Field | Meaning / validation |
|---|---|
| ID, InstallationID, AppID | Primary key and owning App/Installation. |
| TokenHash, TokenSalt, TokenLastEight | Lookup and verification material; persist no cleartext bearer token. |
| IssuedByKeyID | Active app key that proved app identity when the token was issued. |
| RepositoryMode / RepositoryIDs | All installation repositories or an explicitly narrowed subset. Subsets must remain inside installation coverage. |
| Permissions | Requested permission subset; cannot exceed App permissions, installation consent, or permission levels supported by the account. |
| IssuedUnix, ExpiresUnix | Expiry no later than configured duration and one hour after issue. |
| RevokedUnix | Optional; a revoked credential fails authentication immediately. |

At request time, reject expired, revoked, deleted-app, disabled-feature, uninstalled-installation, or otherwise invalid credentials. Effective permissions are the intersection of current app permissions, installation consent, credential permissions, and current Gitea repository/unit ACLs.

Credential and key removal/suspension checks must not rely on a cache that can authorize a revoked credential or removed key after the change commits. If auth lookups are cached, invalidation is part of the same mutation path.

## UserAuthorization

A user's consent for an App to act within the repositories available to the user and covered by an installation.

| Field | Meaning / validation |
|---|---|
| ID, AppID, UserID | Primary key, App, and authorizing user. |
| GrantedScopes | User-facing consent recorded for display and revocation. |
| CreatedUnix, RevokedUnix | Authorization lifecycle. |

Access and refresh credential material is stored in separate credential rows (or equivalent normalized records) as salted hashes, with issue/expiry/revocation timestamps. Access lifetime defaults to eight hours; refresh lifetime defaults to 30 days. Revocation of the authorization invalidates both credential types. Requests use only repositories readable by UserID and covered by an active installation of the same App; effective permissions cannot exceed that installation's permissions.

## ManifestConversion

A one-use handoff after manifest review and app creation.

| Field | Meaning / validation |
|---|---|
| ID, AppID | Primary key and newly created App. |
| CodeHash, CodeSalt, CodeLastEight | Hashed lookup and verification material for the random conversion code. |
| ExpiresUnix | Ten minutes after issue. |
| ConsumedUnix | Set atomically at first successful exchange. |

Expired, consumed, or invalid codes fail without returning secrets. The successful exchange atomically consumes the code, creates the app's initial client secret and key pair if not already issued, stores only the secret verifier and public key, and returns the client secret and private key once.

## AppEventDelivery

A queued app event delivery and its inspectable outcome.

| Field | Meaning / validation |
|---|---|
| ID, AppID, InstallationID | Delivery identity and installation affected. |
| EventType, EventAction | Subscribed event or mandatory lifecycle event and action. |
| Payload, PayloadVersion | Immutable payload snapshot for accurate redelivery. |
| Status, AttemptCount | Queue/delivery outcome and retries. |
| RequestTime, ResponseStatus, ResponseBodyExcerpt | Delivery diagnostics, bounded to avoid unbounded storage. |
| CreatedUnix, UpdatedUnix | Standard Gitea timestamps. |

Only active apps with an active installation and subscribed event receive ordinary events. Lifecycle events bypass ordinary event subscription checks. Suspension, deletion, and global Apps disablement halt new deliveries. Redelivery creates a new attempt associated with the original delivery payload and is available only to authorized app owners.

## Audit and notifications

Use Gitea's audit event records for app registration and field changes, key changes, installation changes, and credential issuance. Credential issuance audit details include installation ID, repository count, and permission names, never the cleartext token. Use existing in-app and email notification records for installation requests and app permission/event changes. These records refer to the App and Installation IDs rather than copying secrets or full credentials.

## InstanceAppPolicy

The site administrator's Apps page stores instance-wide policy values in Gitea's existing database-backed system settings; this is a logical entity backed by the current `models/system` key/value records, not a new table.

| Setting | Default / validation |
|---|---|
| AppsEnabled | `true`; when false, app authentication and event dispatch are denied. |
| UserRegistrationEnabled | `true`; organization owner registration remains permitted when false. |
| MaxAppsPerOwner | `100`; positive bounded integer. |
| LogoMaxBytes | `1 * 1024 * 1024`; positive bounded integer. |
| InstallationCredentialLifetime | `1h`; positive duration capped at one hour. |
| UserAccessCredentialLifetime | `8h`; positive duration. |

The user authorization refresh lifetime defaults to 30 days as specified and is kept distinct from the user access credential lifetime. Updates take effect at runtime through the system settings revision/cache invalidation path. Invalid values are rejected and do not replace the current policy.
