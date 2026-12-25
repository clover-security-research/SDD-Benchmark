# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-enrollment` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-enrollment/spec.md`

## Summary

Add team-owned agent pools to Jenkins core, plus a machine-facing endpoint that lets a host enroll itself with a short-lived bearer token and connect as an ordinary inbound WebSocket agent. The work lives in a new core package `jenkins.agentpools`. Each part follows an existing Jenkins pattern:

- `ManagementLink` for Manage Jenkins → Agent Pools.
- `UnprotectedRootAction` for enrollment, modelled on `jenkins.agents.WebSocketAgents`.
- `CLICommand` extensions for the CLI.
- `Api`/`@Exported` for JSON and XML.
- XStream/`XmlFile` persistence under `$JENKINS_HOME`.
- Jelly views with the existing Messages/Localizer conventions.

Enrolled agents are plain `DumbSlave` nodes with a `JNLPLauncher(webSocket=true)`. A `NodeProperty` carries the pool membership, so existing node permissions, history and label scheduling keep working unchanged.

The key design points are in [research.md](research.md):

- Exact limits under concurrency come from per-pool and per-token reservation counters held under short, per-object locks. The hook and the node save run outside those locks.
- Token values are stored as SHA-256 hashes. The default token is stored as `Secret` so Bootstrap can render it.
- Hook calls go through an SSRF-safe HTTP client that re-validates every redirect hop.
- Failed attempts are throttled per source address.

## Technical Context

**Language/Version**: Java 17+ (the Jenkins core baseline of this checkout, version 2.591-SNAPSHOT, parent POM 2.1413). Jelly/Stapler views and a little vanilla JS (no new framework). The Bootstrap Copy button reuses the existing copy-button web component.

**Primary Dependencies**: Existing core only: Stapler, Jelly, XStream, `Secret`, `ProxyConfiguration`, `Nodes`/`DumbSlave`/`JNLPLauncher`, `ACL`/`PermissionGroup`, `CLICommand`, `PeriodicWork`, Spotbugs annotations, Localizer. **No new third-party dependency.** Core has no metrics library, so metrics use an internal `LongAdder` registry exposed as a JMX MXBean (see research R9).

**Storage**: XML files under `$JENKINS_HOME/agent-pools/`: `<pool>.xml` per pool (config, token hashes, use counts, default token) and `<pool>-activity.xml` (ring of 5,000 entries). The node-side `PoolMembership` property is stored in the node's own `config.xml`. Writes use `XmlFile`/`AtomicFileWriter`.

**Testing**: JUnit 5 + `JenkinsRule` in `test/src/test/java/jenkins/agentpools/` for end-to-end behaviour. Plain JUnit 5 unit tests in `core/src/test/java/jenkins/agentpools/` for name and label normalisation, token hashing, address validation and the throttle. An embedded HTTP server stands in for the hook. A `JenkinsRule` concurrency test covers 300 parallel enrollments (SC-002).

**Target Platform**: Jenkins controller (servlet container, Linux/Windows). The enrolled machines are any inbound agent host.

**Project Type**: Web application inside the existing multi-module Maven build (`core`, `cli`, `war`, `test`). Changes are in `core` (code, Jelly, resources) and `test`.

**Performance Goals**: The p95 of an enrollment without a hook is under 500 ms. 300 simultaneous enrollments finish in under 60 s on 8 vCPU. A slow hook blocks only its own request.

**Constraints**:
- No pool-wide lock held across hook or I/O calls.
- Ceiling and max-uses are never exceeded.
- Request body is capped at 64 KiB (413 beyond).
- Hook timeout is 10 s.
- Feature is hidden by `jenkins.agentpools.enabled=false`.
- Controller restart loses nothing.

**Scale/Scope**: Tens of pools, thousands of agents per controller, and 5,000 Activity entries per pool. About 35 new Java classes, about 15 Jelly views, and 4 CLI commands.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unmodified template. It has placeholder principles and no ratified rules, so there are no project-specific gates to evaluate.

Decision: apply the repository's own conventions as the effective constitution. These come from `CONTRIBUTING.md` and the existing code:

- Test-covered changes.
- Restricted/`@Restricted(NoExternalUse)` for internal classes.
- Localised messages.
- Permission checks on every action.
- No secrets in logs.
- Spotless/Spotbugs clean.

| Gate | Pre-research | Post-design |
|------|--------------|-------------|
| No unratified constitution rules violated | PASS (none exist) | PASS |
| Follows existing module/package structure | PASS | PASS (`jenkins.agentpools` in core, tests in `test`) |
| No new dependencies | PASS | PASS (metrics via JMX, SSRF guard in-house) |
| Security-sensitive defaults (hashed tokens, SSRF guard, throttling) | PASS | PASS (R2, R5, R6) |

No violations, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-enrollment/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/
│   ├── enrollment-api.md   # machine-facing endpoint and hook protocol
│   ├── cli.md              # CLI commands
│   └── pool-api.md         # JSON/XML pool API and permission matrix
└── tasks.md             # Phase 2 output (/speckit-tasks, not created here)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agentpools/
├── AgentPool.java                  # model: config, maintainers, @ExportedBean API, per-pool lock/counters
├── AgentPoolManager.java           # registry/persistence of pools (load, save, rename guard, delete)
├── AgentPoolsLink.java             # ManagementLink (+ feature flag), also linked from Nodes page and sidepanel
├── AgentPoolsConfiguration.java    # GlobalConfiguration-style admin settings: reserved labels, executor cap defaults, allowed hook destinations
├── PoolPermissions.java            # maintainer/admin/read checks (FR-026)
├── EnrollmentToken.java            # token entity (hash, prefix, creator, expiry, uses, revoked)
├── TokenService.java               # generate (256-bit), hash, lookup in constant time, default-token rotation
├── EnrollmentEndpoint.java         # UnprotectedRootAction at /agent-pools-enroll/ (POST <pool>/enroll)
├── EnrollmentService.java          # FR-013 pipeline, reservations, rollback
├── EnrollmentRequest.java / EnrollmentResult.java / EnrollmentException.java
├── NameResolver.java               # FR-014 normalisation
├── LabelComputer.java              # FR-016 label and executor rules
├── FailureThrottle.java            # FR-019 per-source throttle
├── PoolMembership.java             # NodeProperty: pool, token ref, enrolledAt, facts, keep
├── PoolAgentFactory.java           # create/update DumbSlave + JNLPLauncher(webSocket)
├── hook/AdmissionHook.java         # hook settings + call
├── hook/HookClient.java            # SSRF-safe HTTP (manual redirects, per-hop check)
├── hook/DestinationGuard.java      # address classification (loopback, link-local, metadata, private)
├── activity/ActivityLog.java       # ring buffer, visibility levels, redaction
├── activity/ActivityEntry.java
├── RetentionWork.java              # PeriodicWork: offline cleanup, never-connected grace
├── DefaultTokenRotationWork.java   # PeriodicWork
├── PoolMetrics.java (+ PoolMetricsMXBean)
├── BootstrapSnippets.java          # templates for cloud-init, DaemonSet, systemd, PowerShell
└── cli/ ListAgentPoolsCommand, CreateEnrollmentTokenCommand, RevokeEnrollmentTokenCommand, RemovePoolAgentCommand

core/src/main/resources/jenkins/agentpools/
├── Messages.properties
├── AgentPoolsLink/index.jelly
├── AgentPool/{index,sidepanel,agents,tokens,bootstrap,activity,settings}.jelly
├── AgentPoolsConfiguration/config.jelly
├── PoolMembership/{config,summary}.jelly
└── bootstrap/*.tmpl                # snippet templates

core/src/test/java/jenkins/agentpools/   # unit tests
test/src/test/java/jenkins/agentpools/   # JenkinsRule integration tests per user story
```

**Structure Decision**: Everything goes into the existing `core` module under a new `jenkins.agentpools` package. This is how comparable built-in features are laid out (`jenkins.agents`, `jenkins.management`, `jenkins.security.apitoken`). A plugin is not used because the spec requires Nodes-page/dashboard links, core CLI commands and node-level integration. Integration tests live in the `test` module with the other `JenkinsRule` tests.

## Complexity Tracking

No constitution violations to justify.
