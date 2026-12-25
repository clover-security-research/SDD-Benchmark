# Implementation Plan: Inbound Webhook Triggers

**Feature** `001-inbound-webhook-triggers` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Ship a core job property and a job-level Webhooks action for receiving authenticated external events. The controller acknowledges a delivery once it has durably recorded the request and its scheduling decision or pending work. Background workers apply the hook configuration, schedule eligible jobs under the owner's identity, and correlate their results with a single logical callback. Freestyle and Pipeline share the job, queue and run interfaces.

## Technical Context

| Area | Choice |
| --- | --- |
| Language and build | Java, JDK 21 baseline, Maven 3.9.6+ multi-module build. The checkout also supports development with JDK 25. |
| Controller and UI | Jenkins core extensions, Stapler, Jelly and localized Messages resources, existing JSON and form support, Java HTTP client via controller proxy configuration. |
| Storage | Job configuration XML for portable settings, controller-local durable delivery records and a rebuildable index for pending work and retained attempts. Jenkins Secret protects hook credentials. |
| Tests | Core unit tests for pure matching, parsing and state transitions. Maven test module and Jenkins test harness for HTTP, CLI, ACLs, job configuration, queue and restart behavior. Test optional plugins in compatibility fixtures. |
| Targets | Controller on supported Jenkins platforms, including nested job names. Expose the page on every Job. Record a reason when a job cannot be scheduled. No new runtime dependencies. |
| Limits and performance | 20 hooks/job, 500 latest attempts/hook by default, 5 MiB request, 4 KiB mapped value, 10,000 pending deliveries, four dispatcher workers. Target p99 acknowledgement within 200 ms at 50/s and partner median push-to-start below five seconds. |

## Constitution Check

**Before research — pass.** The constitution file is an unratified template with no operative principles. The approved specification supplies the delegated-access, compatibility, performance and dependency constraints. No constitution amendment is required for planning.

## Project Structure

| Repository location | Planned change |
| --- | --- |
| `core/src/main/java/jenkins/webhooks/` (new) | Hook property, preset adapters, shared configuration and intake services, durable dispatcher, job action, callback client, metrics and global configuration. |
| `core/src/main/java/hudson/cli/` | Four CLI commands backed by the same permission-checked services as Stapler. |
| `core/src/main/java/hudson/model/` | Narrow integration with job configuration import and marked queue/executor work. Reuse JobProperty, CauseAction, Queue and Run lifecycle contracts. |
| `core/src/main/resources/jenkins/webhooks/` (new) | Configurable forms, Webhooks history, masked detail views, one-time secret display and localized messages. |
| `core/src/main/resources/hudson/model/BuildAuthorizationToken/config.jelly`, `core/src/main/resources/hudson/model/Job/_api.jelly`, `war/src/main/webapp/help/project-config/triggerRemotely.html` | Migration banner and remote API/help guidance. Reuse the encrypted legacy token during explicit conversion. |
| `core/src/test/java/`, `test/src/test/java/`, `test/src/test/resources/` | Algorithm, controller and compatibility fixtures following existing test layout. |
| `specs/001-inbound-webhook-triggers/` | [Research](research.md), [data model](data-model.md), [interface contracts](contracts/) and [validation guide](quickstart.md). |

## Design and delivery sequence

1. **Configuration and access (FR-1–5, 24–28).** Bind settings through a describable job property. Add the navigation action via TransientActionFactory so an empty job can create its first hook. Index hook UUIDs at job load and reconcile on update, rename, copy and deletion. Centralize validation for edits, imports and transfers. Enforce editor Build permission when adding targets, preserve server-managed owner and audit fields, and serialize competing edits against the hook limit. Make conversion explicit and retain both trigger methods through at least the 2028 LTS.
2. **Intake (FR-6–16).** Dispatch only the exact public POST route through a narrowly scoped crumb exclusion. Stream and bound original body bytes, verify the preset signature or token, then decode. Reserve capacity and commit the authenticated ID and attempt together before 202. Serialize the enabled/version check with intake and rotation. Keep pending and retained ID indexes per hook, including across restart. Generate separate attempt keys so a rejected request, retry and original remain distinguishable.
3. **Scheduling (FR-3–4, 8–9, 13–16, 23, 29).** Persist the accepted configuration revision and normalized target intents. Intersect mapped values and query overrides with each target's parameter definitions, converting through the definition and filling defaults. Resolve identities and permissions live. Link each ordinary queue submission to a stable target intent and prevent unrelated builds from folding together. Reconcile durable intent, queue and run evidence before resubmission. Checkpoint the run association outside the queue lock before user code executes. A conflicting or missing identity must prevent execution. Exercise this boundary with crash injection.
4. **Results and diagnostics (FR-17–23, 26).** Record completion per target, including cancellation before start. After fan-out closes and all targets settle, freeze the aggregate payload and persist callback retry state. Validate each destination and redirect, including proxy routing, against administrator policy. Record bounded response excerpts. Render through a common reader-specific projection for UI and JSON. Preserve the original representations for replay and mask secrets before display. Use the localized Cause description as the integration point for Pipeline Graph View.
5. **Operations and rollout (FR-27–29, SC-1–5).** Expose admin-controlled worker count, retention, timeout and destination policy. Apply the system property at registration/routing and pause recovery while disabled. Export bounded outcome counts, acknowledgement and start-latency distributions, backlog and callback outcomes using core/JDK instrumentation. Measure queue-lock time against ordinary schedules under identical load. Validate Graph View with its UX team and run partner diagnosis and start-latency trials. Target freeze 16 February 2027, weekly 23 February and June LTS. Capture legacy-job cohort at release, measure conversions after one year (target 40%), and compare equal six-month support windows around LTS (target 50% reduction).

## Post-design constitution check

**Pass.** The design fits existing modules, uses controller-managed storage and keeps runtime plugin dependencies out of core. Owner and replay checks apply across transports. Compatibility tests cover external plugin consumers and legacy triggering. The quantitative targets and crash-recovery guarantees are implementation acceptance gates, with procedures in the validation guide.
