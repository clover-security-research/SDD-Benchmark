# Research: Offboarding and Handover

**Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)

All findings were read from this checkout (Nextcloud 36.0.0 dev). The two statements that needed
confirmation (R7, R8) are now covered by the named tests.

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/offboarding` (`OCA\Offboarding`), plus two small, separate changes to existing code (R5, R8).
- **Rationale**: The HR address in FR-062 fixes the app id. The feature spans accounts, files, sharing and DAV, so no existing app is a natural owner. An app can also be disabled as a whole.
- **Consequences**: Bundled apps are allow-listed in several places: `.gitignore` (`!/apps/offboarding`), `core/shipped.json` (`shippedApps` **and** `defaultEnabled`), `psalm.xml`, `vite.config.ts`, `.tx/config`, `REUSE.toml` and the root `openapi.json`. `files_reminders` is the reference for app layout.
- **Alternatives considered**: Extending `files` or `settings` (mixes unrelated concerns, cannot be disabled); a separate repository (the spec requires shipping with the server).

## R2. Persistence

- **Decision**: Attribute entities with `OCP\AppFramework\ORM\Repository`, as in `apps/files/lib/Db/TransferOwnership*.php`. Status, source and similar columns use `enumType`. One migration creates the tables in [data-model.md](./data-model.md).
- **Rationale**: This is the current convention; `Entity`/`QBMapper` is the older one.
- **One open plan per leaver (FR-003)**: a nullable `open_key` column holds the leaver's uid while the plan is open and `NULL` afterwards, with a unique index. Every supported database allows many `NULL`s in it. This holds under simultaneous requests, which a check before insert would not.
- **State changes**: conditional updates (`UPDATE … WHERE id = ? AND status IN (…) AND version = ?`), success judged by the affected row count. This decides "cancel versus cutoff" races with exactly one winner. `Repository::update()` is unconditional, so these go through the query builder.

## R3. Background execution and timing

- **Decision**:
  - `DispatchJob` (`TimedJob`, 60 s interval, time-sensitive) opens previews that are due, sends reminders, claims every due plan and **runs step 1 (disable) for all of them at once**, then queues one `RunCutoffJob` per plan.
  - `RunCutoffJob` (`QueuedJob`, parallel) runs steps 2–9.
- **Rationale**: With cron every 5 minutes, access ends within the 10 minutes of FR-028, even if another leaver's transfer takes hours.
- **Crash safety**: A `QueuedJob` is removed before it runs, so a killed worker leaves a plan in `executing`. Each claim writes a random `run_token` and a `heartbeat_at`. Every progress write is conditional on the token, so a superseded worker stops at its next write. `DispatchJob` marks a run with a heartbeat older than 2 hours as `failed` (`interrupted`), and an administrator retries.
- **Alternatives considered**: One `TimedJob` doing everything (a long transfer delays other cutoffs); automatic re-run after a crash (FR-008 makes retry a human decision).

## R4. Permissions

- **Decision**: One class, `PlanAccessPolicy`, decides every question. Controllers, occ, jobs and the DAV layer call the same services, which call the policy before acting. Middleware attributes are only a first gate.
- **Actor rights** (current request):

  | Actor | Test |
  |---|---|
  | Instance admin | `IGroupManager::isAdmin()` |
  | Offboarding admin | has the app's `IDelegatedSettings` class in `authorized_groups`, and `IRemoteAddress::allowsAdminActions()` |
  | Delegated user admin | `IGroupManager::isDelegatedAdmin()` |
  | Team lead | setting on, `ISubAdmin::isUserAccessible(actor, leaver)`, **and actor ≠ leaver** |

- **Leaver's rights must be tested differently.** `isDelegatedAdmin()` returns `false` whenever the *request's* IP address is outside `allowed_admin_ranges`, whichever user it is asked about, so a protected leaver could look ordinary. `AdminRightsService` therefore tests group membership directly: `admin`, a backend's `isAdmin`, or **any** row in `authorized_groups` for one of the leaver's groups (FR-006 covers every delegated right, not only user management).
- `AuthorizedGroupMapper` is private API (`OC\Settings`). `apps/settings` already uses it; here it is wrapped in `AdminRightsService` only.
- **No disclosure (FR-009)**: missing and forbidden plans both answer `404` with the same body. The "a plan already exists" answer is only reachable after the permission check for that leaver.
- **Recent confirmation**: `#[PasswordConfirmationRequired]` non-strict, as on `UsersController::disableUser()`.

## R5. Handover preview

- **Decision**: `PreviewMountProvider` (`IMountProvider`) adds read-only mounts over the leaver's home storage, obtained with `IMountProviderCollection::getHomeMountForUser()`:

  | Mount in the successor's Files | Jail in the leaver's home |
  |---|---|
  | `Handover from Ben` | `files` |
  | `Handover from Ben/Deleted files` | `files_trashbin/files` |
  | `Handover from Ben/Older versions` | `files_versions` |

  Each storage is `Jail` → `PersonalFilterStorage` → `PermissionsMask(READ)`. Names that collide with existing items get a number.
- **Rationale**: A mount reaches web, desktop, mobile and WebDAV without client work. Jailing to three folders leaves out keys, uploads, thumbnails and internal data by construction (FR-023). Received shares, team folders and external storage are separate mounts in the leaver's tree and are not part of the home storage. The successor's quota is unaffected because the data is on another storage (also with `quota_include_external_storage`, see `PreviewMountProviderTest`).
- **No `SHARE` permission.** `Share20\Manager` then refuses every native share from the preview, of any type and by any client (FR-025), with no rule of ours to get wrong. See R7 for how successors share.
- **Filter must cover the cache as well as the storage.** Search and lookup by file id use only the cache. `PersonalFilterCache` must override `get` (by path **and by id**), `getId`, `getPathById`, `inCache`, `getFolderContents*`, `search*`/`searchQuery`, `getQueryFilterForStorage` and `getCacheEntryFromSearchResult`. The last two are what unified search uses.
- **Marks are read from the database on every request**, never from a shared cache, so marking takes effect at once (FR-016).
- **Versions trap**: `LegacyVersionsBackend::getVersionsForFile()` treats the file as the *current user's*. For a preview file it would find no versions on disk and then **delete the leaver's version records** (`versionsMapper->delete`). The app therefore registers `PreviewVersionBackend` for `PreviewStorage` in `info.xml` (`<versions>`). It reads the leaver's versions and refuses rollback, delete, create and metadata changes. This must ship together with the preview.
- **File-id trap (existing hole)**: `TaskProcessing\Manager::validateUserAccessToFile()` accepts anyone who has a *mount containing* the file id and then loads the file as root. With the preview mounted, a successor could guess ids of Personal files and have an AI task read them. The check must resolve the id through the user's own folder. This is a separate hardening PR that **must land before the preview**. The other callers of `getMountsForFileId()` (`comments`, `systemtags`, `workflowengine`) already resolve through the user folder or the mount's cache.
- **Cost**: the provider runs on every file system setup of every account, so it must be a single indexed query. Changes dispatch `InvalidateMountCacheEvent` for the people affected.
- **Alternatives considered**: Real shares created on the leaver's behalf (would appear as the leaver's shares, cannot exclude subfolders, and put names into notifications); mounting the whole home folder (exposes keys and uploads).

## R6. What counts as personal

- **Decision**: A mark stores the folder's **file id**; `PersonalScope` resolves it to a path on each request. Renames, moves and even deletion keep the file id, so the mark follows (including a Personal folder that sits in *Deleted files*).
- For a personal path `files/P` the scope covers `files/P`, `files_versions/P`, and entries in *Deleted files* (with their versions) that came from `P`.
- **Deleted items** only record the folder path they came from, as text (`files_trash.location`). If the folder was renamed later, that text no longer matches. `NodeRenamedEvent` therefore records former paths of marked folders with the period in which they applied.
- **Unattributable deleted items are withheld.** If an item's origin is neither an existing non-personal folder in the leaver's *home storage* nor inside a deleted non-personal folder, the preview hides it. Two cases need this: folders renamed before they were marked, and copies of files the leaver deleted from *someone else's* share (`Trashbin::copyFilesToUser()`), which FR-023 excludes.
- The successor sees only how many items were withheld. The leaver sees the list in **My offboarding** with a link to *Deleted files*, because such items are not deleted at cutoff and stay in the disabled account.
- **Trade-off, for product to confirm**: this shows slightly fewer deleted files than FR-022 literally says, in favour of FR-015.
- **Alternatives considered**: Storing paths (breaks on rename); showing unattributable items (could disclose names of private files).

## R7. Sharing from the preview

- **Decision**: The app keeps its own `grants` (successor → helper, one work file or folder). A helper gets a read-only mount through the same filtered storage. At cutoff each grant becomes a normal read-only share by the successor on the transferred item.
- **Rationale**: With native shares, a helper who receives a *parent* of a Personal folder would read it directly from the leaver's home, past the filter. Activity would also announce changes inside it, because the access list walks up through all parents. Neither can happen if core never sees a share.
- **Rules**: accounts only; work files only, since *Deleted files* stay behind at cutoff (FR-033). Existing restrictions are applied with `IShareManager`: `shareApiEnabled`, `sharingDisabledForUser`, `shareWithGroupMembersOnly` with its exclusion list. Grants end when the plan is cancelled, the successor is replaced, or the item becomes personal.
- **Trade-off**: helpers are added in the web sidebar (or through the API), not from the share dialog of desktop and mobile apps.
- **Alternatives considered**: Native shares plus a storage wrapper on the helper's `SharedStorage` (still leaks through the access list).

## R8. Transferring files

- **Decision**: Own transfer code in the app. The part that is identical, checking encryption readiness and quota, is extracted from `OwnershipTransferService` into `OCA\Files\Service\TransferPrecheckService` without behaviour change and used by both.
- **Rationale**: `OwnershipTransferService` hard-codes its folder name, moves all incoming shares, hands re-shares to the new owner and only prints failed shares to the console. Making all that optional would put existing callers at risk.
- **Procedure**: create the target folder and store its file id in the plan; then move **each top-level item separately** with `View::rename(…, ['checkSubMounts' => false])`, which also triggers the versions listener. The heartbeat is updated per item.
- **Resuming**: an item absent from the source is done. An item present in both places was interrupted; the source is complete, so the partial copy is removed and the move repeated. Moving the root folder in one go could not be resumed like this.
- **Quota**: compare against non-personal size only.
- **Encryption**: end-to-end encrypted folders and server-side encryption without master key fail the check. The walk can be slow, so quick checks run on saving and the full walk runs in the background afterwards and daily (FR-013).
- **Names**: `Handover from <display name> (<date>)`, made unique. If the display name is unusable, the user id is used.
- **Versions**: kept across home storages on local storage, object storage and with master-key encryption (`TransferFilesStepTest::testVersionsAreKept`, run on all three).
- **Object storage**: the encryption wrapper is always installed, so `View::rename()` copies between two homes and gives files new ids. `HomeMover` therefore moves the file cache entries directly when the leaver's files cannot be encrypted. Encrypted homes are still copied; notes are carried over to the new ids.

## R9. Transferring shares

- **Decision**: Record all shares in `transfers` **before** files move, then update each through its provider (`IProviderFactory::getProviderForType()->update()`) and dispatch `ShareTransferredEvent`.
- **Why not `IShareManager::updateShare()`**: it re-applies today's policy to old shares. It compares expiry dates as objects, so every share with an expiry date is re-validated and can be rejected if a stricter maximum was set since. Group-only sharing and duplicate checks can also reject it. FR-034 requires unchanged shares, and only the owner changes here. Passing no plain-text password to the mail provider avoids sending a new one.
- **Reading shares**: the leaver is already disabled and `hide_disabled_user_shares` defaults to on, so shares must be read with `onlyValid: false`. Consequence: links do not work between step 1 and step 5, or while a plan is failed. The failure notice says so.

| Share | Action |
|---|---|
| Leaver owns the item and made the share | owner and initiator become the successor |
| Someone else re-shared the leaver's item | owner becomes the successor, initiator unchanged |
| Leaver re-shared someone else's item | initiator becomes the item's owner; owner notified (FR-035) |
| Same, but the owner is on another server | cannot be changed here; recorded as partial failure |
| Recipient is the successor | removed after the move, since they now own the item |
| Expired | left out, counted |
| On a team folder or external storage | not the leaver's own file; recorded as "not transferred" |

- **Link permission**: links only work while their owner may create links. If the successor may not, the plan managers are warned at planning time and it is recorded as a partial failure.

## R10. Incoming shares

- **Decision**: One notification per sharer, listing their items, with a primary action that calls `POST …/reshare-offers/{offerId}`. It creates shares as that sharer through `IShareManager::createShare()`, so today's sharing rules apply. Permissions are the original ones reduced to what the sharer holds now.
- Shares received from other servers cannot be offered this way; the report counts them.

## R11. Ending access

- **Decision**: `IUser::setEnabled(false)`, then app passwords (`PERMANENT_TOKEN`) are marked for wipe with `RemoteWipe::markTokenForWipe()`, tokens already marked are kept, and all other tokens are invalidated. Remembered sign-ins are removed.
- **Rationale**: A token marked for wipe throws `WipeTokenException` on every normal use but still answers `/core/wipe/check`, which is exactly FR-032. `RemoteWipe::markAllTokensForWipe()` would also mark browser sessions, which cannot be wiped.
- **Interpretation**: Nextcloud has no separate registration for remote wipe. Every device with an app password counts as registered. The planning dialog and **My offboarding** say this, because synced files are removed from the device.

## R12. Deleting Personal folders

- **Decision**: Delete on the home storage, not through the leaver's view, with trash paused; then remove versions, matching deleted items and their versions, shares, notes and thumbnails. Afterwards confirm that no cache entry remains under those paths, and fail the step otherwise.
- **Rationale**: A view would include mounts inside the folder, such as a received share. Ordinary deletion moves items to *Deleted files* (FR-017).
- Re-running is harmless: whatever is gone is skipped.

## R13. Roles

- **Decision**: `RoleHandoverService` computes one row per membership or assignment, shown on the plan beforehand and applied at cutoff. The stored authority (`authority_type`, `authority_id`) is written only when the successor is set. At cutoff it is recomputed for the same person and **capped** at the stored type. If it no longer holds (account disabled, rights lost, connector not Live), the rows become *awaiting confirmation*.
- Groups that confer administration rights are excluded for membership **and** group-admin assignment, and this is re-checked when granting. Groups that cannot be changed (`IGroup::canAddUser()` is false) are *not possible*. Existing roles are skipped, so repeats are safe.

## R14. Out-of-office

- **Decision**: `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` with last day `2037-12-31`, the last year whose end fits the 32-bit `last_checked` column of the job list, then `IAvailabilityCoordinator::clearCache()`. The first day is today's date **in the leaver's time zone**, because the service interprets it there and could otherwise start a day late. The short status is limited to 100 characters, the display name of the replacement to 64.
- There is no public API to set an absence. `dav` is always enabled.

## R15. HR interface security

- **Secret storage**: verifying an HMAC needs the original secret, so it cannot be hashed. It is encrypted with `ICrypto`, shown once, and never returned by API, occ, log or export. This is how "cannot be read back" is met.
- **Signed content**: `<timestamp>.<raw body>` for `POST`, and `<timestamp>.GET.<path>` for polling, with the path starting at `/ocs/v2.php/` so that subfolder installations and proxies do not change it. Compared with `hash_equals()`. The raw body is read before parsing.
- **Uniform refusal**: unknown, deleted, paused or Setup connector and bad signature or time all give the same `401`. Connector ids are 32 random characters. For unknown connectors a dummy signature is computed, so timing does not reveal them.
- **Limits**: 64 KB body, `#[AnonRateLimit]` per address, plus `ILimiter` per connector. No brute-force delay by IP address, since HR systems often share one.
- **Duplicates**: `event_ids` with a unique index on connector and hash of the event id, kept as long as the connector. The insert is the claim. `unmatched` events release it.
- **Processing** is in the request, so the answer can contain the plan id. Events left unprocessed by a crash are picked up by `DispatchJob`. Email and cutoff always run in the background.

## R16. Matching email addresses

- **Finding**: accounts can change their own system address without verification unless `allow_user_to_change_email` is `false`. That setting defaults to **true**. `IUserManager::getByEmail()` looks only at this address.
- **Decision**: an address counts if it is (a) the system address of an account for which `IUser::canChangeEmail()` is false, or (b) an additional address with `getLocallyVerified() === VERIFIED`. Candidates from both are combined; exactly one account must remain. Untrusted addresses are ignored, so nobody can block a match by claiming an address.
- **Consequence administrators must know**: with default settings, most events stay `unmatched`. Connector setup therefore shows how many accounts can be matched and how to fix it.
- **Alternatives considered**: Trusting all system addresses (rejected in D10); a separate address-to-account table (new data to maintain).

## R17. Callbacks

- **Decision**: `CallbackClient` turns off automatic redirects and follows at most 3 itself, checking each address against the connector's approved destinations (scheme, host, port, optional path prefix). Query strings and credentials are not approved and not logged.
- **Local networks**: only a destination flagged `allow_local`, which only an instance admin can set, is called with `nextcloud.allow_local_address`. If the instance has `allow_local_remote_servers = true`, core skips its own check and DNS pinning. The app then resolves the host itself and refuses local addresses without the flag.
- **Remaining risk**: in that one configuration, a changed DNS answer between check and connection is possible.
- **Retries**: rows in `callbacks` with `next_attempt_at`; 1, 5, 15, 60 minutes, then hourly for 24 hours, rounded up to the next cron run. Only the first 2 KB of an answer are read.

## R18. Report and PDF

- **Decision**: The report is a stored JSON snapshot with a web page. The PDF is generated in the browser with `jspdf` (MIT, 4.2.1 confirmed on the npm registry), embedding `core/fonts/NotoSans-Regular.ttf`.
- **Rationale**: The server has no PDF library, and adding one means a change to the separate `nextcloud/3rdparty` repository. The access check is the one that guards the report data.
- **Known limit**: Noto Sans lacks CJK and Arabic glyphs, so accounts are always printed as "Name (user id)"; user ids are limited to Latin characters.
- **Alternatives considered**: Server-side `dompdf` (new server dependency, same font limits); the browser's print dialog (not a download).

## R19. ZIP of Personal folders

- **Decision**: Streamed on request with `OC\Streamer`, as `ZipFolderPlugin` does, only for the leaver and only before cutoff. Nothing is stored. Received shares mounted inside are skipped.
- `OCP\…\ZipResponse` needs all files opened in advance, so it does not suit large folders.

## R20. Traceability and telemetry

- **Audit**: `CriticalActionPerformedEvent` with a stable operation id such as `offboarding.plan.created`. `admin_audit` records it without changes. Jobs have no session, so actor or connector is always a parameter.
- **Events for other apps**: typed events that implement `IWebhookCompatibleEvent`, so `webhook_listeners` works too.
- **Telemetry (FR-048)**: opt-in telemetry is sent by `survey_client`, which is **not in this repository** and has no extension point here. The app provides `TelemetryService::getAggregates()`; reading it needs a small PR in `nextcloud/survey_client`. FR-048 is not complete until then.

## R21. User interface

- **Accounts**: `OCA.Settings.UserList.registerAction()` exists. The script loads on `OCA\Settings\Events\BeforeTemplateRenderedEvent`. The action is hidden by the `enabled` callback; the server decides.
- **Files**: `registerFileAction()` (mark as Personal, notes) and `registerSidebarTab()` (notes, helpers) from `@nextcloud/files`.
- **Settings**: a personal section and a delegable admin section (`IDelegatedSettings`), Vue 3 with `@nextcloud/vue`.
- Public share pages, Smart Picker and reference widgets need no change: nothing here is offered to anonymous visitors.

## Resolved unknowns

No `NEEDS CLARIFICATION` items remain. Points for product or maintainers to confirm: withheld deleted items (R6), helper sharing on the web only (R7), wiping all devices with an app password (R11), email matching under default settings (R16), and the `survey_client` change (R20).
