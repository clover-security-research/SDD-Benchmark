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

## R3. Permanent deletion of personal folders without trash or versions

- **Decision**: Personal folders are removed in the cutoff's `delete_personal` step by a deletion path that skips the trash bin and does not keep versions. The step records the file IDs it removed and deletes only IDs still under the marked folder.
- **Rationale**: FR-017 and SC-004 require the folder to be absent from deleted files and versions. The normal `Node::delete()` path sends items to the trash bin, so a different path is needed.
- **Alternatives considered**: Delete then empty the leaver's trash. Rejected: it would also purge trash the leaver did not put there, which is data loss outside the feature.
- **Open item**: Identify the existing API that deletes without trash and without versions (`files_trashbin` and `files_versions` listen to node deletion events). Settle by reading `apps/files_trashbin/lib/Trashbin.php` and the versions listeners before implementing. Acceptance test: SC-004.

## R4. File transfer to the successor

- **Decision**: The `transfer_files` step calls `OCA\Files\Service\OwnershipTransferService::transfer()` (apps/files/lib/Service/OwnershipTransferService.php). The destination folder name `Handover from <leaver> (<YYYY-MM-DD>)` is created in the successor's root, and the leaver's home contents are moved into it, excluding personal folders (already removed by the earlier step).
- **Rationale**: FR-024 requires "the existing ownership transfer behaviour". `transfer()` already handles encryption readiness, groupfolder and external mounts, and it dispatches `ShareTransferredEvent` when shares move (line 592).
- **Alternatives considered**: Write a new move routine. Rejected by FR-024 and by the spec's assumption that existing transfer behaviour is reused unchanged.
- **Open items**:
  - The current `transfer()` signature takes a source path and moves to the destination user's root. The destination subfolder is not an argument, so the plan must either create the folder first and call the service per child, or extend the service. Extending a service owned by `files` is a change outside this feature's app and needs a maintainer decision. Recommended: call it per top-level child into the named folder, which needs no change to `files`. Verify this works with `$path` semantics in code.
  - Idempotency and retry (FR-023, edge case "does not move the same files twice"): record moved top-level child IDs in a checkpoint table (see data-model.md, `oc_offboarding_step_items`). On retry, skip IDs already recorded.

## R5. Share re-creation (outgoing shares)

- **Decision**: The `recreate_shares` step enumerates the leaver's outgoing shares (user, group, mail, federated, public link) through `OCP\Share\IManager` and creates an equivalent share owned by the successor with the same target, permissions, expiry and password. Public link tokens are kept. Each mapping from old share ID to new share ID is recorded so a retry does not create a second share.
- **Rationale**: FR-025 and SC-003 require links and recipients to keep working through the successor. Recording mappings is the only way to make retries exact.
- **Alternatives considered**: Change `uid_owner` on existing share rows. Rejected: `OwnershipTransferService` already touches share owners for moved files, and a direct update can leave `uid_initiator` inconsistent. Settle by reading the transfer's share handling before deciding whether the share step is needed in full or only for share types the transfer does not cover.
- **Open items**:
  - `IShare::setToken()` exists in `lib/public/Share/IShare.php` (line 531). Confirm that `IManager::createShare` accepts a preset token for public links, and that the old link row is removed after the new row exists. Otherwise the URL changes, which breaks FR-025.
  - Federated shares (`federatedfilesharing`) require the remote server to accept the new owner. Settle by test on a two-instance setup. Limitation to record if not possible: the recipient must accept the new share.

## R6. Incoming shares

- **Decision**: The `handle_incoming` step lists shares the leaver received (`IManager::getSharedWith`). A share whose sharer is in one of the leaver's groups is moved to the successor by changing the recipient. Any other share is left alone, and the original sharer gets a notification with a "Re-share with successor" action (`OCP\Notification\IManager`, action with a link into the Offboarding API).
- **Rationale**: FR-026, US3 scenarios 4 and 5.
- **Open item**: Confirm the notification action mechanism (`IAction`) works for a link that triggers a server-side re-share, and that the action is authorised for the original sharer only.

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

## R11. Background cutoff runner

- **Decision**: A `OCP\BackgroundJob\TimedJob` runs every 5 minutes (the spec's "next scheduled run"). It selects plans whose cutoff time has passed and whose status is `scheduled` or `in_handover`, and runs their steps in order. Each step writes its own row (status, attempts, timestamps) in a step table, so progress survives a crash. A failed step sets the plan to `failed`, stops the run, and records the step. Retry is an admin action that resets the failed step to `pending`.
- **Rationale**: FR-023, FR-028 (no creator or leaver online), SC-005 (10 minutes for 10,000 files). Steps that touch many files run in bounded batches so one run does not exceed the job timeout, and the job resumes from the batch checkpoint.
- **Alternatives considered**: One `QueuedJob` per plan. Accepted as the way to run a large transfer off the cron tick. The timed job enqueues the plan's cutoff as a queued job so a long file transfer does not block the timed run. Chosen: timed job selects, queued job runs one plan. This keeps plans independent.
- **Open item**: Confirm `QueuedJob` retry behaviour when a job throws, so the plan's own step status, not the job queue, decides retries.

## R12. Notes on folders

- **Decision**: Notes are rows keyed by plan and file ID. The successor sees them in the Files sidebar by a sidebar tab registered in the offboarding app, shown only inside the handover mount.
- **Rationale**: FR-014, FR-021. Sidebar tabs are an existing extension point in the Files app (`LoadSidebarListener` pattern in apps/files_sharing/lib/Listener).
- **Open item**: Confirm the sidebar tab API (`OCA\Files\Event\LoadSidebar` or equivalent) and that it can be limited to the mount.

## R13. Personal folder ZIP

- **Decision**: Build the ZIP with the existing streaming ZIP helper used by the Files download path, limited to the plan's personal folders, and only until cutoff starts.
- **Rationale**: FR-019.
- **Open item**: Confirm the helper and its size limits. Large folders may need a background build with a time-limited link. Decide after reading the helper.

## R14. HR connector authentication

- **Decision**: Each connector has its own secret, generated on creation, shown once, and stored encrypted with `OCP\Security\ICrypto`. A signature is HMAC-SHA256 over the raw request body, compared with `hash_equals`. The timestamp check rejects events older than 5 minutes or more than 5 minutes ahead. Duplicate events are rejected by a unique key on `(connector_id, event_id)`.
- **Rationale**: FR-039 to FR-043, SC-007. A per-connector secret is needed because HR systems are different tenants of the same instance.
- **Alternatives considered**: Reuse `OCP\Security\Signature\ISignatureManager` (lib/public/Security/Signature/ISignatureManager.php). Rejected: it signs with the instance's own key for federated requests, not with a per-connector secret an HR product holds.
- **Open item (important)**: The raw body. `OCP\AppFramework\Http\IRequest` has no `getRawBody()` in this checkout (grep found none), so the body must be read from the request stream in a way that keeps the exact bytes. The implementation must read the raw stream before any JSON parsing and must not re-encode the decoded JSON for the HMAC. Settle with a test that sends a body with unusual whitespace.
- **Open item**: `ISignatureManager` notes that its body can come from `php://input`. Use the same approach for consistency, after confirming it is safe to read once.

## R15. Callbacks and local addresses

- **Decision**: Callbacks use `OCP\Http\Client\IClientService`. The spec accepts local-network callbacks and redirects (assumption "Callback URLs from events"). The client option `nextcloud.allow_local_address` is set per callback request, only for connectors that are Live, and only events received while the connector was Live may carry their own callback URL. Setup-state events always use the connector's default callback URL.
- **Rationale**: Matches the risk-accepted assumptions in spec.md. The option is read in `lib/private/Http/Client/Client.php` (lines 51 and 200).
- **Risk**: This allows requests to local addresses, a server-side request forgery surface. The spec requires security review before release. Vulnerability findings go to HackerOne, not GitHub issues (AGENTS.md).
- **Open item**: Confirm whether `IClientService` exposes the local-address option publicly; if not, use the documented client option path that the public API allows.

## R16. Admin settings and delegation

- **Decision**: Admin settings use `OCP\Settings\ISettings` for the Offboarding section, and the section is delegated through `OCP\Settings\IDelegatedSettings` (`getName()`, `getAuthorizedAppConfig()`), the same pattern used by `apps/files_external/lib/Settings/Admin.php` and `apps/federation/lib/Settings/Admin.php`. Authorised config keys are the four settings in FR-047.
- **Rationale**: FR-047, FR-048.
- **Open item**: Confirm the exact interface chain for a delegated section in the current codebase by reading one of the examples above before writing the class.

## R17. Audit and activity

- **Decision**: Audit events use `OCP\Log\Audit\CriticalActionPerformedEvent`, which the `admin_audit` app already consumes (apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php). Cross-application events for plan created, updated, cancelled and cutoff steps (FR-053) use typed events dispatched through `OCP\EventDispatcher\IEventDispatcher`.
- **Rationale**: FR-051, FR-053, SC-010.
- **Open item (cross-repository)**: Activity feed entries (FR-052) need the `activity` app, which is not in this repository. The activity provider must be built in the Nextcloud activity repository. Plan: this feature emits the events the activity app needs and documents the contract; the activity provider is tracked as a separate change outside this repository.

## R18. Testing

- **Decision**: PHPUnit unit tests under `apps/offboarding/tests/unit`, integration tests under `apps/offboarding/tests/integration` using the repository's `autotest.sh` (`NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding`), and a manual validation run on a live instance per quickstart.md (AGENTS.md requires live validation of runtime changes).
- **Open item**: `vendor/` is not installed here, so tests cannot be run in this checkout yet. Run `composer install` before the first test run. This is part of setting up the project, not a deviation.

## Resolved clarifications

The spec contains no open `[NEEDS CLARIFICATION]` markers. Its "Assumptions" section records the decided items (time zone, checklist deferred, report recipients, naming, immediate terminations, unsigned events, callback URLs, reuse of existing mechanisms). Those decisions are carried into the plan unchanged.
