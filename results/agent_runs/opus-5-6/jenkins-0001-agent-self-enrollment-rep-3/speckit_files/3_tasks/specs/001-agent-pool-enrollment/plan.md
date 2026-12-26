# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pool-enrollment` | **Date**: 2026-12-26 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/001-agent-pool-enrollment/spec.md`

## Summary

Administrators create agent pools, maintainers run them, and machines join by presenting a short-lived token to `POST /agent-pools/<pool>/enroll`.

The feature is built in Jenkins core as a new package, `jenkins.agents.pools`. An enrolled machine becomes a `PoolAgent`, a new kind of `Slave` that connects through the existing inbound WebSocket path. Four design choices carry most of the risk:

1. **Secrets belong to one enrollment, not to a name.** This needs small changes in core connection code (R4).
2. **Limits use reserve → hook → commit.** Places and token uses are reserved first, so limits are strict and no lock is held during a hook call (R5).
3. **Requests are handled asynchronously**, so slow hooks do not use up request threads (R6).
4. **The hook client connects only to addresses it has checked.** The JDK clients cannot do this, so a small dedicated client is needed (R14).

Decisions and alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Java 21 baseline (built and tested on 21 and 25); JavaScript through webpack; Jelly views

**Primary Dependencies**: Existing core dependencies only: Stapler, Jelly, Remoting, XStream, Spring Security, `groovy-all` (JSON parsing), `json-lib` (JSON output). None added.

**Storage**: XML and JSON-lines files under `$JENKINS_HOME/agent-pools/`; agents in the usual `nodes/<name>/config.xml`

**Testing**: JUnit 5 and Mockito in `core/src/test`; `JenkinsRule` and inbound agent tests in `test/`; Vitest in `src/test/js`

**Target Platform**: Jenkins controller on Linux or Windows; agents on Linux, Kubernetes and Windows

**Project Type**: Existing multi-module Maven web application

**Performance Goals**: 300 simultaneous enrollments in one pool within 60 s; 95% under 0.5 s without a hook

**Constraints**: Limits never exceeded; hook exchange ≤ 10 s; body ≤ 64 KB; no new dependency; no change to the remoting protocol or to the secrets of other nodes

**Scale/Scope**: Hundreds of agents per pool, a few thousand per controller; 6 pool tabs, 2 machine endpoints, 4 CLI commands

No item needs clarification.

## Constitution Check

*GATE: checked before Phase 0 and again after Phase 1.*

`.specify/memory/constitution.md` is the unfilled template, so it sets no gates. The repository's own conventions are used instead:

| Convention | Before research | After design |
|---|---|---|
| No new runtime dependencies without need | Pass | Pass: none |
| Compatibility for existing nodes, secrets and plugins | Pass | Pass: other nodes keep their secrets; the only extension of an existing class is a protected no-op hook in `SlaveComputer` |
| Private API marked `@Restricted`; new API `@since TODO` | Pass | Pass |
| State changes need POST and a crumb | Pass | Pass: only the two machine endpoints are excluded, by exact path |
| No inline JavaScript; text localized in `Messages.properties` | Pass | Pass |
| Automated tests for new behavior; Spotless, Checkstyle, SpotBugs and ESLint clean | Pass | Pass: planned below |

**Result**: no violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pool-enrollment/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── enrollment-api.md
│   ├── admission-hook.md
│   └── management.md
└── tasks.md              # created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPoolSet.java             # /agent-pools root action, routing, creation, loading
├── AgentPoolsLink.java           # Manage Jenkins link
├── AgentPool.java                # pool settings, pages, actions, remote API
├── PoolAccess.java               # the only access checks
├── PoolMaintainer.java
├── PermittedLabels.java          # label validation, patterns, effective labels
├── AgentNames.java               # normalization, reserved names, conflicts
├── EnrollmentToken.java
├── EnrollmentTokenStore.java     # hashes, index, rotation, revocation
├── EnrollmentEndpoint.java       # enroll and check-connection, async handling
├── EnrollmentCrumbExclusion.java
├── EnrollmentRequest.java        # bounded parsing and type checks
├── EnrollmentException.java      # status, code, message
├── EnrollmentLedger.java         # lock and reservations
├── EnrollmentService.java        # reserve → hook → commit, removal, relabelling
├── FailedAttemptLimiter.java
├── PoolAgent.java
├── PoolComputer.java
├── PoolMembership.java
├── PoolActivityLog.java
├── ActivityEntry.java
├── AgentPoolMaintenance.java     # retention, rotation, sampling, purge
├── PoolNodeListener.java         # records removals made outside the pool pages
├── PoolUtilization.java
├── PoolMetrics.java              # MXBeans
├── BootstrapSnippets.java
├── AgentPoolsFeature.java        # system property and ExtensionFilter
└── hook/
    ├── AdmissionHook.java        # request, answer, outcome
    ├── HookHttpClient.java
    ├── HookAddressPolicy.java
    └── ApprovedHookHosts.java    # GlobalConfiguration

core/src/main/java/hudson/cli/
├── ListAgentPoolsCommand.java
├── CreateEnrollmentTokenCommand.java
├── RevokeEnrollmentTokenCommand.java
└── RemovePoolAgentCommand.java

core/src/main/resources/
├── jenkins/agents/pools/         # Messages.properties, views per class, help, snippet templates
├── hudson/cli/Messages.properties                 # changed: command descriptions
└── hudson/model/ComputerSet/index.jelly           # changed: Agent Pools link

# Existing Java files changed
core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java         # secret for pool agents
core/src/main/java/jenkins/slaves/DefaultJnlpSlaveReceiver.java  # record matched enrollment on the channel
core/src/main/java/hudson/slaves/SlaveComputer.java              # getJnlpMac; hook inside channelLock
core/src/main/java/jenkins/model/Nodes.java                      # admission check for PoolAgent
core/src/main/java/jenkins/model/Jenkins.java                    # load pools before nodes

src/main/js/pages/agent-pools/index.js    # new; entry added in webpack.config.js
docs/agent-pools.adoc                     # administrator, API, hook and Swarm migration guide

core/src/test/java/jenkins/agents/pools/  # unit tests
test/src/test/java/jenkins/agents/pools/  # JenkinsRule, security and load tests
src/test/js/agent-pools.test.js
```

**Structure Decision**: One package in the existing `core` module, next to the similar `jenkins.agents` code. CLI commands go in `hudson.cli` with the existing ones. Functional tests go in the separate `test` module, as the repository requires.

## Design Overview

### Enrollment

```text
request thread    size, token, body ──► startAsync
commit executor   RESERVE  [ledger lock]  name, place, token use
hook executor     HOOK     [no lock]      ≤ 10 s, skipped if none is set
commit executor   COMMIT   [ledger lock]  re-check → save use → save node → release
                  respond, write Activity, count metrics
```

### Rules every task must keep

- **Lock order**: ledger → Queue. Code that may run under the Queue lock never takes the ledger lock. Nothing calls `Nodes` while holding `channelLock`. No lock is held during network calls.
- **Online** means a channel is attached. Do not use `isOffline()` for enrollment or retention.
- **Access** is decided only in `PoolAccess`; UI, API and CLI call the same service methods.
- **Untrusted text** is escaped by the view, encoded as JSON in Activity, and has control characters removed before logging. Tokens, secrets and raw bodies are never logged at any level.
- **Unknown pool and bad token** follow the same path and give the same response.
- **Blocked addresses** have no production override. Tests inject the resolver and address policy through a constructor.

### Requirement coverage

| Requirements | Main components |
|---|---|
| FR-001 to FR-007 pools | `AgentPoolSet`, `AgentPool`, `PoolAgent.canTake`, `PoolUtilization` |
| FR-008 to FR-017 tokens | `EnrollmentToken`, `EnrollmentTokenStore`, `AgentPoolMaintenance` |
| FR-018 to FR-028 enrollment | `EnrollmentEndpoint`, `EnrollmentLedger`, `EnrollmentService`, `AgentNames`, core connection changes |
| FR-029 to FR-037 labels, limits, refusals | `PermittedLabels`, `EnrollmentRequest`, `EnrollmentException`, `FailedAttemptLimiter` |
| FR-038 to FR-040 bootstrap | `BootstrapSnippets`, `check-connection` |
| FR-041 to FR-048 hook | `hook/*` |
| FR-049 to FR-052 agents | `PoolAgent`, `PoolComputer`, `Nodes`, `AgentPoolMaintenance` |
| FR-053 to FR-057 access, API, CLI | `PoolAccess`, `AgentPool`, CLI commands |
| FR-058 to FR-062 activity, metrics, rollout | `PoolActivityLog`, `PoolMetrics`, `AgentPoolsFeature`, `docs/agent-pools.adoc` |

### Suggested order

1. **Prove the risky parts**: async handling through the full filter chain; enrollment-bound secrets and the `SlaveComputer` hook, with existing inbound agent tests still passing.
2. **P1 stories together** (US1, US2, US3): pools, tokens, enrollment, names, labels, access. The spec does not allow enrollment to ship without US2.
3. **P2 stories**: bootstrap, returns and moves, hook, load. Names, returns and moves share one decision table, so implement the whole table in step 2 and add the move setting and its tests here.
4. **P3 stories**, then CLI, monitoring, documentation and the feature switch.

### Test focus

- **Unit**: name and label rules, request parsing (depth, types, sizes), address policy (each range and embedded IPv4), hook client (redirects, chunking, deadline, secret scope), token states, ledger invariants with many threads, snippet escaping.
- **Functional**: every acceptance scenario; each action by administrator, own maintainer, other maintainer, reader and anonymous through UI, API and CLI; copy, XML create and XML update of a pool agent; reload from disk and restart; failure injected before and after each save.
- **Race**: an old connection attaching during re-enrollment; revocation and pool deletion during a hook call.
- **Leak check**: capture all logs, Activity and API output in a full run and search for every token and secret issued.

## Risks

| Risk | Response |
|---|---|
| Async requests are new to core, and plugin filters may not support them | Prove first; bounded synchronous fallback (R6) |
| A hand-written HTTP client | Minimal scope, strict limits, tests with malformed answers (R14) |
| `NodeListener` code in plugins runs inside the commit | Timed in the load test; only local work of our own happens there |
| Plugins calling `SLAVE_SECRET.mac(name)` directly compute the wrong secret for pool agents | Connection is refused, never wrongly accepted; note in the changelog |
| Older Jenkins versions cannot load `PoolAgent` after a downgrade | Document; pool agents can enroll again |
| A cloud plugin that accepts every label blocks all enrollment | Refusal reason in Activity; documented (R11) |
| Two Remoting behaviours were assumed, not read (its source is not in this repository): the TCP handler exposes the presented secret as a connection property, and `agent.jar -noReconnect` exits when the connection ends | Check both in step 1. Without the property, pool agents accept WebSocket only |
| Nothing has been compiled or run yet | The planning host has no JDK or Maven; implementation needs both |

## For Reviewers to Confirm

These interpret or extend the spec:

1. An extra endpoint, `check-connection`, lets snippets test saved details (R8).
2. The remote root setting is stored as two values, one for Windows and one for other systems.
3. Behind an HTTP proxy, any hook given as a host name needs administrator approval (R14).
4. A TLS failure counts as "unreachable", so it follows the maintainer's setting (R14).
5. A lowered executor maximum applies at an agent's next enrollment (R12).
6. *Keep* is cleared when an agent moves to another pool.
7. Monitoring is through JMX (R18).

The spec's own [differences from the PRD](spec.md#decisions-that-differ-from-the-prd) also still need the product owner's confirmation.

## Complexity Tracking

No violations to justify.
