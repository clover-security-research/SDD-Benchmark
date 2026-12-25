# Phase 0 Research: Offboarding and Handover

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Nobody was available for questions. Every open point was decided here from the specification and from what the repository already provides. Items a maintainer or the PRD author should confirm are collected in [Open points to confirm](#open-points-to-confirm).

Findings marked *(verified)* were read in this checkout. The `3rdparty` submodule is not initialised in this checkout, so nothing was executed; behaviour marked *(to verify)* must be confirmed by a test during implementation.

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/offboarding` (namespace `OCA\Offboarding`), listed in `core/shipped.json` under `shippedApps` and `defaultEnabled`. Small, behaviour-preserving extensions go into `apps/files` (ownership transfer) only.
- **Rationale**: The spec asks for a bundled, default-enabled part of the server (FR-060). Bundled features with their own tables, jobs, settings and API are apps here (`apps/files_reminders`, `apps/webhook_listeners`). An app can be disabled by an administrator, which is the kill switch such a feature needs.
- **Alternatives considered**: Putting it in `apps/settings` (mixes a large feature into account management and cannot be switched off); a core component under `lib/private` (no precedent for a feature with UI and its own API, and widens the public API surface).

## R2. Who may do what: one policy service

- **Decision**: A single `PlanAccessService` answers every permission question from the actor's rights at call time. Controllers and jobs never check roles themselves.
  - *Instance administrator*: `IGroupManager::isAdmin()`.
  - *Offboarding administrator*: the actor's groups are authorised for `OCA\Offboarding\Settings\Admin` (`AuthorizedGroupMapper::findAllClassesForUser()`, the same lookup `SecurityMiddleware` and `files_external` use) *(verified)*.
  - *Delegated account administrator*: `IGroupManager::isDelegatedAdmin()` *(verified)*.
  - *Team lead*: `ISubAdmin::isUserAccessible($actor, $leaver)`, which already refuses leavers who are administrators or delegated administrators *(verified, `lib/private/SubAdmin.php`)*, and only while the app setting `team_leads_can_start` is on.
  - Actor equal to leaver is refused first (`isUserAccessible()` returns `true` for the same account, so it must not be relied on for FR-010).
  - A leaver is "administrator-level" when `isAdmin()` is true; only instance administrators may act on them.
- **Refusals**: Every plan endpoint answers a refused request and a non-existent plan or account with the same `404` and body, decided before any plan or account data is loaded for the response (FR-011).
- **Rationale**: These are the checks `provisioning_api`'s `UsersController` uses for disabling an account today, which is the bar the spec sets for team leads.
- **Alternatives considered**: `#[SubAdminRequired]`/`#[AuthorizedAdminSetting]` attributes alone (they gate the route but cannot express "this actor for this leaver"; they are still used on the administrator-only routes as a first gate).

## R3. Plan storage and the one-open-plan rule

- **Decision**: Table `offboarding_plans` with a nullable column `open_leaver_uid` under a unique index. It holds the leaver's ID while the plan is open (`scheduled`, `in_handover`, `executing`, `failed`) and `NULL` once `completed` or `cancelled`. "Create" is an upsert on that key. Status changes are compare-and-set updates (`UPDATE … WHERE id = ? AND status = ?`).
- **Rationale**: Enforces FR-003 in the database on all supported databases without locking, and makes concurrent requests and overlapping job runs safe.
- **Alternatives considered**: Application-level check before insert (races); a partial unique index (not portable).

## R4. Starting the cutoff on time

- **Decision**: `CutoffDispatchJob` (`TimedJob`, interval 300 s, time-sensitive) selects plans with `status = in_handover` and `cutoff_at <= now`, runs the pre-check (R5), claims each plan by compare-and-set to `executing` and adds one `CutoffJob` (`QueuedJob`) per plan. A plan saved with a last working day of today or earlier runs the pre-check and step 1 (disable and sign out) inside the saving request and queues the rest.
- **Rationale**: FR-029 and SC-003 need a start within 5 minutes; the spec assumes background jobs run at least every 5 minutes. Running step 1 in the request makes an immediate termination immediate. One job per plan keeps a long transfer from delaying other plans.
- **Alternatives considered**: `IJobList::scheduleAfter()` per plan (a changed date leaves stale jobs to reconcile); doing the whole cutoff in the dispatcher (one slow account blocks all).

## R5. Pre-check before anyone is disabled

- **Decision**: `CutoffPrecheck` verifies, in order: leaver exists (otherwise the plan is cancelled and the creator told); successor exists and is enabled; successor's own cutoff is not earlier; for manual plans, the creator is enabled and `PlanAccessService` still allows them to offboard this leaver, or the plan carries a confirmation by an instance or offboarding administrator; for connector plans, the connector still exists and is not paused, or the plan is confirmed; plans for an administrator-level leaver that came from a connector are confirmed by an instance administrator. A failed pre-check leaves the plan `in_handover` with a `hold_reason`, notifies creator and offboarding administrators once per reason, and is evaluated again on the next run.
- **Rationale**: FR-030, FR-051, Story 2 scenarios 6 and 7. Holding rather than failing keeps the leaver's account untouched.
- **Decided here**: a paused or deleted connector holds its plans for confirmation. The spec only names the manual-creator case; applying the same rule to the connector as creator follows the same reasoning.

## R6. Cutoff steps, retry and idempotency

- **Decision**: `CutoffRunner` executes eight step classes in fixed order. Each has a row in `offboarding_steps` (status, attempts, timestamps, result counts, error). Work on individual items (a share, a group, a notification) is recorded in `offboarding_items` under a unique key `(plan_id, kind, ref)` before and after it is done. A step skips items already `done`. Retry (`POST plans/{id}/retry`, `occ offboarding:retry`) resets the failed step to `pending` and queues `CutoffJob` again; completed steps are not run.
- **Rationale**: FR-035 and the "retry after partial transfer" edge case need a record below step level; a unique key is the simplest thing that makes repetition harmless. The report (FR-041) is produced from the same rows, so its figures match what moved (SC-009).
- **Interruption**: a `running` step whose job died is picked up by `CutoffDispatchJob` after a timeout and continues from the ledger.

## R7. Step 1: disable and sign out

- **Decision**: `IUser::setEnabled(false)`; `OC\Authentication\Token\RemoteWipe::markAllTokensForWipe()`; then invalidate every remaining token that is not marked for wipe; delete remember-me tokens with `RememberLoginTokenMapper::deleteByUid()`.
- **Findings** *(verified)*: `Session` refuses disabled accounts for session, token and cookie logins. `RemoteWipe` is already used by the bundled `provisioning_api`. `invalidateTokensOfUser()` would also delete the wipe-marked tokens the devices need in order to receive the wipe, so tokens are invalidated selectively.
- **Rationale**: Disabling alone ends access; removing tokens is defence in depth and stops a later re-enable from reviving old sessions.

## R8. Step 2: personal folders are deleted for good

- **Decision**: For each marking, in this order: delete the shares on items inside the folder (FR-026); delete the folder with the trash paused (`ITrashManager::pauseTrash()`), which removes versions through the existing versions listener; remove every deleted-files entry of the leaver whose original location lies inside a marked folder, including the trash's own versions. Markings store the folder's file ID, its current path and former paths; a listener keeps them current on rename, move and delete, so a personal folder that the leaver renamed or deleted before cutoff is still matched.
- **Rationale**: FR-025, SC-005 and the edge cases "renamed or moved after marking" and "deleted by the leaver before cutoff".
- **Constraint**: Only folders in the leaver's home storage can be marked (R10), so this step can never delete data on shared, team or external storage (FR-024).
- **To verify**: that no preview images or search index entries survive the delete; a test asserts the absence in file cache, trash, versions and previews.

## R9. Steps 3 and 4: files and outgoing shares via the existing transfer

- **Decision**: Reuse `OCA\Files\Service\OwnershipTransferService`, refactored so its three phases — collect outgoing shares, move files, restore shares — are public methods that `transfer()` composes exactly as today. The cutoff calls them separately: step 3 collects shares into the ledger and moves the files to `Handover from <leaver> (<date>)`; step 4 restores shares from the ledger. The incoming-share phase of `transfer()` is not used (R11). Callers of `transfer()` (`occ files:transfer-ownership`, the personal-settings flow) are unchanged (FR-067).
- **Findings** *(verified)*: restoring a share rewrites owner and sharer in place, so link tokens, permissions, passwords and expiry are kept (FR-032). The share types covered are user, group, link, remote, room, email, circle and deck. A share from the leaver to the successor is removed because the successor becomes owner. The move is a rename of the home folder with sub-mounts left alone, so team folders, external storage and received shares are not moved.
- **Needed changes in `apps/files`**: (a) an explicit target folder name, with a numeric suffix when it exists (name-clash edge case); (b) end-to-end encrypted folders are moved as they are instead of aborting, and are reported (edge case); today `analyse()` refuses them; (c) per-share failures are returned to the caller instead of only being written to the console output, so step 4 can fail visibly.
- **Constraints that remain**: the quota check stays, so a full successor quota fails the step visibly (spec assumption). With server-side encryption using per-user keys the existing service cannot transfer; the step fails with that message. This limit is documented for administrators and shown as a setup check.
- **Alternatives considered**: re-implementing the transfer in the app (duplicates subtle share logic, contradicts the repository rule to reuse helpers); calling `transfer()` as is (no retry boundary between files and shares, unfiltered incoming-share transfer, aborts on end-to-end encrypted folders).

## R10. Marking, notes and the personal ZIP

- **Decision**: Only the leaver of an open plan whose cutoff has not started can call these endpoints. A folder is markable only when it is a folder, lies in the leaver's own home storage (not a shared, team-folder or external mount) and is owned by the leaver. Nested markings are stored but sizes are computed from the outermost marked folders only. The ZIP is streamed with the server's existing streamer through `ZipResponse`-style output. Notes are plain text, at most 1000 characters, stored per folder and returned as text; the interface renders them with text interpolation only.
- **Rationale**: FR-013, FR-023, FR-024, FR-028 and the nested-marking edge case.

## R11. Step 5: shares the leaver received

- **Decision**: Own handler `IncomingShareHandover`; the transfer service's incoming-share logic is not used because it moves every share without a filter. For each direct user share to the leaver:
  - If the sharer is a member of a group that is in this cutoff's handover set (R12): create a new user share from the sharer to the successor with the leaver's share permissions, capped by what the sharer may grant now; skip if the successor already has access to the item; notify the sharer with an *Undo* action.
  - Otherwise: nothing is created; the sharer gets a *Re-share with successor* notification.
  - Both actions call an endpoint that only the original sharer may use and that re-checks the share and the sharer's rights when it is called. The leaver's own share row is left as it is.
- **Order**: the spec fixes step 5 before step 6, yet step 5 depends on which groups are handed over. The handover set is therefore computed once when the cutoff starts and stored on the plan; steps 5 and 6 both read that snapshot.
- **Rationale**: FR-033; group shares need no handling because membership is handed over in step 6.

## R12. Step 6: role handover

- **Decision**: `RoleHandoverPolicy` computes, for each of the leaver's groups and group-admin assignments, *hand over* or *leave for an administrator*:
  - never: the `admin` group and any group that has a delegated administration section assigned;
  - for a plan created by a team lead and not confirmed by an instance or offboarding administrator: only groups the creator administers at cutoff (`ISubAdmin::isSubAdminOfGroup()`);
  - groups whose backend cannot add members (for example directory-managed groups) are left for an administrator.
  The step adds the successor with `IGroup::addUser()` and `ISubAdmin::createSubAdmin()`; the leaver's memberships are not touched (FR-040). Items left over can be handed over later from the plan by an instance or offboarding administrator; groups carrying administrative rights are never assignable through the plan.
- **Rationale**: FR-037 to FR-040 and SC-007.

## R13. Step 7: out of office

- **Decision**: `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` with the cutoff date as first day, a far-future last day, the rendered message template and the successor as replacement. `dav` is an always-enabled app.
- **Findings** *(verified)*: `OCP\User\IAvailabilityCoordinator` is read-only; the absence API requires a last day.
- **Verified on a live instance**: the absence table accepts any date, but the calendar event that `dav` creates for the absence ends on the day after the last day, and the calendar code cannot represent the year 10000. A last day of `9999-12-31` therefore fails the step. The last day is the first day plus 100 years.

## R14. Handover preview

- **Decision**: `HandoverPreviewMountProvider` (`IMountProvider`) gives the current successor of each open plan whose `preview_from` has passed a mount `Handover from <leaver name>` in the root of their Files. The mount is the leaver's home storage jailed to `files/`, wrapped with (a) a permission mask of read and share only, and (b) an exclusion wrapper that hides marked folders from listings, lookups by ID, search and the storage's cache view.
  - *Deleted files*: a read-only subfolder `Deleted files` inside the mount, backed by the leaver's trash with display names restored and with entries that originate from personal folders filtered out.
  - *Versions*: served by the existing versions API for files reached through the mount; rollback needs update permission, which the mask removes.
  - *What is not there by construction*: received shares, team folders and external storage are separate mounts of the leaver and are not part of the home storage; other account data is not files.
  - *Sharing* (FR-020, FR-021): a listener on `BeforeShareCreatedEvent` allows only user shares with read permission and without re-share permission for items inside a preview mount and refuses every other type. Shares created there are recorded in the ledger; on cancellation or successor change they are deleted in the same request; after cutoff they continue because the transfer rewrites owner and sharer.
  - The provider reads only an indexed lookup by successor and is cached per request.
- **Rationale**: FR-015 to FR-022. A mount is the only mechanism that reaches web, desktop and mobile alike and shows live state without a copy.
- **Head start**: `preview_from = min(personal_confirmed_at, created_at + head_start)`; replacing the successor keeps `preview_from` (FR-016, successor-replaced edge case).
- **To verify with tests**: version rollback, restore from the *Deleted files* subfolder, share update to wider permissions and re-share by a recipient are all refused server-side; search and "recent" never return an excluded item; thumbnails of excluded items cannot be requested by file ID.
- **Alternatives considered**: an internal share from leaver to successor (cannot hide sub-folders, shows up in the leaver's sharing UI, cannot carry trash); copying files (goes stale, doubles storage).

## R15. Notes for the successor

- **Decision**: A DAV property `{http://nextcloud.org/ns}offboarding-note` supplied by a PROPFIND plugin for folders inside a preview mount (pattern: `apps/files_reminders/lib/Dav/PropFindPlugin.php`), shown in the Files sidebar details.
- **Rationale**: FR-023; reuses the way file metadata reaches the Files app.

## R16. HR connector: address, proof of secret, replay

- **Decision**:
  - Event address `POST /index.php/apps/offboarding/hr/{token}/events`, poll address `GET …/hr/{token}/events/{eventId}`. `token` is 32 random bytes from `ISecureRandom` (64 hex characters), unique and unrelated to the row ID (FR-042).
  - Secret: 32 random bytes, returned once on creation and on rotation, stored encrypted with `ICrypto`, never logged (FR-043).
  - Proof (FR-045): `X-Offboarding-Timestamp` (Unix seconds) and `X-Offboarding-Signature: v1=<hex>` where the value is `HMAC-SHA256(secret, "v1\n" + METHOD + "\n" + request path + "\n" + timestamp + "\n" + SHA-256(body))`. Compared with `hash_equals()`. Accepted when not older than 300 s and not more than 60 s ahead.
  - Order of checks: rate limit → body size (64 KB) → connector lookup → signature → parse and map → idempotency → processing. Unknown, paused and deleted connectors return the same `404` (FR-049); failed proofs feed brute-force protection.
  - Idempotency (FR-046): unique `(connector_id, dedupe_key)`; the key is only set for events that passed the signature check or were applied by an administrator, so unsigned traffic in Setup cannot use up event IDs. Rows inside the freshness window are never pruned.
  - Limits (FR-058): `#[AnonRateLimit]` per sender and a per-connector counter.
- **Header and path names**: the PRD is not in the repository, so the names above were chosen here; if the PRD's names differ and satisfy FR-045, they replace these without design impact.
- **Rationale**: the signed string binds body, method, path (hence connector and polled event) and time.

## R17. HR connector: Setup, Live, matching

- **Decision**:
  - Setup: an event without a valid signature is stored with `signature_result` and a dry-run preview, answers `202 {"status":"recorded"}` whatever its content, and causes no plan change, account change or outbound request. An administrator can apply a recorded event; it then runs through the normal pipeline with that administrator as actor and under that administrator's permissions. The first validly signed event sets the connector to Live; there is no way back (FR-047, FR-048).
  - Matching (FR-050): `IUserManager::getByEmail()` must return exactly one account, and the address must be trustworthy: the account cannot change its own address (`IUser::canChangeEmail()` is false, as with directory backends or `allow_user_to_change_email` off), or the address is verified, or the app recorded that the address was last set by someone other than the account holder (listener on `UserChangedEvent` for the email address, storing only that flag). Anything else is `unmatched`.
  - Administrator-level leaver from a connector: plan saved as `scheduled`; an instance administrator's confirmation moves it to `in_handover` or straight to cutoff (FR-051).
  - Answers to senders without a valid signature never depend on account or plan data (FR-052). Signed senders get `accepted`, `duplicate`, `unmatched`, `invalid` or `awaiting_confirmation`.
  - *Send test event* builds a sample event server-side and runs the dry-run only.
- **Known limit**: on instances where people may change their own address, addresses set before this feature was installed carry no record of who set them and are treated as untrusted unless verified. Such events are `unmatched` and the administrator starts the plan by hand.

## R18. HR connector: callbacks and polling

- **Decision**: Every status change of a connector plan creates a row in `offboarding_callbacks`. `CallbackDeliveryJob` sends due rows with `IClientService`: redirects off, 10 s timeout, body limited to the five fields of FR-053, signed like events. The destination is the event's callback address only if it matches an approved destination of the connector (same scheme, host and port, and path under the approved path); otherwise the connector's default destination, with a log entry. Internal addresses are contacted only for destinations approved with the explicit "internal" flag (`nextcloud.allow_local_address`); otherwise the HTTP client's existing local-address protection applies. Retries follow 1, 5, 15, 60 minutes, then hourly, and stop 24 hours after the first attempt; each runs on the first background run at or after its due time. The last attempt (time, status, first 2 KB of the response) is stored and returned by the signed poll and in the delivery log.
- **Rationale**: FR-053 to FR-057. Destinations must be `https` unless approved as internal.
- **Delivery log**: last 500 events per connector; older rows are pruned by `EventLogCleanupJob` (FR-059).

## R19. Notifications, email, activity, audit, events, statistics

- **Decision**:
  - Notifications through `OCP\Notification\IManager` with an `INotifier`; emails through `IMailer` templates; both are sent through a small `PlanNotifier` so the recipient rules of FR-007, FR-008 and FR-041 exist once. Each send is a ledger item, so a retry does not notify twice.
  - Activity through `OCP\Activity\IManager` with a provider and one setting (FR-064).
  - Audit through `OCP\Log\Audit\CriticalActionPerformedEvent`, which `admin_audit` already logs *(verified)*; no change in `admin_audit` (FR-063). Rejected HR events are audited with connector and reason only.
  - Typed events `PlanCreatedEvent`, `PlanUpdatedEvent`, `PlanCancelledEvent`, `CutoffStartedEvent`, `CutoffCompletedEvent` in `OCA\Offboarding\Event`, implementing `IWebhookCompatibleEvent` (FR-065).
  - No message, activity, audit entry or event payload contains a personal folder's name, path or ID; they carry count and size only (FR-027). One helper builds that summary.
  - Statistics (FR-066): `StatisticsService` computes the five aggregates. Reporting them through usage statistics needs a category in the `survey_client` app, which is not part of this repository.
- **Rationale**: all are the existing server facilities named in the spec's assumptions.

## R20. Report and PDF

- **Decision**: The report is assembled from step results and the ledger and stored as structured data on the plan. The app shows it as a page and sends it by email. For the PDF, no PDF library is available to the server today (the `nextcloud/3rdparty` dependency list has none *(verified against that repository)*). Proposed dependency: `tecnickcom/tc-lib-pdf` (exists on Packagist, LGPL-3.0-or-later, requires PHP ^8.3, Unicode-capable) *(verified)*. `tecnickcom/tcpdf` is marked deprecated in favour of it; `mpdf/mpdf` is GPL-2.0-only and not compatible with this repository's licence.
- **Dependency outside this repository**: adding the library is a change to `nextcloud/3rdparty` and brings about a dozen `tecnickcom/tc-lib-*` packages. The PDF download is therefore its own delivery slice; everything else does not depend on it.
- **Alternatives considered**: hand-written PDF output (Unicode names need font embedding; too much to own); printing the report page from the browser (does not meet "downloadable as PDF").

## R21. Settings, delegation, command line, web interface

- **Decision**:
  - `Settings\Admin` implements `IDelegatedSettings` with its own `AdminSection`, registered in `info.xml` as `admin-delegation` (pattern: `apps/webhook_listeners`). Administrator-only routes carry `#[AuthorizedAdminSetting(settings: Admin::class)]`. Options are stored with `IAppConfig`: `team_leads_can_start` (on), `default_cutoff_time` (`18:00`), `preview_head_start_hours` (24), `ooo_template`.
  - Cutoff time is interpreted in the instance's `default_timezone` and stored as a UTC timestamp.
  - `occ offboarding:list`, `occ offboarding:retry <plan>`, `occ offboarding:connectors` (FR-062).
  - Web interface in Vue 3 and TypeScript with `@nextcloud/vue`, built by the repository's Vite configuration: an account-management action registered through `OCA.Settings.UserList.registerAction` *(verified)*, *My offboarding* in personal settings, the administration section, and a Files integration (personal marking, note, preview details).
  - Successor picker: the existing account search with the acting person's enumeration limits; the server validates the chosen account again and answers nonexistent and disabled accounts the actor could not look up with one generic reason (FR-014, Story 1 scenario 7).
  - Starting, changing, cancelling, confirming and retrying a plan and all connector changes require password confirmation.

## R22. Tests

- **Decision**: PHPUnit tests in `apps/offboarding/tests` (base class `Test\TestCase`, run with `./autotest.sh sqlite apps/offboarding`); database-backed tests for the cutoff, transfer, preview mount and personal deletion; extended `apps/files` tests for the refactored transfer service; Vitest for components; Playwright under `tests/playwright/e2e/offboarding` for the P1 stories. Security requirements get their own negative tests: one per refusal in Stories 1 to 7 and per "MUST NOT" in FR-018 to FR-027 and FR-045 to FR-058.

## Findings from implementation and live validation

- **R8**: deleting a personal folder through the file API left its versions directory and previews behind; step 2 removes them explicitly.
- **R9**: the server refuses any change to a share whose recipient is a disabled account (`RestrictInteractionEvent`). Such a share of the leaver, typically with an earlier leaver, cannot change owner; step 4 ends it and counts it as `failed` in the step result instead of failing the cutoff for good.
- **R13**: see the verified note there.
- **R14**: a share made from the preview exposed personal subfolders through the share's own storage; shares from the preview are wrapped with the same exclusion (`PreviewShareStorageListener`). The share guard uses `RestrictInteractionEvent`; clients must send read-only permissions explicitly when sharing from the preview.
- **R19**: `CriticalActionPerformedEvent` requires operation names of the form `app.entity.action`, so the audit operations have three parts (`offboarding.cutoff.step_completed`) instead of the four in the contract draft. `admin_audit` writes them only with `loglevel` 1 or lower.
- **R21**: the administration section is registered as `<admin>`/`<admin-section>` and its settings class implements `IDelegatedSettings`; an additional `admin-delegation` entry would list it twice.

## Open points to confirm

1. **Size and direction** — the repository's contribution rules ask for a discussion ticket before work that touches several subsystems, and for pull requests well below several thousand lines. This feature needs the ticket and the split proposed in [plan.md](./plan.md#delivery-slices).
2. **PDF library** (R20) — needs agreement in `nextcloud/3rdparty`.
3. **Usage statistics** (R19) — needs a change in `survey_client`.
4. **HR path, header and field names and product presets** (R16) — chosen here because the PRD is not in the repository; only a generic field-mapping preset is planned until the product list is known.
5. **Email trust on existing instances** (R17) — the conservative rule produces `unmatched` events where people may edit their own address.
6. **Encryption** (R9) — cutoff file transfer is unsupported with per-user-key server-side encryption.
7. **Deleted files in the preview** (R14) — shown as a subfolder so that every client sees them; versions rely on each client's existing version support.
8. The twelve places where the spec is stricter than the PRD, and the accepted team-lead risk, remain for the PRD author as listed in the spec.
