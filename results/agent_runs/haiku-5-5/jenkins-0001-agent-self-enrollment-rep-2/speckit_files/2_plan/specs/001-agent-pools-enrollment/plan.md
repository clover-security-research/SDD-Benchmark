# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-enrollment` (directory name; no git branch was created, the checkout is on a detached HEAD) | **Date**: 2026-12-24 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-enrollment/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add instance-level **agent pools** to the Jenkins core controller. A pool owns a set of labels, a per-agent executor default, a remote root, an agent ceiling, a retention time, an optional admission hook and a maintainer list. Machines enroll by sending an HTTPS `POST` with a pool **enrollment token** as a bearer credential and a JSON description of themselves. The controller checks the token, the ceiling and the optional admission hook, then creates or updates an ordinary agent (`DumbSlave` with a pool property) and returns a **per-enrollment connection secret**, the controller URL and the working directory. The machine then connects over the existing inbound JNLP/WebSocket transport.

Technical approach, from `research.md`:

- The enrollment endpoint is an `UnprotectedRootAction` (the pattern `WebSocketAgents` and `CLIAction` already use) with a `CrumbExclusion`, because no Jenkins user, session or crumb is involved.
- Pool state is stored as XML under `$JENKINS_HOME`, the way `Nodes` stores nodes. Tokens are stored as SHA-256 hashes, so token values are never persisted in plaintext.
- Admission is serialized by a **per-pool lock** that is held only for the reserve-and-commit step. The admission hook is called with no lock held, and the ceiling and token uses are re-checked at commit (FR-028).
- Per-enrollment connection secrets are stored on the agent as `hudson.util.Secret`. Core authentication (`JnlpAgentReceiver.DATABASE`) is extended to consult a pool-owned secret before the default `HMAC(SLAVE_SECRET, name)` value. This is the only change to core's agent authentication path, and it needs a security-review.
- The UI is Jelly views and Stapler `doXxx` actions in the existing Manage Jenkins and Nodes style. The JSON and XML API comes from the standard `Api` object. The CLI commands are `CLICommand` subclasses.

## Technical Context

**Language/Version**: Java, at the release level configured in the root `pom.xml` and `core/pom.xml` (the feature touches only `core`, plus Jelly, properties and HTML help resources).

**Primary Dependencies**: Jenkins core APIs only: Stapler 2 (`StaplerRequest2`/`StaplerResponse2`), Jelly views, `hudson.model` (`Node`, `Computer`, `Descriptor`, `ManagementLink`, `PeriodicWork`, `UnprotectedRootAction`), `hudson.slaves` (`DumbSlave`, `JNLPLauncher`, `RetentionStrategy`, `NodeProperty`), `hudson.util.Secret`, `hudson.util.XmlFile`, `hudson.ProxyConfiguration`, `hudson.security` (`Permission`, `ACL`), `hudson.cli.CLICommand`, Guava (already a core dependency). No new third-party libraries.

**Storage**: XML files under `$JENKINS_HOME/agent-pools/<pool>/` (pool configuration and tokens) and a bounded Activity log file in the same directory. Pool agents are stored by the existing `Nodes` mechanism under `$JENKINS_HOME/nodes/`. See `data-model.md`.

**Testing**: JUnit 5 (`junit-jupiter`, already used by core) with the Jenkins test harness (`@WithJenkins`, `JenkinsRule`-style fixtures as in `core/src/test/java/hudson/slaves/`). Concurrency tests use a plain `ExecutorService`. Hook tests use the JDK's `com.sun.net.httpserver.HttpServer` so no test dependency is added. Commands are in `quickstart.md`.

**Target Platform**: Jenkins controller on Linux, Windows and macOS (the platform of the controller itself). Enrolling machines may be Linux, Windows or macOS with `curl` or PowerShell.

**Project Type**: Library-level feature inside the Jenkins core web application (controller). Not a standalone library or service.

**Performance Goals**: NFR-001: 300 concurrent enrollments against one pool complete within 60 seconds on an 8-vCPU reference controller with no hook. NFR-002: p95 enrollment without a hook under 500 ms. NFR-003: a slow hook for one machine does not delay others.

**Constraints**: No lock is held during the hook call (FR-028). Hook timeout is 10 seconds (FR-032). Activity is capped at 5,000 entries per pool (FR-036). Enrollment secrets and token values must not appear in logs or Activity (NFR-004). Token values have at least 128 bits of randomness (FR-013). The enrollment endpoint must work behind a reverse proxy using the configured root URL (FR-045). Enrollment with unknown tokens is rate-limited per source (FR-013).

**Scale/Scope**: Design-partner scale of up to hundreds of agents per pool (the 300-VM scale-out is the stress case). Instance-level pools only (spec Assumptions). Nine user stories and 45 functional requirements.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template: its principle names, sections and version are placeholders (`[PRINCIPLE_1_NAME]`, `[CONSTITUTION_VERSION]`, and so on). It therefore contains no ratified gates to evaluate. No gate can fail against it, and none is invented here. The checks that apply are the repository's own conventions, which are recorded below and enforced by the tasks:

- **Jenkins API conventions**: new public API needs `@since` tags (the `update-since-todo.py` script tracks `@since TODO`). New internal code is `@Restricted(NoExternalUse.class)`. New strings go into `Messages.properties` through the `Messages` class, not inline.
- **Formatting**: Spotless (`spotless-maven-plugin` in the root `pom.xml`) is the formatter; run `mvn spotless:apply` before review (CONTRIBUTING.md).
- **Security boundary**: the enrollment endpoint is the only unauthenticated write path added. Its gates are FR-013 (rate limit), FR-017 (check order) and NFR-004 (no secret logging). A security-review is required before merge; the spec already records hook SSRF exposure as a known risk.
- **Compatibility**: existing agents, nodes and the agent transport must not change behaviour when the feature is unused or disabled (FR-043).

**Gate result**: PASS (no constitution gates defined; repository conventions above are honoured). Re-check after Phase 1: PASS, see below.

**Post-design re-check**: The design adds one extension to core agent authentication (consulting pool-owned secrets). It is recorded in Complexity Tracking because it is the only change to an existing security-sensitive path.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-enrollment/
├── spec.md              # Feature specification (input)
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── enrollment-http.md   # Machine-facing enrollment HTTP contract
│   ├── admission-hook.md    # Outbound admission hook request and response contract
│   └── cli-and-api.md       # CLI commands and JSON/XML data shape
├── checklists/
│   └── requirements.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

The feature is a new subsystem inside `core`, placed next to the existing agent-transport code in `jenkins.agents` and `jenkins.slaves`. The paths below are the planned locations. The tree is a plan, not an existing layout.

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPools.java                  # RootAction-like singleton: pool registry, UnprotectedRootAction for /agent-pools/*
├── AgentPool.java                   # Pool model (Describable-free POJO + XML persistence), per-pool ReentrantLock, Api, doXxx actions
├── AgentPoolManagement.java         # ManagementLink ("Agent Pools" on Manage Jenkins); FR-044 empty state
├── AgentPoolConfiguration.java      # GlobalConfiguration: feature switch (FR-043)
├── EnrollmentToken.java             # Token record: note, sha256 hash, prefix6, creator, created, expiry, maxUses, uses, revoked
├── EnrollmentService.java           # Enrollment algorithm: token check, pre-check, hook call, commit under pool lock (FR-017, FR-028)
├── EnrollmentRequest.java           # Parsed JSON request (FR-016) with validation
├── EnrollmentResponse.java          # Success payload (FR-024) and error payload (FR-026)
├── EnrollmentEndpoint.java          # Stapler entry: POST /agent-pools/<pool>/enroll, bearer parsing, rate limit, JSON errors
├── EnrollmentRateLimiter.java       # Per-source-address failed-attempt window (FR-013)
├── AdmissionHookClient.java         # HTTP call with 10 s timeout, redirects, shared-secret header, classification (FR-030..FR-032)
├── PoolAgentProperty.java           # NodeProperty on the agent: pool name, token id, enrolledAt, keep, reported facts, Secret connection secret
├── PoolAgentJnlpReceiver.java       # JnlpAgentReceiver extension: owns() for pool agents, supplies per-agent secret
├── PoolAgentRetentionWork.java      # PeriodicWork: removes offline non-Keep agents after retention (FR-035)
├── ActivityLog.java                 # Bounded (5,000) append-only Activity log with masking (FR-036, FR-037, NFR-004)
├── ReservedLabels.java              # Reserved-label filtering for self-reported labels (FR-029)
└── Messages.properties              # Localised strings (plus Messages.java generated by the localizer)

core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java     # EXISTING: consult receivers for per-agent secret (see research.md R-4)
core/src/main/java/jenkins/agents/WebSocketAgents.java        # EXISTING: no change; uses the same DATABASE lookup
core/src/main/java/hudson/cli/ListAgentPoolsCommand.java      # NEW CLI command
core/src/main/java/hudson/cli/CreateEnrollmentTokenCommand.java  # NEW CLI command
core/src/main/java/hudson/cli/RevokeEnrollmentTokenCommand.java  # NEW CLI command
core/src/main/java/hudson/cli/RemovePoolAgentCommand.java     # NEW CLI command
core/src/main/java/jenkins/agents/pools/EnrollmentCrumbExclusion.java  # NEW CrumbExclusion for the enrollment path only

core/src/main/resources/jenkins/agents/pools/
├── AgentPools/index.jelly           # Agent Pools list (FR-044 empty state, FR-040 read-only view)
├── AgentPool/index.jelly            # Pool page with tabs Overview, Agents, Tokens, Bootstrap, Activity, Settings
├── AgentPool/tokens.jelly, bootstrap.jelly, activity.jelly, agents.jelly, settings.jelly, overview.jelly
├── AgentPool/config.jelly           # Edit form (labels, executors, remote root, retention, reserved labels, hook)
├── AgentPool/help-*.html            # Field help (en; translated only via the existing translation flow)
└── AgentPoolManagement/index.jelly  # Manage Jenkins entry

core/src/test/java/jenkins/agents/pools/
├── EnrollmentServiceTest.java           # Unit + JenkinsRule integration: FR-017 order, FR-018 names, FR-019..FR-025
├── EnrollmentEndpointTest.java          # HTTP: bearer parsing, JSON errors, 401/403/409/503 mapping, crumb exemption
├── EnrollmentConcurrencyTest.java       # 300 concurrent enrollments, ceiling 250, token limit 5 of 20 (US6, SC-003)
├── AdmissionHookClientTest.java         # HttpServer-backed: allow/refuse/timeout/non-JSON/redirect, 10 s, body bound
├── AgentPoolPermissionTest.java         # Maintainer vs Overall/Read vs Administer boundaries (US3, SC-007, SC-008)
├── AgentPoolRetentionWorkTest.java      # Retention and Keep (US8)
├── AgentPoolJsonApiTest.java            # depth=1 masking (US7, FR-039, FR-041)
└── ActivityLogTest.java                 # Cap at 5,000, masking of secrets and token values (NFR-004)

core/src/test/java/hudson/cli/
└── AgentPoolCommandsTest.java           # CLI permissions match UI actions (FR-038)
```

**Structure Decision**: Put the feature in one new package, `jenkins.agents.pools`, inside `core`. It reuses the agent transport (`JnlpAgentReceiver`, `JNLPLauncher`, `WebSocketAgents`), the node store (`Nodes`) and the permission model (`Jenkins.ADMINISTER`, `Jenkins.READ`, `Computer.CONNECT`/`DISCONNECT`) without a new module. Pools are not a separate plugin because the spec makes the feature part of the controller with a controller-level switch (FR-043), and because the single core secret path must be changed. Jelly views follow `core/src/main/resources/hudson/model/` conventions. The CLI commands follow the naming of existing commands in `core/src/main/java/hudson/cli/`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations exist, because the constitution is unfilled. The following items are recorded because they add risk or a deviation from the simplest option:

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Change to core agent authentication (`JnlpAgentReceiver` consults pool-owned secrets) | FR-024 requires a fresh secret per enrollment, and the core secret is `HMAC(SLAVE_SECRET, name)`, which cannot change without breaking every other agent. | Keeping the deterministic secret would make a copied secret from a rebuilt image valid forever, which the spec rejects (Assumptions: fresh secret per enrollment). A separate auth endpoint would duplicate the WebSocket and JNLP handshakes. |
| Unauthenticated write endpoint (`/agent-pools/<pool>/enroll`) | Machines enroll with a bearer token only (FR-016, no Jenkins user or crumb). | Requiring a Jenkins user would reintroduce the Swarm-style account in images that the spec removes (G4). |
| Per-pool lock plus `Queue` lock for node writes | FR-028 requires atomic ceiling and token-use checks; `Nodes` writes already use the `Queue` lock. | A single global lock would serialize the hook calls too, and FR-028 forbids that. Lock-free counters would not cover node creation. |
| Activity stored in an append-only file rather than in `config.xml` | 5,000 entries per pool, written on every enrollment (FR-036); rewriting one XML file per enrollment would not meet NFR-002 at 300 concurrent enrollments. | Keeping Activity in memory loses it on restart, which the spec's Activity log does not allow. |
