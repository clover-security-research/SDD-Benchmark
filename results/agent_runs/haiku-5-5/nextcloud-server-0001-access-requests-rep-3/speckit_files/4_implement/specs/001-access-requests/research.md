# Research: Access Requests for Files and Folders

**Feature**: `001-access-requests` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Every decision below was taken without a human reviewer (see Plan, "Autonomous decisions"). Items marked **Spike** must be confirmed in code before the matching task starts.

## 1. Where the feature lives

- **Decision**: New bundled app `files_access_requests` (namespace `OCA\FilesAccessRequests`) holds the entities, controllers, jobs, notifier, mail, activity provider and rules. Small hooks are added to existing code: the not-found branch of `apps/files`, the login page in `core`, and the sidebar tab registration in `apps/files_sharing`.
- **Rationale**: The feature spans several subsystems. A separate app keeps the data model, background jobs and tests in one place. The spec excludes "a separate request inbox app", which means a new app with no inbox UI is still allowed. Core stays limited to the login link.
- **Alternatives considered**:
  - Put everything in `apps/files_sharing`: rejected because that app is already large and the feature adds its own tables, jobs and public pages.
  - Put everything in `core`: rejected because it would couple core to notifications, mail and federation behaviour, and would not be releasable on its own.

## 2. `/f/` entry point and the "not found" dead end

- **Finding**: `apps/files/lib/Controller/ViewController.php::showFile()` catches `NotFoundException` and redirects to `files.view.indexViewFileid`. `index()` then renders the Files UI, and the "not found" state is shown client-side.
- **Decision**: Keep the redirect. When the item is not visible to the viewer, the Files UI calls the new API `GET /items/{fileId}` and shows the request card. The server decides visibility (see section 6); the client only renders what the API returns.
- **Rationale**: The redirect path is shared by all `/f/` links. Reusing it keeps existing links working (FR-003).
- **Alternatives considered**: Render the card server-side in `showFile()`. Rejected: the card needs Vue components and a logged-in sidebar context, and the redirect already has an insertion point on the client.

## 3. Share creation for each requester type

- **Finding**: `OCP\Share\IShare` defines `TYPE_USER=0`, `TYPE_EMAIL=4`, `TYPE_REMOTE=6`. `apps/sharebymail` provides the email provider. `apps/federatedfilesharing` provides `FederatedShareProvider`. Both are reached through `OCP\Share\IManager::createShare()`.
- **Decision**: Create every share through `IManager::createShare()` with `sharedBy` and `shareOwner` set to the item owner (FR-026). Permissions come from `OCP\Constants::PERMISSION_*`: View = READ, Edit = READ|UPDATE (files) or READ|UPDATE|CREATE|DELETE (folders), Edit & share = Edit|SHARE.
- **Upgrade (US3)**: Use `IManager::updateShare()` on the existing share. Do not create a second share (FR-010).
- **Rationale**: Going through the manager runs the existing expiry, password and group policies (FR-027) with no extra code.
- **Alternatives considered**: Write `oc_share` rows directly. Rejected because it would skip those policies and the share events.

## 4. Notifications, email and activity

- **Finding**: `OCP\Notification\IManager` and `INotifier` (with `IDismissableNotifier`) are in `lib/public/Notification`. `OCP\Mail\IMailer` and `IEMailTemplate` are in `lib/public/Mail`. `OCP\Activity\IManager` and `IProvider` are in `lib/public/Activity`. The `apps/activity` app is **not** in this checkout; it is a separate app.
- **Decision**:
  - Notifications through `IManager` with a notifier in the new app. Dismiss by marking notifications processed when the request is decided, withdrawn or expired (FR-037).
  - Emails through `IMailer` with `IEMailTemplate`, so they follow the instance's mail channel (FR-044).
  - Activity: this app ships an `IProvider` and publishes events through `OCP\Activity\IManager`. Rendering in the Activity stream depends on the external app.
- **Risk**: SC-009 and FR-023 require Activity entries. In this checkout they can only be published, not verified end to end. Activity must be checked on a live instance that has `activity` enabled.

## 5. Audit log

- **Finding**: The audit log is `apps/admin_audit`. Its `IAuditLogger` extends `Psr\Log\LoggerInterface`, and admin_audit actions are registered as event listeners.
- **Decision**: Write audit entries with `IAuditLogger` at the decision, withdrawal, expiry and rule-change points, with the fields listed in FR-023 and SC-009.
- **Rationale**: This reuses the existing audit sink and needs no new log format.

## 6. Out-of-office and last-modifier deciders (FR-016)

- **Finding**: `OCP\User\IAvailabilityCoordinator::getCurrentOutOfOfficeData()` and `isInEffect()` expose the owner's out-of-office state. The `OutOfOffice*Event` classes are in `lib/public/User/Events`.
- **Decision**: When the owner is out of office, add the last modifier of the item as a decider. Get the last modifier from the activity or versions data for the file. If it cannot be determined, notify only the owner and share-permission holders (spec edge case).
- **Spike (blocking for FR-016 only)**: Confirm which source reliably records the last modifier of a file in this codebase (Activity `file_changed` events, `files_versions`, or none). If there is no reliable source, record FR-016 as partially deferred and do not invent a source.
- **Spike result (T038, 2026-12-24)**: No reliable last-modifier source exists in this checkout. `apps/files` has the `file_changed` activity setting and filters, but the events are published and rendered by the external `activity` app, which is not in this checkout, so no author is stored here. `files_versions` keeps versions per file without a usable author for this purpose. The out-of-office branch is therefore not implemented. `DeciderResolver` returns the owner and share-permission holders only, which is the fallback of the spec edge case. FR-016 stays partially deferred until a source is confirmed (plan.md decision 7).

## 7. Federated requester name and avatar (FR-038 to FR-040)

- **Finding**:
  - `lib/private/Federation/CloudIdManager.php` already caches display names (`getDisplayNameFromContact`, 15-minute cache).
  - `lib/private/Http/Client/Client.php` checks local addresses through `preventLocalAddress()` and `isLocalAddressAllowed()`. `isLocalAddressAllowed()` reads a per-request `nextcloud.allow_local_address` option before the instance-wide `allow_local_remote_servers` switch. Passing that option per request is therefore possible without changing the instance setting.
- **Decision**: Use `IClientService` with the per-request `nextcloud.allow_local_address` option for the single name/avatar fetch only. Timeouts, an avatar size limit and no redirects are enforced in the fetch code.
- **Risk (release blocker)**: The per-request option allows every local address, including loopback, link-local and cloud metadata addresses (for example 169.254.169.254). The spec requires that only private and site-local networks be reachable. A custom address check is required before the fetch: allow RFC 1918 and site-local ranges, and deny loopback, link-local, multicast and unspecified addresses. This is the SSRF item the spec already lists for security review.
- **Spike**: Confirm which discovery endpoint the existing federated share flow uses for name and avatar (OCM discovery in `apps/cloud_federation_api` / `apps/federatedfilesharing/lib/OCM`), and reuse it rather than inventing a new one.
- **Spike result (T064, 2026-12-24)**: The existing federated flow in this checkout has no endpoint that returns a remote user's display name or avatar without a login. `CloudIdManager::getDisplayNameFromContact()` only reads local address books, and OCM discovery (`cloud_federation_api`) returns provider metadata, not profile data. `FederatedIdentityService` therefore fetches the avatar from the remote's public avatar route (`{remote}/index.php/avatar/{user}/128`) through the address check and size limit, and keeps the Cloud ID as the name (FR-040). FR-038 (name from the remote) is not met yet. Confirm the avatar route and the name source in the security review (plan.md R1).

## 8. Anonymous rate limit (FR-014)

- **Finding**: `#[AnonRateLimit(limit, period)]` and `#[UserRateLimit]` are in `lib/public/AppFramework/Http/Attribute`. `apps/profile` and `apps/sharing` already use them.
- **Decision**: `#[AnonRateLimit(limit: 20, period: 3600)]` on the anonymous and cross-server submission endpoint. The limit is per client IP. The spec says "per address", which could also mean per requester email; per-IP is chosen because it is enforced before any input is trusted, and an email-keyed limit would be trivially bypassed by changing the address.

## 9. Login page link (FR-004)

- **Finding**: `core/Controller/LoginController.php::showLoginForm()` receives `redirect_url`, validates it, and passes it to the template as the `loginRedirectUrl` initial state.
- **Decision**: Parse the validated redirect for the `/f/{fileId}` form in the login controller and pass the request URL to the login template. The link is shown only when the redirect is an item link.

## 10. Card and public page wiring (AGENTS.md: all contexts)

- **Finding**: Sidebar tabs and sections are registered in `apps/files_sharing/src/files-sidebar.ts` and `apps/comments/src/files-sidebar.ts`, which is the pattern to follow.
- **Decision**: The default authenticated view (Files card and sidebar Requests section) and the public request page (anonymous) are wired. Smart Picker and reference widgets are out of scope for 36 and are not wired. This is a stated scope decision and must be confirmed by the reviewer.

## 11. Constitution

- **Finding**: `.specify/memory/constitution.md` is still the unfilled template (placeholders such as `[PRINCIPLE_1_NAME]`).
- **Decision**: No constitution gates can be evaluated. The gates used instead are the repository rules in `AGENTS.md` (tests for every logic change, SPDX headers, `Assisted-by` trailer, no `Signed-off-by`, `build/autoloaderchecker.sh` for new PHP files, focused PRs, live-instance validation).
