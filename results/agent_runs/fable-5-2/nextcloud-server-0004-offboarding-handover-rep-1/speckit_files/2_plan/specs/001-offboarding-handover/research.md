# Phase 0 Research: Offboarding and Handover

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-24

Each entry records a decision taken for the plan, why, and what else was considered. Nobody was available to answer questions during planning, so every open point was decided here. Points that could not be confirmed by reading the code alone are collected under [Items to verify during implementation](#items-to-verify-during-implementation).

Findings refer to this checkout (Nextcloud 36.0.0 dev, `version.php`).

---

## 1. Where the feature lives

**Decision**: A new bundled app `apps/offboarding` (app ID `offboarding`, namespace `OCA\Offboarding`), shipped and enabled by default. One behaviour-preserving extension of `OCA\Files\Service\OwnershipTransferService` in `apps/files` (see 6).

**Rationale**: The spec assumes a bundled app that is active by default (FR-053). Recent bundled apps (`apps/files_reminders`, `apps/webhook_listeners`) show the conventions to follow: `appinfo/info.xml`, `lib/{AppInfo,BackgroundJob,Command,Controller,Db,Listener,Migration,Notification,Service,Settings}`, `src/` for the Vue front end, `tests/`, committed `composer/` autoloader, `openapi.json`.

Registering a bundled app touches these existing files: `core/shipped.json` (`shippedApps` and `defaultEnabled`), `.gitignore` (`!/apps/offboarding`), `psalm.xml`, `vite.config.ts` (entry points), `.tx/config`, `REUSE.toml` (l10n and image entries), `.github/CODEOWNERS`, `build/integration/behat.php` and `.github/workflows/integration-sqlite.yml` (integration suite), root `openapi.json` (generated).

**Alternatives considered**: Adding the logic to `apps/settings` and `apps/files` directly. Rejected: it spreads one feature over three apps, cannot be disabled as a unit, and makes the delegated admin section awkward.

---

## 2. Who may manage a plan (FR-009 to FR-012)

**Decision**: One service, `PlanAuthorizationService`, answers every permission question and is called by every controller, command, job and notification action before anything is read or changed. It mirrors `UsersController::setEnabled()` in `apps/provisioning_api`:

| Actor | Test | May manage |
|---|---|---|
| Instance admin | `IGroupManager::isAdmin()` | anyone except themselves and the last enabled instance admin |
| Offboarding admin | member of a group authorised for `OCA\Offboarding\Settings\Admin` (delegation table, `AuthorizedGroupMapper::findAllClassesForUser()`) | any leaver who is not an instance admin |
| Delegated user admin | `IGroupManager::isDelegatedAdmin()` | any leaver who is not an instance admin |
| Team lead | `ISubAdmin::isUserAccessible($actor, $leaver)` and app setting `team_leads_enabled` | members of groups they administer who are neither instance admins nor delegated admins |
| HR connector | signed event | as offboarding admin; instance-admin leavers are held |

- `isUserAccessible()` returns `true` when actor and target are the same account, so the self check runs first.
- Both `isAdmin()` and `isDelegatedAdmin()` already honour the "admin actions only from allowed IP ranges" restriction; the plan inherits it.
- Start, edit and cancel carry `#[PasswordConfirmationRequired]`, the same attribute `disableUser` uses.
- Visibility (FR-011) is a separate method. A caller who may not see a plan gets the same `404` as for a plan that does not exist.
- An **administrative group** is the `admin` group plus every group that appears in the settings delegation table for any settings class.

**Rationale**: The spec names the account-disable rule as the model. Reusing the same manager calls keeps both rules in step if core changes them.

**Alternatives considered**: `#[SubAdminRequired]`-style middleware attributes only. Rejected: they answer "is this person some kind of admin" but not "for this leaver", and FR-010 wants the check at the moment of each action, including in background jobs and notification actions where no middleware runs.

---

## 3. Plan storage and the one-open-plan rule (FR-001, FR-003)

**Decision**: Table `offboarding_plans` with a nullable, uniquely indexed column `open_leaver` that holds the leaver UID while the plan is open (`scheduled`, `in_handover`, `executing`, `failed`) and `NULL` once it is `completed` or `cancelled`. Starting a plan for a leaver with an open plan goes through the edit path, with the edit permission check.

**Rationale**: The rule is enforced by the database, so two simultaneous requests or an HR event racing a team lead cannot create two plans. A single nullable unique column behaves the same on SQLite, MySQL/MariaDB, PostgreSQL and Oracle.

**Alternatives considered**: Check-then-insert in PHP (racy); a partial unique index (not portable across the supported databases).

---

## 4. Cutoff time and scheduling (FR-002, FR-026, SC-002)

**Decision**:
- The plan stores `last_working_day` (date), `cutoff_time` (`HH:MM`) and the derived `cutoff_at` (UTC). The instance time zone is the system setting `default_timezone` (fallback UTC), the same source `OC\DateTimeZone` uses.
- `BackgroundJob\CutoffScheduler` is a time-sensitive `TimedJob` with a 60-second interval. On each run it claims every due plan, runs step 1 (disable) straight away, and queues one `BackgroundJob\RunCutoff` `QueuedJob` per plan for the remaining steps.
- Immediate cutoff (FR-004) does the same inside the request: claim, run step 1, queue the rest.
- A setup check warns when background jobs are not run by system cron, because only cron at the recommended five-minute interval can meet "within 5 minutes".

**Rationale**: Disabling the account is fast and is the part with a deadline; moving files can take long and must not delay other leavers due at the same minute. `apps/files` already runs ownership transfers as queued jobs.

**Alternatives considered**: One job that does everything per plan in sequence (one large account delays every other cutoff); scheduling one job per plan at creation (edits to the date would need the job found and rewritten).

---

## 5. Cutoff engine: steps, failure, retry, single run (FR-026 to FR-028)

**Decision**:
- Each step is a class implementing an internal `ICutoffStep` (`run(Plan, StepState): StepResult`). `CutoffRunner` executes them in the fixed order of FR-026 and records each outcome in `offboarding_steps` (one row per plan and step: status, attempts, error code, counts, internal resume state).
- **Claiming** is a single conditional `UPDATE` (`status → executing`, new `run_token`, where the plan is still `scheduled`/`in_handover` and due, or `failed` for a retry). Only the caller that changed one row runs the plan.
- The runner updates a heartbeat on the plan between steps and during long steps. A plan in `executing` whose heartbeat is older than 30 minutes is resumed once by the scheduler; if that run also stalls the plan becomes `failed` with reason `interrupted`.
- A step that throws stops the run; the plan becomes `failed` with the step name and a reason from a fixed list (for example `successor_unavailable`, `quota_exceeded`, `backend_refused`), plus a log reference. Free-text exception messages are logged, not shown, since they may contain paths.
- Retry (`failed → executing`) starts at the first step that is not `done`. Every step is written to be safe to re-enter.
- If the successor is missing or disabled when cutoff starts, step 1 runs and the run then fails with `successor_unavailable`; the retry request may carry a new successor (FR-027), validated like any successor.

**Rationale**: Separate step rows give the report, the audit log and the failure-rate metric (FR-059) one source. The conditional update needs no lock service and works identically from web, cron and `occ`.

**Alternatives considered**: `ILockingProvider` locks (TTL-based, not durable across a crashed worker); a JSON progress column on the plan (harder to query per step).

---

## 6. Moving files and shares (FR-026 steps 3 to 5, FR-060)

**Finding**: `OwnershipTransferService::transfer()` already checks quota, moves the home contents, continues the outgoing shares of every type with their tokens, passwords and expiry, and moves incoming shares. It does all of that in one call, names the target folder itself (*Transferred from … on …*), moves **every** incoming share, and aborts when it meets an end-to-end encrypted folder.

**Decision**: Extend the service without changing what `transfer()` does:
- Extract its phases into a second public entry point that takes an options object and returns a result object. Options: target folder name; what to do with content that cannot be moved (abort, as today, or skip and report); a filter deciding which incoming shares move; whether outgoing-share restoration runs now or is returned as a list for a later call. Result: file count, size, skipped paths, outgoing shares continued, incoming shares moved.
- `transfer()` keeps its signature and calls the new entry point with options that reproduce today's behaviour. The existing tests in `apps/files/tests` stay unchanged and must pass; `occ files:transfer-ownership` and the personal *Transfer ownership* setting are untouched (FR-060).
- Step 3 calls it for files, with the target *Handover from <leaver> (<last working day>)* in the successor's language. The quota check happens before anything moves (edge case *Successor out of space*).
- Step 4 continues outgoing shares from the list step 3 stored in its step state, then re-points shares the successor made from the preview (see 8).
- Step 5 handles incoming shares itself (see 7), using the filter so the service moves none on its own.
- End-to-end encrypted folders, external storage and team folders are skipped and listed in the report.

**Rationale**: AGENTS.md asks to reuse helpers rather than re-implement them; the share-continuation code in that service is intricate and already tested. Splitting it into callable phases is the smallest change that lets cutoff record and retry steps separately.

**Alternatives considered**: Calling `transfer()` as it is (cannot split steps, wrong folder name, moves all incoming shares, aborts on E2EE). Copying the logic into the new app (duplication of security-relevant sharing code).

---

## 7. Incoming shares (FR-026 step 5)

**Decision**:
- "Member of the leaver's own groups" means: sharer and leaver have at least one group in common at cutoff time.
- For such a share: the successor receives a share of the same item from the same sharer with exactly the leaver's permissions. If the successor already has access to that item from that sharer, nothing is changed. The sharer gets a notification with a *Withdraw* action.
- For every other incoming user share: a row in `offboarding_reshare_req` and a notification to the sharer with a *Re-share with successor* action. The action calls an endpoint as the sharer, which re-checks that the request is theirs, that the share still exists and that they may still share the item, and then creates the share with the leaver's permissions.
- Incoming **group** shares are not copied: the successor gets them by joining the group in step 6, or not at all if the group is withheld or pending.
- Re-shares the leaver made of received items continue only if the successor ended up with the underlying incoming share; otherwise they are ended and counted in the report.

**Rationale**: Follows the spec literally, including "never more" permissions and the limitation it accepts for instances with one common group.

**Alternatives considered**: Moving the leaver's share row to the successor (`IManager::moveShare`). Rejected as the default because it would overwrite a share the successor may already hold with different permissions.

---

## 8. Handover preview (FR-014 to FR-020)

**Decision**:
- `Mount\HandoverMountProvider` implements `OCP\Files\Config\IMountProvider`. For the user whose file system is being set up it returns one mount per plan in `in_handover` where that user is the current successor, at `/<successor>/files/Handover from <leaver name>` (a counter is appended on a name clash).
- The mounted storage is the leaver's home storage, wrapped in this order: `Jail` to the `files` folder, `PersonalFolderExclusion` (hides marked folders and end-to-end encrypted folders from listings, lookups, search and the file cache), `PermissionsMask` (read and share only), and a marker class `HandoverPreviewStorage` so other code can recognise it with `instanceOfStorage()`.
- Only the home storage is mounted. Shares the leaver received, external storage and team folders are separate mounts in the leaver's account and therefore never part of the preview (FR-015).
- No copy and no sync: the preview is a live read-only view (FR-015, acceptance 3.2).
- **Versions**: a read-only `IVersionBackend` registered for `HandoverPreviewStorage` in `info.xml`. It lists and reads the leaver's versions; `createVersion` and `rollback` refuse.
- **Deleted files**: a second read-only mount inside the preview, *Deleted files*, backed by the leaver's trash with original names, minus items whose original location is inside a personal folder.
- Because the mount provider only answers for the current successor of an `in_handover` plan, the preview disappears when the plan is cancelled, the successor is replaced, or the file-transfer step completes (FR-020), and nobody else can reach it by any path (acceptance 3.8). The successor's cached mounts are refreshed on those changes.

**Sharing from the preview (FR-017, FR-008, FR-018)**:
- A listener on `BeforeShareCreatedEvent` applies to every share whose item belongs to a leaver with an open plan and is not being shared by the leaver. It allows the share only if the sharer is that plan's successor, the type is user or group, and the permissions are read-only; everything else (public link, email, federated, re-shares by recipients) is refused.
- Created shares are recorded in `offboarding_prev_shares`. They are deleted when the plan is cancelled or the successor is replaced, and re-created on the transferred items at cutoff for the same recipients.
- Core has no "before share updated" event, so read-only cannot be enforced at update time by a listener. Instead a storage wrapper is applied to the recipient's mount of every recorded preview share: it adds the same `PersonalFolderExclusion` and a read-only mask. Whatever the share row says, the recipient's effective access stays read-only without re-share, and personal folders stay hidden.

**Rationale**: Mount providers and storage wrappers are how `files_sharing`, `files_trashbin` and external storage already present foreign storage; they work the same over web, WebDAV and all clients, which FR-014 requires.

**Alternatives considered**:
- A custom `ITrashBackend` so the leaver's deleted files show in the successor's *Deleted files*. Rejected: `TrashRoot::delete()` (empty trash) calls `removeItem()` on every root item of every backend, so the successor's "empty trash" would either fail or delete the leaver's data.
- Creating a real share from leaver to successor. Rejected: shows nothing of trash or versions, appears to the leaver as a share they made, and is accepted or declined by the recipient.
- Periodic copy. Rejected by FR-015.

---

## 9. Personal folders (FR-021 to FR-025)

**Decision**:
- A marking is the folder's file ID in the leaver's home storage. No name or path is stored, so renames and moves follow automatically and nothing in the database, a log or a backup of the app's tables reveals the name (FR-023).
- Marking is allowed only when the node is a folder on the leaver's own home storage (not a mount point of a share, team folder or external storage, and not inside one).
- Counts and total size for managers and the successor are computed from the file cache at read time.
- The ZIP is streamed with the existing `OC\Streamer` (`deepdiver/zipstreamer` is already in `3rdparty`), by a controller that only serves the signed-in leaver.
- Deletion at cutoff (step 2), in this order per marked folder: end shares on it and inside it; remove from the leaver's trash every item whose recorded original location is inside it, with its versions; delete the folder with the trash paused (`ITrashManager::pauseTrash()`), so nothing passes through *Deleted files*. Anything inside that is a mount of someone else's storage is detached from the leaver, never recursed into.
- The 3-day reminder is sent by a `TimedJob`; the plan stores when it was sent and the value is cleared when the cutoff time changes.

**Rationale**: Storing only the ID is the simplest way to keep names secret from everyone but the leaver. Refusing foreign storage at marking time and again at deletion time gives two independent guards for "deletion only ever removes the leaver's own data".

**Alternatives considered**: Storing the path (leaks names, breaks on rename); a system tag (visible to others).

---

## 10. Role handover (FR-029 to FR-032)

**Decision**:
- The plan stores who last set the successor and in which capacity (`admin`, `offboarding_admin`, `delegated_admin`, `team_lead`, `connector`).
- At cutoff, for each group the leaver is in or administers:
  - administrative group → **withheld**, listed in the report, never offered for one-click completion;
  - capacity `team_lead` → handed over only if that person still administers the group at cutoff time; otherwise **pending**;
  - any other capacity → handed over, provided the person still holds that capacity at cutoff; otherwise **pending**.
- Pending and withheld items are rows in `offboarding_pending_roles`. An instance admin or offboarding admin completes all pending rows of a plan in one action.
- Groups whose backend cannot add members (for example LDAP) are reported as skipped.
- The leaver's memberships are not touched (FR-032).

**Rationale**: Checking the capacity both when the successor is named and again at cutoff means a team lead who lost a group in the meantime cannot pass it on (SC-010).

**Alternatives considered**: Deciding only at naming time (stale by cutoff); deciding only at cutoff by the creator (wrong person after a successor change by someone else).

---

## 11. Disable step (FR-026 step 1)

**Decision**: In this order: `IUser::setEnabled(false)` and confirm with `isEnabled()` (a backend that manages the enabled state itself may refuse; then the step fails with `backend_refused`); mark wipe-capable tokens with `RemoteWipe::markAllTokensForWipe()`; invalidate every other token (sessions and app passwords); delete the remember-me tokens stored for the account.

**Rationale**: `IProvider::invalidateTokensOfUser($uid, null)` would also remove the tokens that carry the wipe instruction, so wipe marking comes first and those tokens are kept.

**Alternatives considered**: Relying on the disabled flag alone. Rejected: the spec asks for sessions, app passwords and remembered logins to be revoked, and tokens would otherwise come back to life if the account were re-enabled.

---

## 12. Out of office (FR-026 step 7)

**Finding**: `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` needs a first and a last day as `YYYY-MM-DD` strings and accepts a replacement user. There is no open-ended absence.

**Decision**: Use that service with the cutoff day as first day and `9999-12-31` as last day, the successor as replacement, and the message built from the configured template. The placeholders are `{name}`, `{organisation}` (the instance's theming name) and `{successor}`; the result is plain text.

**Rationale**: Reuses the existing capability the spec assumes. `dav` is an always-enabled app.

**Alternatives considered**: Adding a real "no end date" to the absence model in `apps/dav`. Better in the long run but a separate change to another app's data model and API; proposed as a follow-up.

---

## 13. Handover report and PDF (FR-033, FR-034)

**Finding**: Neither this repository nor `nextcloud/3rdparty` (its `composer.json` was checked) contains a PDF library.

**Decision**:
- The report is a structured record built from the step rows (counts and sizes only) and stored on the plan. In-app view, email (`IMailer` with an `IEMailTemplate`) and PDF all render from it.
- PDF rendering uses `dompdf/dompdf` (`^3.1.6`, LGPL-2.1, checked on Packagist on 2026-12-24; it needs `masterminds/html5`, `dompdf/php-font-lib`, `dompdf/php-svg-lib`). It is added through the `3rdparty` submodule like every other PHP dependency. It is configured with remote resources, PHP evaluation and JavaScript off and a chroot to an empty directory; the HTML comes from a fixed template with every value escaped.
- The download endpoint checks that the caller is the plan creator, the successor, an offboarding admin or an instance admin.

**Rationale**: Display and group names need full Unicode, which rules out a hand-written PDF writer limited to the built-in fonts. dompdf bundles DejaVu and has the smallest dependency tree of the maintained options. 3.1.6 is the first release without the published advisories affecting earlier 3.1.x versions.

**Alternatives considered**:
- `tecnickcom/tc-lib-pdf` (LGPL-3.0-or-later): twelve further packages, and its current release was published on the day of planning.
- `tecnickcom/tcpdf`: marked by its author as deprecated in favour of the above.
- `mpdf/mpdf`: GPL-2.0-only, not compatible with AGPL-3.0-or-later.
- Converting through an office app: not guaranteed to be installed.

**Needs agreement**: a new server-wide dependency is a maintainer decision and a change in a second repository. If it is declined, the fallback is an HTML report with a print stylesheet, and FR-033's "downloadable as PDF" becomes an open point for the spec owner.

---

## 14. HR connector: receiving events (FR-035 to FR-045)

**Decision**:
- **Address**: `POST /apps/offboarding/hr/{connectorKey}/events`, where `connectorKey` is 32 random bytes from `ISecureRandom`, URL-safe encoded (FR-045). A public, CSRF-exempt controller; no session.
- **Signature**: headers `X-Offboarding-Timestamp` (Unix seconds) and `X-Offboarding-Signature: sha256=<hex>`. The signature is HMAC-SHA256 with the connector secret over `timestamp`, HTTP method, request path with query string, and the raw body, joined with newlines. Comparison uses `hash_equals`. A timestamp more than 300 seconds from server time is rejected before anything else is looked at.
- **Secret**: 32 random bytes, shown once. HMAC verification needs the secret itself, so it is stored encrypted with `ICrypto` and never returned by any endpoint, command or log.
- **States**: the full matrix is in [contracts/hr-connector-api.md](./contracts/hr-connector-api.md). In short: only a valid signature can lead to a plan change in any state; Setup additionally stores unsigned payloads for field mapping and answers them with a fixed body; Live answers unsigned requests with `401` and stores nothing; Paused, deleted and unknown connectors answer alike.
- **Setup recording limits (FR-043)**: at most 50 unsigned payloads per connector, 64 KB each, 10 per minute per source address, and none once the connector is Live or 14 days old.
- **Throttling (FR-045)**: `#[BruteForceProtection]` on signature failures, `#[AnonRateLimit]` on the endpoints.
- **Processing is asynchronous**: the request stores the event and answers `202` with an opaque reference; a queued job matches accounts and creates or changes the plan. The answer therefore cannot depend on whether an address matched (FR-039).
- **Deduplication (FR-036)**: unique index on connector and event ID. Log pruning to 500 entries per connector blanks the payload of older rows but keeps the row until it is 30 days old and its plan is closed.
- **Email matching (FR-037)**: candidates come from `IUserManager::getByEmail()`. An address counts for an account if one of these holds: the account cannot change its own email (`IUser::canChangeEmail()` is false, which covers directory-managed accounts and instances that forbid it); the email property is marked verified in `IAccountManager`; or the app has recorded that the current address was set by someone other than the account holder (a listener on `UserChangedEvent` keeps that flag and clears it when the holder changes the address). Exactly one counting account must remain, otherwise the event is `unmatched`.
- **Held events (FR-038)**: a leaver who is an instance admin puts the event in `held` until an instance admin confirms it in the delivery log.
- **Applying a recorded Setup event (FR-042)**: an admin action in the delivery log. It runs the normal create path with that admin as actor, so their own permission limits apply.

**Rationale**: Each choice implements one of the spec's tightened decisions. Asynchronous processing is the simplest way to make the acknowledgement independent of account existence and keeps the public endpoint cheap.

**Alternatives considered**: Bearer token instead of HMAC (the spec requires a signature that binds the request); `OCP\Security\Signature` (built for key-pair HTTP signatures between Nextcloud servers, not shared-secret webhooks); storing only a hash of the secret (cannot verify an HMAC with it).

---

## 15. HR connector: callbacks and polling (FR-049 to FR-052)

**Decision**:
- A connector has a default callback address and a list of approved destinations. Each destination is a scheme, host and port, with a flag *internal network allowed*.
- The target of a callback is the callback address of the signed event if it matches an approved destination, else the default address. A refused address is noted in the delivery log.
- Sending uses `IClientService` with automatic redirects off. Up to three redirects are followed by the app itself, each hop checked against the approved list. Local addresses are requested with the client's `allow_local_address` option only for destinations flagged for it; for all others the app checks the host with `IRemoteHostValidator` before sending, so the rule holds even where the instance-wide `allow_local_remote_servers` setting is on.
- The body is the status message of FR-049, signed the same way as incoming requests so HR can verify it.
- Retries: a row per pending callback in `offboarding_callbacks` with attempt count and next attempt time, worked off by a `TimedJob` on the schedule 1, 5, 15, 60 minutes and then hourly, up to 24 hours.
- Polling: `GET /apps/offboarding/hr/{connectorKey}/events/{eventId}`, signed as above (the path is part of the signed string, so a signature for one event cannot be used for another). The answer is the callback payload plus the last attempt (time, status code, first 2 KB of the response body). Only events of that connector are found.

**Rationale**: Implements the approved-destination rule of the spec with the platform's HTTP client, which already pins DNS results and blocks local addresses unless told otherwise.

**Alternatives considered**: Letting the client follow redirects (a redirect could leave the approved list); reusing `webhook_listeners` (it sends event payloads to admin-configured URLs but has no per-connector signing, retry schedule or allow-list).

---

## 16. Settings, delegation and command line (FR-053 to FR-055)

**Decision**:
- `Settings\AdminSection` (ID `offboarding`) and `Settings\Admin implements IDelegatedSettings`. Its `getAuthorizedAppConfig()` lists exactly the app's three settings. Every admin endpoint carries `#[AuthorizedAdminSetting(settings: Admin::class)]`, the pattern `webhook_listeners` uses.
- Settings are app config values declared in a config lexicon: `team_leads_enabled` (bool, `true`), `default_cutoff_time` (`18:00`), `ooo_template`.
- `Settings\Personal` shows **My offboarding**; `getSection()` returns `null` unless the signed-in user is the leaver of an open plan.
- The **Start offboarding** entry on the Accounts page is registered through the existing `OCA.Settings.UserList.registerAction` hook; the script is loaded by a listener on the Accounts page's script-loading event.
- Commands: `offboarding:plans:list`, `offboarding:plans:retry`, `offboarding:connectors:list` (see [contracts/occ-commands.md](./contracts/occ-commands.md)).

**Rationale**: All of these are existing extension points; no change to `apps/settings` is needed.

---

## 17. Notifications, email, activity, audit, events, telemetry (FR-007, FR-056 to FR-059)

**Decision**:
- **Notifications**: one `INotifier` registered with `registerNotifierService()`. Subjects carry IDs and counts only; texts are built at display time in the reader's language.
- **Email**: `IMailer` and `IEMailTemplate`. The manager's optional message is included as plain text.
- **Activity**: an activity provider and setting declared in `info.xml` (FR-057).
- **Audit**: the app dispatches `OCP\Log\Audit\CriticalActionPerformedEvent` for every item in FR-056; `admin_audit` already writes those to the audit log. Parameters are IDs, UIDs, connector IDs, step names and counts. Secrets, file names and folder names are never passed.
- **Events for other apps (FR-058)**: `OCA\Offboarding\Events\{PlanCreatedEvent, PlanUpdatedEvent, PlanCancelledEvent, CutoffStartedEvent, CutoffCompletedEvent}`, each with plan ID, leaver UID and successor UID.
- **Telemetry (FR-059)**: `Service\MetricsService` computes the five figures from the plan and step tables. They are shown to admins by `occ offboarding:plans:list --stats`. Reporting them through the opt-in usage survey needs a category in the separate `survey_client` app, which is not part of this repository.

**Rationale**: Uses the platform capabilities the spec assumes. The usage survey lives in another repository, so that part of FR-059 can only be prepared here.

---

## 18. Successor picker (FR-013)

**Decision**: `GET /ocs/v2.php/apps/offboarding/api/v1/successor-candidates?search=&leaver=`. It answers only callers who may manage a plan for the given leaver. It returns enabled accounts except the leaver and accounts with an open plan as leaver, with UID and display name, the caller first and flagged as *Me*. The UID is what tells equal display names apart; no email, group or status is returned. The endpoint is rate-limited per user.

**Rationale**: The spec wants every enabled account offered, which deliberately ignores the sharing autocomplete restrictions; limiting the endpoint to plan managers and to the two fields keeps that from becoming an account directory for everyone.

---

## 19. Testing approach

**Decision**:
- PHPUnit unit tests in `apps/offboarding/tests` for every service, step, controller, listener, job and command, and for the changed `OwnershipTransferService`; mapper and migration tests use the database group.
- A Behat suite `build/integration/offboarding_features` for the flows that cross subsystems: permissions matrix, cutoff with real files and shares, preview over WebDAV, HR endpoint state and signature matrix.
- Vitest specs beside the Vue components; Playwright specs in `tests/playwright/e2e/offboarding` for the Accounts-page dialog, **My offboarding** and the admin section.
- Run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding/tests` (and `pgsql`).

**Note on this checkout**: the `3rdparty` submodule is not initialised here, so no test or build command was run while planning.

---

## Items to verify during implementation

These could not be settled by reading code and must be checked on a live instance before the related task is closed:

1. A token marked for remote wipe still delivers the wipe instruction after its account is disabled.
2. A far-future last day (`9999-12-31`) is accepted and displayed sensibly by the absence UI, mail auto-responders and CalDAV availability.
3. The mechanism used to refresh the successor's cached mounts when a preview appears or disappears (which `IUserMountCache` call, and whether the provider should be an authoritative or partial mount provider).
4. Desktop and mobile clients show the preview and its *Deleted files* folder as read-only and do not try to upload into them.
5. With server-side encryption and per-user keys (no master key) the successor cannot read the leaver's files. The preview is then unavailable and the plan view must say so; with master-key encryption it works.
6. The storage wrapper on recipients' mounts of preview shares is applied for every share type allowed there (user and group) and survives a share-permission update.
7. dompdf with the hardened options renders right-to-left and CJK names from the bundled fonts well enough for the report.
8. File IDs and public-link tokens are unchanged for transferred items on local and object-store primary storage (SC-003).

## Recommendations to the contributor

- **Open a ticket first.** The feature touches files, sharing, groups, authentication tokens, absence, settings and a public endpoint, and needs a new third-party dependency. AGENTS.md asks for a discussion ticket before implementation in such cases.
- **Do not ship it as one pull request.** It will be well beyond several thousand changed lines. A split along the user stories is proposed in [plan.md](./plan.md#delivery-slices).
- **Public endpoint and token handling need human security review** before submission, as the repository's security rules require.
