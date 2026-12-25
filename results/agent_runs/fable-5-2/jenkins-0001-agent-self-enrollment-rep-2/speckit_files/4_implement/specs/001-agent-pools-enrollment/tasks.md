---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's gates ("tests accompany the change"), research.md R25 and quickstart.md require unit tests in `core`, functional tests in `test`, a 300-request concurrency test and one negative test per "must be refused" statement on every route it names. Within each story the test tasks come first and are expected to fail until the story's implementation tasks are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Existing multi-module Maven project (plan.md → Project Structure). Abbreviations used in every task below:

- `MAIN/` = `core/src/main/java/jenkins/agents/pools/`
- `RES/` = `core/src/main/resources/jenkins/agents/pools/`
- `UNIT/` = `core/src/test/java/jenkins/agents/pools/`
- `FUNC/` = `test/src/test/java/jenkins/agents/pools/`

Document shorthand: `R<n>` = decision *n* in research.md; `data-model.md Entity.field` = the canonical field definition (rules are not repeated here); `contracts/<file>` = the interface contract; `FR-…`/`SC-…` = spec.md.

## Decisions taken while generating tasks

Nobody was available to answer questions; these were decided here and should be reviewed with the plan.

- **Phase order follows spec.md story order within each priority** (US1 → US2 → US3, then US4 → US5 → US6, then US7 → US10). plan.md's "Delivery order" suggests tokens and pool pages before enrollment; that need is met instead by putting model-level pool creation and the whole token lifecycle in Phase 2, so US1 can be built and tested first without pages.
- **Shared pieces are placed in Phase 2** when more than one story needs them: the pool page frame (tab bar), member removal helper, token lifecycle including default-token replacement, Activity with redaction and summaries, and the periodic-task skeleton.
- **Name-as-label refusal (FR-028) is built in US1**, not US5, because FR-023 makes it a condition of every enrollment; US5 adds the test for its own scenario 2.
- **US1 gives agents the pool's labels and the pool's executors per agent only**; reported/OS/architecture labels and requested executors arrive with US5, hook labels with US7.
- **Tests are included** (see above) although the spec does not use the word "TDD".
- The project constitution is an unfilled template, so it adds no task.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the new package and the shared test helper. No new module, dependency or build change (R1).

- [X] T001 Create the package skeleton: `MAIN/package-info.java` (package Javadoc naming the feature and the system property `jenkins.agents.pools.AgentPools.disabled`), empty `RES/Messages.properties`, and the directories `UNIT/` and `FUNC/`; confirm `mvn -pl core -Pquick-build compile` still passes
- [X] T002 Create the shared functional-test helper `FUNC/AgentPoolsTestSupport.java`: set up a security realm with an administrator, a maintainer and a read-only user (JenkinsRule mock realm + authorization strategy), set the Jenkins URL, create a pool and a token through the model methods of T010/T011, send an enrollment `POST` with no Jenkins credentials and return status, headers and parsed JSON, and start an inbound agent from an enrollment response. Method bodies that depend on later tasks may be completed as those tasks land

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The feature switch, the pool model with persistence and access checks, tokens, the member registry, the matchers and the Activity — everything every story builds on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T003 [P] Implement the feature switch in `MAIN/AgentPoolsFeature.java`: read `jenkins.agents.pools.AgentPools.disabled` at start-up and register an `ExtensionFilter` that removes every extension of package `jenkins.agents.pools` except the descriptor of `AgentPoolMembershipProperty` (R19, FR-056); expose `isEnabled()` for views
- [X] T004 [P] Implement `MAIN/PermittedLabels.java`: well-formedness test for a single label and the permitted matcher (exact entry or trailing-`*` family, bare `*` rejected on save) exactly as R14; one method that splits candidates into applied and ignored; validation helpers for data-model.md `AgentPool.labels` and data-model.md `AgentPool.permittedLabels`
- [X] T005 [P] Implement `MAIN/HookDestinations.java`: parse and normalise an origin and decide whether a URL's origin is in a permitted list, per R15 (first bullet) and data-model.md `AgentPool.permittedHookDestinations`
- [X] T006 [P] Implement `MAIN/EnrollmentToken.java`: persistent record with data-model.md `EnrollmentToken.id`, `EnrollmentToken.prefix`, `EnrollmentToken.hash`, `EnrollmentToken.note`, `EnrollmentToken.createdBy`, `EnrollmentToken.rotatedAutomatically`, `EnrollmentToken.createdAt`, `EnrollmentToken.expiresAt`, `EnrollmentToken.maxUses`, `EnrollmentToken.uses`, `EnrollmentToken.reserved`, `EnrollmentToken.revokedAt`, `EnrollmentToken.revokedBy`, `EnrollmentToken.defaultToken` and `EnrollmentToken.value`; value generation, hashing and constant-time comparison per R9; derived status and the "usable" rule from data-model.md → EnrollmentToken; `toString()` must never include the value or hash (FR-015)
- [X] T007 [P] Implement `MAIN/PoolMember.java` with data-model.md `PoolMember.agentName`, `PoolMember.tokenId`, `PoolMember.tokenNote`, `PoolMember.tokenCreator`, `PoolMember.enrolledAt`, `PoolMember.firstEnrolledAt`, `PoolMember.firstBuildAt`, `PoolMember.keep` and `PoolMember.offlineSince`
- [X] T008 [P] Implement `MAIN/ActivityEntry.java`: one event with every field of data-model.md → ActivityEntry (`ActivityEntry.time`, `ActivityEntry.type`, `ActivityEntry.outcome`, `ActivityEntry.agent`, `ActivityEntry.tokenNote`, `ActivityEntry.tokenCreator`, `ActivityEntry.actor`, `ActivityEntry.reasonCode`, `ActivityEntry.sourceAddress`, `ActivityEntry.facts`, `ActivityEntry.labelsApplied`, `ActivityEntry.labelsIgnored`, `ActivityEntry.executorsRequested`, `ActivityEntry.executorsGranted`, `ActivityEntry.hookUrl`, `ActivityEntry.hookStatus`, `ActivityEntry.hookDurationMs`, `ActivityEntry.hookExcerpt`, `ActivityEntry.count`, `ActivityEntry.firstTime`, `ActivityEntry.lastTime`, `ActivityEntry.detail`); field-by-field JSON line serialisation that cannot be split or forged by supplied text (R17, FR-034); two separate read-only view types — reader and maintainer — following that table's "Visible to" column (FR-049), neither able to carry a token value or hash
- [X] T009 Implement `MAIN/PoolActivity.java` (depends on T008): append to `activity.log`, load on start, keep the last 5,000 entries with compaction per R17, fold unauthorised attempts into one rolling `UNAUTHORISED_SUMMARY` entry per window per R10 (in memory, no disk I/O per attempt), and return entries as reader or maintainer views
- [X] T010 Implement `MAIN/PoolState.java` (depends on T006, T007): `state.xml` persistence through `XmlFile` (R17); token operations — issue (ordinary and default), find by presented value within this pool only, revoke (revoking the current default issues a replacement at once), rotate the default when due and clear the previous default's `EnrollmentToken.value` (data-model.md → EnrollmentToken transitions, FR-017), purge old records (R9); member registry operations — add, refresh, remove, list, "is member" exactly as defined in data-model.md → PoolMember and R7; in-memory reservations against token maximum and ceiling with reserve / release / commit primitives under the pool lock (R8 step 1)
- [X] T011 Implement `MAIN/AgentPool.java` (depends on T004, T005, T009, T010): settings persisted in `config.xml` with data-model.md `AgentPool.name`, `AgentPool.description`, `AgentPool.labels`, `AgentPool.executorsPerAgent`, `AgentPool.maxExecutorsPerAgent`, `AgentPool.remoteRoot`, `AgentPool.retentionMinutes`, `AgentPool.allowedMoveTargets`, `AgentPool.ceiling`, `AgentPool.maintainerUsers`, `AgentPool.maintainerGroups`, `AgentPool.permittedLabels` and `AgentPool.permittedHookDestinations` (hook fields are added in T064); one validation method applying those field rules and returning messages that name the offending value; access checks `isMaintainer()` / `checkMaintainer()` evaluated per call from the current `Authentication` (R4, FR-054); `requireMember(name)` backed by the registry only (R7); an internal `removeMember(name, actor, reason)` that disconnects and deletes the node as `ACL.SYSTEM2`, drops the registry entry and appends `AGENT_REMOVED` (R21); counts for agents online / members / ceiling
- [X] T012 Implement `MAIN/AgentPools.java` (depends on T003, T011): root object at `/agent-pools` as `UnprotectedRootAction` + `StaplerProxy` whose `getTarget()` requires `Jenkins.READ` for every request (the enroll exception is added in T027) (R2); side-panel display name and icon (FR-001); load pools from `$JENKINS_HOME/agent-pools/*/` at start-up; `getPool(name)` / Stapler `getDynamic`; `checkAdminister()`; model method `createPool(settings)` — administrators only, validates, rejects duplicate names case-insensitively, issues the default token attributed to the creator (FR-017, FR-018), appends `POOL_CREATED`; `Jenkins.get().getExtensionList` lookup helper `AgentPools.get()` returning null when the feature is off
- [X] T013 Create the pool page frame shared by all tabs: `RES/AgentPool/tabs.jelly` (Overview, Agents, Tokens, Bootstrap, Activity, Settings — Tokens and Settings rendered only when `it.maintainer`), `RES/AgentPool/sidepanel.jelly`, `RES/AgentPool/tabs.properties`; `escape-by-default='true'`, existing layout tags only, no inline script (R22, contracts/web-ui.md → Pages)
- [X] T014 Implement the periodic-task skeleton `MAIN/AgentPoolMaintenance.java` (depends on T012): `AsyncPeriodicWork` every minute that visits each pool and purges old token records (R18, R9); later stories add rotation (T049), sampling (T072) and retention (T079)
- [X] T015 [P] Unit tests `UNIT/PermittedLabelsTest.java`: well-formed vs malformed labels (spaces, operators, over-long), exact and `*`-family matches, bare `*` rejected, applied/ignored split
- [X] T016 [P] Unit tests `UNIT/HookDestinationsTest.java`: case-insensitive host, default-port normalisation, user-info rejected, non-http schemes rejected, no wildcard matching
- [X] T017 [P] Unit tests `UNIT/EnrollmentTokenTest.java`: value length and alphabet, prefix, hash match and mismatch, status derivation, usable rule including reservations, no value or hash in `toString()`
- [X] T018 Functional tests `FUNC/AgentPoolsModelTest.java` (uses T002): pool creation refused for non-administrators and for invalid or duplicate names (FR-003); settings, tokens, registry and Activity survive a restart (`JenkinsRule` restart / reload); `/agent-pools/` requires read access; default token exists and is attributed to the creator; unauthorised-attempt summaries do not displace other entries; Activity lines cannot be split by text containing line breaks

**Checkpoint**: Foundation ready — pools and tokens can be created through the model; user story implementation can now begin

---

## Phase 3: User Story 1 - A machine joins a pool on its own with a token (Priority: P1) 🎯 MVP

**Goal**: One `POST /agent-pools/<pool>/enroll` with a valid token creates an ordinary inbound agent in exclusive mode and returns what the machine needs to connect; every refusal in contracts/enrollment-api.md that does not involve a hook works.

**Independent Test**: With a pool and token created through the model (T002 helper), send one enrollment request with no Jenkins account, start the agent with the returned details, and confirm a job restricted to a pool label runs on it and an unlabelled job does not (quickstart.md Scenarios 1–2).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T019 [P] [US1] Unit tests `UNIT/EnrollmentRequestTest.java`: every limit and type rule of data-model.md → EnrollmentRequest and contracts/enrollment-api.md → Request (wrong types, `net.sf.json` string-to-structure coercion cases from R11, too many labels/facts, over-long values, body over 16 KB, control characters removed, unknown members ignored)
- [X] T020 [P] [US1] Unit tests `UNIT/AgentNamesTest.java`: resolution order, character replacement, generated `<pool>-<8 hex>` name, and every refusal listed in R12 (empty, only `-`/`.`, leading/trailing `.`, over 128 characters, reserved names in any case)
- [X] T021 [P] [US1] Functional tests `FUNC/EnrollmentEndpointTest.java` covering spec.md US1 scenarios 1–6 and contracts/enrollment-api.md: success body and `Cache-Control: no-store`; agent is a `DumbSlave` with inbound launcher and exclusive mode and runs a labelled job but never an unlabelled one (FR-010); byte-identical `401` with `WWW-Authenticate: Bearer` for unknown pool, unknown token, wrong-pool token, expired token, revoked token and missing header; token accepted only in the `Authorization` header (not query, form or cookie); an accompanying administrator session and a missing crumb make no difference (FR-022); `409 pool_full`, `409 token_exhausted`; `409 name_unavailable` for a hand-made agent, a cloud-less existing node and a connected agent with the node's `config.xml` byte-identical afterwards and no secret in the response; `400 invalid_name` for `built-in`; `400 invalid_request` for oversized and malformed bodies; `409 name_unavailable` for a name equal to a label of a node outside the pool or within another pool's permitted labels, and success when the pool's own permitted labels cover it (FR-028); `503 controller_url_not_configured`; no token use consumed and no node or registry entry left by any refusal; no token value in the Activity or in captured logs (FR-015); other `/agent-pools/...` paths and non-`POST` enroll requests still require read access
- [X] T022 [P] [US1] Functional test `FUNC/EnrollmentConcurrencyTest.java`: 300 simultaneous enrollments against (a) a pool with a lower ceiling and (b) a single-use token; exactly ceiling / exactly one succeed, the rest get `409`, all settle within 60 s, registry count and token `uses` equal the number of successes (FR-029, SC-002, spec.md US3 scenario 6); 1,000 invalid-token requests create no agent, add at most one summary entry per window and do not stop a valid enrollment (FR-035)

### Implementation for User Story 1

- [X] T023 [P] [US1] Implement `MAIN/EnrollmentRefusal.java`: HTTP status, machine code and human-readable message for every row of contracts/enrollment-api.md → Refusals, rendered as the JSON refusal body; a single shared instance/body for `401`
- [X] T024 [P] [US1] Implement `MAIN/EnrollmentRequest.java`: bounded read and explicit type-checked parsing per R11 producing data-model.md `EnrollmentRequest.name`, `EnrollmentRequest.hostname`, `EnrollmentRequest.os`, `EnrollmentRequest.arch`, `EnrollmentRequest.javaVersion`, `EnrollmentRequest.labels`, `EnrollmentRequest.executors` and `EnrollmentRequest.facts`; any violation raises the `invalid_request` refusal
- [X] T025 [P] [US1] Implement `MAIN/AgentNames.java`: name resolution and normalisation per R12 (FR-025) and the name-as-label check per R13 (FR-028) built from label atoms without touching the controller's label cache
- [X] T026 [P] [US1] Implement `MAIN/AgentPoolMembershipProperty.java` and its node-page summary view `RES/AgentPoolMembershipProperty/summary.jelly` (+ `summary.properties`): display copy described in data-model.md → Pool Agent (FR-036); descriptor not offered in the node configuration form and kept loadable when the feature is off (R7, R19)
- [X] T027 [US1] Implement `MAIN/EnrollmentService.java` (depends on T023–T026): reserve → commit for names that do not exist yet, following plan.md → "Request flow for enrollment" steps 3–5 and 7–8 and R8 — uniform `401` with equal work for an unknown pool (R10), controller address and transport per R20, reserve under the pool lock, commit under one feature-wide commit lock with pool and token re-validated, node built per data-model.md → Pool Agent (labels = pool labels, executors = `AgentPool.executorsPerAgent`, remote root per FR-032) and added with `Nodes.addNodeIfAbsent` as `ACL.SYSTEM2`, registry entry and token use recorded, state saved, `ENROLLED` or `REFUSED` Activity entry appended; any existing node of the resolved name → `409 name_unavailable` with the node untouched (returning machines arrive in T058); every failure after the reservation releases it and changes nothing (FR-029 last sentence)
- [X] T028 [US1] Implement `MAIN/EnrollmentEndpoint.java` (depends on T027) and extend `AgentPools.getTarget()` in `MAIN/AgentPools.java`: handler for `POST /agent-pools/<pool>/enroll` reading the token only from `Authorization: Bearer`, never consulting the current `Authentication` (R3), writing the success body of contracts/enrollment-api.md or the refusal; a `CrumbExclusion` for exactly that path; `getTarget()` lets through without read access only a `POST` to exactly `/agent-pools/<name>/enroll` (R2)
- [X] T029 [US1] Implement the node-listener half of `MAIN/AgentPoolListeners.java`: drop a pool's registry entry when a node of that name is deleted or renamed outside the pool, so membership fails closed (R7, R18)
- [X] T030 [US1] Run `mvn -pl core test -Dtest='jenkins.agents.pools.*Test'` and `mvn -pl test test -Dtest='jenkins.agents.pools.Enrollment*Test'`; fix until T019–T022 pass

**Checkpoint**: A machine can enroll and build with a token; limits hold under concurrency. Pools and tokens are still created through the model only.

---

## Phase 4: User Story 2 - An administrator creates a pool and hands it to a team (Priority: P1)

**Goal**: Administrators create, edit and delete pools from the Agent Pools page; maintainers edit the operating settings and nothing else; readers only view.

**Independent Test**: As administrator create a pool with a ceiling, permitted labels and a maintainer; as the maintainer change operating settings and fail to change administrator-only ones by page and by crafted request; as a third user see only the read-only tabs (quickstart.md Scenario 3).

### Tests for User Story 2 ⚠️

- [X] T031 [P] [US2] Functional tests `FUNC/AgentPoolSettingsTest.java` covering spec.md US2 scenarios 1–6: create through `/agent-pools/createPool` (administrator only; maintainer and reader refused; GET refused; missing crumb refused); maintainer saves each operating field and it applies to the next enrollment without restart (FR-009); a crafted `configSubmit` by a maintainer changing ceiling, maintainers, permitted labels or permitted hook destinations is refused as a whole and nothing changes (FR-004); a pool label outside the permitted labels is rejected with a message naming it (FR-006); narrowing permitted labels below current pool labels is rejected; a user removed from the maintainers loses access on the next request (FR-054); reader and anonymous get refused at `/agent-pools/<pool>/settings/` and `/tokens/` and do not see those tabs; delete requires administrator and POST, removes members' nodes, makes every token answer `401` and removes the pool directory (FR-008); each save appends `SETTINGS_CHANGED` with field names only
- [X] T032 [P] [US2] Functional tests `FUNC/AgentPoolsPagesTest.java`: the Agent Pools link appears in the dashboard side panel, on the Nodes page and in Manage Jenkins (FR-001); the list shows name, labels and online / ceiling for every pool and an empty state with none; *New pool* is shown to administrators only; pool Overview and Activity render for a reader; machine-supplied text containing markup is rendered as plain text (FR-034)

### Implementation for User Story 2

- [X] T033 [US2] Add `applySettings(newSettings)` and `delete()` to `MAIN/AgentPool.java`: maintainer check, then whole-save refusal if a non-administrator's submission differs in any administrator field, validation via T011, save, `SETTINGS_CHANGED` entry (data-model.md → AgentPool "Rules across fields"); `delete()` is administrator-only and follows data-model.md → AgentPool lifecycle using `removeMember`
- [X] T034 [US2] Implement `MAIN/AgentPoolSettings.java` and bind it from `AgentPool.getSettings()` in `MAIN/AgentPool.java` so URL traversal throws `AccessDeniedException3` for non-maintainers (R5): `@POST` `doConfigSubmit` and `@POST` `doDelete` (contracts/web-ui.md → Actions) delegating to T033
- [X] T035 [P] [US2] Create the Settings views `RES/AgentPoolSettings/index.jelly` and `index.properties`: operating fields editable by maintainers; administrator-only fields editable by administrators and read-only for other maintainers; Delete pool with confirmation for administrators; validation messages shown next to the field; no hook section yet (T067)
- [X] T036 [US2] Add the Stapler create action `doCreatePool` (`@POST`, administrator) to `MAIN/AgentPools.java` delegating to `createPool`, redirecting to the new pool
- [X] T037 [P] [US2] Create the list and creation views `RES/AgentPools/index.jelly`, `RES/AgentPools/new.jelly` and their `.properties`: table of pools (name, labels, online / ceiling), empty state, *New pool* for administrators (contracts/web-ui.md → Pages)
- [X] T038 [P] [US2] Create the pool Overview and Activity views `RES/AgentPool/index.jelly`, `RES/AgentPool/activity.jelly` and their `.properties` using the frame from T013: description, labels, online and ceiling counts; Activity table from reader or maintainer views of T009 according to `it.maintainer`
- [X] T039 [US2] Implement `MAIN/AgentPoolsLink.java` (a `ManagementLink` to `/agent-pools/`, removed with the feature) and add its texts to `RES/Messages.properties`
- [X] T040 [US2] Edit `core/src/main/resources/hudson/model/ComputerSet/index.jelly` (and `index.properties` beside it) to add the Agent Pools link in the Nodes page header, rendered only when `AgentPoolsFeature.isEnabled()` (R19)
- [X] T041 [US2] Run `mvn -pl test test -Dtest='jenkins.agents.pools.AgentPoolSettingsTest+AgentPoolsPagesTest'`; fix until T031–T032 pass

**Checkpoint**: Pools are created, delegated, edited and deleted from the pages with administrator-only boundaries enforced on every route

---

## Phase 5: User Story 3 - A maintainer manages enrollment tokens (Priority: P1)

**Goal**: Maintainers create single- or multi-use tokens shown once, see who created and used them, revoke them, and remove the agents enrolled with one.

**Independent Test**: Create a single-use 1-hour token, enroll once, see the second attempt refused; revoke another token and see it stop working at once; see token note and creator on each enrollment in the Activity.

### Tests for User Story 3 ⚠️

- [X] T042 [P] [US3] Functional tests `FUNC/AgentPoolTokensTest.java` covering spec.md US3 scenarios 1–5: create shows the full value once on the response page and never again on any page, in `state.xml` (hash only) or in logs (FR-013–FR-015); list shows note, prefix, creator, created, expiry, uses, status; default expiry is 24 hours; maximum above the ceiling, below 1, a lifetime other than 1 h / 24 h / 7 d and "no expiry" are rejected by crafted request (FR-011, FR-012); revoked token answers `401` immediately while its agents stay connected (FR-016); *Remove agents enrolled with this token* removes exactly the members whose last enrollment used it and no other node; revoking the default token issues a new default marked as rotated automatically; readers and maintainers of another pool are refused on list, create, revoke and remove-agents, by GET, by POST and without a crumb; tokens created by a user who is later removed from the maintainers keep working and stay attributed (spec.md Edge Cases); `TOKEN_CREATED` / `TOKEN_REVOKED` entries name the actor and never the value

### Implementation for User Story 3

- [X] T043 [US3] Add token model methods to `MAIN/AgentPool.java`: `createToken(note, lifetime, maxUses)`, `revokeToken(id)`, `removeAgentsEnrolledWith(id)` and `listTokens()` — each starts with `checkMaintainer()`, validates against data-model.md `EnrollmentToken.note`, `EnrollmentToken.expiresAt` and `EnrollmentToken.maxUses`, delegates to `PoolState` (T010) and `removeMember` (T011), and appends `TOKEN_CREATED` / `TOKEN_REVOKED` / `AGENT_REMOVED` entries; the created value is returned to the caller once and held nowhere else
- [X] T044 [US3] Implement `MAIN/AgentPoolTokens.java` and bind it from `AgentPool.getTokens()` in `MAIN/AgentPool.java` with the same traversal gate as T034 (R5): `@POST` actions `create`, `<id>/revoke` and `<id>/removeAgents` per contracts/web-ui.md → Actions; `create` forwards to the one-time view without putting the value in a URL or the session (R22)
- [X] T045 [P] [US3] Create the Tokens views `RES/AgentPoolTokens/index.jelly`, `RES/AgentPoolTokens/created.jelly` and their `.properties`: token table with Revoke and *Remove agents enrolled with this token* (the latter only for revoked or expired tokens), create form with expiry choices 1 hour / 24 hours (default) / 7 days and maximum enrollments; `created.jelly` shows the value once with a copy button and a warning that it cannot be shown again
- [X] T046 [US3] Run `mvn -pl test test -Dtest='jenkins.agents.pools.AgentPoolTokensTest'`; fix until T042 passes

**Checkpoint**: All P1 stories work together from the pages: administrator creates a pool, maintainer creates a token, machine enrolls and builds (quickstart.md Scenario 1 end to end)

---

## Phase 6: User Story 4 - A maintainer bootstraps a fleet from ready-made snippets (Priority: P2)

**Goal**: The Bootstrap tab offers four ready-to-paste snippets pre-filled with controller address, pool name and the current default token for maintainers, a placeholder for everyone else, and the default token rotates on its own.

**Independent Test**: As a maintainer copy the cloud-init snippet unchanged onto a machine and see it enroll and connect; as a reader see the same snippets with `<ENROLLMENT-TOKEN>`.

### Tests for User Story 4 ⚠️

- [X] T047 [P] [US4] Functional tests `FUNC/BootstrapTest.java` covering spec.md US4 scenarios 1–4: maintainer and administrator see the configured Jenkins URL, pool name and current default token in all four snippets; reader sees the literal `<ENROLLMENT-TOKEN>` and the default token value appears nowhere in the page source; warnings when the Jenkins URL is unset and when it is `http` (FR-021); with the clock advanced to within one day of expiry the periodic task issues a new default (marked rotated automatically, `TOKEN_ROTATED` entry) that appears in the snippets while the previous one still enrolls until its own expiry and no longer has a stored value (FR-014, FR-017); after revoking the default the snippets show the replacement; the shell logic of the cloud-init/systemd snippet, run against the test controller, enrolls and yields a valid agent command line (FR-019)

### Implementation for User Story 4

- [X] T048 [P] [US4] Create the four snippet templates under `RES/BootstrapSnippets/` — `cloud-init.yaml`, `daemonset.yaml`, `systemd.service`, `windows-service.ps1` — each enrolling with `curl`/PowerShell and then starting `agent.jar` with the returned values, following contracts/enrollment-api.md → "Client behaviour expected by the snippets" (retry with back-off on `409 pool_full`, `503` and network errors; no retry on `400`/`401`/`403`; `-webSocket` when `transport` is `websocket`) and a comment telling teams to set `name` when hostnames are not unique
- [X] T049 [US4] Add default-token rotation to `MAIN/AgentPoolMaintenance.java`: call the rotation operation of T010 for every pool and append `TOKEN_ROTATED` (FR-017, R18)
- [X] T050 [US4] Implement `MAIN/BootstrapSnippets.java` (depends on T048): fill the templates with the configured Jenkins URL (never a request-derived address, R20), the pool name and either the current default token — only when the caller passes `checkMaintainer()` — or the placeholder `<ENROLLMENT-TOKEN>`; expose the two warnings of FR-021; add `getBootstrap()` to `MAIN/AgentPool.java`
- [X] T051 [US4] Create the Bootstrap view `RES/AgentPool/bootstrap.jelly` and `bootstrap.properties`: four snippets as plain text each with `l:copyButton`, the warnings, and a note to non-maintainers that the token is replaced by a placeholder (FR-019, FR-020)
- [X] T052 [US4] Run `mvn -pl test test -Dtest='jenkins.agents.pools.BootstrapTest'`; fix until T047 passes

**Checkpoint**: A launch template built from a copied snippet enrolls machines on its own

---

## Phase 7: User Story 5 - Capabilities baked into an image become labels automatically (Priority: P2)

**Goal**: Reported labels, operating system and architecture become agent labels when well-formed and permitted; everything else is dropped and recorded; requested executors are honoured up to the pool's maximum.

**Independent Test**: Enroll reporting one permitted and one unpermitted label; the agent carries only the permitted one, the Activity lists what was ignored, and a job restricted to the unpermitted label does not run there.

### Tests for User Story 5 ⚠️

- [X] T053 [P] [US5] Functional tests `FUNC/EnrollmentLabelsTest.java` covering spec.md US5 scenarios 1, 2 and 4 and quickstart.md Scenario 1 step 5: permitted reported label, OS and architecture are applied; unpermitted label (`release-signing`), malformed labels (spaces, `&&`, `||`, `!`, parentheses, quotes) and unpermitted OS/architecture values are left off without failing the enrollment and are listed in the maintainer view of the `ENROLLED` entry; a job restricted to the unpermitted label stays queued; a requested name equal to that label is refused (FR-028); requested executors above the maximum are reduced with requested and granted counts recorded, zero or negative are rejected as `invalid_request`, absent uses the pool default (FR-031)

### Implementation for User Story 5

- [X] T054 [US5] Extend the commit step in `MAIN/EnrollmentService.java`: compute labels per R14 from pool labels plus the reported `EnrollmentRequest.labels`, `EnrollmentRequest.os` and `EnrollmentRequest.arch` (data-model.md) through `PermittedLabels`, rebuilding the label string from scratch (FR-030); compute executors per the "Executors" row of data-model.md → Pool Agent from `EnrollmentRequest.executors` (FR-031); write `ActivityEntry.labelsApplied`, `ActivityEntry.labelsIgnored`, `ActivityEntry.executorsRequested`, `ActivityEntry.executorsGranted` and `ActivityEntry.facts` on the enrollment entry and the last reported facts on the membership property (FR-036)
- [X] T055 [US5] Run `mvn -pl test test -Dtest='jenkins.agents.pools.EnrollmentLabelsTest'`; fix until T053 passes

**Checkpoint**: Image capabilities route jobs without manual label edits, inside the administrator's permitted labels

---

## Phase 8: User Story 6 - A rebuilt machine comes back as the same agent (Priority: P2)

**Goal**: Re-enrolling under the same name in the same pool refreshes the existing agent in place; moving to another pool works only with the source pool's consent; connected agents and foreign nodes are never touched.

**Independent Test**: Enroll, go offline, enroll again under the same name — still one agent with its build history; repeat with a second pool's token with and without the first pool allowing the move (quickstart.md Scenario 4).

### Tests for User Story 6 ⚠️

- [X] T056 [P] [US6] Functional tests `FUNC/EnrollmentReturningTest.java` covering spec.md US6 scenarios 1–4, US5 scenario 3 and the table in plan.md → "Decisions on a name that already exists": same-pool re-enrollment keeps one node and its earlier builds, replaces labels with the newly computed set, refreshes `enrolledAt` and token reference, keeps `firstEnrolledAt`, consumes one token use and records `REENROLLED`; it succeeds in a pool that is at or above its ceiling (spec.md Edge Cases "Ceiling lowered"); move with consent records `MOVED_OUT` and `MOVED_IN` and needs a free place in the target; move without consent, a connected agent, and a node whose `AgentPoolMembershipProperty` was added by editing `config.xml` but which is not in any registry are all `409 name_unavailable` with the node unchanged and no secret returned (R7); two simultaneous re-enrollments of one name yield exactly one success

### Implementation for User Story 6

- [X] T057 [US6] Extend the reserve step in `MAIN/EnrollmentService.java` so that a request whose provisional name is an offline member of the token's own pool reserves a token use but no place, while new and incoming agents reserve both (FR-029); name errors are still reported only at the name step of contracts/enrollment-api.md → Processing order
- [X] T058 [US6] Extend the commit step in `MAIN/EnrollmentService.java` with the full decision table of plan.md → "Decisions on a name that already exists" (FR-027): refresh in place with `Nodes.replaceNode(old, new)`; move when the source pool's data-model.md `AgentPool.allowedMoveTargets` names the token's pool, updating both registries under the single commit lock and appending entries to both pools' Activity; refuse connected agents and everything else without reading or changing the node; membership decided from registries only (R7)
- [X] T059 [US6] Run `mvn -pl test test -Dtest='jenkins.agents.pools.EnrollmentReturningTest+EnrollmentEndpointTest+EnrollmentConcurrencyTest'`; fix until T056 passes and the US1 suites still pass

**Checkpoint**: Recycled machines keep one clean entry; promotion between pools works by consent only

---

## Phase 9: User Story 7 - Only machines the team's inventory knows about can join (Priority: P3)

**Goal**: A pool can consult an administrator-approved service before admitting a machine, with strict destination, redirect, time and size rules, and a Test hook action.

**Independent Test**: Configure a hook on a permitted destination that refuses one hostname and allows another with an extra permitted label; enroll both; then try a hook on a destination that is not permitted (quickstart.md Scenario 5).

### Tests for User Story 7 ⚠️

- [X] T060 [P] [US7] Unit tests `UNIT/HookDecisionTest.java`: accepted and rejected response shapes per contracts/admission-hook.md → Response (missing or non-boolean `allow`, non-string reason, non-array or non-string labels, non-object body, reason truncation)
- [X] T061 [P] [US7] Functional tests `FUNC/AdmissionHookTest.java` with a loopback HTTP server, covering spec.md US7 scenarios 1–7 and every row of contracts/admission-hook.md → "Rules the controller applies": allow with labels (only permitted, well-formed labels applied; others recorded); refuse → `403 hook_denied` with the reason and no token use; unreachable and 10-second timeout under both `REFUSE` and `ALLOW`; non-200, non-JSON, malformed decision and body over 64 KB → `503 hook_invalid_response` under both settings; slow-streaming body cut off at the total budget; redirect to a permitted origin followed, to a non-permitted origin not followed with zero requests received there, fourth redirect refused; shared secret sent only to the configured origin over `https` and never on a redirect hop to another origin; saving a non-permitted address, an address with user-info, a non-http scheme, or a secret with an `http` address is rejected and no request leaves the controller; a saved address whose origin was later removed from the permitted list is not called; the request body matches contracts/admission-hook.md → Request and contains no token value, prefix or hash; one enrollment held by a 10-second hook does not delay another in the same pool (SC-003); the in-flight cap answers `503 busy` with `Retry-After` and never fails open (R16); Test hook is refused for readers, for GET and without a crumb, sends `test: true`, shows status, at most 30 headers and 4 KB of body as plain text, and appends a `HOOK_CALL` entry; the secret never appears in the settings page, Activity or logs (FR-046)

### Implementation for User Story 7

- [X] T062 [P] [US7] Implement `MAIN/HookDecision.java`: strict parsing into data-model.md `HookDecision.allow`, `HookDecision.reason` and `HookDecision.labels`; anything else is "no well-formed decision"
- [X] T063 [US7] Implement `MAIN/AdmissionHookClient.java` (depends on T062, T005): one outbound call per R15 — origin re-checked against the pool's current permitted destinations before every request and every hop, JDK HTTP client from `ProxyConfiguration.newHttpClientBuilder()` with automatic redirects off, manual redirect handling, the secret rule, a single total time budget and the read limit from plan.md → Constraints; returns one of: decision, unreachable, no well-formed decision, plus status, duration, bounded headers and bounded body excerpt for Test hook and Activity; controller-wide in-flight cap with a system property per R16
- [X] T064 [US7] Add the hook settings to `MAIN/AgentPool.java`: data-model.md `AgentPool.hook.url`, `AgentPool.hook.secret` and `AgentPool.hook.onUnreachable` with their validation in the T011 validator and inclusion in `applySettings` as maintainer fields; the secret is write-only (an empty submission keeps the stored one, an explicit clear removes it) and is reported only as "has secret"; add `testHook()` with `checkMaintainer()` that calls T063 with the sample payload and appends `HOOK_CALL`
- [X] T065 [US7] Insert the hook step into `MAIN/EnrollmentService.java` between reserve and commit, outside every lock (R8 step 2): payload per contracts/admission-hook.md → Request; map outcomes to `hook_denied`, `hook_unavailable`, `hook_invalid_response`, `busy` or continue according to `AgentPool.hook.onUnreachable`; release the reservation on refusal; pass `HookDecision.labels` into the label computation of T054 as further candidates; append a `HOOK_CALL` entry with `ActivityEntry.hookUrl`, `ActivityEntry.hookStatus`, `ActivityEntry.hookDurationMs` and, only when the answer was not a well-formed success, `ActivityEntry.hookExcerpt` (FR-048)
- [X] T066 [US7] Add the `@POST` `doTestHook` action to `MAIN/AgentPoolSettings.java` and the result view `RES/AgentPoolSettings/testHookResult.jelly` (+ `.properties`) rendering status, headers and body excerpt as plain text (FR-047)
- [X] T067 [US7] Add the admission-hook section to `RES/AgentPoolSettings/index.jelly`: address, secret as a password field that never renders the stored value, *If the hook is unreachable* choice, the list of permitted destinations for reference, and the Test hook button (acts on the saved hook)
- [X] T068 [US7] Run `mvn -pl core test -Dtest='jenkins.agents.pools.HookDecisionTest'` and `mvn -pl test test -Dtest='jenkins.agents.pools.AdmissionHookTest'`; fix until T060–T061 pass

**Checkpoint**: Pools can gate admission on a team service without letting the controller call anything an administrator has not approved

---

## Phase 10: User Story 8 - Developers see what a pool offers (Priority: P3)

**Goal**: Any reader sees each pool's labels, online / ceiling counts, 24-hour utilization, statistics and agents, with no secrets and no management actions.

**Independent Test**: As a read-only user open the list, a pool's Overview and Agents tabs and its Activity; labels, counts and utilization are shown; no source addresses, hook details, tokens or actions are.

### Tests for User Story 8 ⚠️

- [X] T069 [P] [US8] Functional tests `FUNC/AgentPoolOverviewTest.java` covering spec.md US8 scenarios 1–3: Overview shows utilization and statistics after enrollments, refusals and a build (enrollments over time, refusals by reason code, mean time from enrollment to first build) (FR-007, FR-050); hourly counters survive a restart; Agents tab lists name, status, labels, executors, enrollment time, token note, image fact and last build for a reader with no disconnect / remove / keep controls (FR-037); the reader's Activity page source contains no source address, facts, hook address or hook excerpt while the maintainer's does (FR-049)

### Implementation for User Story 8

- [X] T070 [P] [US8] Implement `MAIN/PoolStatistics.java` per data-model.md → PoolStatistics and R18: hourly buckets persisted in `stats.xml`, the in-memory 24-hour ring of one-minute samples, and read-only summaries for the Overview
- [X] T071 [US8] Record statistics where events happen: enrollments and refusals by reason code in `MAIN/EnrollmentService.java`, hook latency buckets in `MAIN/AdmissionHookClient.java` (skip if US7 is not yet built), and the first build on a member — an `ExecutorListener` added to `MAIN/AgentPoolListeners.java` that sets data-model.md `PoolMember.firstBuildAt` once and adds the enrollment-to-first-build time
- [X] T072 [US8] Add sampling and statistics saving to `MAIN/AgentPoolMaintenance.java`: per pool, agents online and busy / total executors each minute; save `stats.xml` (R18)
- [X] T073 [US8] Create the Agents view `RES/AgentPool/agents.jelly` and `agents.properties`: the columns of FR-037 for all readers, with an action column left for T080; add `getAgents()` row objects to `MAIN/AgentPool.java` built from the registry and the live computer
- [X] T074 [US8] Extend the Overview `RES/AgentPool/index.jelly` (and `.properties`) with 24-hour executor utilization and the statistics of FR-050, rendered server-side with existing components and no inline script (R22)
- [X] T075 [US8] Run `mvn -pl test test -Dtest='jenkins.agents.pools.AgentPoolOverviewTest'`; fix until T069 passes

**Checkpoint**: Pools are discoverable by every reader without exposing anything restricted

---

## Phase 11: User Story 9 - Agents that vanish are cleaned up; maintainers remove agents (Priority: P3)

**Goal**: Offline pool agents are removed after the pool's retention time unless marked *Keep*; maintainers disconnect, remove and keep agents of their own pool only.

**Independent Test**: Enroll two agents, mark one *Keep*, take both offline past the retention time — only the unmarked one is removed; a maintainer cannot remove a node that is not in their pool.

### Tests for User Story 9 ⚠️

- [X] T076 [P] [US9] Functional tests `FUNC/AgentPoolAgentsTest.java` covering spec.md US9 scenarios 1–3: retention removes an unmarked offline member after the pool's `retentionMinutes` with an `AGENT_REMOVED` entry and leaves a *Keep* one; a changed retention time applies without restart (FR-009); a controller restart does not cause immediate mass removal (R18); hand-made nodes and members of other pools are never auto-removed; maintainer disconnect / remove / keep succeed on a member and record the actor (`AGENT_DISCONNECTED`, `AGENT_REMOVED`, `KEEP_CHANGED`); the same actions on a member of another pool, a hand-made node, the built-in node and a node carrying only a forged membership property are refused with the node unchanged; readers, GET and crumb-less requests are refused; a maintainer still cannot open the node's own configure or delete URLs (FR-038)

### Implementation for User Story 9

- [X] T077 [US9] Add agent model methods to `MAIN/AgentPool.java`: `disconnectAgent(name)`, `removeAgent(name)` and `setKeep(name, keep)` — `checkMaintainer()`, then `requireMember(name)` against this pool's registry, then the node operation as `ACL.SYSTEM2` with the acting user in the offline cause and the Activity (R21); `setKeep` updates data-model.md `PoolMember.keep`
- [X] T078 [US9] Implement `MAIN/AgentPoolAgents.java` bound at `/agent-pools/<pool>/agents/<agent>/` from `MAIN/AgentPool.java`: `@POST` actions `disconnect`, `remove` and `keep` per contracts/web-ui.md → Actions delegating to T077; unknown and non-member names answer identically
- [X] T079 [US9] Add retention to `MAIN/AgentPoolMaintenance.java`: maintain data-model.md `PoolMember.offlineSince` as described in R18 and remove members offline longer than `AgentPool.retentionMinutes` unless `PoolMember.keep`, through `removeMember` with a retention reason (FR-039)
- [X] T080 [US9] Add the maintainer-only Disconnect / Remove / Keep controls and the Keep indicator to `RES/AgentPool/agents.jelly` (created in T073; if US8 is not yet built, create the view with the FR-037 columns first)
- [X] T081 [US9] Run `mvn -pl test test -Dtest='jenkins.agents.pools.AgentPoolAgentsTest'`; fix until T076 passes

**Checkpoint**: Elastic fleets leave no dead entries, and maintainer rights stop at their own pool's members

---

## Phase 12: User Story 10 - Automation reads and drives pools (Priority: P3)

**Goal**: Four CLI commands and the read-only remote API expose pools with exactly the access rules and redactions of the pages.

**Independent Test**: Run each command as administrator, maintainer and reader and compare with the access table; read a pool through the remote API as each and confirm no token value or hook secret ever appears (quickstart.md Scenarios 3 and 6).

### Tests for User Story 10 ⚠️

- [X] T082 [P] [US10] Functional tests `FUNC/AgentPoolCommandsTest.java` with `CLICommandInvoker`, covering spec.md US10 scenarios 1–2 and every "Rejected" line and exit code of contracts/cli.md: `list-agent-pools` output for a reader; `create-enrollment-token` defaults, prints only the value on standard output, attributes the token to the caller, rejects `--ttl 0`, `--ttl unlimited` (with the explanation required by FR-012), other lifetimes and out-of-range `--uses`; unknown pool and non-maintainer give the same error; `revoke-enrollment-token` with a unique prefix, no match and an ambiguous prefix (nothing revoked), and default-token replacement; `remove-pool-agent` on a member, on a member of another pool, on a hand-made node and on the built-in node (identical refusal, node unchanged)
- [X] T083 [P] [US10] Functional tests `FUNC/AgentPoolsApiTest.java` covering spec.md US10 scenario 3 and contracts/remote-api.md: list and pool JSON and XML at `depth` 0–3 and with `tree=` selectors as reader, maintainer and administrator; `tokens` and `settings` are `null` for a reader; snippets always carry `<ENROLLMENT-TOKEN>` for every caller; reader Activity is redacted; for every caller the full serialised output contains no token value, token hash, default token value or hook secret (searched as literal strings) and `settings.hook.hasSecret` is a boolean; an unknown pool answers "not found"; anonymous without read access is refused

### Implementation for User Story 10

- [X] T084 [US10] Add the CLI description and error texts for all four commands to `RES/Messages.properties`
- [X] T085 [P] [US10] Implement `MAIN/ListAgentPoolsCommand.java` (`list-agent-pools`) per contracts/cli.md
- [X] T086 [P] [US10] Implement `MAIN/CreateEnrollmentTokenCommand.java` (`create-enrollment-token`) per contracts/cli.md, delegating to `AgentPool.createToken` (T043)
- [X] T087 [P] [US10] Implement `MAIN/RevokeEnrollmentTokenCommand.java` (`revoke-enrollment-token`) per contracts/cli.md: prefix matching on data-model.md `EnrollmentToken.prefix` within the named pool only, delegating to `AgentPool.revokeToken` (T043)
- [X] T088 [P] [US10] Implement `MAIN/RemovePoolAgentCommand.java` (`remove-pool-agent`) per contracts/cli.md, delegating to `AgentPool.removeAgent` (T077)
- [X] T089 [US10] Make `MAIN/AgentPools.java` and `MAIN/AgentPool.java` `@ExportedBean`s with `getApi()` and dedicated export types per R23 and contracts/remote-api.md: every `@Exported` getter applies the viewer-dependent rule itself (`null` for `tokens` / `settings` unless maintainer; reader vs maintainer Activity views; Bootstrap always with the placeholder); no exported type has a field for a token value, hash or hook secret; persistent classes are not exported directly
- [X] T090 [US10] Run `mvn -pl test test -Dtest='jenkins.agents.pools.AgentPoolCommandsTest+AgentPoolsApiTest'`; fix until T082–T083 pass

**Checkpoint**: All user stories are independently functional on pages, command line and remote API

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, the feature switch end to end, the cross-route negative audit, and repository quality gates.

- [X] T091 [P] Create the in-product documentation `RES/AgentPools/help.jelly` and `help.properties` (FR-057, R24): permitted labels (including the two residual risks from research.md → "Risks carried forward" about labels used only by jobs and about `Computer.CONFIGURE`), permitted hook destinations, migrating from the Swarm plugin (`-labels`, `-name`, `-executors` → enrollment body), the feature switch, and the note that a node's connection secret is tied to its name; link it from `RES/AgentPools/index.jelly`
- [X] T092 [P] Create inline field help `RES/AgentPoolSettings/help-*.html` for every Settings field (labels, executors, maximum executors, remote root, retention, allowed moves, ceiling, maintainers, permitted labels, permitted hook destinations, hook address, hook secret, unreachable behaviour) and wire the `help` attributes in `RES/AgentPoolSettings/index.jelly`
- [X] T093 [P] Functional test `FUNC/AgentPoolsFeatureSwitchTest.java` (quickstart.md Scenario 7, FR-056): with `jenkins.agents.pools.AgentPools.disabled=true`, every URL in contracts/web-ui.md, the enroll address (with a valid token), the remote API and the four commands answer as non-existent; no Agent Pools link in the side panel, Nodes page or Manage Jenkins; previously enrolled agents still load as ordinary nodes, show their membership summary and are not auto-removed
- [X] T094 [P] Functional test `FUNC/AccessMatrixTest.java`: one parameterised walk over every row of the FR-053 table × {administrator, maintainer, maintainer of another pool, reader, anonymous} × {page action, CLI, remote API} asserting allow or refuse, closing any gap left by the per-story suites (SC-005, SC-006)
- [X] T095 Review all classes in `MAIN/` for repository conventions: `@Restricted(NoExternalUse.class)` on everything not meant as API, `@since TODO` on public types, license headers, no secrets in `toString()` or log statements, loggers at appropriate levels, every `do*` action annotated `@POST`/`@RequirePOST`, every view `escape-by-default='true'`
- [X] T096 Run `mvn spotless:apply` then `mvn spotless:check` and `yarn lint` from the repository root and fix everything reported in the files this feature added or edited
- [X] T097 Run the full feature suites `mvn -pl core test -Dtest='jenkins.agents.pools.*Test'` and `mvn -pl test test -Dtest='jenkins.agents.pools.*Test'`, plus the neighbouring suites touched by shared code (`mvn -pl test test -Dtest='hudson.model.ComputerSetTest+jenkins.agents.*Test'`); fix regressions
- [X] T098 Walk through quickstart.md Scenarios 1–7 against `mvn -pl war hpi:run` and record any deviation as a fix or as a correction to quickstart.md; time one enrollment without a hook to confirm SC-003's half-second target and one snippet boot to confirm SC-001

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories
- **User Stories (Phases 3–12)**: All depend on Foundational
- **Polish (Phase 13)**: Depends on all stories that are to ship

### User Story Dependencies

| Story | Needs | Notes |
|---|---|---|
| US1 (P1) | Foundational | Pools and tokens come from the model in tests |
| US2 (P1) | Foundational | Independent of US1; its "applies to the next enrollment" test needs US1 |
| US3 (P1) | Foundational | Its enrollment assertions need US1; tab is reachable through the frame from T013 |
| US4 (P2) | Foundational | End-to-end snippet test needs US1 |
| US5 (P2) | US1 | Extends `EnrollmentService` |
| US6 (P2) | US1; US5 for the "labels replaced" assertion | Extends `EnrollmentService` |
| US7 (P3) | US1, US2 (Settings form); US5 for hook labels | Extends `EnrollmentService`, `AgentPool`, Settings |
| US8 (P3) | US1 for data | Hook latency statistics need US7 |
| US9 (P3) | US1 for members; US8 for the Agents view (or create it in T080) | |
| US10 (P3) | US3 (T043) for token commands; US9 (T077) for `remove-pool-agent`; US4, US7, US8 for the corresponding API properties | |

Files edited by several stories — do these tasks one after another, never in parallel: `EnrollmentService.java` (T027 → T054 → T057 → T058 → T065 → T071), `AgentPool.java` (T011 → T033 → T034 → T043 → T044 → T050 → T064 → T073 → T077 → T078 → T089), `AgentPools.java` (T012 → T028 → T036 → T089), `AgentPoolMaintenance.java` (T014 → T049 → T072 → T079), `AgentPoolListeners.java` (T029 → T071), `AgentPoolSettings/index.jelly` (T035 → T067 → T092), `Messages.properties` (T001 → T039 → T084).

### Within Each User Story

- Test tasks first; they fail until the story's implementation is complete
- Pure-logic classes before the service, the service before the endpoint or tab object, model methods before views
- The story's final "run … fix until … pass" task closes it

### Parallel Opportunities

- Phase 2: T003–T008 together; T015–T017 together once their classes exist
- US1: T019–T022 (tests) together; T023–T026 together
- US2: T031–T032 together; T035, T037, T038 together once T033–T034 and T036 define the model surface
- US7: T060–T061 together; T062 alongside the tests
- US10: T082–T083 together; T085–T088 together after T084
- Polish: T091–T094 together
- After Phase 2, US2, US3 and US4 touch mostly different files from US1 and can be staffed in parallel with it, coordinating on `AgentPool.java`

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests UNIT/EnrollmentRequestTest.java"                     # T019
Task: "Unit tests UNIT/AgentNamesTest.java"                            # T020
Task: "Functional tests FUNC/EnrollmentEndpointTest.java"              # T021
Task: "Functional test FUNC/EnrollmentConcurrencyTest.java"            # T022

# Launch the independent classes for User Story 1 together:
Task: "Implement MAIN/EnrollmentRefusal.java"                          # T023
Task: "Implement MAIN/EnrollmentRequest.java"                          # T024
Task: "Implement MAIN/AgentNames.java"                                 # T025
Task: "Implement MAIN/AgentPoolMembershipProperty.java + summary view" # T026
```

## Parallel Example: User Story 10

```bash
# After T084 (message keys):
Task: "Implement MAIN/ListAgentPoolsCommand.java"            # T085
Task: "Implement MAIN/CreateEnrollmentTokenCommand.java"     # T086
Task: "Implement MAIN/RevokeEnrollmentTokenCommand.java"     # T087
Task: "Implement MAIN/RemovePoolAgentCommand.java"           # T088
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: T030 green — enrollment, refusals and concurrency proven by the functional suites

US1 alone proves the core and its safety properties but has no pages: pools and tokens exist only through the model (tests, script console). The first increment a team can actually use is **all three P1 stories (Phases 3–5)**; plan the first demo there (quickstart.md Scenarios 1–3).

### Incremental Delivery

1. Setup + Foundational → model ready
2. US1 → enrollment proven (MVP core)
3. US2 + US3 → usable from the pages (first demo / first release candidate)
4. US4, US5, US6 → fleets: snippets and rotation, capability labels, returning machines
5. US7, US8, US9, US10 → hook, discovery, clean-up, automation
6. Polish → documentation, feature-switch and access-matrix suites, lint, quickstart walk-through

### Parallel Team Strategy

1. Whole team: Setup + Foundational
2. Then: Developer A — US1 → US5 → US6 → US7 (owns `EnrollmentService.java`); Developer B — US2 → US4 → US8; Developer C — US3 → US9 → US10
3. Agree the order of edits to `AgentPool.java` using the chain listed under "User Story Dependencies"

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks; [P] tasks do not edit `Messages.properties` (views use their own `.properties`)
- Access checks live in the model methods (`AgentPools`, `AgentPool`); pages, CLI commands and exported getters only delegate (R4). A task that adds a route must not add its own copy of a rule
- "Member" always means the pool's registry says so (R7); never read `AgentPoolMembershipProperty` to decide anything
- Token values, token hashes and the hook secret must not reach logs, Activity, exceptions, the remote API or the hook (FR-015, FR-046); tests search for them as literal strings
- Field rules are defined once in data-model.md; tasks cite `Entity.field` instead of repeating them — implement from the cited definition
- Do not relax any of the spec's departures from the PRD (spec.md → Assumptions); they are still awaiting confirmation by the PRD owners
- Commit after each task or logical group; stop at any checkpoint to validate the story independently

---

## Implementation Notes

Decisions and deviations recorded while carrying out the tasks (nobody was available to confirm them):

- **Test commands (T059, T090, T097)**: the `-Dtest='pkg.A+B'` form selects no tests with this build's Surefire and still reports success. The suites were run with a wildcard (`jenkins.agents.pools.*Test`) or comma-separated fully qualified names instead.
- **T096**: `mvn spotless:apply`/`spotless:check`, Checkstyle, SpotBugs and the access-modifier check pass for `core`, and `spotless:check` and Checkstyle pass for `test`. `yarn lint` was not run: yarn is not installed on the build machine. The feature adds no JavaScript, TypeScript or SCSS.
- **T097**: 145 unit tests in `core` and 119 functional tests in `test` (the feature suites plus `hudson.model.ComputerSetTest`) pass.
- **T098**: a controller could not be started outside the test harness on the build machine (it has no fonts, and Jenkins refuses to start without working AWT), so the quickstart scenarios were not walked through by hand. They are exercised by the functional suites over HTTP against the test harness's controller, including the generated shell snippets being run and a real `agent.jar` connecting. Measured there: one enrollment without a hook took 33 ms on average (worst 75 ms of 30); enrollment to agent online took about 2.3 s. The Kubernetes and Windows snippets are checked for content only.
- **Exported agent rows**: `AgentPool` exports its agent rows from `getAgentRows()` under the name `agents`, because `getAgents(String)` is the URL binding for a single agent's actions.
- **Helper classes not named in the plan**: `JsonText` (JSON writer for Activity lines, responses and hook payloads), `CliSupport` (shared CLI lookups) and, in tests, `AgentPoolsTestSupport`.
- **Snippets**: the systemd snippet is an installer script that writes the unit and its start script; the Windows snippet registers a start-up scheduled task. The shell snippets fall back to `uname -n` when `hostname` is not installed.
- **Last build per agent** is tracked in memory only and is empty after a restart, like the 24-hour utilization (R18).
- **Refusal order**: a full pool is reported (`409 pool_full`) before the requested name is examined.
- **`Authorization: Basic …` on the enroll address** is answered by Jenkins' own basic-authentication filter before the endpoint is reached, so that one response is a 401 with a different body from the endpoint's uniform 401.
- **Token use limit under name contention**: when simultaneous requests share a token and also collide on a name, fewer than the token's limit may succeed, because a request refused for its name gives its reserved use back after others were already turned away. The limit is never exceeded.
- **`ComputerSet/index.properties`** was not needed for the Agent Pools link and was not added.
