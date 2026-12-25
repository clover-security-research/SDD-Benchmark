# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-enrollment` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-enrollment/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Teams get instance-level **agent pools**; a machine joins a pool by sending one `POST /agent-pools/<pool>/enroll`
with a short-lived enrollment token and receives what it needs to connect as an ordinary inbound agent.
Administrators set each pool's boundaries (ceiling, maintainers, permitted labels, permitted hook destinations);
maintainers run it day to day (labels within the permitted set, tokens, admission hook, agent removal).

Technical approach (details in [research.md](./research.md)): a new package `jenkins.agents.pools` in Jenkins
core. A root object at `/agent-pools` serves the pages, the remote API and — as the only path reachable without
read access — the enrollment endpoint. Enrolled agents are plain `DumbSlave` nodes with an inbound launcher in
exclusive mode; pool membership is recorded authoritatively in the pool's own state. Admission is
reserve → hook (outside locks) → commit, so limits hold under concurrency without one slow hook delaying other
machines. Four CLI commands and exported beans reuse the same model methods, where all access checks live.

## Technical Context

**Language/Version**: Java, at the level set by the Jenkins parent POM (built and tested on JDK 21 and 25);
Jelly for views; SCSS only if a view needs new styling

**Primary Dependencies**: Jenkins core itself — Stapler (URL binding, `@POST`, `Api`/`@Exported`), XStream via
`XmlFile`, `net.sf.json`, args4j (CLI), Spring Security `Authentication`, the JDK HTTP client through
`ProxyConfiguration`, Remoting's existing inbound agent protocols. **No new dependency.**

**Storage**: Files under `$JENKINS_HOME/agent-pools/<pool>/` — `config.xml`, `state.xml`, `stats.xml` (XStream)
and `activity.log` (JSON lines); nodes stay in core's `nodes/` storage. Secrets as `hudson.util.Secret`; token
values as SHA-256 only

**Testing**: JUnit 5 — `@WithJenkins`/`JenkinsRule` functional tests in the `test` module (including
`CLICommandInvoker` and a loopback HTTP server for the hook), plain unit tests in `core`

**Target Platform**: Jenkins controller (the `war`), on any platform core supports; machines enrolling need
only an HTTP client and a JRE

**Project Type**: Feature inside an existing multi-module Maven web application (`core`, `test`, `war`)

**Performance Goals**: SC-002 — 300 simultaneous enrollments in one pool settled within 60 s with no limit
exceeded; SC-003 — p95 enrollment under 0.5 s without a hook, and a 10 s hook for one machine adds no delay to
others; invalid-token requests answered from memory with no disk I/O

**Constraints**: Enrollment body ≤ 16 KB; hook budget 10 s total, ≤ 3 redirects, ≤ 64 KB read; Activity 5,000
entries per pool; tokens ≤ 7 days; remoting protocol and how connection secrets are derived are unchanged;
no inline script in views; switching the feature off must remove every entry point

**Scale/Scope**: Tens of pools, up to a few thousand agents per controller, hundreds enrolling at once; about
25 Java classes, about 12 views, 4 CLI commands, 1 public endpoint

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it defines no principles, so there are no
constitution gates to evaluate and none can be violated. In their place the plan is held to the repository's own
rules and to the spec's protective requirements:

| Gate | Source | Before research | After design |
|---|---|---|---|
| Uses the repository's languages, frameworks, layout and tooling; no new dependency | user instruction, `CONTRIBUTING.md` | PASS | PASS (R1, R22) |
| Code style and lint (spotless, checkstyle, eslint/stylelint) and tests accompany the change | `CONTRIBUTING.md` | PASS | PASS (R25, quickstart) |
| Access rules are enforced on every route, in one place | FR-004, FR-053–FR-055 | PASS | PASS (R4, R5, R21) |
| The only unauthenticated path is the enrollment endpoint, and it defaults closed | FR-022, FR-056 | PASS | PASS (R2, R3, R19) |
| A token holder cannot reach labels or nodes outside the pool | FR-027, FR-028, FR-030 | PASS | PASS with two documented residual risks (R7, R13, R14) |
| The controller makes outbound requests only to administrator-approved destinations | FR-041, FR-043 | PASS | PASS (R15) |
| Token values and hook secrets are not recoverable or disclosed beyond the spec's one exception | FR-013–FR-015, FR-046 | PASS | PASS (R9, R17, R23) |
| Untrusted input is bounded and displayed as plain text | FR-034, FR-035 | PASS | PASS (R10, R11, R17) |

No gate fails, so Complexity Tracking is empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-enrollment/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
│   ├── enrollment-api.md
│   ├── admission-hook.md
│   ├── cli.md
│   ├── remote-api.md
│   └── web-ui.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPools.java                    # root object at /agent-pools: list, create, routing, read/enroll gate
├── AgentPoolsLink.java                # Manage Jenkins link
├── AgentPoolsFeature.java             # feature switch + ExtensionFilter
├── AgentPool.java                     # one pool: settings, access checks, tabs, exported API view
├── AgentPoolSettings.java             # Settings tab object (maintainer-gated): save, test hook, delete
├── AgentPoolTokens.java               # Tokens tab object (maintainer-gated): create, revoke, remove agents
├── AgentPoolAgents.java               # agent actions: disconnect, remove, keep (membership-checked)
├── EnrollmentToken.java               # token record, hashing, status
├── PoolState.java                     # tokens + member registry, reservations, persistence
├── PoolMember.java
├── AgentPoolMembershipProperty.java   # NodeProperty display copy on the agent
├── EnrollmentEndpoint.java            # POST …/enroll handler + crumb exclusion for that exact path
├── EnrollmentRequest.java             # bounded, type-checked parsing
├── EnrollmentService.java             # reserve → hook → commit
├── EnrollmentRefusal.java             # status + machine code + message
├── AgentNames.java                    # name resolution, normalisation, label-collision check
├── PermittedLabels.java               # label well-formedness + permitted matcher
├── HookDestinations.java              # origin parsing + permitted matcher
├── AdmissionHookClient.java           # outbound call: redirects, time and size limits, secret rules
├── HookDecision.java
├── BootstrapSnippets.java             # four snippets, token or placeholder
├── PoolActivity.java                  # bounded log, summaries, redacted views
├── ActivityEntry.java
├── PoolStatistics.java                # hourly counters + 24 h utilization samples
├── AgentPoolMaintenance.java          # periodic: retention, default-token rotation, purge, sampling
├── AgentPoolListeners.java            # node deleted elsewhere; first build on a member
├── ListAgentPoolsCommand.java
├── CreateEnrollmentTokenCommand.java
├── RevokeEnrollmentTokenCommand.java
└── RemovePoolAgentCommand.java

core/src/main/resources/jenkins/agents/pools/
├── Messages.properties
├── AgentPools/            index.jelly, new.jelly, help.jelly (+ .properties)
├── AgentPool/             index.jelly (Overview), agents.jelly, bootstrap.jelly, activity.jelly,
│                          tabs.jelly, sidepanel.jelly (+ .properties)
├── AgentPoolTokens/       index.jelly, created.jelly
├── AgentPoolSettings/     index.jelly, testHookResult.jelly, help-*.html
├── AgentPoolMembershipProperty/   summary view shown on the node page
└── BootstrapSnippets/     cloud-init, DaemonSet, systemd and Windows-service templates

core/src/main/resources/hudson/model/ComputerSet/index.jelly   # add the Agent Pools link (edited)

core/src/test/java/jenkins/agents/pools/        # unit tests: names, labels, destinations, tokens, parsing
test/src/test/java/jenkins/agents/pools/        # functional tests: enrollment, concurrency, access on every
                                                # route, hook, tokens, bootstrap, retention, CLI, remote API,
                                                # feature switch
```

**Structure Decision**: The feature is added to the existing `core` module in one new package,
`jenkins.agents.pools`, beside the existing agent code in `jenkins.agents`, with views and messages in the
matching resources directory and tests split between `core` (unit) and `test` (functional), exactly as the rest
of Jenkins core is laid out. The only existing file edited is the Nodes page view, for the link. No new module,
no front-end bundle and no change to `war` are planned.

## Design summary

### Request flow for enrollment

1. `AgentPools.getTarget()` lets the request through without read access only because it is a `POST` to
   exactly `/agent-pools/<name>/enroll`; the crumb exclusion matches the same path.
2. `EnrollmentRequest` reads at most 16 KB and type-checks every member → `400`.
3. Token read from `Authorization: Bearer` only; hashed; looked up in that pool → uniform `401`.
4. Controller address and transport available → `503`.
5. **Reserve** under the pool lock: token usable, place available (not needed for a returning member) → `409`.
6. **Hook**, outside all locks, if configured and its origin is currently permitted → `403` / `503`.
7. **Commit** under the commit lock: re-validate pool and token; resolve and check the name; compute labels and
   executors; `addNodeIfAbsent` or `replaceNode`; update registry and token use; save; append Activity.
8. Any failure after step 5 releases the reservation and leaves nodes, tokens and registry untouched.

### Decisions on a name that already exists (FR-027)

| Existing node | Result |
|---|---|
| none | new member (needs a free place) |
| member of the token's pool, offline | refreshed in place (no free place needed) |
| member of pool A, offline, A allows moves to the token's pool | moved (needs a free place); recorded in both pools |
| member of any pool, currently connected | `409 name_unavailable` |
| anything else — other pool without consent, hand-made node, cloud node, built-in node | `409 name_unavailable`; node untouched; nothing disclosed |

"Member" always means the pool's registry says so (R7); the node's own property is never trusted for this.

### Where each access rule is enforced

| Rule | Enforcement point |
|---|---|
| Read for all pages and API | `AgentPools.getTarget()` |
| Admin-only create / delete / boundary fields | `AgentPools.createPool`, `AgentPool.delete`, `AgentPool.applySettings` (compares admin fields) |
| Maintainer-only tabs and actions | `AgentPool.getTokens()` / `getSettings()` and each model method (`createToken`, `revokeToken`, `testHook`, …) |
| Agent actions scoped to members | `AgentPool.requireMember(name)` before any node operation |
| Redaction | exported/view getters on `AgentPool`, `ActivityEntry` view types |
| Forgery protection | `@POST` / `@RequirePOST` on every action; crumb filter everywhere except the enroll path |

CLI commands call the same model methods, so they inherit the same checks.

### Delivery order (input for `/speckit-tasks`)

1. Foundations: feature switch, `AgentPools`/`AgentPool` with persistence and access checks, permitted-label and
   destination matchers, Activity.
2. P1: tokens (Story 3); pool create/edit/delete and Settings (Story 2); enrollment without hook (Story 1).
3. P2: label computation from reports (Story 5); returning machines and moves (Story 6); Bootstrap and
   default-token rotation (Story 4).
4. P3: admission hook and Test hook (Story 7); Overview, Agents and statistics (Story 8); retention and agent
   actions (Story 9); CLI and remote API (Story 10).
5. In-product documentation (FR-057) and the concurrency and negative test suites.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
