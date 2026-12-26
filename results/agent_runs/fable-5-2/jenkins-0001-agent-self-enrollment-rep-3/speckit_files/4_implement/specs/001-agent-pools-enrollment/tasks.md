---

description: "Task list for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input**: Design documents from `/specs/001-agent-pools-enrollment/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Test tasks ARE included. plan.md ("Implementation notes for task generation") requires each slice to land with the checks that concern it, and quickstart.md lists automated security checks that must exist in `core/src/test` and `test/src/test`. Within each story, write the tests first and confirm they fail before implementing.

**Organization**: Tasks are grouped by user story (US1–US10 from spec.md, in priority order) so each story can be implemented and tested as an increment.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US10)
- Every task names the exact file(s) it touches

## Path Conventions

Existing multi-module Maven web application (plan.md "Project Structure"):

- Server code: `core/src/main/java/jenkins/agents/pools/`
- Views, messages, templates, help: `core/src/main/resources/jenkins/agents/pools/`
- Page assets: `src/main/js/pages/agent-pools/`, `src/main/scss/pages/_agent-pools.scss`
- Unit tests (no running Jenkins): `core/src/test/java/jenkins/agents/pools/`
- Jenkins-backed tests (`@WithJenkins`/`JenkinsRule`, JUnit 5): `test/src/test/java/jenkins/agents/pools/`

## Reading the task descriptions

- **Field constraints are not repeated here.** A reference such as `data-model.md` `AgentPool.name` means: implement that field exactly as its row in [data-model.md](./data-model.md) defines it (type, default, rules, who may write). Where a task adds or narrows a rule, it says so.
- `R<n>` refers to the numbered decision in [research.md](./research.md); `FR-…`, `SC-…`, `US<n>-<m>` (story n, acceptance scenario m) refer to [spec.md](./spec.md).
- **Roles** (research R4): *admin* = `checkAdminister()`, *maintainer* = `checkMaintain()`, *reader* = `checkRead()`.
- **Rules that apply to every task** (spec Overview trust boundaries; FR-012, FR-035, FR-047, FR-048):
  1. Every view, `do*` method, exported getter, CLI command and every public getter Stapler could route to calls the pool's check method itself; hiding a control is never the enforcement.
  2. Every state-changing web method is `@POST`, keeps the crumb, and does nothing on `GET`. The only exception is the enrollment endpoint (T033–T035).
  3. Token values and the hook shared secret never go to logs, Activity, exceptions, `toString()` or any response other than the ones a task names explicitly.
  4. Text supplied by a machine or a hook is bounded before it is stored and is only ever rendered as escaped text (`escape-by-default='true'`, never `<j:out>`); no inline script in any view (CSP).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the empty package, resource and asset scaffolding the feature is built in

- [X] T001 Create the package `jenkins.agents.pools` with `core/src/main/java/jenkins/agents/pools/package-info.java` and the message bundle `core/src/main/resources/jenkins/agents/pools/Messages.properties` (English only; follow the conventions of `core/src/main/resources/jenkins/agents/Messages.properties`)
- [X] T002 [P] Create the page asset scaffolding: empty module `src/main/js/pages/agent-pools/index.js`, stylesheet `src/main/scss/pages/_agent-pools.scss` added to `src/main/scss/pages/_index.scss`, and a `pages/agent-pools` entry in `webpack.config.js` (modelled on the `pages/cloud-set` entry); `yarn lint` must pass
- [X] T003 [P] Create the shared test fixture `test/src/test/java/jenkins/agents/pools/PoolTestSupport.java`: a security realm and authorization strategy with an administrator `admin`, a user `maya` and a group `helix-infra` (maintainers-to-be), a read-only user `rob` and a user with no read access; helpers to create a pool as `admin`, create a token, send an enrollment request with raw control over method, path, headers and body, and start a real inbound WebSocket agent from an enrollment response (modelled on `test/src/test/java/jenkins/agents/WebSocketAgentsTest.java`)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Model, persistence, permission checks, the single routing gate and the feature switch. Every user story builds on these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Tests for the foundation

- [X] T004 [P] Unit test `core/src/test/java/jenkins/agents/pools/EnrollmentTokenTest.java`: derived state and precedence (`REVOKED` > `EXPIRED` > `USED_UP` > `ACTIVE`) per data-model.md "EnrollmentToken → State"; there is no way to construct a token without `expiresAt` or with more than 7 days (FR-008); `toString()` contains the prefix only; value is 43 base64url characters and `prefix` is its first 6 (R7); a non-default token object retains no value after creation
- [X] T005 [P] Unit test `core/src/test/java/jenkins/agents/pools/enroll/LabelPolicyValidityTest.java` for label validity exactly as data-model.md "Label" defines it (length bounds, whitespace, control characters, quotes, each expression operator, leading `-`, case sensitivity)
- [X] T006 [P] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/PoolPermissionChecksTest.java` for research R4: `checkRead`/`checkMaintain`/`checkAdminister` for admin, user maintainer, group maintainer, reader and no-read user; maintainer of pool A is only a reader on pool B; a named maintainer without `Jenkins.READ` is refused; `Jenkins.MANAGE` and `Jenkins.SYSTEM_READ` confer nothing beyond read; `anonymous` cannot be named as a maintainer; user and group names are compared with the security realm's `IdStrategy`
- [X] T007 [P] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/PoolPersistenceTest.java`: settings, state and Activity survive a restart in the storage layout of data-model.md "Storage layout"; `nodes/<agent>/config.xml` contains no pool data; start-up reconciliation drops members whose node is gone and never adopts a node into a pool (data-model.md "PoolMember → Invariants"); the Activity file never holds more than 5,000 entries
- [X] T008 [P] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/AgentPoolsGateTest.java` for research R2 in its pre-enrollment form: every `GET`/`POST` under `/agent-pools/` without read access is refused (including `/agent-pools/x/enroll`, which does not exist yet), with read access the list page loads, and an unknown pool gives 404 to a reader

### Implementation of the foundation

- [X] T009 [P] Implement label validity in `core/src/main/java/jenkins/agents/pools/enroll/LabelPolicy.java` (`isValidLabel`, parse a space-separated label string into a validated set) per data-model.md "Label"; computation of agent labels is added in T030
- [X] T010 [P] Create `core/src/main/java/jenkins/agents/pools/Maintainer.java` implementing `data-model.md` `Maintainer.type` and `data-model.md` `Maintainer.name`, with a `matches(Authentication)` method following research R4 (principal for `USER`, authorities for `GROUP`, `IdStrategy` comparison)
- [X] T011 [P] Create `core/src/main/java/jenkins/agents/pools/TokenTtl.java` (enum of the three permitted lifetimes; no value representing "never") and `core/src/main/java/jenkins/agents/pools/EnrollmentToken.java` implementing `data-model.md` `EnrollmentToken.id`, `EnrollmentToken.hash`, `EnrollmentToken.prefix`, `EnrollmentToken.note`, `EnrollmentToken.createdBy`, `EnrollmentToken.systemIssued`, `EnrollmentToken.createdAt`, `EnrollmentToken.expiresAt`, `EnrollmentToken.maxUses`, `EnrollmentToken.uses`, `EnrollmentToken.revokedAt`, `EnrollmentToken.revokedBy`, `EnrollmentToken.defaultToken` and `EnrollmentToken.value`, the transient `pendingUses`, the derived state and the transitions in that section; value generation and hashing per research R7; the only factory takes a `TokenTtl`; the generated value is returned to the caller once and is kept on the object only as `EnrollmentToken.value` allows
- [X] T012 [P] Create `core/src/main/java/jenkins/agents/pools/ReportedFacts.java` and `core/src/main/java/jenkins/agents/pools/PoolMember.java` implementing `data-model.md` `PoolMember.nodeName`, `PoolMember.tokenId`, `PoolMember.tokenNote`, `PoolMember.tokenCreatedBy`, `PoolMember.enrolledAt`, `PoolMember.firstEnrolledAt`, `PoolMember.sourceAddress`, `PoolMember.reported`, `PoolMember.secretNonce`, `PoolMember.keep`, `PoolMember.offlineSince` and `PoolMember.firstBuildAt`; `ReportedFacts` holds only the bounded plain-text values named in `PoolMember.reported` with the limits of contracts/enrollment-api.md "Body"
- [X] T013 [P] Create `core/src/main/java/jenkins/agents/pools/activity/ActivityEntry.java` implementing `data-model.md` `ActivityEntry.at`, `ActivityEntry.type`, `ActivityEntry.actor`, `ActivityEntry.agent`, `ActivityEntry.tokenPrefix`, `ActivityEntry.tokenNote`, `ActivityEntry.tokenCreatedBy`, `ActivityEntry.sourceAddress`, `ActivityEntry.reason`, `ActivityEntry.details` and `ActivityEntry.restrictedBody` (the entry has no field able to hold a token value or hook secret; the `restrictedBody` accessor takes the owning pool and returns null unless `checkMaintain()` passes), and `core/src/main/java/jenkins/agents/pools/activity/ActivityLog.java`: the bounded history and the in-place rolling `UNAUTHORISED_SUMMARY` entry described under that table and in research R13
- [X] T014 Create `core/src/main/java/jenkins/agents/pools/PoolState.java`: the pool's tokens and members persisted to `state.xml`, with the per-pool coalescing writer of research R12 (a committer returns only after a write containing its change is on disk); used for `activity.xml` as well (depends on T011, T012, T013)
- [X] T015 [P] Create `core/src/main/java/jenkins/agents/pools/PoolMetrics.java`: the in-memory measurements listed in data-model.md "PoolMetrics" with recording methods only (display comes in US8, export in US10)
- [X] T016 Create `core/src/main/java/jenkins/agents/pools/AgentPool.java`: fields `data-model.md` `AgentPool.name`, `AgentPool.description`, `AgentPool.labels`, `AgentPool.executorsPerAgent`, `AgentPool.maxExecutorsPerAgent`, `AgentPool.remoteFs`, `AgentPool.remoteFsWindows`, `AgentPool.retentionMinutes`, `AgentPool.acceptedReportedLabels`, `AgentPool.hook` (declared, always null until US7), `AgentPool.agentCeiling`, `AgentPool.maintainers`, `AgentPool.grantedProtectedLabels` and `AgentPool.createdBy`; a validating constructor/setters that reject values outside those rows; `checkRead()`, `checkMaintain()`, `checkAdminister()` and boolean `has…` variants per research R4; the pool `ReentrantLock`, pending-slot counter and `ACTIVE`/`DELETING` lifecycle of data-model.md "AgentPool → Lifecycle"; `config.xml` persistence firing `SaveableListener`; accessors for its `PoolState`, `ActivityLog` and `PoolMetrics` (depends on T009, T010, T014, T015)
- [X] T017 Create `core/src/main/java/jenkins/agents/pools/AgentPools.java`: the instance singleton holding `data-model.md` `AgentPools.pools` and `data-model.md` `AgentPools.protectedLabels`, persisted as in "Storage layout"; the in-memory token index, in-flight name reservations and unknown-pool unauthorised counter listed under that table; loading all pools at start-up with the reconciliation of research R12; `isEnabled()` reading `jenkins.agents.pools.AgentPools.disabled` once at start-up (research R3); lookup helpers `getPool(name)` and `poolOfNode(nodeName)` (depends on T016)
- [X] T018 Create `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java` (`@Extension`, `UnprotectedRootAction`, `StaplerProxy`, URL name `agent-pools`): `getUrlName()`/icon/display name return null when the feature is off or the caller lacks read access where appropriate; `getTarget()` is the single fail-closed gate of research R2 — in this phase it requires `Jenkins.READ` for every request (the enrollment branch is added in T035); `getDynamic(name)` returns the pool only after `checkRead()` and 404 otherwise; plus the list view `core/src/main/resources/jenkins/agents/pools/AgentPoolsAction/index.jelly` (name, description, labels, online/ceiling counts, empty state) (depends on T017)
- [X] T019 Create `core/src/main/java/jenkins/agents/pools/FeatureExtensionFilter.java` (`jenkins.ExtensionFilter`, research R3): when the feature is off, remove every extension whose class is in `jenkins.agents.pools` or a sub-package **except** an explicit keep-list for the membership listener and connection-secret lookup (added in T031 and T032), so an extension added later is switched off by default (depends on T017)

**Checkpoint**: Foundation ready — pools can exist in memory and on disk, every route under `/agent-pools/` requires read access, and T004–T008 pass

---

## Phase 3: User Story 1 - Administrator creates a pool and hands it to a team (Priority: P1) 🎯 MVP

**Goal**: An administrator creates, edits and deletes pools and names maintainers; maintainers edit day-to-day settings of their own pool and nothing else.

**Independent Test**: As `admin`, create a pool with a ceiling and a maintainer group; as a non-admin member of that group, change labels and retention (saved) and try to change the ceiling, the maintainers or another pool (refused, nothing changed).

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T020 [P] [US1] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/PoolCrudTest.java`: US1-1 (pool appears in the list, has exactly one `CURRENT` default token, page shows the six tabs), US1-5 (reader cannot create, edit or delete), US1-6 (delete requires confirmation by `POST`; member agents are disconnected and removed; the pool's tokens leave the token index; an unrelated manual agent is untouched; the pool directory is gone), invalid input refused per the `AgentPool` rows of data-model.md (bad name, duplicate name, ceiling < 1, `executorsPerAgent` > `maxExecutorsPerAgent`), FR-006 (a saved change is effective without restart)
- [X] T021 [P] [US1] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/PoolSettingsAuthorizationTest.java`: US1-2 (maintainer saves each maintainer-writable field); US1-3 (a hand-crafted `configSubmit` from a maintainer that changes `agentCeiling`, `maintainers`, `name` or `grantedProtectedLabels` gets 403 and **no** field of the request is saved; the same request carrying unchanged admin values succeeds); US1-4 (maintainer of A gets 403 on every action and on Tokens/Settings of B); `GET` on `createPool`, `configSubmit`, `doDelete` changes nothing; `POST` without a crumb is refused; each change writes a `SETTINGS_CHANGED` Activity entry naming the actor and the changed setting names but not secret values

### Implementation for User Story 1

- [X] T022 [US1] Add the settings write path to `core/src/main/java/jenkins/agents/pools/AgentPool.java`: nested `MaintainerSettings` and `AdminSettings` binding objects and `doConfigSubmit` per research R4 "Field-level enforcement" and contracts/remote-api.md "Actions" (non-admin submissions bind `MaintainerSettings` only and the whole request is refused with 403 when an admin-only key differs from the current value); `AdminSettings` covers `data-model.md` `AgentPool.agentCeiling`, `AgentPool.maintainers` and `AgentPool.grantedProtectedLabels`; the name is never rebound; `check*` form-validation methods are `POST` and permission-checked like the field they validate; show a warning when the group `authenticated` is named as maintainer; record `SETTINGS_CHANGED`
- [X] T023 [US1] Add pool creation to `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java` (`doCreatePool`, admin only) with the form `core/src/main/resources/jenkins/agents/pools/AgentPoolsAction/_new.jelly`; creation sets `data-model.md` `AgentPool.createdBy`, creates the directory layout and issues the first default token (system-issued, attributed to the creator, 7 days, `EnrollmentToken.defaultToken` = `CURRENT`, value kept as `EnrollmentToken.value` permits) through a single `AgentPool.issueDefaultToken()` method that also registers the hash in the `AgentPools` token index (FR-011)
- [X] T024 [US1] Add pool deletion to `core/src/main/java/jenkins/agents/pools/AgentPool.java` (`doDoDelete`, admin only, `POST`) with the confirmation view `core/src/main/resources/jenkins/agents/pools/AgentPool/delete.jelly`: set `DELETING` under the pool lock, drop the pool's tokens from the token index, disconnect and remove the node of every member through one internal `removeAgent(member, actor, reason)` method that refuses any node that is not a member of this pool, then delete the directory (FR-005; data-model.md "AgentPool → Lifecycle")
- [X] T025 [P] [US1] Create the pool page shell and tabs: `core/src/main/resources/jenkins/agents/pools/AgentPool/tabs.jelly` (shared tab bar: Overview, Agents, Tokens, Bootstrap, Activity, Settings; Tokens and Settings shown only to maintainers), `index.jelly` (Overview: description, labels, online/ceiling counts), and `agents.jelly`, `tokens.jelly`, `bootstrap.jelly`, `activity.jelly` as empty-state views — each view starts with its own permission check (`checkRead()` for Overview/Agents/Bootstrap/Activity, `checkMaintain()` for Tokens) so later stories only add content (research R16)
- [X] T026 [P] [US1] Create `core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly` (starts with `checkMaintain()`): maintainer fields editable, ceiling and maintainers rendered read-only for non-admins, the note that existing agents keep their labels until they next enroll (spec Edge Cases), delete link for admins; add the field help fragments `core/src/main/resources/jenkins/agents/pools/AgentPool/help-labels.html`, `help-agentCeiling.html`, `help-maintainers.html`, `help-retentionMinutes.html`
- [X] T027 [P] [US1] Create `core/src/main/java/jenkins/agents/pools/AgentPoolsLink.java` (`ManagementLink` to `/agent-pools/`, required permission `Jenkins.READ`, hidden when the feature is off) and add its strings plus all US1 view strings to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: US1 is functional and testable on its own — pools can be created, delegated, edited and deleted; T020–T021 pass

---

## Phase 4: User Story 2 - A machine enrolls itself with a token and builds jobs (Priority: P1)

**Goal**: A machine presenting a valid token at `POST /agent-pools/<pool>/enroll` becomes an ordinary inbound WebSocket agent of that pool, with hard limits and a uniform refusal for anything without a valid token.

**Independent Test**: With one pool and one token, send one enrollment request from a client with no Jenkins account, start the agent with the returned values, and run a job restricted to one of the pool's labels on it.

**Scope note**: In this story a resolved name that already belongs to **any** existing node — pool agent or not — is refused with `409 name_conflict` and nothing is modified. Returning agents and moves between pools are opened up deliberately in US6.

### Tests for User Story 2

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T028 [P] [US2] Unit tests `core/src/test/java/jenkins/agents/pools/enroll/EnrollmentRequestTest.java` (every limit and type rule of contracts/enrollment-api.md "Body": 16 KB cap enforced while reading, wrong types, nested `facts`, invalid label, unknown fields ignored, empty body and `{}` valid; the parsed object has no token field) and `core/src/test/java/jenkins/agents/pools/enroll/AgentNamesTest.java` (research R9: precedence `name` → `hostname` → `<pool>-<8 hex>`, character replacement, every refusal rule including the added rule that a name may not equal a protected label, a label on a node outside the pool or a configured label of any pool, case-insensitive collision detection) and `core/src/test/java/jenkins/agents/pools/enroll/LabelPolicyComputeTest.java` (the "Computed agent labels" formula of data-model.md, the recognised sets and aliases of research R11, each exclusion reported with its reason)
- [X] T029 [P] [US2] Jenkins-backed tests in `test/src/test/java/jenkins/agents/pools/`:
  `EnrollmentEndToEndTest.java` — US2-1, US2-2 (real WebSocket agent comes online and runs a Freestyle build restricted to a pool label; add a Pipeline build if a Pipeline job type is available to the `test` module), US2-3 (unlabelled job is not picked up; node is `Mode.EXCLUSIVE`), US2-9 (no session, credentials or crumb), response fields and `Cache-Control: no-store` per contracts/enrollment-api.md "Success", `workDir` from `AgentPool.remoteFsWindows` when the recognised `os` is `windows`, `url` taken from the configured root URL even when the request carries a different `Host`/`X-Forwarded-Host`, `503 controller_url_not_configured` when unset;
  `EnrollmentAuthorizationTest.java` — US2-4: missing header, malformed header, unknown token, expired, revoked, token of another pool and non-existent pool return **byte-identical** status, headers of interest and body; none creates or changes a node, none calls a hook, none adds an individual Activity entry (one rolling summary only, FR-053) and a burst of 10,000 of them evicts nothing; the gate of research R2: `GET`/`PUT` on the enroll path, `/agent-pools/<pool>/enroll/`, `/agent-pools/<pool>/enroll/x`, `/agent-pools/<pool>/enroll;x`, `/agent-pools/<pool>/enroll/../tokens` and encoded variants reach nothing without read access, and no other path is exempt from the crumb;
  `EnrollmentLimitsTest.java` — US2-5, US2-6, US2-7 (50 simultaneous requests, single-use token, start latch → exactly 1 success), US2-8 (ceiling 40, 39 members, 20 simultaneous → exactly 1 success, 40 members), every refusal leaves `uses` and member count unchanged, pool deleted while requests are in flight leaves no member or node behind;
  `EnrollmentErrorContractTest.java` — every row of contracts/enrollment-api.md "Errors" and the processing order (an exhausted token gets `409 token_exhausted` before body validation; an invalid body with a bad token gets 401), messages name no other pool, agent or internal path;
  `PoolAgentSecretTest.java` — research R6: the secret returned by enrollment is the one the node page shows and the one accepted on the WebSocket and TCP paths; a secret obtained for name X no longer connects after X is removed and re-created by hand or enrolled again; the name-derived legacy secret does not connect a pool agent; non-pool agents are unaffected;
  `MembershipIntegrityTest.java` — FR-026: `POST config.xml`, `update-node`, `create-node` and the node configuration page cannot add, change or remove membership; deleting the node removes the member and frees the slot; renaming the node keeps membership and the slot

### Implementation for User Story 2

- [X] T030 [US2] Extend `core/src/main/java/jenkins/agents/pools/enroll/LabelPolicy.java` with the full "Computed agent labels" computation of data-model.md and research R11 (pattern matching for `data-model.md` `AgentPool.acceptedReportedLabels`, recognised OS/architecture sets and aliases, subtraction of protected labels outside `data-model.md` `AgentPool.grantedProtectedLabels`, subtraction of other nodes' names and the built-in node's name and labels), returning the applied set and a list of (label, reason) left off; and the executor rule of FR-031 against `data-model.md` `AgentPool.executorsPerAgent` and `AgentPool.maxExecutorsPerAgent`, reporting a reduction
- [X] T031 [P] [US2] Create `core/src/main/java/jenkins/agents/pools/PoolAgentSecrets.java` (research R6): a feature-owned `HMACConfidentialKey`, `secretFor(name)` deriving the secret from `data-model.md` `PoolMember.secretNonce` for members and returning empty for non-members; then make the three core edits named in plan.md — `core/src/main/java/hudson/slaves/SlaveComputer.java` (`getJnlpMac()`), `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java` (`JnlpAgentDatabase.getSecretOf`, which `jenkins.agents.WebSocketAgents` also uses) and `core/src/main/java/jenkins/slaves/EncryptedSlaveAgentJnlpFile.java` (by-name branch) — to consult it first and fall back to the existing derivation only for non-members; the lookup stays active when the feature is off (keep-list of T019) **⚠ Review R6**
- [X] T032 [P] [US2] Create `core/src/main/java/jenkins/agents/pools/PoolMembershipListener.java` (`NodeListener`, research R5): `onDeleted` removes the member and records `AGENT_REMOVED`; `onUpdated` with a changed name moves the member record per `data-model.md` `PoolMember.nodeName`; no code path in this class or anywhere else creates a member from a node; stays active when the feature is off (keep-list of T019)
- [X] T033 [P] [US2] Create `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentError.java` (codes, statuses and JSON shape of contracts/enrollment-api.md "Errors"; one constant 401 response with `WWW-Authenticate: Bearer` reused for every unauthorised case; messages are fixed text except `hook_refused`) and `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentRequest.java` (bounded read and validation per contracts/enrollment-api.md "Body"; the body is not read until the token has been authenticated; no token field; produces `ReportedFacts`)
- [X] T034 [P] [US2] Create `core/src/main/java/jenkins/agents/pools/enroll/AgentNames.java`: normalisation, refusal rules and case-insensitive availability lookup of research R9, including the added rule (**⚠ Review R9**); classification of an existing name is limited in this story to `NEW` or `CONFLICT` (see scope note)
- [X] T035 [US2] Add token issuing to `core/src/main/java/jenkins/agents/pools/AgentPool.java`: `createToken(note, TokenTtl, maxUses, creator)` enforcing `data-model.md` `EnrollmentToken.note`, `EnrollmentToken.expiresAt` and `EnrollmentToken.maxUses` (narrowed here: upper bound is the pool's ceiling at the moment of creation), registering the hash in the token index, saving state, and returning the value once to the caller (`checkMaintain()`); used by the Tokens tab (US3) and CLI (US10)
- [X] T036 [US2] Create `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java` implementing contracts/enrollment-api.md "Processing order" with the reserve → hook → commit → release sequence of research R8: authenticate through the token index exactly as research R7 describes (unknown pool takes the same path as a wrong token; the `Authorization` header is read here and nowhere else); early `token_exhausted` check; validate; controller URL from `JenkinsLocationConfiguration` only (FR-033); reserve token use, pool slot and name under the pool lock with no I/O; a hook step that is a no-op while `AgentPool.hook` is null and runs outside every lock; commit under the pool lock re-checking pool lifecycle and name classification, creating the node as the `DumbSlave` described in data-model.md "PoolMember → Invariants" inside `ACL.as2(ACL.SYSTEM2)` with labels and executors from T030, writing the `PoolMember` (new `secretNonce`), converting pending to used, saving state before responding; `finally` releases every reservation; records `ENROLLED`/`REFUSED` Activity entries (with labels left off and executor reduction in `ActivityEntry.details`), the rolling unauthorised summary and `PoolMetrics` (depends on T030–T035)
- [X] T037 [US2] Create `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentRouter.java` and `EnrollmentEndpoint.java` (the only unauthenticated objects: one `getDynamic(pool)` and one `doEnroll`, no views, no `getApi`, no other getters), `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentCrumbExclusion.java` (exact pattern of research R2 and nothing else), and add the enrollment branch to `getTarget()` in `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java` (method `POST` **and** remaining path exactly `/<segment>/enroll`; everything else still requires read access; gate and crumb exclusion must agree on the same path form); when the feature is off the path answers 404 (depends on T036)
- [X] T038 [US2] Fill `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly` with the member list of FR-043 (name, status, labels, executors, enrollment time, token note, reported image from `facts`, last build; no actions yet) backed by a read-only row model in `core/src/main/java/jenkins/agents/pools/AgentPool.java`; add the US2 strings to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: US1 + US2 work together — a machine with a token is building jobs; T028–T029 pass

---

## Phase 5: User Story 3 - Maintainer controls the token lifecycle (Priority: P2)

**Goal**: Maintainers create, inspect and revoke tokens; the default token rotates itself; every enrollment is traceable to a token and its creator.

**Independent Test**: Create a token, see its value once, enroll with it, revoke it, confirm the next enrollment is refused, and confirm Activity links the enrollment to the token note and creator.

### Tests for User Story 3

- [X] T039 [P] [US3] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/TokenLifecycleTest.java`: US3-1 (value appears in the response to the creating `POST` only — not on a reload, not in the session, not on the Tokens tab afterwards; the list shows exactly the fields of FR-009), US3-2, US3-3 (first attempt after revoke is refused; enrolled agents stay connected), US3-4 (*Remove agents enrolled with this token* removes exactly the members whose `PoolMember.tokenId` is that token), US3-6 (no expiry / more than 7 days refused through the form and a hand-crafted `POST`), US3-7 and SC-007 (Activity entry names agent, token note, token creator, source address, facts — also after the token has been pruned and after its creator lost maintainership), tokens of a removed maintainer stay valid (spec Edge Cases), `maxUses` above the ceiling refused
- [X] T040 [P] [US3] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/TokenAuthorizationTest.java`: US3-5 (reader and maintainer of another pool get 403 on the Tokens tab and on `tokens/create`, `tokens/{id}/revoke`, `tokens/{id}/removeAgents`; a token id from pool A is not found under pool B); `GET` on those paths changes nothing; crumb required; FR-012 (capture the Jenkins log during create, enroll, revoke and rotation and assert no token value appears in it or in any Activity entry)
- [X] T041 [P] [US3] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/DefaultTokenRotationTest.java`: FR-011 — exactly one `CURRENT` per pool; rotation when ≤ 1 day remains makes a new `CURRENT` and leaves the old one `PREVIOUS` and usable until its own expiry; revoking the `CURRENT` creates a new one immediately; stored values exist only for `CURRENT`/`PREVIOUS`; ended tokens are pruned 30 days after expiry

### Implementation for User Story 3

- [X] T042 [US3] Add the token actions to `core/src/main/java/jenkins/agents/pools/AgentPool.java` (a `tokens` sub-object routed as contracts/remote-api.md "Actions"): `create` (calls T035; renders `tokenCreated` once), `{id}/revoke` (sets `data-model.md` `EnrollmentToken.revokedAt`/`EnrollmentToken.revokedBy`, removes the hash from the token index, and re-issues the default token via `issueDefaultToken()` when the revoked one was `CURRENT`), `{id}/removeAgents` (uses `removeAgent` from T024); all `checkMaintain()`, `POST`, token looked up within this pool only; record `TOKEN_CREATED`, `TOKEN_REVOKED`, `AGENT_REMOVED`
- [X] T043 [P] [US3] Create `core/src/main/java/jenkins/agents/pools/PoolMaintenanceWork.java` (`AsyncPeriodicWork`, removed by T019 when the feature is off): default-token rotation per the transitions in data-model.md "EnrollmentToken" (record `DEFAULT_TOKEN_ROTATED`) and pruning of ended tokens after 30 days; retention and sampling are added in US9 and US8
- [X] T044 [P] [US3] Fill `core/src/main/resources/jenkins/agents/pools/AgentPool/tokens.jelly` (create form with note, expiry choice 1 h / 24 h / 7 d defaulting to 24 h, maximum enrollments; table with note, prefix, creator, created, expires, uses, state, Revoke and *Remove agents enrolled with this token*) and create `core/src/main/resources/jenkins/agents/pools/AgentPool/tokenCreated.jelly` (one-time value with a Copy action, `Cache-Control: no-store`)
- [X] T045 [P] [US3] Fill `core/src/main/resources/jenkins/agents/pools/AgentPool/activity.jelly`: newest-first history rendering every `ActivityEntry` field as escaped text; the `restrictedBody` block is rendered only through the gated accessor of T013
- [X] T046 [US3] Add confirm-before-revoke/remove and the copy behaviour for the one-time token to `src/main/js/pages/agent-pools/index.js` and its styles to `src/main/scss/pages/_agent-pools.scss`; add US3 strings to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: Token lifecycle works end to end; T039–T041 pass

---

## Phase 6: User Story 4 - Maintainer bootstraps a fleet from the Bootstrap tab (Priority: P2)

**Goal**: Ready-to-paste snippets that enroll a machine and start the agent; the token is filled in for maintainers only.

**Independent Test**: As a maintainer, copy a snippet unchanged onto a fresh machine and see it enroll and come online; as a read-only user, open the same tab and confirm no usable token is present.

### Tests for User Story 4

- [X] T047 [P] [US4] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/BootstrapVisibilityTest.java`: US4-1 (four snippets, each with root URL, pool name, current default token and a Copy control for maintainer and admin); US4-3 and SC-010 (for a reader and for a maintainer of another pool the full response bytes of the Bootstrap page contain `<ENROLLMENT_TOKEN>` and contain neither the `CURRENT` nor the `PREVIOUS` default-token value); US4-4 (after rotation the tab shows the new token); US4-5 (no configured URL → warning, no snippet, and the request's `Host` is never used); viewing the tab changes no state
- [X] T048 [P] [US4] Unit test `core/src/test/java/jenkins/agents/pools/bootstrap/BootstrapSnippetsTest.java`: FR-014/FR-016 for each template — calls `POST …/agent-pools/<pool>/enroll` with the Bearer header, stores token and returned secret readable only by the agent account (mode `0600`; ACL-restricted on Windows), starts the agent with `-secret @file -webSocket` and the returned values, reuses saved connection details on restart instead of enrolling again; pool name and URL are escaped correctly for each target format (shell, YAML, unit file, PowerShell); US4-2 is validated by executing the rendered systemd/cloud-init shell portion against a `JenkinsRule` instance where the platform allows

### Implementation for User Story 4

- [X] T049 [P] [US4] Create the four templates `core/src/main/resources/jenkins/agents/pools/bootstrap/cloud-init.txt`, `daemonset.txt`, `systemd.txt` and `windows-service.txt` meeting FR-014 and FR-016 (research R16 "Bootstrap snippets")
- [X] T050 [US4] Create `core/src/main/java/jenkins/agents/pools/bootstrap/BootstrapSnippets.java`: renders the templates server-side with the configured root URL, the pool name and — only when the caller passes `checkMaintain()` — the `CURRENT` default token value; every other caller gets the literal `<ENROLLMENT_TOKEN>`; returns "URL not configured" instead of snippets when the root URL is unset (FR-015, FR-033)
- [X] T051 [US4] Fill `core/src/main/resources/jenkins/agents/pools/AgentPool/bootstrap.jelly` (snippets with Copy actions, the placeholder explanation for readers, the URL warning, a statement that a token lets its holder run the pool's jobs), wire the Copy action in `src/main/js/pages/agent-pools/index.js`, add strings to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: A maintainer can take a pool from empty to a building fleet with no administrator involved (SC-006); T047–T048 pass

---

## Phase 7: User Story 5 - Machine-reported capabilities become labels, within limits the pool sets (Priority: P2)

**Goal**: Maintainers choose which reported labels their pool accepts; administrators reserve protected labels and grant them per pool; nothing a machine or hook reports can exceed those limits.

**Independent Test**: Configure a pool to accept `cuda*`; enroll a machine reporting `cuda12` and `release-signing`; it carries `cuda12`, not `release-signing`, and Activity shows the dropped label.

**Note**: The label computation itself exists since T030 and is safe by default (no reported label is applied while `acceptedReportedLabels` is empty). This story adds the configuration, save-time validation, the sweep and the scenarios. US5-5 (labels replaced on re-enrollment) needs a returning agent and is tested in US6 (T058).

### Tests for User Story 5

- [X] T052 [P] [US5] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/ReportedLabelsTest.java`: US5-1, US5-2 (enrollment succeeds, label left off, Activity records label and reason), US5-4 (another node's name as `labels`, `os` or `arch` is never applied; nor the built-in node's name or labels), US5-6 (executors clamped, reduction recorded), US5-7 (new pool: only pool labels and recognised OS/architecture), a bare `*` pattern still cannot yield a protected or node-name label, unrecognised `os`/`arch` values are treated as reported labels (FR-028)
- [X] T053 [P] [US5] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/ProtectedLabelsTest.java`: US5-3 (maintainer adding an ungranted protected label to pool labels or as an exact accepted label is refused with an explanation, by form and by hand-crafted `POST`); only admin can `configureProtectedLabels` or change grants; a grant lets the pool carry the label; the sweep of spec Edge Cases (adding a protected label removes it from agents, labels and accepted labels of ungranted pools and records `PROTECTED_LABEL_SWEEP`; other agents untouched); editing a member's labels on the node page cannot keep an ungranted protected label (research R5); SC-009 label clauses

### Implementation for User Story 5

- [X] T054 [US5] Add protected-label administration to `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java` (`doConfigureProtectedLabels`, admin only, `POST`) and `core/src/main/java/jenkins/agents/pools/AgentPools.java` (validated update of `data-model.md` `AgentPools.protectedLabels`, then the sweep over ungranted pools and their member nodes with a `PROTECTED_LABEL_SWEEP` entry per affected pool), with the admin-only section in `core/src/main/resources/jenkins/agents/pools/AgentPoolsAction/index.jelly`
- [X] T055 [US5] Extend settings binding in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: save-time validation of `data-model.md` `AgentPool.labels` and `AgentPool.acceptedReportedLabels` against ungranted protected labels, other nodes' names and built-in node labels (research R11: an exact match is refused with an explanation; a wildcard that could match is allowed because computation removes it), and of `data-model.md` `AgentPool.grantedProtectedLabels` in `AdminSettings`
- [X] T056 [US5] Extend `core/src/main/java/jenkins/agents/pools/PoolMembershipListener.java`: on `onUpdated` of a member node, strip labels the pool has not been granted and labels equal to other nodes' names, guarded against re-entrancy (research R5, FR-029 "from any source")
- [X] T057 [P] [US5] Add the *Accepted reported labels* field, the admin-only *Granted protected labels* field and their help (`help-acceptedReportedLabels.html`, `help-grantedProtectedLabels.html`) to `core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly` and directory `core/src/main/resources/jenkins/agents/pools/AgentPool/`; add strings to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: Image-reported labels work within pool and instance limits; T052–T053 pass

---

## Phase 8: User Story 6 - A rebuilt machine comes back as the same agent, and hosts can be promoted between pools (Priority: P2)

**Goal**: Re-enrollment under an existing name reuses the agent **only** when it is a member of the same pool, or moves it from another pool only when it is not connected; a name held by anything else stays a conflict.

**Independent Test**: Enroll `build-17`, take it offline, enroll again with the same name → one agent with its history; then enroll with the name of a manually created agent → refused, that agent untouched.

### Tests for User Story 6

- [X] T058 [P] [US6] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/ReEnrollmentTest.java`: US6-1 (same node object and build history; labels, executors, `PoolMember.enrolledAt`, token fields and `reported` refreshed; `firstEnrolledAt` and `secretNonce` kept so the returned secret equals the earlier one; one token use consumed; `RE_ENROLLED` recorded), US6-5 (succeeds at the ceiling), US6-6 (two simultaneous requests for one new name → exactly one node, the other `409 name_conflict`), US6-7 (generated name format), the same-pool returning agent that is currently connected is refreshed without dropping its connection (spec Edge Cases), US5-5 (labels replaced by the newly computed set, including labels edited by hand on the node page)
- [X] T059 [P] [US6] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/NameConflictTest.java`: US6-2 and SC-009 for a hand-made permanent agent, a node of another `Slave`/cloud type and the built-in node — `409 name_conflict`, response has no `secret`, the node's `config.xml` is byte-identical before and after, also when the name differs only in case; the token's `uses` is unchanged
- [X] T060 [P] [US6] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/PoolMoveTest.java`: US6-3 (offline agent moves; destination labels/settings applied; `MOVED_OUT` and `MOVED_IN` recorded in the two pools; source slot freed; new `secretNonce`, so the secret issued by the source pool no longer connects — research R6 attack 2), US6-4 (connected agent → `409 name_conflict`, agent and membership unchanged), move refused when the destination is full, two opposite simultaneous moves do not deadlock, a holder of a source-pool token cannot pull the agent back while it is connected in the destination pool

### Implementation for User Story 6

- [X] T061 [US6] Extend classification in `core/src/main/java/jenkins/agents/pools/enroll/AgentNames.java` to the four outcomes of data-model.md "EnrollmentRequest" (`NEW`, `RETURNING`, `MOVE_FROM(pool)`, `CONFLICT`), decided solely from the `PoolMember` records of T017 — never from anything stored on the node (FR-023–FR-026)
- [X] T062 [US6] Extend `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java`: `RETURNING` skips the slot reservation, keeps the node and `data-model.md` `PoolMember.secretNonce` and `PoolMember.firstEnrolledAt`, replaces labels/executors and the other member fields, and never forces a disconnect; `MOVE_FROM` reserves a destination slot, and at commit takes both pool locks in pool-name order, requires the source computer to be offline with no channel at that moment, removes the source member, writes the destination member with a **new** `secretNonce`, and records `MOVED_OUT`/`MOVED_IN`; classification is re-checked at commit and any change releases and refuses (research R8, FR-025)

**Checkpoint**: Rebuilt machines keep their agent; promotion between pools works; non-pool agents cannot be claimed; T058–T060 pass

---

## Phase 9: User Story 7 - Maintainer gates enrollment with an admission hook (Priority: P3)

**Goal**: A per-pool hook can allow or refuse each enrollment and add labels, without letting a maintainer use the controller to reach itself, loopback, link-local or metadata destinations.

**Independent Test**: Configure a hook that allows one hostname and refuses others; enroll both; one joins with the hook's labels and the other is refused with the hook's reason.

### Tests for User Story 7

- [X] T063 [P] [US7] Unit test `core/src/test/java/jenkins/agents/pools/hook/HookDestinationPolicyTest.java`: every refused class of research R10 "HookDestinationPolicy refuses" in IPv4 and IPv6, including IPv4-mapped/-compatible and NAT64 forms, `0.0.0.0`/`::`, the listed metadata addresses, every local interface address and the addresses of the configured root URL's host; RFC 1918 and ULA addresses are allowed; a host resolving to several addresses is refused if **any** is refused
- [X] T064 [P] [US7] Unit test `core/src/test/java/jenkins/agents/pools/hook/HookTransportTest.java` using the resolver seam and local sockets: the connection goes to the vetted address with no second lookup (a resolver that answers differently on a second call is never asked twice per hop; a name whose address changes to loopback between calls is refused at the next call); redirect rules of contracts/admission-hook.md (same host and port followed up to 3 hops; other host, other port, `https`→`http`, 4th hop → unreachable, and the body and `Authorization` header are observed on **no** other host); each hop is re-vetted; one 10-second overall deadline covering a slow-drip body; header and body size caps; `Content-Length`, chunked and read-to-close bodies; TLS host-name verification against the configured name; proxy behaviour of research R10 step 6; URL parsing refuses other schemes, user-info and bad ports
- [X] T065 [P] [US7] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/AdmissionHookTest.java` against a stub hook bound to a non-refused address through the resolver seam: US7-1 (request body and headers exactly as contracts/admission-hook.md "Call"; the enrollment token value is absent from everything the hook receives; hook labels applied only where the pool accepts them, invalid ones dropped and recorded), US7-2 (403 with the reason truncated to 256 characters as plain text; nothing created; counts unchanged), US7-3 (each "anything else" row → 503 under `REFUSE`, enrolled without hook labels and `HOOK_BYPASSED` under `ALLOW`), US7-4 and SC-004 (while slow hook calls are in flight, an invalid-token request and a no-hook pool's enrollment are answered promptly; no hook call is made for invalid tokens), concurrency cap exhausted → immediate `503 hook_unavailable` with `Retry-After`, `HOOK_CALL` entries carry status and duration, FR-052 (`restrictedBody` ≤ 2 KB stored for unreachable outcomes and visible on the Activity page to maintainers only)
- [X] T066 [P] [US7] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/HookDestinationEnforcementTest.java` for US7-6 and SC-011: a local HTTP server on the controller host records hits; hook URLs pointing at `127.0.0.1`, `localhost`, the controller's own address and root URL, `169.254.169.254`, a name resolving to any of those, and an allowed host that redirects to any of those are refused on save with a reason, send nothing on Test hook, and send nothing at enrollment (server hit count stays 0); the reason shown names the rule and no resolved address
- [X] T067 [P] [US7] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/TestHookActionTest.java`: US7-5 (sample call marked `"test": true` and `X-Jenkins-Agent-Pools-Test: true`; status, headers and first 2 KB shown as escaped text to the caller; nothing enrolled; one `HOOK_CALL` entry), US7-8 (reader and maintainer of another pool → 403 and no request sent; `GET` sends nothing; `POST` without crumb sends nothing; opening Settings or any `check*` validation sends nothing), US7-9 and FR-041 (the shared secret appears in no page, Activity entry, log line or response after saving; an empty submission keeps it; it can be replaced or cleared without being revealed; a warning is shown for a secret with an `http://` address); a maintainer can edit the hook but a reader cannot

### Implementation for User Story 7

- [X] T068 [P] [US7] Create `core/src/main/java/jenkins/agents/pools/hook/HookDestinationPolicy.java` per research R10 (operates on resolved `InetAddress` values; returns a rule name as the reason) **⚠ Review R10**
- [X] T069 [US7] Create `core/src/main/java/jenkins/agents/pools/hook/HookTransport.java` per research R10 steps 1–6: resolve once, vet every address, connect to the vetted address, HTTP/1.1 exchange with the stated caps and single deadline, own redirect handling re-vetting each hop, proxy support via `ProxyConfiguration`, a package-private resolver seam for tests; no other HTTP client is used for hook calls (depends on T068) **⚠ Review R10**
- [X] T070 [P] [US7] Create `core/src/main/java/jenkins/agents/pools/hook/AdmissionHook.java` implementing `data-model.md` `AdmissionHook.url`, `data-model.md` `AdmissionHook.sharedSecret` and `data-model.md` `AdmissionHook.whenUnreachable`; `toString()` and XStream output never expose the secret in clear text
- [X] T071 [US7] Create `core/src/main/java/jenkins/agents/pools/hook/HookClient.java`: builds the request of contracts/admission-hook.md "Call" (no token value; secret as `Authorization: Bearer`), classifies the answer per "Expected answer" into allow(labels) / refuse(reason) / unreachable(rule or cause, first 2 KB of body), enforces the global concurrency cap `jenkins.agents.pools.HookTransport.maxConcurrent` without queueing, and offers `call(...)` and `test(...)` (depends on T069, T070)
- [X] T072 [US7] Wire the hook step into `core/src/main/java/jenkins/agents/pools/enroll/EnrollmentService.java`: called only after token, validity and capacity checks and outside every lock; allow → hook labels join the candidates of T030; refuse → `403 hook_refused`; unreachable → `AdmissionHook.whenUnreachable` decides; record `HOOK_CALL`, `HOOK_BYPASSED` and `ActivityEntry.restrictedBody`, and hook duration in `PoolMetrics`
- [X] T073 [US7] Add the hook to settings and the Test hook action in `core/src/main/java/jenkins/agents/pools/AgentPool.java`: bind `data-model.md` `AgentPool.hook` in `MaintainerSettings` (destination policy applied at save with an explanatory refusal; secret write-only with keep-on-empty and explicit clear); `doTestHook` (`POST`, crumb, `checkMaintain()`, uses the **saved** hook only, result returned to the caller and not stored beyond the `HOOK_CALL` entry)
- [X] T074 [US7] Add the hook section and Test hook button to `core/src/main/resources/jenkins/agents/pools/AgentPool/settings.jelly` (password-style secret field never rendered back, unreachable-behaviour choice, `http://`+secret warning, `help-hook.html`), render the Test hook result as text in `src/main/js/pages/agent-pools/index.js` (use `textContent`, never `innerHTML`), add strings to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: Hook-gated enrollment works and cannot be turned against the controller; T063–T067 pass

---

## Phase 10: User Story 8 - Developer sees what pools offer (Priority: P3)

**Goal**: Anyone with read access can discover pools, their labels, counts and utilisation — and nothing that would let them enroll a machine.

**Independent Test**: As a read-only user, open the pool list and a pool's Overview and Agents tabs: labels, online/ceiling counts and utilisation are shown; no management action or secret is available.

### Tests for User Story 8

- [X] T075 [P] [US8] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/ReaderVisibilityTest.java`: US8-1 (links on the dashboard side panel, the Nodes page and Manage Jenkins; list shows name, description, labels, online/ceiling), US8-2 (Overview, Agents, Bootstrap, Activity load for a reader and their full response bytes contain no token value, no hook secret, no `restrictedBody` content and no action form or control), US8-3 (Tokens and Settings → 403), US8-4 (no read access → every page refused, links absent), viewing pages changes no state and causes no outbound call (FR-048)

### Implementation for User Story 8

- [X] T076 [P] [US8] Create `core/src/main/java/jenkins/agents/pools/UtilisationSampler.java` (in-memory ring of one-minute samples per pool, research R12) and call it from `core/src/main/java/jenkins/agents/pools/PoolMaintenanceWork.java`
- [X] T077 [P] [US8] Add a `RunListener` to `core/src/main/java/jenkins/agents/pools/PoolMetrics.java` that sets `data-model.md` `PoolMember.firstBuildAt` on a member's first build and records the enrollment-to-first-build duration (FR-054, research R15)
- [X] T078 [US8] Extend `core/src/main/resources/jenkins/agents/pools/AgentPool/index.jelly` (Overview) with executor utilisation for the last 24 hours and the FR-054 measurements, backed by read-only getters on `core/src/main/java/jenkins/agents/pools/AgentPool.java` that call `checkRead()`
- [X] T079 [P] [US8] Add the Agent Pools link to the Nodes page app bar in `core/src/main/resources/hudson/model/ComputerSet/index.jelly` (with its `.properties` string) and make `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java` provide the dashboard side-panel icon and display name; both are absent without read access and when the feature is off (research R16)

**Checkpoint**: Pools are discoverable and safe to browse; T075 passes

---

## Phase 11: User Story 9 - Pools clean up after themselves (Priority: P3)

**Goal**: Agents that go away are removed after the pool's retention time unless marked *Keep*; maintainers can disconnect or remove agents of their own pool only.

**Independent Test**: Enroll an agent, take it offline, see it removed after the retention time; repeat with *Keep* set and see it stay.

### Tests for User Story 9

- [X] T080 [P] [US9] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/RetentionTest.java`: US9-1 (removed after `retentionMinutes` offline; `AGENT_REMOVED` recorded), US9-2 (*Keep* prevents removal), US9-3 (never-connected agent removed counting from enrollment; its slot under the ceiling is free again), an online agent is never removed, lowering the ceiling below the member count removes nothing (spec Edge Cases), with the feature switched off nothing is auto-removed
- [X] T081 [P] [US9] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/AgentActionsAuthorizationTest.java`: US9-4 (disconnect, remove, keep/unkeep work for maintainer and admin and are recorded), US9-5 and FR-044 (for a manual agent, a member of another pool and the built-in node, `/agent-pools/{pool}/agents/{agent}/disconnect|remove|keep` return 404 and change nothing — via the page, a hand-crafted `POST` and with the name in different case); reader → 403; `GET` changes nothing; crumb required; existing `Computer.*` permissions on the node's own page are unchanged

### Implementation for User Story 9

- [X] T082 [P] [US9] Extend `core/src/main/java/jenkins/agents/pools/PoolMembershipListener.java` with a `ComputerListener` maintaining `data-model.md` `PoolMember.offlineSince` (stays active when the feature is off)
- [X] T083 [US9] Add retention to `core/src/main/java/jenkins/agents/pools/PoolMaintenanceWork.java`: remove members offline for `data-model.md` `AgentPool.retentionMinutes` (from `PoolMember.enrolledAt` when never connected) unless `data-model.md` `PoolMember.keep`, re-checking state under the pool lock immediately before removal and using `removeAgent` from T024 (FR-045)
- [X] T084 [US9] Add the agent actions to `core/src/main/java/jenkins/agents/pools/AgentPool.java` (an `agents/{agent}` sub-object per contracts/remote-api.md "Actions": `disconnect`, `remove`, `keep`): `checkMaintain()` first, then the agent must be a `PoolMember` of **this** pool or the answer is 404; record `AGENT_DISCONNECTED`, `AGENT_REMOVED`, `AGENT_KEEP_CHANGED`
- [X] T085 [US9] Add the *Keep* indicator and the Disconnect / Remove / Keep controls (rendered for maintainers only, confirm before remove) to `core/src/main/resources/jenkins/agents/pools/AgentPool/agents.jelly` and `src/main/js/pages/agent-pools/index.js`; add strings to `core/src/main/resources/jenkins/agents/pools/Messages.properties`

**Checkpoint**: Pools stay tidy on their own; T080–T081 pass

---

## Phase 12: User Story 10 - Automation reads and manages pools (Priority: P3)

**Goal**: Four CLI commands and a JSON/XML remote interface, each giving a caller exactly what the pages would.

**Independent Test**: Run each command as a maintainer and as a non-maintainer and compare the results with the same action on the pages.

### Tests for User Story 10

- [X] T086 [P] [US10] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/cli/PoolCliCommandsTest.java` covering contracts/cli.md in full: US10-1 to US10-5; output formats (token value alone on stdout, once); `--ttl 0`, `--ttl 30d`, `--ttl` with any other value fail with the stated message and create nothing; `--uses` bounds; `revoke-enrollment-token` with fewer than 6 characters, no match, several matches, and the argument never echoed in full; revoking the current default token creates a new one; `remove-pool-agent` gives the same message for a non-existent agent and an agent elsewhere and touches nothing; exit codes; reader and maintainer of another pool get the permission error on the three management commands; no-read caller on all four; no token value in `list-agent-pools`
- [X] T087 [P] [US10] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/RemoteApiVisibilityTest.java` covering the table in contracts/remote-api.md "Remote API" for admin, maintainer, maintainer of another pool, reader and no-read caller, in JSON and XML, at `depth` 0–3 and with `tree=` and `xpath=` selections naming the restricted properties directly: US10-6, US3-5 and US4-3 over the remote interface, SC-010 (for a reader the full response bytes contain neither default-token value, no `tokens`, no `settings`, no `restrictedBody`); non-default token values, the hook shared secret and agent connection secrets appear for **no** caller; `GET` on the API changes nothing

### Implementation for User Story 10

- [X] T088 [US10] Add the remote API to `core/src/main/java/jenkins/agents/pools/AgentPool.java` and `core/src/main/java/jenkins/agents/pools/AgentPoolsAction.java` (`@ExportedBean`, `getApi()`), with `@Exported` getters on the row/part classes (`PoolMember` view, `EnrollmentToken`, `ActivityEntry`, `BootstrapSnippets`, `PoolMetrics`, a `settings` view object) exactly as contracts/remote-api.md "Remote API" lists them; visibility is decided **inside each getter** (null/empty for callers failing the check) per research R14; there is no getter for non-default token values or the hook secret (only `hasSharedSecret`); add `core/src/main/resources/jenkins/agents/pools/AgentPool/_api.jelly`
- [X] T089 [P] [US10] Create `core/src/main/java/jenkins/agents/pools/cli/ListAgentPoolsCommand.java` per contracts/cli.md "`list-agent-pools`"
- [X] T090 [P] [US10] Create `core/src/main/java/jenkins/agents/pools/cli/CreateEnrollmentTokenCommand.java` per contracts/cli.md (calls T035; `--ttl` parsed into `TokenTtl` only, so there is no path to a non-expiring token — FR-008, spec D1)
- [X] T091 [P] [US10] Create `core/src/main/java/jenkins/agents/pools/cli/RevokeEnrollmentTokenCommand.java` per contracts/cli.md (matches `data-model.md` `EnrollmentToken.prefix` of active tokens of that pool only; same revoke method as T042)
- [X] T092 [P] [US10] Create `core/src/main/java/jenkins/agents/pools/cli/RemovePoolAgentCommand.java` per contracts/cli.md (same member check and removal method as T084)
- [X] T093 [US10] Add command descriptions and messages in `core/src/main/resources/jenkins/agents/pools/cli/Messages.properties` and confirm all four commands are removed by `FeatureExtensionFilter` when the feature is off

**Checkpoint**: All user stories are functional; T086–T087 pass

---

## Phase 13: Polish & Cross-Cutting Concerns

**Purpose**: Checks and material that span several stories

- [X] T094 [P] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/FeatureSwitchTest.java` (FR-055, research R3) with `jenkins.agents.pools.AgentPools.disabled=true`: `/agent-pools/` pages and API, the management link, Nodes-page link and side-panel entry, all four CLI commands and the enrollment endpoint (404) are gone; the crumb exclusion and periodic work are not registered; agents enrolled before still connect with their per-enrollment secret and are not removed; switching back on restores pools and membership
- [X] T095 [P] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/UntrustedTextRenderingTest.java` (FR-035): script and markup payloads in `name`, `hostname`, `labels`, `os`, `arch`, `java`, `facts` keys and values, hook `reason`, hook labels, hook response headers and body, token note and pool description are rendered as text on the list, Overview, Agents, Tokens, Activity, Settings and Test-hook result, and as plain string values in JSON/XML; oversized values are refused or truncated at the documented bounds before storage
- [X] T096 [P] Jenkins-backed test `test/src/test/java/jenkins/agents/pools/StateChangingRoutesTest.java` (FR-047, FR-048): enumerate every action path in contracts/remote-api.md "Actions" and assert for each — `GET` changes nothing, `POST` without crumb is refused, and reader / maintainer-of-another-pool / no-read callers are refused — plus a reflection check that every public `do*` method in `jenkins.agents.pools` other than `EnrollmentEndpoint.doEnroll` carries `@POST`/`@RequirePOST`, so a route added later cannot be missed
- [X] T097 [P] Write the in-product documentation of FR-056 / research R17: `core/src/main/resources/jenkins/agents/pools/help/migrating-from-swarm.html` (mapping of Swarm labels, name and executors options to the enrollment request), help text for accepted reported labels and protected labels including the residual noted in research R9 (a label used only in job configurations should be protected), the statement that an enrollment token lets its holder run the pool's jobs, and the Bearer-header note of research R2; link it from `bootstrap.jelly` and `settings.jelly` in `core/src/main/resources/jenkins/agents/pools/AgentPool/`
- [X] T098 [P] Add Vitest coverage for the page script in `src/main/js/pages/agent-pools/index.test.js` (copy, confirm, Test-hook result rendered as text) and make `yarn lint && yarn test` pass
- [X] T099 Add a load harness `test/src/test/java/jenkins/agents/pools/EnrollmentLoadTest.java` (disabled by default, enabled by a system property) for quickstart.md "Load check": 300 concurrent enrollments without a hook (SC-002, SC-003) and with a 9-second hook plus invalid-token probes (SC-004), reporting p95 and maximum in-flight hook calls; run it on the reference controller and record the outcome and the resulting `maxConcurrent`/container-thread decision in research.md R10 **⚠ Review R10**
- [X] T100 Run the repository's own gates for the code under `core/src/main/java/jenkins/agents/pools/` and its tests, and fix what they report: `mvn -pl core,test spotless:apply` then `mvn -pl core test -Dtest='jenkins.agents.pools.**'` and `mvn -pl test test -Dtest='jenkins.agents.pools.**'`; check that `Messages.properties` keys are all used and that new public API in `jenkins.agents.pools` carries `@since TODO` and `@Restricted(NoExternalUse.class)` where it is not meant for plugins
- [X] T101 Walk through quickstart.md Scenarios 1–6 on `mvn -pl war hpi:run` and tick each "Security checks" row against the test that covers it; note any row without an automated test as a new task in this file rather than leaving it uncovered

### Follow-up tasks found during implementation

Added by the implementation step as T099 and T101 ask ("note … as a new task in this file rather than leaving it uncovered"). Both need something the implementation environment did not have; neither is covered by a `[X]` above.

- [ ] T102 Run `test/src/test/java/jenkins/agents/pools/EnrollmentLoadTest.java` on the 8-vCPU reference controller with `-Djenkins.agents.pools.loadTest=true -Djenkins.agents.pools.loadTest.strict=true`, replace the provisional figures under research.md R10 "Load check outcome" with that run, and decide the two points left open there: whether SC-003 (p95 < 500 ms) is required for a simultaneous burst of 300 — the provisional run measured p95 ≈ 3.1 s, bounded by node creation being serial under the pool lock (research R8) — and the `maxConcurrent` / container-thread sizing for SC-004 (one invalid-token probe of 40 waited 10.5 s while 300 nine-second hook calls held container threads) **⚠ Review R10**
- [ ] T103 Walk through quickstart.md Scenarios 1–6 in a browser on `mvn -pl war hpi:run`. The implementation machine cannot start a stand-alone controller (core's start-up font check fails there: `Fontconfig head is null`; the same failure makes the existing `JNLPLauncherRealTest` and `InboundAgentTlsTest` error on that machine), so T101 was done against the automated equivalents listed below, which drive the same pages, actions and a real WebSocket agent through HTTP


---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup — BLOCKS all user stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (a pool and its default token must exist)
- **US3–US10 (Phases 5–12)**: see the story table below
- **Polish (Phase 13)**: T094–T096 and T101 need every story that is being shipped; T097–T098 can start once the views they touch exist

### User Story Dependencies

| Story | Needs | Why |
|-------|-------|-----|
| US1 (P1) | Foundation | — |
| US2 (P1) | US1 | pool creation, default token, settings |
| US3 (P2) | US2 | `createToken`, enrollment to observe uses and traceability |
| US4 (P2) | US1 (US2 to see a snippet enroll; US3 for the rotation scenario US4-4) | default token, enrollment endpoint |
| US5 (P2) | US2 | label computation is exercised by enrollment |
| US6 (P2) | US2 | extends classification and commit |
| US7 (P3) | US2 (US5 to see hook labels accepted) | hook step in the enrollment sequence |
| US8 (P3) | US1 (US3 for `PoolMaintenanceWork`, US2 for agents to show) | read-only views |
| US9 (P3) | US2, US3 (`PoolMaintenanceWork`) | members to retain or remove |
| US10 (P3) | US2, US3, US4, US9 | commands and API expose what those stories built; hook-related API fields need US7 |

After US2, the P2 stories US3, US4, US5 and US6 touch mostly different files and can proceed in parallel; where two stories edit the same file (`AgentPool.java`, `EnrollmentService.java`, `settings.jelly`, `Messages.properties`, `index.js`) their tasks must be merged in sequence.

### Within Each User Story

- Tests first; they must fail before implementation
- Model/policy classes → service → web methods → views → page script
- A story is complete only when its test tasks pass

### Parallel Opportunities

- Phase 1: T002, T003 alongside T001
- Phase 2: T004–T008 (tests) together; T009–T013 and T015 together; then T014 → T016 → T017 → T018/T019
- US1: T020–T021 together; T025, T026, T027 together after T022–T024
- US2: T028–T029 together; T031, T032, T033, T034 together; then T035 → T036 → T037 → T038
- US3: T039–T041 together; T043, T044, T045 together
- US4: T047–T048 together; T049 alongside the tests
- US5: T052–T053 together; T057 alongside T054–T056
- US6: T058–T060 together
- US7: T063–T067 together; T068 and T070 together
- US8: T076, T077, T079 together
- US9: T080–T081 together; T082 alongside
- US10: T086–T087 together; T089–T092 together
- Polish: T094–T098 together

---

## Parallel Example: User Story 2

```bash
# Tests for User Story 2 (write first, expect failures):
Task: "Unit tests EnrollmentRequestTest, AgentNamesTest, LabelPolicyComputeTest in core/src/test/java/jenkins/agents/pools/enroll/"
Task: "Jenkins-backed tests EnrollmentEndToEndTest … MembershipIntegrityTest in test/src/test/java/jenkins/agents/pools/"

# Independent building blocks of User Story 2:
Task: "PoolAgentSecrets.java and the three core secret-lookup edits"
Task: "PoolMembershipListener.java"
Task: "EnrollmentError.java and EnrollmentRequest.java"
Task: "AgentNames.java"
```

## Parallel Example: User Story 7

```bash
Task: "HookDestinationPolicyTest in core/src/test/java/jenkins/agents/pools/hook/"
Task: "HookTransportTest in core/src/test/java/jenkins/agents/pools/hook/"
Task: "HookDestinationPolicy.java"
Task: "AdmissionHook.java"
```

---

## Implementation Strategy

### MVP First (User Stories 1 and 2)

US1 alone delivers pools nobody can join, so the smallest useful release is **US1 + US2** (both P1):

1. Phase 1: Setup
2. Phase 2: Foundational
3. Phase 3: US1 — **stop and validate** (quickstart Scenario 2, maintainer/admin parts)
4. Phase 4: US2 — **stop and validate** (quickstart Scenario 1; tokens are created through the default token or `createToken` in tests until US3 adds the Tokens tab)

The MVP is restrictive rather than permissive wherever a later story widens behaviour: an existing name is always a conflict (until US6), no reported label is applied (until US5 configures patterns), no hook can be configured (until US7), and there is no remote API or CLI (until US10).

### Incremental Delivery

1. MVP (US1 + US2)
2. US3 → token lifecycle and Activity view
3. US4 → Bootstrap tab (with US3, SC-006 is met: a maintainer can go from empty pool to building fleet alone)
4. US5 → reported and protected labels
5. US6 → returning agents and moves
6. US7 → admission hook
7. US8, US9, US10 → discovery, clean-up, automation
8. Polish

### Parallel Team Strategy

After US2: developer A takes US3 then US4; developer B takes US5 then US6; developer C starts the hook's unit-testable parts (T063, T064, T068, T069), which depend on nothing but the foundation.

---

## Notes

- [P] tasks touch different files and do not depend on unfinished tasks
- Commit after each task or logical group; stop at any checkpoint to validate the story
- Tasks marked **⚠ Review** implement a planning decision that research.md flags for confirmation by the engineering lead (R6, R9, R10); implement as written and keep the flag visible in the change description

### Decisions made while generating these tasks

Nobody was available to answer questions; these were decided here and can be revisited.

1. **Tests are included.** The spec does not ask for TDD in so many words, but plan.md requires each slice to land with its checks and quickstart.md lists automated security checks; test tasks are therefore part of every story.
2. **Stories are widened in the safe direction.** plan.md groups US2 and US6 into one slice and puts labels after enrollment. To keep one phase per story without an insecure intermediate state, US2 ships the complete label computation (T030) and all name rules (T034) but treats every existing name as a conflict; US5 and US6 then add configuration and the returning/move cases. No phase ends with a pool agent able to take over another node, carry an unbounded label or receive another node's secret.
3. **Tab views exist from US1** as permission-checked empty states (T025), so US1-1 ("page shows the six tabs") is testable and each later story only adds content beneath a check that is already there.
4. **The remote API is exposed in US10 only** (T088). Until then no `getApi()` exists on pool objects, so the remote-interface halves of US3-5 and US4-3 are verified in T087. The gating itself (`BootstrapSnippets`, `ActivityEntry.restrictedBody`) is built in the story that introduces the data.
5. **`AdminSettings` includes granted protected labels from US1** (T022) although the control to edit them arrives in US5, so the refusal of admin-only changes is complete from the first story.
6. **Pipeline builds (US2-2)** are covered by an automated test only if a Pipeline job type is available to the `test` module; otherwise by quickstart Scenario 1. This could not be settled from the design documents.
7. **The constitution is still the unfilled template**, so it adds no gates to these tasks.

### Decisions made while implementing these tasks

Nobody was available to answer questions; these were decided during `/speckit-implement` and can be revisited.

1. **Vitest file location (T098)**: the tests are in `src/test/js/pages/agent-pools.test.js`, not `src/main/js/pages/agent-pools/index.test.js`: `vitest.config.js` only includes `src/test/js/**/*.test.js`, and that is where every other test of this repository lives.
2. **Help pages (T097)**: served from `/agent-pools/help/{name}/` by a small view (`HelpPages/Page/index.jelly`) behind the read check. It is the one place that uses `<j:out>`; the content is static HTML shipped in core, never anything a machine, hook or person supplied. Links carry the trailing slash because Stapler redirects index views to it.
3. **Sub-object routes**: `tokens/…`, `agents/…` and `help/…` are reached through getters annotated `@StaplerDispatchable`; each checks the pool permission itself before returning the object, and every `do*` behind them checks again. The tab pages themselves are views of `AgentPool`.
4. **`Cache-Control: no-store`** on the Bootstrap and token-created pages is set inside `<l:layout>`; set before it, Stapler's dispatch validator answers 404.
5. **Name conflicts and the hook (T036)**: contracts/enrollment-api.md orders the hook (step 5) before name resolution (step 6), so a request for a name held by a non-pool agent reaches the hook before it is refused with `409`. A second request for a name that is *in flight* is refused at reservation and never reaches the hook. Both are pinned by tests.
6. **Hook shared secret on address change (T070)**: when the hook address is changed to a different scheme, host or port and no new secret is submitted, the stored secret is dropped rather than carried over; otherwise a maintainer could have the controller send it to a host of their choosing.
7. **Token lifetime at the page route (T042)**: a request without `ttl` gets the 24-hour default; a `ttl` that is present but empty, or any value other than `1h`, `24h`, `7d`, is refused. Parameters that try to switch expiry off (`expiresAt`, `noExpiry`, …) are not read at all.
8. **First default token (T024)**: recorded in Activity as `TOKEN_CREATED` by the pool's creator; later ones as `DEFAULT_TOKEN_ROTATED`.
9. **`internal_error` (500)** was added to the enrollment errors for unexpected failures, so that such a response is still the fixed JSON shape and reveals nothing. It is not in contracts/enrollment-api.md.
10. **Bootstrap snippets (T049)**: the Unix launcher takes the host name from `uname -n` (not every image has `hostname`); the Windows snippet registers a start-up scheduled task instead of a service wrapper, so it needs nothing that is not part of Windows.
11. **Remote API (T088)**: properties a caller may not see (`tokens`, `settings`, `bootstrap.defaultToken`, `activity[].restrictedBody`) are left out of the output entirely (`skipNull`), as the contract says "absent", rather than exported as `null`.
12. **Settings form checks (T054)**: `checkLabels` and `checkAcceptedReportedLabels` apply the save-time rules (protected, node name, built-in label), so the explanation of US5-3 appears while typing as well as on save.
13. **Pipeline variant of US2-2**: not automated; the `test` module has no Pipeline job type (decision 6 above). The Freestyle variant runs against a real WebSocket agent.
14. **After a restart** an offline member's retention time counts from the restart, because nothing is known about connections before it. An agent is therefore never removed for time the controller itself was down.
15. **Token prefix**: the 6-character prefix is the token's public identifier. It appears in Activity (page and API) for every reader, as contracts/remote-api.md lists `activity[]` for readers; no other part of a value is stored or shown.

### T101 — quickstart "Security checks" rows and the tests that cover them

| Check | Covered by |
|-------|-----------|
| 50 simultaneous requests with a single-use token → exactly 1 success | `EnrollmentLimitsTest.aSingleUseTokenPresentedByFiftyMachinesAtOnceEnrollsExactlyOne` |
| ceiling 40, 39 present, 20 simultaneous → exactly 1 success | `EnrollmentLimitsTest.aPoolOneBelowItsCeilingAdmitsExactlyOneOfTwentySimultaneousRequests` |
| invalid-token request answered promptly while hook calls are in flight; no hook call made for it | `AdmissionHookTest.slowHookCallsDoNotHoldUpOtherRequests`, `AdmissionHookTest.theHookIsNotAskedForRequestsThatWouldBeRefusedAnyway` |
| name of a non-pool agent → 409, node XML unchanged, no secret | `NameConflictTest` (hand-made agent, other agent type, built-in node, case variants) |
| secret obtained in pool A does not connect after re-creation by hand or enrollment in pool B | `PoolAgentSecretTest.aSecretDoesNotOutliveTheMembershipItWasIssuedFor`, `PoolMoveTest.anOfflineAgentMovesAndTheOldSecretStopsWorking` |
| `POST config.xml` / `update-node` cannot add or change pool membership | `MembershipIntegrityTest.editingNodesCannotAddOrChangeMembership` |
| reader: no token value in any page, `api/json`, `api/xml` (`depth`, `tree`, `xpath`) or CLI output | `ReaderVisibilityTest`, `BootstrapVisibilityTest`, `RemoteApiVisibilityTest`, `cli/PoolCliCommandsTest` |
| maintainer of A gets 403 on every action of B; agent actions on non-members refused | `StateChangingRoutesTest`, `TokenAuthorizationTest`, `PoolSettingsAuthorizationTest`, `AgentActionsAuthorizationTest` |
| `GET` on every action path changes nothing; `POST` without crumb refused (except enroll) | `StateChangingRoutesTest` (routes, plus the reflection check over every `do*` method) |
| hook to loopback / link-local / metadata / controller address — directly, via a name, via redirect, via a name whose address changes between calls — delivers no request | `HookDestinationEnforcementTest`; `core` `HookDestinationPolicyTest`, `HookTransportTest` (pinned address, re-check at each call and hop) |
| script/markup in name, hostname, labels, facts, hook reason is rendered as text | `UntrustedTextRenderingTest` |

Every row has an automated test. What T101 could not do on the implementation machine is the manual browser walk-through; see T103.

### Verification run at the end of implementation

- `core`: `mvn -pl core test -Dtest='jenkins.agents.pools.**'` — 336 tests, all passing.
- `test`: `mvn -pl test test -Dtest='jenkins.agents.pools.**'` — 32 classes, 126 tests passing; the 2 tests of `EnrollmentLoadTest` are skipped unless enabled.
- Existing tests around the files this feature touches (`ComputerSetTest`, `JNLPLauncherTest`, `SlaveComputerTest`, `WebSocketAgentsTest`) pass. `JNLPLauncherRealTest` and `InboundAgentTlsTest` error on the implementation machine for the font reason given under T103, before any Jenkins code of this feature runs.
- `spotless:check` and `checkstyle:check` on `core` and `test`; `spotbugs:check` on `core` (three `PATH_TRAVERSAL_IN`, one `VO_VOLATILE_INCREMENT` and the `UNENCRYPTED_SOCKET` reports in the new code are suppressed with a stated justification after checking each; four null-dereference reports were fixed); ESLint, Prettier and Stylelint on the whole repository; Vitest (49 tests) — clean.
- `mvn -pl core,war install -Pquick-build` builds.

### Points noticed in the design documents that implementers and reviewers should know

- **Gate and crumb exclusion must agree** (research R2). The gate matches the remaining path, the exclusion matches `pathInfo`; T029 tests path variants (`;` parameters, trailing segments, encoded forms) so the two can never disagree in a way that exposes an authenticated object or skips the crumb elsewhere.
- **Stapler routes to public getters**, not only to `do*` methods and views. Rule 1 under "Reading the task descriptions" therefore covers getters on `AgentPool` and its sub-objects; T096 checks the `do*` side mechanically, getters need review.
- **Plugins that compute `JnlpAgentReceiver.SLAVE_SECRET.mac(name)` themselves** (the constant is public, with a deprecated alias in `JnlpSlaveAgentProtocol`) will obtain the name-derived value, which no longer connects a pool agent after T031. That fails closed, but it is a compatibility effect of research R6 worth stating in the change description.
- **Node rename** by someone holding `Computer.CONFIGURE` can give a pool agent a name the enrollment rules would refuse (research R5 accepts this as existing node behaviour). T056 re-strips labels on update but does not prevent the rename; it is not addressed by any task here.
- **`token_exhausted` (409) is reported before the body is validated** and distinguishes a used-up token from an invalid one. The spec requires this (FR-018, FR-034); T029 pins the order so it is not "fixed" by accident.
