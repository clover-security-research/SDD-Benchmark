---
description: "Implementation tasks for Compliance Export & eDiscovery"
---

# Tasks for Compliance Export & eDiscovery

**Input** — `specs/001-compliance-export-ediscovery/`

**Prerequisites** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [REST contract](contracts/api.md), [bundle contract](contracts/bundle.md), and [quickstart](quickstart.md)

**Tests** — The story acceptance scenarios and planned Django regression coverage define the verification work. Add the story tests before implementing the behavior they cover.

**Task format** — `[P]` marks work that can run in parallel once its prerequisites are complete. Story labels match the specification. Data model citations use the design table's entity and field labels, including grouped field labels where the table defines fields together.

## Phase 1 — Setup

- [X] T001 Add default-off deployment controls, the realm allowlist, encrypted storage configuration, grant and hosted retention defaults, and destination approval configuration in `zproject/default_settings.py` using the defaults in `research.md`.

## Phase 2 — Foundational prerequisites

- [X] T002 Add shared membership and audit models in `zerver/models/compliance.py`, register them in `zerver/models/__init__.py`, and generate the additive migration under `zerver/migrations/`. Implement `Compliance membership.Realm`, `Compliance membership.active human user`, `Compliance membership.granting owner`, and `Compliance membership.granted time`, plus `Audit event.Realm`, `Audit event.event ID/time/type/outcome`, `Audit event.actor and subject snapshots`, `Audit event.token/schedule IDs`, `Audit event.job/hold IDs`, `Audit event.matter`, `Audit event.normalized scope`, `Audit event.destination ID/revision`, and `Audit event.safe error code` as defined in `data-model.md`.
- [X] T003 Implement the default-off realm gate, distinct owner and current-operator authorization, and realm-scoped object resolution with uniform foreign/missing responses in `zerver/lib/compliance_auth.py`, following `zerver/decorator.py` conventions.
- [X] T004 Implement append-only audit writes with immutable scalar attribution, safe payloads and transactional state updates in `zerver/lib/compliance_audit.py`. Apply the shared redaction and deletion-independence rules from `data-model.md`.

## Phase 3 — US1 Delegate compliance access (P1)

**Goal** — Let owners delegate confidential compliance access to active human members.

**Independent test** — Grant and revoke an ordinary member in an enabled realm. Verify the grant leaves ordinary administration privileges unchanged and that a nonmember owner, administrator, foreign user, revoked member and member of a disabled realm are denied on the operator surface.

- [X] T005 [US1] Add membership REST contract and shared operator-gate tests in `zerver/tests/test_compliance_export.py`, including initial emptiness, confidentiality, active human eligibility, tenant isolation and disable behavior.
- [X] T006 [US1] Implement owner-managed membership list, grant and revoke with transactional audit and idempotent handling in `zerver/actions/compliance_members.py`, `zerver/views/compliance.py` and `zproject/urls.py`. Keep membership out of generic group and realm export surfaces.

## Phase 4 — US2 Preserve custodians' communications (P1)

**Goal** — Preserve available and subsequent custodian-authored evidence through deletion, retention and account removal.

**Independent test** — Place overlapping holds on two custodians, send new messages, delete and expire them, purge archives and remove an account. Check ordinary views and notifications, then release each hold and verify evidence lifetime and cleanup.

- [ ] T007 [US2] Add hold REST and preservation regression tests in `zerver/tests/test_compliance_export.py` covering concurrent activation and destructive work, recoverable archives, identity and attachment history, overlap, disable behavior and final release.
- [X] T008 [US2] Add preservation models and additive migrations in `zerver/models/compliance.py` and `zerver/migrations/`. Implement `Custodian identity.Realm`, `Custodian identity.original user ID`, `Custodian identity.preserved identity and review settings`, `Hold.Realm`, `Hold.hold ID`, `Hold.matter reference`, `Hold.creating actor/time`, `Hold.releasing actor/time`, `Hold.custodians` (the distinct set through HoldCustodian), `Preserved evidence.Realm`, `Preserved evidence.source message ID`, `Preserved evidence.latest available evidence and historical metadata`, `Preserved evidence.original relations`, `Preserved evidence.archived provenance and asset references`, `Asset reference.Realm`, `Asset reference.immutable storage version`, `Asset reference.source attachment key`, and `Asset reference.size and digest` as defined in `data-model.md`.
- [ ] T009 [US2] Implement the realm transaction lock order, atomic hold activation and release, recoverable evidence seeding, original dependency capture, immutable asset pins and hold audit in `zerver/actions/compliance_holds.py` and `zerver/lib/compliance_preservation.py`.
- [ ] T010 [P] [US2] Apply the preservation boundary to send, edit and deletion in `zerver/actions/message_send.py`, `zerver/actions/message_edit.py` and `zerver/actions/message_delete.py` after T009.
- [ ] T011 [P] [US2] Capture held evidence and stable identities before retention, archive purge, account anonymization and channel removal in `zerver/lib/retention.py`, `zerver/actions/users.py` and `zerver/actions/streams.py` after T009.
- [ ] T012 [P] [US2] Prevent attachment cleanup from reclaiming referenced versions and allow reclamation after final release and collection fence clearance in `zerver/actions/uploads.py` after T009.
- [ ] T013 [US2] Wire hold create, list, inspect and idempotent release in `zerver/views/compliance.py` and `zproject/urls.py` after T010–T012. Keep hold metadata confidential after release.

## Phase 5 — US3 Collect and verify evidence (P1)

**Goal** — Generate complete scoped bundles, import them into a clean compatible server and control hosted access.

**Independent test** — Export and reconcile a multi-batch public/private/DM fixture including held evidence, overlapping custodians, edits, reactions and attachments. Verify a zero-result bundle, failure on missing expected bytes, and grant and deletion behavior.

- [ ] T014 [P] [US3] Add job, status and download REST contract tests in `zerver/tests/test_compliance_export.py` for scope validation, authorization, zero matches, storage backends, claim recovery, expiry and delete/fetch/publication races.
- [ ] T015 [P] [US3] Add bundle contract and round-trip tests in `zerver/tests/test_import_export.py` for independent inventory reconciliation, concurrent source changes, missing bytes and references, invalid archive members, safe account state and failed-import cleanup.
- [ ] T016 [US3] Add export lifecycle models and additive migrations in `zerver/models/compliance.py` and `zerver/migrations/`. Implement `Export job.Realm`, `Export job.realm-local sequence number`, `Export job.requesting actor/token or schedule`, `Export job.optional matter`, `Export job.normalized scope`, `Export job.destination revision`, `Export job.state`, `Export job.attempts and collection metadata`, `Collection attempt and bundle.Job`, `Collection attempt and bundle.claim generation`, `Collection attempt and bundle.snapshot ID/time`, `Collection attempt and bundle.manifest inventory`, `Collection attempt and bundle.encrypted storage key`, `Collection attempt and bundle.checksum`, `Collection attempt and bundle.size`, `Collection attempt and bundle.ready/expiry timestamps`, `Download grant.Realm`, `Download grant.bundle revision`, `Download grant.audience`, `Download grant.token digest`, `Download grant.expiry`, and `Download grant.redeemed time` as defined in `data-model.md`. Use realm-checked revision references when wiring delivery in US4.
- [ ] T017 [P] [US3] Implement service-private encrypted staging and bundle storage over local and S3 backends in `zerver/lib/upload/compliance.py` after T016, with stream access and idempotent object removal.
- [ ] T018 [P] [US3] Implement compliance manifest preflight, path and digest checks, dependency validation, safe ID remapping and rollback of partial state in `zerver/lib/import_realm.py` and `zerver/management/commands/import.py` after T016. Preserve ordinary logical import behavior.
- [ ] T019 [US3] Implement scope normalization, locked job-number allocation, durable claims, cancellation and transactional audit and enqueue in `zerver/actions/compliance_jobs.py`. Resolve realm-local scope IDs, including preserved custodians, and apply the REST contract's channel, DM and send-time rules.
- [ ] T020 [US3] Implement collection fences before opening a single repeatable-read snapshot and bounded indexed keyset collection in `zerver/lib/compliance_collection.py`. Merge live, recoverable archived and held rows by source ID, retain provenance, pin and verify staged asset versions, and seal the inventory before generation.
- [ ] T021 [US3] Build and reconcile the logical projection and versioned manifest in `zerver/lib/compliance_bundle.py` using `zerver/lib/export.py` serialization conventions. Include referenced records, settings and bytes, inventory all payloads with digests, and publish the encrypted archive only after closure validation and a fenced job-state check. Retire interrupted staging and audit ready or failed outcomes.
- [ ] T022 [US3] Implement one-use audience-bound grants, authenticated streaming, expiry and deletion in `zerver/lib/compliance_download.py` and `zerver/actions/compliance_jobs.py`. Serialize stream starts and logical revocation with lifecycle state, audit authorized starts and expiry/deletion, and persist cleanup work independently of access revocation.
- [ ] T023 [US3] Expose create, list, inspect, grant, fetch and delete routes with safe errors, pagination and independent lifecycle statuses in `zerver/views/compliance.py` and `zproject/urls.py`.
- [ ] T024 [US3] Add generation worker and periodic reconciliation for abandoned claims, lost dispatch, expiry, cleanup retry and orphaned storage in `zerver/worker/queue_processors.py`, `zerver/management/commands/reconcile_compliance.py` and `puppet/zulip/templates/cron.template.erb`. Apply the appropriate disable rules to work and cleanup.

## Phase 6 — US4 Automate delivery (P2)

**Goal** — Deliver complete bundles to verified destinations on demand or on a weekly schedule.

**Independent test** — Use approved HTTPS and self-hosted private-route S3 fixtures. Simulate transient and terminal failure, verify one logical delivery, and check that a failed interval stays at the cursor until confirmed success.

- [ ] T025 [P] [US4] Add destination, scheduling and acknowledgment REST contract tests in `zerver/tests/test_compliance_export.py` covering revision isolation, missing versus foreign IDs, operator loss and idempotent acknowledgment.
- [ ] T026 [P] [US4] Add offline transport and scheduling regression tests in `zerver/tests/test_compliance_delivery.py` for route enforcement, credentials, certificates, no redirects, retry after confirmed storage, lost dispatch, expiry and deletion fences, and concurrent send/window sealing.
- [ ] T027 [US4] Add delivery and schedule models and additive migrations in `zerver/models/compliance.py` and `zerver/migrations/`. Implement `Destination revision.Realm`, `Destination revision.destination ID/revision`, `Destination revision.method`, `Destination revision.canonical endpoint`, `Destination revision.approved route`, `Destination revision.verification and revocation timestamps`, `Destination revision.secret reference`, `Destination revision.recipient credential verifier`, `Schedule.Realm`, `Schedule.authorizing operator`, `Schedule.immutable scope and destination revision per run`, `Schedule.weekly UTC anchor`, `Schedule.cursor and next due time`, `Schedule.status`, `Delivery.Job`, `Delivery.destination revision`, `Delivery.stable logical delivery ID`, `Delivery.phase`, `Delivery.attempts`, `Delivery.next due time`, `Delivery.result code`, and `Delivery.checksum or acknowledgment` as defined in `data-model.md`.
- [ ] T028 [US4] Implement revision registration, verification, rotation and revocation with encrypted write-only credentials, realm/revision-bound deployment approval, endpoint or bucket control checks and audit in `zerver/actions/compliance_destinations.py` and `zerver/lib/compliance_transport.py`. Enforce the approved peer at connection time, TLS and bounded transfer budgets.
- [ ] T029 [P] [US4] Implement callback notice delivery, authenticated revision-bound grant redemption and idempotent checksum acknowledgment in `zerver/lib/compliance_callback.py` and `zerver/lib/compliance_download.py` after T028. Refresh grants during retries and distinguish notice acceptance from confirmation.
- [ ] T030 [P] [US4] Implement S3-compatible delivery with deterministic keys and verified size and checksum in `zerver/lib/compliance_s3_delivery.py` after T028.
- [ ] T031 [US4] Implement delivery claims, bounded backoff, terminal failure and confirmed success in `zerver/actions/compliance_delivery.py` after T029 and T030. Fence new attempts against job revocation, expiry, disable and destination revocation, and implement audited early hosted removal when configured.
- [ ] T032 [US4] Implement weekly UTC runs and audited schedule changes in `zerver/actions/compliance_schedules.py` and `zerver/actions/message_send.py`. Fence window sealing at the send boundary, preserve sealed collections across retries, pause on loss of authorization or exhausted retries, and advance exactly once on confirmed success. Keep expired intervals at the cursor until explicit audited recollection.
- [ ] T033 [US4] Integrate verified one-off destinations, management routes, revision authentication and acknowledgment in `zerver/views/compliance.py`, `zerver/actions/compliance_jobs.py` and `zproject/urls.py` after T031 and T032.
- [ ] T034 [US4] Dispatch delivery and schedule work on commit and reconcile due transfers and runs in `zerver/worker/queue_processors.py` and `zerver/management/commands/reconcile_compliance.py`.

## Phase 7 — US5 Reconstruct compliance activity (P2)

**Goal** — Enable export-only automation and durable reconciliation of consequential actions.

**Independent test** — Exercise hold and job lifecycles with a human and an automation token, delete the bundle, then reconcile a stable audit export. Verify polling creates no action entries and revoked tokens and operators are denied.

- [ ] T035 [US5] Add token and paginated audit REST contract tests in `zerver/tests/test_compliance_export.py` for operation boundaries, live authorization, revocation, stable high-water pagination, attribution and secret exclusion after deletions.
- [ ] T036 [US5] Add the automation token model and additive migration in `zerver/models/compliance.py` and `zerver/migrations/`. Implement `Token.Realm`, `Token.operator`, `Token.public ID`, `Token.label`, `Token.secret digest`, and `Token.created/revoked timestamps` as defined in `data-model.md`.
- [ ] T037 [P] [US5] Implement issue, inventory, revoke and dedicated bearer authentication in `zerver/actions/compliance_tokens.py`, `zerver/lib/compliance_auth.py` and `zerver/lib/compliance_download.py` after T036. Restrict tokens to export job operations and their own grants, audit consequential operations, and omit polling events.
- [ ] T038 [P] [US5] Implement bounded audit export with stable event-ID high-water pagination, realm filtering and action, matter and time filters in `zerver/lib/compliance_audit.py` after T036.
- [ ] T039 [US5] Wire token lifecycle and audit routes and job/grant token attribution in `zerver/views/compliance.py` and `zproject/urls.py` after T037 and T038.

## Phase 8 — Polish and rollout

- [ ] T040 [P] Document the REST contracts, schemas, safe errors and authorization in `zerver/openapi/zulip.yaml` and the matching generated entry in `api_docs/unmerged.d/` via `tools/create-api-changelog`. Follow `docs/documentation/api.md` and the double-entry changelog convention.
- [ ] T041 [P] Document deployment, hold confidentiality, destination approval, key configuration, expiry, audit and clean-instance review in `docs/production/compliance-export.md`, `docs/production/export-and-import.md` and `starlight_help/src/content/docs/compliance-export.md`.
- [ ] T042 Run the focused PostgreSQL regressions and lint, both private storage backends, the real queue and due-work lifecycle, and an independently reconciled clean-instance import. Record results in `specs/001-compliance-export-ediscovery/quickstart.md`, including preservation locking, outbound authorization and import isolation review.
- [ ] T043 Document and apply the staged rollout in `docs/production/compliance-export.md`. Validate all three Cloud partner configurations and first-month scheduled runs, zero completeness escalations, 100% fixture and sampled audit reconciliation, and at least 99% successful generation and configured delivery within the retry window among accepted non-cancelled jobs. Enable self-hosted 15.0 opt-in after pilot gates pass.

## Dependencies and execution order

- Setup → foundation → US1. US1 completes the owner entry point for confidential membership. US2 uses that membership and installs preservation before the hold API is available.
- US2 → US3 for live and preserved evidence collection. US3 → US4 for bundle lifecycle, grants and durable due work. US5 depends on US3 for job authentication and grants, plus US2/US4 event producers for full lifecycle reconciliation. US5 audit query work can proceed after the shared audit foundation, subject to its listed task prerequisites.
- Run contract and regression tests before their story implementations. Within each story, apply additive migrations before services and wire routes after the underlying behavior. Sequence changes to shared models, REST views, tests and routes across phases.
- Complete story acceptance checks before cross-cutting verification. T043 depends on T040–T042 and the first-month pilot measurements.

## Parallel examples

| Story | Work that can run together |
| --- | --- |
| US1 | Within-story work is sequential. Membership contract tests precede endpoint implementation. |
| US2 | T010 send/edit/delete, T011 retention/account/channel removal and T012 attachment cleanup after T009. |
| US3 | T014 REST tests and T015 bundle tests. T017 private storage and T018 strict import after T016. |
| US4 | T025 REST tests and T026 offline delivery tests. T029 callback and T030 S3 delivery after T028. |
| US5 | T037 token operations and T038 audit export after T036. |

## Implementation strategy

1. Deliver US1 first as a standalone delegation milestone in enabled test realms.
2. Add US2 and US3 for the smallest end-to-end manual discovery increment. Verify held evidence survives ordinary deletion and reconciles after clean-instance import.
3. Add US4 delivery and schedules, then US5 automation credentials and audit export. Verify each increment using its independent acceptance test.
4. Finish verification and documentation before the Cloud pilot. Use the measured pilot gates before extending availability to self-hosted deployments.
