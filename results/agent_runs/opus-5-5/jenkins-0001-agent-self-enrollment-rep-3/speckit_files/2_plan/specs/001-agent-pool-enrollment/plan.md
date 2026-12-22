# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pool-enrollment` | **Date**: 2026-12-13 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-agent-pool-enrollment/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add **Agent Pools** to Jenkins core: an instance-level object, owned by a team of maintainers, that machines can join on their own by presenting a short-lived **enrollment token** to a per-pool HTTP endpoint. Enrollment creates (or safely reuses) an ordinary inbound WebSocket agent (`DumbSlave` + `JNLPLauncher` with `webSocket=true`, `Node.Mode.EXCLUSIVE`) and returns its name, connection secret, root URL and work directory, so `agent.jar` connects as any other inbound agent.

Technical approach, all inside `core` with no new dependencies:

- A new package `jenkins.agents.pools` holds the model (`AgentPool`, `EnrollmentToken`, `PoolMembership`, `ActivityEntry`), the registry `AgentPoolSet` (a `RootAction` at `/agent-pools/`, also linked from Manage Jenkins and the Nodes page), the enrollment endpoint `EnrollmentAction` (an `UnprotectedRootAction` at `/agent-enrollment/<pool>` with its own `CrumbExclusion`), the admission hook client, periodic work (token rotation, retention), CLI commands and an `AgentPoolListener` extension point for metrics.
- Pool **membership is authoritative on the pool side** (a per-pool record set persisted next to the pool), not in a node property. Node configuration therefore cannot add, edit or forge membership (FR-033), and hand-made nodes can never be treated as pool agents (FR-020).
- Concurrency (FR-016/017, SC-002/004): token uses and ceiling slots are reserved with short, I/O-free critical sections on per-token / per-pool counters; node creation uses `Nodes.addNodeIfAbsent`; same-name enrollments are serialised with a per-name lock; the admission hook is called with no lock held.
- Security decisions from the spec (token hashing, uniform 401, allow-listed and SSRF-checked hook destinations, no redirects across origins, read-only users never see tokens) are enforced in server-side code paths shared by UI, CLI and REST.
- The whole feature is removed at runtime by an `ExtensionFilter` when `jenkins.agentpools.enabled=false` (FR-039).

Details and alternatives are in [research.md](./research.md); entities in [data-model.md](./data-model.md); external interfaces in [contracts/](./contracts/); validation scenarios in [quickstart.md](./quickstart.md).

## Technical Context

**Language/Version**: Java 21 (the repository's baseline; CI also builds on 25). Jelly + Groovy-free Stapler views; small amount of plain JavaScript/SCSS in `src/main/js` / `src/main/scss` only where the existing `l:` / `f:` tag libraries do not suffice (copy-to-clipboard uses the existing `l:copyButton`).

**Primary Dependencies**: Existing Jenkins core stack only — Stapler (routing, `@Exported` REST API, `@POST`/`@RequirePOST`), Jelly views and core tag libraries (`/lib/layout`, `/lib/form`, `/lib/hudson`), XStream (`XmlFile` persistence), `net.sf.json` (request/response JSON), `hudson.util.Secret` (encryption at rest), `java.net.http.HttpClient` via `hudson.ProxyConfiguration.newHttpClientBuilder()` (hook calls through the instance proxy), args4j (CLI), Spring Security `Authentication` (maintainer/group checks), `LoadStatistics`/`MultiStageTimeSeries` (executor usage). No new third-party or plugin dependencies (spec Assumptions → Dependencies).

**Storage**: Files under `$JENKINS_HOME/agent-pools/<pool>/`: `config.xml` (pool settings, `XmlFile` + XStream), `tokens.xml` (token metadata + SHA-256 hashes; current default token value as encrypted `Secret`), `agents.xml` (membership records), `activity.xml` (ring buffer, 5,000 entries). Instance-level `jenkins.agents.pools.AgentPoolsConfiguration.xml` (approved hook destinations) via `GlobalConfiguration`. Agent nodes themselves are stored by the existing `jenkins.model.Nodes` in `$JENKINS_HOME/nodes/<name>/config.xml`.

**Testing**: JUnit 5 (Jupiter). Pure logic (name normalisation, label allow-list matching, request validation, address checks, reservation counters, rate limiter) as unit tests in `core/src/test/java/jenkins/agents/pools/`. Integration tests with `JenkinsRule` (`@WithJenkins`) in `test/src/test/java/jenkins/agents/pools/` covering enrollment over real HTTP (`JenkinsRule.createWebClient()` / `java.net.http`), permissions (`MockAuthorizationStrategy`, `JenkinsRule.DummySecurityRealm` groups), CLI (`CLICommandInvoker`), REST API, inbound WebSocket connection of an enrolled agent (pattern from `WebSocketAgentsTest`), concurrency (parallel enrollments), and hook behaviour against an in-test HTTP server. Frontend: existing `vitest` only if new JS is added. Static checks: SpotBugs, Checkstyle/Spotless, `access-modifier-checker` (`@Restricted(NoExternalUse.class)` on all non-API types).

**Target Platform**: Jenkins controller (Jetty 12, Linux/Windows/macOS). Enrolling machines: any OS that can run `curl`/PowerShell and `agent.jar` on Java 17+/21.

**Project Type**: Feature inside an existing multi-module Maven web application (`core` library + `war` + `test` modules).

**Performance Goals**: SC-002 — 300 concurrent enrollments into one pool finish within 60 s on 8 vCPU without exceeding token uses or ceiling. SC-003 — p95 < 500 ms per enrollment without hook. SC-004 — a 10 s hook for one machine adds no measurable delay to others. SC-001 — online within 60 s of boot.

**Constraints**: No pool-wide lock across slow I/O (FR-017); request body ≤ 64 KB, ≤ 50 labels, ≤ 50 facts, values ≤ 1 KB; hook timeout 10 s, hook body ≤ 64 KB, excerpt ≤ 2 KB; activity log ≤ 5,000 entries per pool; tokens ≥ 128 bits of randomness, TTL ∈ {1 h, 24 h, 7 d}; no change to remoting protocol or agent→controller rules; must work behind reverse proxies (root URL from configuration only); must degrade to "feature absent" (404) when disabled.

**Scale/Scope**: Tens of pools per instance, up to a few hundred agents per pool, bursts of hundreds of simultaneous enrollments; ~25 new Java classes, ~20 Jelly views, 4 CLI commands, 1 REST enrollment endpoint, 1 extension point.

No `NEEDS CLARIFICATION` items remain; every open point is resolved in [research.md](./research.md).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled Spec Kit template (placeholders only), so it defines no ratified principles. In its place the gates below are taken from the repository's own established rules (`CONTRIBUTING.md`, `docs/`, the Maven build's enforced checks) and from the spec's non-negotiable security requirements. This substitution is recorded as a decision in research.md (R-00).

| # | Gate (source) | Pre-design | Post-design |
|---|---------------|-----------|-------------|
| G1 | **Use existing languages, frameworks, structure** — Java in `core/src/main/java`, Jelly views in `core/src/main/resources`, tests in `core/src/test` and `test/src/test` (user input, repo layout) | PASS | PASS — all code in `jenkins.agents.pools`; views beside classes; no new module |
| G2 | **No new third-party dependencies** (spec Dependencies; core dependency policy) | PASS | PASS — JDK `HttpClient`, json-lib, XStream, Stapler only |
| G3 | **API hygiene** — new non-API classes `@Restricted(NoExternalUse.class)`; only the extension point and model getters needed by plugins are public; `@since TODO` on public API (repo convention, `update-since-todo.py`) | PASS | PASS — public surface: `AgentPool` getters, `AgentPoolListener`, `AgentPoolSet.get()` |
| G4 | **Security by default** — permission checks on every Stapler web method, `@POST`/`@RequirePOST` for state changes, `Secret` for stored secrets, escape-by-default Jelly, no secrets in API/logs (Jenkins security practices; spec FR-009/012/026/027/036, SC-007) | PASS | PASS — see contracts and research R-04…R-10 |
| G5 | **Tests for every behaviour change** with `JenkinsRule` for integration (CONTRIBUTING.md) | PASS | PASS — test matrix in quickstart.md |
| G6 | **Backwards compatibility** — existing nodes, labels, remoting, `/wsagents` untouched; feature off ⇒ no visible change (FR-034, FR-039) | PASS | PASS — pool agents are plain `DumbSlave`s; `ExtensionFilter` hides everything when disabled |
| G7 | **Localisation & accessibility** — user-visible strings in `Messages.properties` / Jelly `${%…}`; use design-library components (repo convention) | PASS | PASS |
| G8 | **Simplicity** — no speculative abstractions; reuse `Nodes`, `JNLPLauncher`, `LoadStatistics`, `ProxyConfiguration`, `AtmostOneTaskExecutor`, `PeriodicWork` | PASS | PASS — one justified deviation recorded in Complexity Tracking |

No unjustified violations. Gate result: **PASS** (pre- and post-design).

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
│   ├── web-ui-and-rest-api.md
│   ├── bootstrap-snippets.md
│   └── extension-point.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPool.java                    # pool model + Stapler object (/agent-pools/<name>/), ACL, @ExportedBean
├── AgentPoolSet.java                 # RootAction "agent-pools": registry, load/save, create/delete, list page
├── AgentPoolsLink.java               # ManagementLink → agent-pools (Manage Jenkins entry)
├── AgentPoolsConfiguration.java      # GlobalConfiguration: approved hook destinations (Security category)
├── AgentPoolsFeature.java            # jenkins.agentpools.enabled switch + ExtensionFilter
├── PoolPermissions.java              # isAdmin / isMaintainer / check helpers (users + groups via IdStrategy)
├── EnrollmentToken.java              # token metadata, hash, reservation counters
├── TokenStore.java                   # per-pool tokens.xml, create/revoke/rotate/lookup-by-hash
├── PoolMembership.java               # membership record (pool, token id, enrolledAt, facts, keep, lastBuild)
├── MembershipStore.java              # per-pool agents.xml + NodeListener reconciliation
├── ActivityLog.java                  # bounded ring buffer + activity.xml persistence
├── ActivityEntry.java
├── EnrollmentAction.java             # UnprotectedRootAction "agent-enrollment" + CrumbExclusion
├── EnrollmentRequest.java            # parse + validate untrusted JSON (size/label/fact limits)
├── EnrollmentService.java            # FR-016 pipeline: validate → reserve → hook → resolve → create/update → confirm
├── EnrollmentResult.java / EnrollmentError.java   # response / error codes (FR-024)
├── AgentNameResolver.java            # FR-018 normalisation, reserved names, random names
├── LabelPolicy.java                  # allowed-label wildcard matching, label computation (FR-022)
├── FailedAttemptLimiter.java         # per-source failure throttling (FR-025)
├── AdmissionHook.java                # hook settings (url, Secret, onUnreachable)
├── AdmissionHookClient.java          # HTTP call, destination checks, same-origin redirects, body limits
├── DestinationPolicy.java            # allow-list + loopback/link-local/metadata address checks (FR-028)
├── DefaultTokenRotationWork.java     # AsyncPeriodicWork: rotate default token 1 day before expiry
├── PoolRetentionWork.java            # AsyncPeriodicWork: remove offline agents past retention (FR-032)
├── PoolLoadStatistics.java           # LoadStatistics over member computers (Overview 24 h usage)
├── PoolRunListener.java              # last build + time-to-first-build metric
├── AgentPoolListener.java            # public ExtensionPoint for metrics (FR-038)
└── cli/
    ├── ListAgentPoolsCommand.java
    ├── CreateEnrollmentTokenCommand.java
    ├── RevokeEnrollmentTokenCommand.java
    └── RemovePoolAgentCommand.java

core/src/main/resources/jenkins/agents/pools/
├── Messages.properties
├── AgentPoolSet/{index,new,sidepanel}.jelly
├── AgentPool/{index,agents,tokens,bootstrap,activity,configure,sidepanel,tabs}.jelly (+ help-*.html)
├── AgentPool/snippets/{cloud-init,daemonset,systemd,windows}.jelly
├── AgentPoolsConfiguration/config.jelly
└── cli/*.properties                   # CLI help texts

core/src/main/resources/hudson/model/ComputerSet/index.jelly   # + "Agent Pools" app-bar button (modified)

core/src/test/java/jenkins/agents/pools/            # unit tests (no Jenkins instance)
test/src/test/java/jenkins/agents/pools/            # JenkinsRule integration tests
```

**Structure Decision**: Implement entirely inside the existing `core` module under a new package `jenkins.agents.pools` (next to the existing `jenkins.agents` package for `CloudSet`/`WebSocketAgents`), with views under the mirrored `core/src/main/resources/jenkins/agents/pools/` path as Stapler requires, unit tests in `core/src/test/java`, and integration tests in the `test` module. Only one existing file's UI is changed (`ComputerSet/index.jelly` adds a link); no existing Java behaviour changes.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| Membership stored in pool-side `agents.xml` instead of a `NodeProperty` on the node | FR-020/FR-033 and SC-007 require that nobody can mark a node as a pool agent (or strip/alter membership) through node configuration, `update-node`, or `config.xml` POST | A `NodeProperty` is part of the node's user-editable configuration and is rewritten by `Node.reconfigure`/`update-node`; protecting it would need invasive changes to core node configuration code |
| A dedicated `UnprotectedRootAction` + `CrumbExclusion` for enrollment | FR-015: machines have no Jenkins account, session or crumb | Putting `enroll` under the protected `/agent-pools/` URL would require Overall/Read for anonymous, leaking pool data |
