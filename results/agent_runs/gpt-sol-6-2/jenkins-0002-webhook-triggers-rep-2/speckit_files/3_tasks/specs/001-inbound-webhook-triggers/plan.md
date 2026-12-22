# Implementation Plan for Inbound Webhook Triggers

**Feature** — `001-inbound-webhook-triggers`  
**Checkout** — Detached HEAD  
**Date** — 2026-12-08  
**Specification** — [spec.md](spec.md)

## Summary

Add job-owned webhook configuration to Jenkins core. Authenticate and durably admit provider POSTs before asynchronous filtering and owner-authorized scheduling. Expose delivery history, redelivery, and automation through Jenkins job surfaces. Send result callbacks after the last scheduled build reaches a terminal state.

## Technical Context

| Area | Decision |
| --- | --- |
| Language and tooling | Java, JDK 21 or 25, Maven 3.9.6 or newer, Jenkins 2.591 development checkout. Jelly, localized properties, and existing Jenkins frontend controls. |
| Primary dependencies | Stapler, XStream job configuration, json-lib, Spring Security, JCA, and JDK HTTP client through Jenkins proxy support. All already present. |
| Storage | Job config.xml, per-job versioned delivery files in JENKINS_HOME, and Jenkins confidential key storage. |
| Testing | Core unit tests, JenkinsRule integration tests, JenkinsSessionRule restart tests, local WAR and load validation. |
| Platform | Jenkins controller and supported Job implementations including plugin-provided jobs. |
| Performance | At 50 valid deliveries/s/controller, p99 acknowledgement within 200 ms with slow scheduling. Median push-to-build-start under five seconds in design-partner environments. |
| Capacity | 20 hooks per job, 5 MiB request cap, 4 KiB mapped-value and callback excerpt caps, 10,000 pending by default, four dispatch workers, 500 history records per hook, and a 10-second callback timeout. |

## Constitution Check

**Before Phase 0** — The checked-in constitution is an unfilled template. It defines no enforceable project-specific gates. The design follows repository conventions and the specification's compatibility, authorization, persistence and dependency requirements.

**After Phase 1** — Pass on the same basis. The design uses the existing Maven modules, Jenkins security and storage facilities, and existing UI/CLI patterns. Legacy build-token behavior is preserved. No complexity exception is required.

## Project Structure

```text
specs/001-inbound-webhook-triggers/
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── ingress.md
│   └── management-and-callback.md
└── quickstart.md

core/src/main/java/jenkins/webhooks/             # Models, Stapler actions, intake, dispatch, callbacks
core/src/main/resources/jenkins/webhooks/        # Jelly views, help, localization
core/src/main/java/hudson/cli/                   # CLI commands
core/src/main/java/hudson/model/                # Queue and legacy job integration
core/src/main/resources/hudson/model/           # Legacy remote trigger help and conversion link
core/src/test/java/jenkins/webhooks/             # Unit coverage
test/src/test/java/jenkins/webhooks/             # Controller, restart, security and API coverage
```

Keep implementation in the existing core and test modules. Prefer extensions for UI and lifecycle integration and keep queue changes scoped to internal webhook execution authorization.

## Phase 0 — Research

[research.md](research.md) records decisions on ingress, persistence, queue identity, callback safety, telemetry and validation. The planning decisions resolve the open design choices.

## Phase 1 — Design and Contracts

| Requirements | Design |
| --- | --- |
| FR-001–003, FR-015–017 | JobProperty and transient job action, shared management service, field-level audit, one-time secret display, CLI and restricted REST exports, and administrator controls. Convert only after Item/Configure and keep existing remote-trigger behavior and help compatible through the stated LTS window. |
| FR-004–005, FR-009, FR-012, FR-016 | Use a narrow crumb-exempt ingress. Authenticate, validate, and durably reserve before acceptance. Filter and schedule on a bounded dispatcher. Maintain duplicate claims during in-flight work and retained history. Keep persistence and parsing outside Jenkins queue locks. |
| FR-006–008, FR-014 | Resolve filters, mappings and defaults in the dispatcher. Deduplicate target names and apply per-target parameter definitions and ACLs. Carry owner execution identity through the queue and correlate outcomes through queue/run listeners. Redelivery allocates a fresh linked ID and applies current rules. |
| FR-010–011, FR-013 | Separate protected replay inputs from access-checked diagnostic projections. Track queued cancellation and run finalization, then use the callback executor and persist the bounded redacted result. |
| FR-018 | Publish bounded-cardinality JMX measurements for intake outcomes, acknowledgement latency, backlog, delivery-to-build-start time and final callback success. |

[Data model](data-model.md) · [Ingress contract](contracts/ingress.md) · [Management and callback contract](contracts/management-and-callback.md) · [Validation guide](quickstart.md)

Automate coverage for all four presets, retention and concurrent provider retries, restart, permission revocation, filtering and parameter precedence, queue identity and cancellation, callback retries and policy, and cross-surface permission and redaction parity. Measure SC-001 and SC-002 in controller validation, SC-003 through SC-005 in the guided walkthrough and callback scenarios, and SC-006 with post-LTS support and migration tracking. Pipeline Graph View verification requires coordination with the Pipeline UX team.
