---
description: "Implementation tasks for Agent Pools & Self-Enrollment"
---

# Tasks: Agent Pools & Self-Enrollment

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [controller data model](data-model.md), [interface contracts](contracts/interfaces.md) and [validation scenarios](quickstart.md).

Paths are relative to the repository root. Within a phase, complete the tasks in order except for the parallel groups listed below. Write the specified contract and acceptance checks first and confirm they fail on the missing behavior. Field references use the record and field wording from the data model table.

## Phase 1: Setup

- [ ] T001 Verify the existing Maven reactor in `pom.xml` builds the controller WAR with the quickstart toolchain. Establish a reusable JenkinsRule fixture for an empty controller, admin, typed group maintainer and reader in `test/src/test/java/jenkins/agents/pools/PoolTestSupport.java`.

## Phase 2: Foundational prerequisites

- [ ] T002 [P] Define the versioned configuration and validation rules in `core/src/main/java/jenkins/agents/pools/Pool.java` from [data-model.md](data-model.md) fields `Pool.immutable UUID`, `Pool.unique URL slug`, `Pool.Description`, `Pool.literal labels`, `Pool.name grants`, `Pool.allowed routing labels`, `Pool.typed user/group maintainers`, `Pool.creator`, `Pool.max members`, `Pool.positive default executors`, `Pool.platform remote roots`, `Pool.retention`, `Pool.hook policy`, `Pool.revision`. Support live revision changes and enforce distinguishable name grants.
- [ ] T003 [P] Implement membership persistence and lookup indexes in `core/src/main/java/jenkins/agents/pools/Membership.java` from [data-model.md](data-model.md) fields `Membership.UUID`, `Membership.unique node name`, `Membership.one pool UUID`, `Membership.Stable root`, `Membership.protected inbound secret`, `Membership.machine proof verifier`, `Membership.trusted inventory issuer/subject`, `Membership.current enrolling token ID`, `Membership.timestamp`, `Membership.facts`, `Membership.labels`, `Membership.executors`, `Membership.offline-since`, `Membership.Keep`, `Membership.first-build time`. Bind connection authority to an incarnation.
- [ ] T004 [P] Define credential records and scoped validation in `core/src/main/java/jenkins/agents/pools/EnrollmentToken.java` from [data-model.md](data-model.md) fields `Token.UUID`, `Token.pool UUID`, `Token.Random high-entropy bearer`, `Token.lookup digest`, `Token.first six characters`, `Token.sponsor`, `Token.issuer kind`, `Token.note`, `Token.timestamps`, `Token.limit`, `Token.uses`, `Token.revoked time`. Use Jenkins Secret for recoverable default credentials per the model.
- [ ] T005 [P] Implement bounded append and trimming in `core/src/main/java/jenkins/agents/pools/PoolActivity.java` from [data-model.md](data-model.md) fields `Activity.pool UUID`, `Activity.sequence`, `Activity.Timestamp`, `Activity.operation`, `Activity.member`, `Activity.actor`, `Activity.sponsor`, `Activity.token ID/note`, `Activity.request source`, `Activity.selected facts`, `Activity.refusal class`, `Activity.hook status/latency`, `Activity.maintainer diagnostic`, `Activity.transaction ID`.
- [ ] T006 Coordinate normalized-name reservations with ordinary add, replace, rename and delete paths in `core/src/main/java/jenkins/model/Nodes.java`. Use addNodeIfAbsent and conditional operations checking member incarnation. Preserve ordinary node behavior and reserve built-in names and filesystem aliases.
- [ ] T007 Implement the empty registry, versioned XmlFile checkpoint, journal, durable commit marker and recovery in `core/src/main/java/jenkins/agents/pools/PoolRegistry.java`. Apply the data-model lock order, stage before/after node images with token, membership and audit deltas, batch durable flushes and compact off-path. Fence scheduling, connections and requests until recovery restores aborted operations and replays committed IDs. Implement the enabled-by-default system property for entry points and workers.
- [ ] T008 Implement shared admin, realm-aware typed maintainer and reader checks in `core/src/main/java/jenkins/agents/pools/PoolPermissions.java`. Recheck current identity and scope on each operation and preserve native node ACLs.

## Phase 3: US1 — Delegate a fleet and run its first build (P1, MVP)

**Goal and independent test** — From an empty controller, delegate Helix, change executor defaults, launch a prepared GPU machine and run labeled Freestyle and Pipeline jobs. Leave the unrestricted job queued. Inspect capacity and utilization as a reader.

- [ ] T009 [P] [US1] Cover the enrollment request/response contract, wrong-pool credentials, malformed or unauthorized input, normalized collisions, last place, lost reply and failure rollback in `test/src/test/java/jenkins/agents/pools/EnrollmentContractTest.java`.
- [ ] T010 [P] [US1] Cover management URLs, native ACLs, reader and maintainer views and JSON/XML visibility across depth, tree and XPath in `test/src/test/java/jenkins/agents/pools/PoolSurfaceTest.java`.
- [ ] T011 [P] [US1] Exercise first build through a TLS proxy with context path and a real WebSocket agent in `test/src/test/java/jenkins/agents/pools/PoolFirstBuildTest.java`. Verify exclusive matching, changed defaults, boot time and ordinary inbound compatibility. Exercise Pipeline on the quickstart controller with Pipeline installed.
- [ ] T012 [US1] Implement pool creation, live settings edits and atomic initial default issuance in `core/src/main/java/jenkins/agents/pools/PoolService.java`. Enforce admin-only grants, ceiling and maintainer changes, prevent lowering capacity below membership and restrict delegated defaults to their scope.
- [ ] T013 [US1] Implement a permanent exclusive inbound node in `core/src/main/java/jenkins/agents/pools/PoolNode.java`. Select platform root and positive executor override or default. Validate the final name and every advertised literal atom including implicit and plugin labels against admin scope. Quiesce affected nodes immediately when live grants narrow.
- [ ] T014 [US1] Implement admission in `core/src/main/java/jenkins/agents/pools/AdmissionService.java`: snapshot policy, normalize names in contract order, retry generated collisions only, recheck UUID, revision, token, identity, scope and capacity under guards and durably charge each successful request. Persist request ID, payload binding and proof for identical committed retries with a valid token and matching incarnation. Audit refusals without allocating credentials.
- [ ] T015 [US1] Select committed member secrets consistently in `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java` and `core/src/main/java/hudson/slaves/SlaveComputer.java`. Preserve existing secret resolution for ordinary nodes and reject pending or fenced members on inbound paths.
- [ ] T016 [US1] Add the single root dispatcher and management fallback in `core/src/main/java/jenkins/agents/pools/AgentPools.java` and exact machine POST exemption in `core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java`. Enforce the HTTPS, bearer-only, bounded JSON request and all status/code mappings in contracts/interfaces.md. Return no-store settings with the configured external URL only after commit. Gate every human route and require permission and crumb-protected POST for browser mutations.
- [ ] T017 [US1] Accumulate controller listener events and minute buckets in `core/src/main/java/jenkins/agents/pools/PoolStatistics.java` from [data-model.md](data-model.md) fields `Statistics.pool UUID`, `Statistics.time bucket`, `Statistics.Admissions per minute`, `Statistics.refusals by bounded reason class`, `Statistics.latency distribution`, `Statistics.current membership`, `Statistics.enrollment-to-first-build samples`, `Statistics.busy and online executor-seconds`. Split intervals on capacity and occupancy changes and compute the model’s preceding-day ratio.
- [ ] T018 [US1] Build caller-filtered snapshots for all six tabs and Api in `core/src/main/java/jenkins/agents/pools/PoolProjection.java`. Export authorized depth-one sections, check last-build job visibility and exclude recoverable secrets and credential-bearing snippets at every depth.
- [ ] T019 [US1] Render the collection, admin creation, Overview, Agents, Activity, Bootstrap and restricted Settings/Tokens tab navigation in `core/src/main/resources/jenkins/agents/pools/AgentPools/index.jelly` and `core/src/main/resources/jenkins/agents/pools/PoolPage/index.jelly`. Add gated discovery links in `core/src/main/resources/hudson/model/View/sidepanel.jelly` and `core/src/main/resources/hudson/model/ComputerSet/index.jelly`. Localize text and render reader-safe fields from projections.
- [ ] T020 [US1] Implement explicit authorized default copy and reader placeholder rendering in `core/src/main/java/jenkins/agents/pools/PoolBootstrap.java`. Ship `core/src/main/resources/jenkins/agents/pools/bootstrap/cloud-init.yaml`, `core/src/main/resources/jenkins/agents/pools/bootstrap/daemonset.yaml`, `core/src/main/resources/jenkins/agents/pools/bootstrap/systemd.service` and `core/src/main/resources/jenkins/agents/pools/bootstrap/service.ps1` with safe quoting, trusted TLS, persisted pre-request proof and request ID, protected reconnect settings and existing agent.jar WebSocket flags. Use durable per-host Kubernetes storage and restartable services.
- [ ] T021 [US1] Implement Read-gated list-agent-pools in `core/src/main/java/jenkins/agents/pools/ListAgentPoolsCommand.java` using the collection projection and feature gate.

## Phase 4: US2 — Issue and retire enrollment credentials (P1)

**Goal and independent test** — Race two machines for one use, identify the winner and creator in Activity, revoke another token while its agent stays online and remove associated members. Advance a controlled clock through default rotation and expiry.

- [ ] T022 [P] [US2] Cover the one-use race, revocation concurrent with commit, overlap, restart and immediately replacing a revoked current default in `test/src/test/java/jenkins/agents/pools/TokenLifecycleTest.java`.
- [ ] T023 [P] [US2] Cover UI and CLI issue/revoke contracts, permission failures, ambiguous prefixes, safe output and removal filtered by current token in `test/src/test/java/jenkins/agents/pools/TokenSurfaceTest.java`.
- [ ] T024 [US2] Implement custom issue, one-time reveal, metadata listing and unique-prefix revoke in `core/src/main/java/jenkins/agents/pools/TokenService.java`. Apply contract defaults and bounds, including refusal of zero TTL. Rotate under the pool guard on schedule, startup and snippet retrieval. Preserve predecessor expiry, original sponsor and current sessions, and record issuance and revocation.
- [ ] T025 [US2] Wire Tokens and Agents actions in `core/src/main/java/jenkins/agents/pools/PoolPage.java` and `core/src/main/resources/jenkins/agents/pools/PoolPage/tokens.jelly`. Recheck maintenance rights, current pool and current token association for each bulk removal, fence retired incarnations and audit results through the registry.
- [ ] T026 [US2] Implement create-enrollment-token and revoke-enrollment-token in `core/src/main/java/jenkins/agents/pools/CreateEnrollmentTokenCommand.java` and `core/src/main/java/jenkins/agents/pools/RevokeEnrollmentTokenCommand.java` with the documented args4j options, shared service checks, one-time stdout, safe stderr, nonzero failures and feature gating.

## Phase 5: US3 — Admit inventory-approved machines at scale (P2)

**Goal and independent test** — Use a mock inventory returning allow, deny and delayed answers. Ready approvals proceed independently, denials preserve uses and Test Hook displays a sanitized sample without admitting a machine.

- [ ] T027 [P] [US3] Cover inventory payload, allow/deny, invalid bodies, deadline, redirect and proxy policy and sample diagnostic redaction in `test/src/test/java/jenkins/agents/pools/InventoryContractTest.java`.
- [ ] T028 [P] [US3] Exercise slow and fast decisions together, policy edits, deletion and revocation during pending decisions, failure-open and explicit denial in `test/src/test/java/jenkins/agents/pools/InventoryAdmissionTest.java`.
- [ ] T029 [US3] Implement request-scoped decisions in `core/src/main/java/jenkins/agents/pools/HookDecision.java` from [data-model.md](data-model.md) fields `Hook decision.Request ID`, `Hook decision.pool and policy revision`, `Hook decision.result`, `Hook decision.explicit reason`, `Hook decision.labels`, `Hook decision.optional authenticated inventory subject`, `Hook decision.duration`, `Hook decision.status`, `Hook decision.sanitized diagnostic`. Accept continuity assertions only from an independently authenticating admin-bound HTTPS issuer.
- [ ] T030 [US3] Implement bounded asynchronous inventory I/O in `core/src/main/java/jenkins/agents/pools/InventoryClient.java`. Apply the inventory contract’s outbound allowlist at actual connection or enforcing proxy and every redirect, preserving POST and stripping origin credentials as specified. Share the total deadline across all hops and reads. Send only allowed fields, enforce typed decisions and sanitize bounded diagnostics before storage or display.
- [ ] T031 [US3] Integrate the decision between snapshot and commit in `core/src/main/java/jenkins/agents/pools/AdmissionService.java` without holding mutation locks or blocking unrelated workers. Apply explicit denial and failure policy, revalidate policy revision and authority, enforce scope on returned labels and record latency, refusal and diagnostics.
- [ ] T032 [US3] Add authorized hook configuration and sample Test Hook in `core/src/main/java/jenkins/agents/pools/PoolPage.java` and `core/src/main/resources/jenkins/agents/pools/PoolPage/settings.jelly`. Use the same client and outbound policy, persist protected secret and failure mode, display redacted inert headers/body/status and skip admission accounting.

## Phase 6: US4 — Rebuild, promote and retire a machine (P2)

**Goal and independent test** — Refresh at capacity, promote with source authority, verify paired histories, then compare kept, continuously offline and reconnected agents across the retention deadline.

- [ ] T033 [P] [US4] Cover refresh, fresh-disk reassociation, trusted subject uniqueness, refused and concurrent moves and history preservation in `test/src/test/java/jenkins/agents/pools/PoolIdentityTest.java`.
- [ ] T034 [P] [US4] Cover Keep, offline/reconnect epochs, native node mutations, scoped remove CLI and restart during deletion or retention in `test/src/test/java/jenkins/agents/pools/PoolRetirementTest.java`.
- [ ] T035 [US4] Implement verified refresh, owner-approved single-use reassociation and source-approved move in `core/src/main/java/jenkins/agents/pools/AdmissionService.java` and `core/src/main/java/jenkins/agents/pools/MoveGrant.java` following [data-model.md](data-model.md) fields `Membership.member`, `Membership.destination UUID`, `Membership.policy revision`. Bind reassociation to replacement identity. Replace facts, labels and executor settings while preserving identity, root, history and statistics. Check destination capacity only for growth, consume applicable grants and write both move events atomically.
- [ ] T036 [US4] Implement guarded disconnect, remove, Keep and resumed pool deletion in `core/src/main/java/jenkins/agents/pools/PoolLifecycle.java`. Persist continuous offline epochs, clear on reconnect and handle shutdown uncertainty. Recheck epoch, Keep, identity and live retention before removal. On pool deletion invalidate all tokens and fence pending requests before draining outside locks. Resume by UUID even if the slug is reused.
- [ ] T037 [US4] Bind lifecycle handling to native configure/connect/disconnect/delete paths and connection events in `core/src/main/java/jenkins/agents/pools/PoolNode.java` and `core/src/main/java/jenkins/agents/pools/PoolComputerListener.java`. Preserve native ACLs and synchronize membership, routing and audit through shared mutations.
- [ ] T038 [US4] Expose source grants, reassociation, Keep, disconnect, removal and admin pool deletion through authorized POSTs in `core/src/main/java/jenkins/agents/pools/PoolPage.java` and `core/src/main/resources/jenkins/agents/pools/PoolPage/agents.jelly`. Implement remove-pool-agent in `core/src/main/java/jenkins/agents/pools/RemovePoolAgentCommand.java` with current membership check, disabled gate and safe failure output.

## Phase 7: Polish and cross-cutting validation

- [ ] T039 [P] Add localized Swarm migration guidance to `core/src/main/resources/jenkins/agents/pools/PoolPage/bootstrap.jelly` mapping all three flags to their enrollment fields and explaining label scope and credential storage.
- [ ] T040 [P] Exercise process termination on either side of durable commit, replay, disabled startup and re-enable in `test/src/test/java/jenkins/agents/pools/PoolRecoveryTest.java`. Compare node XML, inbound authority, membership, uses and audit. Check ordinary nodes, all links, endpoints, workers and four commands with the feature disabled.
- [ ] T041 Run the reactor suite and inspect Surefire counts, then execute `specs/001-agent-self-enrollment/quickstart.md` including all four bootstrap formats, Windows service restart, reverse proxy, Pipeline and permission checks. Record first-build timing and separate eight-vCPU barrier-run results for 300 commits within 60 seconds, no-hook p95 below 500 ms and delayed-hook independence.
- [ ] T042 Record partner measurement owners, baseline cohorts, collection dates and measurement procedure alongside the outcomes in `specs/001-agent-self-enrollment/quickstart.md` for SC-005 and SC-006. Evaluate the May 2027 median, six-month ticket reduction and one-year Swarm adoption on their specified observation dates.

## Dependencies and parallel execution

Setup → foundation → US1. US2 and US3 build on US1. US4 uses US1 admission, US2 retirement primitives and US3 authenticated inventory decisions. All four feed final validation. Sequence edits to shared dispatcher, page and admission classes.

| Phase | Parallel example |
|---|---|
| Foundation | Define pool, membership, token and activity records in separate files. |
| US1 | Write enrollment contract, operator visibility and WebSocket scheduling checks concurrently. |
| US2 | Write clock/race tests alongside UI/CLI contract tests. |
| US3 | Write inventory client contract tests alongside pending-admission concurrency tests. |
| US4 | Write identity and move tests alongside retirement and restart tests. |

## Implementation strategy

Deliver phases 1–3 first. Demonstrate the first labeled build using the initial default credential, then verify reader visibility. Add credential lifecycle, inventory and machine lifecycle in priority order, running each independent test at its story checkpoint. Run recovery and reference-host performance validation before release. Track partner outcomes after release.
