# Implementation Plan: Agent Pools & Self-Enrollment

**Feature** `001-agent-self-enrollment` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Ship a core management page where administrators delegate bounded fleets and maintainers issue pool credentials. A machine posts its facts, receives credentials for an ordinary inbound node, then connects over WebSocket. Jenkins continues to select agents through its existing label and permission checks. The controller owns durable admission, credential rotation, transfers, offline cleanup and audit.

## Technical Context

| Area | Choice |
|---|---|
| Language and build | Jenkins 2.591 reactor, Java (JDK 21 or 25), Maven ≥3.9.6 |
| Frameworks | Core extensions, Stapler/Jelly, localized Messages.properties, Spring Security authentication, args4j CLICommand, existing Remoting and WebSocket support |
| Storage | Controller-local journal and compact snapshots under JENKINS_HOME/agent-pools plus ordinary node XML. Jenkins Secret protects recoverable credentials. No external database. |
| Testing | JUnit Jupiter, JenkinsRule, inbound agent harness, restart harness, TLS/proxy inventory fixture and separate load run |
| Platforms | Existing Jenkins controller platforms, Linux and Windows inbound machines, Kubernetes hosts. Single active controller per Jenkins home. |
| Targets | 300 admissions to one pool in 60 seconds on eight vCPUs, no-hook p95 below 500 ms, prepared host running its first waiting build within 60 seconds |
| Scope | Core enabled by default. Preserve ordinary node operations. Cap history at 5,000 events per pool. No new plugin prerequisite or Remoting command. |

## Constitution Check

Before research, .specify/memory/constitution.md contained only unratified template fields and examples, so it imposed no project-specific gates. After Phase 1, the design satisfies the specification's core-only, delegated-authority, restart consistency and compatibility constraints by design. Performance and behavioral acceptance are implementation validations in the quickstart. No constitution exception is required.

## Project Structure

| Repository location | Planned integration |
|---|---|
| core/src/main/java/jenkins/agentpools/ | Pool domain, journal, authentication, admission, inventory transport, lifecycle listeners, management views and CLI extensions |
| core/src/main/java/hudson/model/ and jenkins/model/ under core/src/main/java/ | ManageJenkinsAction routing, Jenkins/Nodes lifecycle integration and retired-name guard |
| core/src/main/resources/jenkins/agentpools/ | Jelly views, localized messages, four bootstrap templates and inline Swarm migration help |
| core/src/main/resources/jenkins/model/Jenkins/ and core/src/main/resources/hudson/model/ComputerSet/ | Dashboard and Nodes navigation |
| core/src/test/java/jenkins/agentpools/ | Validation, journal recovery, token and policy tests |
| test/src/test/java/jenkins/agentpools/ | Controller, CLI, HTTP, inbound build, concurrency and restart scenarios |
| specs/001-agent-self-enrollment/ | [Research](research.md), [state model](data-model.md), [enrollment protocol](contracts/enrollment.md), [management interfaces](contracts/management.md) and [validation guide](quickstart.md) |

## Phase 0 — Integration decisions

Use one management service for UI, CLI, workers and exports. Introduce an explicit authenticated binding under ManageJenkinsAction for the management slug before its fallback. Keep a single minimal UnprotectedRootAction at the public slug with only enrollment dispatch. Use a ManagementLink requiring Overall/Read. Read the system property jenkins.agentpools.enabled centrally. When false, hide links, return absent routes, disable CLI operations and maintenance workers, and preserve stored data for re-enable. Keep ordinary node operations available. See research.md for alternatives.

## Phase 1 — Admission and lifecycle design

1. Parse bounded request data, validate token, normalize identity and precheck capacity using indexed state. Capture the settings revision. Run inventory outside lifecycle locks and outside the Jenkins queue lock. Revalidate any changed policy by discarding the decision and doing a fresh bounded check, or fail closed on continued churn.
2. Coordinate by canonical name and affected pool IDs in stable order. Recheck enabled state, configuration revision, token expiry/uses/revocation, ownership and transfer grant, latest node identity, approved labels and destination capacity. Grant no connection details before durable success. Count audit refusals independently of successful uses.
3. Reserve identity, capacity and use with a durable prepare record containing before/after images. Keep the affected node ineligible for new work and inbound connections while prepared. Project through Nodes.addNodeIfAbsent for creation and conditional same-name updates for verified returns. Coordinate ordinary node mutations through the same identity guard and never hold queue locks over disk or network I/O. Do not replace a conflicting unmanaged node. After persistence, append and flush a commit recording token use, membership, activity and both sides of moves. Publish the new state and release the admission fence before replying.
4. Use a single ordered appender with bounded group flushes across independent prepared operations. Reservations count against available capacity and uses while I/O runs. Serialize revocation, delete and policy changes against final admission checks. On I/O failure restore before-images before releasing reservations; keep the member fenced if recovery needs a retry. Before agents or queue work resume after restart, roll back uncommitted projections and replay committed projections idempotently by transaction and member IDs. Snapshot by atomic replace before truncating covered journal segments. Test process loss on each boundary.
5. Create exclusive permanent inbound nodes. Check assigned subtask labels on pool nodes as well as standard Node.canTake checks so unlabeled flyweight exceptions cannot place unrestricted work there. Preserve workspace root/name on refresh. Record changes from ComputerListener, ExecutorListener and node lifecycle callbacks. Derive utilization from online schedulable executor-seconds, clipping intervals to the rolling day; show unavailable for a zero denominator. Periodic work expires offline members, rotates defaults and compacts state.
6. Expose the two contracts linked above. Keep secrets out of generic exports and rendered reader templates. Enforce visibility on each request including diagnostics and last-build links. Track enrollments/minute, refusal reason, hook latency, online/retained counts and first-build delay in core without a metrics plugin.

## Delivery validation

US1/2 cover delegation, bootstrap, scheduling and credential lifecycle. US3/4 add continuity, transfer, retention and independent hook decisions. US5 validates discovery and filtered exports. Run the [quickstart](quickstart.md) against these increments. Capture pre-release provisioning tickets and baseline Swarm population for SC-004, measure partner median time to availability by May 2027, monthly ticket reduction six months after LTS and migration at one year. Weekly February 2027 and LTS May 2027 are rollout targets. Tasks and implementation belong to later Spec Kit steps.
