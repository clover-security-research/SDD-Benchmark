# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pool-enrollment` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pool-enrollment/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add **agent pools** to Jenkins core. A pool is a named set of build-agent slots with labels, an executor default, a retention time, an agent ceiling, maintainers and an optional admission hook. A machine enrolls by sending one HTTPS `POST` to the pool's enrollment address with a bearer enrollment token. Jenkins checks the token, the ceiling and the hook, then creates or updates a regular Jenkins agent (`hudson.slaves.DumbSlave`) that connects over the existing inbound WebSocket agent protocol.

Technical approach, from the research in [research.md](research.md):

- Ship in `core` under a new package `jenkins.pools`. No plugin (FR-049). An instance switch disables the feature (FR-050).
- Pool and token state lives in a per-pool XML file (`config.xml`). Tokens are stored only as HMAC-SHA256 digests. The Activity log is an append-only JSON Lines file that is compacted to the newest 5,000 entries.
- A pool agent is an ordinary `DumbSlave`. Its pool membership, enrolling token reference, keep flag and reported facts live in one `NodeProperty` (`PoolAgentProperty`). There is no second index of pool membership.
- Enrollment runs in three steps. (A) A short critical section under one global lock checks the token, ceiling and name, then reserves a slot. (B) The admission hook is called with no lock held, so a slow hook never delays another machine. (C) The critical section runs again, re-checks everything, and commits the agent, token use and Activity entry. This keeps single-use tokens and the ceiling exact under concurrency (SC-004, FR-030).
- The connection secret is rotated on every enrollment (FR-024). Whether the existing agent-secret check can be made per-agent without a core change is the main open technical risk. It is spiked first (research R-03).

## Technical Context

**Language/Version**: Java 21 (CI runs JDK 21 and 25, per `Jenkinsfile`); Jelly for views; JavaScript only where existing Jenkins UI components need it.

**Primary Dependencies**: Jenkins core APIs only: `hudson.model.Node`, `hudson.slaves.DumbSlave`, `hudson.slaves.JNLPLauncher` (WebSocket mode), `jenkins.slaves.JnlpAgentReceiver` (secret database), `hudson.model.AsyncPeriodicWork`, `hudson.slaves.ComputerListener`, `hudson.security.csrf.CrumbExclusion`, `hudson.util.Secret`, `org.kohsuke.HMACConfidentialKey`, and the JDK `java.net.http.HttpClient` for the hook. No new third-party library is planned. The JSON library is confirmed in R-06.

**Storage**: Files under `$JENKINS_HOME/agent-pools/<pool-name>/`: `config.xml` (pool and token state, written with `XmlFile`/`Saveable`), `activity.jsonl` (Activity log). Agent nodes stay in the existing `nodes/` directory.

**Testing**: JUnit 5 with the Jenkins test harness (`@WithJenkins`/`JenkinsRule`, as used in `core/src/test`), plus `MockWebServer`-style local HTTP servers for the hook. Real-agent check modelled on `core/src/test/java/hudson/slaves/JNLPLauncherRealTest.java`.

**Target Platform**: Jenkins controller on Linux, Windows and macOS. Agents on Linux, Windows and macOS, as the spec requires.

**Project Type**: Library/web-service feature inside an existing Java web application (Jenkins core). Adds an HTTP enrollment endpoint, admin and maintainer web pages, a structured-data API and CLI commands.

**Performance Goals**: SC-003 enrollment without hook p95 under 500 ms. SC-002 300 concurrent enrollments all complete within 60 s and none fails because of another. The Activity log read stays fast at 5,000 entries.

**Constraints**: No token value in logs, Activity, data responses or CLI output after creation (FR-011, FR-044, FR-048, SC-008). Hook timeout 10 s including redirects (FR-033, FR-034). Hook receives no enrollment token (FR-032). Single-use and ceiling limits are never exceeded under concurrency (SC-004). Config changes take effect without restart (FR-008). The feature is absent when disabled (FR-050).

**Scale/Scope**: Up to a few hundred agents per pool, a few pools per instance, 300 simultaneous enrollments in the burst case. Tokens: a handful per pool at a time.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: it has only `[PRINCIPLE_*]` placeholders and no ratified principles. No constitution gate can be evaluated, so none fails. Repository conventions from `CONTRIBUTING.md` and the existing core code apply instead. This is recorded as the planning decision D-00 in research.md.

**Result**: PASS (no ratified principles to check). Re-check after Phase 1: unchanged, see the end of this section.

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
│   └── cli-and-data-api.md
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/pools/
├── AgentPools.java              # Root action /agent-pools (list), feature switch, global lock, create/delete
├── AgentPool.java               # Pool model: config, maintainers, ceiling, labels, hook; Saveable XML
├── EnrollmentToken.java         # Token record: HMAC digest, prefix, note, creator, expiry, max uses, uses, revoked
├── EnrollmentService.java       # Enrollment algorithm (reserve -> hook -> commit), error model
├── EnrollmentAction.java        # UnprotectedRootAction: POST /agent-pool-enroll/{pool} (bearer auth)
├── EnrollmentCrumbExclusion.java# CrumbExclusion for the enrollment path only
├── PoolAgentProperty.java       # NodeProperty on DumbSlave: pool name, enrolling token id, secret generation, keep, facts
├── AdmissionHookClient.java     # HTTP call to the hook (10 s, redirects, shared secret, response validation)
├── ActivityLog.java             # Append-only JSON Lines per pool, compaction to 5,000
├── PoolMaintenanceWork.java     # AsyncPeriodicWork: default-token rotation, retention removal of offline agents
├── PoolAgentComputerListener.java # ComputerListener: last online/offline timestamps for retention
├── PoolNames.java               # Pool-name and agent-name validation/normalisation
└── package-info.java            # @Restricted / @NonNullByDefault as used by neighbouring packages

core/src/main/java/hudson/cli/
├── ListAgentPoolsCommand.java
├── CreateAgentPoolTokenCommand.java
├── RevokeAgentPoolTokenCommand.java
└── RemoveAgentPoolAgentCommand.java

core/src/main/resources/jenkins/pools/
├── AgentPools/index.jelly       # Pool list (Jenkins.READ)
├── AgentPool/overview.jelly     # Tabs: Overview, Agents, Tokens, Bootstrap, Activity, Settings
├── AgentPool/agents.jelly
├── AgentPool/tokens.jelly
├── AgentPool/bootstrap.jelly
├── AgentPool/activity.jelly
├── AgentPool/settings.jelly
└── AgentPools/Messages.properties (+ localized files only via the existing translation tool)

core/src/test/java/jenkins/pools/
├── PoolNamesTest.java           # Name normalisation
├── EnrollmentTokenTest.java     # Digest, expiry, uses, prefix
├── EnrollmentServiceTest.java   # Ordering of checks, reservations, returning/moving agents
├── EnrollmentConcurrencyTest.java # Single-use race; ceiling race; 300-way burst
├── AdmissionHookClientTest.java # allow/refuse, timeout, redirect, invalid answer, secret not logged
├── ActivityLogTest.java         # Compaction at 5,000; no token values
├── EnrollmentActionTest.java    # HTTP contract: status codes, error bodies, unknown pool vs bad token
├── AgentPoolPermissionsTest.java# Maintainer vs non-maintainer vs admin vs read-only
├── PoolMaintenanceWorkTest.java # Default-token rotation, retention removal, Keep flag
└── AgentPoolRealAgentTest.java  # Real inbound agent connects after enrollment (same style as JNLPLauncherRealTest)
```

**Structure Decision**: Single Maven module, `core`, following the existing layout: domain/service classes in a feature package (`jenkins.pools`, parallel to `jenkins.slaves` and `jenkins.agents`), CLI commands in `hudson.cli`, Jelly views in `src/main/resources` next to their classes, tests mirroring the main package. The only expected change outside `jenkins.pools`, `hudson.cli` and resources is a small, optional delegation hook in `jenkins.slaves.JnlpAgentReceiver` if spike R-03 shows the secret check cannot be made per agent without one. This is the one deliberate core touch, and it is flagged in Complexity Tracking.

## Design Decisions (summary; details in research.md)

| # | Area | Decision |
|---|------|----------|
| D-01 | Token storage | HMAC-SHA256 digest with a `HMACConfidentialKey`; prefix of 6 chars kept for display. Full value shown once. |
| D-02 | Token lookup | Lookup by digest over the pool's (small) token list, compared with `MessageDigest.isEqual`. |
| D-03 | Concurrency | One global `ReentrantLock` in `AgentPools` for the reserve and commit sections. The hook runs outside the lock. Reservations count toward uses and ceiling. |
| D-04 | Agent type | `DumbSlave` with `JNLPLauncher` in WebSocket mode; pool data in `PoolAgentProperty`. |
| D-05 | Connection secret | Rotated per enrollment via a per-agent generation (R-03 decides the mechanism). |
| D-06 | Endpoint | `POST /agent-pool-enroll/{pool}`, `UnprotectedRootAction`, bearer token, `@RequirePOST`, crumb-exempt by `CrumbExclusion` for that path only. |
| D-07 | Unknown pool vs bad token | Identical 401 `unauthorised` body and timing shape; no pool-existence leak. |
| D-08 | Name normalisation | Allowed characters `A-Za-z0-9-`, other characters become `-`; length 1 to 63; empty result falls back to generated name. |
| D-09 | Bootstrap snippet for read-only users | Bootstrap tab is viewable by read users (FR-040), but the default token is shown only to maintainers and administrators. Read-only users see `<token>` placeholders. |
| D-10 | Maintainer check | Maintainer = user id or group name in `Authentication` authorities; administrators (`Jenkins.ADMINISTER`) bypass. |
| D-11 | Agent actions | Pool-maintainer check AND the existing agent permission (`Computer.DISCONNECT`/`DELETE`) both required (FR-043). |
| D-12 | Activity log | Append-only JSON Lines; compaction to newest 5,000 when size passes 5,500 lines; typed fields only, so token values cannot be written. |
| D-13 | Retention | `PoolMaintenanceWork` every minute: remove agents offline longer than retention and not `keep`. Offline time from `ComputerListener`. |
| D-14 | Default token | 7-day token, `maxUses` = ceiling, rotated when less than 1 day remains; old default stays valid to its own expiry. |
| D-15 | Hook failure default | Refuse (503 `service_unavailable`) unless the pool says allow. |
| D-16 | Feature switch | System property `jenkins.agentPools.enabled` (default true). When false, no pages, no endpoint, no CLI commands, no maintenance work. |

## Constitution Check (re-check after Phase 1)

No ratified constitution: nothing to re-check. The design adds one new package and one optional core hook. Both are justified in Complexity Tracking below.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. Deliberate complexity, recorded for review:

| Item | Why Needed | Simpler Alternative Rejected Because |
|------|------------|-------------------------------------|
| Global enrollment lock with a hook call outside it | Exact single-use and ceiling enforcement under concurrency (SC-004) while keeping slow hooks from blocking others (FR-030) | A lock held across the hook call would serialise all enrollments behind the slowest hook (violates SC-002). Per-pool locks need ordered multi-lock acquisition for moves between pools (FR-025). |
| Reservation before hook, commit after hook | Prevents two machines from using the last slot while the hook is pending | Commit-only checks would let concurrent enrollments exceed the ceiling or a single-use token. |
| Per-agent rotating connection secret (possible small core change in the secret database) | FR-024: the previous secret must stop working on re-enrollment. The current secret is derived from the name only | Keeping the name-derived secret does not meet FR-024. Only a new "rotate on enroll" secret does. |
| Separate Activity file (JSON Lines) instead of XML | Activity is written on every enrollment and read by range. Rewriting a 5,000-entry XML file on each write is wasteful | Storing Activity in `config.xml` would rewrite the whole pool config on every enrollment, and would risk token state. |
