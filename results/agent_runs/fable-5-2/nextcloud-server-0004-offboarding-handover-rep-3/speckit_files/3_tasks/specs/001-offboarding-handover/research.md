# Phase 0 Research: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-26

Nobody was available to answer questions, so every open point was decided here from the specification and from what the repository already provides. Each entry names the decision, why, and what was rejected. Entries marked **⚠ confirm** change or interpret the specification and should be reviewed by the PRD author or a maintainer before implementation of the affected story.

Repository facts were checked against this checkout (Nextcloud 36.0.0 dev, PHP ^8.3, Vue 3.5, Vite 7, Vitest 5, Playwright). The `3rdparty` submodule is not checked out here, so the list of bundled PHP libraries could not be inspected (see R-18).

---

## Packaging

### R-01 Where the feature lives

- **Decision**: A new bundled app `apps/offboarding` (namespace `OCA\Offboarding`), listed in `core/shipped.json` under `shippedApps` and `defaultEnabled` (not `alwaysEnabled`). Registration touches the same files other bundled apps are listed in: `.gitignore`, `psalm.xml`, `REUSE.toml`, `.tx/config`, `.github/CODEOWNERS`, `vite.config.ts`, the app list in `build/integration/features/provisioning-v1.feature`, and the generated root `openapi.json`.
- **Rationale**: The spec says "bundled, default-enabled app". `apps/webhook_listeners` is the closest existing app (delegated admin section, OCS API, occ command, outgoing HTTP from background jobs, entities and migrations) and is used as the structural model.
- **Alternatives**: Putting it into `apps/settings` or `core` (rejected: unrelated concern, cannot be disabled, mixes access-control surfaces); a separate repository (rejected by the spec).

### R-02 Delivery in several pull requests ⚠ confirm

- **Decision**: The feature is far above the "several thousand lines" limit of the repository's agent guidelines for one PR. It is planned as a series of PRs that each leave `master` working: (1) app skeleton, plans, authorisation, notifications, audit, occ list (Story 1, part of 7); (2) cutoff engine with steps 1, 3, 4, 7, 8 and the report (Story 2); (3) preview mount, trash/version backends, preview shares (Story 3); (4) personal folders and notes (Story 4); (5) incoming shares and role handover (Story 5); (6) HR connector (Story 6); (7) remaining admin UI, statistics (Story 7). A discussion ticket in `nextcloud/server` should be opened by the contributor before PR 1, because the feature touches several subsystems and needs two small changes outside the new app (R-09, R-18).
- **Rationale**: AGENTS.md requires warning about oversized PRs and recommends a ticket for multi-subsystem features. The agent must not open the ticket itself.
- **Alternatives**: One PR (rejected: unreviewable, especially the access-control parts).

---

## Authorisation

### R-03 One authorisation service, evaluated per request

- **Decision**: A single `PlanAuthorization` service answers "may actor A manage / view / retry the plan for leaver L" from current state on every call. Controllers, occ commands, the HR processor and the cutoff engine all go through it; nothing is cached on the plan. Rules, in order:
  1. actor is the leaver → may view own plan only, never manage (FR-004);
  2. leaver is in `admin` → actor must be in `admin` (`IGroupManager::isAdmin`);
  3. actor is in `admin` → allowed;
  4. actor is an offboarding admin (member of a group delegated the app's `Settings\Admin` class) → allowed;
  5. actor is a delegated account administrator (`IGroupManager::isDelegatedAdmin`) → allowed;
  6. setting *Team leads can start offboarding* is on and `ISubAdmin::isUserAccessible(actor, leaver)` → allowed;
  7. otherwise refused with a response identical to "no such plan" (acceptance scenario 1.2).
  The last enabled member of `admin` can never be a leaver.
- **Rationale**: FR-002/003/004. This mirrors the checks `apps/provisioning_api` makes before disabling a user (`isAdmin`, `isDelegatedAdmin && !isAdmin(target)`, `isUserAccessible`), so "exactly the accounts they are allowed to disable today" holds by construction.
- **Alternatives**: `#[AuthorizedAdminSetting]` / `#[SubAdminRequired]` attributes alone (rejected: they do not know the target account; they are still used as a first gate on admin-only endpoints).

### R-04 Who is an "offboarding admin" outside a web request

- **Decision**: Membership is resolved through the settings app's `AuthorizedGroupService` (backed by `OC\Settings\AuthorizedGroupMapper::findAllClassesForUser`), wrapped in one small class of the app. No `OCP` interface exists for "is user X delegated settings class Y"; a bundled app may depend on the always-enabled settings app.
- **Rationale**: Needed in background jobs (role caps at cutoff, recipients of notifications) where the middleware attribute does not apply.
- **Alternatives**: A dedicated `offboarding_admins` group setting (rejected: the spec requires the standard delegation mechanism); adding a public `OCP` API (possible follow-up, not required).

### R-05 Visibility of a plan

- **Decision**: View rights = leaver, current successor, anyone who passes R-03, and the creator only while they still pass R-03. The API returns one of three projections: **manager view** (all fields, personal folders as count and size), **successor view** (leaver, date, status, count and size), **leaver view** (everything about themselves plus their personal folder list and notes). Personal folder names exist only in the leaver projection.
- **Rationale**: FR-012, FR-027.

### R-06 Successor picker

- **Decision**: Admins and offboarding admins search through the provisioning user search. Team leads and delegated account administrators search through the collaborators search (`OCP\Collaboration\Collaborators\ISearch`, user type only), which already applies the instance's enumeration and "share with group members only" restrictions. The server validates the chosen successor again on save with `IShareManager::currentUserCanEnumerateTargetUser` for non-admin actors; knowing a UID is not enough. *Me* is always offered first.
- **Rationale**: FR-006/007; keeps the picker from becoming a way around account-search privacy.

---

## Plans and scheduling

### R-07 Meaning of `scheduled` and `in_handover`

- **Decision**: `in_handover` = open plan whose cutoff is in the future (preview and personal-folder functions active). `scheduled` = open plan that is due immediately (last working day today or earlier, or an edit moved the cutoff into the past); no preview is provisioned and the next scheduler run picks it up. A plan is *open* until it is `completed` or `cancelled` (so `executing` and `failed` plans still block a second plan for the same leaver); it is *editable* only in `scheduled` and `in_handover`.
- **Rationale**: FR-001 lists both states while FR-008 starts the handover period at save; this reading gives each state one meaning and matches "immediate termination: no handover period".
- **Alternatives**: `scheduled` as a short technical state before notifications are sent (rejected: not observable, no value).

### R-08 One open plan per leaver, one run per plan

- **Decision**: Table `offb_plans` has a nullable column `open_key` that holds the leaver's UID while the plan is open and `NULL` afterwards, with a unique index. "Start a plan for a leaver who has one" catches the unique violation and updates instead (FR-005). A run is claimed with a compare-and-set `UPDATE … SET run_token = :t, run_heartbeat = :now WHERE id = :id AND run_token IS NULL`; steps update the heartbeat; a token whose heartbeat is older than 6 hours can be taken over only by an explicit admin retry. Every step is written so that repeating it is harmless (R-12).
- **Rationale**: FR-005, FR-032, edge case "two cutoff runs". A single-column unique index with NULLs behaves the same on SQLite, MySQL/MariaDB, PostgreSQL and Oracle.
- **Alternatives**: `ILockingProvider` (rejected: locks may live in a memcache with a TTL shorter than a file transfer); application-level check-then-insert (rejected: racy).

### R-09 Cutoff timing

- **Decision**: `CutoffSchedulerJob` is a time-sensitive `TimedJob` with a 5-minute interval. For each due plan it claims the run, executes step 1 (disable and revoke) inline, then queues `RunCutoffJob` (`QueuedJob`) for the remaining steps. The cutoff instant is stored as a UTC timestamp computed from the last working day, the cutoff time and the instance time zone (`default_timezone` system config, fallback UTC).
- **Rationale**: FR-030 / SC-002 require the account to be unusable within 10 minutes; step 1 is cheap, the transfer is not. Requires cron every 5 minutes, which the spec lists as an assumption; a setup check warns when background jobs run in AJAX mode or the last cron run is older than 10 minutes.
- **Alternatives**: `IJobList::scheduleAfter` per plan (rejected: must be rescheduled on every edit and is lost if a job row is removed; a scan of an indexed column is simpler and self-healing).

### R-10 Step 1: disable and revoke

- **Decision**: In this order: `IUser::setEnabled(false)`; mark wipeable tokens for wipe (`OC\Authentication\Token\RemoteWipe::markAllTokensForWipe`); invalidate every other token (`OCP\Authentication\Token\IProvider::invalidateTokensOfUser($uid, null)` after wipe-flagged tokens are excluded, since a wipe token must survive to deliver the wipe); delete remember-me tokens (user config app `login_token`). The step is a no-op for parts already done.
- **Rationale**: FR-033. Disabled accounts are already rejected by session and token validation; revoking makes it hold on every device and after a later re-enable.

### R-11 Successor check at cutoff

- **Decision**: After step 1 and before each of steps 3–6 the engine verifies the successor exists, is enabled and differs from the leaver. On failure the plan becomes `failed` with reason code `successor_unavailable` at the first blocked step; step 2 (personal folders) still runs because it does not involve the successor. An admin or offboarding admin can replace the successor on a `failed` plan while step 3 has not completed (FR-009), then retry.
- **Rationale**: FR-034, acceptance scenario 2.5.

### R-12 Idempotent steps

- **Decision**: Each step has a row in `offb_steps` (state, attempts, figures as JSON, error code). Steps that touch many objects first write a work list to `offb_transfer_items` (one row per top-level entry, share, incoming share, group) and then process rows one by one, marking each done. A retry processes only rows not marked done.
- **Rationale**: FR-031 ("MUST NOT repeat completed steps or duplicate their effects") and FR-046 (the report is built from these rows).

---

## Files

### R-13 Handover preview

- **Decision**: An `IMountProvider` gives the successor of each `in_handover` plan a mount at `/<successor>/files/<name>` on the leaver's home storage, wrapped by: `Jail` to `files/`; a new `PersonalFolderFilter` wrapper (storage and cache) that makes marked folders and everything below them non-existent for listing, `getById`, search and direct paths; and `PermissionsMask` with read + share only. The mount class is marked so other code can recognise it (`HandoverPreviewMount`). The mount point name is `Handover from <display name>` after the same sanitising the ownership transfer uses, made unique with a numeric suffix, falling back to the UID if the sanitised name is empty or invalid, and stored on the plan so it is stable.
- **Rationale**: FR-014–017, FR-021/022. A mount is the only mechanism that reaches web, desktop, mobile and WebDAV with no client change; it is how shares and external storages already appear. It is a separate storage, so the home storage's quota wrapper does not count it. Previews/thumbnails, search and recent files all go through the storage/cache layer and so through the filter.
- **Alternatives**: A real user share from leaver to successor (rejected: appears in the leaver's share list, the leaver could revoke it, cannot hide sub-folders, and it would be transferred as a normal share); a separate web view (rejected: not available on sync clients).
- **Encryption**: if server-side encryption is enabled without master key, or the encryption manager reports the successor as not ready, no preview mount is created and the plan shows why. End-to-end encrypted folders are filtered like personal folders. Listed in the report as not handed over.

### R-14 Deleted files and versions in the preview

- **Decision**: The app registers a trash backend and a versions backend for the preview storage class through `info.xml` (`<trash><backend for=…>`, `<versions><backend for=…>`), the extension points `files_trashbin` and `files_versions` already offer. The versions backend lists the leaver's versions for a preview file and refuses `rollback` and `createVersion`. The trash backend adds the leaver's deleted items to the successor's *Deleted files* (original location shown under the preview folder) and refuses `restoreItem` and `removeItem`.
- **Fail-closed filter for deleted items**: a deleted item is shown only if (a) its recorded original folder still exists in the leaver's files and is not inside a personal folder, and (b) it is not recorded in `offb_personal_trash`. The app records an entry there whenever the leaver deletes something inside a marked folder, and when a folder is marked it records all existing trash entries whose original location is at or below the folder's path. Items that cannot be classified are hidden.
- **Rationale**: FR-015–017. Uses the clients' existing Versions tab and Deleted files view; read-only is enforced in the backend, not the UI.
- **Alternatives**: Virtual sub-folders inside the preview for deleted items (rejected: can collide with real folder names and looks like content that will be transferred).

### R-15 Shares made from the preview

- **Decision**: The successor shares with the normal sharing UI. Because the node's owner is the leaver, such a share is stored as owned by the leaver and initiated by the successor. A `BeforeShareCreatedEvent` listener enforces, for any node on a preview mount or on the home storage of a leaver with an open plan:
  - initiator is the successor via the preview → only user and group share types, permissions reduced to read, share permission never granted;
  - initiator is neither the leaver nor the successor (a recipient trying to re-share) → refused;
  - initiator is the leaver and the node is in a personal folder → refused (FR-025).
  A `ShareCreatedEvent` listener records preview shares in `offb_preview_shares`. They are deleted through `IShareManager::deleteShare` when the plan is cancelled, the successor is replaced, or the node becomes part of a personal folder. At cutoff they remain valid (they reference the file ID, not the mount) and are continued under the successor by step 4 like every other outgoing share.
- **Rationale**: FR-018/019. There is no "before share updated" event, so the rule that recipients cannot re-share is enforced where a re-share would be created, not by trusting the stored permission bits; write access cannot be added on update because the share manager caps permissions at the initiator's read-only node permissions. Both behaviours get explicit tests.

### R-16 Personal folders

- **Decision**: A mark stores plan ID and file ID (not the path), so it follows renames and moves. Marking is refused unless the node is a folder on the leaver's own home storage below the root (checked by storage and owner, not by path), has no shares by the leaver on it, above it or below it (`getSharesInFolder` recursively plus a walk up the parents; public links and e-mail shares included), and the plan is `in_handover`. Preview shares on or below the folder are deleted as part of marking. Nested marks are allowed and counted once for the size figure. The ZIP download streams the marked folders with the existing `OCP\AppFramework\Http\ZipResponse` from an endpoint only the leaver passes.
- **Deletion at cutoff (step 2)**: for each mark, mounts found inside the folder (received shares moved into it) are detached for the leaver only (`IShareManager::deleteFromSelf`); then the folder is deleted with the trash paused (`ITrashManager::pauseTrash`), which also removes its versions; then the trash entries in `offb_personal_trash` are removed permanently. Figures stored: count and bytes only.
- **Rationale**: FR-023–029, edge cases "content owned by others" and "items deleted from a personal folder".

### R-17 Notes

- **Decision**: Table `offb_notes` (plan, file ID, text ≤ 1000 characters, validated server-side). Only the leaver writes; the successor reads them through an OCS endpoint that checks the folder is visible in the preview (not personal) or, after cutoff, that the caller can read the transferred folder. Shown in a Files sidebar tab registered with `registerSidebarTab`, rendered with text interpolation only (never `v-html`), also on the transferred folder after cutoff (file IDs survive the transfer).
- **Rationale**: FR-020. Plain text in a separate table avoids writing files into the leaver's storage.

### R-18 File and share transfer (steps 3 and 4) ⚠ confirm

- **Decision**: Reuse `OCA\Files\Service\OwnershipTransferService` rather than re-implement it. It currently does file move, outgoing shares and incoming shares in one call with a fixed target name. A behaviour-preserving refactor exposes what the cutoff needs: an explicit target folder, and the three phases callable separately (move a path into a target; re-point previously collected outgoing shares; the incoming-share phase is not used by offboarding). The `files:transfer-ownership` command and the personal *Transfer ownership* setting keep their behaviour and get regression tests.
  - Step 3 writes the list of the leaver's top-level entries and the list of outgoing shares (ID and path relative to the files root) to `offb_transfer_items`, creates `Handover from <leaver> (<YYYY-MM-DD>)` in the successor's files (sanitised, unique), moves entries one by one. External storages and group folders are not moved. The successor's quota is not checked; the step records whether the successor ends up over quota.
  - Step 4 re-points each recorded share to the successor as owner with `IShareManager::updateShare`, as the existing service does; token, password hash, expiry, permissions, attributes and label are not touched. A share that cannot be continued is recorded with a reason.
- **Rationale**: FR-035/036; the spec asks to reuse the ownership-transfer facility and puts *changes to the command and the personal setting* out of scope, which this respects. AGENTS.md asks to reuse helpers instead of copying logic.
- **Alternatives**: Calling `transfer()` unchanged (rejected: wrong folder name, moves all incoming shares against FR-037, not resumable); copying the logic into the new app (rejected: duplicates ~700 lines of delicate code).
- **Encryption**: same preconditions as the existing service (successor ready for encryption; per-user keys → step fails with reason `encryption_not_transferable`).

### R-19 Incoming shares (step 5)

- **Decision**: For each user share whose recipient is the leaver:
  - sharer is the successor, or the successor already has access to the node → nothing;
  - share initiator **and** share owner each have a common group with the leaver other than `admin` → create an equivalent share from the same initiator to the successor through `IShareManager::createShare` (so every sharing policy of the instance is applied to the new recipient), with permissions and attributes copied and never widened, then remove the leaver's share and notify the sharer with a *Withdraw* action;
  - any other local sharer → store a re-share request and send a *Re-share with successor* notification;
  - federated incoming shares → listed in the report only.
  If policy refuses the new share (for example "share only with group members" and the successor is not in the sharer's group), it falls back to a re-share request.
- **Re-share action**: `POST` to an OCS endpoint as the signed-in sharer. The server checks the request belongs to the caller, is pending, the plan is completed and the successor is enabled, then creates the share as the caller through the share manager with the stored permissions. Dismissing does nothing.
- **Rationale**: FR-037, Story 5 scenarios 4–5. Creating instead of rewriting the recipient avoids bypassing sharing restrictions. Requiring both initiator and owner to be group colleagues is the conservative reading of "received individually from an account that shares a group" when the share is a re-share.

---

## Roles

### R-20 Role handover caps (step 6)

- **Decision**: The cap is computed at cutoff from the *current* rights of `successor_set_by`:
  | Who last set the successor | Group membership | Group-admin assignments |
  |---|---|---|
  | member of `admin` | all groups except `admin` | all |
  | offboarding admin, delegated account admin, HR connector | all except `admin` and groups that carry any delegated admin section | all except for those groups |
  | team lead (group admin) | only groups that person currently administers | none |
  | account no longer exists, is disabled, or has lost all of the above | none | none |
  `successor_set_by` changes only when the successor value changes (create, edit, HR event, replacement on a failed plan). A plan applied from a Setup sample uses the applying admin. Everything withheld is recorded per group with a reason and listed in the report; admins and offboarding admins are notified. The leaver's memberships are not touched. Additions use `IGroup::addUser` / `ISubAdmin::createSubAdmin`, skip what the successor already has, and are recorded per item for audit.
- **Rationale**: FR-041–044, SC-007. "Groups that carry delegated administration rights" = group IDs present in the authorised-groups table for any settings class.
- **Note**: group backends that do not support adding members (for example LDAP groups) → recorded as withheld with reason `backend_read_only`.

---

## Notifications, report, audit

### R-21 Notifications, e-mail, activity

- **Decision**: In-app via `OCP\Notification` with an `INotifier` in the app; e-mail via `IMailer` templates, skipped silently when no mail server is configured or the recipient has no address; activity via an `OCP\Activity` provider and setting. The manager's optional message is plain text, length-limited (500 characters), and inserted as text into notification and e-mail.
- **Rationale**: FR-011, FR-070; all three are existing facilities.

### R-22 Audit log

- **Decision**: The app dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` for every item in FR-069; `admin_audit` already logs these, so `admin_audit` is not changed. Messages carry plan ID, leaver, successor, actor or connector name, and never file or folder names. Rejected connector requests are aggregated per connector per hour by a timed job.
- **Rationale**: FR-039, FR-069, FR-027.

### R-23 Events for other apps

- **Decision**: Typed events in `OCA\Offboarding\Events`: `PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent`, `CutoffStartedEvent`, `CutoffCompletedEvent`, each exposing plan ID, leaver UID and successor UID only.
- **Rationale**: FR-040. Bundled apps publish their events in their own namespace (as `files_sharing` and `files_trashbin` do); moving them to `OCP` can follow once the shape is proven.

### R-24 Report and PDF ⚠ confirm

- **Decision**: The report is built from `offb_steps` and `offb_transfer_items` on demand, so it has no table of its own. It is shown in the web UI and sent as a notification plus e-mail. For the PDF, a PDF library is required; none could be confirmed as bundled because `3rdparty` is not checked out in this workspace. The implementer must first check `nextcloud/3rdparty`; if none is present, propose `dompdf/dompdf` (LGPL-2.1, compatible with AGPL-3.0-or-later) in a PR to `nextcloud/3rdparty` after verifying the package name and licence on Packagist. Until that is merged, the download endpoint is not shipped; the HTML report and e-mail do not depend on it.
- **Rationale**: FR-045/046. AGENTS.md forbids unverified dependencies.
- **Alternatives**: A hand-written PDF writer (rejected: no reliable Unicode support for names without embedding fonts); client-side print-to-PDF only (kept as fallback wording in the UI, does not satisfy "downloadable as PDF" through the API).

### R-25 Telemetry ⚠ confirm

- **Decision**: The app computes the five aggregate figures of FR-071 in a `StatisticsService` (no identities, from plan and step rows; "opened the preview" is a timestamp set the first time the preview root is listed by the successor). Sending them is the job of the separate `survey_client` app, which is not part of this repository and has no `OCP` extension point here. The integration (a category class in `survey_client`) is a follow-up in that repository; in this repository the figures are available through `occ offboarding:stats`.
- **Rationale**: Repository scope rule in AGENTS.md.

### R-34 Out-of-office (step 7) ⚠ confirm

- **Decision**: Written through `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence` with first day = cutoff date, replacement = successor, and the message built from the configured template by plain string replacement of `{name}`, `{organisation}` (theming name) and `{successor}`. The absence record requires a last day, so "no end date" is stored as `9999-12-31`. The short status text is the same message truncated. If the `dav` absence feature is unavailable the step is recorded as `skipped` with a reason and listed in the report.
- **Rationale**: FR-038; reuses the existing out-of-office facility, which is what mail and other apps read through `IAvailabilityCoordinator`.
- **Alternatives**: Extending the absence model with an open end (rejected for this feature: changes the `dav` schema and every consumer).

---

## HR connector

### R-26 Endpoints

- **Decision**: Two public routes on a plain controller (JSON, not OCS envelope), marked `#[PublicPage]`, `#[NoCSRFRequired]`, `#[BruteForceProtection]` and `#[AnonRateLimit]`:
  - `POST /index.php/apps/offboarding/hr/{token}/events`
  - `GET  /index.php/apps/offboarding/hr/{token}/events/{reference}`
  `{token}` is 32 characters from `ISecureRandom` (≈190 bits), unique-indexed. Body limit 64 KiB, enforced before parsing.
- **Rationale**: FR-049, FR-064. Machine callers get stable, simple URLs; the internal API stays OCS.

### R-27 Request signature

- **Decision**: Headers `X-Offboarding-Timestamp` (Unix seconds) and `X-Offboarding-Signature: v1=<hex>`, where the value is `HMAC-SHA256(secret, "v1\n" + timestamp + "\n" + METHOD + "\n" + canonical-target + "\n" + SHA256hex(raw body))`. `canonical-target` is the app-relative path (`/hr/{token}/events[/{reference}]`) plus the raw query string, so it does not depend on web root or reverse-proxy rewriting. Compared with `hash_equals`. Accepted window: timestamp not older than 300 s and not more than 30 s ahead of server time. For unknown tokens the same computation runs against a fixed dummy secret so timing does not differ.
- **Rationale**: FR-051. The 30 s forward tolerance is an interpretation of "in the future": without it, ordinary clock drift rejects valid requests. Replay of an event inside the window is neutralised by event-ID idempotency (FR-055).

### R-28 Secret

- **Decision**: 32 random bytes, shown once as text in the create/rotate response, stored encrypted with `ICrypto::encrypt` (it must be recoverable to compute HMACs, so it cannot be hashed). It is excluded from the entity's JSON serialisation and from every log context. Rotation overwrites the stored value in the same statement.
- **Rationale**: FR-048.

### R-29 States

- **Decision**: `setup` → `live` on the first validly signed event; `paused` is a flag on top (`paused_at`), so resume returns to the previous state and Live can never fall back to Setup. Unsigned events are accepted only when state is `setup`, not paused, and `setup_until` (7 days after creation or the last admin action) has not passed; they are stored as `sample` (payload kept, at most 500 per connector, oldest removed) and never queued for processing. Every failure answers `401 {"error":"unauthorized"}` with an identical body for unknown, deleted, paused, expired-setup and bad-signature cases. Unsigned samples and signed events get the same `202` shape.
- **Rationale**: FR-052/054, edge case "responses do not reveal …".

### R-30 Processing

- **Decision**: The controller validates, stores the event (`received`) and answers `202 {"status":"accepted","reference":…}` or `200 {"status":"duplicate","reference":…}`; it does no matching. `ProcessHrEventJob` (queued) applies the field mapping, matches accounts and calls the same `PlanService` methods the UI uses, with an *HR actor* whose rights are those of an offboarding admin and whose source is the connector. Outcomes: `processed`, `unmatched`, `conflict`, `rejected_admin_leaver`, `invalid`. The plan ID is available through polling and callbacks, not in the acknowledgement.
- **Field mapping**: per connector, a map from the five canonical fields to dotted paths in the payload, plus an optional date format. Presets are data files per HR product; `generic` ships first, vendor presets from the PRD are added as data without code changes.
- **Matching**: `IUserManager::getByEmail` must return exactly one account (enabled, for the successor); alternatively by UID when the connector is configured for a stable identifier. The connector settings show a warning when `allow_user_to_change_email` is not `false`.
- **Rationale**: FR-050, FR-055–059.

### R-31 Callbacks

- **Decision**: Each connector has a list of approved destinations, each an origin (scheme, host, port) with a flag *internal network allowed* that only an admin can set. A callback URL from an event is used only if it parses, has no user-info, and its origin equals an approved origin; otherwise the connector's default callback URL is used and the substitution is logged. Requests are sent by `SendCallbackJob` with `IClientService`: redirects disabled (a 3xx counts as failure), 10 s timeout, `allow_local_address` only for destinations flagged internal, otherwise the client's normal local-address protection applies. Signed like requests (R-27). The response status and the first 2048 bytes of the body are stored for polling. Retries: 1, 5, 15, 60 minutes, then hourly until 24 hours after the first attempt, via `IJobList::scheduleAfter`.
- **Rationale**: FR-060–063, SC-008.
- **Alternatives**: Following redirects when the target is also approved (rejected: more code and risk for no stated need).

---

## Frontend

### R-32 Entry points

- **Decision**: Vue 3 + TypeScript with `@nextcloud/vue`, built by the root Vite config (new `offboarding` module): `settings-admin` (settings, connectors, delivery log, plans with retry), `settings-personal` (*My offboarding*), `settings-users` (adds *Start offboarding* via `OCA.Settings.UserList.registerAction`, loaded through the settings app's `BeforeTemplateRenderedEvent` for the account list), `files-init` (personal-folder action and marker, notes sidebar tab). Visibility of actions in the UI is cosmetic; every rule is enforced on the server.
- **Rationale**: These are the existing extension points; no change to the settings or files front-ends is needed.

### R-33 Tests

- **Decision**: PHPUnit under `apps/offboarding/tests` (unit tests for services, authorisation matrix, signature, mapping, role caps; DB-group tests for mappers, the preview mount/filter and transfer steps), run with `./autotest.sh sqlite apps/offboarding`; Vitest specs beside components; Playwright end-to-end under `tests/playwright/e2e/offboarding`. Security-relevant rules each get a negative test (a test that fails if the check is removed).
- **Rationale**: Repository test rules in AGENTS.md.
