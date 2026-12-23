# Implementation Plan: Agent Pools & Self-Enrollment

**Branch**: `001-agent-pool-enrollment` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pool-enrollment/spec.md`

## Summary

Add instance-wide agent pools to Jenkins core. Persist pool settings, scoped enrollment-token metadata, and bounded activity records; attach pool membership to ordinary inbound `Slave` nodes; expose pool management through Jenkins UI, Stapler JSON API, and CLI; and add a token-authenticated enrollment POST that provisions or refreshes an inbound WebSocket agent. A per-pool service serializes only the final token-use, capacity, membership, and node update transition. Admission HTTP requests run independently with a 10-second timeout before that transition.

## Technical Context

**Language/Version**: Java 21, following this checkout's Jenkins Maven/CI baseline.

**Primary Dependencies**: Jenkins core APIs and extension points (Stapler, Jelly, XStream/`XmlFile`, `GlobalConfiguration`, `Node`, `Slave`, `JNLPLauncher`, CLI, permissions, and `jenkins.util.Timer`). Use the Micrometer dependency family already present in `core/pom.xml`; add no unrelated framework.

**Storage**: Jenkins home XML persistence. Pool and token configuration in an instance-level `GlobalConfiguration`; bounded activity in per-pool `XmlFile` stores; membership and latest enrollment facts in a persisted `NodeProperty` on the existing agent node. Store only a keyed digest and display prefix for enrollment secrets.

**Testing**: Maven/JUnit 5 with Jenkins test harness (`JenkinsRule`), primarily `test/src/test/java`; focused unit tests alongside core code where suitable.

**Target Platform**: Jenkins controller and inbound agents supported by this checkout; controller Java baseline as above; Linux and Windows agent bootstrap examples.

**Project Type**: Jenkins core feature spanning Java backend, Stapler/Jelly UI and JSON API, CLI extensions, and tests.

**Performance Goals**: Preserve the specified targets: 300 simultaneous enrollments into one pool within 60 seconds on the reference controller; 95% of no-hook enrollments under 500 ms; no slow admission request blocks unrelated enrollments; enrollment-to-online-and-build-ready target under 60 seconds.

**Constraints**: No Jenkins user session for enrollment; only the enrollment POST is unauthenticated and crumb-exempt; no token in URL or logs; hook calls time out after 10 seconds and execute outside global/node/queue locks; pool capacity and token uses are checked and committed atomically; managed agents remain ordinary Jenkins inbound WebSocket agents; setting changes take effect without restart; feature can be disabled with `-Djenkins.agents.pools.disabled=true`.

**Scale/Scope**: Instance-wide pools, one controller, up to the administrator-set per-pool agent ceiling, 5,000 retained activity events per pool. Folder-scoped pools, identity-provider enrollment, autoscaling, and build concurrency quotas are out of scope.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the unfilled Spec Kit template placeholders. It defines no ratified principles, constraints, or governance gates. **Gate result: no constitution requirements are available to evaluate; no violations can be identified from this file.** Apply the repository's observed Jenkins conventions: core-owned features live under `core/src/main/java` and `core/src/main/resources`, tests use Maven/Jenkins test harness, public operations use Jenkins permissions and Stapler conventions, and agents use the existing `Node` lifecycle.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pool-enrollment/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── enrollment-api.md
```

`tasks.md` is intentionally left for the separate Spec Kit tasks step.

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPoolConfiguration.java       # instance registry and persisted pool configuration
├── AgentPool.java                    # pool settings, maintainer checks, token operations
├── AgentPoolEnrollment.java          # validation, hook, atomic admission and node update
├── AgentPoolEnrollmentAction.java    # enrollment endpoint and management/API action
├── AgentPoolMembership.java          # persisted NodeProperty on ordinary inbound agents
├── AgentPoolActivity.java            # bounded event model and per-pool persistence
├── AgentPoolUtilization.java         # retained 24-hour pool utilization samples
├── AgentPoolRetentionWork.java       # offline retention and default-token rotation
├── AgentPoolMetrics.java             # enrollment/admission meters
└── cli/                              # pool/token/agent CLICommand extensions

core/src/main/resources/jenkins/agents/pools/
├── *.jelly                            # overview, agents, tokens, bootstrap, activity, settings
└── *.properties                       # localized UI labels and messages

test/src/test/java/jenkins/agents/pools/
└── *Test.java                         # service, persistence, API, CLI, UI and concurrency coverage
```

**Structure Decision**: Implement in Jenkins core, not a separate module or plugin. The feature must create standard Jenkins agents, integrate controller navigation and CLI, and use core permissions and persistence. `AgentPoolConfiguration` is the live instance registry; `AgentPoolMembership` augments standard nodes without replacing the node/build-history model. The precise class split may follow nearby core conventions during implementation while preserving these ownership boundaries.

## Design Decisions

- Create new machines as ordinary inbound `Slave` nodes with `JNLPLauncher` configured for WebSocket and the selected work directory. Re-enrollment updates the existing pool-owned node; before calling `Jenkins.addNode`, explicitly reject an existing same-name node without pool membership because `addNode` replaces a node of the same name.
- Store pool ownership, token ID, enrollment time, latest reported facts, and the keep-offline flag in a `NodeProperty`. Persist pool/token settings in a `GlobalConfiguration`; persist each pool's 5,000-event ring separately so event growth does not rewrite all pools on every event.
- Represent maintainers as stable Jenkins user/group identifiers and centralize administrator-or-maintainer authorization in the pool service. All UI, Stapler API, and CLI operations call the same permission checks. The pool list is visible to `Overall/Read`; token data and mutations require pool-management authorization. The navigation link is visible at the Jenkins read level so delegated maintainers can reach it.
- Generate high-entropy random tokens, store a keyed digest using Jenkins' controller-secret facilities, compare digests in constant time, and return the full token only from its create/rotate response. Never place credentials in URLs, rendered non-maintainer responses, or logs.
- For enrollment, parse and validate input and authenticate without consuming capacity; call the optional admission service with a bounded request outside locks; then re-check token validity, name ownership, use limit, and pool capacity during a short commit. Protect pool capacity/token state with per-pool locks, same-name Jenkins node updates with a keyed node-name lock, and acquire source/destination pool locks in deterministic order for moves. Re-enrollment of the same pool node does not consume an additional slot. A cross-pool move is logged in both pools.
- Make the enrollment action public only for its POST operation. Require an explicit bearer token, `@RequirePOST`, strict request-size/input limits, and a `CrumbExclusion` limited to the enrollment path. All management routes remain authenticated and authorization-checked. Do not weaken existing inbound agent connection rules.
- Configure hook requests with a 10-second timeout and redirect support. Do not forward the configured shared-secret header to a different origin or across an HTTPS-to-HTTP downgrade. Record bounded outcome, response status/latency, and only the first 2 KB of a failed/unreadable response.
- Expose read views through Jenkins' Stapler-exported JSON API with permission-filtered fields; expose required list/token/agent operations as authenticated `CLICommand` extensions that invoke the same service methods. Keep UI pages in core Jelly resources, linking managed agents to their ordinary node pages.
- The source tree has Micrometer Observation but no core `MeterRegistry` or existing metrics exporter. Add/use Micrometer Core from the already managed dependency family for fixed-name counters and timers, with low-cardinality outcome/pool dimensions; expose meters through any configured Micrometer registry integration. Keep durable event history in the activity store rather than using metrics as audit records.
- Use Jenkins' shared scheduled-work extension/timer for token rotation and offline cleanup. Retention removes only pool-owned agents beyond their pool's configured offline period and honors the keep flag.
- Record pool utilization snapshots every five minutes and retain at least 24 hours independently of the 5,000-event audit cap. The overview derives online-agent, total-executor, and busy-executor series from those samples.
- Check `jenkins.agents.pools.disabled` (default `false`) at the root action, scheduler, CLI, and enrollment service boundaries. Disabled state must leave no reachable pool UI or enrollment service.

## Constitution Check (Post-Design)

The constitution remains an unfilled template, so there are no ratified gates to re-evaluate. The design follows the observed core module, extension, persistence, permission, node lifecycle, and test conventions. No additional module or independent persistence framework is introduced. **Gate result: pass with no applicable constitution constraints.**

## Complexity Tracking

No constitution violations are identified. The separate activity store is justified by the per-pool 5,000-event retention requirement and avoids rewriting pool/token configuration for each event. Per-pool synchronization is required to enforce simultaneous capacity and token-use limits while allowing slow hook requests to proceed concurrently.
