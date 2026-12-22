# Implementation Plan — Inbound Webhook Triggers

**Feature identifier** — `001-inbound-webhook-triggers`  
**Checkout** — Detached HEAD at `013d202165`  
**Date** — 2026-12-08  
**Specification** — [spec.md](spec.md)

## Summary

Add job-owned webhook configuration to Jenkins core. Authenticate each provider's delivery and durably acknowledge it before filtering and scheduling. Route builds through Jenkins under the recorded owner's identity, expose permission-filtered history and replay, and deliver aggregate results through an administrator-approved callback path.

## Technical Context

- **Language and tooling** — Java, JDK 21 or 25 for development, Maven 3.9.6 or later and the existing reactor, Jelly/Stapler views and localized messages.
- **Dependencies** — Existing Jenkins core APIs, JCA, Jenkins JSON, servlet and Stapler APIs. No runtime additions.
- **Storage** — JobProperty and Secret in job XML, GlobalConfiguration for controller settings, append journal and checkpoint under JENKINS_HOME for delivery data.
- **Testing** — Core unit tests, Jenkins Test Harness integration and restart tests, and WAR validation on a local controller.
- **Deployment** — Existing Jenkins controller, including context paths, reverse proxies, and configured outbound proxy.
- **Performance** — 50 valid deliveries per second at p99 acceptance ≤200 ms. Cap intake at 10,000 pending deliveries. Do webhook I/O and payload processing outside the build queue lock.
- **Scope** — Four provider presets, Freestyle and Pipeline, 20 hooks per job, four workers and 500 visible attempts per hook by default.

## Constitution Check

The constitution file is an unfilled template. No ratified project-specific gates apply. Before research, treat FR-030, the feature authorization and durability rules, and repository module conventions as binding inputs. After design, the plan stays within the existing modules and library set. Persistence, callbacks and payload work run outside the queue lock. Authorization, restart handling, proxy enforcement and the latency target remain implementation acceptance gates.

## Project Structure

```text
specs/001-inbound-webhook-triggers/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/webhooks.md
└── quickstart.md

core/src/main/java/jenkins/webhooks/     # Hook model, ingress, processing, history and callback
core/src/main/java/hudson/cli/           # Webhook CLI commands
core/src/main/resources/jenkins/webhooks/ # Jelly, localized messages and settings
core/src/main/resources/hudson/model/   # Legacy trigger help and conversion entry point
core/src/test/java/jenkins/webhooks/     # Parsing, state transitions, policy and storage tests
test/src/test/java/jenkins/webhooks/     # Jenkins routing, ACL, restart and UI integration
```

Use native Jenkins extensions. Keep plugin-specific compatibility checks in integration validation using existing test infrastructure. Coordinate Pipeline Graph View rendering with its maintainers using the persisted, exported webhook Cause.

## Phase 0 — Research

[Research decisions](research.md) cover extension points, durable acceptance and crash ambiguity, owner identity, provider normalization and outbound enforcement.

## Phase 1 — Design

1. **Configuration and administration (FR-001–005, 024–028).** Persist hooks on Job. Use a TransientActionFactory and Stapler/Jelly views with explicit Read or Configure checks. Keep hook ID and owner immutable on ordinary edits. Allocate unique IDs, update the hook registry on item lifecycle changes and serialize mutations to enforce the cap. Reuse the same service for UI, CLI and API. Job copies get fresh IDs and disabled hooks pending explicit setup. Legacy conversion creates an enabled Generic hook with the existing token while leaving legacy authorization in place. Preserve encrypted XML round trips and prevent XML-backed job edits from bypassing owner and ID invariants. Verify that Pipeline properties() preserves hook configuration during reconciliation, and check Job DSL and JCasC behavior with their existing extension mechanisms.
2. **Intake (FR-006–011, 016, 027, 030).** Match the exact ingress route, resolve hook, authenticate, parse, then atomically classify, reserve and commit. Journal acknowledgement waits for disk durability. Bound request memory and ingress concurrency. Reject durable storage failures with retryable 503. Use the feature switch at every entry point and suspend background dispatch when disabled.
3. **Processing (FR-003–004, 007, 009, 012–015, 023, 026).** Resolve provider fields, run event and ref filters, evaluate mappings and query overrides and bind per target through job parameter definitions. Resolve target names anew under current ACLs. Process each target with durable intent and a queue/run marker. Respect normal quiet periods, parameter defaults and scheduling vetoes. Resolve current realm details with SecurityRealm.loadUserByUsername2, fail closed on unknown or disabled accounts, and enforce owner authentication plus an explicit veto before execution. Recheck the replay requester where applicable. Queue authentication alone cannot veto execution. Replay performs the same pipeline using its requester and current hook settings.
4. **Lifecycle and callbacks (FR-017–020).** Queue and run listeners capture IDs and changes and hand them off without persistence or network activity in queue callbacks. Reconcile from queue and Run state at startup before releasing dispatch. Resolve all targets and started build results before creating a single durable callback record. A separate bounded executor enforces destination policy and deadline per hop, resumes eligible attempts after restart, and records final redacted diagnostics.
5. **Diagnostics and operations (FR-021–023, 029).** Project history per viewer and prevent cross-job disclosure through target details. Maintain audit rows containing actor, timestamp and changed field names. Export bounded-cardinality counters and timing distributions through the controller's existing monitoring conventions. Document redelivery, the Generic sender example, legacy conversion and Bitbucket Data Center compatibility.
6. **Validation.** Exercise the [interface contract](contracts/webhooks.md), [state model](data-model.md) and [quickstart](quickstart.md). Measure SC-001 and SC-002 under concurrency, queue pressure and injected restart points. Validate the callback and diagnostic usability criteria in a staging instance. Track build-start latency in design-partner telemetry and adoption/support outcomes after release.
