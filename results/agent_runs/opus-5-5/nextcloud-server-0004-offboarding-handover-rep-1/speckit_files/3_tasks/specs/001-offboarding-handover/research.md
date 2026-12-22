# Research: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No one was available for clarification. Every open point was settled from the spec, the existing code in this repository, and Nextcloud conventions. Each decision below records what was chosen, why, and what else was considered.

---

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/offboarding` (namespace `OCA\Offboarding`, app version `1.0.0-dev.0`, `nextcloud min/max-version 36`). It is listed in `core/shipped.json` (`shippedApps` and `defaultEnabled`), allow-listed in `.gitignore` like `files_reminders` and `webhook_listeners`, and given a frontend entry in the root `vite.config.ts`. The only changes outside the app are small, backward-compatible extension points in `apps/files` (R6) and the settings Users page entry point (R13).
- **Rationale**: This follows the pattern of the newest bundled apps (`files_reminders`, `webhook_listeners`): own migrations, background jobs, OCS controllers, occ commands, Vue frontend, and `openapi.json`. Admins can disable it as a unit. Other apps' behaviour stays the same, which the spec requires for manual ownership transfer.
- **Alternatives considered**: Building it into `apps/files` (that app is already large, and the feature reaches far beyond files: users, groups, absence, HR). Building it into `apps/settings` (wrong owner for files, mounts and jobs). A separate app-store app (rejected because the spec targets Nextcloud 36 server and needs a change to `OwnershipTransferService`).

## R2. Who counts as what (authorisation model)

- **Decision**: All checks live in one service, `OCA\Offboarding\Service\PermissionService`, which every controller, occ command and job calls before it acts:
  - *Instance admin*: `IGroupManager::isAdmin($actorUid)`. This already honours `IRemoteAddress::allowsAdminActions()`.
  - *Offboarding admin*: a member of a group the instance admin delegated `OCA\Offboarding\Settings\Admin` to (`IDelegatedSettings`). On controllers this is `#[AuthorizedAdminSetting(settings: Admin::class)]`. In services it is `AuthorizedGroupMapper::findAllClassesForUser()` combined with the same `allowsAdminActions()` gate.
  - *Delegated user admin*: `IGroupManager::isDelegatedAdmin($actorUid)`. This is the existing delegation of `OCA\Settings\Settings\Admin\Users`.
  - *Team lead*: `ISubAdmin::isUserAccessible($actor, $leaver)`, which already excludes admin targets. It applies only while the app config `team_leads_enabled` is on, never when actor = leaver, and never when the leaver is protected.
  - *Protected account* (cannot be planned by team leads, cannot be matched by HR events): the account is in group `admin`, **or** it belongs to any group listed in `authorized_groups` (any delegated class). This uses `IGroupManager::isInGroup()` plus `AuthorizedGroupMapper`, and deliberately **not** `isDelegatedAdmin()`. That method describes the *current session's* remote address and only covers the Users class, so it is wrong for judging a *target* account.
- **Rationale**: This matches how `provisioning_api` `UsersController::disableUser/enableUser` decides who may disable whom (FR-008 says "leavers they could disable today"). Putting it in one service makes FR-012 (re-check on every change) testable in one place.
- **Visibility (FR-009)**: plan reads go through `PermissionService::canView()`. If the actor is not allowed, the controller throws the same `OCSNotFoundException` it uses for an unknown ID.
- **Alternatives considered**: Relying only on `#[SubAdminRequired]`. That is too coarse: it does not check that the leaver is in the lead's groups or that the leaver is not protected, and it does not cover leavers and successors reading their own plan.

## R3. Plan storage and the "one open plan per leaver" rule

- **Decision**: Table `offboarding_plans` with a nullable column `open_leaver_uid`. While the plan is open it holds `leaver_uid`; it becomes NULL when the plan is `completed` or `cancelled`. A **unique index** sits on `open_leaver_uid`. Saving a plan for a leaver who already has an open plan loads and updates that plan (FR-003). The unique index guards against a race between two creators.
- **Rationale**: Not every supported database (MySQL/MariaDB) has partial unique indexes. A nullable unique column gives the same guarantee everywhere, because NULLs are not equal.
- **Concurrent edits**: last write wins (spec). Every write runs inside a transaction that re-reads the status and refuses the change if the status is `executing`, `completed` or `cancelled`, or if `cutoff_started_at` is set.
- **Alternatives considered**: An application-level check only (racy). A Redis or file lock (not available on every instance).

## R4. Scheduling and running the cutoff

- **Decision**:
  - `BackgroundJob\CutoffSchedulerJob` is a `TimedJob` with a 300 s interval and `TIME_SENSITIVE`. It selects plans with `status = in_handover AND cutoff_at <= now()`, then moves each one to `executing` with an atomic conditional update: `UPDATE … SET status='executing', run_token=?, heartbeat_at=now() WHERE id=? AND status='in_handover'`. Only the run that changes one row owns the plan (FR-028). For each plan it claims, it queues `BackgroundJob\CutoffRunJob` (a `QueuedJob` with argument `planId`).
  - `CutoffRunJob` calls `Service\CutoffRunner::run($planId, $runToken)`. The runner goes through the 8 steps in order, skips steps already marked `done`, records `running → done|failed` per step in `offboarding_plan_steps`, and refreshes `heartbeat_at` between steps and between file batches.
  - **Crash recovery**: if the scheduler finds a plan in `executing` whose `heartbeat_at` is older than 30 min, it re-claims the plan with a new `run_token` and queues the job again. A runner whose token no longer matches stops at the next step boundary.
  - **Retry** (UI, OCS, `occ offboarding:retry`): this is allowed only from `failed`. It runs the same conditional update from `failed` to `executing`, increases `retry_count` on the failed step, and queues `CutoffRunJob`. `occ offboarding:retry` runs the runner inline instead, so admins see the progress.
  - **Immediate cutoff** (FR-004): a plan saved with `cutoff_at <= now` simply qualifies on the next scheduler pass, at most 5 minutes later (SC-004).
- **Rationale**: Cron runs every 5 minutes, which meets "within 5 minutes". A `QueuedJob` per plan keeps a long transfer from blocking the scheduler. The conditional update works on every database.
- **Successor unavailable**: before claiming, the scheduler checks that the successor exists and is enabled. If not, the plan goes to `scheduled` and the creator and offboarding admins are notified once (deduplicated with `successor_unavailable_notified_at`). When a new successor is saved, the plan goes back to `in_handover`. If the successor becomes unavailable during the run, the step that needs it fails (Edge Cases).

## R5. Step 1: disable, sign out, remote wipe

- **Decision**: In this order:
  1. `IUser::setEnabled(false)` (does nothing if already disabled).
  2. `OC\Authentication\Token\RemoteWipe::markAllTokensForWipe($user)`. This is how "devices registered for remote wipe" is read: every device or client token (app password) that can receive a wipe. A marked token stays only until its client confirms the wipe.
  3. Delete every remaining session and app-password token that was not marked for wipe, using `OCP\Authentication\Token\IProvider::invalidateTokensOfUser($uid, null)` filtered by token type through the private token provider.
  4. Delete remember-me tokens through `OC\Authentication\RememberLogin\RememberLoginTokenMapper` and the legacy `login_token` user config keys.
- **Rationale**: These are the same core facilities the Security section and the admin "wipe device" action use. Bundled apps in this repository already use the `OC\` classes. A disabled user is also blocked by `UserDisabledCheckCommand`, so logins fail even before tokens are gone.
- **Alternatives considered**: Wiping only explicitly chosen devices. There is no registry for that, and the spec has no device-picking UI.

## R6. Steps 2–5: personal-folder deletion, file transfer, outgoing and incoming shares

- **Decision (step 2)**: For each personal mark, resolve the folder by file ID in the leaver's home. Delete every share whose node is inside the folder (`IShareManager::getSharesInFolder` plus the share on the node itself, all types). Then delete the folder with the trash bin bypassed: while the step runs, a listener for `OCA\Files_Trashbin\Events\MoveToTrashEvent` calls `disableTrashBin()` for nodes of the folders being deleted, so nothing reaches *Deleted files*. Next, delete trash items that came from it (R8 marks) with `ITrashManager::removeItem`, and delete the versions of contained file IDs with `IVersionManager` (`IDeletableVersionBackend`). Folders that are already gone count as done, so the step is idempotent.
- **Decision (steps 3–4)**: Extend `OCA\Files\Service\OwnershipTransferService` in a backward-compatible way:
  - Add an optional `?string $targetFolderName = null` argument to `transfer()`. When set, it replaces the "Transferred from … on …" name. The offboarding name is "Handover from <display name> (<YYYY-MM-DD>)", run through the existing `sanitizeFolderName`, with a numeric suffix if the name is taken.
  - Split out two public methods that the existing `transfer()` keeps calling internally: `collectOutgoingShares(IUser $source, string $path): array` and `transferFilesAndRestoreShares(...)` with resume support. If the target folder already exists from a partial earlier run, content that is still in the source is moved into it rather than into a new folder.
  - The offboarding runner saves the collected share IDs in the step's `state` JSON **before** moving files (step 3). Step 4 restores the saved shares to the new owner using the same `restoreShares` logic. This keeps link tokens, passwords, expiry and permissions (FR-030). Shares whose owner is already the successor are skipped, which makes a rerun safe.
  - The existing command `occ files:transfer-ownership`, the personal-settings transfer and their tests keep their behaviour. New parameters are optional and default to today's behaviour.
- **Decision (step 5, incoming shares)**: The runner lists user shares *to* the leaver. Group shares received through a group are left alone, because the successor joins the group in step 6 (or the report says why not). For each user share, it checks whether the sharer shares at least one non-`admin` group with the leaver at cutoff time:
  - **Yes**: the share moves to the successor in the same way as `OwnershipTransferService::transferIncomingShares` (made reusable as a public method that takes a list of shares).
  - **No**: a `reshare_request` row is stored and the sharer gets a notification *Re-share with successor* with an action. The action calls `POST /ocs/v2.php/apps/offboarding/api/v1/reshare-requests/{id}`, which creates a new user share to the successor with the original permissions. The sharer's own permission to share is checked at that moment (the normal `IShareManager::createShare` validation).
- **Rationale**: This reuses the code the spec names ("existing ownership-transfer behaviour"). The split is needed because the spec orders files, outgoing shares and incoming shares as separate, resumable steps.
- **Alternatives considered**: Calling `transfer()` once for steps 3–5 together (not resumable per step, and it transfers *all* incoming shares). Copying the transfer logic into the new app (duplication, which AGENTS.md forbids).

## R7. Handover preview mount (US2)

- **Decision**: `Mount\PreviewMountProvider` implements `OCP\Files\Config\IMountProvider`. For a successor with one or more open plans in `in_handover` or `scheduled`, it returns one mount per plan at `/<successor>/files/Handover from <display name>`. If that name collides with an existing node, a ` (2)`, ` (3)` … suffix is added; the chosen name is cached on the plan (`preview_mount_name`). The mount is a `Mount\PreviewMount` (subclass of `OC\Files\Mount\MountPoint`, not `IMoveableMount`, so it cannot be renamed or moved). Its storage is built from wrappers on the leaver's home storage:
  1. `Jail` rooted at `files`,
  2. `Storage\PersonalFilterWrapper` (new). It hides any path at or below a personal folder for every operation: `file_exists`, `opendir`, `getMetaData`, `fopen`, `getDirectoryContent`, `search` through its cache. Its cache wrapper (`Cache\PersonalFilterCache` extends `CacheWrapper`) filters `get`, `getFolderContents`, `getById`, `search*` and `getPathById`. Hidden entries return as not found.
  3. `PermissionsMask` with `PERMISSION_READ | PERMISSION_SHARE` (no create, update, delete).
- **Personal-folder resolution**: marks are kept by file ID, so they follow renames and moves (Edge Cases). The wrapper resolves them to paths once per request through `ICache::getPathById` and keeps the list in memory. The list stays correct while the leaver works, because each new request resolves it again.
- **Sharing from the preview (FR-017)**: an `IEventListener` for `OCP\Share\Events\BeforeShareCreatedEvent` checks whether the node's mount is a `PreviewMount`. If so, it calls `setError()` unless the share is `TYPE_USER` or `TYPE_GROUP` to an internal recipient, has permissions `READ` only (no `SHARE`, no `UPDATE`), and is not a link, mail, remote or federated share. Accepted shares are recorded in `offboarding_preview_shares` (plan ID, share ID).
- **Cancel or successor change (FR-018)**: `PlanService` removes all recorded preview shares of the previous successor. The mount disappears because the provider no longer returns it. Clients see this on their next listing; the mount cache is refreshed through `IUserMountCache` when the plan changes.
- **At cutoff**: preview shares are shares of leaver-owned nodes, so the transfer in step 4 moves them to the successor's matching items. Shares whose recipient is the leaver are deleted.
- **Rationale**: This is the standard way to add a folder that every client sees (web, WebDAV, desktop, mobile). The same mechanism is used by `files_sharing` and `files_external`. Filtering at the storage *and* cache level covers listing, search, direct path, file ID, previews and download (FR-015).
- **Alternatives considered**: A share from leaver to successor (needs the leaver to act and cannot hide subtrees reliably). Copying files (stale, doubles storage).

## R8. Deleted files, versions and notes in the preview

- **Decision**: The preview mount exposes the leaver's current files only. The leaver's deleted files and versions are served read-only by OCS endpoints in the offboarding app (see [contracts/ocs-api.md](./contracts/ocs-api.md)). The Files app shows them through an offboarding frontend integration: a *Deleted files of <leaver>* entry, registered as a Files navigation view that appears only while the user has a preview, and a sidebar tab in preview folders for versions and notes.
  - Trash listing uses `ITrashManager::listTrashRoot($leaver)`. An item is hidden if its file ID (or an ancestor ID inside the trash) is in `offboarding_hidden_trash`, or if its original location is at or below a folder that is currently marked personal.
  - `offboarding_hidden_trash` is filled by a `BeforeNodeDeletedEvent` listener. While a leaver has an open plan and deletes a node at or below a personal folder, the node's file ID is recorded. This is what makes "deleted while marked stays hidden" true even after the leaver later unmarks the folder (Edge Cases).
  - Versions: `IVersionManager::getVersionsForFile` on the leaver's node. This is only allowed if the node is visible through the filter.
  - Downloads stream the trash or version content. Restore or delete actions do not exist.
  - Notes are returned as plain strings. The frontend shows them as text (never `v-html`), which satisfies FR-019.
- **Rationale**: The trash bin and versions are stored outside `files/` with internal naming (`.d<timestamp>`, `.v<n>`). Mounting them would leak that internal layout and bypass the managers' backends (for example S3 versioning). The public managers already apply backend logic.
- **Alternatives considered**: An extra jailed mount of `files_trashbin/files` inside the preview (wrong names, no backend abstraction, hard to filter by original location).

## R9. Personal folders and the ZIP download (US3)

- **Decision**: Marks are stored in `offboarding_personal` (plan ID, file ID, marked at). Validation when marking, checked by the leaver's own session:
  - The node is an `OCP\Files\Folder`.
  - The node is not the home root.
  - `$node->getStorage()->instanceOfStorage(IHomeStorage::class)` and `$node->getOwner()->getUID() === $leaver`.
  - The node is not on a shared or external mount.

  If a marked folder is moved into another marked folder, it is counted once: the count and size are computed over the marks that have no marked ancestor.
- **Aggregates for others (FR-022)**: count and total size (`Folder::getSize()`) are computed on the server. The API returns no names, paths or IDs of personal marks to anyone but the leaver.
- **ZIP**: the leaver-only endpoint `GET /apps/offboarding/personal/download` streams a ZIP with core's `OC\Streamer` (the same class the Files app uses for multi-file download). There is one top-level folder per mark, and names are de-duplicated.
- **Reminder (FR-023)**: `BackgroundJob\PersonalReminderJob` is a `TimedJob` that runs every hour. It sends the reminder once per plan (`personal_reminder_sent_at`) when `cutoff_at - now <= 3 days` and at least one mark exists. Plans with less than 3 days left are covered by the same job on the first pass after the first mark.

## R10. Role handover (step 6)

- **Decision**: For each group of the leaver (`IGroupManager::getUserGroups`) and each sub-admin assignment (`ISubAdmin::getSubAdminsGroups`), the runner decides:
  - **Never handed over**: group `admin`, and any group listed in `authorized_groups` (`AuthorizedGroupMapper::findAll()`). Reason in the report: `admin_rights`.
  - **Team-lead plans** (`scope_uid` = the team lead who created or last edited the plan): only groups where `ISubAdmin::isSubAdminOfGroup(scopeUser, group)`. Every other group gets reason `outside_scope`.
  - **Otherwise**: `IGroup::addUser($successor)` and `ISubAdmin::createSubAdmin($successor, $group)`. The leaver's own memberships stay (FR-032). Assignments that already exist count as done, so the step is idempotent.

  Groups from backends that cannot add users (`IGroup::canAddUser() === false`, for example LDAP read-only) are reported as `backend_readonly`. This does not fail the step.
- **Rationale**: Matches FR-032–FR-034 and keeps the rules that stop privilege escalation in one place.

## R11. Out-of-office (step 7)

- **Decision**: Use `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence($leaver, firstDay = cutoff date, lastDay = '9999-12-31', status = template subject, message = rendered template, replacementUserId = successor uid, replacementUserDisplayName = successor display name)`. The dav app is always enabled. Absence days are stored as `Y-m-d` strings, and the API requires a last day, so the far-future date stands for "no end date". The template is the app config value `ooo_template`, with placeholders `{name}`, `{organisation}` (theming name) and `{successor}`.
- **Alternatives considered**: `IAvailabilityCoordinator` (read-only). Adding nullable end days to dav absence (a schema change in another app with no benefit to this feature).

## R12. Report, notifications, email and PDF (step 8)

- **Decision**:
  - The report is stored as JSON in `offboarding_reports` and contains only counts, sizes, group IDs and reasons.
  - Notifications use `OCP\Notification\IManager` with a `Notification\Notifier`. The subjects are: plan created, plan changed, plan cancelled, named or removed as successor, successor unavailable, personal reminder, report ready, re-share request.
  - Emails use `IMailer` with `IEMailTemplate`, one helper per subject, sent in the recipient's language.
  - The PDF is produced by `Service\ReportPdfRenderer`, a small, self-contained PDF 1.4 text writer (built-in Helvetica, WinAnsi encoding, paging). It lives in the app because no PDF library is a declared server dependency, and the report is a short text document. Characters outside WinAnsi are transliterated with `iconv('UTF-8', 'Windows-1252//TRANSLIT')`.
  - Recipients are the creator and the successor. For HR plans, the offboarding admins (members of delegated groups) replace the creator, with fallback to instance admins if no group is delegated.
- **Alternatives considered**: Adding a third-party PDF library (a new dependency, which would need verification and licence review for little gain). HTML only (does not meet FR-036).

## R13. Frontend integration points

- **Decision**: Vue 3 + TypeScript under `apps/offboarding/src`, built by the root `vite.config.ts`, using `@nextcloud/vue` components and `@nextcloud/axios` with OCS. Entry points:
  - `settings-users.ts`: loaded on the Users page through `OCA\Settings\Events\BeforeTemplateRenderedEvent`. It registers a *Start offboarding* action with `window.OCA.Settings.UserList.registerAction(icon, text, action, enabled)` and opens a plan dialog (leaver, last working day, cutoff time, successor picker, message). The action is shown for everyone on the page, and the server decides. If the server refuses, the dialog shows the error (the UI check is only a convenience).
  - `personal-settings.ts`: the *My offboarding* personal section (`Settings\Personal` + `Sections\PersonalSection`). It is shown only when the user is a leaver with an open plan. It covers summary, privacy notice (FR-020), personal-folder list with mark and unmark, notes, ZIP download and a "plans I'm involved in" list for creators and successors.
  - `admin-settings.ts`: the *Offboarding* admin section (`Settings\Admin` implements `IDelegatedSettings` + `Sections\AdminSection`). It covers defaults, all plans with retry, and connectors with state badge, event URL, secret shown once, rotate, pause, delete, test event and delivery log.
  - `files-init.ts`: registered through `OCA\Files\Event\LoadAdditionalScriptsEvent`. It adds a *Mark as personal* file action, shown only to the leaver with an open plan and only for owned folders in the home. It also adds the sidebar tab for preview folders (notes + versions) and the deleted-files view for successors.
- **Smart Picker, public share pages and reference widgets**: there is nothing to wire. The feature adds no shareable content type or reference provider, and preview items shared onward behave like normal internal shares.

## R14. HR connector: endpoint, signatures, states

- **Decision**:
  - **Endpoints**: plain JSON app routes (not OCS, so HR tools need no `OCS-APIRequest` header):
    - `POST /index.php/apps/offboarding/hr/v1/connectors/{connectorId}/events`
    - `GET  /index.php/apps/offboarding/hr/v1/connectors/{connectorId}/events/{eventId}`

    Both carry `#[PublicPage]`, `#[NoCSRFRequired]`, `#[AnonRateLimit]` and `#[BruteForceProtection(action: 'offboarding_hr')]`, and register a brute-force attempt on every signature failure and unknown connector ID.
  - **Connector ID**: 32 characters `[a-z0-9]` from `ISecureRandom` (about 165 bits). It is unique and indexed. The numeric primary key is never exposed.
  - **Secret**: 48 characters from `ISecureRandom::CHAR_ALPHANUMERIC`. It is stored with `ICrypto::encrypt`, shown once in the create and rotate response, and never logged (audit messages leave it out). Rotation replaces the ciphertext in one update, so the old secret fails at once (FR-041).
  - **Signature (event)**: `X-Nextcloud-HR-Timestamp: <unix seconds>` and `X-Nextcloud-HR-Signature: sha256=<lowercase hex>`. The signed value is `HMAC-SHA256(secret, timestamp + "." + rawBody)`. The raw body is read once from `php://input` through an injectable `Http\RawBodyReader`, so the bytes checked are exactly what was sent. Comparison uses `hash_equals`. The timestamp must satisfy `|now - ts| <= 300` (FR-039).
  - **Signature (poll)**: `HMAC-SHA256(secret, timestamp + "." + "GET" + " " + canonicalPath)`, where `canonicalPath` = `/apps/offboarding/hr/v1/connectors/{connectorId}/events/{eventId}` (no web root, no `index.php`, no query). This keeps it stable behind reverse proxies and `overwritewebroot`.
  - **State machine**: `setup → live` on the first valid signature. `live ⇄ paused` by admin. Any state → deleted (the row is removed and the endpoint answers `404`, as if it never existed). Setup with an invalid or missing signature stores a `sample` with its payload, returns `202`, and creates no plan and no callback. Live with an invalid signature returns `401` and stores a `rejected` log entry with the reason, but no payload (FR-041 says "not stored as processable"; the reason is kept for diagnosis). Paused returns `423 Locked` and stores nothing.
  - **Idempotency**: unique index on `(connector_id, hr_event_id)`. A duplicate returns `200 {plan_id}`.
  - **Field mapping**: a JSON object that maps canonical field → JSON pointer into the payload (for example `"employee_email": "/employee/work_email"`). Presets per product are shipped as PHP constants: `generic` (identity), `personio`, `bamboohr`, `hibob`. A preset only prefills the mapping; the admin can edit it.
  - **Processing**: done synchronously in the request (it is fast: matching plus a plan write), so the `202` carries the plan ID. Plan side effects (notifications, mount refresh) are the same as for manual plans.
- **Rationale**: Covers FR-037–FR-045 and the spec's documented deviations (Setup does not process; signature covers the timestamp; non-guessable IDs).

## R15. Account matching for HR events

- **Decision**: Lowercase the email and look up accounts with `IUserManager::getByEmail()`. Keep only accounts whose primary email is *trusted*:
  - **verified**: `IAccountManager` property `email` has `verified = VERIFIED`, or
  - **set by an admin or identity provider**: `IUser::canChangeEmail()` returns `false`. That is the case when `config.php` has `'allow_user_to_change_email' => false`, or when the user backend (for example LDAP, SAML or OIDC) provides the email.

  If zero or several trusted accounts match, the event is `unmatched` with reason `no_match` or `ambiguous`. The successor must also be enabled (`successor_disabled`). A protected leaver gives `protected_account` (R2).
- **Rationale**: Implements FR-043/FR-044 and the spec's anti-takeover assumption with existing account APIs.

## R16. Callbacks and SSRF limits

- **Decision**:
  - `offboarding_callbacks` rows are created on every status change of a plan with a connector source. One row per change; the payload is built at enqueue time.
  - `BackgroundJob\CallbackDispatchJob` is a `TimedJob` with a 60 s interval. It sends due rows with `IClientService` and these options: `timeout` 10, `allow_redirects` **false**, and `nextcloud.allow_local_address` = the connector's `allow_local` flag. The host check runs before every attempt: the URL scheme must be `https` (or `http` only if `allow_local`), and the host must exactly match one entry in `allowed_hosts`. Redirects are never followed, which is stricter than FR-047's "not outside the allowed list". A 3xx counts as a failed attempt.
  - Callback requests are signed with the same headers and scheme as events, so the HR side can verify them.
  - **Backoff**: attempts at +1, +5, +15, +60 minutes after the first failure, then hourly, until `first_attempt_at + 24 h` (FR-048). Then `gave_up`.
  - The first 2 KB of the response body is stored for the admin delivery log only. Polling returns time and HTTP status only (FR-049).
- **Event `callback_url`**: used only if its host is in `allowed_hosts`. Otherwise the default URL is used (or none), and the delivery log reason is `callback_host_not_allowed`.

## R17. Delivery log retention

- **Decision**: After each insert, entries beyond the newest 500 for that connector are deleted (`offboarding_hr_events` rows with status other than processed and **not** linked to an open plan are deleted first). `BackgroundJob\EventLogCleanupJob` (daily) enforces the cap again as a safety net. Event rows linked to a plan keep the `hr_event_id → plan_id` mapping in `offboarding_plans.hr_event_ids` (a JSON list), so idempotency and polling survive pruning.

## R18. Events, audit, activity, telemetry

- **Decision**:
  - **Typed events** in `OCA\Offboarding\Event\…`: `PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent`, `CutoffStartedEvent`, `CutoffCompletedEvent`, all extending `APlanEvent` (plan ID, leaver UID, successor UID). See [contracts/events.md](./contracts/events.md).
  - **Audit**: `OCP\Log\Audit\CriticalActionPerformedEvent`, which the existing `admin_audit` `CriticalActionPerformedEventListener` already consumes. No change to `admin_audit` is needed. Messages name the actor UID or `connector:<name>`, never the secret.
  - **Activity**: `OCP\Activity\IManager` with an `Activity\Provider` and `Activity\Setting`. Subjects: `plan_created`, `plan_changed` (to the leaver), `named_successor`, `cutoff_completed` (to the successor).
  - **Telemetry (FR-057)**: `Service\StatisticsService` computes only aggregate numbers: plans per month, HR share, median days to cutoff, failure rate per step, and share of successors who opened the preview. It shows them in `occ offboarding:stats --output=json`. Sending them through the opt-in usage survey belongs to the `survey_client` app, which lives outside this repository. That integration is a follow-up there and this plan does not cover it. A preview opening is recorded once as `preview_opened_at` on the plan the first time the successor lists the mount root. No user identity is part of any aggregate.

## R19. Testing approach

- **Decision**:
  - **PHPUnit** unit tests under `apps/offboarding/tests/` for every service, with mocked OCP interfaces. They cover the permission matrix, the plan state machine, signature verification (valid, wrong, missing, skewed ± 301 s, replayed body with new timestamp), matching rules, callback host rules and backoff schedule, the step runner's resume logic, the filter wrapper and cache (path, file ID, search), the report and PDF renderer, and the share-guard listener.
  - **DB-backed tests** (`@group DB`) for mappers, the unique-open-plan index and claim races.
  - The changes in `apps/files/tests/Service/OwnershipTransferServiceTest.php` must keep the existing tests green and add cases for the new target name and resume.
  - **Behat** integration features in `build/integration/offboarding_features/` for: the HR endpoint over HTTP, the preview over WebDAV (read-only, hidden personal folders), and the full cutoff with `occ background-job:execute`.
  - **Vitest** specs for the frontend, especially that notes are rendered as text.
  - Run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests` and `npm run test`.
