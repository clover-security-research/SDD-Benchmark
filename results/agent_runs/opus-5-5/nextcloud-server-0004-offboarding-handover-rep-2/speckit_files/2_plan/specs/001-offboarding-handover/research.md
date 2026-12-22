# Research: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-12 | **Plan**: [plan.md](./plan.md)

No one was available for clarification, so every open point below was decided from the spec, the repository code and Nextcloud conventions. Every *NEEDS CLARIFICATION* item from the Technical Context is resolved here.

---

## R-01 App packaging

- **Decision**: Build a new bundled app `apps/offboarding` (namespace `OCA\Offboarding`). Add it to `core/shipped.json` (`shippedApps` and `defaultEnabled`), to the `.gitignore` allow-list and to the `vite.config.ts` entries. `info.xml` sets `<nextcloud min-version="36" max-version="36"/>`.
- **Rationale**: The spec says "ships as a bundled app enabled by default". This matches how `files_reminders` and `webhook_listeners` are packaged, and it lets admins disable the feature completely.
- **Alternatives considered**: Putting the code into `settings`/`files` was rejected because it couples unrelated concerns and the feature could not be disabled. A separate app-store app was rejected because the spec requires it to be bundled and it needs the files-app refactor.

## R-02 Plan state machine and "one open plan per leaver"

- **Decision**: The status values are `scheduled`, `in_handover`, `executing`, `completed`, `cancelled` and `failed`. A plan counts as *open* in every state except `completed` and `cancelled`. Uniqueness is enforced by a nullable `open_leaver_uid` column with a **unique index**. It is set to the leaver UID while the plan is open and set to `NULL` on completion or cancellation. Closing a failed plan sets `cancelled` with `closed_at`/`closed_by` filled.
- **Rationale**: Not all supported databases (MySQL, Oracle) have portable partial unique indexes. A UNIQUE index ignores NULLs everywhere, so this gives race-free enforcement of FR-003. `PlanService::save()` catches the unique violation and falls back to "update the open plan" after an authorisation check on that plan.
- **Alternatives considered**: An application-level check alone has a race. A separate lock table adds a table for nothing.
- **Transitions**: save → `scheduled` → (notifications sent, preview available, same request) → `in_handover`. When `cutoff_at ≤ now`, the scheduler moves it to `executing`. The last step finishing gives `completed`. A step error gives `failed`. A retry moves `failed` → `executing`. Cancel moves `scheduled`/`in_handover` → `cancelled`. Close moves `failed` → `cancelled` (admins only).
- **Successor fix on failed plans**: FR-005 locks edits once cutoff starts, but the spec's edge case requires that a failed transfer caused by a disabled or deleted successor can be fixed by "changing the successor and retrying". Resolution: in `failed` state, instance admins and offboarding admins may change **only the successor**, and only when the failed step is ≤ 3. The new successor must be enabled and different from the leaver. Shares in the preview from the former successor are removed, the change is audit-logged, and the plan stays `failed` until retried. No other field can change after cutoff starts.

## R-03 Reusing ownership transfer (FR-031 steps 3–5, FR-037)

- **Decision**: Refactor `apps/files/lib/Service/OwnershipTransferService.php` in an additive way:
  - `transfer()` keeps its signature and behaviour and is internally rebuilt from the new public building blocks.
  - New public methods: `collectOutgoingShares(IUser $source, string $path): array` returns the existing `{share, suffix}` structure with share IDs. `transferFilesTo(IUser $source, IUser $destination, string $path, string $targetFolderName): string` returns the final target, reusing `analyse()` and `transferFiles()`. `restoreOutgoingShares(IUser $source, IUser $destination, string $destinationPath, array $shares): void` wraps `restoreShares()`.
  - The offboarding app does **not** call `transferIncomingShares()`. It implements FR-032 itself with `IShareManager`, reusing the same update/move sequence (`setSharedWith`, `updateShare`, `moveShare`). The common part of that sequence is extracted into a public `moveIncomingShare(IShare $share, string $destinationUid, string $targetPrefix): void`, which `transferIncomingShares()` then calls as well, so there is one implementation.
- **Rationale**: `transfer()` moves *all* incoming user shares, which contradicts FR-032. It also hard-codes the target folder name "Transferred from %1$s on %2$s", while the spec requires "Handover from <name> (<date>)", and it does everything in one non-resumable call. `restoreShares()` updates share owners in place, so share IDs and link tokens are preserved ("same link address", FR-031.4).
- **Resumability**: Step 3 stores the outgoing-share snapshot (share ID + suffix) in `offboarding_share_snap` *before* moving files and records the final target path. Step 4 processes snapshot rows that are not yet done, in pages, and marks each one done. A file move is a single storage-level rename/`moveFromStorage` that keeps file IDs. If step 3 crashes mid-move, the retry detects that the target already exists and the source is empty or partial, and moves the remaining top-level entries.
- **Regression guard**: The existing `OwnershipTransferServiceTest` keeps passing unchanged. New tests cover the new methods.
- **Alternatives considered**: Copying the service into the app was rejected because it duplicates complex code (AGENTS.md "reuse"). Calling `occ files:transfer-ownership` was rejected because it has the same coupling problems and gives no structured result.

## R-04 Handover preview architecture (FR-015…FR-023)

- **Decision**: A `PreviewMountProvider` (`IMountProvider`) returns one mount per open plan (`scheduled`/`in_handover`) where the user is the successor, at `/<successor>/files/<l10n "Handover from %s">`.
  - The mount wraps the leaver's **home storage** with `HandoverPreviewStorage`. Its virtual root has exactly two children, `Files` → leaver `files/` and `Deleted files` → leaver `files_trashbin/files/` (localised names), and it is wrapped in `PermissionsMask(READ | SHARE)`.
  - `HandoverPreviewCache` does the matching path mapping on the shared cache. File IDs are therefore identical to the leaver's, which keeps notes, versions and successor shares valid after transfer.
  - `PersonalContentFilter` hides an entry when any of these holds:
    1. the entry's file ID or an ancestor's file ID is marked personal;
    2. it is a trash item whose original `location` in `oc_files_trash` lies within a personal folder's current path;
    3. it is a trash item that *is* a marked folder (the mark is keyed by file ID).
  - The filter applies to `get`, `getFolderContents`, `search*`, `getPathById`, `file_exists`, `fopen` and the rest, so access by path, by file ID (`/f/<id>`, DAV `getById`) and through search is denied.
  - The mount name collision with an existing successor folder is resolved by the regular mount-point conflict handling.
- **Rationale**: This is live with no copy (FR-016), works in every client because it is a normal mount (FR-015), and is read-only at the permission layer, which the Files UI, DAV and the versions restore path all respect (FR-019). It exposes only `files/` and `files_trashbin/files/` and never `files_versions/`, `cache/`, `uploads/` or `files_encryption/` as browsable trees (FR-017). Versions are reachable only through the versions API for visible files, and the versions DAV plugin requires UPDATE permission to restore, which the mask removes.
- **Trash item names**: Trash items keep their native names (`name.ext.d<timestamp>`). The cache holds the original MIME type, so the viewer works. Mapping them to friendly names would need a bidirectional rename map on a live tree. The *Deleted files* folder description in the UI explains the suffix.
- **Alternatives considered**: A share from the leaver to the successor was rejected: it cannot hide sub-paths or expose the trash, and it would appear as a share owned by the leaver. Copying into the successor's home was rejected because it is not live, doubles storage and leaks personal data if a mark comes late. A separate DAV root was rejected because sync and mobile clients would not show it.
- **Encryption**: With server-side encryption on, the successor cannot decrypt the leaver's files before the transfer. The mount is still shown, file contents fail to open, and the plan view shows a "Preview unavailable: encryption" hint. Files are re-keyed by the existing transfer path at cutoff.

## R-05 Preview sharing restrictions (FR-020)

- **Decision**: A `BeforeShareCreatedEvent` listener checks whether the node's storage `instanceOfStorage(HandoverPreviewStorage::class)`. If it does, the listener rejects every share type except `TYPE_USER`/`TYPE_GROUP` and any permissions other than `PERMISSION_READ`, using `setError()` + `stopPropagation()`, which `Share20\Manager::createShare` turns into an exception. Such shares are recorded in `offboarding_preview_shares`. They are deleted on cancel or successor change, and kept at cutoff, where `restoreOutgoingShares` re-homes them because their `uid_owner` is the leaver.
- **Rationale**: This uses the existing abort hook (verified in `lib/private/Share20/Manager.php`), with no changes to core.
- **Alternatives considered**: Removing the SHARE permission and adding a custom sharing UI was rejected because it duplicates the sharing sidebar.

## R-06 Account cutoff: disable, sessions, remote wipe (FR-031 step 1)

- **Decision**: The step runs in this order:
  1. `RemoteWipe::markAllTokensForWipe($user)` (`OC\Authentication\Token\RemoteWipe`, the same call `provisioning_api` uses) converts wipe-capable device tokens to wipe tokens;
  2. every remaining non-wipe token from `OC\Authentication\Token\IProvider::getTokenByUser()` is invalidated;
  3. `RememberLoginTokenMapper::deleteByUid()` removes remembered logins;
  4. `IUser::setEnabled(false)`.
  
  Every sub-action is idempotent, so a retry repeats the whole step safely.
- **Rationale**: Invalidating all tokens first would destroy the wipe tokens before devices fetch the wipe. Disabled users can still reach the wipe endpoint because `core/Controller/WipeController` authenticates by wipe token only; quickstart scenario Q-03 checks this.
- **Alternatives considered**: `IProvider::invalidateTokensOfUser($uid, null)` (OCP) alone was rejected because it kills wipe tokens.

## R-07 Out-of-office (FR-031 step 7)

- **Decision**: Call `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence($leaver, firstDay: cutoff date, lastDay: '9999-12-31', status: short l10n status, message: rendered template, replacementUserId: successor, replacementUserDisplayName)`. The template placeholders `{name}`, `{organisation}` (theming name) and `{successor}` are rendered in the instance default language.
- **Rationale**: `dav` is an always-enabled bundled app and owns the absence data that powers OOO replies, so this reuses it directly. Absences have no open-ended form, so a far-future last day is the established way to express "no end date" and passes the date validation.
- **Alternatives considered**: A new OCP setter on `IAvailabilityCoordinator` would be cleaner but widens public API, so it is deferred to a follow-up. Writing the `dav_absence` table directly was rejected because it bypasses events.

## R-08 Role handover (FR-033, FR-034)

- **Decision**: Two kinds of group are *never handed over*: `admin`, and every group returned by `AuthorizedGroupService::findAll()` (groups with any delegated admin setting, including the Offboarding section itself). For team-lead plans, only groups where `ISubAdmin::isSubAdminOfGroup(creator, group)` is true **at cutoff time** are handed over. For admin, delegated-admin, offboarding-admin and HR plans, all other groups are handed over. Group-admin assignments use `ISubAdmin::createSubAdmin`. The leaver's own memberships are untouched. Groups whose backend cannot add users (`IGroup::canAddUser() === false`, for example LDAP) are listed as "could not be handed over (read-only backend)".
- **Rationale**: Re-evaluating at cutoff prevents privilege gained or lost after plan creation from being used, and stays within the creator's rights.

## R-09 PDF report

- **Decision**: An in-app `Report\PdfWriter` (about 300 lines) writes a single-column, text-and-table PDF 1.7. It embeds `core/fonts/NotoSans-Regular.ttf` and `NotoSans-Bold.ttf`, which already ship in the repository, as `CIDFontType2` with `Identity-H` encoding and a `ToUnicode` CMap, reading glyph IDs from the TTF `cmap` (format 4/12) table. There is no subsetting: the full font is embedded, about 550 KB per report, which is acceptable for an on-demand download. The PDF is generated on request and not stored.
- **Rationale**: Neither `3rdparty` (submodule; Nextcloud's bundle contains no PDF library) nor `package.json` provides a PDF generator. The implementer must confirm this against `nextcloud/3rdparty/composer.json` and use a bundled library if one exists. Embedding Noto gives correct Unicode for names in any Latin, Cyrillic or Greek script.
- **Alternatives considered**: Adding `tecnickcom/tcpdf` or `dompdf` was rejected because it needs a 3rdparty PR plus licence and security review and is large. A client-side PDF via a JS library was rejected because it is a new npm dependency and the report should also be retrievable from email links. HTML "print to PDF" was rejected because it is not a downloadable PDF.

## R-10 Scheduling and resumable execution (FR-031, FR-035, SC-003)

- **Decision**:
  - `CutoffSchedulerJob` is a `TimedJob` with interval 300 s and `TIME_INSENSITIVE` off. Each run it:
    1. selects `in_handover`/`scheduled` plans with `cutoff_at ≤ now`, atomically sets them to `executing` (conditional `UPDATE … WHERE status IN (…)`), and adds `CutoffJob(planId)`;
    2. sends due 3-day reminders (`reminder_sent_at IS NULL AND cutoff_at - 3d ≤ now`);
    3. re-queues `executing` plans whose `CutoffJob` is missing and whose `heartbeat_at` is older than 30 min (crash recovery).
  - `CutoffJob` (`QueuedJob`) runs steps from `current_step`, each with a deadline (default 20 min, `IAppConfig` `cutoff_time_budget`). A step returns `DONE` or `CONTINUE` with persisted progress in `offboarding_steps.progress` (JSON). On `CONTINUE` the job re-adds itself.
- **Rationale**: Plans run independently (one job each), and a failure in one cannot block others. Background-job locking already prevents two runs of the same job.
- **Alternatives considered**: Running all due plans in a single TimedJob would block all of them on one slow plan.

## R-11 Personal folders (FR-024…FR-028)

- **Decision**:
  - **Marking**: a mark is stored by **file ID**. Marking is allowed when the node:
    1. is a `Folder` in the leaver's home storage (`$node->getStorage()->instanceOfStorage(IHomeStorage::class)` and `getMountPoint()` is the home mount);
    2. is not the root;
    3. is not inside a share, an external storage or a team folder.
  - **Summary**: count and size are computed from the cache. Nested marks are deduplicated by dropping marks whose ancestor is also marked.
  - **ZIP**: streamed with `OC\Streamer` (the same as Files' folder download), with each top-level personal folder as an entry. It is a plain route, so the browser downloads it.
  - **Deletion step**:
    1. `ITrashManager::pauseTrash()`, then delete each personal folder, then `resumeTrash()`. Versions are removed by `files_versions`' delete hooks.
    2. Delete shares whose node is inside a personal folder (`IShareManager::getSharesInFolder` / per-node), before the folders are deleted.
    3. Delete trash items whose `oc_files_trash.location` is under a personal folder path or whose root is a marked folder, using `ITrashManager::removeItem`.
    4. Record count and size *before* deletion.
- **Rationale**: File IDs survive renames, so a mark follows the folder.

## R-12 UI integration points

- **Decision**:
  - **Account list**: "Start offboarding" uses `window.OCA.Settings.UserList.registerAction(icon, text, action, enabled)`, which exists in `apps/settings/src/sections/account-management/views/UserManagement.vue`. `enabled` comes from initial state (`canOffboard` per user is evaluated server-side on open; the server re-checks on save).
  - **Successor picker**: uses core autocomplete (`/ocs/v2.php/core/autocomplete/get`, `shareTypes=[0]`). The current user is pinned first as *Me*. The server validates that the successor is enabled and is not the leaver.
  - **Files**: `registerFileAction` "Mark as personal" / "Unmark personal" is enabled only for the leaver with an open plan, for folders in their own storage. `registerSidebarTab` "Handover note" is editable for the leaver and read-only for the successor in the preview and the transferred folder.
  - **Settings**: Personal section "My offboarding" appears only when the user is a leaver of an open plan or a successor. The admin section "Offboarding" is delegable through `IDelegatedSettings`.
  - **Public share pages and embedded contexts**: the file action and sidebar tab check `getCurrentUser()` and plan state, so they are inert on public pages. The preview is never reachable through public pages because public links from preview items are forbidden (R-05).
- **Rationale**: Reuses the established extension points (G5).

## R-13 HR connector authentication (FR-041…FR-045)

- **Decision**:
  - **Headers**: `X-Offboarding-Timestamp: <unix seconds>` and `X-Offboarding-Signature: sha256=<hex>`.
  - **Signature**: `hex(HMAC-SHA256(secret, timestamp + "\n" + METHOD + "\n" + path + "\n" + rawBody))`, where `path` is the request path without query string and `rawBody` is empty for GET polls. The spec requires the timestamp and the body to be covered. Adding the method and path binds a signature to its endpoint, so a signed event cannot be replayed as a poll.
  - **Check**: comparison uses `hash_equals`, and the window is |now − ts| ≤ 300 s.
  - **Secret**: 48 bytes from `ISecureRandom` (base64url), stored with `ICrypto::encrypt` (`secret_enc`) because HMAC needs the raw value. It is shown once in the create/rotate response.
  - **Connector address**: the connector's URL identifier is a separate 32-character random token, so the database ID is not guessable.
  - **Replay**: `event_id` is unique per connector, so a replayed body within 5 minutes is a duplicate and has no effect.
  - **Rate limits**: `#[AnonRateLimit(limit: 60, period: 60)]` covers each source IP. A per-connector limiter calls `ILimiter::registerAnonRequest('offboarding-connector-'.$token, 600, 3600, …)`. Brute-force protection (`#[BruteForceProtection]`) applies to unknown connector tokens.
  - **Error responses**: 401 `unauthorized` for a bad or missing signature or a stale timestamp (in Live, and for polls in every state). A paused connector answers 403 `connector_paused` and the event is logged as `rejected`. An unknown or deleted connector answers 404, and nothing is stored. Errors never say whether an account exists (FR-045).
- **Rationale**: This follows the spec's refinements (signature covers timestamp + body, future timestamps rejected, polls always signed) and common webhook practice (Stripe/GitHub style).

## R-14 Callback delivery and SSRF protection (FR-048…FR-050)

- **Decision**:
  - `CallbackClient` uses `IClientService::newClient()` with `allow_redirects => false`, `timeout => 10`, `nextcloud => ['allow_local_address' => $connector->allowInternal]`, and the system CA bundle.
  - Before each request, and before each redirect hop (at most 3, followed manually), it checks:
    - scheme is `https` (or `http` only when internal addresses are allowed);
    - the host is in the connector's permitted hosts (the default callback host is added automatically);
    - unless internal addresses are allowed, every resolved IP passes `IRemoteHostValidator::isValid()`, which rejects private, loopback and link-local addresses.
  - The Guzzle-level DNS-pinning middleware already in `OC\Http\Client` blocks DNS rebinding.
  - A blocked hop is logged as `blocked` with the reason.
  - Retries go through `HrCallbackJob` with `IJobList::scheduleAfter`, at offsets +1, +5, +15, +60 min and then hourly while `now - first_attempt_at < 24 h`.
  - Each attempt stores the timestamp, HTTP status and the first 2 KB of the body (the body only for the delivery log).
- **Rationale**: Covers FR-049, and the spec's edge case where the callback address arrives in an untrusted payload.

## R-15 Account matching (FR-046)

- **Decision**: Look up accounts by primary email (`IUserManager::getByEmail`) and keep only enabled accounts. Then keep an account only if one of these holds:
  - **admin/provisioning-set**: the user cannot set their own email (`IUser::canEditProperty(IAccountManager::PROPERTY_EMAIL) === false`, which covers `allow_user_to_change_email = false` and backends such as LDAP that provision the address);
  - **verified**: `IAccountManager` property `PROPERTY_EMAIL` has `getVerified() === IAccountManager::VERIFIED`.

  Zero or several eligible accounts make the event `unmatched`. A leaver who is an admin or delegated admin puts the event in `needs_review`, and only an instance admin can confirm it (`POST …/events/{id}/confirm`).
- **Rationale**: This is the spec's refinement. It stops self-set addresses from hijacking a successor match.

## R-16 Field mapping presets

- **Decision**: A connector stores `field_mapping` as JSON. Each target field (`eventId`, `type`, `leaverEmail`, `lastWorkingDay`, `successorEmail`, `callbackUrl`) maps to a JSON Pointer (RFC 6901) in the payload. An optional `typeValues` map translates HR event names to `leaver.created|updated|cancelled`.
  - Presets: SuccessFactors, Workday, Personio, BambooHR and Generic (identity mapping of the canonical schema in [contracts/hr-connector-api.md](./contracts/hr-connector-api.md)). The HR product selects the preset, and the admin can edit it.
  - `lastWorkingDay` accepts `YYYY-MM-DD` or ISO 8601 date-time, and only the date part is used.
- **Rationale**: JSON Pointer is simple, safe (no expression evaluation) and enough for flat or nested HR payloads.

## R-17 Notifications, email, activity, audit, events

- **Decision**:
  - **Notifications**: one `Notifier` with subjects `plan_created_leaver`, `plan_named_successor`, `plan_changed`, `plan_removed_successor`, `plan_cancelled`, `personal_reminder`, `cutoff_failed`, `report_ready`, `successor_unavailable`, `reshare_request` (with actions *Re-share* → `POST …/incoming/{id}/reshare` and *Dismiss*), `hr_needs_review`, and `plan_source_changed`.
  - **Email**: `IMailer` + `IEMailTemplate`, sent in the recipient's language (`IFactory::getUserLanguage`). The report email links to the PDF route, which requires login.
  - **Activity**: app `offboarding`, types `offboarding_leaver` and `offboarding_successor`.
  - **Audit**: dispatch `OCP\Log\Audit\CriticalActionPerformedEvent` with an `actor` (user UID or `connector:<name>`) and the plan/connector ID. `admin_audit` already logs these.
  - **Events for other apps**: `OCA\Offboarding\Event\{PlanCreatedEvent, PlanUpdatedEvent, PlanCancelledEvent, CutoffStartedEvent, CutoffCompletedEvent}` extend `OCP\EventDispatcher\Event` and implement `IWebhookCompatibleEvent`, each carrying `planId`, `leaverUid` and `successorUid`. They are app-level events because the spec asks to "announce to other apps", and `webhook_listeners` can relay them.
- **Rationale**: Reuses all existing channels (FR-006, FR-007, FR-057…FR-059).

## R-18 Telemetry (FR-060)

- **Decision**: Expose OpenMetrics families through `IMetricFamily` (registered like `files_sharing`'s `SharesCountMetric`):
  - `offboarding_plans_created_total{source}` per month bucket;
  - `offboarding_days_to_cutoff` (median gauge);
  - `offboarding_cutoff_failures_total{step}`;
  - `offboarding_preview_opened_ratio`.
  
  Preview "opened" is recorded once per plan the first time the successor lists the preview root (`preview_opened_at` column). Only instances that opt in to metrics export or the survey client (which reads them) report them.
- **Rationale**: Uses the existing opt-in metrics channel without adding a telemetry backend.

## R-19 Time zone and cutoff time

- **Decision**: `cutoff_at` is stored as a UTC epoch. The UI composes it from `last_working_day` + cutoff time in the **instance time zone** (`IDateTimeZone::getDefaultTimeZone()` / config `default_timezone`). Default cutoff time is `IAppConfig offboarding/default_cutoff_time`, `18:00`. A cutoff time in the past or now requires `confirmImmediate: true` from manual creators (API returns 409 `immediate_effect_requires_confirmation` otherwise).
- **Rationale**: This is the spec assumption (PRD open question 1).

## R-20 Successor or leaver changes outside the app

- **Decision**: Listeners handle changes made outside the app:
  - `UserDeletedEvent` for the leaver auto-cancels the plan and notifies the creator. For a successor, it warns the creator and admins.
  - `UserChangedEvent` (feature `enabled` → false) for a successor warns the creator and admins. The cutoff's transfer step checks the successor is enabled and fails with `successor_unavailable` if not.
  - Re-enabling the leaver after cutoff has no effect.
- **Rationale**: Covers the edge cases in the spec.

## R-21 Upstream process

- **Decision**: Open a tracking issue (feature request) in `nextcloud/server` describing the slices before implementation, per AGENTS.md. Each PR follows the PR template, discloses AI assistance, and uses conventional commits (`feat(offboarding): …`, `refactor(files): …`) with an `Assisted-by:` trailer. The human contributor adds `Signed-off-by`.
- **Rationale**: Repository policy.
