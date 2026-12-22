# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pool-enrollment` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-agent-pool-enrollment/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add **Agent Pools** to Jenkins core. Teams own pools of ordinary inbound agents. Machines join a pool on their own by
POSTing a short-lived **enrollment token** to `/agent-pool-enroll/{pool}`; they get back the name, secret, root URL and
work directory they need to connect over the existing inbound WebSocket transport.

Technical approach (details in [research.md](./research.md)):

- New package `jenkins.agents.pools` in `core`. The pool model is persisted with XStream under
  `$JENKINS_HOME/agent-pools/`. Pool membership is a `NodeProperty` on standard `DumbSlave` + `JNLPLauncher(webSocket)`
  agents in `EXCLUSIVE` mode.
- The enrollment endpoint is an `UnprotectedRootAction` with a narrow `CrumbExclusion`. Each pool has an
  `EnrollmentGate` that reserves the ceiling slot, the token use and the name atomically before the admission hook call
  and releases them on failure. No pool-wide lock is held while the hook runs.
- Tokens: a `jpe_` prefix plus 256 random bits, stored as SHA-256 and compared in constant time. Only the pool's current
  default token is also stored encrypted (`Secret`), and it rotates automatically.
- Name protection: connection details are returned only for new names, or for offline members of the same pool (or of
  a source pool that allows moves to this pool). An issued-name registry and an administrative monitor address the
  remaining risk that the secret is derived from the name alone.
- Labels come from the pool's labels, plus reported and hook labels that match administrator-permitted glob patterns,
  plus os/arch values from a fixed list.
- The admission hook uses the JDK `HttpClient` from `ProxyConfiguration`. Hosts must be on an administrator allowlist,
  and loopback and link-local addresses are always blocked. Redirects are checked hop by hop, with a 10 s overall
  deadline and a bounded executor.
- Pool UI is Jelly with `l:tabBar` tabs: Overview, Agents, Tokens, Bootstrap, Activity and Settings. Maintainers are
  checked on the server for every channel (UI, crafted POST, CLI, API). There are four CLI commands, `@ExportedBean`
  APIs that hide sensitive fields per caller, periodic tasks for retention, default-token rotation and utilization, and
  the feature flag `jenkins.agentpools.enabled`.

## Technical Context

**Language/Version**: Java 21 (CI also builds on 25; see `Jenkinsfile` `jdks: [21, 25]`). Jelly/Groovy views. JavaScript
(ES modules, webpack) and SCSS for the small amount of page script.

**Primary Dependencies**: Jenkins core only: Stapler (routing, `@ExportedBean`, `@POST`, `@RequirePOST`), XStream
`XmlFile`, `net.sf.json`, args4j (CLI), Jenkins remoting (inbound WebSocket, existing), Spring Security
`Authentication` (via core), JDK `java.net.http.HttpClient` via `hudson.ProxyConfiguration`, Guava (already in core).
**No new dependencies.**

**Storage**: Files under `$JENKINS_HOME/agent-pools/`: `agent-pools.xml`, `<pool>/config.xml`, `<pool>/tokens.xml`,
`<pool>/activity.xml` and `issued-agent-names.xml`. Membership is stored in each node's `nodes/<name>/config.xml`.

**Testing**: JUnit 5 unit tests in `core/src/test/java/jenkins/agents/pools/`. JenkinsRule, RealJenkinsRule and
InboundAgentRule functional tests in `test/src/test/java/jenkins/agents/pools/`. CLI tests use `CLICommandInvoker`.
Frontend uses vitest and `yarn lint`. Pipeline end-to-end coverage goes to the ATH and the quickstart, because the
`test` module has no Pipeline plugins. Formatting is checked with `mvn spotless:check`.

**Target Platform**: Jenkins controller on any supported OS and JVM. Enrolling machines are Linux, Windows, macOS,
FreeBSD or Kubernetes, connecting over HTTP(S)/WebSocket, possibly through a reverse proxy.

**Project Type**: Web application and server (Jenkins core module, plus the WAR's frontend bundle).

**Performance Goals**:
- 300 concurrent enrollments for one pool complete within 60 s on 8 vCPUs (SC-002).
- Enrollment p95 is under 500 ms without a hook (SC-003).
- One 10 s hook call adds no more than 1 s to other enrollments (SC-004).
- Time from enrollment to a buildable agent is under 60 s (SC-001).

**Constraints**:
- Ceiling and token-use limits are exact under concurrency.
- Token values are never logged, exported or recoverable, except the current default token, which is stored encrypted.
- No changes to the remoting protocol.
- Request size limits from FR-030 apply.
- The hook deadline is 10 s, with at most 5 redirects.
- Activity keeps 5,000 entries per pool. Its saves are debounced so a burst of enrollments does not rewrite the file
  hundreds of times.
- Everything works behind TLS-terminating proxies because responses use the configured root URL.

**Scale/Scope**: Tens of pools per controller and up to about 10,000 pool agents in total (the ceiling limit is 10,000
per pool). The feature adds about 6 pages, 1 public endpoint, 4 CLI commands, about 35 Java classes and about 20 Jelly
views.

No `NEEDS CLARIFICATION` items remain. All were resolved in [research.md](./research.md) (R1–R20).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template, so it defines no ratified principles and no formal
gates. In place of a constitution, the plan is checked against the repository's own conventions (`CONTRIBUTING.md`,
existing core code):

| Gate (repository convention) | Pre-design | Post-design |
|---|---|---|
| New code in `jenkins.*`; internal classes `@Restricted(NoExternalUse.class)`; new public API `@since TODO` | PASS | PASS: only `AgentPool`, `AgentPoolMembership` and `AgentPoolStatistics` are `@Restricted(Beta.class)` |
| No new third-party dependencies in core | PASS | PASS: JDK HttpClient, existing Guava and json-lib |
| State-changing web methods are POST with crumb (`@RequirePOST`/`@POST`); only machine endpoint exempt | PASS | PASS: single `CrumbExclusion` scoped to `/agent-pool-enroll/` |
| Server-side permission checks on every channel (UI, crafted request, CLI, API) | PASS | PASS: shared service methods in `AgentPool` used by Stapler, CLI and export getters |
| Escape-by-default Jelly; no untrusted HTML | PASS | PASS: research R14 |
| i18n via `Messages.properties` (English base only; translations come later via Crowdin) | PASS | PASS |
| Tests: unit in `core`, functional in `test`; ATH for complex UI | PASS | PASS: research R20 |
| `mvn spotless:apply`, `yarn lint` clean | PASS | PASS |
| Backward compatibility: feature flag off leaves ordinary nodes, no data migration | PASS | PASS: research R18 |

**Result**: No violations. Complexity Tracking is not needed.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pool-enrollment/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── enrollment-endpoint.md
│   ├── admission-hook.md
│   ├── cli.md
│   └── web-ui-and-api.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPools.java                      # feature flag, pool registry (load/save/lookup), @Initializer
├── AgentPoolsConfiguration.java         # GlobalConfiguration: permitted hook hosts (Security category)
├── AgentPoolSet.java                    # RootAction /agent-pools/ (list, createPool, getDynamic → AgentPool)
├── AgentPoolsLink.java                  # ManagementLink → /agent-pools/
├── ComputerSetAgentPoolsAction.java     # link on /computer/ side panel
├── AgentPool.java                       # model + Stapler pages/actions + @ExportedBean + permission helpers
├── PoolSettings.java                    # form DTO; admin-only field diff/enforcement
├── LabelPatterns.java                   # glob → Pattern, validation
├── LabelComputer.java                   # FR-027 label union, os/arch vocabulary
├── AgentNameResolver.java               # FR-023 normalization/fallbacks
├── EnrollmentToken.java                 # token metadata
├── EnrollmentTokenStore.java            # tokens.xml, generate/hash/match/revoke, default token
├── EnrollmentGate.java                  # atomic reservations (ceiling, token uses, names)
├── Reservation.java                     # AutoCloseable reservation handle
├── AgentPoolEnrollmentAction.java       # UnprotectedRootAction /agent-pool-enroll/{pool}
├── AgentPoolEnrollmentCrumbExclusion.java
├── EnrollmentRequest.java               # bounded JSON parsing/validation
├── EnrollmentService.java               # FR-021 pipeline: classify, reserve, hook, create/update/move, respond
├── EnrollmentException.java             # status + RefusalReason
├── RefusalReason.java
├── EnrollmentThrottle.java              # failed-attempt throttling (429)
├── AdmissionHookClient.java             # HTTP call, redirects, timeout, bounded executor
├── HookUrlGuard.java                    # allowlist + address checks
├── HookDecision.java
├── AgentPoolMembership.java             # NodeProperty
├── ActivityEntry.java
├── ActivityLog.java                     # ring buffer + debounced save
├── IssuedAgentNames.java                # residual name risk registry
├── ReusedEnrollmentNameMonitor.java     # AdministrativeMonitor + NodeListener
├── AgentPoolComputerListener.java       # offline-since tracking, first-build metric hook
├── AgentPoolRunListener.java            # time-to-first-build
├── AgentPoolRetentionWork.java          # PeriodicWork, offline cleanup
├── DefaultTokenRotationWork.java        # AsyncPeriodicWork, rotation + purge
├── AgentPoolStatistics.java             # counters / time series (FR-043)
├── AgentPoolLoadStatistics.java         # LoadStatistics subclass + updater (24 h utilization)
├── BootstrapSnippets.java               # snippet model (token or placeholder)
├── AgentPoolsExtensionFilter.java       # hides CLI/extensions when feature disabled
├── ListAgentPoolsCommand.java
├── CreateEnrollmentTokenCommand.java
├── RevokeEnrollmentTokenCommand.java
└── RemovePoolAgentCommand.java

core/src/main/resources/jenkins/agents/pools/
├── Messages.properties
├── AgentPoolSet/{index,new,sidepanel}.jelly (+ .properties)
├── AgentPool/{index,agents,tokens,tokenCreated,bootstrap,activity,configure,delete,tabs}.jelly (+ help-*.html)
├── AgentPool/bootstrap/{cloud-init,daemonset,systemd,windows-service}.jelly
├── AgentPoolsConfiguration/config.jelly
├── AgentPoolsLink/… , ReusedEnrollmentNameMonitor/message.jelly
└── *Command/ help properties

src/main/js/pages/agent-pools/{index.js,agent-pools.scss}   # confirm dialogs, Test hook rendering
webpack.config.js                                             # + "pages/agent-pools" entry

core/src/test/java/jenkins/agents/pools/
├── AgentNameResolverTest.java, LabelComputerTest.java, LabelPatternsTest.java
├── EnrollmentTokenStoreTest.java, EnrollmentRequestTest.java
├── HookUrlGuardTest.java, EnrollmentThrottleTest.java
└── EnrollmentGateConcurrencyTest.java

test/src/test/java/jenkins/agents/pools/
├── EnrollmentEndToEndTest.java          # US1 + InboundAgentRule + Freestyle build
├── EnrollmentRefusalsTest.java          # 401/409/400/429 matrix
├── EnrollmentConcurrencyTest.java       # 300 parallel, slow hook isolation
├── NameProtectionAndMoveTest.java       # US5
├── MaintainerPermissionsTest.java       # US2 UI/crafted POST/API
├── BootstrapVisibilityTest.java         # US3
├── LabelsTest.java                      # US4
├── AdmissionHookTest.java               # US6 incl. redirects/SSRF
├── RetentionTest.java                   # US8
├── AgentPoolsCliTest.java               # US9 CLI
├── AgentPoolApiTest.java                # US9 API visibility
└── FeatureFlagTest.java                 # RealJenkinsRule, FR-047
```

**Structure Decision**: This is a single Jenkins core feature that follows the existing module layout. Java model,
actions and CLI go in `core/src/main/java/jenkins/agents/pools`. Views go in the mirrored resources directory. Page
script goes in `src/main/js/pages/agent-pools` and is bundled into the WAR by webpack. Unit tests go in `core`;
JenkinsRule tests go in `test`.

## Key Design Points

1. **Enrollment pipeline** (`EnrollmentService`, following FR-021):
   throttle check → parse → token lookup (by hash) → classify the candidate name as
   NEW, RETURNING, MOVE or conflict → `gate.reserve(...)` → hook (outside any lock) → re-check the name against
   `Nodes` → create (`addNodeIfAbsent`), update (`updateNode`) or move (`replaceNode` with new membership) as `SYSTEM` →
   `reservation.commit()` → issued-name registry, Activity and statistics → JSON response. Any exception releases the
   reservation in a `try`-with-resources block. See [contracts/enrollment-endpoint.md](./contracts/enrollment-endpoint.md).
2. **Name protection**: secrets are computed only after the final check finds the node absent, or a disconnected
   member of this pool (or of an allowed move source). `Computer.isOnline()` and `isConnecting()` both count as
   connected.
3. **Admin-only fields**: `PoolSettings.applyTo(pool, isAdmin)` compares submitted admin-only fields with stored values.
   If a non-admin submitted a difference, it throws `Failure` (400) before anything is saved. The CLI has no command
   that changes these fields.
4. **Retention vs re-enrollment**: both take the global name lock in `EnrollmentGate`. Retention skips a name whose lock
   is held by an enrollment, so two nodes with the same name can never exist.
5. **Secrets hygiene**: `EnrollmentToken`, `ActivityEntry` and the exported beans have no field that can hold a token
   value. `toString()` methods are redacted. Token values are written only to the `tokenCreated.jelly` response, the
   CLI stdout and Bootstrap for maintainers.
6. **Pool deletion**: tokens are revoked, then the pool is unregistered so enrollment answers 401. After that, member
   nodes are removed and the directory is moved to `agent-pools/.deleted/`.

## Complexity Tracking

No constitution violations to justify. This section is intentionally empty.
