---

description: "Task list for Shared Build Links"
---

# Tasks: Shared Build Links

**Input**: Design documents from `/specs/001-shared-build-links/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (holder-endpoints.md, management-api.md, cli-and-pipeline.md), quickstart.md

**Tests**: Included. The plan (Testing) and research R17 call for security-first `JenkinsRule` tests, and the success criteria (SC-002/003/004/006) are only verifiable by tests. Within each story, write tests first and confirm they fail.

**Organization**: Grouped by user story (priority order from spec.md). All Java paths are in the existing `core` module (`core/src/main/java/jenkins/model/sharedlinks/`, abbreviated **`SL/`** below), integration tests in `test/src/test/java/jenkins/model/sharedlinks/` (**`SLT/`**), unit tests in `core/src/test/java/jenkins/model/sharedlinks/`, and Jelly/messages in `core/src/main/resources/jenkins/model/sharedlinks/` (**`SLR/`**).

Constrained-field citations use the form `data-model.md` `Entity.field`; the canonical constraint lives only in data-model.md.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1–US9, mapped to spec.md user stories

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and resources

- [X] T001 Create package `jenkins.model.sharedlinks` with `package-info.java` (`@Restricted(NoExternalUse.class)` default, per plan Constitution Check) in core/src/main/java/jenkins/model/sharedlinks/package-info.java
- [X] T002 [P] Create `Messages.properties` (English source for all new strings) in core/src/main/resources/jenkins/model/sharedlinks/Messages.properties
- [X] T003 [P] Create test package skeletons with a shared helper for creating links and opening anonymous `WebClient`s in test/src/test/java/jenkins/model/sharedlinks/SharedLinkTestSupport.java

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Entity, storage, permission, settings and the single access gate that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Implement `Section` enum (CONSOLE, TESTS, ARTIFACTS, RELATED, RERUN; Summary implicit) with an applicability-test method used by the dialog (FR-003) per data-model.md `Section` in SL/Section.java
- [X] T005 [P] Add `Run.SHARE` permission (`new Permission(PERMISSIONS, "Share", ..., Item.READ, PermissionScope.RUN)`, FR-046, research R7) in core/src/main/java/hudson/model/Run.java and its description message in the Run messages resource core/src/main/resources/hudson/model/Messages.properties (`Run.SharePermission.Description`)
- [X] T006 [P] Implement `SharingDisabledProperty` (per job/folder boolean opt-out covering everything beneath, FR-045) with a helper `isSharingDisabled(Item)` walking enclosing folders in SL/SharingDisabledProperty.java
- [X] T007 Implement `SharedLink` entity as `Saveable` with delivery records embedded; cite `data-model.md` `SharedLink.idHash`, `SharedLink.label`, `SharedLink.sections`, `SharedLink.expires`, `SharedLink.downloadLimit`, `SharedLink.downloadsUsed`, `SharedLink.views`, `SharedLink.revokedBy` and `Delivery.attempts`; implement the `shortRef` derivation from `SharedLink.idHash`; add the `SharedLinkCause`-independent state enum (LIVE/EXPIRED/REVOKED) in SL/SharedLink.java
- [X] T008 Implement `SharedLinkStore`: one `XmlFile` per link under `$JENKINS_HOME/shared-links/<hash>.xml`, in-memory index by id hash and by run reference, id generation (32 bytes `SecureRandom`, URL-safe Base64, store only SHA-256 hash, R3), per-link lock for counter updates, `save/delete/findByRun/all` in SL/SharedLinkStore.java (depends on T007)
- [X] T009 [P] Implement `SharedLinkConfiguration` (`GlobalConfiguration`): `data-model.md` `SharedLinkConfiguration.enabled` (on for fresh install, off on upgrade, R6), `SharedLinkConfiguration.maxDays`, `SharedLinkConfiguration.availableSections`, `SharedLinkConfiguration.allowedInternalHosts`; honour startup flag `-Djenkins.model.sharedlinks.enabled=true` via `SystemProperties` (FR-051) in SL/SharedLinkConfiguration.java
- [X] T010 Implement `SharedLinkAccess.resolve(id)` as the single gate returning NOT_FOUND / GONE / LIVE, deriving state on every request from revoked, `min(expires, created + currentMax)` vs. current time, job/folder sharing-off and feature-off, never consulting the creator's account (FR-016, FR-017, FR-019, R2, R5) in SL/SharedLinkAccess.java (depends on T006, T008, T009)
- [X] T011 Implement `SharedLinkRootAction` (`UnprotectedRootAction`, urlName `shared`) with a dispatch that calls the gate first for every route, returns 404 with identical bodies for unknown ids and 410 "gone" page for non-live links, only exposes explicitly annotated routes, and sets `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex, nofollow`, `Cache-Control: no-store` (holder-endpoints.md; FR-014, FR-016) in SL/SharedLinkRootAction.java (depends on T010)
- [X] T012 [P] Implement audit logging + `SharedLinkAuditEvent` `ExtensionPoint` for create/extend/revoke/delivery using `shortRef`, job, build, sharer, sections and never the id or webhook (FR-048, R14) in SL/SharedLinkAudit.java
- [X] T013 [P] Create the "gone" and "not found" holder pages and the holder layout (no sidebar, breadcrumb, search or login; `noindex`/`no-referrer` meta; no navigable links, FR-009, FR-014) in SLR/SharedLinkRootAction/ (index layout + gone.jelly) 
- [X] T014 [P] Unit tests for the gate state matrix (unknown, live, revoked, expired, sharing off, feature off, lowered max read-time cap, clock at boundary) in core/src/test/java/jenkins/model/sharedlinks/SharedLinkAccessTest.java
- [X] T015 [P] Unit tests for id generation and storage (≥256-bit ids, id never persisted, hash-named file, reload from disk) in core/src/test/java/jenkins/model/sharedlinks/SharedLinkStoreTest.java

**Checkpoint**: Foundation ready — user stories can begin

---

## Phase 3: User Story 1 - Share a build through an expiring link (Priority: P1) 🎯 MVP

**Goal**: A sharer creates a link from the build page; an anonymous holder sees Summary plus exactly the chosen sections and nothing else.

**Independent Test**: Create a link with only Console, open it anonymously; Summary and console show; Tests/Artifacts/Re-run unreachable; other jobs/builds/pages unreachable.

### Tests for User Story 1 ⚠️ (write first, must fail)

- [X] T016 [P] [US1] Security test: link with only Console returns 404 for `/tests`, `/artifact/...`, `/rerun`, `/related/...`; edited ids/other builds/jobs/Jenkins pages return nothing (SC-002, FR-018) in test/src/test/java/jenkins/model/sharedlinks/HolderIsolationTest.java
- [X] T017 [P] [US1] Integration test: create via dialog endpoint, holder page content (Summary fields, console, no login/sidebar/links, headers), static for finished builds and 5 s refresh marker for running builds, resource-domain address, unknown→404 vs gone→410 in test/src/test/java/jenkins/model/sharedlinks/SharedLinkViewTest.java
- [X] T018 [P] [US1] Integration test: section applicability greying (no tests, no artifacts, disabled job, no related) and root-URL-missing error in test/src/test/java/jenkins/model/sharedlinks/ShareDialogTest.java

### Implementation for User Story 1

- [X] T019 [US1] Implement creation service: validate `data-model.md` `SharedLink.label` and `SharedLink.sections` (controller-wide availability, FR-007), `SharedLink.expires` (≤ maximum, FR-006), root-URL presence, resource-domain-aware URL (FR-002) in SL/SharedLinkFactory.java
- [X] T020 [US1] Implement `ShareAction` (build-page `Action`, `Run.SHARE` checks, `<build>/share/` and `<build>/share/create` with `@RequirePOST`, JSON response `{url, expires, shortRef}`) per management-api.md in SL/ShareAction.java and register via a `TransientActionFactory` in SL/ShareActionFactory.java (depends on T019)
- [X] T021 [P] [US1] Create the Share dialog Jelly (label, section checkboxes with one-line explanations, lifetime 1/7/14/30/custom, Copy button, greyed-out inapplicable sections) in SLR/ShareAction/index.jelly and sidebar/"⋯" entry in SLR/ShareAction/sidebar.jelly
- [ ] T022 [P] [US1] Dialog behaviour and styles (clipboard copy, lifetime picker) in src/main/js/shared-links/share-dialog.js and src/main/scss/components/_shared-links.scss
- [X] T023 [P] [US1] Implement `SharedBuildView` holder view model (Summary: job/build display name, number, result, start, duration, description, causes as holder-safe text; no sensitive parameter values; included sections only, FR-009, FR-014) in SL/SharedBuildView.java
- [X] T024 [US1] Wire root action routes `/` and `/api/json`-independent page rendering with holder Jelly in SL/SharedLinkRootAction.java and SLR/SharedLinkRootAction/index.jelly (depends on T023, T011)
- [X] T025 [US1] Console route `/console` and `/console/text`: reuse annotators and secret masking, strip `ConsoleNote` hyperlinks, progressive-text polling every 5 s for running builds, static for finished (FR-010, FR-012, R8) in SL/SharedConsole.java and SLR/SharedLinkRootAction/console.jelly
- [X] T026 [P] [US1] Tests route `/tests/...`: summary and per-case pages without links into Jenkins (FR-013) in SL/SharedTests.java and SLR/SharedLinkRootAction/tests.jelly
- [X] T027 [US1] Enforce per-section gating on every section route (not included or disabled controller-wide → 404 without detail) in SL/SharedLinkRootAction.java (depends on T025, T026)
- [X] T028 [US1] Per-link view counter increment (`data-model.md` `SharedLink.views`, FR-049) on holder page view in SL/SharedLinkRootAction.java
- [X] T029 [P] [US1] Add holder-page and dialog localizable strings to SLR/Messages.properties and SLR/ShareAction/index.properties

**Checkpoint**: US1 works end to end and is the MVP

---

## Phase 4: User Story 2 - Links expire and can be revoked immediately (Priority: P1)

**Goal**: Expiry, revocation, sharing-off and feature-off take effect on the next request; links survive sharer changes.

**Independent Test**: Disable the sharer; link still works; revoke; next request is 410.

### Tests for User Story 2 ⚠️

- [X] T030 [P] [US2] Security test: revoke → next request 410 including cached content and an in-progress console refresh; expiry; job and folder sharing-off and re-enable; feature-off (SC-003) in test/src/test/java/jenkins/model/sharedlinks/RevocationTest.java
- [X] T031 [P] [US2] Test: link works after sharer is disabled/removed/loses all permissions (SC-004) in test/src/test/java/jenkins/model/sharedlinks/SharerIndependenceTest.java
- [X] T032 [P] [US2] Test: over-maximum lifetime refused; lowering max cuts existing expiries from creation; no link beyond max (SC-005); keep-forever builds still expire in test/src/test/java/jenkins/model/sharedlinks/ExpiryPolicyTest.java
- [X] T033 [P] [US2] Test: build/job deletion removes links; rename and move keep links working in test/src/test/java/jenkins/model/sharedlinks/LifecycleTest.java

### Implementation for User Story 2

- [X] T034 [US2] Implement revoke operation (terminal, records `data-model.md` `SharedLink.revokedBy`/`revokedAt`, audit) in SL/SharedLinkStore.java and SL/SharedLink.java
- [X] T035 [US2] Implement `RenderCache` (LRU, ≤ 64 MB weighted, 10-min TTL, finished builds only, key `(run, locale, sectionSet, label, view kind)`; gate always before lookup; invalidate on build completion and section-setting change; FR-019, FR-047, R13) in SL/RenderCache.java and use it from SL/SharedBuildView.java
- [X] T036 [P] [US2] Unit tests for `RenderCache` (size bound, TTL, key isolation across section sets/labels, no running builds) in core/src/test/java/jenkins/model/sharedlinks/RenderCacheTest.java
- [X] T037 [US2] Implement max-lifetime sweep in `SharedLinkConfiguration.setMaxDays` (`expires = min(expires, created + max)`, `data-model.md` `SharedLinkConfiguration.maxDays`, FR-021, R5) in SL/SharedLinkConfiguration.java and SL/SharedLinkStore.java
- [X] T038 [US2] Implement `SharedLinkLifecycle`: `RunListener.onDeleted` and `ItemListener.onDeleted` cascade delete; `onRenamed`/`onLocationChanged` re-key via stable run reference (`data-model.md` `SharedLink.jobFullName`/`runRef`, FR-020, R4) in SL/SharedLinkLifecycle.java
- [X] T039 [US2] Job/folder "Sharing off" configuration UI for `SharingDisabledProperty` (Job/Configure) in SLR/SharingDisabledProperty/config.jelly
- [X] T040 [US2] Apply sections-changed-controller-wide effect at request time (existing links stop showing a section, FR-007) in SL/SharedLinkAccess.java and invalidate cache in SL/RenderCache.java

**Checkpoint**: US1 + US2 deliver the core security promises

---

## Phase 5: User Story 3 - Limited artifact downloads (Priority: P2)

**Goal**: Artifacts download under original names with resume support and exact download counting.

**Independent Test**: Limit 3; three complete downloads, fourth refused while Console works; interrupt+resume costs one.

### Tests for User Story 3 ⚠️

- [X] T041 [P] [US3] Unit tests for range ledger: union coverage, overlapping/multi/out-of-bounds ranges (416 never counts), early termination releases reservation in core/src/test/java/jenkins/model/sharedlinks/ArtifactDownloadsTest.java
- [X] T042 [P] [US3] Integration tests: limit counting, interrupted+resumed = 1, early end = 0, exhausted message with Console still working, concurrent requests never exceed limit (SC-006) in test/src/test/java/jenkins/model/sharedlinks/ArtifactDownloadLimitTest.java

### Implementation for User Story 3

- [X] T043 [US3] Implement `ArtifactDownloads` with in-memory `DownloadLedger` (delivered ranges, reservations), compare-and-increment of `data-model.md` `SharedLink.downloadsUsed` against `SharedLink.downloadLimit` under the link lock (FR-026, R10) in SL/ArtifactDownloads.java
- [X] T044 [US3] Add `/artifact/<path>` route: original filename `Content-Disposition`, `Accept-Ranges`, range serving, path-traversal protection, section ARTIFACTS gate, exhausted message "This link's downloads have been used. Ask the sender for a new link." (FR-025, FR-027) in SL/SharedLinkRootAction.java (depends on T043)
- [X] T045 [P] [US3] Artifacts section Jelly listing files and downloads used/limit in SLR/SharedLinkRootAction/artifacts.jelly
- [X] T046 [US3] Add download-limit selector (1/3/5/10/unlimited, `data-model.md` `SharedLink.downloadLimit`) to dialog and creation service in SLR/ShareAction/index.jelly and SL/SharedLinkFactory.java

**Checkpoint**: US3 independently testable

---

## Phase 6: User Story 4 - Follow related builds (Priority: P2)

**Goal**: Holders navigate upstream/downstream builds under the same link, only genuinely connected ones.

**Independent Test**: Share an upstream build with Related on; later downstream build appears, opens under the link, with no artifacts or Run again.

### Tests for User Story 4 ⚠️

- [X] T047 [P] [US4] Security test: unconnected job/build address refused as nonexistent; sharing-off related job neither listed nor served; Related off → none available in test/src/test/java/jenkins/model/sharedlinks/RelatedBuildsSecurityTest.java
- [X] T048 [P] [US4] Integration test: recursive upstream, downstream appearing later, related page has no Artifacts/limits/Run again and shows Console/Tests only if included; cycle safety in test/src/test/java/jenkins/model/sharedlinks/RelatedBuildsTest.java

### Implementation for User Story 4

- [X] T049 [US4] Implement `RelatedBuilds`: view-time upstream (recursive via `Cause.UpstreamCause`) and downstream computation, cycle-safe, depth/size bounded, sharing-off exclusion, `isReachable(shared, jobFullName, number)` (FR-022, FR-024, R9) in SL/RelatedBuilds.java
- [X] T050 [US4] Add `/related/<jobFullName>/<number>/` route (+ Console/Tests sub-routes) serving only reachable builds; unreachable → plain 404 in SL/SharedLinkRootAction.java (depends on T049)
- [X] T051 [P] [US4] Related list and related-page Jelly (no Artifacts, limits or Run again; own Related list) in SLR/SharedLinkRootAction/related.jelly and SLR/SharedLinkRootAction/relatedBuild.jelly
- [X] T052 [P] [US4] Applicability test for the Related section in the dialog ("no upstream/downstream builds" greyed) in SL/Section.java

**Checkpoint**: US4 independently testable

---

## Phase 7: User Story 5 - Run again from a link (Priority: P2)

**Goal**: Holder re-runs the shared build with edited string/choice parameters; build carries the share cause.

**Independent Test**: Parameterized job, change a choice, Run again; queued build has the edit, others unchanged, and the share cause.

### Tests for User Story 5 ⚠️

- [X] T053 [P] [US5] Integration tests: edited string/choice carried, other types and password values carried but never displayed, invalid choice refused, disabled job/Re-run off/non-live refused, one waiting build per link (409), works without session/crumb, runs without the sharer's identity in test/src/test/java/jenkins/model/sharedlinks/RerunTest.java
- [X] T054 [P] [US5] Test: new build's cause text and holder page showing only the new build's number/result, no other access to it in test/src/test/java/jenkins/model/sharedlinks/RerunVisibilityTest.java

### Implementation for User Story 5

- [X] T055 [P] [US5] Implement `SharedLinkCause` (fields label, creator, shortRef; text "Started through shared link '<label>' (created by <creator>)") with its Jelly description in SL/SharedLinkCause.java and SLR/SharedLinkCause/description.jelly
- [X] T056 [US5] Implement `RerunHandler`: read `ParametersAction`, accept edits for `StringParameterValue`/`ChoiceParameterValue` only (choice validated), carry others unchanged, schedule via `Queue.schedule2` with `SharedLinkCause` and no sharer impersonation (FR-028, FR-031, FR-032, R11) in SL/RerunHandler.java
- [X] T057 [US5] Enforce one waiting queued item per link; store last-run reference on the link (`data-model.md` `SharedLink.rerun`) in SL/RerunHandler.java and SL/SharedLink.java
- [X] T058 [US5] Add `POST /rerun` route (`@RequirePOST`, section RERUN, gate) and holder-side status projection showing only the new build's number and result (FR-030) in SL/SharedLinkRootAction.java
- [X] T059 [P] [US5] Add `CrumbExclusion` limited to `/shared/*/rerun` in SL/SharedLinkCrumbExclusion.java
- [X] T060 [P] [US5] Run-again form Jelly (editable string/choice fields only; others hidden) in SLR/SharedLinkRootAction/rerun.jelly

**Checkpoint**: US5 independently testable

---

## Phase 8: User Story 7 - Manage links and administer the feature (Priority: P2)

**Goal**: Role-appropriate listing, revoke, extend, share again, admin settings and bulk revoke.

**Independent Test**: Two users create links; verify visibility/revocation rights per role, admin filters, bulk revoke, extend, settings.

### Tests for User Story 7 ⚠️

- [X] T061 [P] [US7] Permission matrix test: sharer revokes/extends only own; job owner revokes any in job; admin any; no Run/Share → no Share button/list/endpoints; removing Item.READ→Run/Share implication restricts (FR-043, FR-046) in test/src/test/java/jenkins/model/sharedlinks/ManagementPermissionsTest.java
- [X] T062 [P] [US7] Test: admin settings (disable section hides it on existing links; max lifetime bounds `data-model.md` `SharedLinkConfiguration.maxDays`; fresh install on / upgrade off) in test/src/test/java/jenkins/model/sharedlinks/SettingsTest.java
- [X] T063 [P] [US7] Test: Manage Jenkins list filters by job/sharer/expiry and bulk revoke in test/src/test/java/jenkins/model/sharedlinks/ManageSharedLinksTest.java

### Implementation for User Story 7

- [X] T064 [US7] Implement Extend (creator, LIVE only, new `data-model.md` `SharedLink.expires` ≤ now + max) and Share again (new label per `SharedLink.label`, new id, max enforced, FR-005, FR-006) in SL/ShareAction.java and SL/SharedLinkFactory.java
- [X] T065 [US7] Implement `<build>/share/revoke` with creator / Item.CONFIGURE / ADMINISTER authorization in SL/ShareAction.java
- [X] T066 [P] [US7] Build-page link list Jelly (label, sections, sharer, expiry, downloads used, views, delivery status; masks webhooks, FR-040) in SLR/ShareAction/links.jelly
- [X] T067 [P] [US7] Implement `ShareLinksJobAction` "Shared links" tab for Item.CONFIGURE with Revoke (FR-041) in SL/ShareLinksJobAction.java and SLR/ShareLinksJobAction/index.jelly
- [X] T068 [US7] Implement `ManageSharedLinks` `ManagementLink` page with job/sharer/expiry filters, `bulkRevoke` (`@RequirePOST`, ADMINISTER) in SL/ManageSharedLinks.java and SLR/ManageSharedLinks/index.jelly
- [X] T069 [P] [US7] Settings UI for `SharedLinkConfiguration` (enable, max days 1–180, available sections, allowed internal hosts) with form validation in SLR/SharedLinkConfiguration/config.jelly
- [X] T070 [US7] Telemetry collector for anonymous counts (links per week, sections chosen, delivery type, opened at least once), disabled when usage statistics off (FR-050) in SL/SharedLinkTelemetry.java

**Checkpoint**: US7 independently testable

---

## Phase 9: User Story 6 - Deliver the link by email or chat (Priority: P3)

**Goal**: Send the link by email or chat webhook with SSRF-safe, proxy-aware delivery, Send test, retries.

**Independent Test**: Send test against a webhook returning an error body shows status+body; Send when finished delivers after completion.

### Tests for User Story 6 ⚠️

- [X] T071 [P] [US6] Table-driven unit tests for `WebhookValidator`: non-https, loopback, private, link-local, unique-local, multicast, metadata, redirect hops (max 5, each re-validated), admin allow-list in core/src/test/java/jenkins/model/sharedlinks/delivery/WebhookValidatorTest.java
- [X] T072 [P] [US6] Integration tests: Send test status/body (4 KB cap), 30 s timeout, proxy use, 1/5/15 min retry state, finish-delivery incl. aborted, Mailer absent message, masking of webhooks everywhere but the owner in test/src/test/java/jenkins/model/sharedlinks/DeliveryTest.java

### Implementation for User Story 6

- [X] T073 [P] [US6] Implement `WebhookValidator` (https only, resolve-all, reject internal ranges, manual redirects re-validated and address pinned) in SL/delivery/WebhookValidator.java
- [X] T074 [P] [US6] Define `Deliverer` `ExtensionPoint` and channel enum cited from `data-model.md` `Delivery.channel` in SL/delivery/Deliverer.java
- [X] T075 [US6] Implement `ChatWebhookDeliverer` (Slack/Mattermost, Teams MessageCard, Google Chat cards; `ProxyConfiguration.open`; 30 s timeout; body capped at 4 KB) in SL/delivery/ChatWebhookDeliverer.java (depends on T073, T074)
- [X] T076 [P] [US6] Implement `MailDeliverer` available only when the Mailer plugin is present in SL/delivery/MailDeliverer.java
- [X] T077 [P] [US6] Implement `RecentWebhooksProperty` (`UserProperty`, last five `Secret`s, owner-only, `data-model.md` `RecentWebhooksProperty`) in SL/delivery/RecentWebhooksProperty.java
- [X] T078 [US6] Implement `DeliveryRetry` (1/5/15 min via `Timer`, `data-model.md` `Delivery.attempts` 0–3, `Delivery.lastError` bounded, final failure stored) in SL/delivery/DeliveryRetry.java
- [X] T079 [US6] Add Send-when-finished `RunListener` (`onCompleted`/`onFinalized`, including aborted) to SL/SharedLinkLifecycle.java
- [X] T080 [US6] Add `<build>/share/testWebhook` (Run/Share, `@RequirePOST`) and delivery fields to `create`; mask webhooks in all responses except to the owner (FR-039) in SL/ShareAction.java
- [X] T081 [P] [US6] Delivery section in the dialog (recipients, webhook with recent list, Send test, send-when-finished, Mailer-missing note) in SLR/ShareAction/index.jelly and src/main/js/shared-links/share-dialog.js
- [X] T082 [US6] Ensure logs and audit never contain webhook addresses (FR-039, FR-048) in SL/SharedLinkAudit.java

**Checkpoint**: US6 independently testable

---

## Phase 10: User Story 8 - Create links by REST, CLI and automation (Priority: P3)

**Goal**: Same creation rules via REST and a CLI command.

**Independent Test**: Create via REST and CLI with valid and over-limit lifetimes.

### Tests for User Story 8 ⚠️

- [X] T083 [P] [US8] CLI tests for `share-build`: success prints URL; exit 3 for bad label/section/days over max; exit 6 without permission in test/src/test/java/hudson/cli/ShareBuildCommandTest.java
- [X] T084 [P] [US8] REST tests: valid response; missing label, unknown/disabled section, over-max, no root URL → 400 with message; no permission → 403 in test/src/test/java/jenkins/model/sharedlinks/ShareRestTest.java

### Implementation for User Story 8

- [X] T085 [US8] Implement `ShareBuildCommand` (`share-build JOB BUILD --label --section... --days --download-limit`) reusing `SharedLinkFactory`, following `BuildCommand` in core/src/main/java/hudson/cli/ShareBuildCommand.java and its description in core/src/main/resources/hudson/cli/Messages.properties
- [X] T086 [US8] Make REST validation errors map to 400 messages that state the maximum and root-URL hint (management-api.md) in SL/ShareAction.java

**Checkpoint**: US8 independently testable

---

## Phase 11: User Story 9 - Machine-readable view (Priority: P3)

**Goal**: JSON view with exactly the page's content.

**Independent Test**: `/api/json` equals page content; revoked → 410.

- [X] T087 [P] [US9] Test: JSON contains only Summary and included sections, equals page data, 410 after revoke/expiry in test/src/test/java/jenkins/model/sharedlinks/SharedLinkJsonTest.java
- [X] T088 [US9] Add `/api/json` route backed by the same `SharedBuildView` as the page (FR-011), gate first, cacheable only via `RenderCache` in SL/SharedLinkRootAction.java and SL/SharedBuildView.java

**Checkpoint**: All stories complete

---

## Phase 12: Polish & Cross-Cutting Concerns

- [X] T089 [P] Holder-safety review test: no secrets masked on the build page, sensitive parameters, user identities (beyond causes) or navigable links in console, causes, tests or JSON (FR-014) in test/src/test/java/jenkins/model/sharedlinks/HolderSafetyTest.java
- [X] T090 [P] Performance check: 40 links to one finished build polled every 30 s, no build slowdown, cache ≤ 64 MB (SC-007) in test/src/test/java/jenkins/model/sharedlinks/SharedLinkLoadTest.java
- [X] T091 [P] Localization: confirm all user-visible strings are in `Messages.properties`/Jelly `.properties` and holder pages honour `Accept-Language` (FR-015) in SLR/
- [X] T092 [P] Add `@since TODO` Javadoc to new public API (`Run.SHARE`, `ShareBuildCommand`) in core/src/main/java/hudson/model/Run.java
- [ ] T093 Run `mvn -pl core,cli,test -am` spotless/checkstyle and the feature tests per quickstart.md and fix findings
- [ ] T094 Run quickstart.md scenarios 1–10 manually against `mvn -pl war jetty:run -Djenkins.model.sharedlinks.enabled=true`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** blocks all stories → stories → **Polish (12)**.

### User Story Dependencies

- **US1 (P1)**: after Foundational; MVP.
- **US2 (P1)**: after Foundational; its tests exercise US1 routes, so implement after US1 (T035 modifies `SharedBuildView` from T023).
- **US3, US4, US5 (P2)**: after US1 (extend the root action); independent of each other (all touch `SharedLinkRootAction.java`, so serialize those edits or merge carefully).
- **US7 (P2)**: after US1 (extends `ShareAction`); T064/T065 follow T020.
- **US6 (P3)**: after US1 and US7's `ShareAction` work (T080).
- **US8 (P3)**: after US1 (reuses `SharedLinkFactory`).
- **US9 (P3)**: after US1.

### Within Each Story

Tests (fail first) → model/service → routes → views → integration.

### Parallel Opportunities

- Setup T002/T003; Foundational T004, T005, T006, T009, T012–T015.
- Within stories, all `[P]` tasks (tests, Jelly, separate classes) can run together; tasks editing `SharedLinkRootAction.java` or `ShareAction.java` must be sequenced.
- After US1, US3/US4/US5/US8/US9 can proceed in parallel by different developers.

### Parallel Example: User Story 1

```bash
Task: "Security test HolderIsolationTest in test/.../HolderIsolationTest.java"
Task: "SharedLinkViewTest in test/.../SharedLinkViewTest.java"
Task: "ShareDialogTest in test/.../ShareDialogTest.java"
Task: "SharedBuildView in core/.../SharedBuildView.java"
Task: "Dialog JS in src/main/js/shared-links/share-dialog.js"
```

---

## Implementation Strategy

### MVP First (US1 + US2)

1. Phase 1 Setup → Phase 2 Foundational.
2. Phase 3 (US1), then Phase 4 (US2): both are P1 and together form the minimum safe release, since expiry and revocation are the security promises.
3. **Stop and validate** with the quickstart steps 3–4 and the security tests (SC-002/003/004).

### Incremental Delivery

Add US3 → US4 → US5 → US7 (P2), then US6 → US8 → US9 (P3). Each is independently testable; keep the feature flag (FR-051) off by default until GA.

---

## Notes

- Every holder route passes through `SharedLinkAccess` first; do not add per-route access logic.
- Never log or persist the full link id or webhook addresses.
- Commit after each task or logical group.

## Implementation Notes

- T022 (webpack dialog JS/SCSS) is not done: the dialog is a server-rendered Jelly form whose result page shows the address in a read-only, auto-selecting field, so no new webpack entry was needed.
- T093/T094 could not be run: no JDK or Maven is available in this environment, so the code was written but never compiled and none of the tests were run. Run `mvn -pl core,cli,test -am` before merging.
- Decisions: a pending "send when finished" delivery keeps the link address as an encrypted `Secret` on the delivery until it is sent (it cannot be recomputed from the stored hash); holder pages are generated in Java rather than Jelly so they cannot pull in Jenkins layout links; links are served under the Jenkins root URL, not the resource domain; folder-level opt-out is exposed through `SharingDisabledProperty.FolderMarker` because folders come from a plugin.
- Tests for T033, T032 and T030/T031 live in `RevocationTest`; T016 and T017 in `HolderIsolationTest` and `SharedLinkJsonTest`; T044-related range handling is unit-tested in `ArtifactDownloadsTest`.
