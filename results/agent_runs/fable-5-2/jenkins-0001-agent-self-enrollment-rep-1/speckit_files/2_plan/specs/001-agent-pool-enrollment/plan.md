# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pool-enrollment` | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-agent-pool-enrollment/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams get **agent pools** that an administrator creates and bounds (ceiling, permitted labels, permitted
hook hosts, maintainers) and that named maintainers run without Overall/Administer. A machine holding a
short-lived **enrollment token** calls `POST /agent-pools/<pool>/enroll`, is created (or refreshed) as an
ordinary inbound WebSocket agent in `EXCLUSIVE` mode, and receives the values to connect.

Technical approach: a new core package `jenkins.agents.pools` with one root action serving both the open
enrollment endpoint and the read-protected pool pages/API, a pool-side membership registry that is the sole
authority on which nodes are pool agents, a two-phase reserve → hook → commit enrollment that keeps the
ceiling and token limits exact without holding a lock across the admission hook, hashed tokens modelled on
`ApiTokenStore`, an allow-listed outbound hook client, four CLI commands, Jelly views, and a single
system-property switch. Two small changes to existing core classes are required: per-membership connection
secrets for pool agents (`JnlpAgentReceiver`) and an add-if-absent node operation (`Nodes`).
Details and rationale: [research.md](./research.md).

## Technical Context

**Language/Version**: Java, compiled and tested on JDK 21 and 25 (as in `Jenkinsfile`); Jelly for views; a small amount of plain JavaScript as a Stapler adjunct

**Primary Dependencies**: Jenkins core 2.591-SNAPSHOT and what it already ships: Stapler (routing, `@Exported` remote API, `@POST`/`@RequirePOST`), Remoting (inbound agent protocol, unchanged), Spring Security (`Authentication`), XStream via `XmlFile`, `net.sf.json`, `java.net.http.HttpClient` through `ProxyConfiguration`, args4j for CLI commands. No new dependency

**Storage**: Files under `$JENKINS_HOME/agent-pools/<pool>/`: `config.xml`, `tokens.xml`, `agents.xml` (XStream) and `activity.jsonl` (append-only JSON lines, rotated). Pool agents are ordinary nodes under `$JENKINS_HOME/nodes/`. Secrets at rest use `hudson.util.Secret`; token values are stored as SHA-256 hashes

**Testing**: JUnit 5. Unit tests in `core/src/test/java/jenkins/agents/pools/`; integration tests with `JenkinsRule` (`@WithJenkins`) in `test/src/test/java/jenkins/agents/pools/`, including real `agent.jar` connections, a local stub HTTP server for the hook, and concurrency tests

**Target Platform**: Jenkins controller (any OS/servlet container Jenkins supports). Enrolling machines: Linux, Windows, Kubernetes pods; anything that can send one HTTPS request and run `agent.jar`

**Project Type**: Feature inside an existing Java web application (Jenkins core, Maven multi-module); server-rendered UI

**Performance Goals**: 300 simultaneous enrollments answered within 60 s on an 8 vCPU controller (SC-002); p95 under 500 ms without a hook (SC-003); unaccepted-token requests answered without reading the body or touching disk; no enrollment waits on another's hook (FR-028)

**Constraints**: Ceiling and token maximum never exceeded under concurrency (FR-027); administrator-only limits unchangeable by anyone else on any interface (FR-005); no token value, hook secret or agent secret in logs, Activity, API or hook requests (FR-019, FR-045); open endpoint must not weaken read protection of anything else under `agent-pools`; no remoting protocol change; no new plugin-facing API (`@Restricted(NoExternalUse.class)`); configuration changes without restart; whole feature removable with `jenkins.agentpools.enabled=false`

**Scale/Scope**: Tens of pools per controller, up to a few hundred agents per pool, up to 100 live tokens per pool, 5,000 Activity entries per pool. Roughly 30 new Java classes, 10 Jelly views, 4 CLI commands, 2 existing Java classes and 1 existing Jelly view modified

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: it defines no principles, so it
imposes no gates and there is nothing to violate. In its place the plan holds itself to the repository's
own rules, treated as gates:

| Gate (source) | Pre-research | Post-design |
|---|---|---|
| Use the existing languages, modules and layout; no new module or dependency (user instruction, `pom.xml`) | PASS | PASS: one new package in `core`, tests in `core` and `test` |
| New Java in `jenkins.*` packages, restricted from external use unless an API is intended (`CONTRIBUTING.md`, access-modifier usage in `jenkins.agents`) | PASS | PASS: all new types `@Restricted(NoExternalUse.class)`; two restricted additions to existing classes |
| Every web method that changes state is POST-only and permission-checked; views escape by default (existing core practice) | PASS | PASS: see [contracts/web-and-remote-api.md](./contracts/web-and-remote-api.md); three explicit guards (research R10) |
| Automated tests accompany the change (`CONTRIBUTING.md`) | PASS | PASS: contract-test lists in each contract; concurrency and access-matrix suites |
| Code formatted with Spotless; user-visible strings localisable through `Messages.properties` / Jelly `.properties` | PASS | PASS |
| Backward compatibility of existing behaviour | PASS | PASS: secret lookup changes only for `PoolAgentComputer`; `Nodes#addNode` unchanged |

Spec Kit's own Markdown documents under `specs/` are exempt from any repository rule about creating
Markdown files (user instruction). No gate failures; Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pool-enrollment/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── enrollment-api.md
│   ├── admission-hook.md
│   ├── cli.md
│   └── web-and-remote-api.md
├── checklists/
│   └── requirements.md  # from /speckit-specify
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPools.java                 # ENABLED switch (jenkins.agentpools.enabled), constants, limits
├── AgentPoolsFilter.java           # ExtensionFilter: hides entry points when disabled
├── AgentPoolRegistry.java          # loads/saves pools; the single lock; name lookup across pools
├── AgentPool.java                  # settings, limits, guards (requireRead/Maintainer/Admin), pages, @Exported API
├── AgentPoolsAction.java           # root action "agent-pools": list, create, routing, read check
├── AgentPoolsLink.java             # ManagementLink
├── EnrollmentEndpoint.java         # @POST doEnroll: parse, respond, error mapping
├── EnrollmentCrumbExclusion.java   # exempts exactly /agent-pools/<pool>/enroll
├── EnrollmentService.java          # reserve → hook → commit
├── EnrollmentRequest.java          # validated request model + validation
├── EnrollmentException.java        # status + error code
├── AgentNames.java                 # normalisation, reserved names, label-clash check
├── LabelPolicy.java                # permitted-label matching, clamp, dropped labels
├── EnrollmentToken.java            # token record + state
├── TokenStore.java                 # create, verify (hash), revoke, default token + rotation, prune
├── PoolMembership.java             # membership record
├── PoolAgent.java                  # node (Slave subclass, EXCLUSIVE, websocket launcher)
├── PoolAgentComputer.java          # per-membership secret; refuses node reconfiguration
├── PoolAgentListener.java          # NodeListener/ComputerListener: consistency, offlineSince, first build
├── AdmissionHook.java              # hook configuration (url, Secret, onUnreachable)
├── AdmissionHookClient.java        # allow-listed HTTP client, redirects, deadline, decision parsing
├── HookDecision.java
├── ActivityLog.java                # ring + JSON-lines persistence, aggregation of unaccepted tokens
├── ActivityEntry.java              # @Exported with per-caller redaction
├── PoolMetrics.java                # counters, rings, utilization sampling
├── BootstrapSnippets.java          # template filling with per-format encoders
├── AgentPoolMaintenance.java       # AsyncPeriodicWork: retention, default-token rotation, pruning
└── cli/
    ├── ListAgentPoolsCommand.java
    ├── CreateEnrollmentTokenCommand.java
    ├── RevokeEnrollmentTokenCommand.java
    └── RemovePoolAgentCommand.java

core/src/main/resources/jenkins/agents/pools/
├── Messages.properties
├── AgentPoolsAction/{index,new}.jelly (+ .properties)
├── AgentPool/{index,agents,tokens,tokenCreated,bootstrap,activity,configure,tabs,sidepanel}.jelly (+ .properties)
├── AgentPool/test-hook.js          # adjunct, no inline script
├── PoolAgentComputer/configure.jelly   # read-only notice linking to the pool
├── bootstrap/{cloud-init.yaml,daemonset.yaml,agent.service,windows.ps1}.template
└── cli/*/… help strings in Messages.properties

Existing files modified
├── core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java   # getSecretOf: ask PoolAgentComputer (research R3)
├── core/src/main/java/jenkins/model/Nodes.java                # addNodeIfAbsent, restricted (research R5)
└── core/src/main/resources/hudson/model/ComputerSet/index.jelly (+ .properties)  # "Agent Pools" link

core/src/test/java/jenkins/agents/pools/        # unit tests
├── AgentNamesTest.java, LabelPolicyTest.java, EnrollmentRequestTest.java
├── EnrollmentTokenTest.java, BootstrapSnippetsTest.java, ActivityLogTest.java

test/src/test/java/jenkins/agents/pools/        # integration tests (JenkinsRule)
├── AgentPoolAccessTest.java            # access matrix for every route, both URL prefixes
├── AgentPoolConfigTest.java            # admin-only fields, permitted labels, relabel on change, delete
├── EnrollmentEndpointTest.java         # contract rows, name classification, no disclosure
├── EnrollmentConcurrencyTest.java      # single-use ×50, ceiling ×300, same-name duplicates
├── EnrollmentAgentConnectTest.java     # real agent.jar, Freestyle + Pipeline, EXCLUSIVE mode, secret scope
├── ReEnrollmentAndMoveTest.java
├── TokenLifecycleTest.java             # shown once, rotation, revoke, remove agents by token
├── AdmissionHookTest.java              # stub server; allow-list, redirects, secret header, timeouts
├── PoolRetentionTest.java
├── AgentPoolApiTest.java               # JSON/XML depth 0/1 redaction, tree/xpath
├── AgentPoolCliTest.java
├── PoolAgentTamperTest.java            # config.xml POST / update-node / forged PoolAgent refused or inert
├── BootstrapTabTest.java
└── AgentPoolsDisabledTest.java         # jenkins.agentpools.enabled=false
```

**Structure Decision**: The feature is added to the existing `core` Maven module as package
`jenkins.agents.pools`, beside `jenkins.agents.CloudSet`/`CloudsLink`/`WebSocketAgents`, with views in the
matching resources directory and integration tests in the existing `test` module, exactly as other core
features are laid out. No new module, no frontend bundle changes (views use existing Jelly components and one
adjunct script), no changes to `cli`, `websocket` or `war`.

## Design overview

Each item is expanded in [research.md](./research.md) (R-numbers) and the contracts.

1. **Routing and read protection (R2)**: `AgentPoolsAction` is an `UnprotectedRootAction` so that machines
   can reach `/agent-pools/<pool>/enroll` without Overall/Read. Because that exempts the whole prefix from
   Jenkins' global read check, `getDynamic` returns the enrollment object only for that exact path and
   checks `Jenkins.READ` before resolving anything else; `AgentPool#getTarget` repeats the check.
2. **Three guards (R10)**: every pool method begins with `requireRead()`, `requireMaintainer()` or
   `requireAdmin()`. Maintainer status is computed per call from the pool's list and the caller's current
   authorities; no global `Permission` is added. Administrator-only settings are bound only for
   administrators.
3. **Membership authority and tamper resistance (R4)**: the pool's `agents.xml` decides what is a pool
   agent. `PoolAgentComputer` refuses the ordinary node configuration routes; a listener reconciles
   deletions and out-of-band replacements. Pool actions on agents resolve the name in the pool's own
   records before acting as `SYSTEM`.
4. **Enrollment (R5, R7, R8)**: token check first and cheap; reserve under one short lock (token uses,
   name classification, ceiling, counting in-flight reservations); hook outside the lock; commit under the
   lock with re-validation; `Nodes#addNodeIfAbsent` so an existing node can never be overwritten.
5. **Connection secret (R3)**: pool agents use a per-membership HMAC secret instead of the permanent
   name-derived one, so a secret obtained through enrollment is useless for any other node that later bears
   the name and dies with the membership.
6. **Labels (R4, R8)**: computed only by the pool, clamped to the administrator's permitted labels at
   enrollment and again whenever pool settings change; a requested name that would act as a foreign label is
   refused.
7. **Tokens (R6)**: 256-bit random values, stored hashed, shown once; the current default token alone is
   retained encrypted for maintainers' Bootstrap material and erased when superseded; expiry is an enum with
   no "never".
8. **Admission hook (R9)**: per-hop allow-list check, manual redirects, shared secret only to the configured
   HTTPS origin, 10 s overall deadline, size-limited body, strict decision parsing, bounded in-flight calls.
9. **Activity and metrics (R11, R12)**: JSON-lines log with a 5,000-entry ring, aggregated unaccepted-token
   entries, per-caller redaction of source addresses and hook excerpts; in-memory metrics exposed on
   Overview and the remote API.
10. **Maintenance (R13)**: one periodic task for retention, default-token rotation and pruning.
11. **Feature switch (R15)**: an `ExtensionFilter` removes all entry points; stored data and existing agents
    keep working.

## Requirement coverage

| Requirements | Delivered by |
|---|---|
| FR-001 to FR-010 (pools) | `AgentPoolsAction`, `AgentPoolsLink`, `AgentPool`, `AgentPoolRegistry`, views, `ComputerSet/index.jelly` |
| FR-011 to FR-019 (tokens) | `TokenStore`, `EnrollmentToken`, `AgentPoolMaintenance`, Tokens views |
| FR-020 to FR-022, FR-065 (bootstrap) | `BootstrapSnippets`, templates, Bootstrap view |
| FR-023 to FR-030, FR-039 to FR-041 (endpoint) | `EnrollmentEndpoint`, `EnrollmentCrumbExclusion`, `EnrollmentRequest`, `EnrollmentService`, `AgentNames` |
| FR-031 to FR-034 (names, returning, moves) | `EnrollmentService`, `AgentPoolRegistry`, `AgentNames`, `Nodes#addNodeIfAbsent` |
| FR-035 to FR-038, FR-042 (agent, labels) | `LabelPolicy`, `PoolAgent`, `PoolAgentComputer`, `PoolAgentListener`, `JnlpAgentReceiver` |
| FR-043 to FR-047 (access, visibility) | guards in `AgentPool`, redacting getters in `AgentPool`/`ActivityEntry`, escape-by-default views |
| FR-048 to FR-054 (hook) | `AdmissionHook`, `AdmissionHookClient`, `HookDecision` |
| FR-055 to FR-057 (agents, retention) | `AgentPool` agent actions, `PoolMembership`, `AgentPoolMaintenance` |
| FR-058, FR-059 (CLI) | `jenkins.agents.pools.cli.*` |
| FR-060 to FR-062 (activity, metrics) | `ActivityLog`, `ActivityEntry`, `PoolMetrics` |
| FR-063, FR-064 (rollout) | `AgentPools`, `AgentPoolsFilter` |

## Suggested build order (input for `/speckit-tasks`)

1. Foundation: `AgentPools` switch and filter; `AgentPoolRegistry` + persistence; `AgentPool` model with the
   three guards; `LabelPolicy`; `AgentNames`; `Nodes#addNodeIfAbsent`.
2. US1 (P1): root action, routing and read protection, list/create/settings/delete pages, management link.
3. US2 (P1): `TokenStore` (default token only), `PoolAgent`/`PoolAgentComputer` + secret lookup,
   `EnrollmentEndpoint`/`EnrollmentService` without hook, crumb exclusion, concurrency tests.
4. US3, US4, US5, US6 (P2): token UI and lifecycle; Bootstrap snippets; label recomputation and name/label
   clash; returning agents and moves.
5. US7, US8, US9, US10 (P3): hook client and Test hook; read-only views and Nodes/side-panel links; Agents tab
   actions and retention; CLI and remote API.
6. Cross-cutting: Activity and metrics completeness, disabled-feature tests, tamper tests, localisation
   strings, Spotless.

## Risks

| Risk | Mitigation |
|---|---|
| A pool page or API becomes readable without Overall/Read because the prefix is unprotected | Single choke point in `getDynamic` plus `getTarget`; `AgentPoolAccessTest` walks every route for a caller without read access, on both URL prefixes |
| Lock ordering between the pool lock and the `Queue` lock | Listeners never take the pool lock inline; node add/remove is called with only the pool lock held; concurrency tests run with builds queued |
| Change in `JnlpAgentReceiver` affects other agents | Branch only for `PoolAgentComputer`; existing `WebSocketAgentsTest` and inbound-agent tests must stay green |
| Blocking hook calls occupy request threads | Reservations bound new-agent calls by free capacity; per-pool cap on in-flight calls; 10 s deadline |
| Metrics and utilization reset on restart | Stated on the Overview page; persistence can be added later without contract change |
| Spec decisions marked for confirmation (spec Assumptions) and the five plan decisions marked **[beyond spec]** (research.md, last section) have not been reviewed by product/engineering | Listed explicitly; none blocks implementation and each is isolated to one class |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The table is intentionally empty.

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| – | – | – |
