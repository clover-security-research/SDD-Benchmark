---
description: "Implementation tasks for Audit Log & Compliance Streaming"
---

# Tasks: Audit Log & Compliance Streaming

**Input**: [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [contracts](contracts/interfaces.md), and [quickstart](quickstart.md).

**Organization**: Each story has an independent acceptance check. Paths are repository-relative. Proposed new filenames identify implementation targets. [P] identifies tasks that can run concurrently once their listed prerequisites are complete.

## Phase 1 — Setup

- [X] T001 Run `make help` and review `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`, and `docs/guidelines-refactoring.md` before implementation. Use the GitHub and GitLab precedents recorded in `specs/001-audit-compliance-streaming/research.md`.
- [X] T002 Create the 1.29 privileged-action inventory in `specs/001-audit-compliance-streaming/action-inventory.md`. Map every family in FR-001 to its web, API, Git, or worker entry points, mutation and denial boundaries, attribution, event-time scope, safe fields, and failure behavior. Identify writes across stores and paths that issue credentials.

## Phase 2 — Foundational

- [X] T003 [P] Add operator-only compliance, verification, journal, egress allowlist, and mTLS settings in `modules/setting/audit.go` and `custom/conf/app.example.ini`. Use the operator contract defaults and preserve legacy audit settings.
- [X] T004 [P] Create the append-only compliance event and prepared-operation models in `models/audit/compliance_event.go` and `models/audit/prepared_operation.go`. Apply the canonical definitions in [data-model.md](data-model.md) for `Event.ID`, `Event.sequence`, `Event.epoch`, `Event.timestamp`, `Event.action`, `Event.outcome`, `Event.actor type/ID`, `Event.credential type/ID and owner`, `Event.impersonator`, `Event.IP`, `Event.target type/ID`, `Event.org ID or instance scope`, `Event.schema version`, `Event.context`, `Prepared operation.Operation ID`, `Prepared operation.actor and scope projections`, `Prepared operation.expected old/new state references`, `Prepared operation.reserved event IDs`, and `Prepared operation.finalization status`. Add the scope, sequence, and filter indexes and keep legacy storage isolated.
- [X] T005 Implement the protected journal protocol and operator-provisioned journal in `services/audit/compliance_journal.go` according to `specs/001-audit-compliance-streaming/contracts/interfaces.md`. Apply [data-model.md](data-model.md) definitions for `Integrity journal.Epoch`, `Integrity journal.hash schema`, `Integrity journal.ordered sequence and digest commitments`, `Integrity journal.previous commitment`, `Integrity journal.independent monotonic head`, `Integrity journal.operation receipts`, and `Integrity journal.boundary markers`. Use versioned canonical SHA-256 commitments, authenticated idempotent appends, separate read and append privileges, and persistent instance identity. Reject journal reinitialization for an existing instance.
- [X] T006 Add DB-backed coverage epochs and shared cleanup guard in `models/audit/compliance_control.go`. Register foundational tables in `modelmigration/v29/v370.go` and `modelmigration/migrations.go`. Keep legacy cleanup isolated in `services/cron/tasks_extended.go`.
- [ ] T007 Integrate activation and receipt recovery in `routers/init.go` and `services/audit/compliance_lifecycle.go`. Record signed boundaries for disabled capture and disabled verification, preserve evidence and holds, and reconcile against the trusted head before resuming capture. Gate compliance access, capture, delivery, and ordinary cleanup.

## Phase 3 — US1 Investigate privileged activity (P1)

**Goal**: Capture attributable, sanitized evidence and let entitled administrators investigate and export it.

**Independent test**: Exercise covered successes and denials across two orgs and instance scope. Inject capture failures, attempt cross-org cursor reuse, stream filtered evidence with nested secret sentinels, and revoke access mid-export.

- [X] T008 [P] [US1] Add investigation and export contract tests for both route families in `tests/integration/audit_compliance_read_test.go`. Cover role and cursor boundaries, combined filters, snapshot ordering, NDJSON headers and payload, and interruption after role loss.
- [ ] T009 [P] [US1] Add inventory-driven acceptance and failure cases in `tests/integration/audit_compliance_capture_test.go` and typed-projection tests in `services/audit/compliance_projection_test.go`. Cover commit failure, denied and anonymous requests, interrupted external writes, transfer projections, historical attribution, and redaction across common fields and nested context.
- [ ] T010 [US1] Implement typed per-action projections with baseline and configured nested masking in `services/audit/compliance_projection.go` and attribution in `services/audit/actor.go`. Use inventory schemas, allowlisted values, stable identifiers, and safe before/after fields. Apply the sanitized projection consistently to persistence and every output.
- [ ] T011 [US1] Implement error-returning capture in `services/audit/compliance_capture.go` using the caller transaction in `models/db/context.go`. Share the commit boundary with delivery work when US2 enables it. Record denied outcomes outside reverted transactions with safely resolved scope and payload-free faults if recording fails. Correlate DB receipts with protected prepares, commits, and aborts.
- [ ] T012 [US1] Implement recoverable external-write preparation and finalization in `services/audit/compliance_operation.go`. Bind the expected state and reserved IDs, resolve under the resource lock or against authoritative receipts, keep unresolved work visible and block conflicting writes, and publish only finalized events.
- [ ] T013 [US1] Wire authentication outcomes, credential and secret changes, site privileges, service-account designation, and org membership into the capture boundary using the inventory paths anchored at `routers/web/auth/auth.go`, `routers/common/middleware.go`, and `routers/api/v1/api.go`. Restrict designation to site admins and release issued credentials only after durable capture.
- [ ] T014 [US1] Wire repository creation, deletion, transfer, visibility and protected settings, plus package, runner and privileged workflow actions through the exact boundaries from the inventory. Start with `services/repository/transfer.go` and the package and Actions routes in `routers/api/v1/api.go`. Stage or compensate cross-store operations and finalize mutually scoped transfer projections together.
- [ ] T015 [US1] Wire protected ref mutations through `routers/private/hook_pre_receive.go`, `routers/private/hook_post_receive.go`, `routers/private/hook_proc_receive.go`, and the inventory's internal ref paths. Prepare before the write, reconcile the exact accepted subset and cover authorized and denied outcomes.
- [X] T016 [US1] Implement authorized keyset traversal and bounded export read fences in `models/audit/compliance_read.go` and `services/audit/compliance_read.go`. Apply [data-model.md](data-model.md) definitions for `Read fence.Export identifier`, `Read fence.actor`, `Read fence.authorized scope`, `Read fence.watermark`, `Read fence.minimum required sequence`, and `Read fence.lease expiry`. Acquire the lease under the shared guard, bind cursors per contract and reauthorize each chunk.
- [X] T017 [US1] Wire scoped investigation and NDJSON export from `routers/web/web.go`, `routers/web/admin/audit.go`, and `routers/web/org/setting/audit.go` through `routers/web/shared/audit/compliance.go`. Validate access before parsing scope-sensitive inputs and terminate partial streams abnormally. Preserve access to legacy views under their existing settings.
- [X] T018 [US1] Add investigation navigation, combined filters, page links and export affordances in `templates/admin/audit/compliance.tmpl`, `templates/org/settings/audit_logs.tmpl`, and `options/locale/locale_en-US.json`.

## Phase 4 — US2 Stream evidence to a SIEM (P2)

**Goal**: Deliver each event to its eligible destinations and expose health within each owning scope.

**Independent test**: Configure site and org test receivers, interrupt one and restart Gitea, then confirm independent progress, replay with stable IDs, and fenced replacement. Verify rejection of disallowed addresses and invalid TLS identities.

- [X] T019 [P] [US2] Add destination route and lifecycle contract tests in `tests/integration/audit_compliance_destination_test.go`. Assert scoped permissions and health, audited replacement/removal, generation fencing, restart recovery, deadline behavior, and unaffected receiver progress.
- [X] T020 [P] [US2] Add receiver contract tests in `services/audit/compliance_transport_test.go` with controlled HTTPS and TLS syslog receivers. Check framing, acknowledgement semantics, credential-free probes, TLS rejection, redirect refusal, and dial-time policy enforcement on changed DNS results.
- [X] T021 [US2] Add destination and outbox models in `models/audit/compliance_delivery.go` and upgrade registration in `modelmigration/v29/v370.go`. Apply [data-model.md](data-model.md) definitions for `Destination.Scope key`, `Destination.generation`, `Destination.transport`, `Destination.endpoint`, `Destination.secret reference`, `Destination.health`, `Destination.timestamps`, `Delivery.Event ID`, `Delivery.destination generation`, `Delivery.state`, `Delivery.initial failure time`, `Delivery.next attempt`, `Delivery.fenced lease`, `Delivery.attempts`, and `Delivery.safe error classification`. Index due work and event-level pending checks and store bearer material encrypted.
- [X] T022 [US2] Populate additive site and event-time org outbox work atomically in `services/audit/compliance_capture.go`. Implement activation sequence, fenced cancellation, and safe attributable destination setting events in `services/audit/compliance_destination.go`.
- [X] T023 [P] [US2] Implement HTTPS NDJSON and octet-counted TLS syslog transports in `services/audit/compliance_transport.go` after T020. Reuse `modules/egress/policy/policy.go` address checks with default-deny allowlist, recheck at dial time, enforce TLS peer identity before credentials or payload, and disable redirects and implicit proxies.
- [X] T024 [US2] Implement durable bounded leases, independent batching/retry, periodic credential-free probes and scope-local status in `services/audit/compliance_delivery.go` and `services/cron/tasks_extended.go`. Enforce generation fences before network side effects and settlement, the first-failure retry deadline, and operator activation gates.
- [X] T025 [US2] Wire destination view/save/remove/probe routes in `routers/web/web.go` and `routers/web/shared/audit/compliance_destination.go`. Add scoped status and forms in `templates/admin/audit/destination.tmpl` and `options/locale/locale_en-US.json` using the existing site and org navigation.

## Phase 5 — US3 Preserve evidence and verify integrity (P3)

**Goal**: Enforce retention and holds and show verified coverage and site usage.

**Independent test**: Purge aged records under overlapping holds and pending deliveries, lift holds individually, verify authorized removals, and confirm integrity failures on unexplained edits, insertions, reorderings and tail deletion in disposable copies.

- [X] T026 [P] [US3] Add site policy, hold, usage and integrity route contract tests in `tests/integration/audit_compliance_policy_test.go`. Cover site-only access, active hold combinations and lift history, safe setting audit events, pending/leased delivery protection and active export fences.
- [X] T027 [P] [US3] Add integrity verification and crash recovery tests in `services/audit/compliance_integrity_test.go`. Cover authorized purge, missing or unresolved receipts, replays, unexplained edits/inserts/reordering/tail deletions and disabled coverage intervals.
- [X] T028 [US3] Implement retention, hold and usage models in `models/audit/compliance_retention.go` and `models/audit/compliance_usage.go`, updating `modelmigration/v29/v370.go`. Apply [data-model.md](data-model.md) definitions for `Retention and hold.policy age`, `Retention and hold.policy revision`, `Retention and hold.Hold ID`, `Retention and hold.org/user/from/to criteria`, `Retention and hold.creator and creation time`, `Retention and hold.lift actor/time`, `Daily aggregate.UTC date`, `Daily aggregate.event count`, `Daily aggregate.query/export count`, `Daily aggregate.accepted/failed delivery totals`, and `Daily aggregate.retained and held counts`.
- [X] T029 [US3] Serialize policy and hold updates with the shared cleanup guard and audit their safe prior and new values in `services/audit/compliance_policy.go`. Connect site-configured redaction changes to `services/audit/compliance_projection.go` and preserve audited operator verification boundaries.
- [X] T030 [US3] Implement guarded, batched retention and protected purge receipts in `services/audit/compliance_purge.go` and schedule cleanup in `services/cron/tasks_extended.go`. Recheck age, all active holds, delivery state, and export leases before deletion. Record authorization for exact sequence/digest references and reconcile against durable transaction evidence.
- [X] T031 [US3] Implement coverage and on-demand verification in `services/audit/compliance_verify.go`. Reconcile canonical ordered commitments and authorized purges against the independent head, distinguish unresolved receipts from missing committed evidence, and report capture and verification gaps.
- [X] T032 [US3] Wire idempotent capture and delivery counters plus query/export and retention metrics in `services/audit/compliance_usage.go`, `services/audit/compliance_capture.go`, `services/audit/compliance_read.go`, and `services/audit/compliance_delivery.go`. Keep aggregate metrics site-only.
- [X] T033 [US3] Add site-only policy, redaction, holds, verification and usage routes in `routers/web/admin/audit_compliance_policy.go` and `routers/web/web.go`. Add the corresponding screens in `templates/admin/audit/policy.tmpl`, `templates/admin/audit/integrity.tmpl`, `templates/admin/audit/usage.tmpl`, and `options/locale/locale_en-US.json`.

## Phase 6 — Polish and cross-cutting validation

- [X] T034 Document operator activation, journal provisioning and coordinated restore, delivery setup, and coverage gaps in `docs/compliance-audit.md`. Include the documented difference between HTTPS acceptance and syslog transport success.
- [X] T035 Run focused audit regression and integration checks from `specs/001-audit-compliance-streaming/quickstart.md` across supported databases. Verify representative combined-filter index plans and upgrade behavior. Run `make fmt`, `make lint-go` and `make lint-templates` for the affected files.
- [ ] T036 Run the performance, recovery and five-admin usability pilot in `specs/001-audit-compliance-streaming/quickstart.md` and record measured results against SC-001 through SC-005 in `specs/001-audit-compliance-streaming/pilot-results.md`.

## Dependencies and execution order

- Setup → foundation → US1 → US2 → US3 → final validation. Within foundation, T005 and T006 follow the settings and model definitions. T007 needs both.
- US1 provides finalized events and read fences. T016 needs the foundation and the event shape from T010 and can proceed alongside mutation integration. T017 needs T016 and T018 follows T017. Validate the story after all capture paths are reachable.
- US2 uses the US1 capture boundary and scopes. T024 needs T021–T023 and T025 needs the lifecycle and worker status from T022 and T024.
- US3 cleanup depends on the US1 read fences and US2 outbox states. T030 needs T028–T029. T031 needs T030's receipt lifecycle. T032 needs T028 and the capture/read/delivery boundaries. T033 needs the policy, verification and usage services.
- Write each story's specified tests first and verify that they fail for the expected missing behavior. Use independent fixture states for each story's acceptance check.

## Parallel examples

| Story | Independent work |
| --- | --- |
| US1 | T008 read contract tests and T009 capture/projection tests |
| US2 | T019 destination lifecycle tests and T020 receiver contract tests. After T020, T023 transports can proceed alongside T021 storage. |
| US3 | T026 site policy route tests and T027 integrity/recovery tests |

## Implementation strategy

Complete setup and foundation, then deliver US1 as the investigation MVP. Validate capture failure handling, scope isolation and streamed results before adding US2 delivery. Add US3 preservation, verification and usage after the outbox and export fences are available. Use final validation to qualify the complete 1.29 release scope.
