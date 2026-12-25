# Implementation Plan: Inbound Webhook Triggers

**Branch** `001-inbound-webhook-triggers` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [Inbound Webhook Triggers](spec.md)

## Summary

Add controller-native signed webhook intake, job management and asynchronous fan-out. Separate durable admission from queue dispatch and final result delivery. Share validation, authorization and redacted views across Stapler, Jelly, remote API and CLI.

## Technical Context

| Area | Decision |
|---|---|
| Language and platform | Java 21 baseline, JDK 21 and 25 builds, Jenkins controller in the existing Maven reactor |
| Dependencies | Jenkins extension points, Stapler, Jelly, localized Messages, XStream, Secret, JCA, JSON-lib and JDK HTTP client. No new runtime library or plugin |
| Storage | Controller-local XmlFile configuration, journal, checkpoints and protected payload files under JENKINS_HOME/webhooks |
| Testing | JUnit Jupiter, JenkinsRule, restart harness, CLI and WebClient tests, controlled HTTPS receiver and partner compatibility trials |
| Performance | At 50 deliveries/s per controller, p99 accepted latency ≤200 ms. Partner median push to start under five seconds |
| Constraints | 20 hooks per job, 5 MiB per body, 10,000 waiting per controller, bounded memory, no additional blocking I/O under queue lock |
| Scope | All Job types, four presets, multi-job dispatch, history, replay, callbacks and legacy conversion. Preserve exclusions in spec.md |

## Constitution Check

**Before research — pass.** The checked-in constitution contains template placeholders only. No ratified gates or exceptions apply. Use the feature's explicit security, dependency and compatibility requirements as design checks.

**After design — pass for planning.** Existing modules and dependencies suffice for the proposed controller design. Authority, retention, durability and redaction have explicit enforcement points and validation scenarios. Pipeline execution and UX integration remain release checks. No constitution waiver requested.

## Project Structure

### Documentation

```text
specs/001-inbound-webhook-triggers/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/webhooks.md
└── quickstart.md
```

### Source code

```text
core/src/main/java/jenkins/webhooks/             registry, ingress, journal, dispatcher, listeners, settings and views
core/src/main/java/hudson/cli/                  four CLICommand extensions
core/src/main/java/hudson/model/                Queue and Executor enforcement for marked work
core/src/main/resources/jenkins/webhooks/       Jelly views, help and Messages.properties
core/src/main/resources/hudson/model/BuildAuthorizationToken/  conversion link and signing help
core/src/test/java/jenkins/webhooks/            pure rule, journal and projection tests
test/src/test/java/jenkins/webhooks/            controller integration and restart tests
test/src/test/resources/jenkins/webhooks/       provider fixtures
docs/                                           operator and migration guidance in AsciiDoc
```

Keep server-side CLI commands in core. Reuse the existing CLI client and war. Keep queue changes isolated to marked items.

## Phase 0 findings

[Research](research.md) records alternatives and decisions. The principal integration constraint is that Jenkins queue authentication can differ from submission authentication. The second is independent persistence of queue and delivery state.

## Phase 1 design

### Configuration and lifecycle · FR-01–05, FR-18–19, FR-21

Expose a Job action and GlobalConfiguration. Route all mutations through one service using the authenticated actor, optimistic revision checks and atomic registry replacement. Generate independent high-entropy secrets with SecureRandom. Invalidate rotated credentials at commit and recheck revision before admitting in-flight requests. Never bind creator, owner or ID from job XML. Use ItemListener for moves, copies and deletions. Invalidate references to deleted targets so name reuse cannot inherit authority. Preserve hooks during in-place config.xml, update-job, DSL and CasC updates. Test reload and copy with each supported integration.

Read jenkins.webhooks.enabled through SystemProperties. When false hide surfaces, reject intake, pause pending dispatch and callbacks and prevent queued webhook starts. Keep tracking existing runs and resume outstanding work on re-enable. Conversion reads Job.getAuthToken(), assigns converter ownership and leaves BuildAuthorizationToken unchanged through at least the 2028 LTS. Include the [Generic example](quickstart.md) in operator documentation and remote-trigger help.

### Admission and processing · FR-06–11

Implement [the wire contract](contracts/webhooks.md) and [state transitions](data-model.md). Verify against raw bytes before parsing. Persist only necessary verified replay inputs using controller ConfidentialKey facilities for encryption. Keep untrusted data out of logs. Force blobs before journal references. Batch commits with a short bounded flush interval, acknowledge only committed records and handle disk exhaustion with 503. Recover torn final records, stop intake on interior corruption and rebuild reservations before serving. Keep only pointers in the waiting queue. Monitor disk usage since waiting payloads alone can approach 49 GiB before protection overhead.

Use a resizable four-worker pool with controller shutdown hooks. Load latest rules, check enabled state again, evaluate filters and map once. Resolve distinct source and additional jobs independently. Construct ParametersAction using declared ParameterDefinitions, normal conversions, isValid and defaults. Reject invalid target values individually. Use ParameterizedJobMixIn.scheduleBuild2 for compatible jobs and record explicit unschedulable outcomes otherwise.

### Execution and recovery · FR-05, FR-09, FR-12

Resolve User.getById without creation and impersonate2 under ACL.as2. Deny unknown, disabled or unverifiable accounts, privileged fallback and missing Item.BUILD. Check replay actor separately. Persist dispatch intent before scheduling. Attach a Queue.QueueAction that separates distinct deliveries even with equal parameters, a controller-verified dispatch marker and a localized Cause displaying “Started by webhook name (delivery id) from source IP”.

For marked items enforce owner authentication before fallback in Queue.Item.authenticate2. Prepare identity outside the queue lock and deny stale or absent context. At executor handoff outside the lock, before user code, refresh identity and permissions and durably claim the dispatch once. Deny duplicate claims. Bind the claim to the queue/run identity. Propagate the restriction to child scheduling, credentials lookup and resumed execution. Validate plugin-specific paths with Pipeline maintainers and coordinate Graph View rendering with Pipeline UX. Block release for paths that can elevate identity.

QueueListener and RunListener capture cancellation, start and completion by marker. Hand off persistence outside queue locks. On startup reconcile saved queue items, run actions and claims before resuming workers. Requeue only unclaimed intents with no queue or run evidence. Never resubmit claimed work. Flag orphan claims for reconciliation if a crash leaves no run evidence. Test each boundary, including claim before user code. Ordinary builds retain existing authentication and queue behavior.

### Diagnostics and results · FR-13–17, FR-20

Use a dedicated scheduled callback executor with persisted deadlines and the contract's redirect and retry policy. Recheck administrative approvals on every attempt. Keep a single logical report across restarts. Build reader DTOs on demand. Mask sensitive keys recursively, credential-like values and matching mapped copies, strip URL credentials and sensitive query values, suppress opaque or unparseable content and escape all displayed text. Apply the same policy to reasons, audit, response excerpts and CLI. Keep replay inputs inaccessible to exported beans. Replay uses saved verified values and current rules without checking historical secrets.

Expose admin-only rolling outcome counts per minute, waiting gauge, acceptance and receive-to-start latency distributions and successful logical callbacks over finished callbacks. Avoid per-ID labels. Compare queue lock hold times against ordinary scheduling. Validate [quickstart scenarios](quickstart.md) before the targeted 23 February 2027 weekly and June 2027 LTS baseline.

## Complexity Tracking

No constitution violations. Durable dispatch and recovery address FR-08–09 and cannot be replaced by an in-memory worker pool.
