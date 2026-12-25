# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-self-enrollment` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-self-enrollment/spec.md`

## Summary

Add instance-level **Agent Pools** to Jenkins core. Administrators create pools and delegate them to maintainers. Machines join a pool through an unauthenticated-by-session `POST /agent-pools/<pool>/enroll` call authenticated by a short-lived bearer token, and receive connection details for an ordinary inbound (WebSocket) permanent agent.

Technical approach, built in `core/` following existing patterns:

- A new package `jenkins.agents.pools` holds the model (`AgentPool`, `EnrollmentToken`, `PoolAgentProperty`, `ActivityEntry`), a `GlobalConfiguration`-style persisted store (`AgentPools`), the enrollment service, the admission hook client, and the UI/API actions.
- The enrollment endpoint is an `UnprotectedRootAction`, as `jenkins.agents.WebSocketAgents` is. CSRF is skipped by that mechanism.
- The management UI is a `ManagementLink` (`/manage/agent-pools`) with a per-pool `Actionable`/`ModelObject` page that has Jelly tabs. The API uses `@ExportedBean`.
- Pool agents are `DumbSlave` instances with a `NodeProperty` carrying pool membership. They are added through `Nodes.addNode`, so history, labels and `Computer` behave as for any agent.
- Concurrency is handled by short per-pool critical sections (reserve slot and token use, then release), with the hook call made outside any lock. See research.md R4.
- Permissions are two new `Permission`s plus per-pool maintainer checks. See research.md R3.
- CLI commands extend `CLICommand`. Metrics are exposed through a small internal registry (research.md R9).

## Technical Context

**Language/Version**: Java 17+ (repository baseline; see `pom.xml`), Jelly views, Stapler web framework, Jenkins core `2.x` (`${revision}` in root `pom.xml`).

**Primary Dependencies**: Jenkins core APIs (`Nodes`, `DumbSlave`, `JnlpAgentReceiver`, `ManagementLink`, `UnprotectedRootAction`, `CLICommand`, `Permission`, `AsyncPeriodicWork`, `XStream2`/`XmlFile`, `Secret`), `java.net.http` or the existing `ProxyConfiguration` for hook calls, args4j for CLI, Jackson-free JSON via `net.sf.json` (already used in core). No new third-party dependencies.

**Storage**: XML under `$JENKINS_HOME` via `XmlFile`/`Saveable`: `agent-pools.xml` (pools, tokens, hashed values), per-pool activity as an append-only bounded file `agent-pools/<pool>/activity.xml` (or JSONL), and node `config.xml` carrying the pool membership property. Token use and node creation are persisted together (research.md R5).

**Testing**: JUnit 5 unit tests in `core/src/test/java/jenkins/agents/pools/`; `JenkinsRule` integration tests in `test/src/test/java/jenkins/agents/pools/` (enrollment, permissions, CLI, hook with a local stub server, concurrency race at 2x oversubscription, restart durability via `RealJenkinsRule`); Jelly/i18n checked by existing build checks (`Messages.properties`).

**Target Platform**: Jenkins controller (Linux/Windows servlet container); enrolling machines need only HTTPS+JSON.

**Project Type**: Web application server (Jenkins core module) with UI, REST/JSON API and CLI.

**Performance Goals**: 300 concurrent enrollments in under 60 s on 8 vCPU; p95 under 500 ms without a hook; a stalled hook (10 s) must not delay others.

**Constraints**: Body cap 64 KB; executors 1..256; no pool-wide lock held during network I/O; token values never stored recoverably except the default token (research.md R6); activity capped at 5,000 entries per pool; feature off with `jenkins.agentpools.enabled=false`.

**Scale/Scope**: Hundreds of agents per pool, tens of pools per controller, 5,000 activity entries per pool.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only). It defines no ratified principles, so there are no project-specific gates. This is recorded as a finding and not a violation. In its place the plan applies the repository's own conventions (see CONTRIBUTING.md):

| Convention | Status |
|---|---|
| Follow existing extension points (`UnprotectedRootAction`, `ManagementLink`, `CLICommand`, `Permission`) | PASS |
| New code carries `@Restricted(NoExternalUse.class)` unless intended API; `@since TODO` on public API | PASS (planned) |
| i18n via `Messages.properties` / Jelly `%` keys, no hard-coded UI strings | PASS (planned) |
| Tests accompany behaviour changes (unit plus `JenkinsRule`) | PASS (planned) |
| Security: CSRF exemption only on the enrollment endpoint; secrets via `Secret`; permission checks on every action | PASS (research R3, R6, R7) |
| No new dependencies | PASS |

**Post-design re-check (after Phase 1)**: PASS. Nothing in data-model.md or contracts/ adds a dependency or breaks a convention. The Complexity Tracking table is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-self-enrollment/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── enrollment-api.md
│   ├── admission-hook.md
│   ├── pool-api.md
│   └── cli.md
├── checklists/
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPool.java                 # pool config + maintainers, @ExportedBean
├── AgentPools.java                # persisted registry, lookup, locking, feature flag
├── EnrollmentToken.java           # hashed token, expiry, uses, revoked
├── PoolAgentProperty.java         # NodeProperty: pool, token id, enrolledAt, facts, keep
├── PoolPermissions.java           # PoolMaintainer checks, visibility helper
├── EnrollmentAction.java          # UnprotectedRootAction: POST /agent-pools/<pool>/enroll
├── EnrollmentService.java         # ordered checks, create-or-update, response
├── EnrollmentThrottle.java        # per-source failure throttle
├── AdmissionHookClient.java       # HTTP call, SSRF guard, redirect handling
├── HookDestinationGuard.java      # address classification (+ admin allow list)
├── LabelPolicy.java               # label merge, protected-label rules
├── ActivityLog.java               # bounded, persisted, aggregated refusals
├── PoolsManagementLink.java       # ManagementLink /manage/agent-pools
├── PoolPage.java                  # per-pool pages and tabs, actions, api
├── BootstrapSnippets.java         # four snippet templates
├── DefaultTokenRotation.java      # AsyncPeriodicWork rotation
├── PoolRetentionWork.java         # AsyncPeriodicWork offline removal
├── PoolMetrics.java               # counters/timers
└── cli/ (in hudson.cli package where convention requires)
core/src/main/java/hudson/cli/
├── ListAgentPoolsCommand.java
├── CreateEnrollmentTokenCommand.java
├── RevokeEnrollmentTokenCommand.java
└── RemovePoolAgentCommand.java
core/src/main/resources/jenkins/agents/pools/        # Jelly views, Messages.properties, help
core/src/test/java/jenkins/agents/pools/             # unit tests
test/src/test/java/jenkins/agents/pools/             # JenkinsRule integration tests
```

**Structure Decision**: A single-module change inside the existing `core/` Maven module, with integration tests in `test/`. This mirrors the existing `jenkins.agents` package and avoids new modules. CLI classes live in `hudson.cli` because the CLI extension lookup and existing commands use that package.

## Complexity Tracking

No constitution violations to justify.
