# Implementation Plan: Agent Pools & Self-Enrollment

**Branch** `001-agent-self-enrollment` (Spec Kit identifier, detached HEAD) · **Date** 2026-12-24 · **Spec** [spec.md](spec.md)

## Summary

Add an enabled-by-default core service for delegated pools. Admit machines through a narrow bearer endpoint, persist one auditable membership per ordinary exclusive inbound node and launch the existing WebSocket agent. Share authorization and state transitions across Jelly pages, CLI and exports.

## Technical Context

- **Language/version and platform** — Java 21, Maven, Jenkins controller with Linux and Windows clients.
- **Primary dependencies** — Existing Stapler/Jakarta Servlet, Jelly, localized properties, JavaScript, Jenkins ACL, CLICommand/args4j, Secret, JDK HTTP client and Jenkins node and queue APIs. No new plugin, cloud provisioner or Remoting dependency.
- **Storage** — Controller-local journal and compact snapshots, Jenkins node XML and confidential keys.
- **Testing** — JUnit Jupiter, Jenkins test harness, CLICommandInvoker, restart tests, local HTTP fixtures, real WebSocket clients and external eight-vCPU validation.
- **Project type and scope** — Jenkins core web, CLI and machine interfaces. Instance-wide pools, 5,000 events per pool and rolling 24h utilization.
- **Performance goals** — 300 concurrent successes in 60s, no-hook p95 below 500ms, matching build within 60s of prepared boot.
- **Constraints** — Ten-second total inventory deadline, no network I/O under mutation locks, no changes to ordinary agent permissions or inbound authentication.

## Constitution Check

Before design, the checked-in constitution contains only unfilled template fields. No ratified gates apply. The specification and repository conventions govern this plan.

After design, the same check passes. Core and test modules suffice, security boundaries are explicit, and all assumptions are recorded in [research](research.md), [data model](data-model.md) and [contracts](contracts/interfaces.md). Performance remains an implementation validation requirement.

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
core/src/main/java/jenkins/agentpools/           service, store, actions, listeners, CLI
core/src/main/java/hudson/model/ManageJenkinsAction.java
core/src/main/resources/jenkins/agentpools/      Jelly, Messages.properties, help, templates
core/src/main/resources/hudson/model/            dashboard and Nodes navigation
core/src/test/java/jenkins/agentpools/           domain, clock and transport tests
test/src/test/java/jenkins/agentpools/           controller integration and restart tests
test/src/test/resources/jenkins/agentpools/      fixture requests and launch samples
```

Keep implementation types internal using Jenkins access restrictions. Use adjacent Jelly resources and external scripts following existing CSP conventions. Extend dashboard and ComputerSet actions where possible. Preserve all other management fallback routes.

## Phase 0 — Research

[Decisions and alternatives](research.md) cover routing, identity, storage, transport and testing. No open clarification remains.

## Phase 1 — Design

### Ownership and rollout (FR-01–08, FR-20–23)

Start with an empty registry. Centralize the default-true SystemProperties switch `jenkins.agentpools.enabled`. Gate registration or visibility, direct dispatch, commands, commit, listeners and timers. When disabled retain disk state and ordinary nodes. Reconcile before opening admission on re-enable. Enforce the [permission matrix](contracts/interfaces.md) with typed request models and field-specific checks. Resolve current group authorities on each call. Keep delegated operations separate from ordinary Computer permissions. Bind exports to fresh, permission-filtered @ExportedBean projections through Api, never to storage objects.

Use distinct issue, revoke, rotate and bulk removal operations. Generate secure random tokens, compare digests in constant time and serialize changes with admission. Recheck latest token ID for each bulk removal. Render four independently copyable launchers using shell/JSON tooling for cloud-init, DaemonSet and systemd and PowerShell for Windows service startup. Require a configured JenkinsLocationConfiguration URL, preserve context path, safely quote values and keep credentials out of logs and process arguments using protected files. Fetch agent.jar from the configured controller and use returned name, secret file, URL, WebSocket and workDir options. Persist per-host identity outside ephemeral containers. Include Swarm migration help from [quickstart](quickstart.md).

### Admission transaction (FR-09–16)

1. Strictly parse the [wire contract](contracts/interfaces.md). Check configured external HTTPS URL, token and available uses. Derive a candidate from name then hostname, replacing each unsafe character with a hyphen and checking Jenkins name rules. Otherwise generate pool plus hyphen plus eight secure random hex digits and retry collisions. Treat the built-in node, aliases and unmanaged names as reserved. Precheck net capacity using candidate membership, deferring final ownership verification until after inventory.
2. Snapshot pool ID, policy revision and token ID. Run inventory outside locks through a bounded executor. Enforce approved origin and address policy on every hop. Require pinned resolution or an administrator-controlled egress proxy enforcing the same address rules at connection time. Fail closed if resolution cannot be enforced. Never rely solely on a preflight DNS lookup. Apply the same client to Settings Test.
3. Reserve the normalized name and affected pool IDs in deterministic order. Recheck enabled state, pool generation, policy, token, expiry, uses, net capacity, grants, node identity and offline status. Discard stale policy decisions and require retry. Derive fresh labels from current defaults, machine, approved hook, OS and arch. Validate each atom and implicit self-label against destination policy, default deny outside explicit grants. Use Jenkins label parsing and Node.Mode.EXCLUSIVE. Validate requested or default executor count.
4. Journal a durable prepare with before/after images and transaction ID. Reserve pending uses and slots so concurrent commits cannot overbook. Stage a DumbSlave with JNLPLauncher and hidden membership property via Nodes.addNodeIfAbsent, or refresh the verified offline object in place via Nodes.updateNode. Preserve root and name. Fence launches and scheduling for pending nodes via connection and queue listeners. Coordinate final identity checks with Jenkins queue locking, keeping disk and hook waits outside the queue lock. Avoid lock inversion by queuing listener reconciliation after Jenkins callbacks.
5. At publication revalidate reservations, grants, connectivity and token under the same mutation guard as revocation and deletion. Commit membership, consumed grants, one use, proof digest and events for both sides in one durable record. Publish and release fences before returning SlaveComputer.getJnlpMac over HTTPS. On failure restore before images, release reservations and record refusal. Keep failed rollback fenced until repaired. A disconnected HTTP client after commit does not undo success.
6. Replay committed records idempotently and undo incomplete prepares before enabling affected nodes. Match membership IDs to avoid touching unrelated replacements. Use length-delimited checksummed records, tolerate only incomplete trailing writes, fail closed on corruption, atomically replace snapshots before trimming journal segments. Test interruption at every persistence boundary.

### Lifecycle and diagnostics (FR-04, FR-17–19)

Use ComputerListener for transitions, NodeListener for ordinary updates/deletions and AsyncPeriodicWork for rotation, retention and deletion retries. Recheck offline interval, membership revision, Keep and live connectivity at removal. Disconnect before removing through Jenkins APIs. Preserve existing Computer ACLs and reconcile configuration changes against the membership marker.

Record bounded, escaped activity projections. Redact before truncating to 2 KiB, allowlist safe fields and replace unreadable or untrusted content with a diagnostic marker. Record hook latency and status even on fail-open, plus reason codes for refusals. Never log raw requests or credentials. Record unknown-pool attempts in aggregate only.

Sample online and busy executors each minute, weight by elapsed time and exclude downtime. Show busy versus remaining online executor time with no-data state for zero availability. Track first task acceptance per enrollment via ExecutorListener, including Pipeline node allocations. Persist rolling buckets separately from event eviction and expose measurements on Overview and authorized API projections. Validate via [quickstart](quickstart.md).

## Complexity Tracking

No constitutional exceptions. The journal coordinates independent Jenkins node files and cross-pool changes. Fault injection and reference-controller measurements must establish its correctness and cost before release.
