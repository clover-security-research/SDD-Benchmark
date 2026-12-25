# Implementation Plan: Agent Pools & Self-Enrollment

**Spec Kit branch** `001-agent-self-enrollment` · **Checkout** detached HEAD · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Ship an initially empty pool registry in Jenkins core. An administrator delegates fleet settings, capacity and routing authority. A machine exchanges a scoped bearer token for settings accepted by the existing WebSocket agent. Use one admission service for ownership checks, quota accounting and audit, and keep the inventory HTTP call outside controller mutation locks.

## Technical Context

| Aspect | Design target |
|---|---|
| Language and build | Java, Maven reactor, JDK 21 or 25 and Maven 3.9.6+ per CONTRIBUTING.md |
| Platform and dependencies | Jenkins controller WAR, Stapler, Jelly, args4j CLICommand, XStream/XmlFile, Java HTTP client and bundled Remoting. Linux and Windows inbound agents. |
| Storage | Versioned controller-local state under JENKINS_HOME/agent-pools and standard nodes/<name>/config.xml. Journal durable mutations, checkpoint atomically and compact applied records. |
| Testing | Maven core unit tests, Jenkins test harness with JenkinsRule and restart tests, real WebSocket agent and TLS proxy, separate eight-vCPU load run. |
| Scale | 300 simultaneous eligible requests in 60 seconds, no-hook p95 under 500 ms, first matching build within 60 seconds. Bound activity to 5,000 entries per pool. |
| Compatibility | Enabled by default. jenkins.agentpools.enabled=false gates links, routes, workers and commands. Retain persisted records and ordinary node administration. |

## Constitution Check

Before research, .specify/memory/constitution.md contained an unratified template with no operative principles. No constitutional gate blocks planning. After design, the same check passes. The design uses existing core modules, controller storage and the existing agent protocol.

## Project Structure

| Location | Planned responsibility |
|---|---|
| core/src/main/java/jenkins/agents/pools/ | Registry, transaction recovery, node specialization, admission, policy, lifecycle, projections and CLI extensions |
| core/src/main/java/jenkins/model/Nodes.java | Shared registry mutation coordination and conditional replacement |
| core/src/main/java/jenkins/slaves/ and core/src/main/java/hudson/slaves/ | Pool-aware inbound secret selection and connection lifecycle |
| core/src/main/resources/jenkins/agents/pools/ | Localized Jelly tabs, bootstrap templates and Swarm guidance |
| core/src/main/resources/hudson/model/ | Integrate pool navigation with dashboard and Nodes views |
| core/src/test/java/ and test/src/test/java/jenkins/agents/pools/ | Policy and model tests, harness, restart, protocol, permissions and concurrency coverage |

### Implementation sequence

1. Establish admin configuration, typed maintainer identities, name/routing grants, durable schema and recovery. Introduce registry mutation guards before exposing enrollment. Test legacy node load, disabled startup and name collisions.
2. Implement scoped tokens, synchronous validity checks, scheduled and lazy rotation. Build enrollment validation and the decision/commit flow in [data-model.md](data-model.md). Preserve node history across refresh and promotion. Implement WebSocket interoperability and ownership verification before issuing credentials.
3. Integrate inventory and sample test through one outbound client. Bound concurrent I/O and use asynchronous waits so a slow decision holds neither registry locks nor the only request worker. Reject stale policy decisions on commit.
4. Add cleanup, Keep, disconnect/removal and pool deletion. Share commands and authorization across UI and CLI. Publish bounded activity, utilization and latency metrics through permission-filtered projections. Deliver the four bootstrap formats and migration help.
5. Validate all four user stories, crash recovery and scale using [quickstart.md](quickstart.md). Track partner request-to-availability time by May 2027, then compare six-month ticket counts and one-year baseline Swarm-cohort adoption to SC-005/006 outside CI.

### Planning artifacts

[Research](research.md) records alternatives and repository evidence. [Data model](data-model.md) defines persistence and transitions. [Interface contracts](contracts/interfaces.md) define the machine and operator surfaces. [Quickstart](quickstart.md) defines validation after implementation.
