# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-enrollment` (detached HEAD; no branch created) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-enrollment/spec.md`

## Summary

Add instance-level **Agent Pools** to Jenkins core: administrators define pools, maintainers mint short-lived
enrollment tokens, and machines call one unauthenticated-by-session HTTPS endpoint
(`POST /agent-pool-enroll/<pool>/enroll`, bearer token) to be turned into an ordinary exclusive-mode inbound
`DumbSlave` that carries a pool-membership `NodeProperty`. Approach (details in [research.md](research.md)):

- New package `jenkins.agents.pools` in `core`, following existing patterns: a `ManagementLink` +
  `Action` tree for the UI (Jelly + Stapler, like `ComputerSet`/`CloudSet`), an `UnprotectedRootAction` for
  enrollment (like `WebSocketAgents`) with a `CrumbExclusion`, `CLICommand` subclasses, `@ExportedBean`
  for JSON/XML, `AsyncPeriodicWork` for retention and default-token rotation, `XmlFile` persistence.
- Concurrency-safe limits by **reserving** ceiling slots and token uses atomically (CAS counters under a
  per-pool/per-token lock held only for the reservation) before any slow step (hook call), and releasing on
  failure. Node creation/update goes through `Jenkins.addNode` / `Nodes.replaceNode`.
- Security by construction: tokens are 256-bit random, stored as SHA-256 hashes (only the default token is
  stored encrypted with `Secret` so it can be redisplayed to maintainers); constant-time compare; uniform 401;
  per-source throttling; reserved labels filtered in one place; name reuse only within the same pool unless an
  administrator allowed the move; hook SSRF guard that validates the resolved address at call time on every hop.
- Feature flag via system property `jenkins.agents.pools.enabled` (default `true`); when false, all
  extensions report unavailable.

## Technical Context

**Language/Version**: Java 21 (build supports 21/25), Jelly views, JavaScript (ES modules, no new bundle required; minimal Copy-button script under `src/main/js` only if existing `copyButton` component is insufficient), `.properties` message bundles

**Primary Dependencies**: Existing core only — Stapler (`StaplerRequest2`/`HttpResponse`), Jenkins `Nodes`/`DumbSlave`/`Node.Mode`, `hudson.util.Secret`, `XmlFile`, `AsyncPeriodicWork`, `ProxyConfiguration.newHttpClientBuilder()` (java.net.http), Jackson-free JSON via the existing `net.sf.json`/`JSONObject` used by core, `hudson.security.ACL`/`Permission`. No new third-party dependencies.

**Storage**: XML files under `$JENKINS_HOME/agent-pools/` (`pools.xml` for pools, reserved labels and move rules; `<pool>/tokens.xml`; `<pool>/activity.xml` ring buffer written by a debounced writer). Pool membership persists in each node's `config.xml` as a `NodeProperty`.

**Testing**: JUnit 5 + `JenkinsRule` in `test/src/test/java/jenkins/agents/pools/` (integration, CLI via `CLICommandInvoker`, HTTP via `JenkinsRule.WebClient`, WireMock-free stub hook using JDK `HttpServer`); plain JUnit unit tests in `core/src/test/java/jenkins/agents/pools/` for pure logic (name normalisation, label merge, address-range guard, throttle, token hashing). Frontend: no new JS beyond tiny Copy handler; Vitest only if JS added.

**Target Platform**: Jenkins controller on Linux/Windows/macOS servlet container (Jetty/Winstone), behind reverse proxies; machines use `curl`/PowerShell.

**Project Type**: Existing multi-module Maven project (`core`, `war`, `test`, `cli`); feature lives in `core` (+ tests in `test`).

**Performance Goals**: 300 concurrent enrollments ≤ 60 s on 8 vCPU (SC-002); p95 < 500 ms without hook (SC-003); slow hook must not block unrelated enrollments.

**Constraints**: Enrollment must not take the global `Queue`/`Jenkins` lock for long; node creation is serialized only by `Nodes` internals (bulk work limited to `addNode`); hook timeout 10 s, ≤ 3 redirects; hook body capture 2 KB; Activity ring 5,000 entries; request body ≤ 64 KiB; name ≤ 100 chars; ≤ 50 labels × ≤ 100 chars; facts ≤ 20 keys × 256 chars; executors 1–64; failed-attempt throttle 20 failures / 10 min / source (then 429-style 4xx with `Retry-After`; see research R7). Windows-safe agent names.

**Scale/Scope**: Hundreds of agents per pool, tens of pools, ~40 new classes, ~15 Jelly views, 1 new management link, 4 CLI commands, 1 enrollment endpoint.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled Spec Kit template (placeholders only); it defines no ratified
principles, so there are no constitutional gates to violate. In its place the plan applies the repository's own
conventions (CONTRIBUTING.md, existing checkstyle/spotless/SpotBugs configuration, `@Restricted` accmod
annotations, `Messages.properties` i18n, `@since TODO` markers, JenkinsRule-based tests).

| Gate (derived from repo conventions) | Status |
|---|---|
| Uses existing Maven modules/layout; no new module | PASS |
| No new third-party dependency | PASS |
| Public API annotated `@Restricted(NoExternalUse)` unless intentionally extensible; `@since TODO` | PASS (planned) |
| All user-visible strings in `Messages.properties`/Jelly `.properties` | PASS (planned) |
| Permission checks via `Jenkins.ADMINISTER`, `Computer.*` and pool maintainer ACL, CSRF via `@POST` | PASS (planned) |
| Tests accompany behavior (JenkinsRule + unit) | PASS (planned) |

**Post-design re-check (after Phase 1)**: no violations; Complexity Tracking empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-enrollment/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── enrollment-api.md
│   ├── admission-hook.md
│   ├── cli.md
│   └── rest-api.md
├── checklists/requirements.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPool.java                  # pool entity (@ExportedBean), settings, label computation
├── AgentPoolSet.java               # ManagementLink + root registry "/manage/agent-pools" (list, create, reserved labels)
├── AgentPoolStore.java             # XmlFile persistence, in-memory index, locks
├── PoolAccess.java                 # maintainer/admin permission helpers
├── EnrollmentToken.java            # token entity (hash, prefix, expiry, uses)
├── TokenService.java               # create/revoke/lookup/rotate, atomic use reservation
├── DefaultTokenRotation.java       # AsyncPeriodicWork: rotation + retention reaper
├── PoolMembership.java             # NodeProperty on agents (pool, token id, enrolledAt, facts, keep)
├── EnrollmentAction.java           # UnprotectedRootAction: POST /agent-pool-enroll/<pool>/enroll
├── EnrollmentCrumbExclusion.java   # CrumbExclusion for the enrollment path
├── EnrollmentService.java          # orchestration FR-018 (reserve → hook → resolve → upsert → record)
├── EnrollmentRequest.java / EnrollmentResponse.java / EnrollmentException.java
├── NameResolver.java / LabelResolver.java   # FR-020/021/022 pure logic
├── FailureThrottle.java            # FR-026
├── hook/AdmissionHookClient.java, HookDestinationPolicy.java, HookResult.java
├── activity/ActivityLog.java, ActivityEntry.java
├── PoolMetrics.java                # in-process counters/histogram (FR-036)
├── BootstrapSnippets.java          # four snippet renderers
├── PoolFeature.java                # system-property gate
├── cli/ListPoolsCommand.java, CreatePoolTokenCommand.java, RevokePoolTokenCommand.java, RemovePoolAgentCommand.java
└── Messages.properties (+ resources below)

core/src/main/resources/jenkins/agents/pools/
├── AgentPoolSet/{index,new,configure-reserved}.jelly (+ .properties)
├── AgentPool/{index,sidepanel,agents,tokens,bootstrap,activity,configure}.jelly (+ .properties)
├── PoolMembership/config.jelly
└── Messages.properties
core/src/main/resources/hudson/model/ComputerSet/ (add link) ; jenkins/model/Jenkins/ side-panel link
core/src/test/java/jenkins/agents/pools/       # unit tests
test/src/test/java/jenkins/agents/pools/       # JenkinsRule integration tests
```

**Structure Decision**: Single feature package `jenkins.agents.pools` in `core` beside `jenkins.agents`, mirroring
`CloudSet`/`WebSocketAgents`; integration tests in the `test` module as the repository does for agents. No new Maven module.

## Complexity Tracking

No constitution violations; nothing to justify.
