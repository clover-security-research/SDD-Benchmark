# Phase 0 Research: Access Requests for Files and Folders

**Feature**: 001-access-requests | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Each entry gives the decision, why it was taken, and what was rejected. "Verified" means the
symbol or behaviour was read in this checkout. "To verify" means the implementation must confirm
it first (a failing test would reveal a wrong assumption). No question could be put to a user, so
every open choice below was decided here and is listed again in `plan.md` under "Decisions taken
without clarification".

## R1. Home of the feature

- **Decision**: Build in `apps/files_sharing` (namespace `OCA\Files_Sharing\AccessRequest\*`). Small
  changes go to `apps/files` (the not-found view mounts the request card) and to the login flow,
  which is done through an alternative-login provider and needs no core change.
- **Rationale**: Spec A-1 names `files_sharing`. It already owns share creation, share notifications,
  share activity, sharing settings and the public share pages. Verified: `apps/files_sharing/lib/`
  has `Notification/`, `Activity/Providers/`, `Controller/ShareController.php` (public pages),
  `BackgroundJob/` and `Config/ConfigLexicon.php`.
- **Alternatives**: A new app (rejected by spec A-1). Changing `core/templates/login.php` directly
  (rejected: the login page already renders app-provided alternative logins, see R20).

## R2. Entry point from `/f/{fileid}`

- **Decision**: Keep `ViewController::showFile` unchanged for found items. For items the user cannot
  reach, the existing redirect to `files.view.indexViewFileid` stays in place. The Files frontend
  then renders the request card in place of the "not found" state, using the item ID.
- **Rationale**: Verified in `apps/files/lib/Controller/ViewController.php:90-106`: a `NotFoundException`
  already redirects to `indexViewFileid` with `fileid` set, so the frontend already knows the ID and
  that the item is missing. `apps/files/src/views/FilesList.vue` contains the not-found handling
  (to verify which branch fires for an existing item the user cannot access).
- **Alternatives**: Render the card in PHP from `showFile` (rejected: duplicates the Files UI
  and makes the card a server-rendered page, which conflicts with the sidebar and card reuse in the
  Smart Picker context required by AGENTS.md).

## R3. Trashed and missing items (FR-005)

- **Decision**: An item counts as "does not exist" when it is not found in the owner's files and is
  not reachable through the owner's `files_trashbin/files` folder. The public page and the card both
  show "This item no longer exists" and refuse requests in that case.
- **Rationale**: Verified in `ViewController::redirectToFileIfInTrashbin`: trashed items are found
  under `files_trashbin/files/`. Without an explicit check, a trashed file would look like a
  requestable item.
- **Alternatives**: Treat trashed items as requestable (rejected: spec FR-005 and the edge case
  "the item is deleted while a request is pending").

## R4. Looking up an item by ID from the public page (FR-003, A-5)

- **Decision**: Resolve the ID with `IRootFolder::getByIdInPath(int $id, string $path)` (verified
  signature in `lib/public/Files/IRootFolder.php:47`). The owner comes from the mount cache, not from
  the session: `IUserMountCache::getMountsForFileId($id)` lists the mounts holding the item, and the
  owner is the user whose home mount has the point `/<uid>/`. The lookup then runs with
  `/<owner>/files`, which scopes it to the owner's view (`Root.php:396-397`). Trashed, app-data and
  external results are rejected. An item with no home mount is looked up with `''` for the external-mount
  check only, and is otherwise not found. That branch still depends on the session user (tasks.md, decision 42).
- **Constraint**: with `''` and no loaded mounts, `Root::getByIdInPath` falls back to the session user's
  mounts (`lib/private/Files/Node/Root.php:436-446`). A signed-in visitor without access then gets `[]`.
  The owner-scoped lookup avoids that for items in a home folder.
- **To verify live**: the owner-scoped lookup sets up the owner's mounts if they are not loaded (quickstart S1).
- **Rationale**: `Folder::getFirstNodeById` (verified `lib/public/Files/Folder.php:180`) only searches
  inside a user's folder, so it cannot serve a signed-out visitor.
- **Alternatives**: Direct `oc_filecache` SQL (rejected: bypasses the mount and permission layer).

## R5. Deciders (FR-014, FR-021)

- **Decision**: Deciders = owner plus every user with `PERMISSION_SHARE` on the item, directly or
  through a group or team share. Compute the set at creation and again at decision time. Use
  `IManager::getSharesInFolder` / `getSharesBy` to read the item's shares, and expand group and team
  shares with `IManager::getUsersForShare(IShare)` (verified `lib/public/Share/IManager.php:539`).
- **Rationale**: `IManager::getAccessList` (verified `IManager.php:268`) returns users without their
  permissions when `currentAccess` is false, so it cannot tell which users can share. Permissions
  must be read from each share.
- **Alternatives**: Use `getAccessList` and assume everyone listed can share (rejected: it would
  send decision rights to read-only users, against FR-014).

## R6. Tamper-proof decider identity in email links (FR-018, FR-034)

- **Decision**: Each request has one token (FR-034), which is the link identifier. Each decider's
  email link also carries the decider's UID and an HMAC over `token | decider UID | action | request
  state version`, computed with `ICrypto::calculateHMAC` (verified `lib/public/Security/ICrypto.php:31`).
  The server recomputes the HMAC before any action. Editing the UID, action or token invalidates the
  link.
- **Rationale**: Keeps FR-034 (one token) and makes the decider identity unchangeable. Nothing is
  stored per link, so there is no extra table. Decider permission is still re-checked at decision
  time (FR-021), so a signed link cannot be used after Share permission is removed.
- **Alternatives**: Per-decider random tokens stored hashed (rejected: adds a table and breaks the
  "one token" rule). `IVerificationToken` (verified `lib/public/Security/VerificationToken/`) binds
  tokens to a user, but it is designed for login-time verification and its storage and lifetime
  behaviour need checking first (to verify). Kept as a fallback.
- **Security note**: This is a change to access control. The checklist already asks for security-team
  review. Record it in the PR.

## R7. First decision wins (FR-020, edge case: two deciders at the same moment)

- **Decision**: Decide inside a DB transaction with a conditional update:
  `UPDATE ... SET state = :decided WHERE id = :id AND state = 'pending'`, and proceed only if one row
  changed. Create the share inside the same transaction. If share creation is refused (FR-023), roll
  back so the request returns to `pending`.
- **Rationale**: Portable across SQLite, MySQL/MariaDB and PostgreSQL, which Nextcloud supports. Row
  locks (`forUpdate()`) are not reliable on SQLite, so they are not the primary guard.
- **Alternatives**: Application-level mutex (rejected: does not hold across processes).

## R8. Creating shares on behalf of the owner (FR-022, SC-006)

- **Decision**: Create shares with `IManager::createShare` (verified `IManager.php:32`), with the
  owner as the sharer and owner (verify the setter names on `IShare`), so the share appears in the
  owner's Sharing tab and is revocable there. Upgrades (FR-010) call `updateShare` on the requester's
  existing share and never create a second one.
- **Rationale**: Reuses existing share policy checks (expiry, password, group restrictions) and
  satisfies FR-023 by letting `createShare` enforce them.
- **Failure handling**: Catch the share-policy exceptions thrown by `createShare` (to verify the
  exact class list in `lib/public/Share/Exceptions/`) and map them to a decider-facing message. The
  request stays pending.

## R9. Share types per requester (FR-022)

- **Decision**: local user → `SHARE_TYPE_USER`; email requester → `SHARE_TYPE_EMAIL` (provided by the
  `sharebymail` app, verified `apps/sharebymail/lib/ShareByMailProvider.php`); Federated Cloud ID →
  `SHARE_TYPE_REMOTE` (provided by `federatedfilesharing`, verified `FederatedShareProvider.php`).
- **Rationale**: Uses existing providers. Email requests are offered only when `sharebymail` is enabled,
  and federated requests only when `federatedfilesharing` is enabled. Both are checked when the form
  renders.
- **Alternatives**: Creating a bespoke share type (rejected: spec says the share is "not changed in
  kind", and it would need changes across providers).

## R10. Federated Cloud ID validation and approval (FR-011, FR-022, FR-025)

- **Decision**: Validate with `ICloudIdManager::isValidCloudId` (verified
  `lib/public/Federation/ICloudIdManager.php:49`) and resolve with `resolveCloudId`. Store the
  resolved display name and avatar once, at submission (FR-025). On approval, create the remote share
  with `SHARE_TYPE_REMOTE`.
- **Precedent**: `MountPublicLinkController::askForFederatedShare` (verified
  `apps/federatedfilesharing/lib/Controller/MountPublicLinkController.php:142`) already sends a
  federated-share request to a remote server's `createFederatedShare` endpoint, and handles failures
  with user-facing messages.

## R11. Private-network lookups without the global setting (FR-026, A-4, SC-007)

- **Decision**: Add an admin allowlist of server hosts (app config key, see `contracts/admin-config.md`).
  Only for a host on that list, the lookup client sets the per-request option
  `nextcloud.allow_local_address = true`. All other private addresses stay refused.
- **Verified facts**: `lib/private/Http/Client/Client.php:51` reads a per-request
  `nextcloud.allow_local_address`. `isLocalAddressAllowed` (line 200) honours it without the global
  `allow_local_remote_servers` flag. Setting it also disables the redirect host check
  (`addRedirectHostCheck`, line 57-59).
- **Required mitigation**: Because the redirect check is skipped, the lookup must not follow redirects
  to other hosts (`allow_redirects` off), and the resolved host must match the allowlist exactly.
  Otherwise an allowlisted server could redirect the lookup to any internal address (server-side
  request forgery). Security-team review is mandatory (A-4).
- **Rejected**: Enabling `allow_local_remote_servers` (spec explicitly forbids it for this purpose).

## R12. Out-of-office fallback to last modifier (FR-015)

- **Decision**: `IAvailabilityCoordinator::isEnabled()` and `getCurrentOutOfOfficeData(IUser)` with
  `isInEffect` (all verified in `lib/public/User/IAvailabilityCoordinator.php`) decide whether the
  owner is away. If so, the last user who modified the item also becomes a decider.
- **Open point (to verify)**: No public API that returns "last modified by" for a node was found.
  Candidate sources are the Activity records for file changes (`OCP\Activity` manager) or the file
  version history. The implementation must pick one and cover it with a test. If neither is reliable,
  record the gap in the PR and in `plan.md` rather than guessing.

## R13. Public request page rate limits and brute-force protection (FR-013)

- **Decision**: Submission: `#[AnonRateLimit(limit: 20, period: 3600)]` per IP (FR-013, SC-008) and
  `#[BruteForceProtection]` on submit. Page and thumbnail lookups: `#[AnonRateLimit]` per IP at
  120 per hour (decision; the spec gives no number). Security-team review (A-5).
- **Verified**: `ARateLimit` takes `(int $limit, int $period)` (`lib/public/AppFramework/Http/Attribute/ARateLimit.php:26`);
  `AnonRateLimit`, `UserRateLimit` and `BruteForceProtection` attributes exist; `ILimiter` is public
  (`lib/public/Security/RateLimiting/ILimiter.php`).

## R14. Public pages and email decision pages (FR-003, FR-018, SC-003)

- **Decision**: Use `#[PublicPage]` and `#[NoCSRFRequired]` controllers returning `TemplateResponse`s
  on the guest layout (`core/templates/layout.guest.php` verified). Email decision links open a
  confirmation page (GET, no state change), and the decision is committed by a POST. This stops
  mail scanners and link previewers from approving requests.
- **Verified**: `ShareController` uses the same `#[PublicPage]` + `#[NoCSRFRequired]` pattern
  (`apps/files_sharing/lib/Controller/ShareController.php:94-96`). The POST form carries the
  HMAC and no CSRF token is needed because the HMAC binds the action.
- **Phone-sized layout**: server-rendered forms need no JavaScript, which meets SC-003.

## R15. Notifications to deciders and requesters (FR-016, FR-024)

- **Decision**: New `INotifier` in `apps/files_sharing/lib/AccessRequest/Notification/`, following the
  existing `apps/files_sharing/lib/Notification/Notifier.php` pattern. Deciders' notifications are
  dismissed on the first decision or on withdrawal (FR-020, FR-033). To verify: the dismiss call on
  `INotificationManager`.

## R16. Email (FR-016, FR-024, FR-029)

- **Decision**: Send through `OCP\Mail\IMailer` (verified `lib/public/Mail/IMailer.php:41`), from an
  `AccessRequestMailer` that follows the `ShareByMailProvider::sendEmail` pattern. Emails: deciders
  (request), requester (confirmation with status link, decision, expiry, auto-approval with the share
  link).

## R17. Activity and audit (FR-036)

- **Decision**: Activity: a new provider in `apps/files_sharing/lib/Activity/Providers/` (registered in
  `info.xml`'s `<activity>` section, as the existing ones are), plus a setting class under
  `Activity/Settings/`. Audit: dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` with an operation
  id in the form `app.entity.action`, e.g. `files_sharing.access_request.created`. The regex in the
  event constructor is verified (`lib/public/Log/Audit/CriticalActionPerformedEvent.php`).
- **Rationale**: Existing providers are the precedent for Activity; the audit operation id format is
  already defined by the public API since 36.0.0.

## R18. Thumbnails (FR-002, 256 px)

- **Decision**: Use `OCP\IPreview` for a 256×256 preview of the owner's node. The public thumbnail
  endpoint returns the type icon (no image) when no preview exists. To verify: the `IPreview` method
  and its size arguments.
- **Rationale**: Reuses the preview pipeline; no new image code.

## R19. Expiry (FR-032, FR-040)

- **Decision**: A `TimedJob` (hourly) registered in `info.xml` `<background-jobs>`, following
  `ExpireSharesJob`. Pending requests older than the configured expiry (1–90 days, default 30) become
  `expired`, and the requester is emailed.
- **Verified**: `ExpireSharesJob` and `SharesReminderJob` are the precedent in
  `apps/files_sharing/lib/`.

## R20. Login page link (FR-004)

- **Decision**: An `IAlternativeLoginProvider` in `apps/files_sharing` provides an `IAlternativeLogin`
  whose link points to the public request page for the item in the login request. The item ID is
  read from the `redirect_url` query parameter of the login request (to verify how the provider gets
  the request).
- **Verified**: `lib/public/Authentication/IAlternativeLoginProvider.php` and
  `IAlternativeLogin` (`getLabel`, `getLink`, `getClass`, `load`) exist, and `LoginController` maps
  them into `alt_login` (`core/Controller/LoginController.php:189`).
- **Open point**: `IAlternativeLogin` renders as a button-like entry. The spec asks for a text link
  ("Don't have an account here? Request access"). If the label or styling does not fit, the template
  change goes to `core/templates/login.php` as a separate small PR. To verify on a live instance.

## R21. Admin settings and config (FR-038–FR-040)

- **Decision**: Store settings in app config through `ConfigLexicon` (verified pattern in
  `apps/files_sharing/lib/Config/ConfigLexicon.php:36-45`): master switch, guest channel, federated
  channel, auto-approve channel, expiry days, approved-server allowlist. Add an admin section for
  them. To verify: how another app registers an admin section (the current `info.xml` registers only
  `<personal>`; the sharing admin form lives in `apps/settings/lib/Settings/Admin/Sharing.php`).
- **Default values** (decided here): master switch on, all three channels on, expiry 30 days,
  allowlist empty. Empty allowlist means private-network federated lookups are refused by default.

## R22. Migrations and new PHP files (AGENTS.md)

- **Decision**: Database tables via a `Version36000Date<timestamp>.php` migration in
  `apps/files_sharing/lib/Migration/`. Precedent: `Version32000Date20251017081948.php` (verified).
  Every new PHP file gets the SPDX header and is checked with `build/autoloaderchecker.sh`.

## R23. Group folders and external storage (FR-006)

- **Decision**: Treat an item as "ask the folder administrator" when its mount is a group folder or
  external storage. Detect it through the mount type (`IMountPoint::getMountType`, verified
  `lib/public/Files/Mount/IMountPoint.php:114`).
- **Open point (to verify)**: The group folders app is not in this repository (verified: `apps/` has no
  `groupfolders`). The exact mount-type string it uses must be confirmed. If the check cannot be made
  reliable, FR-006 is covered by the external-storage check alone, and that gap is recorded in the PR.

## R24. Frontend

- **Decision**: Vue 3.5 with `@nextcloud/vue` 9 (verified in `package.json`), built by Vite
  (`npm run build`). The request card (Files not-found view), the sidebar "Requests" section (through
  the existing `files_sharing_tab` registration in `LoadSidebarListener`), and the admin form are Vue
  components. Public, status and decision pages are server-rendered (R14).
- **Tests**: Vitest (`npm test`, verified in `package.json`). Playwright e2e (`npm run playwright`).
- **Entry-point convention** (T003, from the root `vite.config.ts`; `apps/files_sharing` has no vite config
  of its own): one `modules` map keyed by app id. Each entry is `name: resolve(import.meta.dirname,
  'apps/<app>/src', '<file>')`. Output is `dist/<appId>-<name>.mjs` (plus `.css` when present).
  Server code loads it with `Util::addScript('files_sharing', '<name>')`.
- **Admin settings bundle**: add `'settings-admin-access-requests': resolve(import.meta.dirname,
  'apps/files_sharing/src/settings', 'access-requests-admin.ts')` to the `files_sharing` block. Output is
  `dist/files_sharing-settings-admin-access-requests.mjs`. It is loaded from the section class in
  `lib/Settings/` (T100). Pattern: `dav` `settings-admin-caldav`.
- **Sidebar Requests**: no new entry. It joins the existing `files_sharing_tab` bundle
  (`dist/files_sharing-files_sharing_tab.mjs`, source `files-sidebar.ts`).
- **Commit impact**: `dist/` is tracked in git (1378 files), so a new bundle means rebuilding and committing
  `dist/` output. Check that the diff contains only the new files and the expected changed chunks.

## R25. Testing commands

- **Decision**: PHPUnit through `NOCOVERAGE=0 ./autotest.sh sqlite apps/files_sharing/tests/...` and
  `pgsql` as the second database (AGENTS.md; `autotest.sh` verified). Unit tests for pure logic
  (matching, HMAC, state transitions, decider set). Integration tests for share creation and the
  decision race. Playwright for the end-to-end flows in `quickstart.md`.

## R26. Group and team shares as deciders

- **Decision**: Resolved through `IManager::getUsersForShare` (R5). Group-membership changes after
  request creation are picked up at decision time, because deciders are re-evaluated then (FR-014).

## Open items carried into implementation

1. R4: the exact path argument for a global `getByIdInPath` lookup.
   - Signature: `IRootFolder::getByIdInPath(int $id, string $path): array` of `Node[]` (`lib/public/Files/IRootFolder.php:47`, impl `lib/private/Files/Node/Root.php:393`).
   - Path: `/<uid>/files` scopes to one user (`Root.php:396-397`, as `View.php:1866` does). An empty path `''` has no user, so it is the global form (`Root.php:398-400`, `SetupManager.php:478-488`).
   - Several nodes: yes, one per mount that reaches the id (`Root.php:430-470`). File ids are unique in the filecache, so all results sit in one storage and share one owner.
   - Owner: `$node->getOwner()` (`lib/private/Files/Node/Node.php:373`), from `storage->getOwner($path)` (`Root.php:476-490`). It is `null` when the storage returns `false` (external storage). Take it from the node's storage, never from the lookup's user.
   - Caveat: with `''` and no loaded mounts, `Root.php:436-446` filters to the session user's mounts. A logged-in visitor without access can then get `[]`. Run the lookup without a session user.
   - **Decision (revised)**: the owner comes from the mount cache's home mount (`/<uid>/`), and the lookup is `getByIdInPath($id, '/<owner>/files')`. Results whose path is not `/<owner>/files/...` are rejected (trash and app data). External mounts are rejected (R23). Items with no home mount fall back to `''` for the external check only (tasks.md, decision 42).
2. R6: confirm `ICrypto::calculateHMAC` argument order and whether the instance secret is used when
   no password is given.
   - Signature: `calculateHMAC(string $message, string $password = ''): string` (`lib/public/Security/ICrypto.php:31-35`). Message comes first, password second.
   - Impl (`lib/private/Security/Crypto.php:45-61`): an empty password falls back to `config.php` `secret` (`Crypto.php:51-53`). The key is `sha512(password . 'a')`, then SHA-512 HMAC.
   - Caveat: if `secret` is unset, the key is empty. Nextcloud always sets it at install, so the implementation may rely on it.
   - `IVerificationToken` (`create`/`check`/`delete`, user-bound, `lib/public/Security/VerificationToken/IVerificationToken.php:30-42`) is per-token and server-side, so it needs one stored row per decider link. Not suited. **Decision**: keep HMAC with the default secret.
3. R12: the source of "last modified by".
   - Activity: no publisher for `changed_by` exists in this checkout. There is no `apps/activity`. Only the consumer side exists (`apps/files/lib/Activity/Provider.php:97`).
   - Versions: `apps/files_versions/lib/Listener/VersionAuthorListener.php` writes the author to the latest existing revision on `NodeWrittenEvent`. That is not necessarily a new version (`Storage.php:219` decides whether one is created), and the app can be disabled. The value can be stale.
   - **Decision**: no reliable source. Do not implement "last modifier" from either. Owner-away fallback uses the owner plus existing sharers. Record the FR-015 gap in the PR and ask the spec owner.
4. R11: exact `IClient` per-request options to disable redirects, and the lookup endpoint on the remote server (the cloud user API).
   - `nextcloud.allow_local_address` is read per request. `Client.php:51` writes it, and `isLocalAddressAllowed` (`Client.php:199-206`) honours it without the global flag. Research line 200 is the `if` inside that method, not the read.
   - When it is `false`, `addRedirectHostCheck` (`Client.php:57-59`, `:223`) re-checks every redirect host. When it is `true`, that check is skipped and DNS pinning is skipped too (`lib/private/Http/Client/DnsPinMiddleware.php:121`).
   - `'allow_redirects' => false` stops Guzzle following redirects. `addRedirectHostCheck` returns the options unchanged for `false` (`Client.php:230`).
   - Remote user endpoint: none exists in this checkout. `ICloudIdManager::resolveCloudId` only parses locally (`lib/private/Federation/CloudIdManager.php:76`). The only remote endpoints are share (`apps/federatedfilesharing/lib/Notifications.php:338`), shared-secret and OCM. `cloud/user` appears only in `lib/private/OCS/Provider.php`, which is the local route list.
   - **Decision**: no remote user lookup. Store the typed name and use the default avatar (FR-025/A-11). Use `allow_redirects => false` and the exact allowlist host for any lookup that sets `allow_local_address`.
5. R20: whether `IAlternativeLogin` can render the required text link.
   - `IAlternativeLoginProvider::getAlternativeLogins(): array` takes no request argument. The provider gets `IRequest` through DI. `IAlternativeLogin` has `getLabel/getLink/getClass/load` (`lib/public/Authentication/IAlternativeLogin.php:21-41`).
   - Mapping: `core/Controller/LoginController.php:189-196`. Rendering: `core/src/views/Login.vue:146-158`, each entry as `NcButton variant="secondary" wide role="link"`. Correction: `core/templates/login.php` does not render `alt_login`.
   - Item ID: `IRequest::getParam('redirect_url')` (`lib/public/IRequest.php:147`). The login page sends it as `loginRedirectUrl` (`LoginController.php:157-160`). Parse `/f/(\d+)` from it (verify on a live instance).
   - **Decision**: use the provider. It can show a secondary button labelled "Request access". It cannot render the "Don't have an account here?" prose or a text-link style. If the text link is required, make a separate small `Login.vue` PR.
6. R23: the group-folder mount-type string.
   - Group folders are not in this repo (no `apps/groupfolders`). No group-folder mount type is verifiable here. Only the storage root prefix `__groupfolders` appears (`lib/private/Files/SetupManager.php:481`, `Cache/LocalRootScanner.php:54`).
   - Verified `getMountType()` values: `'external'` or `'external-session'` (`apps/files_external/lib/Config/ExternalMountPoint.php:30-32`), and `'shared'` (`apps/files_sharing/lib/SharedMount.php:186-188`). `'group'` is `MountConfig::MOUNT_TYPE_GROUP` (`apps/files_external/lib/MountConfig.php:21`), a config scope, not a mount type. Do not match it.
   - **Decision**: external storage = `in_array($mount->getMountType(), ['external', 'external-session'], true)`. Group folders are not detectable reliably from this repo. Record that gap in the PR. FR-006 is covered for external storage only.
7. R21: the admin-section registration pattern.
   - Registration: `<settings><admin>Class</admin></settings>` in `info.xml` (parsed at `lib/private/App/InfoParser.php:112-114`). Example: `apps/dav/appinfo/info.xml:86-90`. Class: `OCP\Settings\ISettings` (`lib/public/Settings/ISettings.php:20-36`: `getForm(): TemplateResponse`, `getSection(): ?string`, `getPriority(): int` in 0-100). Use `IDelegatedSettings` only if delegation is needed (`lib/public/Settings/IDelegatedSettings.php:15`).
   - Section id: reuse `sharing` (`apps/settings/lib/Sections/Admin/Sharing.php:30-31` `getID()`; `apps/settings/lib/Settings/Admin/Sharing.php:106-108`). A new section would need `<admin-section>` plus `IIconSection`, which is not needed.
   - **Decision**: `<admin>OCA\Files_Sharing\Settings\Admin\AccessRequests</admin>` with `getSection(): 'sharing'`. Add it next to the existing `<personal>` in `apps/files_sharing/appinfo/info.xml:59-61`.
