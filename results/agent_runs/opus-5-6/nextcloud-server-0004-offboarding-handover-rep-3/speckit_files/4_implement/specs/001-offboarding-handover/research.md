# Research: Offboarding and Handover

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) | **Date**: 2026-12-26

Findings come from reading this checkout (36.0.0 dev). Nothing was executed: PHP is not installed here and the `3rdparty` submodule is not checked out. Items that need a running instance are listed under [To verify during implementation](#to-verify-during-implementation).

## R1. Where the feature lives

- **Decision**: One new bundled app, `apps/offboarding` (namespace `OCA\Offboarding`), shipped and enabled by default. It changes no behaviour in existing apps.
- **Rationale**: The feature spans files, sharing, accounts, groups, DAV and settings, so no existing app owns it. `files_reminders` and `webhook_listeners` are the closest structural models. FR-074 is easiest to guarantee when `OwnershipTransferService` is untouched.
- **Alternatives considered**: Extending `apps/files` (couples HR and account logic to files); a separate repository (the spec ships it with 36); two apps, plan and connectors (they share the plan state machine; separate PRs give the same delivery split).

## R2. Transferring files

- **Decision**: A new `FileHandoverService`. It fixes the target folder name on the plan before moving anything, creates the folder, then moves each direct child of `<leaver>/files` with `View::rename(..., ['checkSubMounts' => false])`. Mounts below the home are skipped and reported. After each child it moves the matching `files_versions` entry itself.
- **Rationale**:
  - `OwnershipTransferService::transfer()` rejects a non-empty destination in move mode, uses another folder name, transfers incoming shares and only writes share errors to console output.
  - Moving by child makes the run resumable: what is still in the source is the remaining work.
  - **Versions are not moved in background jobs today.** `FileEventsListener::pre_renameOrCopy_hook()` returns early without a session user, so `Storage::renameOrCopy()` finds no remembered source. Version rows are keyed by file ID and stay valid, but the version files must be moved explicitly.
- **Alternatives considered**: Adding modes to `OwnershipTransferService` (risks FR-074); one rename of the whole `files` folder (not resumable across storages); setting a fake session user in the job (affects audit and activity attribution).

## R3. Transferring shares the leaver made

- **Decision**: `ShareHandoverService` collects shares with `IShareManager::getSharesBy(..., reshares: true, onlyValid: false)` for every supported type **before** files move, and stores their IDs in the item ledger. After the move it sets owner, initiator and node ID and saves through `IProviderFactory::getProviderForType($type)->update($share)`, then dispatches `ShareTransferredEvent`. Each share gets its own result.

  | Case | Treatment |
  |------|-----------|
  | Leaver's own file | Owner becomes the successor; initiator too if it was the leaver |
  | Recipient is the successor | Share removed, because they now own the file |
  | Recipient account deleted | Share left out and reported |
  | Reshare of someone else's file | Initiator becomes the **file owner**; successor gets nothing (FR-039) |
  | Share from a mount without an owner (`IShareOwnerlessMount`, e.g. team folders) | Reassigned to the successor only if they can reach and share the file. Tried again after roles are handed over, otherwise reported |

- **Rationale**: `IShareManager::updateShare()` compares expiry `DateTime` objects by identity and so re-validates them every time. It rejects expired shares and applies current maximum-expiry rules, which would break FR-038. The provider keeps token, password hash and expiry unchanged and sends no mail when no plain-text password is passed.
- **Known limits**:
  - `isHiddenDisabledUserShare()` defaults to hiding shares of disabled accounts, so links pause between step 1 and step 5. Both steps run in one job to keep this short. The instance setting is not changed.
  - `checkShare()` blocks link and email shares whose *owner* may not create links. If the successor is excluded from link sharing, this is shown when planning and reported at cutoff.
  - The federated provider does not store a new node ID. If a storage move changes the ID, that share is reported as failed.
- **Alternatives considered**: `updateShare()` as today (above); delete and re-create (new tokens, broken links).

## R4. Preview mount

- **Decision**: `PreviewMountProvider` (an `IMountProvider`) gives the successor a non-movable mount at the root of their Files.
  - Before opening: a mount on an app-data folder with one generated `README.md` holding the explanation and opening date.
  - After opening: `PreviewStorage`, a `Jail` on `files` of the leaver's home storage, plus a nested *Recently deleted* mount on `files_trashbin/files`.
  - Every read method checks one `PersonalFilter`. Every write method returns false and permissions are masked to `READ`.
  - `instanceOfStorage(IHomeStorage::class)` returns false, as in `SharedStorage`, so home-only behaviour (trash bin, quota) does not apply.
  - Watcher, scanner, propagator and updater are no-ops.
- **Rationale**: Real mounts reach web, desktop, mobile and WebDAV without client changes. Refusal at storage level covers every client.
- **Immediate revocation (FR-025)**: Access depends on plan state and timestamps read when the storage is built, never on the background job or the cached mount list. Status changes also dispatch `InvalidateMountCacheEvent` for the affected accounts. If plan state or filter cannot be loaded, the preview fails closed.
- **Alternatives considered**: A real share from leaver to successor (visible to and editable by the leaver, no exclusions, no trash or versions); a snapshot copy (doubles storage, not live).

## R5. Hiding personal folders

- **Decision**: Marks store only the file ID. `PersonalFilter` resolves them to current paths per request and is applied by `PreviewCache`, a `CacheJail` subclass:
  - `get`, `getId`, `getPathById`, `inCache`, folder listings and `formatCacheEntry` treat hidden entries as missing.
  - `getQueryFilterForStorage()` adds a negated path condition. Filtering only the results would leave gaps in pages that reveal hidden matches.
  - Ancestor sizes are reduced by the outermost marks below them. Unknown sizes stay unknown.
  - The ETag is combined with a marks revision so clients refresh after each change.
- **Rationale**: Direct links, thumbnails, comments, tags and archive downloads resolve file IDs through the user's folder, and `Root::getByIdInPath()` asks the mount's cache. The comments and system tag activity listeners also resolve the node per account, so a hidden entry produces no activity.
- **Deleted items**: `files_trash` keeps the original location. Marking a folder records existing trash entries below it; a `BeforeNodeDeletedEvent` listener records later ones. Restoring an entry elsewhere keeps it personal. *Recently deleted* shows only entries deleted since plan creation that are not recorded as personal, with the `.d<timestamp>` suffix translated to a readable name that keeps the file extension.
- **Versions**: `PreviewVersionsBackend` is registered for `PreviewStorage`. It checks the filter, reads through the leaver's node and refuses rollback. It does not implement `IDeletableVersionBackend`.
- **Marking rules**: Only folders on the leaver's home storage. Refused for the root, for a folder inside a shared parent, and for one that is or contains a share. While marked, `BeforeShareCreatedEvent` refuses shares of the folder, its contents **and its parents**, and `BeforeNodeRenamedEvent` refuses moving it into a shared folder. The spec names only the first two; parents and moves are included because either would expose the contents (SC-005).

## R6. Sharing from the preview

- **Decision**: Not `oc_share`. The successor's grants live in `offboarding_grants`; each colleague gets a `PreviewStorage` mount on that item with the same filter. At step 5 each grant becomes a normal read-only user share created by the successor.
- **Rationale**: Regular shares would leak or outlive the plan:
  - `SharedStorage` resolves through the share owner. With the leaver as owner it would bypass the filter.
  - `files_sharing` `Cache` returns the root entry from the share row, including the unfiltered size.
  - `getAccessList()` walks up parents, so activity could name a colleague as affected by changes inside a personal folder.
  - Ending a grant is one state check, with no orphans.
- **Consequence**: The normal Sharing tab offers nothing for preview items, because they lack the share permission. A *Handover* sidebar tab provides sharing. The colleague search accepts only accounts.
- **Alternatives considered**: Regular shares with the successor as owner (last two leaks remain); a new share type (`ProviderFactory` maps types to fixed providers).

## R7. Authority

- **Decision**: One `PlanAccessService` used by controllers, commands and jobs, always evaluated before the action. Rules in order: refuse if actor is the leaver; instance admin allowed; leaver in `admin` refused; offboarding admin or `isDelegatedAdmin()` allowed; otherwise team-lead setting on and `ISubAdmin::isUserAccessible()`.
- **Rationale**: This mirrors `UsersController::setEnabled()`, the rule for disabling accounts today. `isUserAccessible()` returns true for oneself, hence the self check first.
- **Offboarding admin**: a member of a group delegated `OCA\Offboarding\Settings\Admin`, found with `AuthorizedGroupMapper::findAllClassesForUser()` and subject to `IRemoteAddress::allowsAdminActions()`, as in the security middleware. Admin endpoints use `#[AuthorizedAdminSetting]`.
- **Response**: Missing account, missing plan and missing permission all return the same `404`. Changes that lead to disabling an account need password confirmation, as today.
- **Successor search**: own endpoint. Suggestions follow `currentUserCanEnumerateTargetUser()` and the enumeration settings; an exact account name or email always works (FR-015).

## R8. One open plan and exactly one winner

- **Decision**: `open_key` holds the leaver's UID while the plan is open and `NULL` afterwards, with a unique index. Every change is a conditional `UPDATE ... WHERE id = ? AND status IN (...) AND revision = ?`. Cutoff start is such an update, too.
- **Rationale**: All supported databases allow several `NULL`s in a unique index. Affected-row count decides races between change, cancel and start without long transactions.
- **Alternatives considered**: `ILockingProvider` (may be disabled or volatile); check-then-insert (race).

## R9. Running the cutoff

- **Decision**: `DispatchCutoffsJob` (time-sensitive `TimedJob`, every run) opens due previews, claims due plans and adds one `RunCutoffJob` per plan. The runner stores a result per step, a heartbeat and a run token. If the heartbeat is older than one hour the plan becomes `failed` and can be retried; a stale runner notices the changed token and stops at its next checkpoint.
- **Rationale**: With system cron every 5 minutes this meets the 10-minute limit. One job per plan keeps a slow plan from delaying others where several workers run. AJAX cron cannot guarantee it, so a setup check warns.
- **Step order**: as FR-033. The last-enabled-admin check runs before step 1, the only check that may prevent disabling. Retry resumes at the failed step, but always re-disables an account that was re-enabled meanwhile.

## R10. Securing the account and remote wipe

- **Decision**: `setEnabled(false)` and verify with `isEnabled()`; delete temporary (browser) tokens; mark permanent tokens for wipe through `RemoteWipe::markTokenForWipe()`; remove remembered logins with `RememberLoginTokenMapper::deleteByUid()` and any legacy `login_token` preference values.
- **Rationale**: A wipe-marked token throws `WipeTokenException` on use, so access ends at once, while `WipeController` still recognises it. `invalidateTokensOfUser()` would remove the tokens and prevent the wipe. OAuth access tokens are permanent tokens, so they are covered; refreshing one fails for the same reason.

## R11. Deleting personal folders

- **Decision**: First confirm every mark resolves in home or trash, or was recorded as permanently deleted by the leaver; otherwise fail. Then pause the trash (`ITrashManager::pauseTrash()`), delete nodes, trash entries, version folders, comments, notes and thumbnails, and check the file cache for the recorded IDs. Marks are removed only after that check.
- **Rationale**: Version cleanup hooks depend on session context (R2), so versions are deleted explicitly. Storing no names means nothing can leak from plans, logs or reports.
- **Limit**: Storage-level backups and snapshots are outside the application's control; the admin documentation says so.

## R12. Role handover

- **Decision**: At step 7, evaluate the authority of whoever last set the successor. Never hand over `admin` or any group in `authorized_groups`. For a team lead, only groups where `isSubAdminOfGroup()` still holds. Use `canAddUser()` for read-only backends. Everything withheld is stored as a ledger item an admin can grant later.
- **Granting later**: uses today's rights: `addToGroup` rules for memberships, instance or delegated user admin for group-admin assignments. Being offboarding admin alone does not suffice. Groups with delegated rights need an instance admin.

## R13. Out of office

- **Decision**: `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` with last day `2037-12-31`.
- **Rationale**: The service schedules an end job at the end date, and `oc_jobs.last_checked` is a 32-bit integer. A date such as 9999-12-31 would overflow. 2037 needs no schema change.
- **Alternatives considered**: Nullable end date (public `IOutOfOfficeData` change for all consumers).

## R14. PDF report

- **Decision**: Add `dompdf/dompdf` to `nextcloud/3rdparty`, with remote resources, embedded PHP and JavaScript disabled and the Noto fonts from `core/fonts`.
- **Rationale**: The server has no PDF writer. Packagist, checked 2026-12-26: v3.1.6, LGPL-2.1, PHP 7.1–8.x, three small dependencies. The bundled Noto fonts include Japanese, Korean and Chinese.
- **Alternatives considered**: `mpdf/mpdf` (GPL-2.0-only, not compatible with AGPL-3.0-or-later); `tecnickcom/tcpdf` 7.1.2 (LGPL-3.0-or-later, but more than ten packages); browser print (FR-046 asks for a download); `IConversionManager` (needs an Office app).
- **Risk**: Needs a separate pull request in another repository. In-app and email reports do not depend on it.

## R15. HR request authentication

- **Decision**: HMAC-SHA256 over `timestamp \n METHOD \n path \n raw body`, details in [contracts/hr-connector-api.md](contracts/hr-connector-api.md). The path is the canonical `/ocs/v2.php/...` route without host or web root. Query parameters other than `format` are refused.
- **Rationale**: Covers FR-052, and works behind proxies that change the host or prefix. The path includes the connector and event ID, so a request cannot be reused for another. The raw body is read from `php://input`, as `SignatureManager` does.
- **Protection**: 64 KB body limit, `#[AnonRateLimit]`, a per-connector `ILimiter`, `#[BruteForceProtection]`, `hash_equals()`. Unknown connectors run the same computation against a dummy secret. Secrets are encrypted with `ICrypto`, because HMAC needs the plain value; hashing is not possible.
- **Failed signatures** increase a counter on the connector and are not stored. Otherwise anyone could push real events out of the 500-entry log.
- **Alternatives considered**: `ISignatureManager` (RSA HTTP signatures for federation, not the agreed contract).

## R16. HR event processing

- **Decision**: The controller stores the event and answers `202`. `ProcessHrEventsJob`, with parallel runs disabled, works through events in ID order. De-duplication rows (`offboarding_hr_events`) are separate from the trimmed delivery log (`offboarding_hr_deliveries`).
- **Rationale**: One ordered queue gives per-leaver order even when connectors identify the leaver differently. A unique index on connector and event ID settles simultaneous duplicates.

## R17. Trusting an email address

- **Decision**: Match with `IUserManager::getByEmail()` (system address only). Trusted when one of these holds:
  1. The account cannot change its address (`canEditProperty`, which covers `allow_user_to_change_email` and LDAP mail attributes).
  2. `offboarding_addr_trust` has a record for the current address: set by an admin for another account (`UserChangedEvent` with a different, authorised session user) or confirmed.

  Otherwise the event is held. Any address change removes the record.
- **Rationale**: Nothing records today who set an address. Uncertain sources, including changes without a session, stay untrusted. Instances that allow self-service will see many confirmations at first; mapping the account name avoids them.

## R18. Callbacks

- **Decision**: An outbox table and a job. For each attempt and each redirect hop, `CallbackClient`:
  1. compares scheme, host and port with approved destinations;
  2. resolves the host itself, and requires instance-admin approval if any address is local or the scheme is not HTTPS;
  3. pins the checked addresses with `CURLOPT_RESOLVE`;
  4. sends with `allow_redirects => false`, following at most three hops itself;
  5. reads at most 2 KB of the response.
- **Rationale**: `allow_local_address` switches off the client's DNS pinning entirely, and `allow_local_remote_servers` does so for the whole instance. Neither may weaken this check (FR-063), so the app does its own using `IpAddressClassifier`.
- **Order**: per plan and address, a newer status waits for the older one, so HR never sees `completed` followed by `executing`.
- **Limits**: Retry times are earliest times; with 5-minute cron the 1-minute retry runs at the next cron run. With an outgoing proxy the proxy resolves the name, so pinning has no effect there. The settings page says so.

## R19. User interface

- **Decision**:

  | Place | Mechanism |
  |-------|-----------|
  | Accounts: *Start offboarding* | `OCA.Settings.UserList.registerAction`, loaded on `BeforeTemplateRenderedEvent` of settings |
  | *My offboarding*, plan details, reports, sharer page | App page `/apps/offboarding`; navigation entry only for people with a plan |
  | Files: notes and preview sharing | `registerSidebarTab()` from `@nextcloud/files`, plus a DAV property for notes |
  | Files: *Mark as personal* | File action, shown only to a leaver with an open plan |
  | Administration | `IDelegatedSettings` section |

- **Rationale**: All are existing extension points; no settings or files code changes. Vue 3, TypeScript and `@nextcloud/vue`, as in current apps.
- **Personal ZIP**: `OC\Streamer` with tar disabled. `ZipResponse` switches to tar on macOS and needs all file handles open at once.

## R20. Audit, activity, events, telemetry

- **Decision**: `CriticalActionPerformedEvent` for audit, which `admin_audit` already logs; an activity provider; typed events in `OCA\Offboarding\Event` implementing `IWebhookCompatibleEvent`; `TelemetryService` returning aggregates only.
- **Rationale**: No change to `admin_audit` is needed. `survey_client`, which handles telemetry opt-in, is in another repository and needs a small follow-up to read the aggregates.

## To verify during implementation

| Topic | Check | Result |
|-------|-------|--------|
| R4 | Desktop and mobile clients handle the mount changing from placeholder to content, and its removal | Open: needs real clients. Appearing, content and removal are verified over WebDAV and in the browser |
| R4 | Nested *Recently deleted* mount appears although the parent storage is read-only | Verified on local and object storage, and with encryption |
| R4 | Object storage homes behave like local homes, including direct downloads | Verified with S3 (MinIO) for all integration scenarios. Direct downloads open |
| R2 | File IDs survive a move between home storages on local, object and multi-bucket setups | Verified on local, object and multi-bucket S3 |
| R3 | Talk, Teams and Deck share providers accept `update()` with a changed owner | Open: these apps are not part of this checkout |
| R10 | Android, iOS and desktop clients still receive the wipe for a disabled account | Open: needs real clients |
| R5 | External apps that use file IDs directly (full-text search, `notify_push`, Recommendations) do not reveal personal items | Open: `IUserMountCache::getMountsForFileId()` also lists the successor for personal items, so apps must resolve the node before they show anything |

Also verified: cutoff with server-side encryption and the master key. It showed that home storages have no encryption and quota wrapper in background jobs until an account is set up, and that encrypted versions in folders must be moved one by one. `HomeStorage` and `FileHandoverService` handle both.

Measured on PostgreSQL with 300,000 files in 300 folders: two queries for the mounts of an account without a plan, 0.02 s for a preview folder with 1,000 items, about one minute for the cutoff with 48 MB of memory.
