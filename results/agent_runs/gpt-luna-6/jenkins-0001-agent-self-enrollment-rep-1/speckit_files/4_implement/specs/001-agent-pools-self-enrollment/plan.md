# Implementation Plan: Agent Pools and Self-Enrollment

**Branch**: `001-agent-pools-self-enrollment` | **Date**: 2026-12-22 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-agent-pools-self-enrollment/spec.md`

## Summary

Add Agent Pools to Jenkins core as an instance-wide feature. Persist pool policy and enrollment metadata separately from Jenkins nodes, while creating and updating enrolled machines as ordinary, exclusive-mode inbound agents through the existing node lifecycle. A Stapler enrollment endpoint authenticates one-time-disclosed bearer tokens, reserves pool capacity and token uses briefly, calls any configured admission service without holding those reservations' locks, and returns native inbound-agent connection details. Pool pages, APIs, CLI commands, retention cleanup, bounded activity, and pool metrics use existing Jenkins extension, permission, persistence, and scheduling patterns.

## Technical Context

**Language/Version**: Java; follow the Java baseline and compiler/toolchain configured for the Jenkins 2.591 Maven build.

**Primary Dependencies**: Jenkins core APIs in `core` (Stapler, XStream `XmlFile`, Jenkins `ACL`/`Permission`, native node and inbound-agent classes, `CLICommand`, and scheduled work); Jelly views and the repository's existing frontend tooling only where needed.

**Storage**: Jenkins home. Persist instance feature settings and per-pool configuration, token digests, agent metadata, and bounded activity using Jenkins `Saveable`/`XmlFile` conventions. Persist actual agents as normal node records under Jenkins' nodes store. Never persist enrollment token cleartext.

**Testing**: JUnit 5 with Jenkins test harness/`JenkinsRule`; unit tests in the relevant `core/src/test/java` packages and controller/API/CLI integration coverage in `test/src/test/java`.

**Target Platform**: Jenkins controller and supported agent environments; inbound agents connect through the configured controller URL using Jenkins' supported remoting protocol.

**Project Type**: Existing multi-module Java/Maven Jenkins repository; implementation is primarily in `core`, with UI resources alongside core and integration coverage in `test`.

**Performance Goals**: Meet the spec's 300 concurrent attempts per pool within 60 seconds and 95% of successful no-hook enrollments under 500 ms. Admission checks have a 10-second timeout; a slow check must not hold a global or per-pool mutation lock or stall requests that have separate available quota.

**Constraints**: Preserve native Jenkins agent, job label, API, and Computer permission behavior. Admission and enrollment credentials must not appear in logs or later API views. Token-use and pool-capacity invariants must hold under concurrency. Limit enrollment JSON requests to 64 KiB; store at most 5,000 activity records per pool and at most 2 KiB of an unsuccessful/unparseable admission response body per record. Pool setting edits apply without restart.

**Scale/Scope**: Instance-wide pools, each bounded by its configured agent ceiling; up to 5,000 recent activity entries per pool. No folder-scoped ownership or machine provisioning is included.

## Constitution Check

The repository's `.specify/memory/constitution.md` contains only the unfilled Spec Kit template placeholders (`[PRINCIPLE_*]`, `[SECTION_*]`, and `[GOVERNANCE_RULES]`), so it defines no project principles, constraints, or gates to evaluate. No constitution gate can be inferred or claimed as passed; the check is **not applicable pending a populated constitution**. This feature follows the concrete repository conventions identified below. Re-check after design: no additional constitution guidance exists, and the selected design remains compatible with the existing Jenkins core, node, authorization, persistence, CLI, and test structures.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-pools-self-enrollment/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── enrollment-api.md
└── tasks.md              # Created by the separate tasks step
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/
├── AgentPool.java                 # Pool settings, authorization, lifecycle
├── AgentPoolStore.java            # Pool persistence and atomic quota reservations
├── EnrollmentToken.java           # Digest and token metadata
├── PoolAgentMetadata.java         # Pool membership and reported machine facts
├── PoolActivityEntry.java         # Bounded activity records
├── AgentEnrollmentAction.java     # Token-authenticated enrollment endpoint
├── AdmissionClient.java           # Bounded HTTP admission request/response handling
├── PoolRootAction.java            # Navigation, pool pages, and data API
├── AgentPoolsLink.java            # Overall/Read entry in Manage Jenkins
├── PoolNavigationActionFactory.java # Dashboard and Nodes contextual links
├── PoolRetentionWork.java         # Default-token rotation and offline-agent cleanup
└── PoolMetrics.java               # Pool metrics collection and read-only export

core/src/main/java/hudson/cli/
├── AgentPoolListCommand.java
├── AgentPoolTokenCreateCommand.java
├── AgentPoolTokenRevokeCommand.java
└── AgentPoolAgentRemoveCommand.java

core/src/main/resources/jenkins/agents/pools/
└── PoolRootAction/                # Jelly pages and localized messages

core/src/test/java/jenkins/agents/pools/
└── ...                            # Token, normalization, quotas, and model tests

test/src/test/java/jenkins/agents/pools/
└── ...                            # JenkinsRule UI, enrollment, ACL, API, and retention tests
```

**Structure Decision**: Extend Jenkins core rather than add a new Maven module or plugin. `DumbSlave`/`SlaveComputer` nodes and `JNLPLauncher` provide the normal inbound-agent lifecycle; pool metadata remains a separate persisted model. Use a user-visible `RootAction` and a `ManagementLink` explicitly visible to Overall/Read users, plus transient action links from the dashboard and Nodes view. Put CLI extensions in core's existing `hudson.cli` package. Use core and test harness source sets already present in this checkout.

## Design Summary

- **Pool and permission model**: Add pool-specific read/manage permissions and an ACL that recognizes configured maintainers. Reserve pool creation/deletion, ceiling edits, and maintainer assignment for administrators. Apply the existing `Computer` permissions as well as pool authorization to agent operations.
- **Persistence and lifecycle**: Store pools and their metadata in a dedicated Jenkins-home pool store using `XmlFile`/`Saveable` patterns; retain actual nodes in Jenkins' native node registry. Use per-pool synchronization for short atomic reservation/commit operations and persistence; do not hold it while making HTTP calls. Treat pool deletion as a coordinated remove of member nodes, token invalidation, and metadata cleanup.
- **Enrollment and connection**: Accept HTTPS JSON POST enrollment authenticated by a bearer token, without requiring a Jenkins user session. Normalize requested name, then hostname, then generate a pool-prefixed unique name. Create/update an exclusive-mode `DumbSlave` with `JNLPLauncher`, merged labels, executor defaults, and remote work directory. Return the agent name, controller URL, and the connection secret/details required by supported inbound-agent launchers. Existing recognized pool agents are refreshed or moved; unrelated same-name nodes are never modified.
- **Admission, quotas, and audit**: Reserve one token use and one pool slot under a short lock, release the lock before the optional 10-second admission request, and commit on successful node update or release the reservation on refusal/failure. Redirects are treated as protocol failures and are not followed, preventing credentials from being forwarded to a redirect target. Apply the configured fail-open/fail-closed choice to unavailable or uninterpretable hook outcomes. Store bounded, secret-free activity records and truncate unsuccessful/unparseable response bodies to 2 KiB.
- **Interfaces and observation**: Expose Stapler pool pages and standard JSON/XML exports with caller-appropriate authorization and no token value fields. Add the required CLI operations as `CLICommand` extensions. Expose pool metrics through a read-only JSON/XML endpoint with documented rolling windows for enrollment/refusal rates and admission latency, current pool agent counts, and enrollment-to-first-build durations.
- **Background behavior**: Use Jenkins scheduled work for default-token rotation and offline retention; make Keep bypass retention cleanup. Pool changes are immediately available to request handlers and background workers without a controller restart.

## Complexity Tracking

No constitution violations are identified. The architecture adds one pool domain/store boundary inside core because pool authorization, quotas, tokens, and activity have lifecycles distinct from Jenkins `Node` persistence; using a separate node implementation or bespoke agent protocol would duplicate existing Jenkins behavior and is rejected.
