# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan (Testing, Constitution Check) and quickstart.md (section 4) name unit tests in `core/src/test/java/jenkins/share/` and JenkinsRule integration tests in `test/src/test/java/jenkins/share/`. Those are the explicit test requirements, so test tasks come first within each story.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Field citations**: Where a task implements a constrained field, it cites the canonical definition as `data-model.md` `Entity.field`. The task does not restate the constraint unless it adds to or narrows it.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Include exact file paths in descriptions

## Path Conventions

Jenkins core layout, as in plan.md "Source Code":

- Core Java: `core/src/main/java/jenkins/share/`, `core/src/main/java/hudson/`
- Jelly and resources: `core/src/main/resources/jenkins/share/`
- Unit tests: `core/src/test/java/jenkins/share/`
- Integration tests: `test/src/test/java/jenkins/share/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Baseline and package skeleton

- [ ] T001 Confirm the unmodified tree builds before changes: `mvn -am -pl war,bom -Pquick-build clean install` (quickstart.md section 2)
- [ ] T002 [P] Create package Javadoc stubs in `core/src/main/java/jenkins/share/package-info.java`, `core/src/main/java/jenkins/share/delivery/package-info.java` and `core/src/main/java/jenkins/share/audit/package-info.java`
- [ ] T003 [P] Create the English message source `core/src/main/resources/jenkins/share/Messages.properties` with an empty key set; each story adds its keys (research.md R-14)
- [ ] T004 [P] Create test package stubs `core/src/test/java/jenkins/share/package-info.java` and `test/src/test/java/jenkins/share/package-info.java`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Core model, storage, policy and audit that every user story uses. MUST complete before any user story.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T005 Add the `Run.SHARE` permission to `core/src/main/java/hudson/model/Run.java`: add it to `Run.PERMISSIONS`, implied by `Item.READ`, removable by administrators through the matrix (research.md R-3)
- [ ] T006 [P] Create the `ShareSection` enum in `core/src/main/java/jenkins/share/ShareSection.java` with CONSOLE, TESTS, ARTIFACTS, RELATED_BUILDS and RERUN, with SUMMARY always included and not switchable. Implement applicability per data-model.md `ShareLink.sections`: Tests needs test results, Artifacts needs at least one archived file, Re-run needs a job that is not disabled and is buildable, Related builds needs an upstream or downstream build (`RelatedBuilds.hasRelated`, added in T077). Give each section the one-line plain-language explanation required by FR-046.
- [ ] T007 [P] Create the `ShareLink` model in `core/src/main/java/jenkins/share/ShareLink.java` with every field from data-model.md section 1 and its XML element name. Constrained fields to honour: data-model.md `ShareLink.id` (43-character base64url from `SecureRandom`, unique controller-wide), `ShareLink.label` (1 to 200 characters, trimmed), `ShareLink.sections` (set of ShareSection, SUMMARY implicit), `ShareLink.expiresAt` (null only for kept builds), `ShareLink.downloadLimit` (null, or 1, 3, 5 or 10), `ShareLink.downloadsUsed` (increases only when a file is fully delivered).
- [ ] T008 [P] Create the `ShareDelivery` model in `core/src/main/java/jenkins/share/delivery/ShareDelivery.java` per data-model.md section 3. Enums and fields to implement: data-model.md `ShareDelivery.channel` (EMAIL only when a sender is installed), `ShareDelivery.trigger` (WHEN_FINISHED only while the build runs), `ShareDelivery.status` (PENDING, DELIVERED, FAILED, GAVE_UP), `ShareDelivery.attempts` (no response bodies stored), `ShareDelivery.destination` (webhook URL held as `Secret`; email addresses removed with the link).
- [ ] T009 Create `ShareLinksConfiguration` in `core/src/main/java/jenkins/share/ShareLinksConfiguration.java` as a `GlobalConfiguration`, persisted to `$JENKINS_HOME/shared-links/settings.xml`. Implement data-model.md `SharingSettings.maxLifetimeDays` (1 to 180, default 30), `SharingSettings.sectionEnabled` (one switch per ShareSection, all on by default) and `SharingSettings.folderSharingDisabled` (set of folder full names). Depends on T006.
- [ ] T010 Create the feature switch `core/src/main/java/jenkins/share/ShareLinks.java`: enabled resolves from the `jenkins.share.ShareLinks.enabled` system property through `SystemProperties` when set, otherwise from data-model.md `SharingSettings.enabled` (off on upgraded controllers; on for new installations from 2.545, decided with `InstallUtil` `NEW_INSTALL_VERSION` and `getLastExecVersion()`, research.md R-9). Also provide the sharing-allowed check for a job's flag and every ancestor folder. Depends on T009.
- [ ] T011 Create `ShareLinkStore` in `core/src/main/java/jenkins/share/ShareLinkStore.java`: per-build `shared-links.xml` through `XmlFile`, and the controller index `$JENKINS_HOME/shared-links/index.xml` mapping link id to job full name and build number (data-model.md `ShareIndex`). Rebuild the index from build directories when it is missing. Synchronize updates. Depends on T007.
- [ ] T012 [P] Create the audit surface: `core/src/main/java/jenkins/share/audit/ShareLinkAuditEvent.java` (value object), `core/src/main/java/jenkins/share/audit/ShareLinkAuditListener.java` (ExtensionPoint with `onEvent`), and an emitter that writes one INFO line per event to logger `jenkins.share.audit` in the format in contracts/audit-events.md, calls every listener, and logs listener exceptions without failing the action. Never log a webhook URL or an email address.
- [ ] T013 Create `ShareLinkService` in `core/src/main/java/jenkins/share/ShareLinkService.java`: the single create path used by the dialog, HTTP and CLI. Validate: label required (data-model.md `ShareLink.label`); lifetime of 1, 7, 14 or 30 days, or a custom instant no later than the current maximum counted from now (FR-002); sections enabled controller-wide and applicable (`ShareLink.sections`); download limit as in `ShareLink.downloadLimit`. Set `ShareLink.expiresAt` no later than the maximum, generate the id, and emit CREATED. Expose a package-private `java.time.Clock` setter for tests. Depends on T007, T009, T010, T011, T012.
- [ ] T014 Add the derived-state check to `ShareLinkService.java`: LIVE, GONE or NOT_FOUND as in data-model.md section 1 "Derived state". GONE covers revoked, expired (checked against `ShareLink.expiresAt` at read time, clamped to the current maximum, SC-004), controller switch off, sharing not allowed for the job or a folder, and a missing build. An unknown id is NOT_FOUND. Emit EXPIRED the first time a request sees an expired link. Depends on T013.
- [ ] T015 Create `ShareLinkListeners` in `core/src/main/java/jenkins/share/ShareLinkListeners.java`: `RunListener.onDeleted` removes the build's links and index entries; `ItemListener.onDeleted` removes the job's links; `ItemListener.onRenamed` and `onLocationChanged` update `ShareLink.jobFullName` and the index so links keep working (FR-043). Depends on T011.

**Checkpoint**: Foundation ready. User story implementation can now begin in parallel.

---

## Phase 3: User Story 1 - Share a build with an outsider through a link (Priority: P1) 🎯 MVP

**Goal**: A sharer with Run/Share creates a link with a label and sections; a holder with no account opens it and sees Summary plus the chosen sections, and nothing else.

**Independent Test**: As a user with Run/Share, create a link with only Console selected. Open it in a browser with no session. Confirm Summary and Console are visible, that Tests, Artifacts, Related builds and Re-run are absent, and that other jobs and builds cannot be reached through its address.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests first and ensure they fail before implementation**

- [ ] T016 [P] [US1] Unit test creation validation in `core/src/test/java/jenkins/share/ShareLinkServiceValidationTest.java`: label bounds, lifetime choices, custom instant beyond the maximum rejected, section applicability and controller switch
- [ ] T017 [P] [US1] Unit test index round trip and rebuild from build directories in `core/src/test/java/jenkins/share/ShareLinkStoreTest.java`
- [ ] T018 [P] [US1] Integration test in `test/src/test/java/jenkins/share/ShareLinkHolderAccessTest.java`: a Console-only link opens with no session and no login prompt, sidebar, breadcrumb or search box; Tests, Artifacts, Related builds and Re-run are absent; other builds and jobs are not reachable; an unknown id returns the same not-found response as any other unknown path (FR-037, FR-039, FR-040, SC-002)
- [ ] T019 [P] [US1] Integration test in `test/src/test/java/jenkins/share/ShareLinkCreateTest.java`: the HTTP create and the CLI create return the same result as the service rules, including a 400 for a lifetime beyond the maximum (FR-004)

### Implementation for User Story 1

- [ ] T020 [US1] Create `ShareRunAction` in `core/src/main/java/jenkins/share/ShareRunAction.java` as a `TransientBuildActionFactory`: the Share action in the build sidebar and overflow menu for users with `Run.SHARE` (FR-001). Depends on T005, T013.
- [ ] T021 [US1] Implement POST `<build URL>/share/links` in `ShareRunAction.java` per contracts/sharer-api-and-cli.md: body mirrors the dialog, 201 with id, url and expiresAt, 400 naming the field, 403 without `Run.SHARE`, 409 when the feature or a section is off. The address uses the root URL or the resource domain (FR-003). Depends on T020.
- [ ] T022 [US1] Create the share dialog `core/src/main/resources/jenkins/share/ShareRunAction/index.jelly`: required label; section checkboxes with Summary always included, a one-line explanation per section, and greyed-out sections that do not apply (FR-046); lifetime choices 1, 7, 14, 30 or a custom date capped at the maximum (`ShareLink.expiresAt`); the created address with a Copy button (FR-003). Depends on T021.
- [ ] T023 [P] [US1] Create `ShareLinkRootAction` in `core/src/main/java/jenkins/share/ShareLinkRootAction.java`: an `UnprotectedRootAction` with URL name `share`, dispatching by hand. Each request resolves the id through the store and then the derived state (T014). Every response sends `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex` and a restrictive Content-Security-Policy. Unknown ids return 404. Depends on T014.
- [ ] T024 [US1] Create `ShareLinkPageRenderer` in `core/src/main/java/jenkins/share/ShareLinkPageRenderer.java`: the Summary model (job display name, build display name and number, result, start time, duration, description, causes) and the Console section (`ConsoleNote` annotations removed, HTML-escaped, read through the large-text APIs). Include only the sections the link includes (FR-049). Depends on T023.
- [ ] T025 [US1] Create the holder page `core/src/main/resources/jenkins/share/ShareLinkRootAction/index.jelly`: a standalone read-only page with no login prompt, sidebar, breadcrumb or search box (FR-006), showing Summary and then each included section (contracts/holder-web.md). Depends on T024.
- [ ] T026 [US1] Implement GET `/share/<id>/api/json` in `ShareLinkRootAction.java`: the same model and access rules as the page (FR-008), with keys `summary`, `console`, `tests`, `artifacts`, `relatedBuilds`, `rerun`, each present only when included. Depends on T024.
- [ ] T027 [US1] Implement GET `/share/<id>/console?start=<offset>` in `ShareLinkRootAction.java`: returns console text from the offset, `410` once the build has finished, and is available only when CONSOLE is included. Create `core/src/main/resources/jenkins/share/ShareLinkRootAction/refresh.js`, which refreshes every 5 seconds for running builds only, so finished builds carry no script (FR-007). Depends on T024, T025.
- [ ] T028 [US1] Add the English dialog and holder-page strings to `core/src/main/resources/jenkins/share/Messages.properties` and use the generated `Messages` class in the Java and Jelly code (FR-050). Depends on T003, T022, T025.
- [ ] T029 [P] [US1] Create `CreateShareLinkCommand` in `core/src/main/java/hudson/cli/CreateShareLinkCommand.java` as a `CLICommand`: `create-share-link JOB BUILD --label TEXT --sections LIST --days N | --until INSTANT --format json`. Exit 0 with the address on stdout; non-zero with the validation message on stderr (contracts/sharer-api-and-cli.md). Depends on T013. The download-limit, email, webhook and when-finished options are added in T072.

**Checkpoint**: User Story 1 is fully functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Every link expires and can be stopped immediately (Priority: P1)

**Goal**: Each link has an expiry no later than the maximum. Revoking, expiry, and sharing turned off for a job or folder each make the link return "gone" on the next request.

**Independent Test**: Create a link with a 1-day lifetime; confirm it works, move the clock past expiry, and confirm "gone". Revoke a live link and confirm the next request fails. Disable the sharer's account and confirm the link still works until expiry.

### Tests for User Story 2 ⚠️

- [ ] T030 [P] [US2] Unit test expiry rules in `core/src/test/java/jenkins/share/ShareLinkExpiryTest.java`: lifetime choices, custom instant clamped to the maximum, extend only for live links with the new expiry no later than the maximum from today, read-time clamp after the maximum is lowered, and no expiry for a kept build
- [ ] T031 [P] [US2] Integration test in `test/src/test/java/jenkins/share/ShareLinkExpiryRevocationTest.java`: revoke returns 410 on the next request with revoker and time; expiry returns 410 after the test clock advances; job sharing off returns 410 and restores when turned on; a disabled sharer leaves the link working until expiry (SC-003, SC-004, FR-038)

### Implementation for User Story 2

- [ ] T032 [US2] Add the gone and not-found pages to `ShareLinkRootAction.java` and create `core/src/main/resources/jenkins/share/ShareLinkRootAction/gone.jelly`: a short explanatory 410 page for revoked, expired, sharing-off and controller-off links that never shows build content (FR-034, FR-035). Depends on T014, T023.
- [ ] T033 [US2] Implement POST `<build URL>/share/links/<id>/revoke` in `ShareRunAction.java`: the sharer may revoke their own links; sets `ShareLink.revokedAt` and `ShareLink.revokedBy`; returns 200 with both; emits REVOKED. The dialog states that delivered messages cannot be recalled (spec Assumptions). Depends on T012, T020.
- [ ] T034 [US2] Implement POST `<build URL>/share/links/<id>/extend` in `ShareRunAction.java`: sharer only for now; live links only, with 409 "use Share again" for an expired link; the new expiry is no later than the maximum counted from today (`ShareLink.expiresAt`); sets `ShareLink.extendedAt`; emits EXTENDED. Depends on T013, T020.
- [ ] T035 [US2] Implement keep-forever handling in `ShareLinkService.java`: when `Run.isKeepLog()` is true, `ShareLink.expiresAt` is null (FR-033). On the first request after the build is unmarked, set `ShareLink.expiresAt` to that moment plus the maximum (research.md R-13). Depends on T013, T014.
- [ ] T036 [P] [US2] Create `ShareJobProperty` in `core/src/main/java/jenkins/share/ShareJobProperty.java` (a `JobProperty` with `sharingDisabled`, default false, stored in the job's `config.xml`) and `core/src/main/resources/jenkins/share/ShareJobProperty/config.jelly` with the checkbox "Don't allow sharing builds of this job", editable with Item.CONFIGURE (FR-036). Emit SHARING_DISABLED when the flag turns sharing off. Depends on T010, T012.
- [ ] T037 [P] [US2] Create `ShareFolderAction` in `core/src/main/java/jenkins/share/ShareFolderAction.java` for the folder "Shared links" page with "Don't allow sharing builds in this folder", applying to the folder and everything under it. The flag is stored in data-model.md `SharingSettings.folderSharingDisabled`, keyed by folder full name. Attach it through `TransientActionFactory` to folder items after checking the hook in this core version, because core has no folder type (research.md R-12). Record the outcome in research.md R-12. Requires Item.CONFIGURE. Depends on T009. This file is not in plan.md's structure; it is needed by contracts/admin-and-job-settings.md.
- [ ] T038 [US2] Create `core/src/main/resources/jenkins/share/ShareFolderAction/index.jelly` for the folder page from T037, and make its save emit SHARING_DISABLED when the flag turns sharing off. Depends on T037, T012.

**Checkpoint**: User Stories 1 and 2 both work independently.

---

## Phase 5: User Story 3 - Holder downloads shared artifacts, with an optional download limit (Priority: P2)

**Goal**: With Artifacts on, the holder sees the archived files and downloads them under original names. Resumed downloads count once. A limit of 1, 3, 5 or 10 can be set.

**Independent Test**: Create a link with Artifacts and a limit of 3. Interrupt a large download and resume it with a range request. Confirm one download is counted. Then complete two more downloads and confirm the fourth attempt shows the limit message.

### Tests for User Story 3 ⚠️

- [ ] T039 [P] [US3] Unit test byte-range parsing in `core/src/test/java/jenkins/share/ShareDownloadRangeTest.java`: `bytes=a-b` and `bytes=a-` accepted; start beyond the end and malformed ranges return 416 and count nothing (FR-014, edge cases)
- [ ] T040 [P] [US3] Unit test download counting in `core/src/test/java/jenkins/share/ShareDownloadCountingTest.java`: an interrupted download resumed from the expected offset counts once; an interrupted download never resumed counts nothing; a complete re-download counts again; two concurrent downloads of one file count once; the limit refuses only new downloads (FR-016, FR-017, SC-006)
- [ ] T041 [P] [US3] Integration test in `test/src/test/java/jenkins/share/ShareArtifactDownloadTest.java`: original file name in Content-Disposition; resume with a range request; limit of 3 with the fourth refused by the exact message; Console and Tests still work afterwards (US3 scenarios 1 to 4)

### Implementation for User Story 3

- [ ] T042 [US3] Create `ShareDownloads` in `core/src/main/java/jenkins/share/ShareDownloads.java`: serves `/share/<id>/artifact/<relative path>` only for paths in the build's archive, read through `Run.getArtifactManager().root()` and `VirtualFile.child()`. Refuse `..` and absolute paths. Return 200 with `Content-Disposition` carrying the original name, 206 with `Content-Range` for a valid range, and 416 for an invalid one (FR-014). Add the route to `ShareLinkRootAction.java`. Depends on T023.
- [ ] T043 [US3] Add in-memory partial-download tracking to `ShareDownloads.java`, keyed by link id and file path, with a one-hour idle expiry. A request that continues from the expected offset belongs to the same download. Increment `ShareLink.downloadsUsed` once the file's last byte is delivered, and let a later complete download count again (FR-016). Cite data-model.md `PartialDownload.nextOffset`, `PartialDownload.lastSeen`, `PartialDownload.counted`, and `ShareLink.downloadsUsed`. Depends on T042, T011.
- [ ] T044 [US3] Enforce the download limit in `ShareDownloads.java`: refuse a new download when `ShareLink.downloadsUsed` has reached `ShareLink.downloadLimit`, with 403 and "This link's downloads have been used. Ask the sender for a new link." A download already in progress may finish. Emit DOWNLOAD_LIMIT_REACHED. Other sections keep working (FR-017). Depends on T043.
- [ ] T045 [US3] Add the Artifacts section to `ShareLinkPageRenderer.java`: archived files with original names and sizes, each linking to its download route; shown only when included (FR-049). Depends on T024, T042.
- [ ] T046 [US3] Add the download-limit choice (unlimited by default, or 1, 3, 5, 10) to `core/src/main/resources/jenkins/share/ShareRunAction/index.jelly`, and pass it through `ShareLinkService` when ARTIFACTS is included. Cite data-model.md `ShareLink.downloadLimit`. Depends on T013, T022.

**Checkpoint**: User Stories 1, 2 and 3 work independently.

---

## Phase 6: User Story 4 - Manage links: sharer, job owner and administrator views (Priority: P2)

**Goal**: Sharers see and manage their build's links. Job owners see a Shared links tab and can revoke any of the job's links. Administrators see every link, filter it, and revoke in bulk.

**Independent Test**: Create three links from two sharers on two jobs. Confirm each build page lists only its own links, the job's Shared links tab lists the job's links with Revoke, and the administrator page lists all three with working filters and bulk revoke.

### Tests for User Story 4 ⚠️

- [ ] T047 [P] [US4] Integration test in `test/src/test/java/jenkins/share/ShareLinkManagementTest.java`: the build page lists only that build's live links; Share again creates a new link with a new label and leaves the original unchanged; the job owner's Shared links tab lists the job's links with Revoke; the administrator page lists all links with working filters and bulk revoke; a user who is neither sharer, owner nor administrator sees no Revoke or Extend and gets 403 (FR-027 to FR-030)

### Implementation for User Story 4

- [ ] T048 [US4] Add GET `<build URL>/share/links` to `ShareRunAction.java` (Run.SHARE) returning label, sections, sharerName, expiresAt, downloadsUsed, downloadLimit, viewCount and deliveries, and show the list on the build page in `ShareRunAction/index.jelly` (FR-027). Live links only, plus failed deliveries. Depends on T020.
- [ ] T049 [US4] Implement POST `<build URL>/share/links/<id>/share-again` in `ShareRunAction.java`: a new link to the same build with a new label and the same or new settings; the original is unchanged; emits SHARED_AGAIN; also allowed for expired links. Add the Share again control to the view. Depends on T013, T020.
- [ ] T050 [US4] Extend the authorization in `ShareLinkService.java` and `ShareRunAction.java`: revoke is allowed for the sharer, for Item.CONFIGURE on the link's job, and for Jenkins.ADMINISTER; extend is allowed for the sharer, Item.CONFIGURE or Jenkins.ADMINISTER; others get 403. Depends on T033, T034.
- [ ] T051 [US4] Hide Revoke and Extend controls in `ShareRunAction/index.jelly` from users who are not the sharer, a job owner or an administrator (US4 scenario 5). Depends on T048, T050.
- [ ] T052 [P] [US4] Create `ShareJobAction` in `core/src/main/java/jenkins/share/ShareJobAction.java` as a `TransientActionFactory<Job>` adding the Shared links tab for Item.CONFIGURE, listing the job's live links with a Revoke action on each (FR-028). Create `core/src/main/resources/jenkins/share/ShareJobAction/index.jelly`. Depends on T011, T012.
- [ ] T053 [P] [US4] Create `ShareLinksManagementLink` in `core/src/main/java/jenkins/share/ShareLinksManagementLink.java` as a `ManagementLink` titled "Shared Build Links" for Jenkins.ADMINISTER, listing every link with label, job, build, sections, sharer, expiry, downloads used and state, with filters for job full name (contains), sharer and expiry (FR-029). Create `core/src/main/resources/jenkins/share/ShareLinksManagementLink/index.jelly`. Depends on T011.
- [ ] T054 [US4] Implement bulk revoke POST `/manage/share-links/revoke` in `ShareLinksManagementLink.java`: form field `ids` as a list; the result lists the revoked links and the ones already revoked or expired; emits REVOKED per link (contracts/admin-and-job-settings.md). Depends on T053, T033.
- [ ] T055 [US4] Implement the job-tab revoke action in `ShareJobAction.java` (Item.CONFIGURE), using the revoke path from T050. Depends on T052, T050.
- [ ] T056 [US4] Count holder views per link: increment `ShareLink.viewCount` on each holder page view, persisted through `ShareLinkStore` (FR-042). Depends on T023, T011.

**Checkpoint**: User Stories 1 to 4 work independently.

---

## Phase 7: User Story 5 - Deliver the link by email or chat (Priority: P2)

**Goal**: The sharer can send the link to a chat webhook (Slack, Teams, Mattermost, Google Chat) or to email. Send test shows the service's response. A running build can deliver once when it finishes. Failed deliveries retry at 1, 5 and 15 minutes.

**Independent Test**: Configure a chat webhook and press Send test; confirm the sample appears in the channel and the dialog shows the status and body. Use an invalid URL and confirm the service's error text. Create a link on a running build with Send when finished and confirm one message after completion.

### Tests for User Story 5 ⚠️

- [ ] T057 [P] [US5] Unit test in `core/src/test/java/jenkins/share/delivery/ChatWebhookClientTest.java`: the Slack, Teams, Mattermost and Google Chat payloads each carry the label, build, result and link (FR-022)
- [ ] T058 [P] [US5] Unit test in `core/src/test/java/jenkins/share/delivery/DeliveryRetryTest.java`: retries at 1, 5 and 15 minutes after the failure; GAVE_UP after the third retry (FR-026)
- [ ] T059 [P] [US5] Integration test in `test/src/test/java/jenkins/share/ShareDeliveryTest.java`: Send test shows the status and body exactly as returned; an invalid URL shows the error; a redirect reports the final response; a 30-second timeout is reported; Send when finished posts once after completion including aborted builds; Email is unavailable with a reason when no sender is installed; the webhook history keeps five URLs (FR-023 to FR-026, SC-010)

### Implementation for User Story 5

- [ ] T060 [US5] Create `ChatWebhookClient` in `core/src/main/java/jenkins/share/delivery/ChatWebhookClient.java`: builds the message for each service and posts through `ProxyConfiguration.open(url)` with a 30-second timeout. Follows redirects and reports the final status and body. Never logs the full webhook URL. Cite data-model.md `ShareDelivery.channel`. Depends on T008.
- [ ] T061 [US5] Implement POST `<build URL>/share/webhook-test` in `ShareRunAction.java` (Run.SHARE, crumb): posts a sample message immediately and returns `{status, body}`, or `{error}` on timeout or connection failure. Nothing is stored (FR-023, SC-010). Depends on T020, T060.
- [ ] T062 [P] [US5] Create the `ShareEmailSender` ExtensionPoint in `core/src/main/java/jenkins/share/delivery/ShareEmailSender.java`. Email is offered only when an implementation is installed; otherwise the dialog disables it and says why (US5 scenario 6). Cite data-model.md `ShareDelivery.channel`. Depends on T008.
- [ ] T063 [US5] Create `DeliveryScheduler` in `core/src/main/java/jenkins/share/delivery/DeliveryScheduler.java`: retries at 1, 5 and 15 minutes after a failure on `jenkins.util.Timer`. Attempts record time, HTTP status and error, never a response body. Status is FAILED while retries remain and GAVE_UP after the third. Reschedules from the persisted records at startup. Cite data-model.md `ShareDelivery.status`, `ShareDelivery.attempts`. Depends on T060, T062, T008.
- [ ] T064 [US5] Create deliveries in `ShareLinkService.java`: trigger NOW, or WHEN_FINISHED only for a running build (FR-025). Store email addresses with the link. Cite data-model.md `ShareDelivery.trigger`, `ShareDelivery.destination`. Depends on T013, T063.
- [ ] T065 [US5] Extend `ShareLinkListeners.java` with `RunListener.onCompleted`: post the build's pending WHEN_FINISHED deliveries once, after completion, for any result including aborted (FR-025, spec Assumptions). Cite data-model.md `ShareDelivery.trigger`, `ShareDelivery.status`. Depends on T064, T015.
- [ ] T066 [P] [US5] Create `WebhookHistory` in `core/src/main/java/jenkins/share/delivery/WebhookHistory.java` as a `UserProperty` holding the recent webhook URLs as `Secret` values. Cite data-model.md `WebhookHistory.recentWebhooks` (at most five, no duplicates, most recent first). Expose GET `<user URL>/share/webhooks` to the caller only (FR-024). Depends on T008.
- [ ] T067 [US5] Add the delivery section to `ShareRunAction/index.jelly`: channel choice (Email, Slack, Teams, Mattermost, Google Chat), with Email disabled and its reason shown when no sender exists; webhook URL with a dropdown of the last five; Send test; Send when finished, shown only for running builds. Depends on T022, T061, T066, T062.
- [ ] T068 [US5] Show delivery status and failures on the build's link list in `ShareRunAction` and its view (FR-026). Cite data-model.md `ShareDelivery.status`. Depends on T048, T063.
- [ ] T069 [US5] Emit DELIVERY_SENT, DELIVERY_FAILED and DELIVERY_GAVE_UP from `DeliveryScheduler.java`, with channel and status as detail and never a webhook URL (contracts/audit-events.md). Depends on T012, T063.
- [ ] T070 [US5] Extend the link list's delivery info in `ShareRunAction.java` so the failure reason is shown on the list (FR-026). Depends on T068.
- [ ] T071 [US5] Add the delivery strings to `Messages.properties`. Depends on T028, T067.
- [ ] T072 [US5] Add `--email`, `--webhook SERVICE=URL` and `--when-finished` to `CreateShareLinkCommand.java` (contracts/sharer-api-and-cli.md). Depends on T029, T064.

**Checkpoint**: User Stories 1 to 5 work independently.

---

## Phase 8: User Story 6 - Follow related builds through the chain (Priority: P3)

**Goal**: With Related builds on, the holder sees the upstream chain and downstream builds, including ones scheduled after the link was created. Each related build has its own page under the link.

**Independent Test**: Build a three-stage chain (release, compliance scan, deploy). Share the release build with Related builds on. Confirm the link lists the scan and the deploy, that a deploy scheduled after the link was created appears, and that the scan's page lists the deploy in its own Related builds.

### Tests for User Story 6 ⚠️

- [ ] T073 [P] [US6] Unit test in `core/src/test/java/jenkins/share/RelatedBuildsTest.java`: the recursive upstream walk with a depth limit and cycle detection; downstream builds from the index; builds in a job that disallows sharing are excluded
- [ ] T074 [P] [US6] Integration test in `test/src/test/java/jenkins/share/ShareRelatedBuildsTest.java`: the release, scan and deploy chain; a deploy started after link creation appears on reload; the scan page at its job-full-name and number address shows Summary, Console and Tests only, with its own Related builds list; a job with sharing off is not listed or reachable; Related off shows nothing (FR-009 to FR-013)

### Implementation for User Story 6

- [ ] T075 [US6] Create `ShareRelationIndex` in `core/src/main/java/jenkins/share/ShareRelationIndex.java`: `RunListener.onStarted` records a RelationEdge for each run with an `UpstreamCause` in `$JENKINS_HOME/shared-links/relations.xml`, with a one-time background backfill on the first start after upgrade. Cite data-model.md `RelationEdge.upstreamJobFullName`, `RelationEdge.downstreamBuildNumber`, `RelationEdge.startedAt`. Depends on T011.
- [ ] T076 [US6] Extend `ShareLinkListeners.java`: delete relation edges when either build is deleted, delete job edges on `ItemListener.onDeleted`, and update job names on `onRenamed` and `onLocationChanged`. Cite data-model.md `RelationEdge.upstreamJobFullName`. Depends on T075, T015.
- [ ] T077 [P] [US6] Create `RelatedBuilds` in `core/src/main/java/jenkins/share/RelatedBuilds.java`: the upstream walk through `Cause.UpstreamCause` and `getUpstreamRun()`, recursive with a depth limit and cycle detection; downstream builds from `ShareRelationIndex` at page-open time (FR-013); lists only builds whose job allows sharing; provides `hasRelated` for ShareSection applicability. Cite data-model.md `RelatedBuild.relation` (UPSTREAM or DOWNSTREAM). Depends on T075, T010.
- [ ] T078 [US6] Add the related-build route `/share/<id>/related/<job full name>/<number>/` to `ShareLinkRootAction.java`: checks the link's relation and the job's sharing flags before reading anything; 404 when not related or not allowed; 410 when not LIVE; shows Summary, Console and Tests only (FR-010, FR-011). Depends on T077, T023, T024.
- [ ] T079 [US6] Add the Related builds section to `ShareLinkPageRenderer.java`: the upstream chain, then downstream builds, each with job full name, build number and result (FR-009). Related pages get their own Related builds list (FR-012) and omit artifacts, download limits and Run again (FR-011). Depends on T077, T024.
- [ ] T080 [P] [US6] Create `core/src/main/resources/jenkins/share/ShareLinkRootAction/related.jelly` for the related page from T078. Depends on T078.

**Checkpoint**: User Stories 1 to 6 work independently.

---

## Phase 9: User Story 7 - Run the build again with changed parameters (Priority: P3)

**Goal**: With Re-run on, the holder can change string and choice parameters and press Run again. The new build records the link as its cause, and the holder's page follows its progress.

**Independent Test**: Share a build with string, choice and boolean parameters and Re-run on. Change the string and choice, press Run again, and confirm a new build starts with the changed values and the boolean unchanged. Confirm the cause shows the link label and sharer, and that the holder's page shows the new build's number and result.

### Tests for User Story 7 ⚠️

- [ ] T081 [P] [US7] Unit test in `core/src/test/java/jenkins/share/ShareRerunValidationTest.java`: changed string and choice values accepted; a choice outside its allowed choices refused with the parameter's error; boolean keeps the shared value; password not editable; unknown names refused (FR-019)
- [ ] T082 [P] [US7] Integration test in `test/src/test/java/jenkins/share/ShareRerunTest.java`: a new build starts with the changed values and the boolean unchanged; the cause on the normal build page reads "Started through shared link '<label>' (created by <sharer>)"; a disabled or unbuildable job is greyed out and refused; the holder's page follows the new build; a cross-site POST is refused (FR-018 to FR-021)

### Implementation for User Story 7

- [ ] T083 [P] [US7] Create `ShareLinkCause` in `core/src/main/java/jenkins/share/ShareLinkCause.java` with the text "Started through shared link '<label>' (created by <sharer>)" (FR-020).
- [ ] T084 [US7] Create `ShareRerun` in `core/src/main/java/jenkins/share/ShareRerun.java`: validates changed values for String and Choice definitions only (choices from `ChoiceParameterDefinition.getChoices()`); keeps Boolean values; never accepts or shows Password values, which keep the shared build's value (spec Assumptions); refuses unknown names and jobs that are disabled or not buildable. Queues through `ParameterizedJobMixIn.scheduleBuild2` with `ParametersAction` and `ShareLinkCause` as `ACL.SYSTEM2` (research.md R-7). Emits RERUN_STARTED. Depends on T083, T013.
- [ ] T085 [US7] Add POST `/share/<id>/rerun` to `ShareLinkRootAction.java`: only when RERUN is included and the job is buildable. Returns 202 with `queueId` and `statusUrl`; 400 for an out-of-choice value with the parameter's error; 404 for an unknown parameter; 409 for a disabled or unbuildable job; 410 when not LIVE. Refuses cross-site requests through `Sec-Fetch-Site` (research.md R-11). Depends on T084, T023.
- [ ] T086 [US7] Add GET `/share/<id>/rerun/<queueId>/status` to `ShareLinkRootAction.java`: JSON with `state` (QUEUED, BUILDING or DONE), `buildNumber` and `result`, scoped to the same link (FR-021); 410 when not LIVE. Depends on T085.
- [ ] T087 [US7] Add the Run again section to the holder page: a form for string and choice values, and polling of the status endpoint in `refresh.js` until the holder leaves (FR-021). Depends on T085, T086, T025, T027.

**Checkpoint**: User Stories 1 to 7 work independently.

---

## Phase 10: User Story 8 - Administrator controls and rollout (Priority: P2)

**Goal**: Administrators turn the feature on or off, set the maximum lifetime, and choose which sections may be offered. The defaults follow FR-047.

**Independent Test**: As an administrator, set the maximum lifetime to 7 days and turn Artifacts off. Confirm a sharer cannot pick 14 days or Artifacts, and that turning the feature off makes every existing link return "gone" until it is turned back on.

### Tests for User Story 8 ⚠️

- [ ] T088 [P] [US8] Unit test in `core/src/test/java/jenkins/share/ShareLinksDefaultsTest.java`: off on an upgraded controller, on for a new installation, and the system property overrides the stored setting (FR-047, FR-035)
- [ ] T089 [P] [US8] Integration test in `test/src/test/java/jenkins/share/ShareLinksAdminSettingsTest.java`: the maximum lifetime is validated 1 to 180; a sharer cannot pick 14 days when the maximum is 7; a section switched off controller-wide cannot be selected; turning the feature off makes every link "gone", and turning it on restores unexpired links; lowering the maximum shortens links but not kept-build links (US8, FR-032, FR-045, SC-004)

### Implementation for User Story 8

- [ ] T090 [US8] Create `core/src/main/resources/jenkins/share/ShareLinksConfiguration/config.jelly`: the enable checkbox, the maximum lifetime field showing "Maximum lifetime must be between 1 and 180 days", and one checkbox per section (contracts/admin-and-job-settings.md). Cite data-model.md `SharingSettings.maxLifetimeDays`, `SharingSettings.enabled`. Depends on T009.
- [ ] T091 [US8] Implement validation and save in `ShareLinksConfiguration.java`: reject a maximum outside 1 to 180 with a field error; when the maximum is lowered, shorten existing links whose `ShareLink.expiresAt` is later than creation plus the new maximum, except kept-build links (research.md R-9). Depends on T090, T014.
- [ ] T092 [US8] Make holder pages and JSON omit sections that are switched off controller-wide, while leaving each link's stored sections unchanged (spec Assumptions), in `ShareLinkPageRenderer.java` and `ShareDownloads.java`. Cite data-model.md `SharingSettings.sectionEnabled`. Depends on T024, T044.

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Performance, documentation, security checks and validation across all stories

- [ ] T093 [P] Add a Guava cache to `ShareLinkPageRenderer.java` for rendered pages and JSON of finished builds: `expireAfterWrite` 10 minutes, `maximumWeight` 64 MB with a content-size weigher, keyed by build and section set, shared across links, with running builds never cached (FR-048, SC-007). Depends on T024.
- [ ] T094 [P] Add the cache-bounds test in `core/src/test/java/jenkins/share/ShareLinkPageCacheTest.java`: 10-minute expiry, the 64 MB bound, sharing between links, and no caching of running builds (FR-048).
- [ ] T095 [P] Add Javadoc to every public type under `core/src/main/java/jenkins/share/`, including `delivery/` and `audit/` (CONTRIBUTING.md `needs-docs`; plan Constitution Check).
- [ ] T096 Confirm that every holder-facing string is in `Messages.properties` with English fallback. Do not hand-translate the eight provisional locales; the existing translation workflow handles them (research.md R-14, FR-050).
- [ ] T097 [P] Add `test/src/test/java/jenkins/share/ShareLogRedactionTest.java`: no webhook URL appears in any log line or holder response, and no email address appears in a log line (quickstart.md section 6, spec Assumptions).
- [ ] T098 Run `mvn spotless:apply`, then the full build with lint: `mvn -am -pl war,bom -DskipTests clean install` (quickstart.md sections 2 and 6).
- [ ] T099 Run the automated tests: `mvn -pl core -Dtest='jenkins.share.**' -Dsurefire.failIfNoSpecifiedTests=false test`, then `mvn -am -pl test -Dtest='jenkins.share.**' -Dsurefire.failIfNoSpecifiedTests=false -DfailIfNoTests=false test` (quickstart.md section 4).
- [ ] T100 Walk through quickstart.md sections 5.1 to 5.8 on a scratch `JENKINS_HOME` and record each result against its expected outcome (quickstart.md section 6).
- [ ] T101 Update the "Unresolved items after research" list in `specs/001-shared-build-links/research.md` with the outcomes of the folder hook (T037), the keep-log change hook (T035) and the translation list (T096).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies; starts immediately.
- **Foundational (Phase 2)**: Depends on Setup. Blocks all user stories.
- **User Stories (Phase 3 and later)**: Each depends on Foundational. P1 stories (US1, US2) come first, then P2 (US3, US4, US5, US8), then P3 (US6, US7).
- **Polish (Phase 11)**: Depends on the user stories that it touches.

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories.
- **US2 (P1)**: After Foundational. Revoke and extend are added to `ShareRunAction`, which US1 creates.
- **US3 (P2)**: After Foundational and US1 (page rendering, root action).
- **US4 (P2)**: After Foundational and US2 (revoke and extend paths).
- **US5 (P2)**: After Foundational and US1 (dialog, build page). Shares `ShareRunAction` with US4.
- **US6 (P3)**: After Foundational and US1 (page rendering and root action).
- **US7 (P3)**: After Foundational and US1 (holder page, root action).
- **US8 (P2)**: After Foundational. It needs the page renderer and download route, so schedule it after US3.

### Within Each User Story

- Tests are written first and must fail before implementation.
- Models before services; services before routes and views; core before integration.
- Each story ends at its checkpoint, where it must be testable on its own.

### Parallel Opportunities

- Setup: T002, T003 and T004 can run in parallel.
- Foundational: T006, T007, T008, T012 are in separate files and can run in parallel.
- Within a story, test tasks marked [P] run in parallel.
- Different user stories can be taken up by different people once Foundational is done.

---

## Parallel Example: User Story 1

```bash
# Launch the tests for User Story 1 together:
Task: "Unit test creation validation in core/src/test/java/jenkins/share/ShareLinkServiceValidationTest.java"
Task: "Unit test index round trip and rebuild in core/src/test/java/jenkins/share/ShareLinkStoreTest.java"
Task: "Integration test for holder access in test/src/test/java/jenkins/share/ShareLinkHolderAccessTest.java"
Task: "Integration test for create parity in test/src/test/java/jenkins/share/ShareLinkCreateTest.java"

# Then the independent implementation files:
Task: "Create ShareLinkRootAction in core/src/main/java/jenkins/share/ShareLinkRootAction.java"
Task: "Create CreateShareLinkCommand in core/src/main/java/hudson/cli/CreateShareLinkCommand.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (blocks all stories).
3. Complete Phase 3: User Story 1.
4. **STOP and VALIDATE**: test User Story 1 independently, using the quickstart.md section 5.1 walk-through.
5. Demo if ready.

### Incremental Delivery

1. Setup and Foundational: foundation ready.
2. Add US1: test, then deliver the MVP.
3. Add US2: expiry and revocation. These are P1 safety guarantees, so they ship before anything else is exposed.
4. Add US3 and US8 (P2), then US4 and US5 (P2).
5. Add US6 and US7 (P3).
6. Each story adds value without breaking the earlier ones.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- [Story] labels map each task to its user story for traceability.
- Each user story is independently completable and testable.
- Verify tests fail before implementing.
- Commit after each task or logical group.
- Stop at any checkpoint to validate the story on its own.
- Keep to the plan's file layout. The one addition is `ShareFolderAction` (T037 and T038), which contracts/admin-and-job-settings.md needs for the folder page; plan.md does not list it.
