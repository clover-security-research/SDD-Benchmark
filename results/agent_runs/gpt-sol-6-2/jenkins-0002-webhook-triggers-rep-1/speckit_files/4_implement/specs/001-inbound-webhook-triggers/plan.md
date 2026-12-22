# Implementation Plan: Inbound Webhook Triggers

**Feature branch from Spec Kit** — `001-inbound-webhook-triggers` (checkout at detached HEAD)  
**Date** — 2026-12-08  
**Input** — [Feature specification](spec.md)

## Summary

Add first-party inbound webhooks to Jenkins core. Authenticate provider deliveries and commit acceptance before asynchronous matching, parameter validation and dispatch. Use the hook owner's current Jenkins identity, track builds through queue and run lifecycle events, and aggregate results for approved callbacks. Expose per-job management, history and redelivery through Jenkins UI, JSON API and CLI.

## Technical Context

| Area | Design |
| --- | --- |
| Language and build | Java on JDK 21 and 25 as in Jenkins CI, Jelly views and localized Messages.properties, Maven reactor |
| Dependencies | Stapler, Jenkins extension and ACL APIs, JCA, Java HTTP client, bundled JSON and Jenkins XStream/Secret |
| Storage | Job config.xml for definitions, global descriptor XML for settings, protected atomic operational journal under JENKINS_HOME |
| Tests | JUnit with JenkinsRule and restart harness, authorization and HTTP fixtures, integration checks in the test module |
| Platform | Existing Jenkins controller platforms and supported job implementations |
| Performance | At 50 valid deliveries/s, p99 acknowledgment ≤200 ms with capacity. Median push-to-start <5 s in partner trials. Bound pending work to 10,000 and body reads to 5 MiB. |
| Constraints | Preserve existing remote build token behavior through at least 2028 LTS. No new runtime library or plugin dependency. Keep queue lock use within normal scheduling operations. |
| Scope | Four presets, twenty hooks per job, all job types, Jenkins management interfaces, provider and callback HTTP contracts |

## Constitution Check

- Before research, the repository constitution contained only unratified template placeholders. No project-specific gate could be applied.
- After design, the plan uses existing Jenkins modules, authorization and serialization conventions. It retains the specified compatibility, dependency and queue-lock constraints. The plan does not require a constitution amendment.

## Project Structure

```text
specs/001-inbound-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    ├── ingress-and-callback.md
    └── management.md
core/src/main/java/jenkins/webhooks/       # Proposed feature package
core/src/main/java/hudson/cli/             # Existing CLI conventions
core/src/main/java/hudson/model/           # Existing job, queue and run integration
core/src/main/java/jenkins/model/          # Existing scheduling and action integration
core/src/main/resources/jenkins/webhooks/  # Proposed Jelly, help and translations
test/src/test/java/jenkins/webhooks/       # Proposed controller integration tests
```

Keep feature services in core and narrowly integrate with Job, Queue and Run where lifecycle hooks require it. Use the existing WAR and test reactor modules.

## Phase 0 — Research

[Research decisions](research.md) resolve storage, authorization, provider compatibility, callbacks and metrics within the existing checkout.

## Phase 1 — Design

1. **Configuration and entry points (FR-001–004, FR-013–016, FR-018).** Implement one validated job property and one shared management service for UI and CLI operations. Validate staged XML before replacing live configuration. Rebuild the global ID index on startup and maintain it on save, rename, copy and delete. Reject collisions before publication. Expose read-only API projections and protect authenticated mutations with standard Jenkins POST and crumb handling. Apply the global flag to ingress, UI, API, CLI and worker startup. Use localized Jelly for job controls, System settings, migration help and the placeholder Generic example.
2. **Acceptance and matching (FR-004–007, FR-011, FR-017).** Resolve the hook, enforce streaming limits, authenticate exact bytes and validate the signed query before decoding. Record attempts with an atomic capacity reservation and ID claim. Commit the protected input and received disposition before 202, then release work to a bounded executor after the acknowledgment is committed. Startup rebuilds claim and pending indexes from durable records. Compile filters and path expressions on configuration changes. Overlay verified query values, remove reserved callback data and validate each job's declared parameter values through its supported parameter definitions. Preserve defaults for absent values and report unsupported explicit values as target validation failures.
3. **Scheduling and restart (FR-008, FR-012, FR-017, SC-002).** Resolve the owner's current authentication and primary Read/Build first. Recheck each target under that identity and schedule through normal Jenkins buildability and quiet-period semantics. Use a persisted QueueAction correlation key to prevent merging distinct work and to identify retries of the same target. Carry CauseAction and standard exported Cause fields. Resolve webhook run authentication in the QueueItemAuthenticator path with owner precedence and fail closed on revocation or lookup failure. Keep non-webhook scheduling behavior intact.
4. **Durable handoff (SC-002).** Write target intent before invoking scheduling. Gate webhook items from execution until the returned queue ID and correlation key are committed as a journal receipt outside the queue lock. On restart, reconcile queue and run markers before workers or gated items proceed. With intent alone and no marker, retry because an item could not pass the gate. With intent and a loaded item, adopt it and commit the receipt before release. With a receipt, never enqueue again for that target. If the queue checkpoint omitted a receipted item and no run exists, restore only the checkpointed identity when recoverable or record terminal ABORTED with an interrupted-handoff reason. Gate early execution and verify cancellation and queue-to-run transitions across restart. Keep listener callbacks under lock limited to capturing identifiers and notifying background work.
5. **History and redelivery (FR-011–012).** Serve sanitized DTOs from the same projection service for UI and API. Check source ACL and per-target Read access at projection time. Redelivery authorizes the actor against all current configured targets before creating an independent work item, then uses the owner's current permissions at dispatch. Maintain references through restart, prune completed records by configured retention and record audit field names only.
6. **Callbacks and observability (FR-009–010, FR-016).** Track queue cancellation and run terminal events, persist terminal states and create a single callback work item after all admitted targets finish. Resolve effective destination using contract precedence. Enforce approval at each connection, including redirects, and use separate bounded callback execution with persisted retry deadlines. Expose controller-level rolling outcome rates, acceptance latency, pending depth, time to build start and callback success rate without job or delivery labels. Evaluate SC-003 with representative partner trials and SC-005 against pre-release support and migration baselines.
7. **Compatibility and validation.** Test Freestyle, Pipeline and non-buildable jobs, XML import/export, CLI paths and Job DSL/JCasC compatibility in plugin-equipped validation environments. Verify exported Cause rendering with Pipeline Graph View as a release integration checkpoint. Use the [validation guide](quickstart.md) for functional, restart and performance acceptance.

Design references — [Data model](data-model.md), [HTTP contract](contracts/ingress-and-callback.md), [management contract](contracts/management.md).
