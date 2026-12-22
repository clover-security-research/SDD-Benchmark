# Implementation plan for Agent Pools & Self-Enrollment

**Feature branch identifier** — `001-agent-pool-enrollment` (detached checkout at `013d202165`)  
**Date** — 2026-12-08  
**Input** — [Feature specification](spec.md)

## Summary

Add controller-scoped agent pools to Jenkins core. Administrators set capacity and trust policy, maintainers operate their pools, and externally provisioned hosts enroll via HTTPS before connecting through existing inbound WebSocket Remoting.

## Technical context

| Area | Choice |
|---|---|
| Languages | Java 21 baseline, Jelly and localized properties, shell and PowerShell bootstrap templates |
| Build and dependencies | Existing Maven reactor, Stapler, Jenkins security and node APIs, bundled Remoting and existing web assets |
| Storage | Jenkins home XML using existing atomic file patterns, private pool state and restart recovery alongside node config |
| Tests | Core unit tests and Jenkins test harness integration tests under `test/`, including restart, concurrency, UI/API/CLI and Remoting |
| Platform | Jenkins controller behind HTTPS or trusted TLS termination, Unix-like and Windows agents, Kubernetes bootstrap |
| Performance | Eligible build within 60 s of boot, 300 simultaneous eligible enrollments within 60 s on eight vCPUs, no-hook enrollment p95 below 500 ms |
| Limits | Ten seconds end-to-end for admission, 5,000 activity records per pool, no new required plugin |
| Scope | Controller-level pool lifecycle, admission, enrollment, fleet operations, telemetry and Swarm migration guidance |

## Constitution check

The constitution file is an unfilled template. Pre-research review found no ratified gates. Post-design review reached the same result and checked compatibility against the feature requirements and repository conventions. No constitution exceptions are required.

## Project structure

- `core/src/main/java/jenkins/agentpools/` for pool state, authorization, enrollment, admission and lifecycle services.
- `core/src/main/java/hudson/cli/` and `core/src/main/java/jenkins/management/` for CLI and navigation extensions.
- `core/src/main/resources/jenkins/agentpools/` for Stapler/Jelly views, messages and bootstrap templates. Add navigation in existing dashboard and Nodes views.
- `core/src/main/java/jenkins/model/`, `hudson/model/` within the Java source root, `jenkins/agents/` and `jenkins/slaves/` for targeted node, queue and inbound integration.
- `core/src/test/java/jenkins/agentpools/` and `test/src/test/java/jenkins/agentpools/` for unit and controller integration coverage.
- `specs/001-agent-pool-enrollment/` for this plan, research, model, contracts and quickstart.

## Phase 0 research

Resolved persistence ownership, node identity, scheduling, authorization, outbound admission and lifecycle integration using existing core patterns. [Research decisions](research.md)

## Phase 1 design

1. Define pool state, restart recovery and shared authorization first. Guard native node mutation and scheduling paths and reconcile incomplete transactions before permitting pool connections. Use stable internal pool and member IDs to distinguish deletion and recreation. FR-002, FR-003, FR-008, FR-009.
2. Build token issuance, rotation, revocation and enrollment around one commit boundary. Snapshot admission policy before I/O, then validate its version and recheck all mutable predicates under the commit guard. Preserve node record and workspace root on rebuild and transfer. On a cross-pool move, update both audit streams in the same transaction. FR-004, FR-005, FR-007–FR-011.
3. Expose UI, CLI, role-filtered API reads and bootstrap through the shared policy. Centralize feature flag checks and use the configured Jenkins root URL, including its context path. FR-001, FR-003, FR-006, FR-012, FR-013, FR-015.
4. Wire retirement, utilization, activity and telemetry. Validate concurrency and credential boundaries with the harness, and record reference load results separately from post-release adoption measures. Document Swarm migration. FR-012, FR-014, FR-015 and SC-001–SC-005.

[Data model](data-model.md) · [Interface contracts](contracts/interfaces.md) · [Validation guide](quickstart.md)
