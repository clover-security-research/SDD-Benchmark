---
description: "Implementation tasks for Compliance Export & eDiscovery API"
---

# Tasks for Compliance Export & eDiscovery API

**Inputs** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [REST contract](contracts/api.md), [bundle contract](contracts/bundle.md), and [quickstart](quickstart.md).

Paths are repository-relative. `[P]` identifies work that can run concurrently at its dependency checkpoint. Write each story's regression tests before its implementation and confirm they fail for the expected reason.

## Phase 1 — Setup

- [X] T001 Define default-off rollout, Cloud realm enrollment, job concurrency and snapshot limits, artifact and grant lifetimes, retry window, and key and egress configuration in `zproject/default_settings.py`.
- [X] T002 [P] Define the shared private API error codes and safe error normalization from `contracts/api.md` in `zerver/lib/compliance_errors.py`.

## Phase 2 — Foundation

- [X] T003 Establish the shared compliance model module, realm foreign keys, mutable-record timestamps, realm isolation and stable historical identity representation in `zerver/models/compliance.py` and register it in `zerver/models/__init__.py`. Add the durable audit schema and transactional append helper in `zerver/migrations/0819_compliance_audit.py` and `zerver/actions/compliance_audit.py`, implementing the constraints in `data-model.md` for Compliance audit event.realm, Compliance audit event.event ID, Compliance audit event.time, Compliance audit event.actor descriptor/type, Compliance audit event.matter, Compliance audit event.effective scope, Compliance audit event.resource IDs, Compliance audit event.destination descriptor, and Compliance audit event.outcome.
- [X] T004 Centralize rollout and live operator authorization in `zerver/lib/compliance_access.py` and realm-scoped resource lookup in `zerver/lib/compliance_lookup.py`. Define the required group interface for T007 and the authorization rules from `data-model.md` for Compliance permission.can_manage_compliance_group.

## Phase 3 — US1 Delegate discovery duties (P1)

**Goal** — Owners can delegate and revoke discovery access through organization settings.

The setting uses an anonymous group of individually selected users. Existing named groups and subgroups cannot grant discovery access. Portability imports start with Nobody.

**Independent test** — Grant and revoke access for an ordinary member, check their existing administrative access, and verify denial for nonmember owners and administrators and for disabled rollout.

- [X] T005 [P] [US1] Cover rollout, owner-only changes, direct active human membership, nested-group bypass, revocation, role isolation and cross-realm denial in `zerver/tests/test_compliance_delegation.py`.
- [X] T006 [P] [US1] Cover owner-only settings visibility and live updates in `web/tests/compliance_settings.test.cjs`.
- [X] T007 [US1] Add the permission field, initialize new realms, and backfill existing realms with nobody in `zerver/models/realms.py`, `zerver/actions/create_realm.py`, and `zerver/migrations/0820_compliance_permission.py`. Implement `data-model.md` Compliance permission.can_manage_compliance_group.
- [X] T008 [US1] Enforce owner-only delegation and direct membership across realm settings and group mutation entry points in `zerver/views/realm.py`, `zerver/views/user_groups.py`, and `zerver/lib/user_groups.py`. Publish authorized settings metadata and updates through `zerver/lib/events.py` and `zerver/lib/event_types.py`.
- [X] T009 [US1] Add the delegation selector and update handling in `web/templates/settings/organization_permissions_admin.hbs`, `web/src/settings_org.ts`, `web/src/group_permission_settings.ts`, `web/src/settings_data.ts`, and `web/src/server_events_dispatch.js`.

## Phase 4 — US2 Preserve custodian messages (P1)

**Goal** — Confidential matter holds protect existing and future responsive evidence through ordinary deletion and account removal.

**Independent test** — Place overlapping holds, delete messages and a custodian account, run retention, then release the holds in sequence and verify preservation and cleanup eligibility.

- [ ] T010 [P] [US2] Test hold placement, inventory, idempotent release, confidentiality, invalid scope, and realm isolation against `contracts/api.md` in `zerver/tests/test_compliance_holds.py`.
- [ ] T011 [P] [US2] Test historical participation, overlapping holds, destructive changes, account removal, pinned attachments, and hold activation versus cleanup races in `zerver/tests/test_compliance_preservation.py`.
- [X] T012 [US2] Implement preservation schema and constraints in `zerver/models/compliance.py` and `zerver/migrations/0821_compliance_preservation.py` per `data-model.md` for Legal hold.realm, Legal hold.matter, Legal hold.placing/releasing actor, Legal hold.placed/released time, Legal hold.custodians, Participation interval.realm, Participation interval.stable custodian and recipient IDs, Participation interval.inclusive effective start, Participation interval.exclusive end, Participation interval.historical coverage metadata, Held evidence.realm, Held evidence.stable source message ID, Held evidence.original recipient/time, Held evidence.preserved identity and review data, Held evidence.references to related evidence and pinned source objects, and Held evidence.hold/message associations.
- [ ] T013 [US2] Backfill recoverable participation history in bounded batches with a known-coverage boundary in `zerver/management/commands/backfill_compliance_history.py`. Maintain intervals transactionally through `zerver/actions/streams.py` and `zerver/lib/compliance_participation.py`. Fail collections and hold placement visibly when missing participation history makes scope indeterminate.
- [ ] T014 [US2] Implement original-participation scope resolution and placement/release transactions in `zerver/lib/compliance_scope.py` and `zerver/actions/compliance_holds.py`. Serialize activation with destructive cleanup, capture recoverable evidence, deduplicate overlapping protection, and append placement and release audit events.
- [ ] T015 [US2] Integrate preservation before destructive writes, with per-object archive and attachment cleanup guards, in `zerver/actions/message_send.py`, `zerver/actions/message_edit.py`, `zerver/actions/message_delete.py`, `zerver/actions/users.py`, `zerver/lib/retention.py`, and `zerver/lib/compliance_evidence.py`. Preserve review relationships and identities and keep release and cleanup functional across rollout changes.
- [ ] T016 [US2] Add typed hold list, place and release handlers and route registration in `zerver/views/compliance_holds.py` and `zproject/urls.py`.

## Phase 5 — US3 Collect and review a faithful snapshot (P1)

**Goal** — Operators can queue scoped collections, monitor status, retrieve a revocable bundle, and reconstruct evidence on a clean review instance.

**Independent test** — Compare a concurrent-mutation collection and clean-instance import against the cutoff fixture, including private conversations, held deletions, edits, reactions and attachments. Verify empty output, complete-or-fail behavior, deletion and expiry.

- [ ] T017 [P] [US3] Test export CRUD, status, scope validation, pagination, grants, authorization, deletion and expiry against `contracts/api.md` in `zerver/tests/test_compliance_exports.py`.
- [ ] T018 [P] [US3] Test committed cutoff visibility, purge and pin races, lease recovery, bounded collection and missing responsive objects in `zerver/tests/test_compliance_snapshot.py`.
- [ ] T019 [P] [US3] Test baseline format and checksums, reconstructable metadata and clean-instance import against `contracts/bundle.md` in `zerver/tests/test_compliance_review_import.py`.
- [ ] T020 [US3] Add revision, job and artifact/grant state and lifecycle constraints in `zerver/models/compliance.py` and `zerver/migrations/0822_compliance_exports.py`. Implement `data-model.md` Evidence change.realm, Evidence change.ordered commit-safe revision, Evidence change.affected source IDs, Evidence change.change kind, Export job.realm, Export job.sequential integer ID, Export job.requester, Export job.matter, Export job.normalized filters, Export job.lower/upper boundary, Export job.cutoff, Export job.state, Export job.safe error and counters, Export job.generation, Export job.tombstone, Bundle and grant.current artifact per job generation, Bundle and grant.private storage key, Bundle and grant.checksum, Bundle and grant.encryption key reference, Bundle and grant.size, Bundle and grant.expiry, Bundle and grant.token hash, Bundle and grant.principal, Bundle and grant.job generation, and Bundle and grant.grant kinds.
- [ ] T021 [US3] Record commit-ordered, realm-scoped revisions in source transactions, including bulk changes, visibility changes and removal markers, in `zerver/actions/compliance_revisions.py`, `zerver/actions/message_send.py`, `zerver/actions/message_edit.py`, `zerver/actions/message_delete.py`, `zerver/actions/reactions.py`, `zerver/actions/uploads.py`, `zerver/actions/streams.py`, `zerver/actions/users.py`, and `zerver/lib/retention.py`.
- [ ] T022 [P] [US3] Implement private encrypted local/S3 staging and artifact storage, streaming, checksums, and idempotent cleanup in `zerver/lib/compliance_storage.py`, using the model contract from T020.
- [ ] T023 [US3] Acquire the durable purge interlock before opening the repeatable-read snapshot, record the visible revision and timestamp, resolve original-time scope independently of portability consent, pin immutable objects, and stage evidence in bounded batches in `zerver/lib/compliance_snapshot.py`, `zerver/lib/compliance_evidence.py`, and `zerver/lib/retention.py`. Release pins on completion, cancellation and lease recovery.
- [ ] T024 [US3] Package staged records and verified blobs as a versioned, allowlisted baseline archive with explicit empty results, source mappings and held deletion provenance in `zerver/lib/compliance_bundle.py`, reusing logical export primitives from `zerver/lib/export.py`.
- [ ] T025 [US3] Implement baseline format and checksum validation, source-ID mapping and review import through `zerver/lib/compliance_import.py`, `zerver/lib/import_realm.py`, and `zerver/management/commands/import.py`.
- [ ] T026 [US3] Implement queued creation, post-commit dispatch, leases, generation-fenced publication, cancellation, redacted status, expiry and durable hosted cleanup in `zerver/actions/compliance_exports.py`, `zerver/worker/deferred_work_high_latency.py`, and `zerver/management/commands/process_compliance_work.py`. Recover lost dispatches and keep cleanup active during rollout suspension.
- [ ] T027 [US3] Implement export CRUD, cursor listing, operator grant minting, authenticated no-store streaming and successful-transfer audit in `zerver/views/compliance_exports.py`, `zerver/actions/compliance_grants.py`, and `zproject/urls.py`. Recheck authorization, expiry and generation at redemption and audit job creation and deletion transactionally.

## Phase 6 — US4 Deliver exports to customer systems (P2)

**Goal** — Operators can send one-off bundles and schedule recurring incremental delivery to approved customer destinations.

**Independent test** — Deliver an authenticated webhook notice and retry an S3-compatible upload. Verify stable identifiers, receiver access, success-only checkpoint advancement and incremental review reconstruction.

- [ ] T028 [P] [US4] Test destination and schedule endpoints, version rotation, disablement, credential redaction, webhook acknowledgement and receiver grants against `contracts/api.md` in `zerver/tests/test_compliance_delivery.py`.
- [ ] T029 [P] [US4] Test S3 retries, terminal failure, schedule update and checkpoint races, incremental tombstones and ordered, idempotent review application against `contracts/bundle.md` in `zerver/tests/test_compliance_incremental.py`.
- [ ] T030 [US4] Add delivery models, relationships and invariant checks in `zerver/models/compliance.py` and `zerver/migrations/0823_compliance_delivery.py`. Implement `data-model.md` Export job.optional destination version and schedule, Destination/version.realm, Destination/version.kind, Destination/version.allowed HTTPS URL or S3 endpoint/region/bucket/prefix, Destination/version.encrypted credential material, Destination/version.enabled state and version, Schedule.realm, Schedule.owner, Schedule.matter, Schedule.reusable filters, Schedule.destination, Schedule.UTC cadence, Schedule.next due time, Schedule.last successfully delivered checkpoint, Schedule.active job reference, Schedule.enabled state, Delivery attempt.job, Delivery attempt.attempt number, Delivery attempt.lease, Delivery attempt.due time, Delivery attempt.deadline, Delivery attempt.deterministic delivery key, and Delivery attempt.outcome.
- [ ] T031 [US4] Implement versioned destination configuration, encrypted write-only credentials, connection-time egress and TLS enforcement for webhook and S3, including approved private routes, in `zerver/actions/compliance_destinations.py` and `zerver/lib/compliance_egress.py`.
- [ ] T032 [US4] Implement schedule due-work claiming, baseline resets after unsettled work, immutable run scope, and transactional checkpoint settlement on confirmed delivery in `zerver/actions/compliance_schedules.py` and `zerver/management/commands/process_compliance_work.py`. Preserve checkpoints after terminal failure and include schedule provenance in job state and audit.
- [ ] T033 [US4] Implement scoped revision selection, history coverage checks, retained checkpoints and snapshot pins, replacement records and removal markers in `zerver/actions/compliance_revisions.py`, `zerver/lib/compliance_snapshot.py`, and `zerver/lib/compliance_bundle.py`. Apply deltas only to the matching review baseline and checkpoint in `zerver/lib/compliance_import.py`.
- [ ] T034 [US4] Implement authenticated webhook notices and deterministic S3 uploads, durable retries with backoff and jitter, deadline and lease recovery, generation and route rechecks, and secret-free outcome audit in `zerver/actions/compliance_delivery.py` and `zerver/lib/compliance_transports.py`. Wire receiver-specific grants and cancellation into `zerver/actions/compliance_grants.py` and `zerver/views/compliance_exports.py`.
- [ ] T035 [US4] Add destination and schedule list, create and patch endpoints, export destination binding and delivery status in `zerver/views/compliance_delivery.py`, `zerver/views/compliance_exports.py`, and `zproject/urls.py`.

## Phase 7 — US5 Automate and audit compliance activity (P2)

**Goal** — Operators can issue and revoke scoped automation credentials and export a durable, attributable audit trail.

**Independent test** — Create, poll, and fetch a job with a credential, revoke it, delete the job, then reconstruct the matter from the audit export and verify poll and secret exclusion.

- [ ] T036 [P] [US5] Test credential lifecycle, scoped Bearer routes, live issuer revocation, realm isolation and general listing exclusion against `contracts/api.md` in `zerver/tests/test_compliance_credentials.py`.
- [ ] T037 [P] [US5] Test stable audit cursors, matter/time filters, scheduled and receiver attribution, successful downloads, cancellation and job/user deletion survival against `contracts/api.md` in `zerver/tests/test_compliance_audit.py`.
- [ ] T038 [US5] Add credential persistence, issue-once and revoke actions with audit in `zerver/models/compliance.py`, `zerver/migrations/0824_compliance_credentials.py`, and `zerver/actions/compliance_credentials.py`. Implement `data-model.md` Automation credential.realm, Automation credential.issuing active user, Automation credential.scope, Automation credential.label, Automation credential.token digest, and Automation credential.created/revoked timestamps.
- [ ] T039 [US5] Bind scoped Bearer authentication to export CRUD and operator fetch only, checking issuer membership and attributing substantive actions on each request in `zerver/lib/compliance_access.py` and `zerver/views/compliance_exports.py`. Implement dedicated credential listing, issuance and revocation in `zerver/views/compliance_credentials.py` and `zproject/urls.py`.
- [ ] T040 [US5] Serve stable, cursor-bounded JSON Lines audit exports with validated UTC and matter filters in `zerver/views/compliance_audit.py`, `zerver/actions/compliance_audit.py`, and `zproject/urls.py`. Verify immutable attribution and exclusion of payloads, polls, links and secrets across all event producers.

## Phase 8 — Polish and cross-cutting concerns

- [ ] T041 [P] Document the compliance routes, credentials, errors and examples in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md` using the double-entry API changelog conventions. Document the owner-managed realm setting and its event payloads.
- [ ] T042 [P] Document delegation, confidential hold and export operation, and review import in `starlight_help/src/content/docs/compliance-exports.md` and `docs/production/export-and-import.md`.
- [ ] T043 [P] Integrate the durable scanner with supervised operations in `puppet/zulip/templates/supervisor/supervisord.conf.erb` and document private storage, key rotation, approved egress, history coverage, default-off enrollment, rollback and cleanup in `docs/production/compliance-exports.md`.
- [ ] T044 Instrument redacted run-level collection and delivery completion, retry-window attainment, coverage failures, pressure and storage growth in `zerver/management/commands/process_compliance_work.py` and `zerver/lib/compliance_metrics.py`. Document partner adoption, completeness escalations, and the Q1 2027 Cloud and Server 15.0 rollout gates in `docs/production/compliance-exports.md`.
- [ ] T045 Execute `specs/001-compliance-export-ediscovery/quickstart.md`, including affected backend modules, Node, lint, owner/non-owner browser checks, migration/rollback, two-realm access, clean-instance baseline plus incremental review, and concurrent deletion/expiry and delivery checks.

## Dependencies and execution order

```text
Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish
```

US2 uses US1 authorization. US3 uses US2 participation, preservation and purge guards. US4 extends US3 snapshots, grants and workers. US5 credential implementation can start after US3 once shared model and routing edits are coordinated. Its full audit acceptance depends on US4 delivery outcomes. T022 can run alongside T021 after T020. In Phase 8, finish T043 before T044 and complete T041–T044 before T045.

### Parallel examples

| Story | Tasks that can run together |
| --- | --- |
| US1 | T005 backend authorization coverage and T006 frontend settings coverage |
| US2 | T010 hold API coverage and T011 preservation coverage |
| US3 | T017 export API, T018 snapshot and T019 review import coverage |
| US4 | T028 delivery API and T029 incremental lifecycle coverage |
| US5 | T036 credential and T037 audit coverage |

## Implementation strategy

1. Complete Setup, Foundation and US1 for the delegation MVP. Verify grant and revoke behavior through settings and the shared permission guard. Keep customer enrollment gated by the delivery plan.
2. Add US2 and validate evidence survival and release. Add US3 and validate the first end-to-end discovery and review increment.
3. Add US4 customer delivery and US5 automation and audit. Complete cross-cutting verification before partner enablement.
