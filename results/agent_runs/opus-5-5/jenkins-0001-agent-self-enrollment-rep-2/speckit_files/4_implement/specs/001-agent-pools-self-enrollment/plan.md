# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-self-enrollment` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-self-enrollment/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add **Agent Pools** to Jenkins core. Pools are instance-level groups of build agents that administrators create and then hand to non-administrator *maintainers*. Machines join a pool by themselves: they `POST` a description of themselves with a short-lived **enrollment token** to an unauthenticated, CSRF-exempt enrollment endpoint, get back a node name, the inbound-agent secret and the WebSocket connection details, and then connect as an ordinary inbound agent.

Technical approach (details in [research.md](./research.md)):

- **Node model.** A new non-instantiable `PoolAgent extends Slave` node type, using `JNLPLauncher` (WebSocket), `Mode.EXCLUSIVE` and a pool retention strategy. A per-pool **member registry** is the authoritative source of membership, so forged nodes and manually created nodes can never be claimed.
- **Enrollment.** Enrollment runs in three phases: reserve, admit and commit. The reserve and commit phases are short and run under one global lock, which keeps the ceiling, token-use limits and node names exact under concurrency. The admission hook runs in the admit phase, outside the lock, on a bounded executor.
- **Tokens.** Tokens are 256-bit random values. Only a SHA-256 hash is stored, as `ApiTokenStore` does, and every lookup does a constant-time comparison against all of the pool's tokens. The rotating default token is additionally stored encrypted with `Secret`, so it can be shown again.
- **UI.** The UI uses Jelly pages under `/manage/agent-pools/`, modelled on `CloudSet`, with tabs, copy buttons and the standard Stapler `api/json` endpoint. Four CLI commands are added, and the whole feature can be switched off with `jenkins.agentpools.enabled` through an `ExtensionFilter`.

## Technical Context

**Language/Version**: Java 21 (CI also builds on 25); Jelly/Groovy views; no new JavaScript bundle (small CSP-compliant adjunct JS only)

**Primary Dependencies**: Jenkins core APIs only. These include Stapler (`UnprotectedRootAction`, `@POST`, `@Exported`), XStream with `XmlFile` and `AtomicFileWriter`, `hudson.slaves.JNLPLauncher`/`Slave`/`RetentionStrategy`, `JnlpAgentReceiver.SLAVE_SECRET`, `hudson.util.Secret`, `ProxyConfiguration.newHttpClientBuilder()` (`java.net.http`), `GlobalConfiguration`, `AsyncPeriodicWork`, `CLICommand` (args4j), `ExtensionFilter`, `net.sf.json`. **No new library or plugin dependencies.**

**Storage**: Files under `$JENKINS_HOME`. Global settings go in `jenkins.agentpools.AgentPoolsConfiguration.xml`; each pool has `agent-pools/<pool>/{config.xml,tokens.xml,members.xml,activity.log}`; the ledger of issued names is `agent-pools/issued-names.xml`; pool agents are stored as ordinary `nodes/<name>/config.xml` (research R-17).

**Testing**: JUnit 5. Unit tests go in `core/src/test/java/jenkins/agentpools`. Integration tests go in `test/src/test/java/jenkins/agentpools` and use `jenkins-test-harness` (`@WithJenkins`, `InboundAgentExtension`, `JenkinsSessionExtension`, `CLICommandInvoker`, `MockAuthorizationStrategy`), with the JDK `HttpServer` acting as a fake hook. The usual repository gates apply: Spotless and SpotBugs.

**Target Platform**: The Jenkins controller (a servlet container: Jetty/winstone) on Linux, Windows or macOS. Enrolling machines are any OS with Java 21 and `curl` or PowerShell.

**Project Type**: An addition to an existing web application and CLI, inside the Maven multi-module repository (`core`, `war`, `test`, `cli`, `websocket`).

**Performance Goals**: 300 concurrent enrollments finish in ≤ 60 s on 8 vCPU; enrollment without a hook is ≤ 500 ms at p95 (SC-002); a machine is building within 60 s (SC-001).

**Constraints**: The ceiling and token-use limits are never exceeded (SC-003). Only the reserve and commit steps are mutually exclusive (FR-025). Hook calls are bounded to 10 s in total with at most 3 redirects, and each hop is checked against the allow list. Request bodies are ≤ 64 KB with ≤ 50 labels and ≤ 50 facts. Agents must not need a Jenkins user account. There are no changes to the agent protocol or to the agent→controller access rules. The feature must be possible to disable completely.

**Scale/Scope**: Tens of pools, up to about 10,000 agents per controller, 5,000 Activity entries per pool. The change spans about 35 new main classes, about 25 Jelly views or property files, 4 CLI commands and about 15 test classes.

No `NEEDS CLARIFICATION` items remain; all are resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the **unfilled template**: it has placeholder principles and no ratified rules. There are therefore no constitution gates to evaluate. *Decision* (nobody available to ratify a constitution): in place of the constitution, the gates are the repository's own documented conventions (`CONTRIBUTING.md`, existing core patterns) and the security requirements in the spec. Filling in the constitution is left to `/speckit-constitution`.

| Gate (de facto) | Pre-research | Post-design | Evidence |
|---|---|---|---|
| Uses existing languages, frameworks and module layout; no new dependencies | PASS | PASS | Technical Context; R-01, R-18 |
| Follows core extension idioms (`@Extension`, `ManagementLink`, `RootAction`, `CLICommand`, `GlobalConfiguration`, `XmlFile`) | PASS | PASS | R-03, R-06, R-07, R-17 |
| Security: permission checks are the same across UI, CLI and HTTP; CSRF stays on for everything except enrollment; secrets are hashed or encrypted; no SSRF beyond the admin allow list; machine-supplied data is escaped | PASS | PASS | R-06, R-08, R-09, R-11, R-23; [contracts/web-ui-and-rest.md](./contracts/web-ui-and-rest.md) |
| Backward compatibility: existing nodes, permissions and protocol are unchanged; the feature can be disabled; persisted data uses XStream | PASS | PASS | R-03, R-19 |
| Tests: unit tests plus `JenkinsRule` integration tests for every user story and success criterion; Spotless and SpotBugs clean | PASS | PASS | R-21; [quickstart.md](./quickstart.md) |
| Plan is complete: no `NEEDS CLARIFICATION` left | PASS | PASS | research.md |

No violations, so the Complexity Tracking table below is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-self-enrollment/
├── plan.md              # This file
├── research.md          # Phase 0: decisions R-01 … R-23
├── data-model.md        # Phase 1: entities, fields, state machines
├── quickstart.md        # Phase 1: validation guide
├── contracts/
│   ├── enrollment-api.md     # POST /agent-pools-enroll/{pool}
│   ├── admission-hook.md     # outbound hook call
│   ├── cli.md                # 4 CLI commands
│   └── web-ui-and-rest.md    # pages, POST actions, api/json visibility
├── checklists/requirements.md
└── tasks.md             # Phase 2 (/speckit-tasks — not created here)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agentpools/
├── AgentPools.java                    # ENABLED flag, static helpers
├── AgentPoolsExtensionFilter.java     # hides all extensions when disabled (R-19)
├── AgentPoolsConfiguration.java       # GlobalConfiguration: reserved labels, hook allow list
├── AgentPoolSet.java                  # /manage/agent-pools root: list, create, load/save (R-07, R-17)
├── AgentPoolsLink.java                # ManagementLink
├── AgentPoolsSidePanelAction.java     # dashboard side-panel RootAction
├── AgentPool.java                     # pool model, ACL / maintainer checks, tab do* actions
├── MaintainerEntry.java
├── AdmissionHook.java                 # settings (url, Secret, onUnreachable, savedByAdministrator)
├── AdmissionHookClient.java           # java.net.http client, manual redirects, deadline (R-11)
├── HookDestinationMatcher.java        # allow-list matching
├── EnrollmentToken.java
├── TokenStore.java                    # tokens.xml, hashing, constant-time lookup, rotation
├── MemberRegistry.java                # members.xml (authoritative membership, R-04)
├── IssuedNamesLedger.java             # issued-names.xml (R-05)
├── AgentPoolIssuedNameMonitor.java    # AdministrativeMonitor + NodeListener
├── PoolAgent.java                     # Slave subclass + non-instantiable descriptor
├── PoolMembership.java
├── AgentPoolRetentionStrategy.java    # offline > retention ⇒ remove (R-12)
├── AgentPoolComputerListener.java     # offlineSince tracking, Activity
├── AgentPoolRunListener.java          # first-build metric
├── AgentPoolEnrollmentAction.java     # UnprotectedRootAction + CrumbExclusion (R-06)
├── EnrollmentService.java             # reserve / admit / commit (R-10)
├── EnrollmentRequest.java             # parsing & validation (FR-033)
├── EnrollmentException.java           # HTTP status + error code
├── NameResolver.java                  # R-15
├── LabelComposer.java                 # R-14
├── EnrollmentThrottle.java            # R-16
├── ActivityLog.java / ActivityEntry.java
├── UtilizationSeries.java / PoolUtilizationSampler.java
├── DefaultTokenRotation.java          # AsyncPeriodicWork (R-13)
├── AgentPoolMetrics.java              # R-18
├── BootstrapSnippets.java             # model for the Bootstrap tab
└── cli/
    ├── ListAgentPoolsCommand.java
    ├── CreateEnrollmentTokenCommand.java
    ├── RevokeEnrollmentTokenCommand.java
    └── RemovePoolAgentCommand.java

core/src/main/resources/jenkins/agentpools/
├── Messages.properties                         # all user-visible strings (i18n)
├── AgentPoolSet/{index,new,sidepanel}.jelly (+ .properties)
├── AgentPool/{index,agents,tokens,tokenCreated,bootstrap,activity,configure,tabs}.jelly (+ .properties, help-*.html)
├── AgentPool/snippets/{cloud-init,k8s-daemonset,systemd,windows}.jelly
├── AgentPoolsConfiguration/config.jelly (+ help-*.html)
├── AgentPoolIssuedNameMonitor/message.jelly
├── PoolAgent/{configure-entries,sidepanel-extra}.jelly   # read-only pool info on the node page
└── *.js                                        # adjuncts: test-hook, confirm dialogs (no inline JS)

core/src/main/resources/hudson/model/ComputerSet/index.jelly       # + "Agent Pools" app-bar button (FR-001)
war/src/main/resources/images/symbols/agent-pools.svg               # icon (optional; else reuse existing symbol-computer)

core/src/test/java/jenkins/agentpools/          # unit tests (R-21)
├── NameResolverTest.java, LabelComposerTest.java, TokenStoreTest.java,
├── EnrollmentRequestTest.java, EnrollmentThrottleTest.java,
├── HookDestinationMatcherTest.java, ActivityLogTest.java

test/src/test/java/jenkins/agentpools/          # integration tests
├── EnrollAndBuildTest.java           # US-1, SC-001
├── AgentPoolAdminTest.java           # US-2, FR-005, FR-006
├── EnrollmentTokenTest.java          # US-3, FR-012–FR-017
├── BootstrapTabTest.java             # US-4
├── ReturningAgentTest.java           # US-5, SC-006, pool moves
├── AdmissionHookTest.java            # US-6
├── AgentPoolApiTest.java             # US-7, FR-043
├── RetentionTest.java                # US-8
├── AgentPoolPermissionsTest.java     # SC-004 (UI/CLI/HTTP matrix)
├── AgentPoolSecurityTest.java        # SC-005
├── AgentPoolConcurrencyTest.java     # SC-002, SC-003
├── AgentPoolPersistenceTest.java     # restart (JenkinsSessionExtension)
├── AgentPoolsDisabledTest.java       # FR-046
└── cli/*CommandTest.java             # FR-042
```

**Structure Decision**: Everything is a single feature package in the existing `core` module (`jenkins.agentpools`), with views next to it under `core/src/main/resources`, unit tests in `core/src/test` and integration tests in the existing `test` module. This mirrors how `jenkins.agents.CloudSet` (the *Clouds* page) and `jenkins.security.apitoken` are organised. No new Maven module is needed, and the `war` frontend build is untouched apart from an optional icon.

## Key Design Decisions (made without clarification)

These were decided independently because nobody was available to answer questions. They are recorded here and in research.md.

1. **Membership is authoritative in the pool registry** and not only on the node (R-04). This blocks takeover of a `PoolAgent` forged through `create-node` XML.
2. **Issued-names ledger plus an administrator warning** (R-05). The inbound secret is `HMAC(name)` and cannot change without a protocol change, so a machine could pre-claim a name that an administrator creates manually later. We detect and warn about this; we do not prevent it. *This is a residual risk* and is listed below.
3. **Enrollment endpoint is `/agent-pools-enroll/{pool}`** (an `UnprotectedRootAction`), kept separate from the protected UI at `/manage/agent-pools/` (R-06). An unknown pool returns 401, not 404, so pool names cannot be enumerated anonymously.
4. **No new global `Permission`**: maintainers are checked per pool, by user ID or group authority (R-08).
5. **The hook shared secret is sent as an HMAC-SHA256 signature** of the body (`X-Jenkins-Enrollment-Signature`), never in clear text ([contracts/admission-hook.md](./contracts/admission-hook.md)).
6. **A hook URL saved by an administrator** trusts its configured origin even when it is not on the allow list. Redirect hops are still checked against the list on every call (FR-035).
7. **When a default token rotates, the previous one loses its encrypted value**: it keeps working until it expires but can no longer be displayed (FR-014/FR-016).
8. **Metrics are in-memory, core-native counters** exposed through `api/json`, without a metrics library (R-18).
9. **The default CLI token is single-use** (`--uses 1`, `--ttl 24h`), the safest default consistent with FR-012.
10. **Order of checks**: throttle → body validation → token → reservation → hook → commit, so that malformed requests do not count toward throttling and never consume token uses ([contracts/enrollment-api.md](./contracts/enrollment-api.md#processing-order-normative)).

## Residual Risks

| Risk | Mitigation |
|---|---|
| A pre-claimed name's secret is reused by a manually created node later (R-05) | Issued-names ledger, administrative monitor, warning when such a node is created |
| DNS rebinding against hook destinations on the allow list (R-11) | The allow list is administrator-owned and documented in help text; redirects are checked per hop |
| Source address behind a reverse proxy reduces per-source throttling to per-proxy | Documented; the administrator enables forwarded headers in the Jetty/winstone options |
| The global commit lock limits enrollment throughput (~ms per commit) | Measured by `AgentPoolConcurrencyTest` against SC-002; per-pool striping is possible later without changing the contract |

## Phase Outputs

- **Phase 0**: [research.md](./research.md). 23 decisions; every unknown is resolved.
- **Phase 1**: [data-model.md](./data-model.md), [contracts/enrollment-api.md](./contracts/enrollment-api.md), [contracts/admission-hook.md](./contracts/admission-hook.md), [contracts/cli.md](./contracts/cli.md), [contracts/web-ui-and-rest.md](./contracts/web-ui-and-rest.md), [quickstart.md](./quickstart.md).
- **Agent context update**: not applicable. This Spec Kit installation has no `update-agent-context` script, and the repository has no `CLAUDE.md` or `AGENTS.md` to update.
- **Phase 2** (`/speckit-tasks`): not started here.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| — | — | — |
