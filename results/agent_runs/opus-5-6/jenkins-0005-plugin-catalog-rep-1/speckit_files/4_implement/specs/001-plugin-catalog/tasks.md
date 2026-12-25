---

description: "Task list for Plugin Catalog & Self-Service Plugin Requests"
---

# Tasks: Plugin Catalog & Self-Service Plugin Requests

**Input**: Design documents from `/specs/001-plugin-catalog/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec does not ask for test-first development, but the plan makes automated tests for new behaviour a gate and defines a Test Strategy. Write each story's tests before its implementation where practical; they must fail first and pass at the story's checkpoint.

**Organization**: Tasks are grouped by user story, in the spec's priority order, so that each story can be delivered and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel: different files, and no dependency on an unfinished task listed next to it
- **[Story]**: The user story the task belongs to (US1 to US7)
- "R4", "R12" and so on refer to sections of research.md; "FR-" and "SC-" to spec.md

## Conventions for Every Task

- New Java types are `@Restricted(NoExternalUse.class)`. The only public additions are the permission group and permission, marked `@since TODO`.
- Every state change checks its permission inside the method, is annotated `@POST` or `@RequirePOST`, takes `CatalogLock`, and writes its audit record under that lock (event names in contracts/audit-log.md).
- Never do network access or wait for the installer executor while holding `CatalogLock`. The order is always: installer executor first, then lock.
- Visible text goes in English `.properties` files only: view text beside each Jelly file, Java text in a `Messages.properties` in the class's own subpackage. No inline script; Jelly output stays escaped.
- User-visible messages, records and logs never contain remote content, exception text from fetches, or an address that has not passed through `RedactedUrl`. The preview excerpt (FR-041) is the only exception.
- The `core` and `test` modules do not share test code. Helpers under `test/` serve integration tests only; unit tests in `core` build small files in memory or use `core/src/test/resources/jenkins/plugins/catalog/`.
- Field rules are defined in data-model.md. Tasks cite them as `Entity.field` and do not repeat them.

## Decisions Made While Generating Tasks

| Topic | Decision |
|---|---|
| `CatalogQueue` location | plan.md puts it in `window/`, but contracts/queue-api.md publishes `_class` as `jenkins.plugins.catalog.CatalogQueue`. The contract is what clients see, so the class goes in the root package. |
| Page objects | plan.md lists them under `PluginCatalog.java`. Each area gets its own small page class instead, so stories do not all edit one file. `PluginCatalog` only routes to them. |
| Extra helper classes | `CatalogLock`, `ReviewContent` and the page classes are not in the plan's tree. They hold logic the plan describes, not new scope. |
| Story order | plan.md delivers US5 before US3 and US4. All three are P2, so phases follow the spec. US5 depends only on US1 and may be done earlier. |
| Configuration fields | Each field is added by the story that uses it, so no setting appears before it has an effect. |
| Request for a version previously rolled back | An approved request counts as an explicit upgrade (FR-046), so it may install that version and clears it from the skipped set. |

## Decisions Made While Implementing

| Topic | Decision |
|---|---|
| Views of requests and sites | Requests and sites have page classes (`RequestPage`, `SitePage`), so their views are in folders of these names instead of `PluginRequest/` and `PrivateSite/`. A site also has a page of its own at `sites/{uid}/`. |
| Shared view parts | `components/` is a small tag library (page frame, field, dialog, pager, time, source selection) that the pages share. |
| `CatalogEntry.replaceInstalled` | Extra field. It remembers that a source was changed while the plugin was installed, so the file is replaced even if its version is not newer. |
| Offers for a plugin id | Extra read-only endpoint `requests/offers`, which the picker uses to show what the sites list. |
| Order of sites | Sent as repeated `order` parameters. |
| Refresh of private sites | Once a day, as Jenkins does with other sites, besides the refresh when a window starts. |
| Preview threads | Fetching previews and hashing files use separate pools, so that a slow server does not hold up the other. |
| Help texts | Only the Security page has help files. The catalog's own pages show their descriptions inline. |
| Fork versions | `VersionNumber` treats `5.7.0-nw3` as newer than `5.7.0`. The policies use this order unchanged. |
| Requests of others | Opening the request of someone else without permission gives 403. |
| Declared entries | Entries from configuration as code are written once per batch. Saving after each entry took minutes with 500 entries on a busy disk. |
| Contrast | Jenkins' secondary text color has a contrast of 3.8:1. The catalog's pages darken it to meet WCAG AA; other pages are unchanged. |
| Names of private sites | A private site cannot take the name of a site from the Plugins page, and reviewers see its address and certificate fingerprint next to its name. |
| Checksums per user | Only one complete file per user is fetched at a time, so that slow links of one user cannot keep others from getting a checksum. |

## Open Until People Have Done Them

| Task | Done | Still needed |
|---|---|---|
| T118 | All pages in a browser at desktop and phone width; dialogs, sorting and forms with the keyboard; automated WCAG 2.1 A and AA rules, which only report the missing `lang` attribute that all Jenkins pages lack | A person with a screen reader; contrast with a dark theme, which core does not include |
| T121 | The scenarios as integration tests, some with separate Jenkins processes that really restart; turning on and basic pages in the packaged war; the token search | The walkthrough by a person on a real controller |
| T122 | An independent automated review; its eight findings are fixed and most have regression tests | The security team's review, before US3 and US4 are released |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Known-good baseline, front-end wiring and test helpers

- [X] T001 Build with `mvn -am -pl war,bom -Pquick-build clean install`, then run the regression command from specs/001-plugin-catalog/quickstart.md and note any test that already fails, so later regressions can be told apart
- [X] T002 [P] Add the `pages/plugin-catalog` entry to webpack.config.js with an entry module src/main/js/pages/plugin-catalog/index.js; create src/main/scss/pages/_plugin-catalog.scss and register it in src/main/scss/pages/_index.scss
- [X] T003 [P] Create test helper test/src/test/java/jenkins/plugins/catalog/PluginFileBuilder.java that writes small `.hpi` files at run time with chosen `Short-Name`, `Plugin-Version`, `Jenkins-Version` and `Plugin-Dependencies`, and returns their SHA-256 and SHA-512
- [X] T004 [P] Create test helper test/src/test/java/jenkins/plugins/catalog/TestUpdateSite.java: a JDK `HttpServer` that serves update-center JSON (plugins, checksums, optional `warnings`) and plugin files, can change its content or fail between calls, and records received requests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Permission, on/off switch, page shell, storage primitives, audit log and the installer hook

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests

- [X] T005 [P] Test in test/src/test/java/jenkins/plugins/catalog/InstallPluginsPermissionTest.java: id `hudson.PluginManager.Install`, group title "Plugins", implied by Overall/Administer and not by Overall/Manage; a holder cannot open `/pluginManager`, upload or uninstall (FR-053). Update test/src/test/java/hudson/security/PermissionGroupTest.java only if its expected group list must grow
- [X] T006 [P] Test in test/src/test/java/jenkins/plugins/catalog/PluginCatalogTest.java: every path returns 404 and no menu link appears while off; Overall/Read is required while on; only Overall/Administer can change `enabled`; `enabled` survives a reload (FR-001)
- [X] T007 [P] Unit tests in core/src/test/java/jenkins/plugins/catalog/AuditLogTest.java: exactly one of user and policy, escaping of line breaks, control characters and U+2028/U+2029, 4,000-character shortening, monthly files, and a reported failure when the file cannot be written
- [X] T008 [P] Unit tests in core/src/test/java/jenkins/plugins/catalog/fetch/RedactedUrlTest.java: user information, query and fragment removed; malformed addresses never echoed

### Implementation

- [X] T009 [P] Add `PLUGINS` (declared first) and `INSTALL_PLUGINS` to core/src/main/java/hudson/PluginManager.java as in R2, with titles and a description in core/src/main/resources/hudson/Messages.properties stating that the holder can put code on the controller
- [X] T010 [P] Add restricted `runExclusively(Callable)` to core/src/main/java/hudson/model/UpdateCenter.java: run on the existing `installerService`, wait for the result and rethrow its failure. Change no existing signature or job behaviour
- [X] T011 [P] Create core/src/main/java/jenkins/plugins/catalog/fetch/RedactedUrl.java, the only way to turn an address into displayable text (FR-018), including a check that a link is `http` or `https` (FR-019)
- [X] T012 [P] Create core/src/main/java/jenkins/plugins/catalog/CatalogLock.java: one re-entrant lock for all catalog state, with a helper that asserts it is held or not held
- [X] T013 Create core/src/main/java/jenkins/plugins/catalog/AuditLog.java per contracts/audit-log.md: append to `plugin-catalog/audit/<yyyy-MM>.jsonl` and to logger `jenkins.plugins.catalog.audit`, expose `isWritable()` and the last write error. Field rules in data-model.md: `AuditRecord.time`, `AuditRecord.user`, `AuditRecord.policy`, `AuditRecord.window`, `AuditRecord.event`, `AuditRecord.subject`, `AuditRecord.details` (depends on T012)
- [X] T014 Create core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java as a `GlobalConfiguration` in the Security category, symbol `pluginCatalog`, with view and help in core/src/main/resources/jenkins/plugins/catalog/PluginCatalogConfiguration/. Setters require Overall/Administer and audit only real changes; form submission binds only fields shown on the page (R17). Field rule in data-model.md: `PluginCatalogConfiguration.enabled` (depends on T013)
- [X] T015 Create core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java (`RootAction` at `plugin-catalog`, `StaplerProxy` returning 404 while off and checking Overall/Read) with core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly and a shared side panel core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/sidepanel.jelly in the Plugin Manager style. Show administrators a notice when the audit log cannot be written (depends on T014)

**Checkpoint**: The catalog can be turned on and shows an empty page; with it off, Jenkins behaves exactly as before

---

## Phase 3: User Story 1 - Stewards install and upgrade from an administrator's catalog (Priority: P1) 🎯 MVP

**Goal**: An administrator curates entries and sets a window; a Steward queues installs and upgrades that run in that window. Existing update sites only.

**Independent Test**: Enable the catalog, add one entry, queue it as a Steward, run a window, and confirm that the plugin is installed after one safe restart and that the actions are audited.

### Tests for User Story 1

- [X] T016 [P] [US1] Unit tests in core/src/test/java/jenkins/plugins/catalog/VersionPolicyTest.java: the examples in R10, plus `VersionNumber` ordering of `5.7.0` against `5.7.0-nw3`. This settles the first **verify** item; record the result in the test
- [X] T017 [P] [US1] Unit tests in core/src/test/java/jenkins/plugins/catalog/window/InstallPlannerTest.java: entry-bound source; uncatalogued dependency prefers the Jenkins project's site; pins as ceilings; implied and outdated optional dependencies; disabled dependency; required core; cycles; dependency failure; files shared between actions; every blocked case gives the right reason code
- [X] T018 [P] [US1] Unit tests in core/src/test/java/jenkins/plugins/catalog/window/PluginFileInstallerTest.java: missing, SHA-1-only and mismatched checksums; both digests present but one wrong; wrong id or version; unsafe ids and ids differing only by case; undo after a failed move; `.jpl`/`.hpl` never replaced
- [X] T019 [P] [US1] Integration tests in test/src/test/java/jenkins/plugins/catalog/CatalogServiceTest.java: first activation pins every installed plugin with the right source and installs nothing (scenario 1); no second seeding; sources filled in after the first successful refresh; entry removal and catalog off cancel queued actions; setters merge entries and never drop unmentioned ones
- [X] T020 [P] [US1] Integration tests in test/src/test/java/jenkins/plugins/catalog/window/WindowRunnerTest.java with a fake `RestartCoordinator`: scenarios 2, 3, 5 and 6; no warning data installs nothing; stale warning data is used and recorded; version no longer listed; one failure does not stop others; nothing changed means no restart; no second concurrent window; no start while shutting down or while the audit log is unwritable
- [X] T021 [P] [US1] Concurrency tests in test/src/test/java/jenkins/plugins/catalog/window/WindowConcurrencyTest.java: administrator install through the Plugins page during a window; entry removed or catalog turned off between download and commit
- [X] T022 [P] [US1] Role-by-endpoint test in test/src/test/java/jenkins/plugins/catalog/CatalogAccessTest.java for the entry, window and queue endpoints in contracts/http-endpoints.md, for anonymous, reader, Steward, auditor and administrator: status code, unchanged state after refusal, `GET` rejected, missing crumb rejected (scenario 4). Make it table-driven so later stories add rows
- [X] T023 [P] [US1] Restart tests with `RealJenkinsExtension` in test/src/test/java/jenkins/plugins/catalog/window/WindowRestartTest.java: successful window with a real restart; process stopped mid-window gives *Interrupted*; a plugin that does not load gives *Failed*

### Implementation for User Story 1

**Entries and storage**

- [X] T024 [P] [US1] Create core/src/main/java/jenkins/plugins/catalog/PluginSource.java with key parsing, equality by identity and no fallback. Rules in data-model.md: `PluginSource.Kind`, `PluginSource.Key`, `PluginSource.Identity`. Resolve only `DEFAULT`, `EXISTING` and `UNASSIGNED` now; unresolved sources report *Source missing*
- [X] T025 [P] [US1] Create core/src/main/java/jenkins/plugins/catalog/VersionPolicy.java with the *Latest patch* comparison based on the approved version (R10)
- [X] T026 [US1] Create core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java. Field rules in data-model.md: `CatalogEntry.pluginId`, `CatalogEntry.source`, `CatalogEntry.policy`, `CatalogEntry.approvedVersion`, `CatalogEntry.pinOrigin`, `CatalogEntry.notes`, `CatalogEntry.addedBy`, `CatalogEntry.addedAt`, `CatalogEntry.requestNumber` (depends on T024, T025)
- [X] T027 [P] [US1] Create core/src/main/java/jenkins/plugins/catalog/window/QueueAction.java with statuses, reason codes, allowed transitions and localised messages built only from the reason code. Field rules in data-model.md: `QueueAction.id`, `QueueAction.kind`, `QueueAction.pluginId`, `QueueAction.resolvedVersion`, `QueueAction.source`, `QueueAction.downloadAddress`, `QueueAction.sha256`, `QueueAction.origin`, `QueueAction.requestNumber`, `QueueAction.dependencies`, `QueueAction.status`, `QueueAction.reason`, `QueueAction.advisoryUrl`, `QueueAction.windowId`, `QueueAction.queuedAt`, `QueueAction.startedAt`, `QueueAction.finishedAt`
- [X] T028 [P] [US1] Create core/src/main/java/jenkins/plugins/catalog/window/WindowRun.java. Field rules in data-model.md: `WindowRun.id`, `WindowRun.trigger`, `WindowRun.startedBy`, `WindowRun.startedAt`, `WindowRun.finishedAt`, `WindowRun.warningDataAge`, `WindowRun.warningDataStale`, `WindowRun.restartRequested`, plus the per-site refresh results and action ids listed there
- [X] T029 [US1] Create core/src/main/java/jenkins/plugins/catalog/CatalogStore.java: one `XmlFile` per action and window run under `$JENKINS_HOME/plugin-catalog/`, loaded at startup, where one unreadable file is logged and does not stop the rest (depends on T027, T028)
- [X] T030 [US1] Extend core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java and core/src/main/resources/jenkins/plugins/catalog/PluginCatalogConfiguration/ with entries and window settings, field validation, and merge-on-set for entries per contracts/configuration.md. Field rules in data-model.md: `PluginCatalogConfiguration.seeded`, `PluginCatalogConfiguration.windowSchedule`, `PluginCatalogConfiguration.windowTimeZone`, `PluginCatalogConfiguration.entries` (depends on T026)
- [X] T031 [US1] Create core/src/main/java/jenkins/plugins/catalog/site/OfferedPlugin.java and core/src/main/java/jenkins/plugins/catalog/site/SourceRegistry.java: map a source key to the plugins that one site offers, using `UpdateSite.getPlugin` per site and never `UpdateCenter.getPlugin`; refresh one or all sites with `updateDirectlyNow`, reporting a result per site and honouring `UpdateCenter.never` (depends on T024)
- [X] T032 [US1] Create core/src/main/java/jenkins/plugins/catalog/CatalogService.java: add, edit and remove entries (an administrator's pin gets origin `ADMINISTRATOR`); first activation as in R18, delayed until startup completes when set by configuration, refreshing outside the lock; turning off or removing an entry cancels its queued actions (depends on T030, T029, T031)

**Planning and installing**

- [X] T033 [P] [US1] Create core/src/main/java/jenkins/plugins/catalog/window/WarningGate.java as in R15: active warnings for an id and version, ignored ones reported separately for reviewers, advisory link, data age, and "never loaded" when the Jenkins project's data has no `warnings` list
- [X] T034 [US1] Create core/src/main/java/jenkins/plugins/catalog/window/InstallPlanner.java as in R9: a read-only planner over a simulated installed state, reading installed versions from the files on disk. An explicit action resolves to what the entry's policy allows. When a *Latest patch* dependency must pass its minor version, return the new approved version so that it is applied and audited at commit (depends on T032, T033)
- [X] T035 [P] [US1] Create core/src/main/java/jenkins/plugins/catalog/fetch/PluginFileInspector.java: read id, version, required core and dependencies from `META-INF/MANIFEST.MF` in a ZIP stream, manifest limited to 1 MB, never loading classes
- [X] T036 [US1] Create core/src/main/java/jenkins/plugins/catalog/window/PluginFileInstaller.java as in R8: download to `<id>.catalog-tmp` with a 200 MB limit, using `UpdateSite.preValidate` and `connect` for existing sites; compare decoded SHA-256/SHA-512 digests; check id and version with `PluginFileInspector`; move dependencies first with `.bak`, undo on failure, `doPin` bundled plugins; log plugin, version and redacted address per download (FR-050) (depends on T035)
- [X] T037 [P] [US1] Create core/src/main/java/jenkins/plugins/catalog/window/RestartCoordinator.java: replaceable in tests; one `safeRestart` per run; "restart needed" state when it is unsupported or cancelled; at startup turn `RESTART_PENDING` into `INSTALLED` or `FAILED` by the loaded version, `RUNNING` into `INTERRUPTED`, and delete staging files. Reconcile leftover actions even if the catalog was turned off meanwhile
- [X] T038 [US1] Create core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java following "Window run" steps 1 to 7 in plan.md for queued actions: parallel refresh, 4 parallel downloads, commit through `runExclusively` with the lock taken inside, and all step 6 checks repeated there; save the run and audit every result (depends on T010, T034, T036, T037)
- [X] T039 [US1] Create core/src/main/java/jenkins/plugins/catalog/window/MaintenanceWindowWork.java: one-minute `PeriodicWork` that evaluates `CronTabList` with the time zone, exposes the next window time, hands due runs to a single-thread executor, does nothing while off, and never runs a missed window late (depends on T038)

**Pages and API**

- [X] T040 [US1] Create core/src/main/java/jenkins/plugins/catalog/CatalogQueue.java: `queue(...)` that refuses uncatalogued plugins and returns the existing action when an identical one waits (FR-032); page core/src/main/resources/jenkins/plugins/catalog/CatalogQueue/index.jelly showing the FR-047 columns and "no window set"; JSON per contracts/queue-api.md through `@ExportedBean`, readable with Overall/Read (depends on T032)
- [X] T041 [US1] Create core/src/main/java/jenkins/plugins/catalog/CatalogEntryPage.java and core/src/main/resources/jenkins/plugins/catalog/CatalogEntryPage/ (index, configure): `configure`, `delete` and `install` per contracts/http-endpoints.md, showing the entry's actions and any *Unassigned* or *Source missing* state (depends on T040)
- [X] T042 [US1] Extend core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java and core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/ (index, addEntry): entry table with installed and available versions, next window, restart-needed notice, `addEntry`, and `applyNow` with a confirmation dialog and 409 when it cannot start. The policy selector says that versions without a minor part rarely match *Latest patch* (depends on T041, T039)

**Checkpoint**: User Story 1 works alone: quickstart scenarios 0 and 1 pass

---

## Phase 4: User Story 2 - A developer requests a plugin and two reviewers approve it (Priority: P1)

**Goal**: Any signed-in reader can request a plugin from an existing site; two independent approvals create the entry and queue it.

**Independent Test**: File a request as a user with only Overall/Read, approve it as two different Stewards, and confirm that the entry and queue entry exist.

### Tests for User Story 2

- [X] T043 [P] [US2] Unit tests in core/src/test/java/jenkins/plugins/catalog/request/ReviewContentTest.java: which changes alter `materialDigest` and which alter only `reviewDigest` (R12), independent of listing order
- [X] T044 [P] [US2] Unit tests in core/src/test/java/jenkins/plugins/catalog/request/RequestExportTest.java: quoting, line breaks, and formula prefixes including those after leading whitespace, a tab or a carriage return
- [X] T045 [P] [US2] Integration tests in test/src/test/java/jenkins/plugins/catalog/request/RequestServiceTest.java: scenarios 1 to 7; user ids differing only by case count once; permission lost or user deleted before the second approval; simultaneous second approvals approve and queue once; every row of "Effect of an approved request on an entry" in data-model.md that has a site source; closed requests cannot change
- [X] T046 [P] [US2] Integration tests in test/src/test/java/jenkins/plugins/catalog/request/RequestsPageTest.java: anonymous with Overall/Read cannot file; other users cannot read a request; only the requester can edit, not even an administrator; a stale `reviewDigest` gives 409 with current content (scenario 6); hostile text is shown as text; the notice appears while signature checks are disabled; export content and headers (scenario 8)
- [X] T047 [US2] Add the request endpoints to the role table in test/src/test/java/jenkins/plugins/catalog/CatalogAccessTest.java

### Implementation for User Story 2

- [X] T048 [P] [US2] Create core/src/main/java/jenkins/plugins/catalog/request/Approval.java holding the items listed in data-model.md for `PluginRequest.approvals`
- [X] T049 [US2] Create core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java with its history items, rejection and approved snapshot. Field rules in data-model.md: `PluginRequest.number`, `PluginRequest.requester`, `PluginRequest.createdAt`, `PluginRequest.pluginId`, `PluginRequest.version`, `PluginRequest.pin`, `PluginRequest.source`, `PluginRequest.justification`, `PluginRequest.status`, `PluginRequest.approvals`, `PluginRequest.rejection`, `PluginRequest.history`, `PluginRequest.approvedSnapshot` (depends on T048)
- [X] T050 [US2] Extend core/src/main/java/jenkins/plugins/catalog/CatalogStore.java with requests, one file each, and sequential numbers that are not reused after a restart or retention clean-up (depends on T049)
- [X] T051 [US2] Extend core/src/main/java/jenkins/plugins/catalog/window/InstallPlanner.java for approved requests: allow a first-activation pin to rise only to the target in the request's approved snapshot, and allow a changed source to install the exact approved version even if it is equal to or lower than the installed one (R9, R10)
- [X] T052 [US2] Create core/src/main/java/jenkins/plugins/catalog/request/ReviewContent.java: build from stored metadata, without network access, what the page shows (version, source, dependencies, warnings including ignored ones, source change, pins to be raised, effect of an administrator's pin) and compute both digests (depends on T051)
- [X] T053 [US2] Create core/src/main/java/jenkins/plugins/catalog/request/RequestService.java: file, edit, approve and reject, following "Approval" in plan.md and R12. Resolve a blank version when filing; refuse an older version without a source change and point to rollback; attach the request number to an identical waiting action (depends on T050, T052)
- [X] T054 [US2] Extend core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java so that commit re-checks the approval basis of request-driven actions, then applies and audits any raised pin (depends on T051)
- [X] T055 [P] [US2] Create core/src/main/java/jenkins/plugins/catalog/request/RequestExport.java per "Export" in contracts/http-endpoints.md, including the approved content, every edit and every decision
- [X] T056 [US2] Create core/src/main/java/jenkins/plugins/catalog/request/RequestsPage.java and core/src/main/resources/jenkins/plugins/catalog/request/RequestsPage/ and core/src/main/resources/jenkins/plugins/catalog/request/PluginRequest/ (list, new, detail, edit) and route them from core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java: visibility per FR-030, prominent source-change and pin notices, a notice while signature checks are disabled (FR-057), links to queue and entry, and `create`, `edit`, `approve`, `reject` and `export` (depends on T053, T055)
- [X] T057 [US2] Add the version and source picker and the approve and reject dialogs to src/main/js/pages/plugin-catalog/requests.js, loaded from src/main/js/pages/plugin-catalog/index.js; the picker offers only versions a site lists (depends on T056)

**Checkpoint**: User Stories 1 and 2 work together: quickstart scenarios 2 and 2b pass

---

## Phase 5: User Story 3 - In-house plugins from a private update site (Priority: P2)

**Goal**: A Steward registers a signed private site with an optional token; approved plugins come from it, and nothing else changes source.

**Independent Test**: Register a signed test site containing a fork of a public plugin, approve the fork, run a window, and confirm that the fork is installed; confirm that another plugin on the same site is not used until approved.

### Tests for User Story 3

- [X] T058 [US3] Generate long-lived test keys and certificates with `keytool` into test/src/test/resources/jenkins/plugins/catalog/, and copy those the unit tests need into core/src/test/resources/jenkins/plugins/catalog/ (two site signers, one CA with an issued certificate, one TLS server) and add test/src/test/java/jenkins/plugins/catalog/site/SignedTestSite.java, an `HttpsServer` version of `TestUpdateSite` with signing, redirects, and an injected resolver and address policy
- [X] T059 [P] [US3] Unit tests in core/src/test/java/jenkins/plugins/catalog/fetch/AddressPolicyTest.java: every row of R6 for both columns, IPv4 embedded in IPv6, local interface addresses, listed hosts with and without a port
- [X] T060 [P] [US3] Unit tests in core/src/test/java/jenkins/plugins/catalog/fetch/SafeHttpClientTest.java: malformed status lines, headers and chunks; oversized headers and bodies; deadlines; redirect limit and per-hop checks; a resolver whose answer changes (one lookup, checked address contacted); TLS host name mismatch; HTTP and `CONNECT` proxies with Basic authentication and `noProxyHost`; no address in exception text or causes
- [X] T061 [P] [US3] Unit tests in core/src/test/java/jenkins/plugins/catalog/site/PinnedSignatureVerifierTest.java: correct signer; another site's signer; a certificate issued by the registered CA; expired; SHA-1 only; changed content; verification skipped when `DownloadService.signatureCheck` is off; nothing from the document in the log
- [X] T062 [P] [US3] Integration tests in test/src/test/java/jenkins/plugins/catalog/site/PrivateSiteServiceTest.java: scenarios 1 to 4 and 7; confirmation flow including stale digest and several Stewards in `changedBy`; an administrator's change does not confirm earlier ones; deleted site gives *Source missing* and a new site with the same name inherits nothing; ordering; conversion rebinds entries; declared sites merge by `uid` and a deleted `uid` is refused
- [X] T063 [P] [US3] Isolation test in test/src/test/java/jenkins/plugins/catalog/site/PrivateSiteIsolationTest.java: with private sites registered, the Plugins page, `/updateCenter/api`, core upgrade source, tool installers and warnings are identical to before (FR-014)
- [X] T064 [P] [US3] Token test in test/src/test/java/jenkins/plugins/catalog/site/TokenSecrecyTest.java: distinctive token, all loggers at `ALL`, successful and failing registration, test, refresh, download, cross-origin redirect and metadata echoing the token; search pages, forms, APIs, logs, audit and `$JENKINS_HOME` for the raw and URL-encoded value, and check which hosts received it (scenarios 5 and 6, SC-009)
- [X] T065 [US3] Add the site endpoints to the role table in test/src/test/java/jenkins/plugins/catalog/CatalogAccessTest.java, distinguishing owning and non-owning Stewards, and owners who lost Plugins/Install

### Implementation for User Story 3

**Fetching**

- [X] T066 [P] [US3] Create core/src/main/java/jenkins/plugins/catalog/fetch/AddressPolicy.java with the private-site and source-URL columns of R6
- [X] T067 [P] [US3] Create core/src/main/java/jenkins/plugins/catalog/fetch/FetchException.java: reason code, optional HTTP status and redacted address, never a cause
- [X] T068 [US3] Create core/src/main/java/jenkins/plugins/catalog/fetch/SafeHttpClient.java as in R5: GET only, one lookup per hop, connection to a checked address, TLS with SNI and host name verification, bounded body, at most 5 redirects, proxy support, token attached only to the registered origin (R7). Resolver and policy are injectable from tests only, with no system property (depends on T066, T067, T011)

**Sites**

- [X] T069 [P] [US3] Create core/src/main/java/jenkins/plugins/catalog/site/PrivateSite.java. Field rules in data-model.md: `PrivateSite.uid`, `PrivateSite.displayName`, `PrivateSite.url`, `PrivateSite.certificate`, `PrivateSite.token`, `PrivateSite.tokenParameter`, `PrivateSite.owner`, `PrivateSite.createdAt`, `PrivateSite.state`, `PrivateSite.changedBy`, `PrivateSite.lastFetch`
- [X] T070 [P] [US3] Create core/src/main/java/jenkins/plugins/catalog/site/PinnedSignatureVerifier.java as in R4, honouring `DownloadService.signatureCheck`
- [X] T071 [US3] Extend core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java with private sites and order, merge-on-set by `uid`, and unreadable exported tokens per contracts/configuration.md. Field rules in data-model.md: `PluginCatalogConfiguration.privateSites`, `PluginCatalogConfiguration.siteOrder`, `PluginCatalogConfiguration.deletedSiteIds` (depends on T069)
- [X] T072 [US3] Create core/src/main/java/jenkins/plugins/catalog/site/SiteMetadataStore.java: fetch up to 50 MB, verify, remove the token, stamp and store as in R7; discard on a stamp mismatch; parse per contracts/private-site-metadata.md through a detached `UpdateSite`, dropping ignored sections and skipping invalid plugin items with a count (depends on T068, T070, T069)
- [X] T073 [US3] Extend core/src/main/java/jenkins/plugins/catalog/PluginSource.java and core/src/main/java/jenkins/plugins/catalog/site/SourceRegistry.java with `PRIVATE` sources, site order and refresh of private sites; sites awaiting confirmation offer nothing (depends on T072, T071)
- [X] T074 [US3] Create core/src/main/java/jenkins/plugins/catalog/site/PrivateSiteService.java: register, edit, test, confirm by digest, delete, move, reorder and convert, with the ownership and state rules of data-model.md "PrivateSite". Changing URL or certificate discards metadata and voids approvals on pending requests; an origin change needs the token again; conversion removes the site from `UpdateCenter` and rebinds its entries (depends on T073)
- [X] T075 [US3] Extend core/src/main/java/jenkins/plugins/catalog/window/PluginFileInstaller.java and core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java to download private-site files through `SafeHttpClient` and to re-check site identity and confirmation state at commit, with reasons `SITE_UNAVAILABLE`, `SITE_SIGNATURE` and `SITE_AWAITING_CONFIRMATION` (depends on T073)
- [X] T076 [US3] Extend core/src/main/java/jenkins/plugins/catalog/window/InstallPlanner.java so that an uncatalogued dependency may come from the plugin's own private site only when the Jenkins project's site does not list it, and never from another private site. Add these cases to core/src/test/java/jenkins/plugins/catalog/window/InstallPlannerTest.java (depends on T073)

**Pages**

- [X] T077 [US3] Create core/src/main/java/jenkins/plugins/catalog/site/SitesPage.java and core/src/main/resources/jenkins/plugins/catalog/site/SitesPage/ and core/src/main/resources/jenkins/plugins/catalog/site/PrivateSite/ (list, add, configure, confirm) and route them from core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java: all site endpoints in contracts/http-endpoints.md, token shown only as "A token is saved" with **Replace** and **Remove**, **Test connection** results per FR-013, conversion dialog stating that the site's plugins leave the Plugins page, and a notice while signature checks are disabled (depends on T074)
- [X] T078 [P] [US3] Create src/main/js/pages/plugin-catalog/site-order.js, loaded from index.js: `sortablejs` reordering plus **Move up** and **Move down** with a live-region announcement and kept focus; Vitest in src/test/js/plugin-catalog-site-order.test.js
- [X] T079 [US3] Extend core/src/main/java/jenkins/plugins/catalog/request/ReviewContent.java, core/src/main/java/jenkins/plugins/catalog/request/RequestService.java and the forms in core/src/main/resources/jenkins/plugins/catalog/request/RequestsPage/ and core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/ to offer private sites first in site order, refuse requests and approvals while a site awaits confirmation, and show all warnings for the plugin id (depends on T074)

**Checkpoint**: Quickstart scenarios 3 and 3b pass and the token test finds nothing

---

## Phase 6: User Story 4 - Requesting a plugin that is not on any site (Priority: P2)

**Goal**: A requester pastes a link; everyone sees what it contains, and only the exact file approved can be installed.

**Independent Test**: File requests with a valid plugin link, a login page, a 404 and an internal address, and check each preview.

### Tests for User Story 4

- [X] T080 [P] [US4] Integration tests in test/src/test/java/jenkins/plugins/catalog/fetch/SourcePreviewServiceTest.java: scenarios 1, 2 and 5; choosing from an update site and hashing the chosen file; file changing between preview and hash; 5 MB and 200 MB limits; compressed oversized manifest; restart during a preview gives `FAILED` and can be retried; no cookie, credential or site token sent
- [X] T081 [P] [US4] Integration tests in test/src/test/java/jenkins/plugins/catalog/fetch/SourceUrlRefusalTest.java: direct, redirected and metadata-supplied internal addresses, an unresolvable name, and changing DNS all give the same message at the same delay with no connection made; listed hosts work; through a proxy only listed hosts are fetched (scenario 3)
- [X] T082 [P] [US4] Unit tests in core/src/test/java/jenkins/plugins/catalog/fetch/FetchRateLimiterTest.java: the limit counts new requests, edits and retries per user and frees up over time
- [X] T083 [P] [US4] Integration tests in test/src/test/java/jenkins/plugins/catalog/request/SourceUrlRequestTest.java: approval refused until the preview is `READY`; a new preview with another SHA-256 voids approvals; changed file fails with `FILE_DIFFERS_FROM_APPROVED` (scenario 4); warnings checked by id and version; entry is pinned; refused when an administrator pinned another version; link query shown nowhere; excerpt visible only to those allowed
- [X] T084 [US4] Add `preview`, `choosePlugin` and `retryPreview` to the role table in test/src/test/java/jenkins/plugins/catalog/CatalogAccessTest.java

### Implementation for User Story 4

- [X] T085 [P] [US4] Create core/src/main/java/jenkins/plugins/catalog/request/SourcePreview.java. Field rules in data-model.md: `SourcePreview.state`, `SourcePreview.pluginId`, `SourcePreview.version`, `SourcePreview.requiredCore`, `SourcePreview.dependencies`, `SourcePreview.size`, `SourcePreview.choices`, `SourcePreview.sha256`, `SourcePreview.httpStatus`, `SourcePreview.contentType`, `SourcePreview.excerpt`
- [X] T086 [P] [US4] Extend core/src/main/java/jenkins/plugins/catalog/PluginCatalogConfiguration.java and core/src/main/resources/jenkins/plugins/catalog/PluginCatalogConfiguration/ with the allowed hosts list and its audit event. Field rule in data-model.md: `PluginCatalogConfiguration.allowedSourceHosts`
- [X] T087 [P] [US4] Create core/src/main/java/jenkins/plugins/catalog/fetch/FetchRateLimiter.java: per-user limit of FR-044, keyed with `User.idStrategy()`
- [X] T088 [US4] Extend core/src/main/java/jenkins/plugins/catalog/PluginSource.java and core/src/main/java/jenkins/plugins/catalog/request/PluginRequest.java with `SOURCE_URL` sources (full link as `Secret`, separate display address) and the preview. Field rules in data-model.md: `PluginSource.Identity`, `PluginRequest.preview` (depends on T085)
- [X] T089 [US4] Create core/src/main/java/jenkins/plugins/catalog/fetch/SourcePreviewService.java as in R13 and R6: preview and hash stages on 4 threads with a bounded queue, 20-second overall deadline, DNS capped at 2 seconds, refusals published at a fixed 3 seconds, plugin or update-site recognition (depends on T088, T086, T068, T035)
- [X] T090 [US4] Extend core/src/main/java/jenkins/plugins/catalog/request/RequestService.java and core/src/main/java/jenkins/plugins/catalog/request/ReviewContent.java: start previews when filed or edited, `choosePlugin`, `retryPreview`, forced pin, digests that include the SHA-256, and voiding when the file differs (depends on T089, T087)
- [X] T091 [US4] Extend core/src/main/java/jenkins/plugins/catalog/window/InstallPlanner.java, core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java and core/src/main/java/jenkins/plugins/catalog/window/PluginFileInstaller.java for source-URL files: fetch through `SafeHttpClient` with the source-URL policy and require the approved SHA-256. Uncatalogued dependencies come from the Jenkins project's site (depends on T088, T086)
- [X] T092 [US4] Extend core/src/main/java/jenkins/plugins/catalog/request/RequestsPage.java, core/src/main/resources/jenkins/plugins/catalog/request/RequestsPage/ and core/src/main/resources/jenkins/plugins/catalog/request/PluginRequest/ with the link form, preview panel, plugin choice, retry with 429 when limited, JSON preview state, the "signature not verified" label, and a note when the link has a hidden query (depends on T090)
- [X] T093 [US4] Create src/main/js/pages/plugin-catalog/preview.js, loaded from index.js: poll until a final state, announce changes, enable **Approve** only when ready; Vitest in src/test/js/plugin-catalog-preview.test.js (depends on T092)

**Checkpoint**: Quickstart scenario 4 passes

---

## Phase 7: User Story 5 - Approved plugins stay patched (Priority: P2)

**Goal**: *Latest patch* and *Latest* entries are upgraded automatically at each window. Needs only User Story 1.

**Independent Test**: Publish a patch version and a new minor version on a test site, run windows, and confirm that only the patch is installed.

### Tests for User Story 5

- [X] T094 [P] [US5] Integration tests in test/src/test/java/jenkins/plugins/catalog/window/AutomaticUpgradeTest.java: scenarios 1 to 4; repeated patches do not drift from the approved version; *Latest* follows new minor versions; entries that are not installed are not installed automatically; a queued action for the same plugin takes precedence; records name the policy and window

### Implementation for User Story 5

- [X] T095 [US5] Extend core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java to add automatic upgrades after queued actions, in plugin id order, for installed *Latest patch* and *Latest* entries that have a newer permitted version, with a policy origin and window id (FR-033, FR-049)
- [X] T096 [US5] Show "newer version outside this policy" in core/src/main/java/jenkins/plugins/catalog/CatalogEntryPage.java, core/src/main/resources/jenkins/plugins/catalog/CatalogEntryPage/index.jelly and core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/index.jelly
- [X] T097 [P] [US5] Show the policy and window as the origin of automatic actions in core/src/main/resources/jenkins/plugins/catalog/CatalogQueue/index.jelly, matching `policy` and `window` in contracts/queue-api.md

**Checkpoint**: Quickstart scenario 5 passes

---

## Phase 8: User Story 6 - Rolling back a bad upgrade (Priority: P3)

**Goal**: A Steward restores the previous version at the next window or at once, and the bad version does not return by itself.

**Independent Test**: Upgrade a plugin, roll it back, run another window, and confirm that the bad version does not return.

### Tests for User Story 6

- [X] T098 [P] [US6] Integration tests in test/src/test/java/jenkins/plugins/catalog/window/RollbackTest.java: scenarios 1 to 5; dependents shown and confirmed; more dependents at run time gives `DEPENDENTS_CHANGED`; an automatic plan needing a rolled-back version is blocked; an explicit upgrade clears it; no `.bak` of the bad version remains after rolling back to a listed version; **Roll back now** gives 409 while a window runs
- [X] T099 [P] [US6] Restart test with `RealJenkinsExtension` in test/src/test/java/jenkins/plugins/catalog/window/RollbackRestartTest.java: rollback, restart, another window, bad version still absent
- [X] T100 [US6] Add `rollback` and `rollbackNow` to the role table in test/src/test/java/jenkins/plugins/catalog/CatalogAccessTest.java

### Implementation for User Story 6

- [X] T101 [US6] Extend core/src/main/java/jenkins/plugins/catalog/CatalogEntry.java and core/src/main/java/jenkins/plugins/catalog/window/QueueAction.java for rollback. Field rules in data-model.md: `CatalogEntry.rolledBackVersions`, `QueueAction.rollbackTarget`, `QueueAction.confirmedDependents`
- [X] T102 [US6] Extend core/src/main/java/jenkins/plugins/catalog/window/InstallPlanner.java: rollback targets (kept `.bak`, otherwise what the approved source lists), warning check on the target, affected dependents, and refusal of rolled-back versions in automatic plans (R21) (depends on T101)
- [X] T103 [US6] Extend core/src/main/java/jenkins/plugins/catalog/window/PluginFileInstaller.java to restore a kept file after checking its id and version, and to handle `.bak` as in R21 (depends on T101)
- [X] T104 [US6] Extend core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java with a `ROLLBACK_NOW` run that takes one action and collects no others; record the version rolled back from, and clear it on an explicit upgrade or approved request (depends on T102, T103)
- [X] T105 [US6] Add `rollback` and `rollbackNow` to core/src/main/java/jenkins/plugins/catalog/CatalogEntryPage.java with core/src/main/resources/jenkins/plugins/catalog/CatalogEntryPage/rollback.jelly: version choice, list of affected dependents to confirm, and advisory link on refusal (depends on T104)

**Checkpoint**: Quickstart scenario 6 passes

---

## Phase 9: User Story 7 - Following and auditing what happened (Priority: P3)

**Goal**: Full history, window records and audit pages, kept for 400 days and readable by auditors.

**Independent Test**: Run one full request-to-install cycle and reconstruct it from the queue, history and audit records alone.

### Tests for User Story 7

- [X] T106 [P] [US7] Unit tests in core/src/test/java/jenkins/plugins/catalog/RetentionWorkTest.java with a controllable clock: 399 and 400 days for actions, window runs, closed requests and audit files; requests referred to by an entry or kept action stay (scenario 3)
- [X] T107 [P] [US7] Integration test in test/src/test/java/jenkins/plugins/catalog/AuditTrailTest.java: one full cycle reconstructed from records alone, and every event in contracts/audit-log.md that the completed stories can cause is written exactly once
- [X] T108 [P] [US7] Integration test in test/src/test/java/jenkins/plugins/catalog/AuditorAccessTest.java: with only Overall/Read and Overall/SystemRead every page opens and offers no change control, and direct changes give 403 (scenario 2); queue page and API show the same data (scenario 1)

### Implementation for User Story 7

- [X] T109 [P] [US7] Create core/src/main/java/jenkins/plugins/catalog/RetentionWork.java: daily clean-up per "Retention" in data-model.md, inactive while the catalog is off
- [X] T110 [US7] Extend core/src/main/java/jenkins/plugins/catalog/CatalogQueue.java and core/src/main/resources/jenkins/plugins/catalog/CatalogQueue/index.jelly with history paged by 100, SHA-256 and times for each dependency file, and request links only for viewers who may open them
- [X] T111 [P] [US7] Create core/src/main/java/jenkins/plugins/catalog/window/WindowsPage.java and core/src/main/resources/jenkins/plugins/catalog/window/WindowsPage/index.jelly: trigger, times, refresh result per site, warning data age and staleness, and actions of each run
- [X] T112 [P] [US7] Create core/src/main/java/jenkins/plugins/catalog/AuditPage.java and core/src/main/resources/jenkins/plugins/catalog/AuditPage/index.jelly for Overall/Administer and Overall/SystemRead: paged by 100, newest first, filter by subject and month, reading files as a stream
- [X] T113 [US7] Route the windows and audit pages from core/src/main/java/jenkins/plugins/catalog/PluginCatalog.java and core/src/main/resources/jenkins/plugins/catalog/PluginCatalog/sidepanel.jelly, showing the audit link only to those who may open it, and add both to the role table in test/src/test/java/jenkins/plugins/catalog/CatalogAccessTest.java (depends on T111, T112)

**Checkpoint**: Quickstart scenario 7 passes; all stories are complete

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks across stories and release readiness

- [X] T114 [P] Add a completeness check to test/src/test/java/jenkins/plugins/catalog/CatalogAccessTest.java that finds every web method of the catalog classes by reflection and fails if one is missing from the role table or changes state without `@POST` or `@RequirePOST` (FR-051)
- [X] T115 [P] Extend test/src/test/java/jenkins/plugins/catalog/site/TokenSecrecyTest.java to cover requests, export, windows, history and audit pages, and link queries of source URLs
- [X] T116 [P] Add test/src/test/java/jenkins/plugins/catalog/CatalogScaleTest.java with 500 entries, 20 sites and 400 days of history: catalog and queue pages under 1 second; no request triggers network access while rendering
- [X] T117 Time a window with 40 queued actions on a real controller against SC-007 as in specs/001-plugin-catalog/quickstart.md; fix bottlenecks in core/src/main/java/jenkins/plugins/catalog/window/WindowRunner.java
- [ ] T118 Check all pages with keyboard, screen reader and light and dark contrast against WCAG 2.1 AA (FR-055); fix findings in core/src/main/resources/jenkins/plugins/catalog/ and src/main/scss/pages/_plugin-catalog.scss
- [X] T119 [P] Complete the inline help files in core/src/main/resources/jenkins/plugins/catalog/, covering the trust given with Plugins/Install, the need for two reviewers besides the requester, unsupported NTLM and Digest proxies, refused SHA-1-only metadata, and `jenkins.security.SystemReadPermission`
- [X] T120 Run the regression, front-end and lint commands from specs/001-plugin-catalog/quickstart.md and compare with the baseline from T001; existing tests must pass unmodified, apart from any permission list noted in T005
- [ ] T121 Walk through all scenarios and "Before release" checks in specs/001-plugin-catalog/quickstart.md on a real controller
- [ ] T122 Prepare the security team's review of core/src/main/java/jenkins/plugins/catalog/fetch/, core/src/main/java/jenkins/plugins/catalog/site/ and core/src/main/java/jenkins/plugins/catalog/window/PluginFileInstaller.java using "Security review points" in plan.md, and resolve its findings before US3 and US4 are released

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2 ─► US3 ─► US4 ─┐
                              ├─► US5 ───────────────┼─► US7 ─► Polish
                              └─► US6 ───────────────┘
```

### User Story Dependencies

| Story | Needs | Why |
|---|---|---|
| US1 (P1) | Foundational | – |
| US2 (P1) | US1 | Approval creates entries and queues actions |
| US3 (P2) | US1, US2 | The fork is requested and approved; site changes void approvals |
| US4 (P2) | US2, US3 | Extends requests; uses `SafeHttpClient` (T066 to T068) from US3 |
| US5 (P2) | US1 | Uses the planner and window runner only |
| US6 (P3) | US1 | Scenario 5 also needs US5 to be meaningful |
| US7 (P3) | US1 for windows, queue and audit | Covers requests and sites from whichever stories are done |

If US4 is wanted before US3, move T066, T067 and T068 with their tests (T059, T060) and the test site (T058) ahead of it.

### Within Each User Story

- Tests first, then models, services, pages and scripts
- Add rows to `CatalogAccessTest` in the same change as the endpoints they cover
- `InstallPlanner`, `WindowRunner`, `PluginFileInstaller` and `PluginCatalogConfiguration` are extended by several stories. When stories run in parallel, merge changes to these files one at a time

### Parallel Opportunities

- **Setup**: T002, T003 and T004
- **Foundational**: the four test tasks; then T009, T010, T011 and T012
- **Stories**: after US1, one person can take US2 and then US3 and US4, while another takes US5 and then US6
- **Within stories**: every group of test tasks marked [P], and the examples below

---

## Parallel Examples

```text
US1  tests:  T016 T017 T018 T019 T020 T021 T022 T023
     code:   T024 T025 T027 T028 T033 T035 T037 (after their types exist)
US2  tests:  T043 T044 T045 T046
     code:   T055 alongside T051 (after T049)
US3  tests:  after T058: T059 T060 T061 T062 T063 T064
     code:   T066 T067 T069 T070, later T078 alongside T077
US4  tests:  T080 T081 T082 T083
     code:   T085 T086 T087
US5  code:   T097 alongside T095
US6  tests:  T098 T099
     code:   T102 and T103 (after T101)
US7  tests:  T106 T107 T108
     code:   T109 T111 T112
```

---

## Requirement Coverage

| Requirements | Implemented by | Main tests |
|---|---|---|
| FR-001 | T014, T015 | T006 |
| FR-002 to FR-005 | T025, T026, T030, T032, T041, T042 | T016, T019 |
| FR-006 | T024, T031, T034, T073 | T017, T062 |
| FR-007 to FR-013, FR-015 | T069, T070, T074, T077, T078 | T061, T062, T065 |
| FR-014 | T071, T072 | T063 |
| FR-016 to FR-018 | T011, T068, T071, T072, T077 | T008, T064, T115 |
| FR-019 | T011, T055, T056, T092 | T044, T046 |
| FR-020 | T066, T068 | T059, T060 |
| FR-021 to FR-027, FR-030 | T049, T052, T053, T055, T056 | T043, T045, T046 |
| FR-028, FR-029 | T051, T053, T054, T090 | T045, T083 |
| FR-031 to FR-033 | T030, T038, T039, T040, T042, T095 | T020, T094 |
| FR-034, FR-037 | T034, T051, T076 | T017, T020 |
| FR-035 | T033, T034, T038, T102 | T020, T083, T098 |
| FR-036 | T035, T036, T075, T091 | T018, T083 |
| FR-038 | T037, T038 | T020, T023 |
| FR-039 to FR-043 | T085, T086, T089, T090, T091, T092 | T080, T081, T083 |
| FR-044 | T087, T090 | T082 |
| FR-045, FR-046 | T101, T102, T103, T104, T105 | T098, T099 |
| FR-047, FR-048 | T040, T109, T110 | T106, T108 |
| FR-049, FR-050 | T013, T036, T112 | T007, T107 |
| FR-051 to FR-053 | T009, every page task | T005, T022, T108, T114 |
| FR-054 | T036 (through `UpdateSite.connect`), T068 | T060, T081 |
| FR-055 | T002, T078, T118 | T118 |
| FR-056 | T014, T030, T071, T086 | T019, T062 |
| FR-057 | T070, T056, T077 | T061, T046 |

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Setup and Foundational
2. Complete User Story 1
3. **Stop and validate** with quickstart scenarios 0 and 1
4. This already removes the need to hand out Overall/Administer for installs. The feature is off by default, so it can be merged

### Incremental Delivery

1. US1: delegated installs (MVP)
2. US2: requests with two approvals. US1 and US2 are both P1 and together form the first complete release
3. US5: automatic patches; small, and can ship before US3
4. US3, then US4: do not release either before the security review (T122)
5. US6 and US7: rollback, then full history and audit
6. Polish. Run T114 and T115 as soon as US4 is complete instead of waiting for the end

---

## Notes

- Commit after each task or logical group, and stop at any checkpoint to validate the story
- The nine PRD differences listed in spec.md still await product confirmation. They are isolated in `RequestService` and `InstallPlanner`
- Out of scope here: configuration-as-code support in its own plugin, and the guides written by Docs
