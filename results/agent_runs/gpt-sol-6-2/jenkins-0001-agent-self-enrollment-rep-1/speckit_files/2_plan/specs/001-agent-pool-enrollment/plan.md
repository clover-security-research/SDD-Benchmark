# Implementation Plan — Agent Pools & Self-Enrollment

**Feature identifier** — `001-agent-pool-enrollment`  
**Checkout** — Detached HEAD  
**Date** — 2026-12-08  
**Spec** — [Agent Pools & Self-Enrollment](spec.md)

## Summary

Introduce instance-level agent pools, delegated operations and machine enrollment in Jenkins core. A pool-scoped bearer credential authorizes enrollment into an ordinary inbound node, with admission policy, durable accounting and scheduling restrictions. Bootstrap enrolls the machine and launches the bundled Remoting agent using Jenkins' existing inbound WebSocket transport.

## Technical Context

| Area | Choice |
|---|---|
| Language | Java 21 baseline, with Jenkins CI on Java 21 and 25. Jelly, message bundles and existing frontend assets for management views. |
| Dependencies | Existing Maven reactor, Stapler, Jenkins ACL, Jenkins confidential storage, Remoting and WebSocket modules. |
| Storage | Jenkins home, Jenkins node persistence and atomic pool state writes with a recovery journal. |
| Testing | Core unit tests, JenkinsRule integration tests and reference-controller acceptance trials. |
| Target | Jenkins controllers including reverse-proxied deployments, Linux and Windows inbound agents, Kubernetes bootstrap. |
| Performance | 300 eligible concurrent enrollments in 60 seconds on 8 vCPUs, p95 below 500 ms without hooks, build start within 60 seconds on prepared hosts. |
| Constraints | Ten-second admission deadline, 5,000 events per pool, 24-hour utilization, existing agent runtime, core feature flag. |
| Scope | Instance-level pool lifecycle, scheduling, enrollment, management, CLI, remote projections and metrics. |

## Constitution Check

The constitution is an unfilled template. It defines no ratified gates. The design follows the repository's Maven module layout and Jenkins extension, persistence, ACL and integration-test conventions. The post-design review found no constitution violations requiring justification.

## Project Structure

```text
specs/001-agent-pool-enrollment/
  plan.md
  research.md
  data-model.md
  contracts/interfaces.md
  quickstart.md
core/src/main/java/
  jenkins/agents/            inbound transport integration
  jenkins/agents/pools/      pool domain, persistence, enrollment and management
  jenkins/model/             conditional node registry mutations
  hudson/cli/                Jenkins CLI commands
core/src/main/resources/      Jelly pages, navigation and message bundles
core/src/test/java/           focused policy, model and transaction tests
test/src/test/java/           JenkinsRule lifecycle, contract and routing tests
docs/                        operator and Swarm migration guidance
```

## Design

1. **Configuration and access (FR-001, FR-002, FR-012).** Add a management link and use typed principal matching with Jenkins authentication and realm ID strategies. Centralize operator/admin checks across views, writes, CLI and exports. Add the dashboard and Nodes links and gate every entry point with the feature flag. Keep all settings live.
2. **Durable token and node lifecycle (FR-003, FR-006, FR-007, FR-009).** Model tokens, memberships and audits as described in the [data model](data-model.md). Coordinate conditional create, replace and removal with `jenkins.model.Nodes` under its registry synchronization, including normal node mutations. Existing `addNode` can replace by name, so use a conditional name claim or compare-and-replace that checks the expected node and membership instance. Preserve existing delete/configure permissions and prevent ordinary node edits from transferring pool ownership or bypassing scheduling policy. Use node/computer listeners and startup reconciliation for admin edits and continuous offline retention. Rotation and cleanup use periodic work.
3. **Enrollment and transaction recovery (FR-005–FR-008).** Use an enrollment-only `UnprotectedRootAction` and exact Stapler crumb exclusion. Read and validate a snapshot, then perform the hook outside the commit boundary with bounded concurrency and time. Revalidate active policy, eligibility, ownership and capacity before committing. Journal node and pool deltas with an explicit durable commit decision. Recover incomplete preparations by rollback and committed transactions by idempotent roll-forward, deduplicating Activity. Publish node availability and invoke lifecycle callbacks after durable commit. Gate affected operations during recovery. Refresh supported attributes while preserving workspace and node identity. Derive the inbound credential from the membership instance across core credential issue and verification paths. Run protected-expression checks against all assigned labels, including the self-label and dynamic LabelFinder values. Enforce exclusive scheduling for executor-bearing work and apply a pool dispatch guard for unlabeled flyweights and protected expressions.
4. **Admission and bootstrap (FR-004, FR-008, FR-012).** Use `ProxyConfiguration.newHttpClientBuilder()` with automatic redirects disabled. Enforce approved DNS/connect destinations and proxy policy together, fail closed for exchanges whose destination cannot be verified, and strip the secret off-origin. Perform identical checks on Test hook. Escape generated snippets for their target formats and pass credentials through protected files where supported. Fetch the controller's bundled agent runtime and use its existing WebSocket and work directory flags. Document Swarm mappings for `-labels`, `-name` and `-executors`.
5. **Interfaces and observation (FR-002, FR-009–FR-011).** Implement the [interface contracts](contracts/interfaces.md) using Jelly, CLICommand and explicit Jenkins Api projection objects. Derive 24-hour utilization from bounded samples of busy and online executors. Expose aggregate enrollment rate, refusal reasons, hook timing, agent counts and first-build delay through platform JMX. Observe first build on an executor callback associated with the enrolled node, including Pipeline agent execution. Separate restricted Activity fields from reader projections and redact diagnostics before persistence.
6. **Verification.** Follow the [quickstart](quickstart.md) for authorization, bootstrap, routing, reliability, compatibility and reference performance. [Research decisions](research.md) record choices made during planning.

## Complexity Tracking

No constitution exceptions.
