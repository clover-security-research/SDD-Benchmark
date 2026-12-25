# Research: Offboarding and Handover

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md) | **Date**: 2026-12-25

Findings come from reading this checkout (Nextcloud 36.0.0 dev). Nothing was executed: PHP and the `3rdparty` submodule are not present in the planning environment. Points that must be proven by a test are marked **Verify**.

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/offboarding` (namespace `OCA\Offboarding`), in `shippedApps` and `defaultEnabled`, not `alwaysEnabled`. Existing apps change only where listed in the plan.
- **Rationale**: The required URL is `/ocs/v2.php/apps/offboarding/...`. The feature spans files, sharing, groups and settings and belongs to none of them. `files_reminders` and `webhook_listeners` show the pattern.
- **Alternatives considered**: Extending `settings` or `files` (cannot be disabled separately, wrong URL); core code (larger public API surface).

## R2. Permission checks

- **Decision**: One `PlanAccessService` answers every permission question, and controllers, commands, jobs and mounts all call it. It uses an `AccountPrivilegeService` that reads instance-admin and delegated classes directly from group membership and `AuthorizedGroupMapper`. An offboarding admin is a member of a group authorised for `OCA\Offboarding\Settings\Admin`.
- **Rationale**:
  - `SubAdmin::isUserAccessible()` returns `true` for the person themself, so the leaver is excluded first (FR-002).
  - `GroupManager::isDelegatedAdmin($uid)` returns `false` whenever the *current request's* IP is outside `allowed_admin_ranges`. `isUserAccessible()` uses it to protect the *target*, so from such an IP a team lead could reach a delegated admin. The same happens to authority checks when cron runs over HTTP. FR-001 says "never", so the target check must not depend on the request.
  - The requesting person's own admin rights still go through `isAdmin()`/`isDelegatedAdmin()`, so the IP restriction keeps applying to them.
- **Refusals**: always the same `404` body, whether the plan or account is missing or forbidden (FR-004). The only distinct refusal is for the leaver's own account.
- **Alternatives considered**: Middleware attributes alone. They cannot express per-plan rules; they are used in addition.

## R3. One open plan per leaver

- **Decision**: Nullable column `open_leaver` holds the leaver's UID while the plan is open and `NULL` otherwise, with a unique index. Edits use an integer `revision` and a conditional `UPDATE ... WHERE id = ? AND revision = ? AND status IN (...)`.
- **Rationale**: All supported databases allow many `NULL`s in a unique index, so the database enforces FR-011 under concurrency. The same conditional update decides the race between an edit and cutoff.
- **Alternatives considered**: Check-then-insert (racy); a file lock (does not protect against other writers).

## R4. Cutoff execution

- **Decision**: `DispatchDuePlans`, a time-sensitive `TimedJob`, runs on every cron run. For every due plan it re-reads state, claims it (`status = executing`, new `claim_token`), and performs **step 1 (disable) inline for all due plans first**. It then queues one `RunCutoff` `QueuedJob` per plan for steps 2 to 8. A plan with a date of today or earlier has `cutoff_at = now` and is also queued on save.
- **Rationale**: Cron defaults to 5 minutes, within the 10-minute limit of FR-036. Many leavers share 18:00 on the last day of a month, and one large transfer would otherwise delay the lockout of everyone behind it (SC-002).
- **Crashes**: The runner updates `heartbeat_at` per step and per moved item. A plan that is `executing` without a heartbeat for 60 minutes is set to `failed` at its current step and people are alerted. The claim token is checked before every step, so a stalled runner cannot continue beside a retry.
- **Time**: `last_day` + `cutoff_time` in the instance time zone (`default_timezone`) is converted once to UTC `cutoff_at`. PHP maps a non-existent local time forward and an ambiguous one to its first occurrence.
- **Limit**: With AJAX cron there is no schedule. A setup check warns unless cron mode is `cron` or `webcron`.

## R5. Locking the leaver out while keeping remote wipe

- **Decision**: `setEnabled(false)`, then iterate `IProvider::getAllTokensByUser()` and invalidate every token whose type is not `IToken::WIPE_TOKEN`, then delete the `login_token` user values.
- **Rationale**: `invalidateTokensOfUser()` deletes everything, including tokens marked for wipe, and the device could then never fetch the instruction from `/core/wipe/check`. A wipe token only raises `WipeTokenException`, so it gives no access. OAuth refresh fails because it looks up the deleted token. `UserDisabledTokenCleanupListener` already handles direct-editing tokens.
- **Interpretation**: "Devices registered for remote wipe" means tokens already marked for wipe. Cutoff does not mark other devices.
- **Alternatives considered**: Marking all tokens for wipe (would wipe personal phones, not requested).

## R6. File transfer

- **Decision**: Extend `OCA\Files\Service\OwnershipTransferService` with separate public operations that return typed results: `analyseForHandover()`, `collectOutgoingShares()`, `moveHomeContents()` and `reassignShare()`. The existing `transfer()` keeps its signature and behaviour and shares the extracted private code.
- **Rationale**: Reuses the quota, encryption and node-ID handling. The spec lists why `transfer(move: true)` cannot be used as is.
- **Moving**: The target folder name is chosen and stored first. Each top-level child of `/<leaver>/files` is renamed into it with `checkSubMounts => false`, so mounts are neither followed nor moved. Every child is recorded as `moving`, then `moved`.
- **Retry**: Children already `moved` are skipped. If a child is `moving` and exists on both sides (interrupted copy between storages), the remaining source goes to `<name> (retry N)` and is reported. Nothing is merged, overwritten or deleted on a guess.
- **Preconditions**: The successor must be usable, have enough space, and be ready for encryption. End-to-end encrypted folders make the step fail before any move. The same analysis runs daily on open plans for the warnings of FR-018.
- **Verify**: versions follow (existing `FileEventsListener::rename_hook`), and file IDs are kept on local, object-store and split-storage homes.

## R7. Continuing outgoing shares

- **Decision**: Before moving, store each share's full ID and relative path. In step 4 change owner and initiator per share through `reassignShare()` and record the outcome of each.
- **Findings in `Share20\Manager::updateShare()`**:
  - It compares expiry dates with `!==` on `DateTime` objects, so any share with an expiry is re-validated even if unchanged. Shares that are expired or beyond a newer maximum are refused.
  - It re-runs create-time checks, such as "only share within own groups". Those can fail for the successor, particularly as roles pass on two steps later.
- **Decision on policy refusals**: If `updateShare()` refuses for policy reasons, `reassignShare()` applies the same change through the share provider's `update()`. This grants nobody new access, and FR-045 requires existing shares to continue. The report marks these shares. Any other error is "not continued" with a reason, and the step still completes with exceptions.
- **Special cases**: Recipient is the successor: drop, using the existing `promoteLinkShares()`. Leaver re-shared someone else's item: set the initiator to the item's owner, never the successor (FR-047). Someone re-shared the leaver's item: only the owner changes. Expired shares: moved but still expired.
- **Share types**: Iterate all `IShare::TYPE_*` for which `shareProviderExists()` is true, not the fixed list in the current service.
- **Out of reach**: The new `apps/sharing` API is a separate, non-default model. If it is enabled and the leaver has shares there, the report lists them as not continued.
- **Verify**: password hashes, tokens, notes, and federated shares against a second instance.

## R8. The preview mount

- **Decision**: An `IMountProvider` gives the successor a non-movable mount backed by `HandoverStorage`: a jail on the leaver's home storage at `files`, a read-only permission mask without share permission, and a `HandoverCache` that filters personal content. Paths are filtered in the storage as well as in the cache.
- **Own root identity**: The mount has its own virtual storage ID and root cache entry, not the ID of the leaver's `files` folder.
  - `UserMountCache::getMountsForFileId()` answers "who can see this file" for activity and other apps. If the mount had the leaver's root ID, renaming a file in a personal folder would tell the successor its name.
  - A mount without any root ID is not registered at all, and `SetupManager::setupForPath()` would then not find it on direct WebDAV requests.
  - **Consequence, accepted**: looking up a previewed file by ID does not resolve for the successor. Thumbnails, comments and tags are therefore unavailable in the preview. This fails closed.
- **Filtering**: Marks are stored by file ID. An entry is hidden if it is, or is below, a marked folder's current path. `getFolderContents`, `get`, `getId`, `getPathById`, `searchQuery`, `getQueryFilterForStorage` and `getCacheEntryFromSearchResult` all filter. Sizes of ancestor folders exclude personal content, otherwise its location and size could be derived.
- **Sync clients**: Folder ETags combine the source ETag with the plan's `marks_revision`, so a new mark is noticed at once.
- **Before opening**: The storage shows an empty folder with one generated, translated text file saying when the preview opens. "Open" is computed from time and review state on each request, not from the last job run.
- **Alternatives considered**: A normal read-only share of the root (reveals nested personal folders, allows re-sharing, cannot show a waiting state); copying files (not live, uses quota).

## R9. Helper shares

- **Decision**: Store helpers in the app's own table and mount them for recipients with the same `HandoverStorage`. They are not `IShare` objects until cutoff, when each becomes a normal read-only share made by the successor on the transferred item.
- **Rationale**: A normal share resolves through the *owner's* folder. A helper given *Projects* would then see *Projects/2019 personal review*, bypassing the filter. Own mounts also make FR-032 (internal, read-only, no re-share, no links) and FR-034 (immediate end) true by construction.
- **Sharing rules**: Creation checks `shareApiEnabled`, `sharingDisabledForUser`, `allowGroupSharing`, `shareWithGroupMembersOnly` and its exclusion list from `IShareManager`.
- **UI**: The usual sharing tab is unavailable in the preview because the mount lacks share permission. The app's own sidebar tab offers "Share with helpers".

## R10. Personal content that was deleted, moved or versioned

- **Decision**: While a plan is open, a listener records every deletion by the leaver: file ID, parent folder ID, and whether it was personal then. A deleted item is hidden if it was personal at deletion, is or lies in a marked folder, or its original parent is marked now or can no longer be determined.
- **Rationale**: Moving to trash keeps the file ID but loses the parent, and the trash's stored location is only text. Recording also gives the exact set "deleted since the plan was saved" (FR-029). Unknown cases stay hidden.
- **Marking later**: Marking a folder also tags its recorded deletions and older trash items whose location lies below it.
- **Moving out**: An item the leaver moves out of a marked folder stops being personal. The marking dialog says so.
- **Purge at cutoff**: Pause the trash with `ITrashManager::pauseTrash()`. For each marked folder, delete the shares on items below it, then remove the folder on the leaver's home *storage* and cache, then its versions, then tagged trash items with theirs. Mounts below are not traversed, so other people's data stays. The marks go last, so a retry can finish.
- **No names in logs**: Deleting through the Node API would make `admin_audit` log every path and make the activity app publish it. Working on the storage avoids node events, but `CacheEntryRemovedEvent` and `ShareDeletedEvent` are still audited with a path. A small private service, `OC\Log\Audit\PathRedaction`, marks the purge as sensitive; `admin_audit` then replaces path values with `[redacted]` and keeps the file and share IDs. Entries written earlier by the leaver's normal file use are existing behaviour and stay.
- **Limitation**: Items deleted before the plan from a folder that was renamed afterwards cannot be matched. They stay in the disabled account's trash, are never shown, and expire normally.
- **Deleted items and versions in the preview**: Offered through the app's page and sidebar over read-only endpoints. The successor never gets the trash or versions WebDAV collections, which include restore and delete.

## R11. Roles

- **Decision**: `RoleHandoverService` evaluates each role at cutoff against the person or connector that last chose the successor.

| Chooser | Group membership | Group-admin assignment |
|---|---|---|
| Instance admin | all but privileged groups | all but privileged groups |
| Delegated user admin, offboarding admin, HR connector | all but privileged groups | all but privileged groups |
| Team lead | groups they administer | never |
| Disabled, deleted or no longer entitled | never | never |

- **Privileged groups**: `admin` plus every group in `authorized_groups`, evaluated at cutoff.
- **External groups**: `IGroup::canAddUser()` is false: outstanding, reason `external_group`. The result is confirmed by re-reading membership, since some backends ignore the request.
- **Teams**: The spec covers groups and group-admin assignments. Membership of Teams (Circles app) is outside; items received through a team are counted in the report.
- **Completing outstanding roles**: Requires the caller to be entitled to grant that role now. Privileged roles are listed for information, without the one-click action.

## R12. Incoming shares

- **Decision**: Step 5 changes no share. It stores one offer per direct user share and notifies the sharer. Accepting creates a new share with the permissions `leaver's current permissions AND sharer's current share permissions`, using `IShareManager::createShare()` as the sharer.
- **Rationale**: Uses normal sharing rules. If the original share is gone or the sharer lost the right, the offer is refused.

## R13. Out of office

- **Decision**: Use `OCA\DAV\Service\AbsenceService` with last day `9999-12-31`, first day = today in the *leaver's* time zone, and clear the availability cache.
- **Needed change in `dav`**: `createOrUpdateAbsence()` schedules an "end" job in `jobs.last_checked`, a 32-bit integer. A date after January 2038 overflows on PostgreSQL. The end job must be skipped for dates beyond that range.
- **Limits**: `replacement_user_display_name` holds 64 characters and `status` 100; both values are shortened. The template uses plain-text replacement and is escaped where displayed.
- **Verify**: absence is returned for a disabled account.

## R14. HR: matching people

- **Decision**: Match by account ID if mapped. Otherwise collect accounts where the *system* email or the *primary* email equals the address, ignoring case. Apply automatically only if there is exactly one, the match is on the system email, the account has no different primary email, and `IUser::canChangeEmail()` is false.
- **Rationale**: `IUserManager::getByEmail()` only looks at the system email. A user can set another verified address as primary, so relying on either value alone can be manipulated or miss an account.
- **Remembered confirmations** store connector, address and account, and are ignored once the account's addresses differ from those at confirmation.

## R15. HR: signature and intake

- **Decision**: Signature is `sha256=` + hex HMAC-SHA256 over `timestamp + "." + raw body`. Polling signs `timestamp + ".GET." + connectorId + "." + eventId`. Compare with `hash_equals`.
- **Order of checks**: body size (64 KiB) → signature → timestamp (±300 s) → connector state → event-ID uniqueness → schema. An unknown connector runs the same HMAC with a dummy key and returns the same `401`.
- **Sample capture**: Unsigned requests still get `401`, even while captured. Any other answer would reveal that the connector exists (FR-062). The sample appears in the admin page.
- **Rate limits**: Do not use `#[BruteForceProtection]` here: it delays all requests from an IP before the controller runs, so unsigned traffic behind a shared proxy would slow valid events. Instead, verify first, then use `ILimiter`/`IThrottler` in two separate budgets: failed signatures per connector and IP, and valid events per connector.
- **Raw body**: Read `php://input` once, as `OCMRequestController` does, and check the signature before parsing JSON.
- **Secret**: 32 random bytes from `ISecureRandom`, encrypted with `ICrypto`, shown once. Hashing is impossible since HMAC needs the value.
- **`ISignatureManager` not used**: it implements asymmetric HTTP signatures for federation, which the PRD's header contract does not match.

## R16. HR: processing order

- **Decision**: Store the event, answer `202`, then process per connector in order of receipt in a queued job. If an earlier event for the same employee is `held` or `unmatched`, later ones wait as `held` with reason `waiting_for_earlier_event`.
- **Duplicates**: Unique key (connector, event ID). Beyond the last 500, payload and response are blanked but the row stays, so repeats are still recognised.

## R17. Callbacks

- **Decision**: A queue table and a dedicated `CallbackClient`. For each hop: parse the URL, require HTTPS, compare scheme, host and port with the connector's approved destinations, resolve DNS, check **every** address, and pin the connection. Automatic redirects are off; up to 3 are followed by the same procedure.
- **Rationale**: `IClientService` has only an all-or-nothing `allow_local_address`, which also switches off `DnsPinMiddleware`. Pinning ourselves avoids a gap between check and connection.
- **Address classes** (using `IpAddressClassifier` plus own ranges):

| Class | Rule |
|---|---|
| Loopback, unspecified, link-local, multicast, known metadata addresses (including `fd00:ec2::254`, `100.100.100.200`), the server's own addresses and trusted domains | always refused |
| Other local or private | only if this destination was approved as internal by an instance admin |
| Public | if the destination is approved |

- `allow_local_remote_servers` does not relax these rules.
- **Pinning**: Pass `allow_local_address => true` *after* our own check, with `CURLOPT_RESOLVE` and, if a proxy is set, `CURLOPT_CONNECT_TO` with the checked address. Internal destinations bypass the proxy. **Verify** with a proxy; if pinning cannot be enforced there, the callback fails.
- **Retries**: due 1, 5, 15 and 60 minutes after failure, then hourly until 24 hours. Actual times are rounded up to the next cron run.
- Responses are read up to 2 KiB as a stream, then closed.

## R18. Report and PDF

- **Decision**: The report is built from stored step results and shown as a web page. The PDF is rendered from the same data with `dompdf/dompdf` (3.1.6, LGPL-2.1, checked on Packagist on 2026-12-25), added through `nextcloud/3rdparty`.
- **Rationale**: Neither the checkout nor its Composer files name a PDF library, and office converters are optional. FR-056 requires a PDF on every instance.
- **Hardening**: remote resources, PHP and JavaScript disabled, file access limited to the bundled Noto Sans fonts, all values escaped.
- **Limitation**: The bundled fonts lack Chinese, Japanese, Korean and Arabic. The PDF therefore prints the account ID next to each name.
- **Alternatives considered**: `tecnickcom/tcpdf` 7.1.2 (suitable licence, but its new major version was two days old); mPDF (GPL-2.0-only, incompatible with AGPL-3.0); printing from the browser (not a download).
- **Dependency on others**: Needs a separate pull request in `nextcloud/3rdparty`. The web report does not depend on it.

## R19. Audit, activity, events, telemetry

- **Audit**: Dispatch `CriticalActionPerformedEvent` with an operation ID. `admin_audit` already records it. The only change in that app is the redaction in R10.
- **Events for other apps**: Classes in `OCA\Offboarding\Events` implementing `IWebhookCompatibleEvent`, carrying IDs only. They are not added to `OCP`, which would freeze them as public API in the first release.
- **Telemetry**: `TelemetryService` returns the aggregates of FR-087. The opt-in sender `survey_client` lives in another repository and needs a small separate change there to read them.

## R20. User interface

- **Decision**:
  - **Accounts**: load a script on `OCA\Settings\Events\BeforeTemplateRenderedEvent` and call the existing `OCA.Settings.UserList.registerAction()`.
  - **Files**: file actions *Mark as personal* / *Remove personal mark*, and a sidebar tab for notes, helpers, versions.
  - **App page** `/apps/offboarding/`: *My offboarding*, *Handovers*, *Plans*, report. The navigation entry shows only if the person has something there.
  - **Administration**: a delegated section, built like the existing Vue settings.
- **Rationale**: All are existing extension points; `settings` and `files` need no change.
- **Contexts**: Actions and tab are not registered on public share pages, in the file picker or in reference widgets, since every action needs a signed-in leaver or successor.

## R21. Verification approach

- PHPUnit for permissions, state changes, matching, signatures, address checks and step logic; database-backed tests for uniqueness and claims; Behat for cutoff, WebDAV and HR over HTTP; Vitest and Playwright for the interface.
- A dedicated *leak test* gives personal files unique marker names and contents, then searches for them in every response, notification, mail, audit line, report and callback seen by others (SC-005).
