# Research: Service Accounts

## Decisions

### Feature ownership and boundaries

- **Decision**: Add a bundled `apps/service_accounts` app as the feature owner, with limited core authentication hooks and integrations in Settings, Files Sharing, and Files.
- **Rationale**: The repository organizes first-party features as apps with `appinfo`, controllers, services, migrations, background jobs, and tests. This feature has its own policies and records, but login enforcement and existing account/share views are controlled outside a new app.
- **Alternatives considered**: Put all code in `apps/settings` (mixes account-management UI with token, pairing, webhook, and scan services); modify core only (puts product-specific persistence and UI in platform core); create an external app (cannot guarantee authentication checks in this bundled server checkout).

### Service account identity and login enforcement

- **Decision**: Preserve the normal Nextcloud user UID and filesystem/group identity, and add a core-owned account-type registry exposed through a small `OCP\User\IServiceAccountManager` API. The registry is keyed by UID, so local and external-backend identities use the same marker without adding a required method to `OCP\IUser`. Core authentication checks the marker before password checks and before token validation. Deny password/session/password-reset and other interactive routes for marked accounts; permit valid service/app-token authentication only while account and instance policy allow it. Provide a passwordless core creation/clear path for local accounts; for external backends, the core guard prevents Nextcloud authentication without attempting to mutate credentials owned outside Nextcloud.
- **Rationale**: `IUser` remains the identity used by sharing and Files. Existing login behavior is implemented in `lib/private/User/Session.php` and associated authentication classes; hiding password controls in the UI cannot enforce the requirement. A core-owned registry remains available to authentication even if the feature UI is unavailable, and avoids a core-to-app dependency. `IUser` has no service-account type today, and overloading `isEnabled()` would also disable required token access.
- **Alternatives considered**: Keep the marker only in an app table (requires core authentication to depend on app storage or an app being loaded); use the account enabled flag (blocks all credentials); rely on UI/password reset guards (misses alternate login paths); add a required method to `OCP\IUser` (would burden all user backends and implementations).

### Token storage, password removal, and legacy credentials

- **Decision**: Continue to authenticate through the existing `OC\Authentication\Token\Manager` and `authtoken` records, adding a core token flag for password-independent service credentials. Set this flag for new service tokens and retained app-password records when an account is converted; token validation skips only the interactive-password binding and continues to enforce token validity, scope, expiry, account state, and global feature state. Store feature metadata in a related app table keyed by the core token ID. Provide a passwordless core creation/clear path for local accounts. For external backends, deny Nextcloud interactive authentication without attempting to change credentials owned outside Nextcloud.
- **Rationale**: The core provider already supports named credentials, scopes, expiry, activity tracking, rotation, listing, and revocation. `PublicKeyToken` does not provide all required metadata (creator, last IP, paired device, delivery state). Core token validation also binds some credentials to the account password, so the dedicated flag and validation branch are required to preserve retained app-password behavior after local password material is cleared.
- **Alternatives considered**: Create an independent authentication-token store (duplicates password parsing, scope enforcement, expiry, and revocation); place all service metadata in the core `authtoken` table (couples product fields to generic auth records); leave the password hash intact (does not satisfy conversion's password removal and remains a password authentication concern).

### Managers, policy, and app data

- **Decision**: Use the core registry only for the service-account identity marker. Use app-owned relational tables for display metadata, manager assignments, policy, token metadata, pairing codes, delivery destinations/attempts, Scan to me settings, badge numbers, and selected folders. Use `OCP\IGroupManager` and `OCP\IGroup` for membership and eligibility. Put the “at least one individual manager” invariant and every manager authorization check in the service layer and enforce mutations transactionally.
- **Rationale**: These records have independent lifecycle, uniqueness, one-to-many relationships, and audit needs that do not fit a generic per-user config key. Existing sub-admin checks do not represent manager assignment and cannot be treated as equivalent authorization.
- **Alternatives considered**: Store relationship lists in user/app config (no reliable relational uniqueness or transactional invariant); repurpose sub-admin group membership (scope and semantics differ from this feature).

### Account and sharing UI

- **Decision**: Extend the Settings account-management area and its existing Vue components for service filtering, badge, create/convert, and manager workflows. Extend Files Sharing's collaborator result formatting and `SharingInput.vue` rendering to carry display name, description, and a Service marker while preserving the ordinary user share type.
- **Rationale**: Account administration is implemented in `apps/settings/src/sections/account-management/` with server data in `apps/settings/lib/Controller/UsersController.php`. Sharee search uses `apps/files_sharing/lib/Controller/ShareesAPIController.php` and generic collaborator search; keeping the type as an ordinary user preserves existing share behavior.
- **Alternatives considered**: Build a separate account directory (duplicates user search and group UI); encode service status only in display name (not filterable and not reliably accessible to the UI).

### Pairing and credential lifecycle

- **Decision**: Store only a hash of each six-digit pairing code, with expiration, failed-attempt counter, capacity, and usage state. Rate-limit pairing by code and source, increment failed attempts atomically, and issue a named core token only after eligibility and account/global policy checks pass. Retain the app-token secret as a one-time response. Persist any pending auto-rotation secret encrypted at rest until delivery finishes, then erase it.
- **Rationale**: Six-digit codes have low entropy and must not be recoverable from storage. Core token generation already supports named/scoped/expiring secrets, but delivery retry requires replaying the same replacement secret without exposing it in plaintext storage.
- **Alternatives considered**: Store the pairing code as plaintext (a database read exposes active enrollment codes); issue a fresh token on each pairing retry (duplicates credentials and consumes capacity); regenerate the replacement secret per delivery retry (a prior failed attempt may already have delivered it).

### Delivery and scheduled work

- **Decision**: Accept HTTPS destinations only when their resolved addresses are publicly routable; reject loopback, private, link-local, multicast, and reserved ranges at configuration and on each retry. Disable redirects. Use `OCP\Http\Client\IClientService`, asynchronous `QueuedJob` delivery, and persisted attempt/rotation state with bounded timeouts, retry/backoff capped at 24 hours, and response excerpt capped at 4 KB. Keep the previous token valid until a successful delivery is recorded, then revoke it. Use timed jobs for expiry notices and manager review prompts.
- **Rationale**: `apps/webhook_listeners/lib/BackgroundJobs/WebhookCall.php` provides the queued HTTP-call pattern; `OCP\BackgroundJob` and `OCP\Notification` are established server APIs. Durable state is required to survive process restarts and preserve credential continuity. Public-only targets and per-attempt address checks prevent a manager-controlled endpoint from reaching local services or using DNS changes to bypass the outbound policy.
- **Alternatives considered**: Send HTTP from a controller (request latency and transient failure lose continuity); use a single delayed retry (does not provide controlled backoff/history); revoke the old token before delivery (breaks integrations on endpoint outage).

### Scan to me file access

- **Decision**: Expose OCS device endpoints through the feature app and resolve all scan operations server-side to the identified eligible recipient's own folder using `OCP\Files\IRootFolder::getUserFolder()` and Files nodes. Store the chosen destination as a folder ID and verify ownership/existence at use time. Limit recent items to five and retrieve only children of that person's configured Scans folder.
- **Rationale**: No copier or Scan to me flow exists in the repository. Existing Files controllers use public Files APIs; file IDs or recipient identifiers from a client are not sufficient authorization. This keeps data in the recipient's normal files and follows normal quota, storage, and deletion behavior.
- **Alternatives considered**: Write directly to storage internals (bypasses filesystem abstractions and can break mounted storage); expose arbitrary file IDs (cross-user disclosure risk); create a separate scan store (duplicates Files behavior and ownership semantics).

### Badge number privacy and uniqueness

- **Decision**: Store badge numbers in feature-owned profile data with a unique normalized value, exclude the value from public profile/share responses, and accept it only in the authenticated device-identification flow. Allow username lookup when no badge number is supplied.
- **Rationale**: The spec requires instance-wide unambiguous lookup, editable by the person/admin, and private by default. A unique database constraint handles concurrent updates reliably.
- **Alternatives considered**: Use public account properties (conflicts with privacy by default); rely on application-level duplicate checks without a unique index (race condition).

### API and validation strategy

- **Decision**: Use OCS v2 routes for integrations/devices and feature operations, with OCS controllers and documented request/response shapes. Use the existing app routes/Settings Vue views for browser surfaces. Validate service behavior with PHPUnit; Vue behavior with Vitest; finish with live-instance scenarios for conversion, authentication, sharing, pairing, delivery retry, and Scan to me privacy.
- **Rationale**: OCS routes are the repository's supported interface for server integrations. Existing code documents OCS APIs in `openapi.json` or typed response definitions and tests controllers/services under app `tests/` directories.
- **Alternatives considered**: Add a separate protocol or dependency (unnecessary); rely only on manual UI checks (would miss auth boundaries and file privacy).

## Risks and Follow-up Decisions

- **Cross-subsystem scope**: The work touches core authentication, Settings, Files Sharing, Files, and a new app. Per repository guidance, seek maintainer alignment in a ticket before implementation.
- **Token validation regression coverage**: Test both new and converted token rows through token login after local password clearing; also verify password login, password reset, expiry, scope, revocation, account disablement, and global disablement.
- **Outbound request policy**: Enforce HTTPS and publicly routable resolved addresses on save and every attempt, including DNS re-resolution; disable redirects. Private/internal webhook receivers are intentionally unsupported by this release's policy.
- **External user backends**: The core registry and authentication guard are UID-based and do not assume a database-backed user. Account creation uses the standard supported user-creation path; conversion prevents Nextcloud authentication even when an external backend owns the original credential. The external directory's own password is outside Nextcloud's control; verify that no Nextcloud authentication path can use it after conversion.
- **Migration compatibility**: Keep app migrations additive and test fresh install plus upgrade with existing app-password records.
