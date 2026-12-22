# Research: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

The Technical Context had no open `NEEDS CLARIFICATION` items after inspecting the repository. The design choices below were made without stakeholder input, as instructed. Each records the decision, the rationale and the alternatives considered. Code references are to the current checkout.

---

## R-1 Where the feature lives

- **Decision**: A new shipped app `apps/offboarding` (`OCA\Offboarding`), listed in `core/shipped.json` (`shippedApps`, not `alwaysEnabled`) and whitelisted in `.gitignore`, with frontend entries in the root `vite.config.ts`.
- **Rationale**: The feature owns its own tables, jobs, settings and public endpoint. Shipped apps such as `files_reminders` and `webhook_listeners` show the established layout. Admins can disable it.
- **Alternatives**: Extending `settings` or `files` directly. Rejected because it would couple a large optional feature to core apps and break the "focused PR" rule.

## R-2 Permission model (FR-006)

- **Decision**: One `PlanPermissionService` holds the whole matrix and is called first in every service method (OCS, CLI and jobs all go through services):
  - *Instance admin*: `IGroupManager::isAdmin()`.
  - *Offboarding admin*: the user is in a group authorised for `OCA\Offboarding\Settings\Admin` (an `IDelegatedSettings`). Looked up with `OC\Settings\AuthorizedGroupMapper::findAllClassesForUser()`, the same source `SecurityMiddleware` uses for `#[AuthorizedAdminSetting]`.
  - *Delegated user admin*: `IGroupManager::isDelegatedAdmin()` and the leaver is not an instance admin.
  - *Team lead*: `ISubAdmin::isUserAccessible($actor, $leaver)`, and only when the `team_leads_can_start` setting is on. This is the same rule `provisioning_api` `UsersController::setEnabled()` uses to disable an account (lines ~1746–1760).
  - Leaver is an instance admin → only instance admins. Actor equals leaver → refused.
  - View: leaver, current successor, creator, team leads of the leaver (`isUserAccessible`), offboarding admins, instance admins.
  - Retry: instance admins and offboarding admins.
- Controllers also carry `#[NoAdminRequired]` plus the service check. Admin-only controllers use `#[AuthorizedAdminSetting(settings: Admin::class)]` as defence in depth.
- **Rationale**: This reuses the existing disable rule exactly (spec scenario 1.2). A single service makes the matrix testable as a table-driven unit test.
- **Alternatives**: Checking per controller. Rejected because CLI and jobs would drift from it.

## R-3 Handover preview mount (FR-008 – FR-012)

- **Decision**: `HandoverMountProvider implements IMountProvider` returns, for a user who is the current successor of one or more open plans (`in_handover`/`scheduled`), a mount at `/<successor>/files/<l10n "Handover from %s">`. The mount wraps the leaver's home storage as follows:
  `Jail(root: 'files')` → `PersonalFilterStorage` (hides personal paths: `file_exists`/`stat`/`opendir`/`getDirectoryContent`/`fopen`/`file_get_contents` return not-found for hidden paths) → `PermissionsMask(READ | SHARE)`.
  The matching cache wrapper (`PersonalFilterCache`, a `CacheWrapper`) filters `get`, `getFolderContents*`, `search*` and `searchQuery` results, so unified search and thumbnails cannot reach hidden entries.
  Folder-name collisions in the successor's root get a numeric suffix. Multiple leavers each get their own mount.
- Hidden paths are computed when the mount is set up, from the personal folder file IDs (`PersonalFolderMapper`) resolved to their current paths in the leaver's cache. This follows moves (FR-015, edge case "moved").
- The mount is created only for the successor user ID, so no other account sees it (FR-008).
- **Rationale**: A mount is the only way to reach web, desktop, mobile and WebDAV with one implementation. `Jail`, `PermissionsMask` and `CacheWrapper` are existing, tested building blocks (`lib/private/Files/Storage/Wrapper/*`, `lib/private/Files/Cache/Wrapper/*`).
- **Alternatives**: (a) Auto-created read-only shares from the leaver to the successor. Rejected because they cannot hide sub-paths and would show up as shares in the leaver's UI and in their audit trail. (b) A web-only virtual view. Rejected because it does not reach every client.

## R-4 Deleted files and versions in the preview (FR-009, FR-010)

- **Decision (deleted files)**: A nested read-only mount at `<preview>/<l10n "Deleted files">` (name suffixed if the leaver has a top-level folder of the same name). It wraps the leaver's home storage `Jail(root: 'files_trashbin/files')` → `TrashFilter` → `PermissionsMask(READ)`. Sharing from this sub-mount is not allowed (no SHARE bit) and restore is impossible (read-only). `TrashFilter` hides a trash entry if any of these is true: (1) the entry's file ID or any ancestor ID is a personal folder or a recorded personal trace (R-5); (2) its original location (`oc_files_trash.location` + name) starts with any recorded personal path.
- **Decision (versions)**: Versions are served by the existing Versions sidebar tab / `versions` DAV collection for nodes inside the preview. `files_versions` resolves versions through the node's owner storage (the leaver). Restoring needs update permission, which `PermissionsMask` denies. Because personal files are not reachable through the preview, their versions are not reachable either. An integration test must prove that listing versions of a preview file works and that restore and delete are refused. If the backend turns out to require a home-mount node, the fallback is an `IVersionBackend`-aware `PreviewVersionsController` endpoint in the app, used by a preview-specific sidebar tab.
- **Rationale**: This covers all clients for deleted files, and reuses the existing versions UI.
- **Alternatives**: A custom "Deleted files" view in Files web only. Rejected for the same client-coverage reason as R-3.

## R-5 Identity and traceability of personal folders (FR-010, FR-015, edge cases)

- **Decision**: A personal marking stores the folder's **file ID** (stable across moves and moves to trash) and the plan ID. Each personal folder also keeps a set of **path traces** (`offboarding_personal_trace`): its path when marked, every later path (listener on `NodeRenamedEvent` for the leaver's home), and the file ID of every node deleted from inside it while the plan is open (listener on `BeforeNodeDeletedEvent`). The preview filter and the purge step both use file IDs, ancestor IDs and traces.
- Validation when marking: the node must be a folder in the leaver's home storage (`$node->getStorage()->instanceOfStorage(IHomeStorage::class)` and `$node->getOwner()->getUID() === leaver`), not mounted from a share, group/team folder or external storage (`$node->getMountPoint()` must be the home mount). Otherwise refused (US2 scenario 2).
- Nested personal folders: the size total counts the outermost folders only (edge case "nested").
- **Known limit**: items the leaver deleted *before* the plan existed, from a folder that had a different path at deletion time, cannot be matched. This is documented in the leaver UI ("Deleted files from before this plan may be visible; empty them in Deleted files if needed"). The purge step still removes trash entries whose ancestor is a personal folder ID.
- **Alternatives**: Path-only marking. Rejected because it breaks on rename and leaks after moves.

## R-6 Sharing from the preview (FR-012)

- **Decision**: A listener on `OCP\Share\Events\BeforeShareCreatedEvent` (the manager honours `stopPropagation()` + `setError()`, `lib/private/Share20/Manager.php` ~593) vetoes shares created *by the successor* on nodes reached through a preview mount (`$node->getMountPoint() instanceof HandoverMount`) when:
  - the share type is not `TYPE_USER` or `TYPE_GROUP`, or
  - the node is a folder that contains a personal folder (the recipient's `SharedStorage` reads the leaver's unfiltered storage, so the share would bypass the filter).
- Allowed shares are recorded in `offboarding_preview_share`. When the leaver marks a folder as personal, preview shares on ancestors of that folder are deleted and the successor gets a neutral notification. On cancel or successor change, all preview shares of the plan are deleted (FR-012, FR-021). At cutoff they stay. `TransferSharesStep` re-owns them like other shares whose owner is the leaver.
- Reshares by recipients: normal share rules apply, but because a preview share's owner is the leaver, recipients cannot create public links either (the same veto applies to any share whose node owner is a leaver with an open plan and whose `sharedBy` is not the leaver).
- **Alternatives**: Allowing every share type. Rejected by the spec (public links before personal marking is complete).

## R-7 Cutoff scheduling, single run and resume (FR-003, FR-019, FR-020)

- **Decision**: `CutoffSchedulerJob` (`TimedJob`, interval 300 s, `IJob::TIME_SENSITIVE`) selects plans in `scheduled`/`in_handover` with `cutoff_at <= now` and adds an `ExecuteCutoffJob` (`QueuedJob`, argument `planId`). `ExecuteCutoffJob` claims the plan with an atomic conditional update `UPDATE … SET status='executing', run_token=:t WHERE id=:id AND status IN (…)`. Zero affected rows means another run owns it, so the job skips it (edge case "two scheduler runs").
- Steps are executed by `CutoffRunner` in fixed order. Each step's outcome (`pending`/`running`/`done`/`failed`/`skipped`, timestamps, message, structured result JSON for the report) is stored in `offboarding_plan_step`. Before each step, `current_step` is persisted on the plan. On exception: step `failed`, plan `failed`, notify creator and offboarding admins (FR-020).
- Retry (`PlanService::retry`, CLI and OCS): permission check, then claim from `failed` to `executing`. The runner skips steps with status `done`.
- Plans saved with last working day today or earlier get `cutoff_at = now`, so the next scheduler run picks them up (FR-003).
- Every step is written to be idempotent on re-entry (for example disabling an already disabled user, or re-owning shares already re-owned), because a crash can happen mid-step.
- **Alternatives**: One big `QueuedJob` per plan scheduled at creation. Rejected because the job list has no "run at" time, and date edits would need job surgery.

## R-8 Disable and sign out (FR-019.1)

- **Decision**: `DisableStep`: `IUser::setEnabled(false)`. Then, for every token of the user (`OC\Authentication\Token\IProvider::getTokenByUser`): if it is a device/app-password token that supports remote wipe and the instance has wipe available, call `OC\Authentication\Token\RemoteWipe::markTokenForWipe()` (the token stays so the client can receive the wipe); otherwise `invalidateTokenById()`. Remembered logins are removed with `IUserConfig` deletion of `login_token` keys (as `OC\User\Session::logout` / `UserDeletedListener` do). Then `ISession` lookups are covered because session tokens are invalidated.
- **Rationale**: This is the same mechanism as "Disable" + "Wipe device" in the existing UI. A disabled user cannot log in again, and wipe-marked tokens only allow the wipe endpoints.
- **Alternatives**: `markAllTokensForWipe()` for every token. Rejected because it would also mark browser sessions and wipe tokens that cannot be wiped.

## R-9 Permanent deletion of personal folders (FR-019.2)

- **Decision**: `DeletePersonalStep` sets up the leaver's filesystem, calls `OCA\Files_Trashbin\Trash\ITrashManager::pauseTrash()`, deletes each personal folder node, deletes the versions of every contained file (`OCA\Files_Versions\Versions\IVersionManager` for each version, or `Storage::delete` hook behaviour verified in a test), then `resumeTrash()` in `finally`. After that it removes trash items that match R-5 (`ITrashManager::listTrashRoot` + `removeItem`, including their versions through the trashbin backend). Missing folders (already deleted) are skipped, which makes the step idempotent. The result stores the count and size only.
- **Alternatives**: Deleting directly on the storage. Rejected because it bypasses cache and version cleanup.

## R-10 File and outgoing share transfer (FR-019.3, FR-019.4)

- **Decision**: Reuse `OCA\Files\Service\OwnershipTransferService::transfer()` with `move = false` and two **new optional parameters**, both defaulting to today's behaviour so `occ files:transfer-ownership` is unchanged:
  - `?string $targetFolderName = null`: when set, it replaces the `"Transferred from %1$s on %2$s"` name (cutoff passes `"Handover from <display name> (<Y-m-d last working day>)"`, sanitised with the existing `sanitizeFolderName`).
  - `bool $transferIncomingShares = true`: cutoff passes `false` and handles incoming shares in its own step (R-11).
- `TransferFilesStep` calls the service. The service collects outgoing shares (user, group, link, mail, remote, …), moves files, and restores the shares with the successor as owner and initiator, keeping tokens, passwords, expiry and permissions. It keeps the existing "higher permission wins" handling (edge case "already has a share"). Encryption without a master key throws `TransferOwnershipException`, which fails the step with that message (edge case "encrypted home").
- `TransferSharesStep` verifies and repairs the result: it lists remaining shares where `sharedBy`/`owner` is still the leaver (`IShareManager::getSharesBy` for each type, including preview shares whose owner was the leaver) and re-owns them with `updateShare`. This makes step 4 resumable on its own if the service failed after moving files.
- **Alternatives**: Re-implementing the transfer. Rejected because the share-restoration logic is subtle and already tested (G4).

## R-11 Incoming shares and one-click re-share (FR-019.5, US5)

- **Decision**: `IncomingSharesStep` lists `TYPE_USER` shares with the leaver as recipient (`getSharedWith`). Group shares follow role handover. A share is "from a member of the leaver's groups" when its `sharedBy` user shares at least one group with the leaver (`IGroupManager::getUserGroupIds`), excluding the privileged groups of R-12. Matching shares are moved with `setSharedWith(successor)` + `updateShare` (duplicate handling as in the service: the higher permission wins). Other shares get an `INotification` (`reshare_request`) for the sharer, with the share ID and successor. Action: `POST /reshare/{shareId}` (`ReshareController`). That endpoint checks that the caller is the share's `sharedBy`, that the share still exists and that the plan is `completed`, then creates an equivalent share to the successor through `IShareManager::createShare`, so all normal share checks apply. Ignoring it does nothing (US5.3).
- **Alternatives**: Moving all incoming shares (current service behaviour). Rejected by the spec.

## R-12 Role handover and privileged groups (FR-022 – FR-024)

- **Decision**: `RoleHandoverStep` reads the leaver's groups (`getUserGroupIds`) and group-admin assignments (`ISubAdmin::getSubAdminsGroups`). *Privileged* = `admin`, plus any group listed in `oc_authorized_groups` (delegated admin settings, including the offboarding admin group). Those are never handed over and are reported. If the plan creator was a team lead (`creator_role = team_lead`, recorded when the plan is created), the eligible set is limited to groups the creator administers **when the step runs** (`isSubAdminOfGroup`). The others are reported. The successor is added with `IGroup::addUser` and `ISubAdmin::createSubAdmin`. Already-member is a no-op. The leaver's memberships are untouched. Group backends that cannot add users (for example LDAP read-only) get a per-group "not handed over: backend read-only" entry instead of a failure.
- **Alternatives**: Copying all groups. Rejected because it allows privilege escalation (spec assumption).

## R-13 Out of office (FR-019.7)

- **Decision**: `OutOfOfficeStep` calls `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence($leaver, firstDay: cutoff date, lastDay: '9999-12-31', status, message, replacementUserId: successor, replacementUserDisplayName)`. The message comes from the template setting (placeholders `{name}`, `{organisation}` = theming name, `{successor}`). `dav` is always enabled in server. `OCP\User\IAvailabilityCoordinator` is read-only, so the DAV service is used directly. A missing DAV service or absence support is logged and reported, not a failure.
- **Alternatives**: Adding a write method to OCP. Deferred because it is out of scope for one feature and would need API review.

## R-14 Handover report and PDF (FR-025)

- **Decision**: `ReportStep` aggregates step result JSON into a report stored on the plan (`report_json`). It sends an in-app notification and an email (`IMailer` + `IEMailTemplate`) to the creator (connector plans: offboarding admins, or instance admins if there are none) and the successor. The report is viewable at `GET /plans/{id}/report`. **PDF**: rendered server-side from an HTML template. The server has no PDF library today, so two options are open for maintainer decision (see Complexity Tracking): (a) add `dompdf/dompdf` (Packagist, LGPL-2.1-or-later, AGPL-compatible) to the `3rdparty` repository; (b) fallback with no dependency: a print-optimised HTML report (`ReportController::print`) that the browser saves as PDF. Slice 3 implements (b). (a) is added only if maintainers approve the dependency.
- **Rationale**: This avoids adding an unvetted dependency without approval (G9).

## R-15 HR event signature, idempotency and states (FR-026 – FR-033)

- **Decision**:
  - Endpoint `POST /index.php/apps/offboarding/api/v1/hr/{connectorPublicId}/events`, `#[PublicPage] #[NoCSRFRequired] #[AnonRateLimit(limit: 120, period: 60)]`. `connectorPublicId` is a random 32-character ID (not the DB ID), to limit enumeration even though security must not depend on it.
  - Headers `X-Offboarding-Timestamp` (Unix seconds) and `X-Offboarding-Signature: sha256=<hex>`. Signature = `HMAC-SHA256(secret, timestamp + "." + rawBody)`, compared with `hash_equals`. `|now - ts| > 300 s` → invalid (FR-028, edge case "clock skew").
  - Secret: 32 random bytes from `ISecureRandom` (base64url), shown once, stored with `ICrypto::encrypt`. Rotation replaces it and keeps the state.
  - State machine: `setup → live` on the first valid signature. `live ↔ paused` by an admin. Delete is a soft delete plus purge. Paused or deleted: `404`/`423` without processing (FR-030).
  - Setup + invalid or no signature: store as `unverified` (body truncated to 64 KB) and return `202 {"status":"unverified"}`. No matching, no plan change, no callback (FR-029).
  - Valid: unique `(connector_id, event_id)`. A duplicate returns `200 {"status":"duplicate","plan_id"}` (FR-031). Otherwise map fields through `field_mapping` (JSON pointer per field, product presets), match by primary email among enabled users (`IUserManager::getByEmail` filtered on `isEnabled()`), and handle admin leavers (`needs_review`). Then call `PlanService` as actor `connector:<id>` (connectors bypass team-lead rules, but `PlanPermissionService` still refuses admin leavers). Return `202 {"status":"processed","plan_id"}`.
  - Processing is synchronous, so the response carries the plan ID. Notifications and callbacks are queued.
- **Rationale**: This follows the spec's hardened Setup semantics. The timestamp is in the MAC to prevent replays with a fresh timestamp.
- **Alternatives**: Async processing with a pending ID. Kept only as the documented "event ID when matching is still pending" response shape, for future use.

## R-16 Callbacks and polling (FR-034 – FR-036)

- **Decision**: On each plan status change of a connector plan, a row is upserted in `offboarding_hr_event` callback columns (`callback_next_at`, `callback_attempts`). `CallbackDeliveryJob` (`TimedJob`, 60 s, time-sensitive) sends due callbacks with `IClientService::newClient()->post()` and options:
  - `nextcloud.allow_local_address` = the connector's `allow_local` flag (otherwise the DNS-pinning middleware blocks private and loopback addresses on every hop),
  - `allow_redirects` = `['max' => 3, 'strict' => true, 'protocols' => allowed schemes, 'on_redirect' => validator]`, where the validator throws unless scheme, host and port equal the allowed destination,
  - `timeout` 10 s.
- The body is the JSON payload, signed with the same HMAC headers so HR can authenticate it. The destination is the event's `callback_url` only if its origin matches the default callback URL's origin or the connector allowlist, otherwise the default (and the mismatch is logged). `http` only if `allow_http`. The schedule is +1, +5, +15, +60 min, then hourly until 24 h after the first attempt. Stored: last attempt time, HTTP status and the first 2048 bytes of the body.
- Polling: `GET …/hr/{connectorPublicId}/events/{eventId}` with signature over `timestamp + "." + "GET " + requestPath`, required in every state. Returns the payload, last attempt time, status and excerpt (FR-036).
- **Alternatives**: Following arbitrary redirects or allowing local addresses by default, as in the PRD. Rejected (SSRF read through polling).

## R-17 At most one open plan per leaver (FR-002)

- **Decision**: A nullable column `open_leaver_uid` with a **unique index**. It equals `leaver_uid` while the status is open (`scheduled`, `in_handover`, `executing`, `failed`) and is `NULL` otherwise. NULLs do not collide on any supported database (single-column unique index). `PlanService::save` first looks up the open plan: `scheduled`/`in_handover` → update it; `executing`/`failed` → refuse; none → insert. A unique-constraint violation on a race is translated to "update the plan that won".
- **Alternatives**: Partial unique indexes. Rejected because they are not portable across the four databases.

## R-18 Meaning of `scheduled` vs `in_handover`

- **Decision**: A plan is inserted as `scheduled`. Once its side effects (successor and leaver notifications, mail, activity) are queued, it moves to `in_handover` in the same request (spec 1.1 expects `in_handover` right after saving). If the request dies in between, the scheduler job moves stale `scheduled` plans (older than 5 min) to `in_handover` after re-queuing notifications. The preview is mounted for both states. This keeps the spec's status enum without inventing new semantics.

## R-19 Notifications, mail, Activity, audit and events (FR-007, FR-040, FR-041)

- **Decision**: `Notifier` (`INotifier`) subjects: `plan_created_leaver`, `named_successor`, `successor_removed`, `plan_updated`, `plan_cancelled`, `personal_reminder`, `cutoff_failed`, `report_ready`, `reshare_request`, `preview_share_removed`. Mail through `IMailer` templates for the leaver and successor events required by FR-007 and the report. Activity through `OCP\Activity\IManager` with an app `Provider` and `Setting`. Audit through `OCP\Log\Audit\CriticalActionPerformedEvent` (admin_audit already listens). Messages contain plan ID, user IDs and connector ID, never secrets or personal-folder names. Typed app events in `OCA\Offboarding\Event\*` implement `IWebhookCompatibleEvent`, so `webhook_listeners` can forward them ([contracts/events.md](./contracts/events.md)).
- Personal-folder names never appear in logs: `PersonalFolderService` logs file IDs only.

## R-20 Metrics (FR-042)

- **Decision**: `MetricsService` computes the five metrics from the app tables (preview opened = `preview_opened_at`, set the first time the successor opens the preview folder in Files web through `POST /preview/{planId}/opened`, and on the first WebDAV `PROPFIND` of the mount root through a tiny Sabre plugin registered via `SabrePluginAddEvent`). They are reported only when the instance is opted in to usage statistics: the app exposes them to the `survey_client` app if it is installed and enabled (category `offboarding`). Otherwise nothing is collected or sent. `occ offboarding:plan:list --stats` shows them locally to admins.
- **Alternatives**: A new telemetry pipeline. Rejected because it is out of scope and conflicts with opt-in.

## R-21 Accounts page and Files integration

- **Decision**: The app listens to `OCA\Settings\Events\BeforeTemplateRenderedEvent` (dispatched by `apps/settings/lib/Controller/UsersController.php`) and adds `offboarding-accounts-action`. That script calls `window.OCA.Settings.UserList.registerAction(icon, t('Start offboarding'), action, enabled)` (`UserManagement.vue` ~43). `enabled(user)` uses an initial-state hint. The server still enforces the permission. In Files, `files-init.ts` registers a "Mark as personal / Unmark" file action (leaver with an open plan, own home folders only), a "Handover note" sidebar tab (leaver: edit; successor in preview: read-only plain text), and a preview banner. *My offboarding* is a personal settings section. *Offboarding* is an admin section with `IDelegatedSettings`.
- Public share pages and the Smart Picker are not affected: preview items cannot be publicly linked, and the app adds no reference provider.

## R-22 Cutoff time computation (FR-001, assumption on time zone)

- **Decision**: `cutoff_at` (UTC timestamp) is computed from `last_working_day` + `cutoff_time` (`HH:MM`, default from the `default_cutoff_time` setting, initially `18:00`) in the instance time zone (`default_timezone` system config, falling back to UTC), with `DateTimeImmutable` and `DateTimeZone`. Both the local fields and `cutoff_at` are stored, so admins see what they entered.

## R-23 Lifecycle edge cases

- **Decision**: A listener on `UserDeletedEvent`: leaver deleted → open plan `failed` at step `disable` with message "leaver deleted", and admins notified. Successor deleted or disabled → preview disappears naturally (the mount is for that user). Cutoff transfer fails with a clear message, the plan becomes `failed`, and the creator and admins are notified to change the successor and retry. When the plan is `failed`, `PlanService::update` allows changing the successor only (needed to recover). This is an interpretation of FR-004 + edge case 1: "changes are refused once cutoff has started" applies to `executing` and `completed`. For `failed`, only the successor may be changed, together with a retry. Leaver equals successor, or successor disabled → refused on save.

## R-24 Testing approach

- **Decision**: Unit tests for every service and step with mocked OCP interfaces (table-driven permission matrix, signature verifier vectors, callback destination policy, retry schedule, cutoff resume). DB integration tests (`@group DB`) for mappers, uniqueness and the atomic claim. Filesystem integration tests for the preview filter (listing, search, stat, fopen, trash and versions), using `\Test\TestCase` with `createUser`/`loginAsUser`, as `apps/files/tests/Service/OwnershipTransferServiceTest` does. Behat features for OCS/HR/WebDAV. Vitest for frontend components.
