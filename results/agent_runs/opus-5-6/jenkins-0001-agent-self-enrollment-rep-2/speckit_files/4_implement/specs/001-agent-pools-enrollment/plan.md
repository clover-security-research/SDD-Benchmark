# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pools-enrollment` | **Date**: 2026-12-25 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-enrollment/spec.md`

## Summary

Administrators create agent pools; maintainers run them without Administer; machines join a pool with a short-lived token and then connect as ordinary inbound WebSocket agents.

The feature is built into Jenkins core as one new package, `jenkins.agents.pools`, with no new dependency:

- **Agents** are plain `DumbSlave` nodes with `JNLPLauncher` and `Mode.EXCLUSIVE`. The remoting and connection code is untouched.
- **Membership** lives in a registry under `$JENKINS_HOME/agent-pools/`, not on the node, so node configuration, copying and `config.xml` cannot forge or alter it.
- **Enrollment** is served by a narrow `HttpServletFilter` plus `CrumbExclusion` for exactly `POST /agent-pools/<pool>/enroll`. It is asynchronous: claim use, slot and name → call hook with no lock held → recheck and commit.
- **Hook calls** use a dedicated bounded executor and a client that connects only to an address it has already checked.
- **UI and API** follow the existing `CloudSet`/`CloudsLink` pattern: a `RootAction` and a `ManagementLink` sharing one URL name.

Decisions and rejected alternatives are in [research.md](research.md).

## Technical Context

**Language/Version**: Java 21 bytecode baseline (built and tested on JDK 21 and 25); Jelly views; POSIX shell and PowerShell 5.1 for snippets

**Primary Dependencies**: Existing core only: Stapler, Jakarta Servlet (async), Remoting, XStream (`XmlFile`), args4j, `java.net.http`. No new library or plugin

**Storage**: Files under `$JENKINS_HOME/agent-pools/<pool>/` (see [data-model.md](data-model.md)); nodes stay in `$JENKINS_HOME/nodes/`

**Testing**: JUnit 5; unit tests in `core/src/test/java`, functional tests in `test/src/test/java` with `JenkinsRule`, `InboundAgentExtension`, `JenkinsSessionExtension` for restarts

**Target Platform**: Jenkins controller on Linux and Windows; agents on Linux, Windows, Kubernetes

**Project Type**: Feature inside an existing multi-module Maven web application

**Performance Goals**: 300 simultaneous enrollments in one pool in ≤ 60 s on 8 vCPU; p95 ≤ 500 ms without a hook under normal load (FR-063)

**Constraints**: No servlet thread or lock held during a hook call; hook total ≤ 10 s; body ≤ 64 KB; every token expires in ≤ 7 days; no secrets in logs, URLs, Activity or metrics

**Scale/Scope**: Pools of hundreds of agents, tens of pools, 5,000 Activity entries per pool; about 35 Java classes (4 of them CLI commands), 14 Jelly views, 4 snippets

No NEEDS CLARIFICATION items remain.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is the unfilled template, so it defines no gates. These gates come from `CONTRIBUTING.md`, the PR template and existing core conventions instead.

| Gate | Before research | After design |
|---|---|---|
| Reuse core extension points; no new dependency | Pass | Pass: new code hangs off existing extension points; two small edits to existing core classes |
| No public API added by accident | Pass | Pass: everything is `@Restricted(NoExternalUse.class)`, except the JMX attributes in [contracts/metrics.md](contracts/metrics.md) |
| Server-side permission checks; `@POST`/`@RequirePOST` on every state change | Pass | Pass: one authorization class used by UI, CLI and API ([contracts/web-ui.md](contracts/web-ui.md)) |
| Secrets stored as `Secret` or hash; Jelly `escape-by-default`; no inline script | Pass | Pass |
| Text localizable through `Messages.properties` and view `.properties` | Pass | Pass (English only; translations follow the usual process). API error codes are not localized |
| Automated tests for each behavior; Spotless, Checkstyle, SpotBugs clean | Pass | Pass: test map below |
| Existing nodes, agents and URLs unchanged | Pass | Pass: with no pools, only links and an empty page appear |

No unjustified violations. Custom code that might look avoidable is listed under Complexity Tracking.

## Design Overview

### Enrollment pipeline

```text
servlet thread   match exact path → authenticate token → startAsync → read ≤ 64 KB body
enroll executor  parse/validate → resolve name → CLAIM (pool lock): name, token use, slot
hook executor    only if a hook is set: POST, ≤ 10 s total, no locks held
enroll executor  COMMIT (pool lock): recheck pool, token, name, ceiling, limits
                 → write member record → add or replace node → Activity → respond
any failure      release every claim, record refusal, JSON error
```

- **Authentication first.** Nothing about the pool, and no body parsing, precedes the token check. It runs again at claim time under the lock.
- **Claims** are counted under the pool lock, so ceilings and token uses cannot be exceeded. Token use is written to disk before the hook is called.
- **Commit** holds the pool lock while adding the node, so pool deletion and token revocation are ordered strictly before or after it.
- **Moves** lock both pools in name order.
- **Async timeout** (30 s) and commit race on one atomic state, so a timed-out request never leaves an agent.

### Lock order

`pool lock(s), by name` → `Queue lock` (taken inside `Nodes`). `NodeListener` callbacks can run while the Queue lock is held (`Nodes.setNodes`), so listeners **must never take a pool lock**. They update concurrent maps and hand disk work to the maintenance executor.

### Permission model

`PoolAccess` answers three questions: can read (Overall/Read), can maintain (maintainer or Administer), can administer. Every web method, CLI command, exported getter and view uses it. Maintainers get no Jenkins `Permission`, so nothing outside the pool changes.

### Background work

`AgentPoolMaintenance`, a `PeriodicWork` running each minute and once at startup, does token rotation and purge, retention, utilization sampling, reconciliation of members with nodes, and resumption of interrupted pool deletions.

### Feature flag

With `jenkins.agentpools.enabled=false`, an `ExtensionFilter` drops the root action, management link, filter, crumb exclusion, CLI commands and maintenance work. The registry and its `NodeListener` stay loaded so membership remains accurate if the feature is re-enabled. The flag is read at startup.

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
│   ├── web-ui.md
│   ├── rest-api.md
│   ├── cli.md
│   ├── bootstrap-snippets.md
│   └── metrics.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPoolSet.java              # RootAction "agent-pools": list, create, getDynamic
├── AgentPoolsLink.java            # ManagementLink, requires Overall/Read
├── AgentPoolsViewLink.java        # link in the dashboard side panel
├── AgentPool.java                 # one pool: settings, tabs, web methods, exported API
├── PoolSettings.java, FieldException.java   # validated settings, refusal of one field
├── PoolAgent.java                 # a member as pages and the API show it
├── PoolText.java, PoolClock.java  # cleaning untrusted text; time, replaceable in tests
├── AgentPoolRegistry.java         # loads/saves pools, membership lookup, name reservations
├── AgentPoolNodeListener.java     # node deleted/renamed/replaced → registry
├── AgentPoolMaintenance.java      # PeriodicWork
├── AgentPoolsFeature.java         # flag + ExtensionFilter + marker interface
├── PoolAccess.java                # all authorization decisions
├── PoolMaintainer.java            # USER or GROUP + sid
├── PoolMember.java                # membership record
├── PoolUtilization.java           # 24 h of 5-minute buckets
├── LabelPolicy.java               # atom validation, patterns, os/arch names
├── AgentNamePolicy.java           # normalisation, reserved names, FR-030 conflicts
├── JobLabelIndex.java             # cached label atoms used by jobs
├── ActivityLog.java, ActivityEntry.java
├── StrictJson.java                # bounded JSON reader/writer for untrusted data
├── AgentPoolMetrics.java, AgentPoolMXBean.java, AgentPoolsMXBean.java
├── token/EnrollmentToken.java, token/TokenStore.java
├── enroll/EnrollmentFilter.java   # HttpServletFilter + CrumbExclusion, one path matcher
├── enroll/EnrollmentService.java  # claim, commit, release
├── enroll/EnrollmentRequest.java, enroll/EnrollmentException.java
├── hook/AdmissionHook.java, hook/HookClient.java, hook/HookDestination.java
├── hook/PinnedHttpExchange.java, hook/AddressPolicy.java
├── hook/HookResponse.java, hook/HookException.java, hook/Deadline.java
└── bootstrap/BootstrapSnippets.java

core/src/main/java/hudson/cli/
├── ListAgentPoolsCommand.java
├── CreateEnrollmentTokenCommand.java
├── RevokeEnrollmentTokenCommand.java
└── RemovePoolAgentCommand.java

core/src/main/java/hudson/model/Slave.java            # JnlpJar also serves the bundled winsw.exe
core/src/main/resources/hudson/model/ComputerSet/index.jelly   # link to Agent Pools

core/src/main/resources/jenkins/agents/pools/
├── Messages.properties
├── AgentPoolSet/{index,new,_api}.jelly
├── AgentPool/{index,agents,tokens,tokenCreated,bootstrap,activity,settings,hookResult,delete}.jelly
├── AgentPool/help-*.html
└── bootstrap/{cloud-init.yaml,daemonset.yaml,systemd.sh,windows.ps1,agent-loop.sh,agent-loop.ps1,agent-pool.service}

core/src/test/java/jenkins/agents/pools/     # unit tests
test/src/test/java/jenkins/agents/pools/     # functional, security and load tests
test/src/test/java/hudson/cli/               # one test class per command
docs/agent-pools.adoc                        # FR-062 documentation
test/pom.xml                                 # Pipeline plugins, test scope only
```

**Structure Decision**: Keep the feature in the existing `core` and `test` modules, beside `jenkins.agents.CloudSet`, which it resembles. CLI commands go in `hudson.cli` with the others. No JavaScript bundle is needed: tabs are server-rendered links, copying uses `l:copyButton`, and confirmations use existing layout tags.

### Suggested delivery order

1. Pool model, storage, access rules, feature flag, list/create/settings pages.
2. Tokens and the enrollment endpoint for new and returning machines (US1, US5), with name and label policy (US4). These ship together: without the policies the endpoint is unsafe.
3. Maintainer actions (US2) and Bootstrap (US3).
4. Hook (US6), then load testing (US7).
5. Overview and utilization, retention, Activity views, metrics (US8, US9).
6. CLI, API completion and documentation (US10).

### Test map

| Area | Tests |
|---|---|
| Name, label, JSON, address and destination rules | Unit, parameterized with hostile input |
| Claim/commit concurrency: single-use token × 50; ceiling 300 × 350 requests | Functional |
| Races: revoke, expire, delete, lower ceiling or narrow labels while the hook is blocked | Functional, latch-controlled hook |
| FR-050 matrix: each action and field × 4 roles × UI, API, CLI | Functional, table-driven |
| Takeover: manual node, connected agent, other pool, case variants, copied node, edited `config.xml` | Functional |
| Hook: timeout, slow drip, redirects, HTTPS downgrade, blocked address, DNS answer changes, proxy, oversized or invalid body | Unit and functional |
| Crumb/login exemption: near-miss paths, encoded and doubled slashes, other methods | Functional |
| Restart: retention clock, overdue rotation, interrupted deletion, claimed uses | `JenkinsSessionExtension` |
| No secret in logs, Activity, API, `config.xml`, hook request | Functional, scan for known values |
| Snippets: syntax, no secret in arguments, response parsing, reboot and re-enroll | Functional on Linux; Windows on the Windows CI agent |
| Load, FR-063/064 | `AgentPoolLoadTest`, tagged and run on reference hardware, not on every build |

## Risks and follow-ups

| Risk | Handling |
|---|---|
| A name stays usable after an agent is removed, because the inbound secret depends only on the name (accepted in the spec) | Documented for administrators and shown beside *Revoke* and *Remove*; needs security review before release |
| Label used only inside a Jenkinsfile, on no node, cloud, pool, job setting or queued item, cannot be known, so a machine could take it as its **name** | Queued items are also checked. Settings and docs recommend *permitted agent names*, which closes the gap. **SC-005 holds fully only when that is set**; reviewers should decide whether to make it mandatory |
| Asynchronous servlet use is new to core's own request handling | Filters and Stapler already declare `async-supported`. If a container reports no async support, respond 503 `overloaded` rather than block; covered by a test |
| Security-realm plugins may intercept `Bearer` headers before our filter | Core's Basic filter ignores them. Documented; error body tells the cases apart |
| **Needs a decision: permitted agent names optional or mandatory.** They are optional; the Settings tab shows a warning while they are empty, and the documentation recommends them for every pool | Making them mandatory would close the Jenkinsfile gap above for every pool, at the price of one more field when a pool is created |
| **Needs a decision: reuse of secrets.** A machine that enrolled as `x` can connect again whenever an inbound agent `x` exists, including in another pool or created by hand | Shown on the Agents and Tokens tabs and documented. A real fix needs a secret per agent instead of per name, which changes inbound agents outside this feature |
| Every enrollment syncs three small files one after the other under the pool lock, so throughput depends on the disk | On a shared, heavily loaded disk p95 at normal load missed 500 ms in four of six runs; with `JENKINS_HOME` in memory it was 15–26 ms. 300 at once always finished within 13 s. T078 stays open until this is measured on the reference hardware. If it misses there, move `Node.save` out of the lock (R5) |
| The Windows snippet has not run on Windows | It parses, and its loop enrolled, restarted, re-enrolled and stopped correctly in PowerShell on Linux. The service, ACL and virtual account parts are untested; `BootstrapScriptTest.windows` runs the loop on the Windows CI agent |
| Two PRD design inputs are not followed (node property, retention strategy) | See research R1 and R9 |

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `PinnedHttpExchange`, a small HTTP/1.1 client for direct hook calls | FR-045 judges the address actually contacted | `java.net.http.HttpClient` resolves the host itself and exposes neither a resolver nor the peer address, so DNS can change between check and connect |
| `StrictJson` | Machine and hook input is hostile; needs depth, size and duplicate-key limits and strings preserved exactly | json-lib, core's only JSON library, merges duplicate keys, accepts text that is not JSON, and overflows the stack on deeply nested input |
| Separate membership registry | FR-052 | A `NodeProperty` can be copied or posted in `config.xml` by anyone with Agent/Configure |
| Two executors | FR-064 | Sharing servlet or `Timer` threads lets slow hooks stall Jenkins |

## Deviations found during implementation

| Planned | Built | Why |
|---|---|---|
| The approval step is a package-private interface that tests can block in (T030) | `EnrollmentService` calls `AdmissionHook` directly; tests block in a stub HTTP service | The interface would have had one implementation, and the stub also covers the HTTP part |
| Root action puts a link in the dashboard side panel | `AgentPoolsViewLink`, a `TransientViewActionFactory` | Core now shows root actions in the header menu only |
| Multi-line settings use `f:textarea` | Plain `textarea` in `f:possibleReadOnlyField` | `f:textarea` does not pass on `aria-label` |
| Pipeline is covered by existing test dependencies | Three Pipeline plugins added to `test/pom.xml`, in versions that support this core | None was present |
