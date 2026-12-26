# Implementation Plan: Agent Pools & Self-Enrollment

**Branch** `001-agent-self-enrollment` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add controller-wide pools to Jenkins core. A shared service authorizes web and CLI operations, admits bearer-authenticated machines and maintains persistent inbound nodes. Keep normal queue scheduling, agent permissions and WebSocket Remoting. Start enabled with no pools.

## Technical Context

| Area | Choice |
|---|---|
| Language and dependencies | Java 21, Maven reactor, Stapler, Jelly with localized properties, Jenkins CLI and JDK HTTP client |
| Storage | Controller-local Jenkins home, versioned XmlFile checkpoints, append-only recovery journal and standard node XML |
| Testing | JUnit, JenkinsRule, RestartableJenkinsRule, CLICommandInvoker, local HTTP fixtures, real inbound agents and external boot trials |
| Platform and scope | Jenkins WAR, one active controller, Linux and Windows agents, TLS termination and context paths. No new runtime plugin or provisioning engine |
| Targets | 300 joins in 60 s on eight vCPUs, 299 independent of one 10 s hook, no-hook p95 below 500 ms, boot to build within 60 s |
| Bounds | 10 s total hook budget, 5,000 events per pool, 2 KiB sanitized failure excerpt, rolling 24 h utilization |

## Constitution Check

Before research, PASS. The repository constitution contains only template placeholders and imposes no ratified gates. Apply the specification and checkout conventions. After design, PASS. The design stays in core, preserves existing agent authorization and transport, and specifies verification for each story. No constitutional exceptions.

## Project Structure

### Documentation (this feature)

`specs/001-agent-self-enrollment/` contains [spec](spec.md), this plan, [research](research.md), [data model](data-model.md), [interfaces](contracts/interfaces.md) and [validation](quickstart.md).

### Source code (repository root)

Planned locations follow the existing agents package and mirrored view paths.

```text
core/src/main/java/jenkins/agents/pools/          registry, admission, actions, CLI, listeners, periodic work
core/src/main/resources/jenkins/agents/pools/     Jelly views, help, localized messages and startup templates
core/src/main/resources/hudson/model/             ComputerSet/index.jelly and View/sidepanel.jelly links
core/src/main/java/jenkins/slaves/                JnlpAgentReceiver credential lookup
core/src/main/java/hudson/slaves/                 SlaveComputer launch secret consistency
core/src/test/java/jenkins/agents/pools/          policy, validation, clock and journal tests
test/src/test/java/jenkins/agents/pools/          controller, CLI, HTTP, restart and scheduling tests
```

## Implementation sequence

1. **Registry and delegation (FR-001–007).** Register GlobalConfiguration for enablement and admin policies, ManagementLink like CloudsLink and protected RootAction. Centralize feature and ACL checks on reads and writes. Use separate admin and maintainer request models. Implement recovery, issuance, rotation and revocation before exposing enrollment.
2. **Admission and execution (FR-009–015).** Validate bounded inputs, snapshot policy and run inventory asynchronously outside critical sections. Use bounded asynchronous request handling so slow calls release servlet threads. Commit through the [state transitions](data-model.md). Integrate credential generation consistently across inbound lookup and launch surfaces. Exercise ordinary inbound regression tests. Use exclusive mode and a QueueTaskDispatcher to block pending, unauthorized or unrestricted work, including expressions matching through negation unless explicitly targeting an offered label. Preserve existing vetoes.
3. **Lifecycle and visibility (FR-004, FR-016–020).** ComputerListener tracks offline intervals. NodeListener reconciles standard node edits and deletion by ID. Listener callbacks enqueue work outside queue locks. AsyncPeriodicWork handles cleanup, rotation and checkpointing. ExecutorListener and build callbacks aggregate busy time and first-build delay. Reconcile on startup before enabling admission. Disabling hides links, rejects routes and CLI, cancels pending admissions and suspends maintenance while preserving existing nodes and state.
4. **Operator surfaces (FR-008, FR-017–021).** Render escaped Jelly views, copy controls and Swarm help. Share permission-filtered projections across pages, CLI and Api. Validate four launch environments, role boundaries, durability and load using the quickstart. No native agent changes.

## Complexity Tracking

No gate violations. Prioritize crash recovery and inbound credential compatibility in integration testing because they cross existing core boundaries.
