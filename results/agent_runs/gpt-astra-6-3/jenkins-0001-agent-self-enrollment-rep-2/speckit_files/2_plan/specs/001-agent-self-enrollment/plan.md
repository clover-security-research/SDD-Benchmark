# Implementation Plan: Agent Pools & Self-Enrollment

**Branch** `001-agent-self-enrollment` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-25 | **Spec** [Agent Pools](spec.md)

## Summary

Add a core pool registry and a shared authorization and enrollment service. Expose scoped management through Jenkins pages, CLI and Remote API. Boot scripts exchange a pool token for ordinary inbound WebSocket details. Keep inventory I/O outside commit locks and coordinate membership, Nodes, token accounting and audit recovery.

## Technical Context

| Area | Choice |
|---|---|
| Language and dependencies | Java 21, Maven, Jenkins extension points, Stapler, Jelly, args4j, JDK HTTP client, existing Remoting |
| Storage | Controller JENKINS_HOME/agent-pools, XmlFile and atomic file replacement, existing nodes/ configuration |
| Testing | JUnit Jupiter, Jenkins test harness, restart tests, local HTTP fixtures, real inbound processes |
| Platform and type | Jenkins core web application and CLI, Linux and Windows agents, Kubernetes |
| Performance | Eight vCPUs, 300 simultaneous joins within 60 s, p95 below 500 ms without inventory, boot to build within 60 s |
| Constraints and scale | Single controller, independent pools, ten-second total hook limit, latest 5,000 events per pool, 24-hour utilization, unchanged inbound access and no required plugin |

## Constitution Check

Before Phase 0 — pass. The constitution contains only unratified template placeholders. No project gates are defined. The specification requires existing inbound rules, delegated scope and durable accounting.

After Phase 1 — pass. The [model](data-model.md) coordinates persistent changes, the [contracts](contracts/interfaces.md) isolate bearer admission and scoped exports, and the [validation guide](quickstart.md) covers races and restart. These are design checks. Runtime acceptance remains for implementation.

## Project Structure

### Documentation (this feature)

```text
specs/001-agent-self-enrollment/
  spec.md
  plan.md
  research.md
  data-model.md
  contracts/interfaces.md
  quickstart.md
```

### Source Code (repository root)

```text
core/src/main/java/jenkins/agents/pools/                 registry, policy, enrollment, views, listeners
core/src/main/java/hudson/cli/                          four CLICommand extensions
core/src/main/resources/jenkins/agents/pools/           Jelly views, templates, Messages.properties
core/src/main/resources/hudson/cli/Messages.properties  CLI descriptions
core/src/main/resources/hudson/model/ComputerSet/       Nodes link
core/src/test/java/jenkins/agents/pools/                model and validation tests
test/src/test/java/jenkins/agents/pools/                controller and CLI integration tests
```

Keep business rules in core. Follow CloudsLink for Manage Jenkins and expose a visible RootAction for dashboard navigation. Localize UI messages and include Swarm migration help in Bootstrap. See [research](research.md) for integration choices.

## Phase 1 design

1. **Delegation and visibility (FR-001–004, 018–019).** Read SystemProperties at startup, default true. When disabled hide links, reject direct routes and commands, suspend timers and listener writes, preserve stored data and ordinary Nodes. Load and reconcile before reopening admission. Resolve current user IDs and realm group authorities on every operation. Bind explicit field sets by role and reject privileged edits. Build filtered snapshots before serialization.
2. **Bootstrap and credentials (FR-005–009, 022).** Use SecureRandom opaque values, indexed SHA-256 digests and constant-time verification. Rotate under the pool lock on schedule and before copy, including restart catch-up. Render scripts on demand with context-specific quoting and no-store responses. Use protected local files for secrets, suppress tracing and clean temporary material. Fetch agent.jar from the configured root and use its existing WebSocket flags.
3. **Admission and moves (FR-010–016).** Require a configured HTTPS JenkinsLocationConfiguration URL including context path. Use Jenkins' trusted proxy deployment settings for secure request recognition. Validate and preflight a snapshot, classify potential returns without disclosing node details, then run inventory asynchronously with bounded concurrency. Revalidate under [commit rules](data-model.md). Apply Jenkins.checkGoodName, platform filesystem constraints and administrator reservations to final names and every label atom including self labels. Reject reserved claims before publication. Use JNLPLauncher and EXCLUSIVE mode with standard label expressions. Preserve existing remote root on returns to keep workspace paths. Apply changed roots to new agents and moves.
4. **Lifecycle and evidence (FR-017, 020–021).** ComputerListener records connectivity, NodeListener reconciles ordinary deletions and changes, and AsyncPeriodicWork handles retirement, rotation and sampling. Keep callbacks outside conflicting Nodes locks and deduplicate service-originated events by generation. Use ExecutorListener task starts for first-build timing, excluding maintenance tasks. Expose per-pool rates, counters and latency distributions via the filtered API. Track release outcomes separately as described in the guide.

## Complexity Tracking

No constitutional exceptions.
