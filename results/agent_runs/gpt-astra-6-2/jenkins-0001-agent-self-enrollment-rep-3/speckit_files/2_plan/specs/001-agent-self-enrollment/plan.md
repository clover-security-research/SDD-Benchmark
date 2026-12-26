# Implementation Plan: Agent Pools & Self-Enrollment

**Feature identifier** `001-agent-self-enrollment` · **Checkout** detached at `013d202165` · **Date** 2026-12-25 · [Feature specification](spec.md)

## Summary

Deliver an initially empty, enabled-by-default Agent Pools service in Jenkins core. An administrator delegates a bounded set of machines and scheduling labels to a team. The team issues expiring credentials and manages those machines through pool-scoped pages and CLI commands. A prepared host uses HTTPS enrollment once and runs the existing inbound agent over WebSocket. Jenkins continues to match jobs against ordinary exclusive nodes.

## Technical context

| Area | Choice |
| --- | --- |
| Runtime and build | Java, JDK 21/25, existing Maven reactor, Jenkins core and WAR |
| Controller interfaces | Stapler, Jelly, Jenkins ACLs, CLICommand, restricted Stapler Api projections, localized Messages bundles |
| Storage | Versioned journal and compacted snapshots under JENKINS_HOME/agent-pools, ordinary node XML under nodes/, Jenkins confidential storage for retrievable secrets |
| Validation | Unit tests for policy, clocks and recovery. JenkinsRule and RestartableJenkinsRule integration tests, real inbound agents, HTTPS reverse proxy, independent inventory fixture and eight-vCPU load qualification |
| Scope | Instance pools, externally launched Linux/Windows agents, existing WebSocket transport, no plugin dependency. Retain 5,000 events per pool and measure a trailing 24 hours of executor availability. |
| Targets | Prepared VM boot to matching build within 60 s. Complete 300 concurrent admissions within 60 s and achieve no-hook p95 below 500 ms. One 10 s hook must allow other admissions to finish. |

## Constitution check

Before research, the checked-in constitution contained unfilled template fields and no ratified gates. Apply the feature requirements and repository conventions. After design, the proposed source layout, security boundaries, recovery model and qualification scenarios fit these constraints. No exception or unresolved planning question remains.

## Project structure

| Repository path | Planned responsibility |
| --- | --- |
| core/src/main/java/jenkins/agentpools/ | Pool store, admission coordinator, lifecycle, policy, metrics, Stapler views/actions and CLI extensions |
| core/src/main/java/jenkins/model/Nodes.java | Conditional node namespace mutations and coordination with ordinary node changes |
| core/src/main/java/jenkins/slaves/ and core/src/main/java/hudson/slaves/ | Shared inbound credential lookup, pool node marker, launcher/retention and computer events |
| core/src/main/java/hudson/model/ManageJenkinsAction.java and core/src/main/java/jenkins/management/ | Explicit managed route and Agent Pools navigation link |
| core/src/main/resources/jenkins/agentpools/ | Class-bound Jelly pages, messages, form help, snippets and Swarm migration guide |
| core/src/main/resources/hudson/model/ComputerSet/ | Nodes navigation. Add dashboard navigation via the existing root action/link mechanism. |
| core/src/test/java/ and test/src/test/java/jenkins/agentpools/ | Pure domain tests and controller-harness scenarios respectively |

The feature directory contains [research decisions](research.md), the [data model](data-model.md), [enrollment contract](contracts/enrollment.md), [management contract](contracts/management.md) and [validation guide](quickstart.md).

## Implementation design

1. **Authority and configuration (FR-01–04, FR-21).** Centralize read, maintain and administer checks on the service invoked by each route and CLI command. Resolve memberships against the active security realm. Apply administrator-only fields with an explicit allowlist per operation. Enforce delegated actions against current membership in the named pool. Retain existing Computer permission checks on ordinary node routes. Gate links, direct dispatch, background work and commands with the system property. Preserve persisted state across disabling and re-enabling.
2. **Issuance and rotation (FR-05–08).** Generate independent high-entropy bearers and verify digests without exposing values in list objects. Serialize issuance, lazy and scheduled default rotation, expiry and revocation with admission commits. Keep latest successful enrollment provenance separate from creation provenance. Render authenticated copyable snippets and one-time token responses with cache disabled. Snippets use protected local storage for returned credentials, reuse connection settings on normal service restarts, and launch agent.jar with the returned URL, name, secret, WebSocket and work directory. Use native service supervision and quoting on each platform. See management contract for reader projections.
3. **Admission and identity (FR-09–15).** Strictly parse bounded JSON and authenticate the pool bearer before external I/O. Snapshot the pool ID and policy revisions. Run optional inventory outside node, pool and queue locks with bounded concurrency and per-request deadline. Revalidate enablement, token, expiry, capacity, identity, source grant, names and label authority against current state. If hook policy changed, discard the decision and re-evaluate within a bounded retry budget. Resolve each label as an atom, including normalized self-label, before mutating the node. Never route based on unapproved capabilities. Preserve roots for existing nodes even when pool defaults differ.
4. **Commit and recovery (FR-04, FR-07, FR-10–12, FR-16, FR-19).** Coordinate conflicting node names and pool mutations in stable ID order. Use short reservations for capacity/uses while staging; release on abort. Implement conditional insert/replace/remove inside the Nodes namespace used by all writers. Stage before/after images in a durable intent, persist node configuration and commit pool deltas with a durable commit marker. Hide pending incarnations from scheduling and inbound connections. On failure undo uncommitted writes before releasing reservations. On restart undo incomplete intents and replay committed ones before opening either interface. Deduplicate activity and token deltas by transaction ID. Keep filesystem I/O outside the queue lock, use group commit and bounded checkpoints for burst admissions. Serialize deletion with admission and reconcile external node edits/removals by marker and incarnation through NodeListener.
5. **Lifecycle and observability (FR-03, FR-16, FR-19–20).** Persist connectivity transitions and Keep; periodic reconciliation removes only still-offline eligible members. Record decision outcomes and bounded sanitized diagnostics through a common event builder. Activity and metric projections consume committed events. Measure enrollments/minute, fixed refusal reasons, hook duration, membership gauge and first-build delay alongside executor-time utilization. Separate reader-safe facts from restricted diagnostics. Avoid unbounded metric dimensions derived from requests.
6. **User surfaces and delivery (FR-03, FR-08, FR-17–18, FR-21).** Render the six tabs and dashboard/Nodes links with server-side authorization. Build explicit API projections for JSON/XML, including depth 1. Implement CLI commands in core using the same operations and caller identity. Document Swarm mapping from -labels to labels array, -name to name and -executors to executors. Qualify against the February 9, 2027 weekly and May 2027 LTS targets using the validation guide.

## Verification boundaries

Exercise fault injection before/after node save, before/after commit marker and during snapshot compaction. Restart each time and assert one consistent membership, use count and activity sequence. Include races with manual node creation, token rotation, stale moves and deletion. Verify unchanged ordinary-node inbound credentials, API behavior and scheduling on an upgraded home containing no pool state. Use controlled clocks for retention, rotation and utilization. Run real bootstrap and load tests separately from deterministic harness tests. Partner adoption and ticket outcomes require post-release measurement.
