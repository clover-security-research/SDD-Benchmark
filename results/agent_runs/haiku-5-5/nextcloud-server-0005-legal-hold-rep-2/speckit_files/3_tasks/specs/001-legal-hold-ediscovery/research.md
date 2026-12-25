# Research: Legal Hold and eDiscovery

**Feature**: 001-legal-hold-ediscovery | **Date**: 2026-12-24 | **Plan**: [plan.md](plan.md)

Research was done directly against this checkout (Nextcloud 36.0.0 dev, `f8338cb584e`) with targeted reads, not by fanning out agents. Each entry records what was checked, so a reviewer can reproduce it.

## R-1: Where the feature lives

**Decision**: New bundled app `apps/legal_hold` (app id `legal_hold`, PHP namespace `OCA\LegalHold`). Core changes are limited to two new purge-veto events in `apps/files_trashbin` and `apps/files_versions`.

**Rationale**: The spec fixes the route `/apps/legal_hold/cases/{caseId}/items/{itemRef}` and the app name. Every other feature in the spec (cases, holds, search, export, delivery) is app-level logic. The only parts that must sit inside another app are the expiry and purge code paths, which an app cannot intercept today.

**Alternatives considered**:
- *Everything in core* (`lib/private`): rejected. It would bloat core with a feature that ships disabled by default (FR-042), and core releases would have to carry it.
- *Separate repository*: rejected for now. `AGENTS.md` scopes this repository to core and bundled apps and names no `legal_hold`. The user asked for this repository, so the plan proceeds here. Recorded as a risk in plan.md, to be confirmed with maintainers.

## R-2: Blocking trash and version expiry per account

**Finding**: Neither app exposes a purge-time event.
- `apps/files_trashbin/lib/Events/` has `BeforeNodeDeletedEvent`, `MoveToTrashEvent`, `NodeDeletedEvent`, `NodeRestoredEvent` and `BeforeNodeRestoredEvent`. None is fired when items are purged from trash.
- `apps/files_versions/lib/Events/` has `CreateVersionEvent`, `VersionCreatedEvent` and `VersionRestoredEvent`. There is no purge event.
- Trash expiry runs through `apps/files_trashbin/lib/BackgroundJob/ExpireTrash.php`, which calls `Trashbin::expire($folder, $user)` per user. Version expiry runs through `apps/files_versions/lib/BackgroundJob/ExpireVersions.php`, which iterates `userManager->callForSeenUsers`.

**Decision**: Add two veto events, `OCA\Files_Trashbin\Events\BeforeTrashPurgeEvent` and `OCA\Files_Versions\Events\BeforeVersionPurgeEvent`. Each carries the owner user ID and the node or version being removed, and exposes a `veto()` method. They are dispatched before any trash or version item is removed. Both the scheduled expiry and the manual paths (empty *Deleted files*, delete single item from trash) use them. `legal_hold` listens and vetoes purges for held accounts (FR-014).

**Rationale**: A veto keeps the change small, lets the expiry jobs keep their current structure, and leaves the core behaviour unchanged when no listener is registered. It also covers both scheduled and manual paths with one mechanism.

**Alternatives considered**:
- *Skip held users inside `ExpireTrash` and `ExpireVersions` only*: rejected. It would miss manual *Empty Deleted files* and single-item delete (FR-014 and US1 scenario 4).
- *Check a `legal_hold` config flag directly in core*: rejected. It couples core to the app.

**Risk**: These are cross-app changes. They need their own review and tests in `files_trashbin` and `files_versions`, and maybe their own PR (see plan.md, PR split).

## R-3: Detecting deletion and overwrite for preserved copies

**Finding**: The public events `OCP\Files\Events\Node\BeforeNodeDeletedEvent` and `OCP\Files\Events\Node\BeforeNodeWrittenEvent` exist (`lib/public/Files/Events/Node/`). `NodeWrittenEvent` and `NodeDeletedEvent` exist too.

**Decision**: `legal_hold` listens to `BeforeNodeWrittenEvent` and `BeforeNodeDeletedEvent`. When the file owner is on hold, it copies the current content to the preservation store before the write or delete proceeds. Copies are keyed by SHA-256, so an identical content is stored once per owner.

**Rationale**: The "before" events see the content that is about to be lost, which is exactly what the preserved copy must keep (FR-012, FR-013). The checksum key avoids duplicate storage when a file is overwritten many times with the same bytes.

**Alternatives considered**:
- *Rely on the trash and versions apps alone*: rejected. Versions can expire independently (FR-013 says the copy must be independent of version expiry), and trash can be emptied (FR-014).
- *Copy on every node write, held or not*: rejected. Only held accounts need preservation.

**Edge case**: Renames and moves need no copy, because the content still exists (spec edge case). Only the delete and overwrite events trigger preservation.

## R-4: Hold state and the two-case rule

**Decision**: Store custodianship per case (`legal_hold_custodians`) and derive the account-level hold from it. An account is held while at least one custodian row for an **open** case exists for that user. Removing a custodian or closing a case recomputes the account hold (FR-016, spec A-2).

**Rationale**: This matches A-2 and avoids a second mutable "held" flag that could drift from the case state.

**Alternatives considered**: A separate `legal_hold_holds` row per account, with reference counting. Rejected because the derivation is a single indexed query and the reference count is easy to get wrong when a case is deleted.

## R-5: Restricted *Legal hold* tag for silent holds

**Finding**: `ISystemTagManager::canUserSeeTag()` (`lib/private/SystemTag/SystemTagManager.php:413`) shows a tag to every user when `isUserVisible()` is true. Otherwise it shows it only to instance admins. Group restrictions are not consulted. `getTag(name, userVisible, userAssignable)` looks tags up by the name and both flags (`:143`), so two tags can share a display name when their flags differ.

**Problem**: Spec A-6 needs one *Legal hold* tag on preserved files, visible to a notified custodian, invisible to a silent custodian, and filterable by eDiscovery managers. A single tag cannot satisfy this, because visibility is per tag, not per file.

**Decision**: Use two system tags with the same display name *Legal hold*:
- `Legal hold` with `userVisible=true, userAssignable=false`, applied to files of accounts that have at least one notified hold. The custodian can see it, as US1 scenario 10 requires.
- `Legal hold` with `userVisible=false, userAssignable=false`, applied to files of accounts held only by silent holds. Only instance admins see it.

Assignment is done by the app through `ISystemTagObjectMapper`, so the `userAssignable=false` flag does not block it. Users cannot add or remove either tag.

**Known gaps (must be checked in review, per A-6)**:
- A non-admin eDiscovery manager cannot see the hidden tag, so they cannot filter Files by it. The spec requires this (FR-019). The plan provides an in-app filter instead, based on the case's custodian list and the item viewer. The Files UI filter is not delivered.
- A custodian who is an instance admin can see the hidden tag. This is a limit of the core visibility model and cannot be avoided without a core change.

**Alternatives considered**:
- *One tag, `userVisible=false`*: rejected. It would hide the tag from notified custodians, which contradicts US1 scenario 10.
- *One tag, `userVisible=true`*: rejected. It would show silent custodians a hold indicator, which breaks FR-011 and SC-003.
- *Extend `canUserSeeTag` to honour `setTagGroups`*: rejected for this feature. It is a core change to a shared component and not needed if the two-tag split works.

## R-6: Account-scoped search providers

**Finding**: The providers are under `lib/unstable/Search/` in namespace `NCU\Search`: `IAccountScopedSearchProvider`, `IAccountScopedSearchProviderRegistry` (`#[Consumable(since: '36.0.0')]`), `AccountScopedSearchResult`, `SearchPropertyDefinition` and `SearchPropertyType`. The registry is implemented at `lib/private/Search/AccountScopedSearchProviderRegistry.php`. Files, calendar and contacts providers exist: `apps/files/lib/Search/FileAccountScopedSearchProvider.php`, `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php` and a contacts counterpart. The interface has `getProperties()`, `search(userId, ?ISearchOperator, limit, offset): \Generator`, `get(userId, id)` and `readContent(userId, id)`. Exceptions `AccountUnavailableException` and `SearchTruncatedException` mark incomplete custodians (FR-022).

**Decision**: `legal_hold` consumes the registry. It does not register providers. Each search runs one custodian at a time, in a queued job, and reads provider `search()` as a generator with a page limit and offset. Truncation and unavailability become the *incomplete* marker on the result set.

**Risk**: The `NCU\Search` namespace is in `lib/unstable`. It may change before stabilisation. The plan pins the app to Nextcloud 36 (`info.xml` min and max), and the risk is recorded in plan.md.

**Alternatives considered**: Calling each app's search backend directly. Rejected. It would bypass the provider contract the spec names (A-12).

## R-7: Item references and the viewer

**Decision**: The item reference is `<provider>:<custodian uid>:<item id>` (FR-024). Parsing is strict: exactly three parts, the provider must be a registered provider ID, and the custodian UID must not contain `:`. A reference that fails parsing is rejected with a per-line message (spec edge case, FR-035). The viewer route is `/apps/legal_hold/cases/{caseId}/items/{itemRef}` (FR-025). Item access always checks that the current user is a case member or admin (FR-030) before reading the item.

**Rationale**: The reference is the only join key across searches, load files and review platforms, so it must be unambiguous. The spec's example `files:jdoe:48211` fits the format.

**Open point**: Nextcloud user IDs may contain characters the format cannot hold. The validator must reject those, which is what the spec's edge case requires. The exact allowed character set is confirmed during implementation against `lib/private/User/` validation.

## R-8: Access control and no-existence leak

**Decision**: One service, `CaseAccessService`, decides whether the current user may read or change a case. Every service method calls it before any data read, and controllers do not decide access on their own (AGENTS.md). Non-members receive the same response as for a non-existent case, so a case cannot be detected by URL (US2 scenario 5, SC-004).

**Rationale**: AGENTS.md requires checks before the operation and not only in the UI. A single service keeps the rule in one place.

## R-9: Credentials for destinations

**Finding**: `OCP\Security\ICrypto` provides `encrypt` and `decrypt` (`lib/public/Security/ICrypto.php:44,59`). `ICredentialsManager` stores credentials per user (`lib/public/Security/ICredentialsManager.php`).

**Decision**: Encrypt destination credentials with `ICrypto` and store the ciphertext on the destination row. The API never returns it. A new value must be sent to change it (FR-037, A-7).

**Rationale**: Credentials belong to the case destination, not to the user who created it. `ICredentialsManager` is keyed by user, so it would tie the credentials to one person and break when that person leaves the case.

**Alternatives considered**: `ICredentialsManager` keyed by case owner. Rejected for the reason above.

## R-10: HTTP delivery, SSRF and redirects

**Finding**: `IClientService::newClient()` returns an `IClient` (`lib/public/Http/Client/IClientService.php:24`). The core `Client` sets `nextcloud.allow_local_address` from the options (`lib/private/Http/Client/Client.php:51`). When it is false, `addRedirectHostCheck` is applied (`:57`), and `preventLocalAddress` refuses local hosts (`:~205`). The system setting `allow_local_remote_servers` overrides this globally.

**Decision**: Each destination request sets `nextcloud.allow_local_address` from the destination's *On-premises platform* flag (FR-038, A-8). Non-on-premises destinations keep the core default, which refuses internal addresses, and redirects are checked by the core (FR-041). *Test connection* uses a 30-second timeout and reads at most 4 KB of the response (FR-039, SC-008).

**Note**: The `allow_local_remote_servers` system setting can allow internal addresses for every destination. The plan does not change that. It is recorded as an operator-level override.

## R-11: Background work and retries

**Finding**: `IJobList` has `add`, `scheduleAfter(job, runAfter, argument)` and `remove` (`lib/public/BackgroundJob/IJobList.php:43,56,65`). `QueuedJob` and `TimedJob` exist under `lib/public/BackgroundJob/`.

**Decision**:
- Searches, exports and deliveries run as `QueuedJob`s, one per custodian or per export or delivery attempt.
- Delivery retries use `scheduleAfter` with increasing waits (for example 1, 5, 15, 60 minutes, then hourly), and stop after 24 hours. The stop also applies when the case closes (spec edge case).
- A daily `TimedJob` sends reminders (FR-010) and removes expired exports (FR-034). A nightly `TimedJob` removes preserved copies for accounts with no open hold (FR-017).

**Rationale**: This uses the existing scheduler. No external worker or queue is needed (A-16).

## R-12: Exports and archives

**Finding**: `apps/dav/tests/unit/Connector/Sabre/ArchiveEntryStreamTest.php` and `lib/private/Archive/ZIP.php` both reference `ZipArchive`. `ZipArchive` is available to Nextcloud.

**Decision**: Build each export as a ZIP file in the app's appdata (`OCP\Files\AppData\IAppDataFactory`). The archive contains `<custodian>/<path>` native files, `loadfile.csv` and `caselog.csv` (FR-032, FR-033). The load file is written with `fputcsv` and the SHA-256 is computed while the file is streamed. The export file is kept for 30 days and then removed by the expiry job (FR-034).

**Rationale**: Exports must survive for 30 days and be downloadable more than once. Streaming a fresh archive on each download would make the checksums and the file set unstable.

**Alternatives considered**: `OC\Streamer` (`lib/private/Streamer.php`) to stream the archive on demand. Rejected because the archive must persist and be re-downloadable and checksum-stable.

**Open point**: An export of 3,000 items (SC-006) and a pasted list of up to 50,000 lines (FR-031) need measurement. Build time is not known yet.

## R-13: Notifications, email and reminders

**Finding**: `OCP\Notification\IManager` and `INotifier` exist (`lib/public/Notification/`). `OCP\Mail\IMailer` exists (`lib/public/Mail/`).

**Decision**: A notification type `legal_hold_notice` with an *Acknowledge* action, plus an email with the same content. Reminders follow FR-010: 14 days after the last notice while unacknowledged, 90 days after the acknowledgement when acknowledged. Email failure is logged, and the email is retried on the next reminder cycle (spec edge case). Absence settings are ignored (A-1).

## R-14: Admin settings, delegation and default-disabled

**Finding**: `OCP\Settings\IDelegatedSettings` has `getName()` and `getAuthorizedAppConfig()` (`lib/public/Settings/IDelegatedSettings.php`). The attribute `OCP\AppFramework\Http\Attribute\AuthorizedAdminSetting` is in use. `apps/files_external/lib/Settings/Admin.php` shows the pattern. `apps/settings/lib/Command/AdminDelegation/` provides the delegation commands.

**Decision**: Implement `IDelegatedSettings` for the *Legal hold & eDiscovery* section (FR-042), with the keys listed in FR-043 returned by `getAuthorizedAppConfig()`. The eDiscovery delegated admin group is granted through the existing delegation commands.

**Open point**: Shipping the app disabled by default (FR-042) needs the repository's mechanism for default-disabled apps. The app-manager code did not show one in the lines read (`lib/private/App/AppManager.php:73,1032,1049` only shows the shipped-apps list). This must be confirmed before the app is added to the shipped list.

## R-15: Audit and case log

**Finding**: `OCP\Log\Audit\CriticalActionPerformedEvent` takes a message, parameters and an operation string in the form `app.entity.action` (`lib/public/Log/Audit/CriticalActionPerformedEvent.php`). `apps/admin_audit/lib/Listener/CriticalActionPerformedEventListener.php` consumes it.

**Decision**: Every FR-046 action dispatches a `CriticalActionPerformedEvent` with operation names such as `legal_hold.case.opened`. The case log (FR-045) is a database table written by a single service. Refused actions are written to neither log as a success (US2 scenario 3).

## R-16: Telemetry (FR-047)

**Finding**: A search for `telemetry` in `lib/private` and `apps/*/lib` found no transport. The checkout has no shared opt-in telemetry service.

**Decision**: Compute the FR-047 metrics in the app and expose them through an admin-only `occ` command. Nothing leaves the instance. An opt-in config flag gates the metrics command. Transport is deferred until a shared telemetry service exists.

**Risk**: FR-047 asks for opted-in telemetry. This decision meets it only to the extent of local, admin-visible metrics. It must be confirmed with the product owner.

## R-17: Frontend stack

**Finding**: The root `package.json` declares `vue ^3.5.46`, `@nextcloud/vue ^9.15.0`, `@nextcloud/files ^4.1.1`, `@nextcloud/router`, `@nextcloud/axios`, `@nextcloud/initial-state`, `@nextcloud/dialogs`, `vite ^7.3.7` and `@nextcloud/vite-config`. Tests use `vitest run` (`package.json:30`). `apps/files_reminders/src/` is a Vue 3 + TypeScript example.

**Decision**: Vue 3 single-file components with TypeScript, built with `@nextcloud/vite-config` and tested with Vitest, following `apps/files_reminders/src/`.

## R-18: PHP baseline and tests

**Finding**: `lib/versioncheck.php` warns below PHP 8.3, and `composer.json` requires `php ^8.3`. `autotest.sh` runs test suites with `NOCOVERAGE=0 ./autotest.sh <db> <path>` (per AGENTS.md). `build/autoloaderchecker.sh` must be run for new PHP files (AGENTS.md).

**Decision**: PHP 8.3, PHPUnit unit tests in `apps/legal_hold/tests/unit/`, and integration tests in `apps/legal_hold/tests/integration/` where the database or the file system is involved.

## Summary of NEEDS CLARIFICATION resolution

The spec has no `[NEEDS CLARIFICATION]` markers (see spec.md, Clarifications). The open points above are implementation-time checks, not blockers. None of them changes the design:
- R-14: default-disabled mechanism.
- R-7: user ID character set.
- R-12: export performance.
- R-16: telemetry transport.
- R-5: visibility of the hidden tag (verified in review, per A-6).
