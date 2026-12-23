# Research: Service Accounts

## Repository Context

- The repository targets PHP 8.3+ (`composer.json`) and uses the Nextcloud App Framework, OCS controllers, Doctrine DBAL migrations, PHPUnit, and Vue/TypeScript in bundled app frontends.
- `IUser` has no account-type or manager-assignment API. User backends also do not all guarantee writable custom attributes, so service-account policy must live in a core-owned service and storage layer rather than being represented only in a UI or a backend-specific user field.
- User administration UI is in `apps/settings/src/sections/account-management/`; its server API is in `apps/provisioning_api`. Share-recipient search is handled by `apps/files_sharing/lib/Controller/ShareesAPIController.php` and its search collaborators.
- App-password tokens are managed by `OC\Authentication\Token\IProvider` and `PublicKeyTokenProvider`. Token generation already accepts expiry and API scopes, and supports list, revoke, activity, and atomic secret rotation. Existing token scope is an API capability scope, not a file-path permission model.
- Recipient file operations must explicitly resolve `IRootFolder::getUserFolder($recipientUid)`. The normal preview controller is scoped to the current user's files, so a service-account scan endpoint must authorize recipient eligibility and the node before reusing preview generation.
- Timed/queued jobs are registered in an app's `appinfo/info.xml`; notifications use `OCP\Notification\IManager`, user-visible events use `OCP\Activity\IManager`, and security audit events use `CriticalActionPerformedEvent`. Email must be sent through the existing mail service separately from in-app notifications.

## Decisions

### 1. Keep service-account identity and policy in core-owned storage

**Decision**: Add core services and versioned core migrations for service-account attributes, manager assignments, pairing, delivery, and scan indexes. Keep the underlying account as a regular Nextcloud user UID.

**Rationale**: Core authentication and account-disabled checks need a dependable way to recognize service accounts even if an optional UI component is unavailable. `IUser` and pluggable backends do not expose a common custom-metadata write contract. Keeping the user UID also preserves shares, groups, file ownership, and existing integrations on conversion.

**Alternatives considered**: Store the marker in `IUser` properties or an account backend; rejected because backend support and writable metadata are not universal. Create a standalone optional app as the policy owner; rejected because core login enforcement must not depend on that app being enabled.

### 2. Reuse app-password authentication tokens

**Decision**: Use the existing token provider as the source of truth for secret hashing, expiry, authentication, scope, last activity, and revocation. Add service-specific metadata keyed by token ID for creator, device identity, last IP, and service lifecycle state. Retained legacy app-passwords remain in inventory and can be revoked.

**Rationale**: The existing provider has secure token generation, validation, expiry, and rotation flows, including core `/core/apppassword/rotate`. A parallel credential verifier would duplicate authentication behavior and weaken consistency. The provider does not currently record last IP, creator, or device name, so those are service-specific metadata.

**Alternatives considered**: Build a separate credential table with secret verification; rejected because it would duplicate authentication token storage and validation. Extend the public token interface for all service-account fields; rejected for the initial design because fields such as device name and creator are service-specific, while an internal metadata relation suffices.

### 3. Preserve existing API-scope semantics

**Decision**: Treat a service credential's selected scope as the existing app-password API scope set. The default is unrestricted relative to the service account's normal permissions; optional selections are limited to scopes enforced by existing token-scope attributes. Folder/group access remains governed by standard Nextcloud sharing and file permissions.

**Rationale**: Existing API scopes are enforced by the authentication/App Framework path. They do not represent per-folder access, and the spec excludes changes to existing token-scope behavior. This keeps the plan compatible with current enforcement without implying path-level controls that do not exist.

**Alternatives considered**: Add path-level ACLs per token; rejected as a new authorization system outside the stated scope. Display arbitrary “scope” metadata without enforcing it; rejected because it would mislead managers about access control.

### 4. Enforce passwordless account behavior in server authentication paths

**Decision**: Set no account password at service-account creation, remove the password on conversion, and reject interactive password/login, sign-in approval, and password-reset paths for service-account UIDs. Continue to permit valid app-password token authentication, subject to the service account and credential being enabled and unexpired.

**Rationale**: Core token login currently checks that a user is enabled but has no service-account distinction. UI-only restrictions would not prevent password or recovery flows from issuing sessions.

**Alternatives considered**: Hide password controls in Settings only; rejected because it does not secure API and login flows. Disable the user entirely; rejected because the service credential must continue to authenticate and the account must own files and shares.

### 5. Keep management and search in existing bundled app surfaces

**Decision**: Add the delegated service-account admin section and account-management UI in `apps/settings`; expose the service marker in `apps/provisioning_api` list/detail responses; update `apps/files_sharing` recipient search to match display name and description and show the Service label. Keep all authorization checks in core services/controllers.

**Rationale**: These are the existing homes of user management, delegated admin settings, provisioning OCS responses, and share-recipient search. This avoids a parallel administration surface and ensures service accounts appear in existing discovery contexts.

**Alternatives considered**: Build a separate standalone management application; rejected because it would split the account list and make standard user/share workflows harder to integrate.

### 6. Use existing OCS APIs for management and device workflows

**Decision**: Expose management and integration methods as OCS routes, with session/CSRF protection for manager and administrator operations and app-password authentication for a service account's own integration methods. Use a narrowly scoped unauthenticated pairing route that requires account name plus code and is protected by throttling, code attempt counts, expiry, and device capacity. Put recipient file operations in Files OCS routes.

**Rationale**: OCS is the repository's established API convention for first-party server/app interfaces and is already used by account management and app-password lifecycle routes. Files owns file response and preview conventions.

**Alternatives considered**: Add a new API framework or OAuth2 client-credentials flow; rejected because it is not an established need and OAuth2 is expressly outside feature scope.

### 7. Make pairing, delivery, and scan access race-safe and bounded

**Decision**: Perform pairing claims through a DB transaction/conditional update so simultaneous requests cannot exceed capacity. Store only a keyed code hash. Persist delivery retry state in DB, use the platform HTTP client with bounded timeouts and response capture, and use a registered timed job for retries/rotation and expiry reminders. Gate every scan operation on feature enablement, account policy, recipient group eligibility, and file ownership before file IO.

**Rationale**: A six-digit code is low entropy, device limits are security limits, background job arguments are not durable state, and a service credential must never become an arbitrary cross-user file browser.

**Alternatives considered**: Keep capacity and retries in process memory; rejected because requests and jobs can run on different workers and process restarts lose state. Use the current-user files folder for scan delivery; rejected because uploaded scans must be owned by the identified recipient.

### 8. Use distinct rotation state for delivery handoff

**Decision**: A replacement token remains pending and unusable until a 2xx delivery accepts it. Keep the prior credential active until acceptance; then activate the replacement and revoke the prior credential in one transaction. Encrypt the replacement secret while retrying; erase it after delivery succeeds or the retry window expires.

**Rationale**: The auth-token provider stores verifier material, not a secret that can be retrieved for repeated delivery. Durable encrypted pending state is needed to retry delivery without generating a different secret each attempt. Explicit pending state avoids an undisclosed replacement becoming usable before the recipient gets it.

**Alternatives considered**: Revoke the old credential at rotation start; rejected because delivery failure would lock out the integration. Generate a new secret for every retry; rejected because the endpoint could receive conflicting credentials and the delivery history would not identify the active replacement.

### 9. Restrict automatic rotation to managed service credentials

**Decision**: Automatically rotate credentials created through the service-account credential flow. Inventory and permit revocation of retained app-passwords from account conversion, but leave their rotation under the existing app-password rotation flow until the owner explicitly replaces them with a managed service credential.

**Rationale**: Legacy app-passwords may represent customer integrations and have no service-account creator/device metadata. Silently changing them would break consumers; explicit migration follows the spec's compatibility assumption.

**Alternatives considered**: Automatically rotate every legacy token using the configured delivery URL; rejected because an operator may not know which integration uses each retained token or how to install its replacement.

### 10. Handle local account constraints explicitly

**Decision**: Create service accounts as local Nextcloud accounts and convert accounts only when their backend supports removing the password and the conversion can be persisted. Preserve user files and relationships by retaining the existing UID. Surface an actionable error if an external backend cannot satisfy these requirements.

**Rationale**: The feature scope is the local instance, while pluggable user backends do not guarantee password removal or local account metadata. Silent partial conversion would violate passwordless behavior.

**Alternatives considered**: Mark remote/backend users as service accounts regardless of backend support; rejected because interactive login might remain enabled or metadata might not survive backend refresh.

### 11. Keep scan delivery files in user storage and index their provenance

**Decision**: Upload directly into the eligible recipient's selected folder (or create `/Scans`) through the file APIs. Record delivered file IDs and attribution metadata for the five-item recent list; do not copy files into service-account storage.

**Rationale**: The recipient must own the file, and the recent list must include only files delivered through this workflow even if the selected folder also contains unrelated files. Provenance rows allow the device to list and retrieve only eligible scans.

**Alternatives considered**: Store scan contents in a service account inbox and share/copy them later; rejected because that does not deliver directly into personal files and duplicates storage. Infer recent deliveries by scanning the whole selected folder; rejected because it can expose unrelated files.

## Open Implementation Risks (Decisions Recorded)

- **Scope language**: The spec's “access scope” is interpreted as current token API scopes, not per-folder restrictions. Keep this visible in UI/API descriptions; any request for path-level scopes requires a separate authorization design.
- **Destination safety**: Apply the instance's configured outbound HTTP restrictions to customer delivery URLs, use bounded timeouts and body reads, and redact credentials from logs and stored response excerpts.
- **Backend support**: Service account create/convert must fail closed where passwordless enforcement or durable local metadata cannot be guaranteed.
- **Feature size**: This change crosses authentication, account APIs, search, settings, files, background jobs, notifications, and audit. Maintainer direction should be confirmed in a discussion ticket before implementation, as required by repository contribution guidance for multi-subsystem features.
