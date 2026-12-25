# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-enrollment` (directory name; no git branch was created by this step) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-enrollment/spec.md`

**Note**: This plan was filled in by the `/speckit-plan` command. Phase 0 is [research.md](research.md); Phase 1 is [data-model.md](data-model.md), [contracts/](contracts/) and [quickstart.md](quickstart.md).

## Summary

Add agent pools to Jenkins core. A pool is a named group of build agents with labels, executor defaults, an agent ceiling, a retention time, an optional admission hook, and a set of maintainers. Maintainers create enrollment tokens. A machine presents a token once at boot to an unauthenticated enrollment endpoint, and Jenkins creates or returns a standard inbound agent (a `DumbSlave` with a `PoolAgentProperty`) and returns the name, connection secret and WebSocket flag. The agent then connects through the existing `/wsagents` transport.

Technical approach (from research.md):
- Pool state is XML under `$JENKINS_HOME/agent-pools/<pool>/`; tokens are stored as SHA-256 digests (R1, R5).
- Enrollment runs in three stages. Token and request checks run first. The admission hook is called outside a per-pool lock. The state change (use count, ceiling, node create or update) is re-validated and committed inside the lock (R6).
- The connection secret is derived from the agent name by existing code, so it is returned only after the non-pool-node check passes (R3).
- Two root actions separate the authenticated UI and data interface from the unauthenticated enrollment POST (R9).
- Permissions reuse Jenkins' `READ`, `ADMINISTER`, and the existing agent permissions (R8).

## Technical Context

**Language/Version**: Java, at the release level set by the Jenkins parent POM used by `core/pom.xml` (the exact level is confirmed during implementation with the build). Jelly views and help HTML under `core/src/main/resources`.

**Primary Dependencies**: Jenkins core only, with no new third-party dependency. Reused: `hudson.model.DumbSlave` and `JNLPLauncher`, `jenkins.slaves.JnlpAgentReceiver` (secret derivation), `jenkins.agents.WebSocketAgents` (transport), `hudson.ProxyConfiguration` (outbound proxy), `hudson.util.Secret` (shared secret storage), `hudson.model.Api` (data interface), `hudson.model.PeriodicWork` (retention and rotation), `hudson.slaves.ComputerListener` (offline tracking), `hudson.cli.CLICommand` (commands), `jenkins.util.SystemProperties` (feature switch), `Jenkins.addNode`/`updateNode`/`removeNode` (node lifecycle).

**Storage**: XML files under `$JENKINS_HOME/agent-pools/<pool>/` (`config.xml` for pool and token records; `activity.xml` for the capped activity log). Pool agents are ordinary nodes in the existing node list.

**Testing**: JUnit 5. Unit tests in `core/src/test/java`. Integration tests with `JenkinsRule` in `test/src/test/java`. Formatting with `mvn spotless:apply`. Concurrency tests run many enrollments in parallel against one pool.

**Target Platform**: Jenkins controller on Linux, Windows or macOS. Agents on Linux, Windows or macOS, connecting over inbound WebSocket. Behind reverse proxies and TLS-terminating ingress (FR-055).

**Project Type**: Jenkins core feature: unauthenticated HTTP endpoint, authenticated web UI and data interface, command line commands, and a periodic background task.

**Performance Goals**: Enrollment without a hook completes in under 500 ms at p95 (SC-004). 300 machines enrolling at once into one pool all complete within 60 seconds (SC-003). Retention removal happens within one minute of the retention time.

**Constraints**:
- Enrollment must not require a user account, session or crumb (FR-017).
- The shared-secret header must never go to a host other than the configured hook host (FR-035).
- Token values and connection secrets must never appear in activity entries, responses or logs (FR-046, SC-008).
- The connection secret of a non-pool node must never be returned or computed for a request (FR-024, SC-008).
- Hook calls time out at 10 seconds (FR-035) and must not block other enrollments (FR-031).
- Activity log capped at 5,000 entries per pool (FR-045).
- Configuration changes take effect without restart (FR-041).
- The feature is on by default and can be disabled with `jenkins.agentpools.enabled=false` (FR-053, FR-054).

**Scale/Scope**: Organisations running 20 or more agents (A-21), with pools up to a configurable ceiling (typically up to a few hundred agents). Up to 300 concurrent enrollments per pool in the stress scenario. Token index sized for thousands of tokens per instance.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance sections contain placeholders (`[PRINCIPLE_1_NAME]` and similar) and no ratified version. No constitutional principle can therefore be checked. In its place, this plan applies the repository's own requirements from CONTRIBUTING.md and the project's existing practice, and records the result here.

| Gate (repository practice) | Status | Notes |
|---|---|---|
| Changes follow existing core packages and naming (`jenkins.agents`, `jenkins.slaves`) | PASS | New package `jenkins.agentpools` (R20). |
| Formatting with spotless | PASS | Part of the implementation checklist (quickstart Tests). |
| Tests for new behaviour (unit and `JenkinsRule`) | PASS | Test locations in Project Structure. |
| No new third-party dependency without review | PASS | Research R1–R20 uses existing core APIs only. |
| Internal classes marked `@Restricted(NoExternalUse.class)` where not an API | PASS | Applies to all `jenkins.agentpools` classes except the documented endpoints and CLI commands. |
| Security-relevant changes reviewed against the spec's security requirements | PASS, with a flagged risk | The secret derivation weakness (R3) is mitigated by the non-pool check. Hardening is out of scope and tracked as open question 3. |
| Breaking changes to existing behaviour | PASS | None: new root actions, a new node property and new CLI commands only. Existing nodes are untouched. |

**Result**: No gate fails. No gate is blocked by the unfilled constitution, which is reported to the user.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-enrollment/
├── spec.md                          # Feature specification (input)
├── plan.md                          # This file (/speckit-plan output)
├── research.md                      # Phase 0 output (R1–R20)
├── data-model.md                    # Phase 1 output
├── quickstart.md                    # Phase 1 output
├── contracts/
│   ├── enrollment-endpoint.md       # POST /agent-enroll/{pool}
│   ├── admission-hook.md            # Outbound hook contract and test hook
│   └── cli-and-data-interface.md    # CLI commands, JSON/XML data, bootstrap snippets
├── checklists/
│   └── requirements.md              # Existing
└── tasks.md                         # Phase 2 output (/speckit-tasks; not created by this step)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agentpools/
├── AgentPoolsFeature.java           # jenkins.agentpools.enabled switch (R15)
├── AgentPools.java                  # RootAction at /agent-pools: list, create, delete, data
├── AgentPool.java                   # Saveable model; Api; pool pages; lock; settings
├── AgentPoolEnrollment.java         # UnprotectedRootAction at /agent-enroll: POST enrollment
├── EnrollmentToken.java             # Token record; digest; expiry; use count
├── EnrollmentService.java           # Enrollment algorithm (R6, R17, R18)
├── EnrollmentException.java         # Error codes: unauthorized, forbidden, conflict, ...
├── EnrollmentRequest.java           # Request body parsing and validation (R13, R19)
├── EnrollmentResult.java            # Success response model
├── AdmissionHookClient.java         # HTTP call, timeout, redirects, proxy, secret rules (R7)
├── AdmissionDecision.java           # Hook answer model
├── PoolAgentProperty.java           # NodeProperty marking pool agents (R2)
├── PoolActivityLog.java             # Capped activity log; redaction check (R14)
├── PoolAccess.java                  # Permission helpers: read, administer, maintainer (R8)
├── PoolNames.java                   # Name normalisation and label validation (R13)
├── BootstrapSnippets.java           # cloud-init, DaemonSet, systemd, Windows snippets
├── AgentPoolMetrics.java            # In-process counters and timers (R11)
├── AgentPoolRetentionWork.java      # PeriodicWork: retention removal (R10)
├── AgentPoolRotationWork.java       # PeriodicWork: default token rotation (R16)
├── AgentPoolOfflineListener.java    # ComputerListener: offlineSince tracking (R10)
├── AgentPoolCrumbExclusion.java     # CrumbExclusion for POST /agent-enroll/* (R9)
└── cli/
    ├── ListAgentPoolsCommand.java
    ├── CreateAgentPoolTokenCommand.java
    ├── RevokeAgentPoolTokenCommand.java
    └── RemoveAgentPoolAgentCommand.java

core/src/main/resources/jenkins/agentpools/
├── AgentPools/index.jelly                       # Pool list (all users with READ)
├── AgentPools/newPool.jelly                     # Create pool (admin)
├── AgentPool/index.jelly                        # Tab shell: Overview, Agents, Tokens, Bootstrap, Activity, Settings
├── AgentPool/overview.jelly
├── AgentPool/agents.jelly
├── AgentPool/tokens.jelly                       # Maintainer/admin only
├── AgentPool/bootstrap.jelly                    # Maintainer/admin only; Copy buttons
├── AgentPool/activity.jelly
├── AgentPool/settings.jelly                     # Hook fields, Test hook, unreachable setting
├── help-*.html                                  # Help for pool fields and hook settings
└── Messages.properties                          # Localised strings (Messages.java generated accessors)

core/src/test/java/jenkins/agentpools/
├── PoolNamesTest.java                           # Name normalisation and collisions (R13)
├── EnrollmentTokenTest.java                     # Digest, prefix, expiry, use counting
├── AdmissionHookClientTest.java                 # Redirect and header rules, timeout mapping (R7)
└── PoolActivityLogTest.java                     # Cap at 5,000, redaction check

test/src/test/java/jenkins/agentpools/
├── AgentPoolEnrollmentTest.java                 # US1, US3: enroll, labels, executors, refusals
├── AgentPoolReturningMachineTest.java           # US4: returning, moves, name collisions, online conflict
├── AgentPoolConcurrencyTest.java                # SC-003, SC-007: 300 parallel enrollments, ceiling, uses
├── AgentPoolPermissionsTest.java                # US2, US7, FR-048–FR-052
├── AgentPoolHookTest.java                       # US5: allow/deny/unreachable, Test hook, no secret echo
├── AgentPoolCliTest.java                        # US8: token create, revoke by prefix, refusal paths
├── AgentPoolRetentionTest.java                  # FR-040, keep flag, pool delete (FR-006)
├── AgentPoolFeatureSwitchTest.java              # FR-054
└── AgentPoolDataInterfaceTest.java              # FR-043, FR-046: depth 1, no secrets
```

**Structure Decision**: Single core package `jenkins.agentpools` with a `cli` subpackage, following `jenkins.agents` and `jenkins.slaves`. Unit tests sit next to core, and integration tests sit in the `test` module that already holds `WebSocketAgentsTest`. No new module, because the feature is part of core and the spec requires it to ship in core (FR-053). The two root actions are the only classes that expose URLs, and each has a single responsibility.

## Design notes

### Enrollment flow

1. `AgentPoolEnrollment` checks the feature switch, reads the bearer token and the body (size-limited), and resolves the pool.
2. `EnrollmentService` computes the token digest and looks it up. Unknown, revoked, expired, or wrong-pool tokens return `unauthorized`.
3. The request is validated with `PoolNames` and `EnrollmentRequest`. Invalid labels or executors return `invalid_request`, and nothing is applied (FR-028).
4. If the pool has a hook, `AdmissionHookClient` calls it outside the lock. Its answer becomes an `AdmissionDecision`. A deny returns `forbidden`. An unreachable hook returns `service_unavailable` or is allowed, per the pool's setting.
5. Under the pool lock the service re-reads the token and checks: not revoked, not expired, use count remaining (unless the machine already holds this token), ceiling (unless returning), and the resolved name.
   - Name owned by a node without `PoolAgentProperty` for this pool: `conflict`, nothing returned.
   - Name owned by a connected agent that is not the same machine: `conflict` (R18).
   - Otherwise create the node, update the returning node, or move it from another pool. Write the activity entries.
6. Outside the lock: compute the connection secret only for the final name, return the result, and record metrics.

### Retention and rotation

`AgentPoolRetentionWork` runs every minute. It removes agents offline longer than the pool's retention time unless `keep` is set. `AgentPoolRotationWork` runs every hour and creates a new default token when the current one has one day or less left (FR-010).

### Concurrency and lock ordering

- Each `AgentPool` has one lock. It is held only for in-memory checks and for node writes. Hook calls and HTTP I/O run without it.
- The pool lock is always acquired before any Jenkins-level lock (`Jenkins.addNode` and similar). Code never holds a Jenkins lock while waiting for a pool lock.
- Pool deletion sets a `deleting` flag under the pool lock, then performs the deletion sequence from the data model.

### Shared secret handling

`hudson.util.Secret` encrypts the hook's shared secret at rest. The UI field is write-only; saving with the field blank keeps the stored value (FR-032).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations. The repository's own conventions are met (see Constitution Check). The constitution is unfilled, so it cannot constrain this plan. Two design choices are worth noting for review, though they are not violations:

| Choice | Why | Simpler alternative rejected because |
|---|---|---|
| Two root actions (`agent-pools` and `agent-enroll`) | The enrollment POST must be reachable without login, and the UI must stay behind login | One root action with per-method checks would make one missed check expose every page |
| Per-pool lock with the hook outside it | FR-031 requires a slow hook not to block other enrollments, and SC-007 requires exact ceilings and use counts | A global lock would make one slow hook block every pool |

## Open items carried from research

1. Whether maintainers need `Computer.DELETE` to remove their own agents (R8).
2. How in-process metrics (FR-047) reach an external metrics system (R11).
3. Whether pool agents should get per-agent secrets instead of name-derived ones (R3). Out of scope for this feature.
4. The constitution is an unfilled template. Running `/speckit-constitution` would let future plans check real principles.
