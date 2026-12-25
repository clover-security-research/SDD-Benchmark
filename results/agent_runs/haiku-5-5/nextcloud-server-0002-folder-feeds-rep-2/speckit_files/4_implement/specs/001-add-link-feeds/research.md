# Research: Add from Link and Folder Feeds

**Feature**: `001-add-link-feeds` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Research was done by reading this checkout (Nextcloud 36.0.0 dev, `version.php`). Each item lists the decision, why, and what was rejected. Items marked **verify** were not confirmed by reading the full code path and must be checked before the task that depends on them starts.

## 1. Where the feature lives

- **Decision**: a new bundled app `apps/files_feeds` (namespace `OCA\FilesFeeds`, category `files`), registered in `core/shipped.json`.
- **Rationale**: the feature spans storage, HTTP, scheduling, sharing events, notifications, Activity, admin settings and a public endpoint. Keeping it in its own app keeps the change set focused and matches precedent such as `files_reminders` and `files_versions`. The Files app only gets an extension point, not new domain code.
- **Alternatives considered**: putting the code in `apps/files` (rejected: it would grow the core Files app with unrelated scheduling and HTTP code); a separate repository (rejected: AGENTS.md scope covers bundled apps in this repo).
- **Open point**: `AGENTS.md` names the bundled apps in scope but not new ones. Flagged in plan.md for the contributor.

## 2. Outbound HTTP and the local-address rule

- **Decision**: use `OCP\Http\Client\IClientService` for downloads. Do **not** use `OCP\Security\IRemoteHostValidator` for the feed check, and do not change `allow_local_remote_servers`. The feed's own `AddressRules` service decides whether a private address is allowed, using the administrator's internal host list. When it allows a request, it passes the per-request option `nextcloud.allow_local_address = true`.
- **Rationale**: FR-038 forbids changing the global setting. `lib/private/Http/Client/Client.php` already supports the per-request option (`isLocalAddressAllowed`, lines 199–206).
- **Decision (redirects)**: send every download with `allow_redirects => false` and follow redirects in the feed code, up to five hops. Re-run `AddressRules` on each hop and drop sign-in headers unless the host is the original host.
- **Rationale**: `Client::addRedirectHostCheck` and `preventLocalAddress` return early when `allow_local_address` is set (`Client.php` lines 223–240 and 208–221). With the per-request option set, Guzzle's redirect check would stop checking redirect targets, which violates FR-036 and FR-033.
- **Decision (DNS)**: rely on `DnsPinMiddleware`, which `ClientService` already pushes onto the handler stack (`lib/private/Http/Client/ClientService.php:48`). **Verify** that it does not reject internal hosts that are on the allow list.
- **Alternatives considered**: a bespoke cURL client (rejected: loses proxy, certificate and user-agent handling that `IClientService` gives); `allow_local_remote_servers` globally (rejected by FR-038).

## 3. Scheduling and parallel runs

- **Decision**: one `TimedJob` (`OCA\FilesFeeds\BackgroundJob\DispatchDueFeeds`) runs every 5 minutes. It selects due feeds and queues one `QueuedJob` per run (`OCA\FilesFeeds\BackgroundJob\RunFeed`, argument = feed ID). The run job implements `IParallelAwareJob` and calls `setAllowParallelRuns(true)` so feeds can overlap (FR-021).
- **Rationale**: `lib/public/BackgroundJob/` provides `TimedJob`, `QueuedJob`, `IJobList` and `IParallelAwareJob` (`@since 27.0.0`). A queued job per run keeps a slow download from blocking the dispatcher.
- **Per-feed single run (FR-020)**: a compare-and-set on the feed row (`run_state`, `run_queued`). A trigger or Run now during a run sets `run_queued` once; the finishing run re-queues itself once when the flag is set.
- **Decision on SC-002 / SC-003**: the 5-minute granularity is an implementation detail (spec Assumptions). SC-003 (trigger run starts within one minute) depends on the instance's background job cadence. Nextcloud's default cron is 5 minutes, so the plan documents that SC-003 needs a cron interval of one minute or less. This is a real tension and is recorded as a risk.
- **Alternatives considered**: running the download inline in the trigger request (rejected: multi-gigabyte downloads would hold the HTTP request open); a custom daemon (rejected: not how Nextcloud runs work).

## 4. Trigger endpoint

- **Decision**: a non-OCS controller route `POST /index.php/apps/files_feeds/trigger/{feedId}` annotated `#[PublicPage]`, `#[NoCSRFRequired]`, and with no session required. Validation order: rate limit by feed ID, feed exists and is not paused, signature (if the feed has a secret), body parse and types, address rules and budget. Respond `202` with `status: queued`.
- **Rate limit**: `OCP\Security\RateLimiting\ILimiter::registerAnonRequest()` keyed on the feed ID, limit 30 per 60 seconds (FR-027). Applied before the signature check so that guessing signatures is limited too.
- **Signature**: HMAC-SHA256 of the raw body with the feed's signing secret, sent in header `X-Feed-Signature: sha256=<hex>`. Compared with `hash_equals`. The HMAC helper `OCP\Security\ICrypto::calculateHMAC()` is available, but the raw secret is needed to verify, so the secret is stored encrypted and decrypted with `ICrypto::decrypt()` for verification.
- **Feed ID in the URL**: the spec's assumption accepts sequential IDs. v1 follows the spec. A random trigger token is listed as a follow-up, not built now.
- **Alternatives considered**: an OCS route (rejected: OCS requires an authenticated or `ocs-apirequest` context, and build systems must not need a Nextcloud account).

## 5. Storing sign-in details and signing secrets

- **Decision**: store password, token and signing secret encrypted with `OCP\Security\ICrypto` in `files_feeds_feeds`. They are never returned by any API. Responses expose only `auth_type`, `has_secret` booleans and the host.
- **Rationale**: FR-031 and SC-008 require that they never reappear. `ICrypto` is the platform encryption service.

## 6. Writing the file and versions

- **Decision**: stream the response into a temporary file from `OCP\ITempManager`, counting bytes and aborting at the administrator's maximum (FR-004). Only after a successful download, and only if the content hash differs from the last successful run, write the content into the existing node with `putContent` as the folder owner. Overwriting an existing node keeps its file ID, name, location and shares, and `files_versions` records the previous content.
- **Verify**: that `files_versions` creates the version on overwrite for a feed-owned write (it should, via the write event), and that the content-hash comparison uses the last stored hash, not a re-download.
- **Rationale**: the file ID and shares stay stable (FR-014, SC-004). A temp file means a large download never sits in memory.
- **Quota**: writes go through the owner's storage, so quota is enforced (FR-039). A quota failure fails the run and keeps the old file.
- **Name collisions (FR-003)**: the add-from-link path uses the existing `name (2).ext` logic in the Files app/`IRootFolder` (verify the helper name during implementation; do not re-implement it, per AGENTS.md).

## 7. Creator lifecycle and events

- **Decision**: subscribe to:
  - `OCP\Share\Events\ShareDeletedEvent`: pause feeds whose creator lost the folder share (FR-046).
  - `OCP\User\Events\UserChangedEvent` (enabled flag) and `OCP\User\Events\UserDeletedEvent`: pause on disable, hand over to the folder owner on delete (FR-046, FR-047).
  - `OCP\Files\Events\Node\NodeDeletedEvent` and the Files_Trashbin event (`OCA\Files_Trashbin\Events\NodeDeletedEvent`): delete the feed when its file leaves the folder (FR-042). **Verify** which of the two fires for a trash move.
- **Permission downgrade**: `lib/public/Share/Events/` has no share-updated event (checked). Upload permission removal therefore cannot be caught by an event alone. Decision: every run and every trigger re-checks the creator's upload permission on the folder before any download and pauses the feed if it is gone. This check is the authoritative guard (SC-005); events give the prompt notification.
- **Rationale**: the run-time check is the permission check before the operation, which AGENTS.md requires.

## 8. Activity, notifications and audit

- **Activity**: `OCP\Activity\IManager` with an app provider and `ActivitySettings`, publishing link-added, feed-created/edited/paused/resumed/deleted and feed-updated-file events on the folder.
- **Notifications**: `OCP\Notification\IManager` with an `INotifier` implementation for budget reached, failure, and pause (FR-018, FR-046, FR-049).
- **Admin audit**: `apps/admin_audit` already writes an audit file via `IAuditLogger` and event listeners (`apps/admin_audit/lib/Listener/`). **Verify** the listener pattern before implementation. Preferred path: publish app events that admin_audit already listens to, rather than calling `IAuditLogger` directly, so files_feeds does not hard-depend on admin_audit.
- **Sign-in in audit**: "sign-in changed" is logged without values (FR-056).

## 9. Administration settings

- **Decision**: `OCP\Settings\IDeclarativeSettingsForm` (admin section under Files) with the types in `OCP\Settings\DeclarativeSettingsTypes`: checkboxes for "Allow add from link" and "Allow feeds", a multi-line text for internal hosts, number inputs for max file size (MB) and daily budget (GB), and a select for minimum interval.
- **Rationale**: the form type is already in `lib/public/Settings/` (`DeclarativeSettingsTypes.php` lists `CHECKBOX`, `TEXT`, `NUMBER`, `SELECT`, `MULTI_CHECKBOX`). It avoids a custom admin page.
- **Verify**: that the declarative form supports multi-line text. If not, use a textarea-like text field with newline separation or fall back to a plain `ISettings`.

## 10. Default enabled for Nextcloud 36 (FR-054)

- **Decision**: add `files_feeds` to `shippedApps` and `defaultEnabled` in `core/shipped.json`, as `files_reminders` is listed.
- **Verify**: the difference between `defaultEnabled` and `alwaysEnabled` before editing.

## 11. Frontend: New menu and Feeds tab

- **New menu**: `addNewFileMenuEntry` from `@nextcloud/files` (used by `apps/files/src/init.ts`, `apps/files/src/newMenu/`). The entry "Add from link" is registered only when the user has upload permission (`PERMISSION_CREATE`, `lib/public/Constants.php:34`) and the feature is enabled. Public share pages do not load this entry (FR-045).
- **Feeds tab**: the Files app sidebar is built around `LoadSidebar` (`apps/files/lib/Event/LoadSidebar.php`) and `apps/files/src/sidebar/setup.ts`. Older `registerTab` is not present in the current sidebar store. **Verify** the supported tab extension point before implementation. If none exists, the fallback is a folder-level panel the Files app mounts from `LoadAdditionalScriptsEvent`.
- **Stack**: Vue 3.5 (`vue ^3.5.46`), `@nextcloud/vue ^9.15.0`, `@nextcloud/files ^4.1.1`, Vitest (`vitest ^5.0.5`), per `package.json`.

## 12. Team folders and external storage

- **Decision**: hide "Keep this up to date" when the target folder is not a plain user-owned folder (Team folders, external mounts). The check uses the folder's mount type from `OCP\Files\Mount\IMountPoint::getMountType()` (`lib/public/Files/Mount/IMountPoint.php:114`).
- **Verify**: the mount-type values used for Team folders and external storage. Neither `lib/public` nor `lib/private` in this checkout defines a Team folder constant. Probably the mount-type string set by `files_external` and the Teams app.

## 13. Budget

- **Decision**: a `files_feeds_usage` table keyed by (user, UTC date) with an atomic `UPDATE ... SET bytes = bytes + ?` on each run's actual bytes; check remaining budget before start using the expected size (FR-049, spec Edge Cases).
- **Rationale**: atomic update keeps concurrent runs from exceeding the budget. UTC date matches the spec assumption.
- **Retention**: usage rows older than two days are deleted by a `TimedJob` (spec: "kept for a short period only").

## 14. Telemetry (FR-057)

- **Decision**: defer to a later slice. The telemetry opt-in mechanism has not been checked in this checkout.
- **Verify**: whether an existing telemetry API is available to bundled apps. If none, record the metric names in the implementation tasks and leave the reporting for a follow-up.

## Summary of open verifications

| # | Item | Needed for |
|---|------|------------|
| V1 | `DnsPinMiddleware` allows allow-listed internal hosts | Story 6 |
| V2 | `files_versions` creates a version on a feed overwrite | Story 2, SC-004 |
| V3 | Trash move emits `NodeDeletedEvent` (which one) | FR-042 |
| V4 | Sidebar tab extension point for the Feeds tab | Story 2 UI |
| V5 | Mount types for Team folders and external storage | FR-007 |
| V6 | Declarative settings support multi-line text | FR-052 |
| V7 | `defaultEnabled` vs `alwaysEnabled` in `core/shipped.json` | FR-054 |
| V8 | Admin audit listener pattern | FR-056 |
| V9 | Existing `name (2).ext` helper | FR-003 |
| V10 | Telemetry API for bundled apps | FR-057 |

## Verification outcomes

| # | Result |
|---|--------|
| V1 | `lib/private/Http/Client/DnsPinMiddleware.php` (about line 121) skips DNS pinning when `$options['nextcloud']['allow_local_address'] === true`. Allow-listed internal hosts are therefore not rejected by pinning. Not exercised at runtime. |
| V2 | `apps/files_versions` registers listeners for `BeforeNodeWrittenEvent` and `NodeWrittenEvent`, so a version is expected on overwrite. Not exercised at runtime. |
| V3 | Core `NodeDeletedEvent` and `BeforeNodeDeletedEvent` (via `AbstractNodeEvent::getNode`) fire for user deletes. The Trashbin `NodeDeletedEvent` only exposes `getSourcePath()`. Decision: listen to the core events. This departs from the plan's mention of the Trashbin event. |
| V4 | `apps/files/src/global.d.ts` public `ISidebar` omits `registerTab`, so there is no public sidebar-tab API. Decision: a folder action "Feeds" opens a modal instead of a sidebar tab. |
| V5 | `ExternalMountPoint::getMountType` returns `external` or `external-session`; `SharedMount` returns `shared`; the default is `''`. No Team-folder mount-type constant was found. Decision: allow `''` and `shared`, refuse everything else. The Team-folder type is unverified. |
| V6 | `DeclarativeSettingsTypes` has `TEXT` (single line) and no multi-line type. Decision: internal hosts are stored comma-separated. |
| V7 | `core/shipped.json` has `defaultEnabled` and `alwaysEnabled`. Decision: `defaultEnabled`. |
| V8 | `apps/admin_audit` uses per-event `Action` subclasses with `IEventListener`. Not integrated. `files_feeds` dispatches its own audit events; the admin_audit mapping is deferred. |
| V9 | `OCP\Files\Folder::getNonExistingName` exists (`lib/private/Files/Node/Folder.php`, about line 433). Used for `name (2).ext`. |
| V10 | No telemetry API in `lib/public`. FR-057 reporting is deferred; no code was added. |
