# Research: Legal Hold and eDiscovery

**Feature**: [spec.md](./spec.md) | **Plan**: [plan.md](./plan.md)
**Date**: 2026-12-24

Each entry gives the decision, why it was made, and the alternatives that were considered. Repository facts were checked against the code at commit `f8338cb584e`. Decisions taken without a human answer are marked **(decided without review)**.

## R1. Governing rules for the gates

- **Decision**: `.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders such as `[PRINCIPLE_1_NAME]`). The Constitution Check therefore uses the repository's `AGENTS.md` and the contribution rules it references as the governing rules. **(decided without review)**
- **Rationale**: `AGENTS.md` is the only project-level rule set in the repository and it already covers tests, licensing, permission checks, wiring into every context, PR scope and the AI policy.
- **Alternatives**: Filling the constitution from `AGENTS.md` was rejected because it is a separate governance step and not part of `/speckit-plan`.

## R2. Where the code lives

- **Decision**: A new bundled app `apps/legal_hold` (app ID `legal_hold`) in this repository. Core changes are limited to the three seams listed in R5 and R6.
- **Rationale**: The feature needs its own tables, routes, background jobs, settings and occ commands. Keeping it in one app keeps the rest of the server unchanged, and feature-flagging it off by default (FR-050) is simple.
- **Alternatives**: Putting the code in core (`lib/private`) was rejected because it would change the core surface for a feature that is off by default. Putting it in a separate repository was not chosen because the user asked for the work in this repository. **Open point for maintainers**: `AGENTS.md` describes the repository scope as "server core and the bundled apps" and a new bundled app needs maintainer agreement.

## R3. How preservation is triggered

- **Decision**: Listen to `OCP\Files\Events\Node\BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent`. Both are dispatched from `lib/private/Files/Node/HookConnector.php` (lines 73 and 107). Overwrite copies the current content before the write. Delete copies it before the delete. Each copy is stored with the file ID, owner, path, reason, SHA-256 and size.
- **Rationale**: These events fire at node level, so they cover WebDAV, the Files API and the desktop client, and they run before the content is changed.
- **Open verification (Phase 1 task)**:
  - `BeforeNodeDeletedEvent` is dispatched once for the top node. Deleting a folder must therefore walk the subtree and copy every held file in it.
  - Check whether a move or rename onto an existing target (overwrite by MOVE) dispatches a delete event for the target or only a rename event. If only a rename event, add a `BeforeNodeRenamedEvent` listener.
- **Alternatives**: Storage-wrapper interception was rejected because it sits below the node layer and would have to reimplement the event semantics. Relying on the trash and versions apps was rejected because their behaviour depends on admin settings (trash can be disabled per file type through `MoveToTrashEvent`, and versions can be turned off), while FR-012 and FR-013 require the copy in every case.

## R4. Where preserved copies are stored

- **Decision**: Content is stored in the app's own folder via `OCP\Files\AppData\IAppDataFactory`, named by its SHA-256 (content-addressed, so identical copies are stored once). Metadata lives in the `legal_hold_preserved_copies` table (see data-model.md). The app data folder is outside every user's visible files.
- **Rationale**: Preserved copies must survive a user's own deletion, trash purge, version expiry and account deletion (the edge case where an account is deleted while held). Keeping them in app data gives all of that without touching user storage, and the content-addressed name makes repeated overwrites of the same content cheap.
- **Alternatives**: Keeping copies in the user's `files_trashbin` or `files_versions` storage was rejected for the reasons in R3. A dedicated mount point was rejected as more infrastructure than this release needs. **(decided without review)** Large files: copies are written synchronously in the event listener, so very large overwrites add latency. Streaming the copy in a queued job is not possible because the old content is gone after the write. This cost is accepted and measured in Phase 1.

## R5. Pausing trash and version expiry for held accounts

- **Decision**: Add a vetoable event to each expiry entry point. In `apps/files_trashbin`, dispatch it at the start of `Trashbin::expire()` and `Trashbin::resizeTrash()`. In `apps/files_versions`, dispatch it at the start of `Storage::expire()` and `Storage::expireOlderThanMaxForUser()`. `legal_hold` sets the event to skip for held accounts.
- **Rationale**: Expiry runs from several places: the `ExpireTrash` and `ExpireVersions` background jobs, the `expire` and `trashbin:expire` occ commands, the `resizeTrash` listener, and inline on every version store (`Storage::store` calls `expire`). Checking in the jobs alone would miss the inline and command paths, and SC-002 requires zero removals.
- **Alternatives**: Checking only in the background jobs was rejected for the reason above. Overriding the expiry classes from `legal_hold` was rejected because the classes are static and not injectable.

## R6. Legal hold tag visibility

- **Decision**: The `Legal hold` tag is a system tag with `userAssignable = false`. Its visibility is restricted to the eDiscovery manager group and to admins. This needs a change to `SystemTagManager::canUserSeeTag()` (`lib/private/SystemTag/SystemTagManager.php:413`), which today only checks `isUserVisible()` and admin status. The change makes it honour the tag's group list (`setTagGroups`). **Core behaviour change, needs maintainer review.**
- **Rationale**: Spec FR-016 requires managers to filter on the tag in Files, and FR-009 forbids anything a silent-hold custodian can see from revealing the hold. A user-visible tag would be visible to the custodian. A tag hidden from everyone except admins would stop managers filtering.
- **Alternatives**: `userVisible = true` was rejected because it reveals the hold to custodians (violates FR-009 and SC-003). Hidden tag with a separate `legal_hold` filter UI was rejected because FR-016 asks for the Files filter. The core change is limited to tags that have groups set; the rest of the tag model is unchanged. **(decided without review)**

## R7. Search across custodians

- **Decision**: Reuse the three existing account-scoped search providers, registered through `IRegistrationContext::registerAccountScopedSearchProvider()`: `apps/files/lib/Search/FileAccountScopedSearchProvider.php`, `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php` and `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php`. `legal_hold` calls `search()` per custodian and never implements a provider of its own.
- **Rationale**: The providers already take a `userId`, apply truncation (`SearchTruncatedException`, the 5 000 content-match limit in the files provider) and unavailability (`AccountUnavailableException`), which map directly to FR-021.
- **Risk**: The interface lives in `lib/unstable/Search/` and is marked experimental in `IRegistrationContext`. Pin to it and note the risk in the PR.
- **Alternatives**: Writing new queries against the filecache was rejected because it would duplicate access rules that the providers already enforce.

## R8. Item references and the viewer

- **Decision**: References have the form `<provider>:<uid>:<itemId>` (FR-023). Parse them by splitting on the first `:` (provider) and the last `:` (item ID), so the UID may contain `:` if Nextcloud allows it. The viewer address is case-scoped and URL-safe: `/apps/legal_hold/cases/{caseId}/items/{provider}/{uid}/{itemId}`.
- **Resolution**: A reference resolves to the live node when it exists. Otherwise it resolves to the newest preserved copy for that file ID (FR-026). If neither exists, it is shown as not found, which covers the edge case in the spec.
- **Open verification**: Check whether user IDs may contain `:`. If they may not, the split is simpler.

## R9. Background work

- **Decision**:
  - `TimedJob` for reminders (hourly, FR-008) and for the nightly cleanup of released holds (FR-018) and expired exports (FR-031).
  - `QueuedJob` (via `OCP\BackgroundJob\IJobList`) for searches, one job per custodian (FR-020), for exports and for deliveries.
  - Deliveries are retried with backoff up to 24 hours (FR-037).
- **Rationale**: These are the existing patterns in `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php` and `apps/files_versions/lib/BackgroundJob/ExpireVersions.php`. One job per custodian gives per-custodian incompleteness (FR-021) without one slow custodian blocking the rest.
- **Scale check**: SC-006 asks for 10 custodians and 3 000 items in 30 minutes. Per-custodian jobs meet this if each custodian stays under about 3 minutes of provider time. Measure in Phase 1 quickstart.

## R10. Notices and email

- **Decision**: In-app notices use `OCP\Notification\IManager` with an `INotifier`. Email uses `OCP\Mail\IMailer`. A failed email is retried through a `QueuedJob`, and the case team sees the failure (edge case in the spec). Silent holds send nothing (FR-009).
- **Rationale**: Both are the standard APIs. The notice text and reminder intervals come from admin settings (FR-048).
- **Alternatives**: Sending mail directly from listeners was rejected because it would block the write that triggered the notice.

## R11. Export package and load file

- **Decision**: Build the package as a ZIP with `ZipArchive` (`ext-zip` is already required in `composer.json`) into a temp file from `OCP\ITempManager`, then store it in app data and delete it after 30 days (FR-031). The load file is RFC 4180 CSV in UTF-8. `caselog.csv` is written from the case log at export time.
- **Rationale**: `ZipArchive` supports random access, so the package can be finished after every native file has its checksum. `lib/private/Streamer.php` streams a ZIP to an HTTP response and cannot produce a stored file, so it does not fit.
- **Alternatives**: Streaming with `OC\Streamer` was rejected for the reason above. A new ZIP library was rejected because nothing new is needed.

## R12. Outbound HTTP and on-premises destinations

- **Decision**: Use `OCP\Http\Client\IClientService`. Set the per-request option `nextcloud.allow_local_address` from the destination's `on_premises` flag. Redirects are followed by the existing `Client::addRedirectHostCheck()`, which re-validates every hop when local addresses are not allowed.
- **Rationale**: `lib/private/Http/Client/Client.php` already implements FR-035 (local addresses only for marked destinations) and FR-038 (redirects followed, each hop re-checked). No new HTTP code is needed for these rules.
- **Caveat**: The global `allow_local_remote_servers` system value overrides the per-request flag (`isLocalAddressAllowed`). Document that instance admins must leave it off if they rely on on-premises rules.

## R13. Credentials

- **Decision**: Encrypt destination secrets with `OCP\Security\ICrypto` before storing them. Never return them from any endpoint; the API returns only a `hasSecret` flag (FR-034, US6 scenario 5).
- **Open verification**: Confirm the exact `ICrypto` encrypt and decrypt methods in Phase 1.

## R14. S3-compatible and Relativity delivery

- **Decision**:
  - **S3-compatible**: Sign requests with AWS Signature Version 4, implemented in the app and sent through `IClientService`. Test connection is a signed HEAD on the bucket; delivery is a signed PUT.
  - **Relativity**: Put behind a connector interface. The upload protocol and endpoints must be confirmed from Relativity's documentation before implementation. This is an open item and does not block the other connectors.
- **Rationale**: `composer.lock` contains no S3 SDK (`aws/aws-sdk-php` is absent), and adding one is a new dependency that must be checked against the package registry first (AGENTS.md). SigV4 is small and well specified.
- **Alternatives**: `aws/aws-sdk-php` was not chosen because it is a large new dependency and this feature needs only PUT and HEAD. If maintainers prefer the SDK, the choice can be revisited in review; it is not verified here.

## R15. WebDAV delivery

- **Decision**: Test connection sends an authenticated `PROPFIND` with `Depth: 0` to the destination endpoint, shows the HTTP status and the first 4 KB of the body (FR-036). Delivery uses `PUT` per native file and per load file, through `IClientService` with basic authentication.
- **Rationale**: `PROPFIND` is the standard WebDAV way to check a path and credentials. Sabre's client is used elsewhere in core (`lib/private/Files/Storage/DAV.php`), but the app only needs a few requests, so the shared HTTP client is enough.

## R16. Audit and the case log

- **Decision**: The case log is a table (`legal_hold_case_log`) that exposes only insert and read operations, with no update or delete path (FR-047). Case-level and administrative actions (FR-046) are also dispatched as `OCP\Log\Audit\CriticalActionPerformedEvent`, which `apps/admin_audit` already records.
- **Rationale**: The spec requires entries that no user can change, and a repository without mutation methods satisfies that at the code level. Database-level protection (triggers or revoked grants) is not portable across the database types Nextcloud supports, so it is not used.

## R17. Frontend

- **Decision**: Vue 3 (`vue ^3.5.46`) with `@nextcloud/vue ^9.15.0`, `@nextcloud/router` and `@nextcloud/axios`, built with Vite (`vite ^7.3.7`) following the `vite.config.ts` pattern used by bundled apps. Unit tests use Vitest (`npm test` runs `vitest run`).
- **Rationale**: These match `package.json` and the existing apps, so the new UI uses the same components and build.

## R18. Testing and static analysis

- **Decision**: PHP unit tests run with `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold` and again with `pgsql`. Static analysis uses the existing Psalm and Rector configs in `build/` (`build/psalm-checker.sh`, `build/rector*.php`). New PHP files must pass `build/autoloaderchecker.sh` (AGENTS.md).
- **Rationale**: Those are the project's own commands. Every logic change needs unit tests (AGENTS.md).

## R19. Silent holds: surfaces that could reveal a hold

- **Decision**: Audit every surface a custodian can reach. The hold must not be visible in Files (tag hidden, see R6), notifications (only notified holds send one), email (notified only), the trash and versions views (no UI change), the activity stream (`legal_hold` emits no activity), sharing, search results, and error messages from the expiry veto (the veto is silent; it returns no message).
- **Rationale**: FR-009 and SC-003 require zero visible references. Verifying this is a test task in the plan, not an assumption.

## R20. Disabled accounts and federated accounts

- **Decision**: Disabled local accounts can be held and are searched like any other (US2 scenario 6). Federated and other-server accounts are not holdable; the picker lists local accounts only.
- **Rationale**: Matches the spec's assumptions. The search providers must accept disabled users; verify in Phase 1.

## Open items (do not block the plan)

1. Maintainer approval for the new bundled app location (R2).
2. Maintainer approval for the `SystemTagManager::canUserSeeTag()` change (R6).
3. Relativity upload protocol (R14).
4. Whether user IDs may contain `:` (R8).
5. Exact `ICrypto` methods (R13).
6. Confirm that a rename onto an existing target dispatches a delete event (R3).
