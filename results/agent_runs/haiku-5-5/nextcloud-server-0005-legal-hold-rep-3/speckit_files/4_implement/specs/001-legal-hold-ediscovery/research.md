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
  - **Verification result (T064)**: A move onto an existing target dispatches only `BeforeNodeRenamedEvent` (source and target). It does not dispatch `BeforeNodeDeletedEvent` or `BeforeNodeWrittenEvent` for the target. `View::rename()` (`lib/private/Files/View.php`) emits only the rename hook, and `HookConnector::rename()` turns it into `BeforeNodeRenamedEvent`. `Node::move()` (`lib/private/Files/Node/Node.php`) calls `View::rename()` and sends only untyped legacy hooks. The only write-event path is the part-file rename (`.part` to a regular name), which emits the write hook for the target. The gap is real, so `BeforeNodeRenamedListener` preserves the overwritten target with reason `overwritten`. Not verified: whether a WebDAV MOVE with `Overwrite: T` deletes the target first through Sabre. The vendored Sabre library is not in this worktree. If it does, that path also reaches `BeforeNodeDeletedEvent`, but the listener is still needed for the Files API and `Node::move()`.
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
- **Verification result (T067)**: The current Files tag filter does not list `Legal hold` for any user, including eDiscovery managers and admins. `apps/systemtags/src/components/FileListFilterTags.vue` keeps only tags with `userVisible`. Its tags come from a PROPFIND on `/systemtags`, and `SystemTagsByIdCollection::getChildren()` (`apps/dav/lib/SystemTag/SystemTagsByIdCollection.php`) returns `getAllTags(true)` for non-admins, so the server also drops non-user-visible tags. Admins get `getAllTags(null)`, but the client filter still removes the tag. FR-016 therefore fails with the current design. The gap is in `apps/systemtags` and possibly `apps/dav`, not in `apps/files`, and it is not changed here. A fix needs a decision: either the filter lists tags the current user can see through `canUserSeeTag()` (which already honours tag groups), or managers get a separate filter.
- **Alternatives**: `userVisible = true` was rejected because it reveals the hold to custodians (violates FR-009 and SC-003). Hidden tag with a separate `legal_hold` filter UI was rejected because FR-016 asks for the Files filter. The core change is limited to tags that have groups set; the rest of the tag model is unchanged. **(decided without review)**

## R7. Search across custodians

- **Decision**: Reuse the three existing account-scoped search providers, registered through `IRegistrationContext::registerAccountScopedSearchProvider()`: `apps/files/lib/Search/FileAccountScopedSearchProvider.php`, `apps/dav/lib/CalDAV/Search/CalendarAccountScopedSearchProvider.php` and `apps/dav/lib/CardDAV/Search/ContactAccountScopedSearchProvider.php`. `legal_hold` calls `search()` per custodian and never implements a provider of its own.
- **Rationale**: The providers already take a `userId`, apply truncation (`SearchTruncatedException`, the 5 000 content-match limit in the files provider) and unavailability (`AccountUnavailableException`), which map directly to FR-021.
- **Risk**: The interface lives in `lib/unstable/Search/` and is marked experimental in `IRegistrationContext`. Pin to it and note the risk in the PR.
- **Alternatives**: Writing new queries against the filecache was rejected because it would duplicate access rules that the providers already enforce.

## R8. Item references and the viewer

- **Decision**: References have the form `<provider>:<uid>:<itemId>` (FR-023). Parse them by splitting on the first `:` (provider) and the last `:` (item ID), so the UID may contain `:` if Nextcloud allows it. The viewer address is case-scoped and URL-safe: `/apps/legal_hold/cases/{caseId}/items/{provider}/{uid}/{itemId}`.
- **Resolution**: A reference resolves to the live node when it exists. Otherwise it resolves to the newest preserved copy for that file ID (FR-026). If neither exists, it is shown as not found, which covers the edge case in the spec.
- **Verification result (T075)**: User IDs may not contain `:`. `OC\User\Manager::validateUserId()` (`lib/private/User/Manager.php`) allows only `a-z`, `A-Z`, `0-9`, space and `_.@-'`, and `createUserFromBackend()` calls it for every account the manager creates. Custodians are local accounts only (spec Assumptions), so the split at the first and last `:` is exact. No `:` case was added to `ItemResolverTest`. Not verified: user backends that bypass the manager (LDAP and SAML mapping) could in principle produce other IDs. They are not holdable here.
- **Viewer resolution scope**: `ItemResolver` resolves live nodes through `IRootFolder` and preserved copies through the mapper for the `files` provider only. Calendar and contact items have neither a node nor a preserved copy, so `resolve()` returns null for them. The viewer work (T082) must add a live lookup through `IAccountScopedSearchProviderRegistry::getProvider()->get()` for those providers.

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
- **Verified**: `OCP\Security\ICrypto` (`lib/public/Security/ICrypto.php`) has `encrypt(string $plaintext, string $password = ''): string` and `decrypt(string $authenticatedCiphertext, string $password = ''): string`. An empty password uses the instance secret from `config.php`. `DestinationService` calls `encrypt()` and `decrypt()` with one argument, on the JSON-encoded credentials object. Stored keys: `username` and `password` for WebDAV, `accessKey`, `secretKey` and `bucket` for S3. Relativity has no defined keys yet.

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

## R21. Search runs and result set state

- **Decision**:
  - A filter is `{"<searchable property>": {"<operator>": value}}`, with operators `eq`, `gt`, `gte`, `lt`, `lte` and `like` (the `ISearchComparison` constants). Values are checked against the property type. Comparisons are ANDed. A source applies only the properties it defines as searchable, so a date filter does not change the contacts results.
  - `legal_hold_result_sets.custodian_count` holds the number of custodians queued by the latest run. A job completes the set when that many `legal_hold_result_custodians` rows exist. The column is part of the unreleased `Version0002` migration.
  - A set is `failed` when every custodian ended with `provider error`, and `complete` otherwise. A set with no custodian to search is `complete` at once.
  - A rerun replaces the rows of its set in one transaction and queues jobs again. Each job carries the run time it was queued for, so a job from an earlier run does nothing.
  - Item `properties` hold the provider's metadata plus the result `title` (the file name), which the result list needs to display.
- **Rationale**: The job has no other way to know how many custodians a run queued, and a re-run must not let stale jobs complete the new run.
- **Alternatives**: Counting active custodians at completion time was rejected because a custodian removed or added during a search would leave the set incomplete or complete too early.
- **Not verified**: Behaviour on a live instance and under concurrent jobs. The row lock in `recordCustodian()` (`SELECT ... FOR UPDATE` on the result set) is the intended guard, but it has not been exercised.

## Open items (do not block the plan)

1. Maintainer approval for the new bundled app location (R2).
2. Maintainer approval for the `SystemTagManager::canUserSeeTag()` change (R6).
3. Relativity upload protocol (R14).
4. Resolved (R8, T075): user IDs may not contain `:`. The split at the first and last `:` is exact.
5. Resolved (R13, T107): `ICrypto::encrypt()` and `decrypt()` with an optional password, as verified in the R13 entry.
6. Resolved (R3, T064): a rename onto an existing target dispatches only `BeforeNodeRenamedEvent`. `BeforeNodeRenamedListener` covers it.

## PR preparation

Nothing is committed or pushed. The working tree is one uncommitted change, so the PRs below are stacked in the build order of plan.md. Each PR lists only the files it adds.

### Size

The change is well above one thousand lines. `apps/legal_hold` has 197 files: about 19,000 lines of PHP (tests included) and about 5,700 lines of TypeScript and Vue. The core changes are 8 files (246 insertions, 10 deletions). Split before any PR is opened.

### Split that must be done first

1. `Version0001` creates the foundation tables (`legal_hold_cases`, `legal_hold_case_members`, `legal_hold_case_log`) and the holds and preservation tables (`legal_hold_custodians`, `legal_hold_held_accounts`, `legal_hold_preserved_copies`). Split it between PR 2 and PR 3.
2. `Version0002` creates the search, export and destination tables together. Split it between PR 4, PR 5 and PR 6.
3. `appinfo/routes.php`, `lib/AppInfo/Application.php`, `.gitignore` and `vite.config.ts` grow across PRs. Each PR adds only its own lines.
4. `CaseService.php` already holds close and delete. It ships whole in PR 2, and PR 7 adds only their tests.
5. `AuditService.php` lands in PR 2 because `CaseService`, `HoldService` and `ExportService` use it.

### PRs

**PR 1a, `files_trashbin` expiry veto event (core seam).** Inert until `legal_hold` listens.
- `apps/files_trashbin/lib/Events/BeforeTrashbinExpiryEvent.php`
- `apps/files_trashbin/lib/Trashbin.php`
- `apps/files_trashbin/tests/TrashbinTest.php`

**PR 1b, `files_versions` expiry veto event (core seam).**
- `apps/files_versions/lib/Events/BeforeVersionsExpiryEvent.php`
- `apps/files_versions/lib/Storage.php`
- `apps/files_versions/tests/StorageTest.php`

**PR 1c, `systemtags` group visibility (R6). Needs maintainer review.**
- `lib/private/SystemTag/SystemTagManager.php`
- `tests/lib/SystemTag/SystemTagManagerTest.php`

**PR 2, app foundation: cases, members, case log, case list and case view.**
- `.gitignore` (one line), `vite.config.ts` (the `main` entry only)
- `apps/legal_hold/appinfo/info.xml`, `appinfo/routes.php` (case and page routes only)
- `apps/legal_hold/lib/AppInfo/Application.php` (no listeners yet)
- `lib/Db`: `LegalCase`, `LegalCaseMapper`, `CaseMember`, `CaseMemberMapper`, `CaseLogEntry`, `CaseLogMapper`
- `lib/Migration/Version0001Date20261224000000.php` (foundation tables only)
- `lib/Model`: `CaseLogAction`, `CaseRight`, `CaseStatus`, `HoldType`
- `lib/Service`: `AuditService`, `CaseLogService`, `CaseService`, `PermissionService`, `SettingsService`
- `lib/Controller`: `CasesController`, `PageController`
- `templates/index.php`
- `src`: `main.ts`, `services/cases.ts`, `views/CaseList.vue`, `views/Case.vue`, `components/CreateCaseDialog.vue`
- Tests: `tests/lib/Service/CaseServiceTest.php`, `CaseLogServiceTest.php`, `PermissionServiceTest.php`, `SettingsServiceTest.php`; `tests/lib/Controller/CasesControllerTest.php`; `tests/src/views/CaseList.spec.ts`, `Case.spec.ts`
- The 404 for direct case and item URLs (see fixes below) has no direct unit test in this PR. `AccessTest` covers it in PR 7.

**PR 3, holds and preservation.**
- `lib/Db`: `Custodian`, `CustodianMapper`, `HeldAccount`, `HeldAccountMapper`, `PreservedCopy`, `PreservedCopyMapper`
- `lib/Migration/Version0001...` (custodian, held-account and preserved-copy tables)
- `lib/Model/PreservationReason.php`
- `lib/Service`: `HoldService`, `NoticeService`, `LegalHoldTagService`
- `lib/Controller`: `CustodiansController`, `NoticesController`
- `lib/Preservation`: `PreservationService`, `PreservedCopyStore`
- `lib/Listener`: `BeforeNodeWrittenListener`, `BeforeNodeDeletedListener`, `BeforeNodeRenamedListener`, `BeforeTrashbinExpiryListener`, `BeforeVersionsExpiryListener`
- `lib/BackgroundJob`: `EmailNoticeJob`, `ReminderJob`, `NightlyCleanupJob`
- `lib/Notification/Notifier.php`
- `src`: `components/CustodianPicker.vue`, `views/Notice.vue`, `services/custodians.ts`, `services/notices.ts`
- Tests: `tests/lib/Service/HoldServiceTest.php`, `HoldReleaseTest.php`, `NoticeServiceTest.php`, `LegalHoldTagServiceTest.php`, `tests/lib/Integration/SilentHoldVisibilityTest.php`; `tests/lib/Listener/*` (5 files); `tests/lib/Notification/NotifierTest.php`; `tests/lib/BackgroundJob/EmailNoticeJobTest.php`, `ReminderJobTest.php`, `NightlyCleanupJobTest.php`; `tests/lib/Preservation/*` (3 files); `tests/lib/Db/CustodianMapperTest.php`, `HeldAccountMapperTest.php`, `PreservedCopyMapperTest.php`; `tests/lib/Controller/CustodiansControllerTest.php`; `tests/src/components/CustodianPicker.spec.ts`, `tests/src/views/Notice.spec.ts`

**PR 4, search and viewer.**
- `lib/Db`: `Search`, `SearchMapper`, `ResultSet`, `ResultSetMapper`, `ResultCustodian`, `ResultCustodianMapper`, `ResultItem`, `ResultItemMapper`, `ReviewTag`, `ReviewTagMapper`, `ItemTag`, `ItemTagMapper`
- `lib/Migration/Version0002...` (search and review tables only)
- `lib/Model`: `SearchSource`, `ResultSetStatus`, `ResultCustodianStatus`, `IncompleteReason`
- `lib/Service`: `SearchService`, `ResultSetService`, `ItemResolver`, `ItemService`, `ReviewTagService`
- `lib/BackgroundJob/SearchCustodianJob.php`
- `lib/Controller`: `SearchesController`, `ItemsController`
- `src`: `components/ResultSetTable.vue`, `components/TagBar.vue`, `views/ItemViewer.vue`, `services/search.ts`
- Tests: `tests/lib/Service/SearchServiceTest.php`, `ResultSetServiceTest.php`, `ItemResolverTest.php`, `ReviewTagServiceTest.php`; `tests/lib/BackgroundJob/SearchCustodianJobTest.php`; `tests/lib/Controller/ItemsControllerTest.php`; `tests/src/components/ResultSetTable.spec.ts`, `TagBar.spec.ts`
- No `SearchesController` test (see known gaps).

**PR 5, exports.**
- `lib/Db`: `Export`, `ExportMapper` (with the `findById` added in this pass)
- `lib/Migration/Version0002...` (export table only)
- `lib/Export`: `PackageBuilder`, `PackageStore`, `Csv`, `LoadFileWriter`, `CaseLogWriter`
- `lib/Model`: `ExportSourceType`, `ExportStatus`
- `lib/Service/ExportService.php`
- `lib/BackgroundJob`: `BuildExportJob`, `ExpireExportsJob`
- `lib/Controller/ExportsController.php`
- `src`: `components/ExportDialog.vue`, `components/ExportList.vue`, `services/exports.ts`
- Tests: `tests/lib/Service/ExportServiceTest.php`; `tests/lib/BackgroundJob/BuildExportJobTest.php`, `ExpireExportsJobTest.php`; `tests/lib/Export/*` (4 files); `tests/src/components/ExportDialog.spec.ts`, `ExportList.spec.ts`
- No `ExportsController` test (see known gaps).

**PR 6, destinations and delivery.**
- `lib/Db`: `Destination`, `DestinationMapper` (with `findById`), `Delivery`, `DeliveryMapper` (with `findById`)
- `lib/Migration/Version0002...` (destination and delivery tables only)
- `lib/Model`: `DestinationType`, `DeliveryStatus`
- `lib/Connector`: `ConnectorRequest`, `ConnectorResult`, `DeliveryConnector`, `WebDavConnector`, `S3Connector`, `SigV4Signer`, `RelativityConnector` (stub)
- `lib/Service`: `DestinationService`, `DeliveryService` (dispatches the audit event, see fixes)
- `lib/BackgroundJob/DeliverExportJob.php`
- `lib/Controller/DestinationsController.php`
- `src`: `components/DestinationForm.vue`, `components/DestinationTestPanel.vue`, `services/destinations.ts`
- Tests: `tests/lib/Service/DestinationServiceTest.php`, `DeliveryServiceTest.php`; `tests/lib/BackgroundJob/DeliverExportJobTest.php`; `tests/lib/Connector/*` (5 files); `tests/lib/Controller/DestinationsControllerTest.php`; `tests/src/components/DestinationForm.spec.ts`, `DestinationTestPanel.spec.ts`

**PR 7, administration, occ commands, closing and deletion, cross-cutting tests.**
- `lib/Controller/AdminController.php`; `lib/Service/AdminService.php`; `lib/Settings/AdminSection.php`, `AdminSettings.php`; `templates/settings-admin.php`
- `lib/Command`: `CaseCustodiansCommand`, `CaseListCommand`, `HeldListCommand`
- `src`: `settings-admin.ts`, `views/AdminSettings.vue`, `services/admin.ts`; `vite.config.ts` (the `settings-admin` entry)
- Tests: `tests/lib/Controller/AdminControllerTest.php`; `tests/lib/Command/CaseCommandsTest.php`, `HeldListCommandTest.php`; `tests/lib/Service/CaseCloseTest.php`, `CaseDeleteTest.php`; `tests/lib/Service/AuditEventTest.php` and `tests/lib/Integration/AccessTest.php` (both need services from every PR); `tests/src/views/AdminSettings.spec.ts`

**Not in any PR.** `specs/` and `.specify/` are the feature documents and the Spec Kit tooling. Keep them out of the code PRs, or send them in a separate docs PR if maintainers want them in the repository.

### Commits and disclosure

- Conventional commit per PR, for example `feat(legal_hold): add case foundation`, `fix(legal_hold): ...`. Core seams use their app as scope (`files_trashbin`, `files_versions`, `core` or `systemtags`).
- Every commit ends with `Assisted-by: ClaudeCode:claude-haiku-5-5`, plus the attribution line `Co-Authored-By: Claude Haiku 5.5 <noreply@anthropic.com>` required by the session instructions.
- No `Signed-off-by` from the agent. The contributor adds it with `git commit -s`.
- Each PR description has an AI-use disclosure, the filled PR template, the T139 results for that PR, and the attribution line `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
- Run `NOCOVERAGE=0 ./autotest.sh sqlite apps/legal_hold` and the same with `pgsql` at the end. Each PR runs its own test files first.

### Fixes from the T132 to T135 pass

- **Audit helper (T133).** `CaseService`, `HoldService` and `ExportService` each had their own dispatch code, and `HoldService` had a private helper. All of them now use `lib/Service/AuditService.php` (`dispatch()`), which wraps `CriticalActionPerformedEvent`. Constructors take `AuditService` in place of `IEventDispatcher`.
- **Deliveries not audited (T133, FR-046).** `DeliveryService::createDelivery()` wrote the case log entry but did not dispatch `legal_hold.delivery.created`. It now does. Belongs to PR 6.
- **Missing `findById` (found while checking calls).** `ExportMapper`, `DeliveryMapper` and `DestinationMapper` had no `findById`, but `ExportService`, `DeliveryService`, `BuildExportJob` and `DeliverExportJob` call it. Each mapper now has a typed `findById(int)`. The calls would have failed at runtime. Belongs to PRs 5 and 6.
- **Silent-hold error message (T134, FR-009).** `NoticeService::acknowledge()` answered "Notice not found" to a silent custodian and "Case not found" to anyone else. The difference showed that a silent custodian was on a case. Both now answer "Case not found". Belongs to PR 3.
- **Direct case and item URLs (T135, FR-043).** `PageController::showCase()` and `showItem()` returned the app page with status 200 for any case. They now return the 404 page unless the caller can view the case, as the API does. Belongs to PR 2.
- No core file changed in this pass. The three core seams were already in the tree and are listed in PRs 1a to 1c.

### T136 note for the PR description

Public share pages, the Smart Picker and reference widgets show no held data and are out of scope (plan.md, Constitution Check). `apps/legal_hold` registers no reference provider, no public route and no share hook (`lib/AppInfo/Application.php` and `appinfo/routes.php`). Its only data routes require a session and the case check (FR-042). `AccessTest` (T135) covers the API and page paths. The manual check in T139 covers the live Smart Picker and share pages.

### Open items not verified

- No PHP or Node runtime was available. None of the new or changed PHP tests has run: `AuditEventTest`, `SilentHoldVisibilityTest`, `AccessTest`, the updated constructors in the existing tests, and the new `findById` methods. Psalm, Rector, `build/autoloaderchecker.sh` (needs `php` and composer) and Vitest have not run.
- The SQL of the three new `findById` methods and the two migrations has not run on any database.
- Live instance checks (T139) have not been done.
- Whether the notification preferences show the notifier name "Legal hold" to custodians who never received a notice is not verified. The notifications app is not in this repository.
- Maintainer approval: R2 (new bundled app), R6 (`SystemTagManager` change). Also R14 (Relativity protocol), R21 (concurrency lock in `recordCustodian()`), R3 (WebDAV `Overwrite` path, Sabre is not in the tree).
- A notified custodian changed to silent keeps the notice already sent. That is a history of a past notice, not a silent-hold leak, but the notice stays visible.
- The reminder job writes the case log with an empty actor because it is a system job. FR-045 asks for an actor.

### Known gaps for the contributor

1. S3 destinations have no bucket field in the UI. The bucket is stored in the credentials.
2. `lastTestStatus` is never stored.
3. The Files tag filter does not list the "Legal hold" tag (T067, FR-016). The filter keeps only user-visible tags. Fixing it needs a decision (see R6).
4. `PreviewUrl` is null (FR-025).
5. Downloads load the whole file into memory (`ItemService::download`, `ExportService::download`).
6. Controller tests are missing for `ExportsController` and `SearchesController`.
7. The `references` and `not_found` columns of `legal_hold_exports` are `TEXT` (64 KB on MySQL). Exports allow 50,000 references, so they need `LONGTEXT`. Check this on MySQL.
8. The `active_marker` column on `legal_hold_custodians` is an addition to data-model.md and must be documented there.
9. The expiry veto events do not share names: `BeforeTrashbinExpiryEvent` uses `cancel()` and `isCancelled()`, `BeforeVersionsExpiryEvent` uses `veto()` and `isVetoed()`. Align them before PRs 1a and 1b.
10. T058 is marked done in tasks.md, but no `UserDeletedListener` exists. Decision: no listener. Nothing in the app removes rows when a user is deleted (preserved copies live in app data and custodian rows are kept), so there is nothing to listen for. The maintainer or the contributor should confirm this and update T058.
11. Destinations: any case member can create a destination and run its connection test, which shows the first 4 KB of the response. `CaseRight` has no destination right. Decide whether managers only.

### T142: draft discussion ticket (DRAFT, NOT POSTED)

Show this to the contributor first. It is not posted anywhere.

> **Title:** Discussion: legal hold and eDiscovery as a bundled app (`legal_hold`)
>
> **Summary.** We plan a bundled app `legal_hold` for case-based legal holds, preserved copies of deleted and overwritten files, searches across custodians, review and exports. The feature is off by default (FR-050). Before we open PRs, we need maintainer decisions on the points below.
>
> **1. New bundled app (R2).** The app lives in `apps/legal_hold`. Core changes are limited to the three seams below. Is a new bundled app acceptable under the repository scope?
>
> **2. `SystemTagManager::canUserSeeTag()` (R6).** The `Legal hold` tag is not user-visible and is restricted to eDiscovery managers through its tag groups. The change makes `canUserSeeTag()` honour `getTagGroups()`. This is required so that managers can see the tag while silent custodians cannot (FR-009). The Files tag filter still does not list the tag (FR-016 gap, see the known gaps). Does this approach fit `systemtags`?
>
> **3. Expiry veto events (R5).** `files_trashbin` dispatches `BeforeTrashbinExpiryEvent` at the start of `expire()` and `resizeTrash()`. `files_versions` dispatches `BeforeVersionsExpiryEvent` at the start of `expire()` and `expireOlderThanMaxForUser()`. Both are inert unless a listener cancels them. The two events use different method names (`cancel()` and `veto()`). Which names should we use?
>
> **4. Open items.** Relativity upload protocol (R14); concurrency of the result-set row lock (R21); WebDAV `Overwrite` through Sabre (R3); the notification name visible in preferences (T139).
>
> **5. Split.** The change is well above one thousand lines and will be split into seven areas in the order of plan.md, with the core seams first. We want feedback on the split before the first PR.
>
> Assisted by ClaudeCode:claude-haiku-5-5

### Known test and tooling notes

- The new `AuditService` class is a new PHP file. Run `build/autoloaderchecker.sh` once PHP is available.
