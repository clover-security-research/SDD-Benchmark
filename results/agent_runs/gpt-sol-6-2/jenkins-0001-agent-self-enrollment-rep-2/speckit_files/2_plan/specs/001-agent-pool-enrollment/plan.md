# Implementation Plan for Agent Pools & Self-Enrollment

**Feature** `001-agent-pool-enrollment` · **Checkout** detached HEAD · **Date** 2026-12-08 · [Specification](spec.md)

## Summary

Add controller-managed pools with delegated operations, short-lived bootstrap credentials and machine self-enrollment. Enrollment creates or updates a permanent inbound agent that uses Jenkins scheduling and Remoting. Pool policy governs admission, routing and lifecycle. Node state, token usage and successful activity share a durable commit boundary.

## Technical Context

| Area | Approach |
|---|---|
| Language and build | Java 21 baseline, Maven reactor, Jenkins CI on JDK 21 and 25 |
| Primary dependencies | Jenkins core, Stapler, Jelly, Spring Security, args4j, existing Remoting and WebSocket support, Java HTTP client through Jenkins proxy configuration |
| Storage | Jenkins home XML, existing per-node configuration, atomic writes, bounded activity and utilization and durable recovery intent |
| Testing | Core unit tests and Jenkins test harness in the test module, including restart and concurrent HTTP scenarios |
| Target | Jenkins WAR on supported controller platforms, Linux and Windows inbound agents, HTTPS or trusted TLS termination |
| Performance | First matching build within 60 seconds of boot. 300 same-pool enrollments within 60 seconds on eight vCPUs. No-hook p95 under 500 ms. |
| Scope | Instance-wide enablement, empty initial registry, four bootstrap formats, 5,000 activity records per pool, 24-hour utilization |

## Constitution Check

The constitution file contains template placeholders without ratified project rules. Pre-design review used the repository's existing module boundaries, persistence, permissions and test conventions. Post-design review confirms the design stays within those boundaries and identifies the new transactional behavior explicitly. No constitution exception is required.

## Project Structure

| Repository location | Responsibility |
|---|---|
| `core/src/main/java/jenkins/agents/` | Pool registry, admission and enrollment service, management actions and lifecycle integration |
| `core/src/main/java/jenkins/model/Nodes.java` | Conditional node mutations, publication ordering and consistency with ordinary node edits |
| `core/src/main/java/jenkins/slaves/JnlpAgentReceiver.java`, `core/src/main/java/hudson/slaves/SlaveComputer.java` | Consistent pool-node secret lookup for existing inbound protocol |
| `core/src/main/java/hudson/cli/` | Pool CLI commands using the same authorization and service |
| `core/src/main/resources/` | Localized Jelly views, management link and dashboard and Nodes navigation |
| `core/src/test/java/`, `test/src/test/java/` | Focused policy tests and Jenkins integration, reverse-proxy, node, API and queue coverage |
| `docs/` | Swarm migration guidance and operator documentation |

Use the existing core and WAR with the test module for controller scenarios. [Research](research.md), [data model](data-model.md), [interface contract](contracts/interfaces.md) and [quickstart](quickstart.md) are colocated with this plan.

## Design and Delivery Sequence

1. Establish pool persistence and lifecycle, administrator and scoped maintainer authorization, read projections and admin-controlled routing, executor and admission policies. Standard Computer operations retain their existing ACLs. Coordinate external node deletion and editing with the pool registry.
2. Add token issuance, revocation and default rotation. Use guarded POST actions and serialize token changes against enrollment. Deleting a pool durably closes admission first, then disconnects and removes its agents with restart-safe cleanup.
3. Implement enrollment validation and identity proof, then run admission through a separately bounded HTTP client with a 10-second deadline. Resolve and recheck policy, credential, name, identity, move authorization and capacity at commit. Stage persistence and publish listeners and scheduling state after durability. Failures before commit preserve the old state and token count. Recovery must reconcile staged writes before serving those records. Keep the hot path bounded and benchmark storage and lock contention separately from hook I/O.
4. Wire Bootstrap, Agents and utilization, CLI and JSON/XML views into the service. Use the standard inbound transport, an explicit labeled-work check and live validation of all effective routing labels. Track retention on connection changes and first build on the agent executor. Keep Activity and metrics bounded and redacted.
5. Validate compatibility with ordinary agents, queue behavior and users' existing node permissions, then exercise the permission matrix, failure injection, workload and deployment scenarios in the quickstart. Document rollout, Swarm mapping and the operational measures in SC-005.

## Complexity Tracking

The enrollment intent is required across independently persisted Jenkins node and pool data. Keep it scoped to affected state and reuse existing node serialization, ACL, API and listener infrastructure.

## Requirements Coverage

| Requirements | Validation focus |
|---|---|
| FR-001–FR-006, FR-013 | Scope and activation, token and hook, reference bootstrap |
| FR-007–FR-011, FR-016 | Admission contract, persistence and races, routing, performance |
| FR-012, FR-014–FR-015 | Retention, Activity, observability, proxy and disablement coverage |

Record enrollment rate, refusals by bounded reason, hook latency, agent count per pool and time from enrollment to first executor acceptance. Use overall metrics and per-pool views with bounded lifecycle cardinality. Map Swarm name to requested name, labels to policy-approved reported labels, and executor count to the permitted executor override.
