# Research: Offboarding and Handover

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

This document resolves the technical questions behind the plan. Each entry gives the decision, the rationale, and the alternatives considered. Items marked **Spike** must be verified on a running instance before the PR that depends on them is opened; they are listed again in the plan's risk section.

Repository facts used below were checked in this checkout (`36.0.0 dev`, commit `f8338cb584e`).

---

## R-01: Where the feature lives

- **Decision**: A new bundled app `apps/offboarding` with app id `offboarding`. The HTTP paths in FR-041 and FR-058 already use that id.
- **Rationale**: The feature touches users, groups, shares, files, notifications, settings and public endpoints. Keeping it in one app lets it be disabled as a unit, and keeps each PR reviewable. Existing cross-cutting features such as `files_trashbin` and `files_sharing` follow the same pattern.
- **Alternatives considered**: Placing the code in `apps/settings` or `lib/private` was rejected because it would mix a large feature into core and make the PR split harder. Splitting into several apps was rejected for now; the HR connector can live in the same app with its own namespace.
- **Process note**: AGENTS.md asks for a ticket for discussion before implementation when a change touches several subsystems and needs architectural decisions. This feature meets that bar, and adding a new bundled app needs maintainer agreement. This is a step for the contributor, not the agent.

## R-02: Scheduling the cutoff

- **Decision**: A `OCP\BackgroundJob\TimedJob` with a 300-second interval (FR-029 requires a check at least every 5 minutes). Each run selects plans in `scheduled` or `in_handover` where `cutoff_at <= now`, then claims each one with an atomic conditional update (`UPDATE ... SET status = 'executing' WHERE id = ? AND status IN ('scheduled','in_handover')`). Only the run that changes the row executes the plan.
- **Rationale**: Atomic claiming makes overlapping cron runs safe without a separate lock. Plans whose last working day is today or earlier get `cutoff_at = now` at save time (FR-005). The job runs them on the next tick, not inline in the request, so a slow cutoff cannot block an HTTP response and a failure is isolated.
- **Alternatives considered**: Running cutoff inside the save request was rejected: it would make the team lead's request slow and fail in ways the user cannot act on. An external scheduler was rejected because Nextcloud already provides cron-driven `TimedJob`s.

## R-03: Cutoff steps, order and idempotency

- **Decision**: One row per step in `oc_offboarding_steps` (see data-model.md). The runner executes the eight steps of FR-026 in order. A completed step is skipped on retry. Each step also checks the current state before it acts, so a step that took effect before a crash does not create a duplicate (FR-028).
- **Rationale**: FR-027 and FR-028 require resuming at the failed step and never repeating completed work. Recording the step state in a table makes the report (FR-040) a direct read.
- **Alternatives considered**: Storing only the plan's `current_step` column was rejected; it cannot tell a retried step from a completed one, and it cannot list retries for the report.

## R-04: Disabling the leaver and revoking sessions

- **Decision**: Step 1 calls `IUser::setEnabled(false)`, then `IProvider::invalidateTokensOfUser($uid, null)`. The provider's token store covers web sessions, app passwords and remember-me logins. The remote wipe request uses `RemoteWipe::markAllTokensForWipe(IUser)` from `lib/private/Authentication/Token/RemoteWipe.php`.
- **Rationale**: These capabilities exist and the spec says to reuse them (Assumptions, Dependencies).
- **Spike**: Verify the order. Wipe requests are carried by tokens. If `invalidateTokensOfUser` removes the wipe-marked tokens before the device can confirm the wipe, the wipe is never confirmed. The plan's expectation is to mark for wipe first, then revoke, and to confirm that the wipe-marked tokens survive or are handled as the spec requires. The report counts requests sent, not confirmed wipes (spec Edge Cases).

## R-05: Moving the leaver's files

- **Decision**: Step 3 calls `OCA\Files\Service\OwnershipTransferService::transfer()` with `move: true` and `includeExternalStorage: false`. Before this step, `OwnershipTransferService` gets an optional target folder name parameter, so the transferred folder can be named `Handover from <leaver> (<cutoff date>)`, with a numeric suffix when it exists (FR-032).
- **Rationale**: The service already moves the whole home storage, skips external storage by default (matching the spec's edge case), skips team folders, and checks encryption readiness. Its only hard-coded part is the folder name, `Transferred from %1$s on %2$s` (`apps/files/lib/Service/OwnershipTransferService.php`, around line 126). An optional parameter keeps existing callers unchanged.
- **Alternatives considered**: Copying files in the offboarding app was rejected: it duplicates storage, quota and encryption logic and is slower. Changing the existing `occ files:transfer-ownership` behaviour is out of scope (spec Assumptions).
- **Spike**: Confirm that `move: true` across storages keeps file IDs for the moved items, and the effect on versions. This decides how shares are mapped in R-06.

## R-06: Re-creating the leaver's shares

- **Decision**: Update shares in place with `IManager::updateShare()` so they keep their ID and token, changing the owner (`shareOwner`/`sharedBy`) and the node where the file ID changed. Create a new share only where the provider cannot change the owner. Shares to the successor are skipped and listed in the report (FR-031).
- **Rationale**: FR-030 requires public links to keep their address, permissions, password and expiry. A re-created public share would get a new token and break the link. Updating in place satisfies FR-026 step 4 ("the successor's") and SC-005.
- **Spike**: Verify that `updateShare` accepts a change of owner for user, group, email and federated providers, and for public links. If it does not for some provider, that provider needs a separate path, and the plan must say so before PR3.

## R-07: Incoming shares

- **Decision**: For each share the leaver received (`IManager::getSharedWith(leaver, ...)`), compare the sharer's groups (`IGroupManager::getUserGroupIds(sharer)`) with the leaver's groups. For an overlap, create a share from the sharer to the successor and remove the leaver's share (`deleteShare`). Otherwise leave the share in place and send the sharer a *Re-share with successor* notification (FR-033). The notification's action creates the share to the successor.
- **Rationale**: "Moved" means a new share to the successor. Creating first and deleting second keeps access continuous and is safe to repeat, because the step checks whether the successor already has the share.

## R-08: Read-only handover preview

- **Decision**: A new `IMountProvider` in the offboarding app. For each user with a plan in `scheduled` or `in_handover`, it mounts the leaver's home storage at `/Handover from <leaver name>` for the successor, wrapped by:
  1. a read-only permission mask (FR-017), so the successor cannot change, move, rename or delete;
  2. a path filter that hides folders marked Personal, including their deleted files and versions (FR-020).
  Sharing from the preview creates read-only shares (FR-018).
- **Rationale**: The preview is live (FR-016) because it reads the leaver's current filecache. There is no copy and no sync step. The wrapper pattern is the same one used by `OCP\Files\Storage\Wrapper` and `PermissionsMask` in `lib/private/Files/Storage/Wrapper/`.
- **Mount cache**: Plan save, successor change, cancellation and cutoff start must refresh the mount cache for the leaver's and successor's users, so the change is visible immediately (FR-015, FR-021 and the successor-change scenario in User Story 2).
- **Spike**: Verify that (a) read-only mounts can be shared from, (b) files_trashbin lists the leaver's deleted files through a mount that is not the owner's own, and (c) versions are listed through the same mount. If (b) or (c) cannot be served through the mount, the deleted-files and versions areas need a dedicated read path. The preview must not show Personal items in any of them.

## R-09: Deleting personal folders permanently

- **Decision**: Step 2 deletes each personal folder with no trash entry and no retained versions (FR-023). The method is chosen by a spike: either (a) an unlink on the unwrapped leaver storage that bypasses the trashbin storage wrapper, followed by removal of the folder's versions with `VersionsMapper::deleteAllVersionsForUser`, or (b) a small server-side opt-out in `files_trashbin`.
- **Rationale**: `apps/files_trashbin/lib/Storage.php` only skips the trash for requests that carry the `X-NC-Skip-Trashbin: true` header (line ~131). That header comes from the client and cannot be set by a background job. Deleting through the normal node API would put the folder in the trash, which breaks FR-023.
- **Alternatives considered**: Relying on the header from an internal HTTP call was rejected: it is slow, goes through authentication, and is an unnecessary attack surface.
- **Spike**: Required before PR4. Confirm that the chosen path removes the trash entry and versions, and that it fires the file events other apps rely on. Option (b) is the fallback and needs a maintainer decision because it touches a core-adjacent app.

## R-10: Roles, groups and out-of-office

- **Groups (FR-034, FR-036)**: For each group the leaver belongs to, except `admin`, add the successor with `IGroup::addUser`. Check `IGroup::inGroup` first (idempotent).
- **Group admin roles (FR-035, FR-037)**: For each group in `ISubAdmin::getSubAdminsGroups(leaver)`, call `ISubAdmin::createSubAdmin(successor, group)` if not already a sub-admin. The leaver's assignment stays.
- **Instance admin**: `IGroupManager::isAdmin(leaver)` is recorded in the report. The `admin` group is never handed over.
- **Out-of-office (FR-038)**: `apps/dav` owns absences in `OCA\DAV\Service\AbsenceService`. The public `IAvailabilityCoordinator` is read-only (`lib/public/User/IAvailabilityCoordinator.php` exposes `isEnabled`, `getCurrentOutOfOfficeData`, `isInEffect`), so the public API cannot create an absence.
- **Decision for out-of-office**: Call `AbsenceService` through DI, guarded by `IAppManager::isEnabledForUser('dav')`. If `dav` or the out-of-office capability is missing, record the step as `skipped` with a reason (spec Edge Cases).
- **Alternatives considered**: Adding a public OCP interface for creating absences in `lib/public` is the cleaner long-term option. It is a core API change and needs a maintainer decision. It is listed in the Complexity Tracking table in plan.md.
- **Spike**: Confirm that `AbsenceService` accepts an absence with no end date and the message template placeholders are filled in.

## R-11: Notifications, email and activity

- **Decision**: Notifications through `OCP\Notification\IManager` with one `INotifier` in the offboarding app, covering: leaver notified on save (FR-066), successor named or replaced, previous successor, the *Re-share with successor* action, the cutoff-blocked warning for the creator and instance admins (spec Edge Cases), and the handover report. Email through `OCP\Mail\IMailer` and `IEMailTemplate`, for the same events where the spec asks for email.
- **Activity**: Use the activity API for leaver and successor entries (FR-063). **Verify** in this checkout that the activity API is available to a bundled app; the `activity` app is not bundled in `apps/`.
- **Spike S-9, activity part (T015)**: Source check in this checkout (36.0.0 dev). Result: the API is available to a bundled app. `OCP\Activity\IManager` is in core, and `apps/comments` and `apps/dav` already publish through it. `publish()` in `lib/private/Activity/Manager.php` hands the event only to registered consumers. The `activity` app that stores events and renders them is not in `apps/`, so without it `publish()` succeeds and nothing is stored or shown. Live-instance check: **not run** (no running Nextcloud in this environment). PR1 publishes entries through the API in `apps/offboarding/lib/Activity/PlanActivityPublisher.php` and does not register a renderer, so the entries are only visible where the activity app is enabled. The contributor must confirm this on a live instance before PR1 opens.
- **Audit**: Plan, cutoff step, and connector changes must reach the admin audit log (FR-062). `apps/admin_audit` records events through listeners in `apps/admin_audit/lib/Listener`. The offboarding app dispatches typed events and `admin_audit` gets listeners in the same style as existing apps. The listeners go in the admin audit app or the offboarding app's own audit listener; the choice is made when PR6 is planned.

## R-12: Handover report as PDF

- **Decision**: Generate the PDF with a Composer dependency added to `apps/offboarding`, after its license and maintenance status are checked on Packagist. Candidates to check: `dompdf/dompdf` (LGPL-2.1-or-later) and `tecnickcom/tcpdf` (LGPL-3.0-or-later). Both are LGPL and compatible with AGPL-3.0-or-later as dependencies. The report content comes from a template, not hand-built PDF code.
- **Rationale**: Nothing in `lib/` or the installed Composer packages generates PDFs (checked `lib/composer/composer/installed.json`). FR-040 requires a PDF download.
- **Alternatives considered**: An HTML-only report was rejected because FR-040 requires PDF. Writing a PDF writer by hand was rejected as too risky.
- **Verification required**: Per AGENTS.md, the package name and license must be checked against the registry before it is added. No package has been added yet.

## R-13: HR connector authentication

- **Decision**: Requests are authenticated with `X-Nextcloud-HR-Signature: sha256=<hex>`, an HMAC-SHA256 over the raw request body using the connector's secret (FR-047). The timestamp comes from `X-Nextcloud-HR-Timestamp`, and requests older than 5 minutes are rejected. The comparison uses `hash_equals` (FR-048). The secret is stored encrypted with `OCP\Security\ICrypto` and decrypted only for verification. Polling (FR-058) signs an empty body with the same timestamp rule.
- **Rationale**: This is the contract HR systems implement (spec Assumptions: external contract). `hash_equals` is the standard constant-time comparison. `ICrypto::encrypt`/`decrypt` cover the secret at rest.
- **Open point for the owners**: The spec signs only the body. Including the timestamp in the signed material would prevent a captured request from being re-sent with a new timestamp. Duplicate event IDs are already ignored (FR-042), so a replay cannot change state, but the owners should decide before PR5 whether the external contract includes the timestamp.

## R-14: Unsigned events in Setup

- **Decision**: Implement FR-050 as written. Unsigned events are processed in Setup, marked `unverified` in the delivery log and the audit log, and the connector page shows a warning. Every public endpoint uses `#[AnonRateLimit]` (`lib/public/AppFramework/Http/Attribute/AnonRateLimit.php`). Setup behaviour is a single, named switch in the connector service, so the owners can restrict it without touching the verification path.
- **Rationale**: The spec records this as an owner decision (Assumptions, security trade-off). The plan should implement the agreed behaviour and make the trade-off easy to change.

## R-15: Callback delivery

- **Decision**: Callbacks use `OCP\Http\Client\IClientService` with `'nextcloud' => ['allow_local_address' => true]`, the same option pattern as `lib/public/SetupCheck/CheckServerResponseTrait.php`, and redirects followed by default (FR-057). Retries are scheduled by `next_attempt_at` on the event row. A TimedJob picks due rows; the schedule is 1, 5, 15 and 60 minutes, then hourly, stopping 24 hours after the first attempt (FR-056). The stored response excerpt is capped at 2 KB (FR-058). The payload has exactly the fields in FR-055.
- **Rationale**: Local-network targets are an explicit requirement. The callback address is untrusted HR input (spec Assumptions), so the payload is fixed and the client has short timeouts.
- **Security note for review**: Allowing local addresses makes the feature an outbound request primitive to the local network. The attack surface is limited by the fixed payload, the fixed schedule and the authenticated connector, but it needs a security review before PR5 is merged (AGENTS.md: independent verification by the contributor).

## R-16: Team lead permission

- **Decision**: A team lead is a sub-admin (`ISubAdmin`) for whom `ISubAdmin::isUserAccessible(lead, leaver)` is true, which is the same test that already governs disabling a user. Delegated user admins (`IGroupManager::isDelegatedAdmin`) can act on non-admin leavers. The check runs on the server in the policy service before any mutation (FR-008). The *Team leads can start offboarding* toggle is an app config value checked in the same policy.
- **Rationale**: The spec says "leavers they could already disable". Reusing the existing sub-admin rule keeps the answer consistent with the rest of Nextcloud.

## R-17: Frontend and wiring

- **Decision**: Vue components under `apps/offboarding/src`, built with the repository's existing JavaScript tooling (`package.json`: `lint`, `test` with Vitest). Surfaces to wire up:
  - Files (list, grid and mobile actions) for *Mark as Personal*, unmark, and the download of personal folders as ZIP (FR-011, FR-022, FR-024);
  - Files sidebar tab for notes, shown in the successor's preview (FR-019);
  - Settings: the *Offboarding* admin section, the *My offboarding* personal section (leaver's view), and the team lead's plan form with the successor picker (FR-059, FR-004);
  - WebDAV: the preview is a normal mount, so it appears without UI work (FR-015).
- **Public share pages and Smart Picker**: The preview's share action uses the standard share dialog. Plans and notes are not shown on public share pages, and no new Smart Picker or reference widget is added in this feature. This is recorded explicitly because AGENTS.md asks for a check of every context.
- **Verification required**: The Files sidebar extension point. A search found `apps/files/src/sidebar/` as the existing sidebar code; the registration API for a custom tab must be confirmed before PR4.

## R-18: Telemetry

- **Decision**: FR-065 telemetry is implemented last, in PR6, behind the instance's telemetry opt-in.
- **Verification required**: Find the existing opt-in telemetry mechanism in this checkout before PR6. If none is found, FR-065 is deferred with a note in the PR, not silently dropped.

## R-19: Testing and tooling

- **Decision**: PHPUnit unit tests in `apps/offboarding/tests/Unit`, and integration tests (database, mounts, storage) in `apps/offboarding/tests/Integration`. Run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/offboarding` and `pgsql`, as AGENTS.md specifies. Frontend tests with Vitest. Lint with the repository's `psalm` and `build/psalm-checker.sh`. Add the OCS contract to an `openapi.json` checked by `build/openapi-checker.sh`, following `apps/files_reminders/openapi.json`. Every new PHP file runs `build/autoloaderchecker.sh`.

---

## Spike list (must pass before the dependent PR)

| ID | Question | Needed before |
|----|----------|---------------|
| S-1 | Does `move: true` keep file IDs, and what happens to versions? (R-05) | PR3 |
| S-2 | Does `updateShare` change owner for every provider, including public links? (R-06) | PR3 |
| S-3 | Token invalidation vs. remote wipe marks; order of step 1. (R-04) | PR3 |
| S-4 | Permanent delete path that skips trash and versions. (R-09) | PR4 |
| S-5 | Read-only mount: sharing, deleted files and versions through the mount. (R-08) | PR2 |
| S-6 | `AbsenceService` with no end date. (R-10) | PR3 |
| S-7 | PDF library choice verified on Packagist with license check. (R-12) | PR3 |
| S-8 | Files sidebar tab registration API. (R-17) | PR4 |
| S-9 | Activity API availability for a bundled app; telemetry opt-in mechanism. (R-11, R-18) | PR1, PR6 |
