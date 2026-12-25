---

description: "Task list for Inbound Webhook Triggers"
---

# Tasks: Inbound Webhook Triggers

**Input**: Design documents from `/specs/001-inbound-webhook-triggers/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (http-endpoints.md, cli-commands.md, callback-payload.md), quickstart.md

**Tests**: Included. plan.md ("Testing") requires JUnit 5 unit tests and `JenkinsRule` integration tests written before implementation, and quickstart.md lists them as automated validation. Write each test first and see it fail.

**Organization**: Grouped by user story (priority order from spec.md: P1 → P2 → P3) so each story is independently implementable and testable.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: US1–US8 from spec.md
- `data-model.md` citations use the form `data-model.md Entity.field`; the canonical constraints live there and are not restated.

## Path Conventions

Existing multi-module Maven project. Feature code: `core/src/main/java/jenkins/webhook/` (package `jenkins.webhook`), resources `core/src/main/resources/jenkins/webhook/`, CLI commands in `core/src/main/java/hudson/cli/`, unit tests `core/src/test/java/jenkins/webhook/`, integration tests `test/src/test/java/jenkins/webhook/` and `test/src/test/java/hudson/cli/`. Below, `J/` = `core/src/main/java/jenkins/webhook/`, `R/` = `core/src/main/resources/jenkins/webhook/`, `UT/` = `core/src/test/java/jenkins/webhook/`, `IT/` = `test/src/test/java/jenkins/webhook/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Package skeleton and shared resources

- [ ] T001 Create the package directories `core/src/main/java/jenkins/webhook/`, `core/src/main/resources/jenkins/webhook/`, `core/src/test/java/jenkins/webhook/`, `test/src/test/java/jenkins/webhook/` with a `package-info.java` in `J/` marking the package `@Restricted(NoExternalUse.class)` (plan.md Constitution Check)
- [ ] T002 [P] Create `R/Messages.properties` with the initial keys (feature name, outcome names, common errors); every later task adds its strings here, never inline
- [ ] T003 [P] Add the shared test helper `IT/WebhookTestSupport.java` (create job, create hook, sign body with HMAC-SHA256, POST to `/webhook/<id>/`, local HTTP receiver for callbacks) used by all integration tests

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, storage, verification and plumbing every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests (write first)

- [ ] T004 [P] Unit test `UT/SignatureVerifierTest.java`: valid/invalid `sha256=` HMAC, GitLab token, missing header, constant-time comparison path (FR-006, research R4)
- [ ] T005 [P] Unit test `UT/JsonPathSubsetTest.java`: `$`, `.name`, `[n]`, `['name']`, not-found, rejected syntax (filters, wildcards), 4 KB truncation (FR-014, research R10)
- [ ] T006 [P] Unit test `UT/DeliveryMaskingTest.java`: credential headers (`X-Gitlab-Token`, signature headers, `Authorization`, cookies, any header containing token/secret/signature/authorization/cookie) stored as `***` (FR-024, research R12); and `UT/DeliveryStoreTest.java` for atomic claim under concurrency, pruning to history size, index rebuild from files (FR-016, research R5)
- [ ] T007 [P] Integration test `IT/WebhookJobPropertyRoundTripTest.java`: hooks, owner and change log survive `config.xml` save/load and `update-job`; secret is encrypted in XML (FR-005a, FR-031)

### Implementation

- [ ] T008 [P] Implement `J/WebhookPreset.java` enum: header names, event header, delivery-ID header, ref path, default mappings and event lists for GITHUB, GITLAB, BITBUCKET_CLOUD, GENERIC (FR-006, FR-007, FR-010, FR-012–FR-014, research R14); cites `data-model.md Hook.preset`
- [ ] T009 [P] Implement `J/SignatureVerifier.java` (HMAC-SHA256 via `javax.crypto.Mac`, `MessageDigest.isEqual`, GitLab token) to pass T004
- [ ] T010 [P] Implement `J/JsonPathSubset.java` to pass T005; used for validation of `data-model.md Hook.mappings` ("path must parse")
- [ ] T011 [P] Implement `J/Webhook.java` (hook model + `ChangeLogEntry`) per `data-model.md` Hook.id, Hook.name, Hook.preset, Hook.secret (`Secret`), Hook.owner, Hook.events, Hook.refPattern, Hook.mappings, Hook.alsoStart, Hook.allowedQueryParams, Hook.callbackUrl, Hook.enabled, Hook.changeLog; ID generation with `SecureRandom` (research R4); append-only log entries with kind and changed field names (FR-002, FR-032)
- [ ] T012 Implement `J/WebhookJobProperty.java` (`JobProperty<Job<?,?>>`, creates on demand, max 20 hooks per FR-001, lookup by hook id, owner for `data-model.md Hook.owner`) to pass T007 (depends on T011)
- [ ] T013 [P] Implement `J/WebhookGlobalConfiguration.java` (`GlobalConfiguration`) with `data-model.md Webhook settings.workers`, `Webhook settings.historySize`, `Webhook settings.callbackTimeoutSeconds`, `Webhook settings.callbackDestinationRules`, plus `R/WebhookGlobalConfiguration/config.jelly` under Overall/Administer (FR-034, FR-033)
- [ ] T014 Implement `J/Delivery.java` and `J/DeliveryStore.java`: one file per delivery under `<job rootDir>/webhooks/<hook-id>/deliveries/` using `AtomicFileWriter`, per-hook striped lock, atomic check-and-claim, pruning to history size, masking at write time, fields per `data-model.md Delivery.id`, Delivery.headers, Delivery.body, Delivery.outcome, Delivery.mappedParameters, Delivery.builds, Delivery.callback to pass T006 (depends on T012, T013)
- [ ] T015 [P] Implement `J/WebhookCause.java` + `R/WebhookCause/description.jelly` ("Started by webhook *name* (delivery *id*) from *source IP*", optional redelivering user) (FR-036, data-model.md Cause)
- [ ] T016 [P] Implement `J/WebhookMetrics.java` (deliveries per outcome, accept latency, queue depth, start latency, callback result; names from research R9; resolve the registry as noted in R9) (FR-037)
- [ ] T017 [P] Implement `J/WebhookCrumbExclusion.java` exempting `/webhook/` from the crumb check (research R3)
- [ ] T018 Add the feature-disable switch: system property `jenkins.webhook.WebhookRootAction.DISABLED` read in one helper in `J/WebhookGlobalConfiguration.java` and consumed by every entry point (FR-034, research R16)

**Checkpoint**: Foundation ready - user story work can begin

---

## Phase 3: User Story 1 - Create a hook and start builds from a forge push (Priority: P1) 🎯 MVP

**Goal**: Create a hook on a job's Webhooks page, receive a signed delivery, answer 202 and start a build with mapped parameters.

**Independent Test**: Create a Generic hook on a parameterized job, send a signed JSON delivery, verify 202 + delivery ID and a build with mapped parameters; URL query wins; wrong secret → 403; unknown → 404; disabled → 202 `disabled`.

### Tests for User Story 1 ⚠️ (write first)

- [ ] T019 [P] [US1] Unit test `UT/ParameterMapperTest.java`: mapping rows, defaults, query override, `callback_url` not passed as parameter, unknown parameters dropped, non-parameterized job (FR-009, FR-014, FR-015, FR-028)
- [ ] T020 [P] [US1] Integration test `IT/WebhookReceiveTest.java`: 202 with `{"delivery":...}`, 403 missing/wrong secret recorded `rejected`, 404 unknown, 413 over 5 MB, 503 on full queue with `Retry-After`, disabled → 202/`disabled`, GitHub form-encoded `payload=` signed over raw body, per-preset signature and event headers (FR-006–FR-011a, FR-029)
- [ ] T021 [P] [US1] Integration test `IT/WebhookTriggerTest.java`: mapped `BRANCH`/`GIT_SHA`, `?ENV=prod-eu` overrides body value, build cause is `WebhookCause`, build runs as hook owner and is not started if owner lacks Item/Build, deleted owner never falls back to SYSTEM (FR-004, FR-025, SC-003)
- [ ] T022 [P] [US1] Integration test `IT/WebhookPageTest.java` (HtmlUnit): Webhooks link on every job type, create hook shows URL and secret once with copy, list does not show secret, 21st hook refused, Read-only user cannot create (FR-001, FR-005, FR-033)

### Implementation for User Story 1

- [ ] T023 [P] [US1] Implement `J/ParameterMapper.java` (JSONPath rows → parameter values, 4 KB truncation, query override limited by `data-model.md Hook.allowedQueryParams`, reserved `callback_url` from `data-model.md Hook.mappings`)
- [ ] T024 [P] [US1] Implement `J/DeliveryDispatcher.java`: bounded `ThreadPoolExecutor` sized from `Webhook settings.workers` (data-model.md), queue of 1,000, reject-when-full signal, shutdown hook (research R6)
- [ ] T025 [US1] Implement `J/DeliveryProcessor.java` (event/ref filter by `data-model.md Hook.events` and `Hook.refPattern`, map, check `Item.BUILD` as owner via `ACL.as2` per job, schedule through `ParameterizedJobMixIn.scheduleBuild2` with `WebhookCause` + `ParametersAction`, record outcome/reason/builds on the delivery) (FR-007, FR-012, FR-013, FR-025, research R7; depends on T014, T015, T023)
- [ ] T026 [US1] Implement `J/WebhookRootAction.java` (`UnprotectedRootAction` at `/webhook/`): bounded raw-body read (5 MB), secret check via `SignatureVerifier`, per-hook rejected-record cap and rate limit (10/s, small body cap), enabled check, delivery ID extraction, store as `received`, enqueue, answer 202/403/404/413/503 (FR-006, FR-008, FR-010, FR-011, FR-011a, FR-029, research R3/R15; depends on T017, T024, T025)
- [ ] T027 [US1] Implement `J/WebhookActionFactory.java` (`TransientActionFactory<Job>`) and `J/WebhookJobAction.java` with create/save/delete/toggle/regenerateSecret endpoints: all `@POST` + Item/Configure, validation of `data-model.md Hook.name` uniqueness, `Hook.events` minimum, `Hook.mappings` path parse, `Hook.callbackUrl` scheme, user-supplied secret only for GitLab per `data-model.md Hook.secret`, one-time secret display, change-log entries (FR-001, FR-002, FR-005, FR-032, FR-033; depends on T012, T011)
- [ ] T028 [P] [US1] Create `R/WebhookJobAction/index.jelly` (hook list, add form with preset-driven event multi-select / free text for Generic, mapping rows with `f:repeatable`, curl example on Generic hook, copy button, webhook URL) and `R/WebhookJobAction/hook.jelly` (hook page with owner at top, change log); add help `R/help-*.html` files and strings to `R/Messages.properties`
- [ ] T029 [US1] Wire the Webhooks side-panel link for every job type through the action's `getIconFileName/getUrlName` honoring the disable switch (FR-001, FR-034); verify T020–T022 pass

**Checkpoint**: User Story 1 fully functional - MVP

---

## Phase 4: User Story 2 - Developers see why a delivery did or did not build (Priority: P1)

**Goal**: Deliveries tab with outcome, reason, masked received request, mapped parameters, builds.

**Independent Test**: Send a delivery failing the ref filter; Deliveries tab shows `filtered` with "ref X does not match Y" and the masked request.

### Tests for User Story 2 ⚠️

- [ ] T030 [P] [US2] Integration test `IT/WebhookDeliveriesPageTest.java` (HtmlUnit): `filtered` reason text, expanded view shows masked headers/query/body/mapped params, history limited to configured size, history survives restart via `RealJenkinsRule`, builds linked; Read-only user denied, Read+Build allowed (FR-021, FR-022, FR-024, SC-006, research R13)
- [ ] T031 [P] [US2] Integration test `IT/WebhookDeliveriesApiTest.java`: `<job>/webhooks/api/json` has no secrets (Item/Read) and `<job>/webhooks/deliveries/api/json` masks credential headers and requires Item/Read + Item/Build (FR-024, FR-030, SC-009)

### Implementation for User Story 2

- [ ] T032 [US2] Add the reason strings for filter outcomes (event not subscribed, "ref X does not match Y", malformed JSON, job missing, owner lacks permission) in `J/DeliveryProcessor.java` and `R/Messages.properties`
- [ ] T033 [US2] Add deliveries and delivery read endpoints plus `@Exported` JSON data (Item/Read + Item/Build for deliveries; Item/Read for hook list and change log) to `J/WebhookJobAction.java`; apply pruning to `Webhook settings.historySize` with rejected records counted (FR-021, FR-024, FR-033)
- [ ] T034 [P] [US2] Create `R/WebhookJobAction/deliveries.jelly` and `R/WebhookJobAction/delivery.jelly` (list with time, source IP, event, ID, outcome+reason, linked builds, callback outcome; expandable detail; all text escaped, callback response treated as untrusted per FR-027)
- [ ] T035 [US2] Add startup recovery in `J/DeliveryDispatcher.java`: rebuild the delivery index, re-enqueue `received` deliveries, never restart ones with recorded builds (research R6, SC-006); extend T030 to verify

**Checkpoint**: Stories 1 and 2 work independently

---

## Phase 5: User Story 3 - One delivery starts several jobs (Priority: P2)

**Goal**: "Also start" jobs receive builds from the same delivery.

**Independent Test**: Hook with two also-start jobs; one delivery yields three builds; unbuildable job skipped with a reason.

### Tests for User Story 3 ⚠️

- [ ] T036 [P] [US3] Integration test `IT/WebhookAlsoStartTest.java`: three builds from one delivery, each job gets only parameters it defines, job the owner cannot build/see skipped with per-job reason while others start, renamed/deleted job skipped (FR-003, FR-025, edge cases)

### Implementation for User Story 3

- [ ] T037 [US3] Extend `J/DeliveryProcessor.java` to resolve `data-model.md Hook.alsoStart` full names, check Item/Read + Item/Build as owner per job, drop undefined parameters, record per-job skip reasons on the delivery (FR-003, FR-025)
- [ ] T038 [P] [US3] Add also-start editing (full-name list with existence validation) to `J/WebhookJobAction.java` save handling and `R/WebhookJobAction/hook.jelly`

**Checkpoint**: Stories 1–3 work independently

---

## Phase 6: User Story 4 - Result callback to the sender (Priority: P2)

**Goal**: One summary POST when all builds of a delivery finish, with retries and destination restrictions.

**Independent Test**: Delivery with callback URL to a test receiver → exactly one POST with hook, delivery, builds, result; outcome stored; blocked destination makes no request.

### Tests for User Story 4 ⚠️

- [ ] T039 [P] [US4] Unit test `UT/CallbackDestinationPolicyTest.java`: http/https only, loopback/link-local/metadata (169.254.169.254, fd00:ec2::254) blocked by default, admin allow/deny rules, re-check after DNS resolution and at each redirect hop (FR-027, research R11)
- [ ] T040 [P] [US4] Integration test `IT/WebhookCallbackTest.java`: one POST matching `contracts/callback-payload.md`, delivery-supplied URL (mapping or `callback_url` query) else hook URL, worst result, 3 retries with back-off on 5xx/unreachable, redirects followed, proxy used, status/latency/first 4 KB stored and escaped, blocked destination shows reason, pending callback resumes after restart (FR-017–FR-020, FR-027)

### Implementation for User Story 4

- [ ] T041 [P] [US4] Implement destination policy (`J/CallbackDestinationPolicy.java`) from `Webhook settings.callbackDestinationRules` (data-model.md) used by sender and settings form validation
- [ ] T042 [US4] Implement `J/CallbackSender.java`: `ProxyConfiguration.open`, manual redirects (max 5) revalidated per hop and after DNS resolution, timeout from `Webhook settings.callbackTimeoutSeconds`, 3 attempts with 1 s/5 s/25 s back-off, response capped at 4 KB, credential-looking values masked, result stored in `Delivery.callback` (data-model.md) (depends on T041)
- [ ] T043 [US4] Implement `J/CallbackCoordinator.java` (`RunListener`): track pending builds per delivery, send one POST when the last build completes, persist pending state on the delivery and resume on startup (FR-017, research R11; depends on T042)
- [ ] T044 [US4] Resolve the callback URL in `J/DeliveryProcessor.java` (reserved `callback_url` mapping/query, else `data-model.md Hook.callbackUrl`) and show callback outcome in `R/WebhookJobAction/delivery.jelly`

**Checkpoint**: Stories 1–4 work independently

---

## Phase 7: User Story 5 - Retries never double-deploy (Priority: P2)

**Goal**: Repeated delivery IDs are recorded `duplicate` and start nothing, even concurrently.

**Independent Test**: Same delivery ID twice, sequentially and in parallel → one set of builds.

### Tests for User Story 5 ⚠️

- [ ] T045 [P] [US5] Integration test `IT/WebhookDuplicateTest.java`: sequential and concurrent (many threads) same ID → one triggered, others `duplicate`; same ID on a different hook is not a duplicate; `-r<n>` IDs never duplicates (FR-016, SC-004)

### Implementation for User Story 5

- [ ] T046 [US5] Wire the atomic claim of `J/DeliveryStore.java` into `J/WebhookRootAction.java` so a claim failure records `duplicate` and answers 202 without enqueueing; scope index per hook (FR-016, research R5)

**Checkpoint**: Stories 1–5 work independently

---

## Phase 8: User Story 7 - Shared ownership of hooks (Priority: P2)

**Goal**: Teammates edit hooks without changing the owner; widening changes require "Take ownership".

**Independent Test**: Teammate edits a filter (owner unchanged, builds as owner); teammate changes also-start → rejected; Take ownership → builds run as the teammate and the log records it.

### Tests for User Story 7 ⚠️

- [ ] T047 [P] [US7] Integration test `IT/WebhookOwnershipTest.java`: non-owner edits of events/ref pattern/mapping/callback keep owner and are logged; any non-owner also-start change rejected with a "Take ownership" message (research R8, FR-026); `takeOwnership` switches build identity and logs `ownership taken`; owner shown at top of hook page (FR-004, FR-032, FR-033)

### Implementation for User Story 7

- [ ] T048 [US7] Implement the non-owner widening check in the save handler of `J/WebhookJobAction.java` comparing old/new `data-model.md Hook.alsoStart` and rejecting per research R8
- [ ] T049 [US7] Implement `takeOwnership` POST (Item/Configure) updating `data-model.md Hook.owner` and appending `Hook.changeLog` in `J/WebhookJobAction.java`; add owner display and the button to `R/WebhookJobAction/hook.jelly`
- [ ] T050 [US7] Record `edited` entries listing only changed field names (never values, never secrets) in `J/Webhook.java` / `J/WebhookJobAction.java` (FR-032, FR-005a)

**Checkpoint**: Stories 1–5 and 7 work independently

---

## Phase 9: User Story 6 - Redeliver a stored delivery (Priority: P3)

**Goal**: Re-run a stored delivery as a new delivery, as the acting user.

**Independent Test**: Redeliver a filtered delivery as a configure+build user; new `<id>-r1` delivery with `redeliveryOf`, builds run as that user.

### Tests for User Story 6 ⚠️

- [ ] T051 [P] [US6] Integration test `IT/WebhookRedeliverTest.java`: `<orig>-r<n>` ID, `redeliveryOf`/`redeliveredBy` recorded, secret check skipped, builds run as redelivering user only for jobs they may build, not duplicate of original, refused (and not offered) for Read-only and for Configure-without-Build users (FR-023, FR-023a)

### Implementation for User Story 6

- [ ] T052 [US6] Implement `redeliver` POST in `J/WebhookJobAction.java` (Item/Configure + Item/Build) creating a new delivery from the stored one and processing it under the acting user's authentication; extend `J/DeliveryProcessor.java` to accept an explicit run-as identity and `WebhookCause` redelivery user (research R7)
- [ ] T053 [P] [US6] Add the Redeliver button (shown only with permission) to `R/WebhookJobAction/delivery.jelly`

**Checkpoint**: Stories 1–7 work independently

---

## Phase 10: User Story 8 - Administration, CLI/API and migration (Priority: P3)

**Goal**: Admin settings, CLI commands, config round-trip, remote-trigger conversion, hiding the feature.

**Independent Test**: `create-webhook` prints the secret once; `list-webhooks` never does; job config export/import preserves hooks; conversion creates a Generic hook with the old token; disabling hides everything.

### Tests for User Story 8 ⚠️

- [ ] T054 [P] [US8] CLI tests `test/src/test/java/hudson/cli/WebhookCommandsTest.java` for `list-webhooks`, `create-webhook`, `delete-webhook`, `redeliver-webhook`: permissions (exit 3), validation (exit 4), secret only on create, `--secret` only for GitLab (contracts/cli-commands.md)
- [ ] T055 [P] [US8] Integration test `IT/WebhookConvertAndDisableTest.java`: banner on jobs using "Trigger builds remotely", conversion yields Generic hook with old token as secret owned by the converting user while the old trigger still works, disabled-by-system-property hides link/pages/endpoint (404) and menus, admin settings form saves (FR-034, FR-035, research R16)

### Implementation for User Story 8

- [ ] T056 [P] [US8] Implement `core/src/main/java/hudson/cli/ListWebhooksCommand.java` and `DeleteWebhookCommand.java` (`@Extension`, no secrets printed)
- [ ] T057 [P] [US8] Implement `core/src/main/java/hudson/cli/CreateWebhookCommand.java` (options `--name`, `--preset`, `--events`, `--ref-pattern`, `--map`, `--also-start`, `--callback-url`, `--secret`; prints URL path and secret once; shares validation with `J/WebhookJobAction.java` for the `data-model.md` Hook fields it sets) and `RedeliverWebhookCommand.java` (prints new delivery ID, runs as caller)
- [ ] T058 [US8] Implement `J/RemoteTriggerConverter.java` and the `convertRemoteTrigger` POST (Item/Configure) in `J/WebhookJobAction.java`, creating a Generic hook (`data-model.md Hook.preset`) with the remote-trigger token as `Hook.secret` and `Hook.owner` = converting user (FR-035)
- [ ] T059 [US8] Add the **Convert to webhook** banner and help link to `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly` and update related help to point to Webhooks (FR-035)
- [ ] T060 [US8] Ensure `J/WebhookRootAction.java`, `J/WebhookActionFactory.java`, CLI commands and the admin config section all honor the disable switch from T018 (FR-034)

**Checkpoint**: All user stories independently functional

---

## Phase 11: Polish & Cross-Cutting Concerns

- [ ] T061 [P] Review `R/Messages.properties` and Jelly files for hard-coded strings and escape-by-default compliance; ensure no Jelly renders `data-model.md Hook.secret` (SC-009)
- [ ] T062 [P] Add `@since TODO` markers and `@Restricted(NoExternalUse.class)` on all new public types in `core/src/main/java/jenkins/webhook/` and the four CLI commands
- [ ] T063 [P] Metrics test `IT/WebhookMetricsTest.java` verifying outcome counters, queue depth and callback result (FR-037)
- [ ] T064 [P] Performance check against SC-002 (50 deliveries/s, 99% under 200 ms): add `IT/WebhookAcceptLatencyTest.java` exercising the accept path only (signature check, bounded read, file write, enqueue)
- [ ] T065 Run `mvn -pl core,test spotless:apply` then `mvn -pl core,test spotless:check spotbugs:check` and fix findings
- [ ] T066 Run the full automated validation and manual scenario from `specs/001-inbound-webhook-triggers/quickstart.md`

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (1)** → **Foundational (2)** (blocks all stories) → stories → **Polish (11)**
- Story phases in priority order: US1 (3), US2 (4), US3 (5), US4 (6), US5 (7), US7 (8), US6 (9), US8 (10)

### User Story Dependencies

- **US1**: after Foundational; no story dependencies (MVP)
- **US2**: after Foundational; shares `WebhookJobAction.java`/`delivery.jelly` with US1, so build after US1 (UI/endpoint tasks)
- **US3**: extends `DeliveryProcessor` from US1
- **US4**: extends `DeliveryProcessor` and `delivery.jelly`; needs the build/cause from US1
- **US5**: wires into `WebhookRootAction` from US1
- **US7**: extends `WebhookJobAction` save handler from US1/US3 (also-start check)
- **US6**: needs deliveries from US2 and `DeliveryProcessor` from US1
- **US8**: CLI/convert reuse `WebhookJobAction` validation from US1; redeliver CLI needs US6

### Within Each Story

Tests first (must fail) → models/helpers → services → endpoints/views → integration. Tasks touching the same file (`DeliveryProcessor.java`, `WebhookJobAction.java`, `WebhookRootAction.java`, `delivery.jelly`) are not marked [P].

### Parallel Opportunities

- Setup T002/T003; all Foundational tests T004–T007; implementation T008–T011, T013, T015–T017
- Within each story, all `[P]` tests together; US1 T019–T022, T023/T024/T028; US4 T039/T040/T041
- After Foundational and US1, US3/US4/US5/US7 can proceed in parallel with care for shared files

## Parallel Example: Foundational

```bash
Task: "Unit test UT/SignatureVerifierTest.java"
Task: "Unit test UT/JsonPathSubsetTest.java"
Task: "Unit test UT/DeliveryMaskingTest.java and UT/DeliveryStoreTest.java"
Task: "Integration test IT/WebhookJobPropertyRoundTripTest.java"
```

## Parallel Example: User Story 1

```bash
Task: "Unit test UT/ParameterMapperTest.java"
Task: "Integration test IT/WebhookReceiveTest.java"
Task: "Integration test IT/WebhookTriggerTest.java"
Task: "Integration test IT/WebhookPageTest.java"
```

---

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 Setup → Phase 2 Foundational → Phase 3 US1
2. **STOP and VALIDATE** with quickstart steps 1–4

### Incremental Delivery

1. Add US2 (debuggability, also P1) → validate quickstart step 6
2. Add US3, US4, US5, US7 (P2) one at a time, validating quickstart steps 5, 7, 9
3. Add US6, US8 (P3) → quickstart steps 8, 10
4. Polish and full validation

### Parallel Team Strategy

After Foundational: one developer on US1→US2 (shared UI files), others on US4 (callback classes are new files) and US5, then US3/US7 once US1 lands.

## Notes

- [P] = different files, no dependency on incomplete tasks
- Constrained-field citations: Hook.* and Webhook settings.* and Delivery.* fields are cited to `data-model.md` in the implementing tasks (T008, T010–T014, T023, T025, T027, T033, T037, T041–T044, T048–T049, T057–T058)
- Never persist or render a secret or credential header
- Commit after each task or logical group
