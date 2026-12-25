# Research: Offboarding and Handover

**Feature**: `001-offboarding-handover` | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

This file records the technical decisions behind the plan. Each entry gives the decision, why it was chosen, and the alternatives considered. Where a point could not be settled by reading the repository, it is listed under **Open items** with what would settle it.

Repository facts used below were checked in this checkout (Nextcloud `36.0.0 dev`, PHP `^8.3`, `vite` build, Vue `^3.5`, `@nextcloud/vue ^9.15`). `vendor/` is not installed in this checkout, so the claims about PHP class hierarchies come from reading source, not from running code.

## R1. Where the feature lives

- **Decision**: A new bundled app `apps/offboarding/` (app id `offboarding`), with the standard layout: `appinfo/` (info.xml, routes), `lib/` (AppInfo, Controller, Service, Db, Migration, BackgroundJob, Command, Listener, Settings, Mount, Notification, Exception), `src/` (Vue 3 frontend), `tests/` (unit and integration).
- **Rationale**: The feature is self-contained, has its own tables, jobs, CLI commands and settings section. Putting it in its own app keeps the core apps unchanged and matches how other bundled apps are structured (for example `apps/user_status`, `apps/admin_audit`).
- **Alternatives considered**:
  - Put the code in `apps/files` or `apps/settings`. Rejected: it would mix a large new domain into apps that have a narrow purpose and would enlarge their review scope.
  - Put it in `lib/private`. Rejected: it adds a feature to core that can be disabled as an app.
- **Open item (scope)**: `AGENTS.md` lists the apps this repository covers (files, encryption, external storage, sharing, deleted files, versions, LDAP, WebDAV Auth). A new app is not in that list. Maintainers must confirm the feature belongs in this repository before code is opened for review. See plan.md, Gate G-2.

## R2. Handover preview as a read-only mount

- **Decision**: Expose the preview through an `OCP\Files\Config\IMountProvider` in the offboarding app. For each open plan where the user is the successor, it returns a mount named `Handover from <leaver name>` at the root of the successor's Files, pointing at the leaver's home storage. The storage is wrapped so that only read and share permissions remain. The wrapper is the existing `OC\Files\Storage\Wrapper\PermissionsMask` (lib/private/Files/Storage/Wrapper/PermissionsMask.php), which masks `PERMISSION_*` bits.
- **Rationale**: `files_sharing` already shows shares as mounts through `IMountProvider` (apps/files_sharing/lib/MountProvider.php). Using the same mechanism gives web, desktop, mobile and WebDAV access with no copy, and "current state" (SC-002, FR-011) comes for free. The mask gives the read-only behaviour that FR-012 requires at the storage layer, not only in the UI (AGENTS.md: permission checks before the operation).
- **Alternatives considered**:
  - Create a real share from the leaver to the successor, read-only. Rejected: it makes the successor a share recipient of the whole home, shows up as an ordinary share, and would be changed by the leaver's own share settings.
  - Copy files into a folder. Rejected: spec FR-011 forbids a copy, and it would go stale.
- **Risks / open items**:
  - `PermissionsMask` lives in `lib/private`. Apps should use public API. Open item: check whether an `OCP` wrapper or a public mount option exists. If not, keep the use of the private class in one place with a comment-free wrapper class and flag it to maintainers.
  - The mount must be removed when the plan is cancelled or cutoff completes (FR-015). Mount providers are evaluated per request, so removal is a state change in the plan table, not a filesystem operation. Verify that the mount cache (`IUserMountCache`) does not keep stale entries after a plan changes. Settle by test.
  - Deleted files and versions (FR-011): `files_trashbin` and `files_versions` list data for the owner of the node. Whether the successor's view of the mount reaches the leaver's trash and versions must be verified in code. If it does not, the preview needs a read-only listing endpoint for trash and versions. Open item.
  - **Spike outcome (T038)**: the successor's view does not reach the leaver's trash or versions.
    - Trash: `Helper::getTrashFiles()` opens `/<uid>/files_trashbin/files` for the uid it is given (`apps/files_trashbin/lib/Helper.php:72`). The DAV trash tree is scoped to the session user (`apps/files_trashbin/lib/Sabre/RootCollection.php:43-46`). Neither path reaches the leaver's trash through the successor's mount.
    - Versions: for a mount that is not `ISharedStorage`, `LegacyVersionsBackend::getVersionsForFile()` takes the `else` branch and uses the successor's folder and uid (`apps/files_versions/lib/Versions/LegacyVersionsBackend.php:82-84`). **Known risk, fixed:** the merge loop then deleted every `oc_files_versions` row for the file ID that has no filesystem counterpart (`LegacyVersionsBackend.php:133-134`), so opening the versions tab on a file inside the preview deleted the leaver's version index rows. Fixed in `apps/offboarding` without a core change: `ReadOnlyStorageFactory` wraps the preview in `HandoverStorage`, the app's `<versions>` entry in `info.xml` routes that type to `HandoverVersionBackend`, which lists no versions and refuses version reads and writes. Regression test: `HandoverVersionsTest::testOpeningVersionsInThePreviewKeepsTheLeaversVersionRows`, which failed before the fix (the leaver's row was deleted) and passes after it. Versions of the leaver are not yet visible to the successor; that listing follows the design above.
    - Design for trash and versions: a plan-gated read-only listing that runs with the leaver as the acting user (`ITrashBackend::listTrashRoot($leaver)`, and `IVersionBackend::getVersionsForFile($leaver, $leaverNode)`). Both classes are app-private (`OCA\Files_Trashbin`, `OCA\Files_Versions`). Not built in this phase: no UI consumer exists yet, and the endpoints would add a hard dependency on two apps. Scheduled with the UI for FR-011's deleted-files and versions part.

## R3. Permanent deletion of personal folders without trash or versions

- **Decision**: Personal folders are removed in the cutoff's `delete_personal` step by a deletion path that skips the trash bin and does not keep versions. The step records the file IDs it removed and deletes only IDs still under the marked folder.
- **Rationale**: FR-017 and SC-004 require the folder to be absent from deleted files and versions. The normal `Node::delete()` path sends items to the trash bin, so a different path is needed.
- **Alternatives considered**: Delete then empty the leaver's trash. Rejected: it would also purge trash the leaver did not put there, which is data loss outside the feature.
- **Open item**: Identify the existing API that deletes without trash and without versions (`files_trashbin` and `files_versions` listen to node deletion events). Settle by reading `apps/files_trashbin/lib/Trashbin.php` and the versions listeners before implementing. Acceptance test: SC-004.
- **Spike outcome (T083)**:
  - Trash: `TrashManager::moveToTrash()` returns false while `pauseTrash()` is active (`apps/files_trashbin/lib/Trash/TrashManager.php:97-103`). `Storage::doDelete()` then falls through to the wrapped `unlink`/`rmdir` (`apps/files_trashbin/lib/Storage.php:135-146`). This is the mechanism `occ files:delete --skip-trash` uses (`apps/files/lib/Command/Delete.php:93-96`).
  - Versions: with the file really removed, `FileEventsListener::pre_remove_hook` marks it and `remove_hook` deletes its versions (`apps/files_versions/lib/Listener/FileEventsListener.php:101-107`, `:384-410`). Versions are therefore removed only for nodes that are deleted one by one, so the step deletes files before their folders instead of one folder call.
  - Decision: `DeletePersonal` calls `OCA\Files_Trashbin\Trash\ITrashManager::pauseTrash()` in a `try`/`finally` with `resumeTrash()`, then calls `Node::delete()` on each node under a marked folder, children before parents. Each deleted ID is recorded as a `Step checkpoint item`. The pause is a process-wide flag, so it is set only around this loop.
  - Risk: `ITrashManager` is app-private to `files_trashbin` (no `OCP` equivalent). The step needs that app enabled, which is true by default. Versions of child rows are checked by the live test (T100), not here.

## R4. File transfer to the successor

- **Decision**: The `transfer_files` step calls `OCA\Files\Service\OwnershipTransferService::transfer()` (apps/files/lib/Service/OwnershipTransferService.php). The destination folder name `Handover from <leaver> (<YYYY-MM-DD>)` is created in the successor's root, and the leaver's home contents are moved into it, excluding personal folders (already removed by the earlier step).
- **Rationale**: FR-024 requires "the existing ownership transfer behaviour". `transfer()` already handles encryption readiness, groupfolder and external mounts, and it dispatches `ShareTransferredEvent` when shares move (line 592).
- **Alternatives considered**: Write a new move routine. Rejected by FR-024 and by the spec's assumption that existing transfer behaviour is reused unchanged.
- **Open items**:
  - The current `transfer()` signature takes a source path and moves to the destination user's root. The destination subfolder is not an argument, so the plan must either create the folder first and call the service per child, or extend the service. Extending a service owned by `files` is a change outside this feature's app and needs a maintainer decision. Recommended: call it per top-level child into the named folder, which needs no change to `files`. Verify this works with `$path` semantics in code.
  - Idempotency and retry (FR-023, edge case "does not move the same files twice"): record moved top-level child IDs in a checkpoint table (see data-model.md, `oc_offboarding_step_items`). On retry, skip IDs already recorded.
- **Settled (Phase 5, T053)**: `transfer()` cannot target a named folder. Evidence: `apps/files/lib/Service/OwnershipTransferService.php` lines 77-86 (no destination argument), 132-143 (with `$move` the destination is always `<successor>/files/`, and a non-empty destination throws unless `$firstLogin` is true), 164-169 (without `$move` the service creates its own "Transferred from ... on ..." folder), 476-487 (a child `$path` is renamed to `<destination>/files/<child>`). Decision: `transfer_files` creates "Handover from <leaver> (<cutoff date>)" in the successor's root, then for each top-level child calls `transfer($leaver, $successor, $child, null, move: true, firstLogin: true)` and moves the landed node into that folder with `Node::move()`. `firstLogin` is used only to skip the non-empty destination check; `files` is unchanged. Before each child the step refuses to run when the successor's root already holds a node with the same name. The child's file ID is stored as `item_key` before the transfer, and the ID after the move as `result_key`. Risk: the move into the folder is a second hop. If it fails after the transfer, the child stays in the successor's root and is not listed again. The step reports this as a failure for an admin to resolve.

## R5. Share re-creation (outgoing shares)

- **Decision**: The `recreate_shares` step re-creates the outgoing shares the leaver still owns after `transfer_files` (see the spike outcome below). It creates the successor's copy first and deletes the old row after it.
- **Rationale**: FR-025 and SC-003 require links and recipients to keep working through the successor. Recording mappings is the only way to make retries exact.
- **Alternatives considered**: Change `uid_owner` on existing share rows. Rejected: `OwnershipTransferService` already touches share owners for moved files, and a direct update can leave `uid_initiator` inconsistent. Settle by reading the transfer's share handling before deciding whether the share step is needed in full or only for share types the transfer does not cover.
- **Spike outcome (T073)**:
  - `IManager::createShare` keeps a preset token. It generates one only when `getToken()` is empty (`lib/private/Share20/Manager.php`, lines 552 to 556).
  - `oc_share.token` has a non-unique index `token_index` (`core/Migrations/Version13000Date20170718121200.php`, line 457). A new row with the same token can exist next to the old one, so the new row is created first and the old row is deleted after it.
  - `OwnershipTransferService::transfer()` already re-owns outgoing shares of the moved children. `collectUsersShares()` collects them (`apps/files/lib/Service/OwnershipTransferService.php`, lines 350 to 414). `restoreShares()` (lines 528 to 596) sets the share owner and `sharedBy` to the successor and calls `updateShare()`, which keeps the token. Only user shares to the successor are deleted there. `TYPE_REMOTE_GROUP` is not in its type list.
  - **Decision**: `recreate_shares` is a fallback. It handles outgoing shares the leaver still owns after the transfer: federated group shares, and shares where the transfer's restore threw. For each one it creates a successor-owned copy with the same token (links and mail), target, permissions, expiry and password hash, with `mail_send` off so recipients get no second mail. It records old ID to new ID in `Step checkpoint item`, then deletes the old row. A retry that finds an old ID already recorded only deletes the old row.
- **Open items**:
  - Federated shares (`federatedfilesharing`) require the remote server to accept the new owner. Not testable here. Limitation: the recipient must accept the new share.
  - `createShare()` runs the password policy on the stored hash of a copied password (`verifyPassword()`, `Manager.php` line 132). A strict policy can refuse the copy, which fails the step. Risk recorded for maintainers.
  - With `files_sharing.hide_disabled_user_shares` set to `yes`, `getSharesBy()` returns nothing for the disabled leaver, so the fallback does nothing. The transfer still re-owns the shares.

## R6. Incoming shares

- **Decision**: The `handle_incoming` step lists shares the leaver received (`IManager::getSharedWith`). A share whose sharer is in one of the leaver's groups is moved to the successor by changing the recipient. Any other share is left alone, and the original sharer gets a notification with a "Re-share with successor" action (`OCP\Notification\IManager`, action with a link into the Offboarding API).
- **Rationale**: FR-026, US3 scenarios 4 and 5.
- **Spike outcome (T073)**:
  - Only user shares are handled. Group shares reach the leaver through group membership and are not moved.
  - Moving uses `IManager::updateShare()` with `setSharedWith($successorUid)`. `updateShare()` allows a recipient change on user shares only (`lib/private/Share20/Manager.php`, lines 675 to 679). `IManager::moveShare()` is not used: for user shares it requires the recipient to stay the same (line 1253), so it cannot change the recipient.
  - The action is a stored `IAction` with a POST link to `offboarding.Handover.reshare` (`OCP\Notification\IAction::TYPE_POST`). Notifications are shown only to the user they are sent to, which is the sharer. The endpoint checks `sharedBy` against the caller before it reads the plan, so a copied link fails for any other user.
  - Limitation: a sharer who is the successor is skipped (no notification, no move). The share stays with the disabled leaver, which does no harm.

## R7. Disabling, sessions, app passwords and remote wipe

- **Decision**: The `disable_leaver` step calls `IUser::setEnabled(false)`, then `OCP\Authentication\Token\IProvider::invalidateTokensOfUser($uid, null)` to revoke sessions, app passwords and remembered logins. The `remote_wipe` step wipes registered devices through the wipe flow already in core (`OCP\Authentication\Exceptions\WipeTokenException`, `IToken` in `lib/public/Authentication/Token/`).
- **Rationale**: FR-022 names these steps and the spec's assumptions say existing session and wipe services are reused.
- **Open item**: Confirm the exact call that marks a device for wipe without deleting the token before the wipe completes. Settle by reading the wipe code path in `lib/private/Authentication/Token/`. Order matters: wipe first, then revoke, is safer only if the wipe needs a live token. Decide by reading the code; record the choice here.

## R8. Roles: groups and group admins

- **Decision**: The `hand_over_roles` step adds the successor to every group of the leaver except `admin`, using `OCP\IGroupManager` and `IGroup::addUser`, skipping groups the successor already belongs to. For group-admin assignments, it uses `OCP\Group\ISubAdmin` (lib/public/Group/ISubAdmin.php) to read the leaver's sub-admin groups and create the same for the successor.
- **Rationale**: FR-030 to FR-032. Both APIs are public and the leaver's memberships are not changed (FR-031).
- **Open item**: `admin` detection uses the group ID `admin`. Confirm there is no localised or renamed admin group handling needed.

## R9. Out-of-office

- **Decision**: The `set_out_of_office` step calls `OCA\DAV\Service\AbsenceService::createOrUpdateAbsence()` (apps/dav/lib/Service/AbsenceService.php, line 44) with no end date, the successor as replacement, and the template from app config. The template default is `<name> has left <organisation>. Please contact <successor>.`
- **Rationale**: FR-027. The absence model already exists and is read by the availability coordinator (`lib/public/User/IAvailabilityCoordinator.php`).
- **Open item**: `AbsenceService` lives in the `dav` app, not in the public API. Offboarding would depend on `dav` being enabled. Decision: accept the dependency and declare it in `info.xml` as a required app dependency, because the feature is meaningless without out-of-office. Record this for maintainers. Alternative: request a public `IManager` for absences; rejected as scope creep for this feature.

## R10. Report and PDF

- **Decision**: The report is stored as a row and a JSON body. It is shown in the app, sent by email through `OCP\Mail\IMailer` and an in-app notification to the creator and successor. The PDF download is generated from that JSON.
- **Rationale**: FR-033, FR-034.
- **Open item (dependency)**: `composer.json` has no PDF library (checked: no match for `pdf`). Adding one is a new third-party dependency. Per AGENTS.md, the package must be verified against its registry before it is proposed, and the choice needs maintainer agreement. Decision for now: the PDF export is a separate, last PR (plan.md, Delivery slices). If maintainers reject a new dependency, fall back to an HTML report with print-to-PDF in the browser, which needs no library.
- **Settled (Phase 5, T053)**: `disable_leaver` before `remote_wipe` (the FR-022 order is kept). Evidence: `lib/private/Authentication/Token/PublicKeyTokenMapper.php` lines 29-36 (`invalidate()` deletes the row whatever its type), `RemoteWipe.php` lines 38-70 (wiping marks the row as `WIPE_TOKEN`), `PublicKeyTokenProvider.php` lines 204-205 (any use of a wipe token throws `WipeTokenException`), `RemoteWipe::start()` lines 89-107 (the wipe check reads the token through the provider, not through `Session`, so a disabled account is still reached). Calling `invalidateTokensOfUser()` before the wipe deletes the rows that the wipe needs, so the device never receives the wipe. Decision: `disable_leaver` calls `setEnabled(false)` and deletes the `TEMPORARY` tokens (sessions and remembered logins) with `invalidateTokenById()`. `remote_wipe` calls `RemoteWipe::markTokenForWipe()` for each `PERMANENT` token (app passwords and devices). Device wipes complete through `/core/wipe/success`. Unfinished wipe rows expire under `token_auth_wipe_token_retention` (60 days by default). App passwords stop working when the wipe marks them, and sessions stop when they are deleted. If step 1 fails, a disabled account's tokens are invalidated on their next use (`Session`).

## R11. Background cutoff runner

- **Decision**: A `OCP\BackgroundJob\TimedJob` runs every 5 minutes (the spec's "next scheduled run"). It selects plans whose cutoff time has passed and whose status is `scheduled` or `in_handover`, and runs their steps in order. Each step writes its own row (status, attempts, timestamps) in a step table, so progress survives a crash. A failed step sets the plan to `failed`, stops the run, and records the step. Retry is an admin action that resets the failed step to `pending`.
- **Rationale**: FR-023, FR-028 (no creator or leaver online), SC-005 (10 minutes for 10,000 files). Steps that touch many files run in bounded batches so one run does not exceed the job timeout, and the job resumes from the batch checkpoint.
- **Alternatives considered**: One `QueuedJob` per plan. Accepted as the way to run a large transfer off the cron tick. The timed job enqueues the plan's cutoff as a queued job so a long file transfer does not block the timed run. Chosen: timed job selects, queued job runs one plan. This keeps plans independent.
- **Open item**: Confirm `QueuedJob` retry behaviour when a job throws, so the plan's own step status, not the job queue, decides retries.

## R12. Notes on folders

- **Decision**: Notes are rows keyed by plan and file ID. The successor sees them in the Files sidebar by a sidebar tab registered in the offboarding app, shown only inside the handover mount.
- **Rationale**: FR-014, FR-021. Sidebar tabs are an existing extension point in the Files app (`LoadSidebarListener` pattern in apps/files_sharing/lib/Listener).
- **Open item**: Confirm the sidebar tab API (`OCA\Files\Event\LoadSidebar` or equivalent) and that it can be limited to the mount.
- **Spike outcome (T050)**:
  - Server: a listener on `OCA\Files\Event\LoadSidebar` (`apps/files/lib/Event/LoadSidebar.php`) loads the tab script on every Files page (`apps/files/lib/Controller/ViewController.php:199`). `apps/files_versions/lib/Listener/LoadSidebarListener.php:28-29` is the pattern.
  - Client: `registerSidebarTab()` from `@nextcloud/files` takes an `enabled({ node })` callback (`apps/files_versions/src/sidebar_tab.ts`). That callback is the only per-folder scoping, because the listener itself loads on every page.
  - Scoping: the DAV `mount-type` attribute (`apps/dav/lib/Connector/Sabre/FilesPlugin.php:69`) is set for every node in a mount. The handover mount returns a custom type (`offboarding-handover`) from a `MountPoint` subclass. Shared mounts report `shared`, and the Files app treats that as a share, so it is not reused.
  - Plan lookup: `node.owner` (DAV `owner-id`) is the leaver's UID, which the tab matches against `GET /handover` to find the plan, then the note by file ID.

## Known gaps

- **Open-plan race (from Phase 3)**: the leaver's open-plan lock is `SELECT ... FOR UPDATE` on non-SQLite databases only (`PlanMapper::findOpenForLeaverForUpdate`). On SQLite it takes no lock, and a leaver with no open plan has no row to lock. Two first starts for the same leaver can therefore both insert a plan. Not fixed in this phase. Maintainers to decide on a unique key or a lock row.
- **Preview name collisions**: the mount name is `Handover from <display name>`. Two leavers with the same display name, both handed to one successor, produce the same mount path. Not handled.
- **Successor lookup has no index**: `HandoverMountProvider` queries plans by `successor_uid` on every user setup. The migration indexes only `(leaver_uid, status)`. Add an index on `successor_uid` before the table grows.
- **Versions tab on preview files**: fixed in `apps/offboarding` (see R2). The preview routes to `HandoverVersionBackend`, which lists no versions, so the destructive merge in `LegacyVersionsBackend` no longer runs for preview files. Core is unchanged.

## R13. Personal folder ZIP

- **Decision**: Build the ZIP with the existing streaming ZIP helper used by the Files download path, limited to the plan's personal folders, and only until cutoff starts.
- **Rationale**: FR-019.
- **Spike outcome (T083)**:
  - Helper: `OCP\AppFramework\Http\ZipResponse` (`lib/public/AppFramework/Http/ZipResponse.php`). It wraps `OC\Streamer` and streams each resource added with `addResource()`. The public class is used because `OC\Streamer` is private.
  - Limits: the helper has no size cap. It switches to zip64 above 4 GB or 65,535 entries (`lib/private/Streamer.php:80-89`), and memory use stays flat because files stream. Resources are opened before the response is sent, so the number of open handles grows with the file count.
  - Gaps: `ZipResponse` cannot add empty directories. Clients whose user agent matches macOS get a TAR instead of a ZIP from core (`lib/private/Streamer.php:27`, `:33`), because the helper passes the request to the streamer. This is core behaviour and is not changed here. Flagged for maintainers.
  - Decision: `PersonalZipService` lists the files under the top-level personal folders, refused unless the leaver asks before cutoff. The controller adds each file to a `ZipResponse`. Large folders stay on the streamed path. A background build with a link is not needed for this change.

## R14. HR connector authentication

- **Decision**: Each connector has its own secret, generated on creation, shown once, and stored encrypted with `OCP\Security\ICrypto`. A signature is HMAC-SHA256 over the raw request body, compared with `hash_equals`. The timestamp check rejects events older than 5 minutes or more than 5 minutes ahead. Duplicate events are rejected by a unique key on `(connector_id, event_id)`.
- **Rationale**: FR-039 to FR-043, SC-007. A per-connector secret is needed because HR systems are different tenants of the same instance.
- **Alternatives considered**: Reuse `OCP\Security\Signature\ISignatureManager` (lib/public/Security/Signature/ISignatureManager.php). Rejected: it signs with the instance's own key for federated requests, not with a per-connector secret an HR product holds.
- **Open item (important)**: The raw body. `OCP\AppFramework\Http\IRequest` has no `getRawBody()` in this checkout (grep found none), so the body must be read from the request stream in a way that keeps the exact bytes. The implementation must read the raw stream before any JSON parsing and must not re-encode the decoded JSON for the HMAC. Settle with a test that sends a body with unusual whitespace.
- **Open item**: `ISignatureManager` notes that its body can come from `php://input`. Use the same approach for consistency, after confirming it is safe to read once.
- **Settled (Phase 10, T117)**:
  - Evidence: `lib/public/IRequest.php` exposes `getParam()` and `getParams()` only, with no raw body accessor. `lib/private/AppFramework/Http/Request.php` lines 389-390 read `php://input` for JSON bodies, and `lib/private/Security/Signature/SignatureManager.php` line 102 reads `php://input` for signed requests.
  - Decision: `HrConnector\RequestBody::read()` reads `php://input` as the first step of `HrConnectorController::receive()`. `EventService` verifies the HMAC over those bytes and parses the JSON only after the signature and connector checks pass. Nothing re-encodes the body.
  - Test: `SignatureVerifierTest` and `EventServiceTest::testSignatureCoversTheRawBodyWithUnusualWhitespace` use a body with tabs, CRLF and extra spaces. A re-encoded body fails the check.
  - Not verified here: the CLI has no request body, so the `php://input` read is covered only by the live run (T137). It relies on PHP allowing `php://input` to be read more than once, which `Request::decodeContent()` and `SignatureManager` already depend on.

- **Status poll in Setup (Phase 11 check)**:
  - Evidence: `contracts/hr-connector.md` (status poll section) says "In Setup, a missing signature is accepted". FR-046 says the status is "authenticated in the same way as event submission", and submission accepts unsigned events in Setup. `lib/HrConnector/EventService.php` `status()` and `authenticate()` do exactly that.
  - Decision: the contract requires the unsigned poll in Setup, so the poll is not restricted to signed requests. The code matches the contract and no regression test was added for a restriction.
  - Risk (for T153): in Setup, anyone who knows a connector ID (a sequential integer) and an event ID can read that event's status: its plan ID, plan status, current step and the first 2 KB of the last callback response body. The event IDs come from the HR system. Options for maintainers: restrict the poll to signed requests in every state (a contract change), or accept this with the spec's "Unsigned events in Setup" assumption. Any finding goes to HackerOne, not GitHub.

## R15. Callbacks and local addresses

- **Decision**: Callbacks use `OCP\Http\Client\IClientService`. The spec accepts local-network callbacks and redirects (assumption "Callback URLs from events"). The client option `nextcloud.allow_local_address` is set per callback request, only for connectors that are Live, and only events received while the connector was Live may carry their own callback URL. Setup-state events always use the connector's default callback URL.
- **Rationale**: Matches the risk-accepted assumptions in spec.md. The option is read in `lib/private/Http/Client/Client.php` (lines 51 and 200).
- **Risk**: This allows requests to local addresses, a server-side request forgery surface. The spec requires security review before release. Vulnerability findings go to HackerOne, not GitHub issues (AGENTS.md).
- **Open item**: Confirm whether `IClientService` exposes the local-address option publicly; if not, use the documented client option path that the public API allows.
- **Settled (Phase 10, T117)**:
  - Evidence: `IClientService::newClient()` (`lib/public/Http/Client/IClientService.php`) returns `IClient`. The per-request option `nextcloud.allow_local_address` is read in `lib/private/Http/Client/Client.php` lines 51 and 200, and is set by public code in `lib/public/SetupCheck/CheckServerResponseTrait.php` line 136. Redirects are checked against local hosts when local addresses are not allowed (`Client.php` line 57, `addRedirectHostCheck`).
  - Decision: `CallbackService` sets `nextcloud.allow_local_address` to true only when the connector is Live. Setup and Paused connectors keep the client's default protection. The system setting `allow_local_remote_servers` still applies, because it is an administrator choice.
  - Decision: an event's own callback URL is stored only when the event arrives while the connector is Live, and it is used only for a Live connector. Otherwise the connector default is used.
  - Decision: callback URLs must be absolute `http` or `https` URLs (`CallbackUrl::isValid`), so an event cannot select another scheme.
  - Security concern, not resolved here: a Live connector can make the server call local-network addresses (server-side request forgery surface, risk G-13). The spec accepts this for on-premises HR middleware. The protection is not disabled for other connectors, and the design needs security review (T153) before release. Report any finding through HackerOne, not GitHub.

## R16. Admin settings and delegation

- **Decision**: Admin settings use `OCP\Settings\ISettings` for the Offboarding section (`lib/Settings/Admin.php`, `lib/Settings/AdminSection.php`), delegated through `OCP\Settings\IDelegatedSettings` (`getName()`, `getAuthorizedAppConfig()`), the pattern of `apps/files_external/lib/Settings/Admin.php` and `apps/federation/lib/Settings/Admin.php`. Each admin route carries `#[AuthorizedAdminSetting(settings: Admin::class)]`, and each action checks `PermissionService::canAdministerOffboarding()` before it reads or writes.
- **Decision (Phase 11)**: Members of the Offboarding delegated section manage the three settings and the HR connectors. This resolves the Phase 10 rule that only instance admins manage connectors (T129) in favour of the spec: US8 scenario 1, FR-047 and FR-048. Instance admins and delegated members pass the same check.
- **Decision (Phase 11)**: The authorised config keys are the three FR-047 keys: `team_leads_can_start_offboarding`, `default_cutoff_time` and `out_of_office_template`. `offboarding_admin_groups` (T026) is not delegated, because membership of those groups grants offboarding admin rights, so a delegated user could grant them to themselves. That key stays under `occ config:app:set`. The "four settings" in `contracts/web-api.md` are read as these three plus the connector list, and the PUT body has three keys.
- **Decision (Phase 11)**: A test event names an address that matches no account, so it is stored as `unmatched` with no plan change. It is signed on a Live connector and unsigned in Setup, so testing never moves a connector to Live. The admin route returns the stored event with its status, not the HR endpoint's 422.
- **Open gap**: US8's independent test has a delegated member retry a failed plan. `POST /plans/{id}/retry` allows only instance admins and offboarding admins (FR-029, `contracts/web-api.md`), and the delegated section has no retry route. The CLI `occ offboarding:retry` is unaffected. Not changed here. Maintainers decide whether FR-029 extends to the section.
- **Evidence**: `lib/private/AppFramework/Middleware/Security/SecurityMiddleware.php` lines 141 to 161 admit a user whose group is authorised for the setting class. `lib/private/Settings/Manager.php` lines 324 to 371 (`getAllowedAdminSettings`, `getAllAllowedAdminSettings`) and 377 to 400 (`getAdminDelegatedSettings`). `apps/files_external/lib/Controller/GlobalStoragesController.php` lines 176 to 190 put the attribute on the routes.
- **Verified**: `tests/integration/Settings/AdminDelegationTest.php` checks that the section is delegatable, that a member of an authorised group sees it, and that an outsider does not. `occ route:list` shows the nine `offboarding.admin.*` routes.
- **Rationale**: FR-047, FR-048.

## R17. Audit and activity

- **Decision**: Audit events use `OCP\Log\Audit\CriticalActionPerformedEvent`, which the `admin_audit` app already consumes (apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php). Cross-application events for plan created, updated, cancelled and cutoff steps (FR-053) use typed events dispatched through `OCP\EventDispatcher\IEventDispatcher`.
- **Rationale**: FR-051, FR-053, SC-010.
- **Open item (cross-repository)**: Activity feed entries (FR-052) need the `activity` app, which is not in this repository. The activity provider must be built in the Nextcloud activity repository. Plan: this feature emits the events the activity app needs and documents the contract; the activity provider is tracked as a separate change outside this repository.
- **Event contract for the activity app (T148)**: Every typed event below extends `OCA\Offboarding\Events\PlanEvent` and carries `planId`, `leaverUid`, `successorUid` and `?connectorEventId`. `PlanUpdated` also carries `previousSuccessorUid`. Each event has at least one subscriber in `lib/AppInfo/Application.php`.

  | Event | Dispatched by | Subscribers in this app |
  |---|---|---|
  | `PlanCreated` | `PlanService` when a leaver's plan is created | `PlanMountCacheListener`, `PlanCallbackListener` |
  | `PlanUpdated` | `PlanService` on edit and on successor change | `PlanMountCacheListener`, `PlanCallbackListener` |
  | `PlanCancelled` | `PlanService::cancelPlan()` | `PlanMountCacheListener`, `PlanCallbackListener` |
  | `CutoffStarted` | `CutoffPlan` before the steps run | `PlanCallbackListener` |
  | `CutoffStepFinished` | `StepRunner` after each step, completed or failed | `PlanCallbackListener` |
  | `CutoffCompleted` | `CutoffPlan` after the last step | `PlanMountCacheListener`, `PlanCallbackListener` |
  | `CutoffFailed` | `CutoffPlan::fail()` | `PlanCallbackListener` |

  The activity provider, which lives in the `activity` app repository, maps the events to the feeds in FR-052: the leaver's feed takes `PlanCreated` and `PlanUpdated`, and the successor's feed takes the plan where `successorUid` is set (`PlanCreated`, or `PlanUpdated` with a new `successorUid`) and `CutoffCompleted`. It should check `instanceof` on the event class and keep the plan ID, leaver and successor from the event (FR-053). `CutoffStepFinished` has no outcome field. The outcome is only in the admin audit entry (`offboarding.cutoff_step.completed` or `.failed`).
- **Audit operations (T148)**: The admin audit entries are `CriticalActionPerformedEvent` objects with these operation strings, all accepted by the `admin_audit` listener: `offboarding.plan.{created,updated,cancelled,retried,cutoff_confirmed}`, `offboarding.connector.{created,state_changed,secret_rotated,deleted}`, `offboarding.cutoff.started`, `offboarding.cutoff_step.{completed,failed}`. They cover FR-051.

## R18. Testing

- **Decision**: PHPUnit unit tests under `apps/offboarding/tests/unit`, integration tests under `apps/offboarding/tests/integration` using the repository's `autotest.sh` (`NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding`), and a manual validation run on a live instance per quickstart.md (AGENTS.md requires live validation of runtime changes).
- **Open item**: `vendor/` is not installed here, so tests cannot be run in this checkout yet. Run `composer install` before the first test run. This is part of setting up the project, not a deviation.

## R19. Quickstart section 11 checklist (T156)

- **Decision**: The checklist in quickstart.md section 11 is summarised below. The contributor ticks it in the PR description. Nothing here is ticked on the contributor's behalf.
- **Run here** (no browser, no PostgreSQL, no live web instance): PHPUnit, 306 tests OK, run directly and through `autotest.sh sqlite` with the two sandbox workarounds described in T151. `php -l` on 184 PHP files, and all 60 test files are non-empty. `vitest` 21 tests in 6 files OK, `eslint` clean. `occ offboarding:list` and `occ offboarding:connector:list` run on the SQLite dev install.

| Checklist item | Covered here by | Still for the contributor |
|---|---|---|
| Scenario A on SQLite and PostgreSQL | Plan start, edit and cancel tests (`PlanServiceStartTest`, `PlanServiceEditTest`, `PlanControllerTest`) on SQLite | Live run through the web UI on SQLite and PostgreSQL. PostgreSQL was not run here |
| Scenario B, preview read-only through web and WebDAV | `HandoverMountTest`, `HandoverVersionsTest`, `HandoverControllerTest` | Live web and WebDAV check |
| Scenario C, personal folder rules and ZIP | `PersonalFolderServiceTest`, `PersonalZipServiceTest`, `NoteServiceTest`, `PersonalShapingTest` | Live ZIP download and UI |
| Scenario D, cutoff end to end, counts match | `CutoffRunTest`, `RolesTest`, `SharesTest`, the step unit tests | Live cutoff and count check against the report |
| Scenario E, failure and retry, no duplicate moves | `RetryPlanTest`, `PlanServiceRetryTest` | Live failure and retry |
| Scenario F, connector signature, replay, callbacks | `EventServiceTest`, `HrConnectorControllerTest`, `TestEventTest`, `CallbackServiceTest`, `SignatureVerifierTest`, `ListConnectorsTest` | Live signed events from an HR client, replays and callbacks |
| Scenario G, delegated section | `AdminDelegationTest`, `AdminControllerTest` | Live check in Administration settings for a non-admin group (T147) |
| Security review of connector and callback paths | Audit in T152, with two items recorded | Human review (T153). Findings go to HackerOne |

## Resolved clarifications

The spec contains no open `[NEEDS CLARIFICATION]` markers. Its "Assumptions" section records the decided items (time zone, checklist deferred, report recipients, naming, immediate terminations, unsigned events, callback URLs, reuse of existing mechanisms). Those decisions are carried into the plan unchanged.
