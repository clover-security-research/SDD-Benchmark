# Tasks: Compliance Export & eDiscovery API

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [REST](contracts/api.md), [bundle](contracts/bundle.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] marks independent work within a wave. US labels follow the specification. Model citations use the bold entity and prose field names from data-model.md, with spaces normalized to underscores. Apply the opening realm, indexing, UTC and stable identity rules to every relation. Generate additive migrations under `zerver/migrations/` with each model change and register models in `zerver/models/__init__.py`.

For each route task include schemas, examples and errors in `zerver/openapi/zulip.yaml` and matching ZF entries in `api_docs/unmerged.d/` via `tools/create-api-changelog`. Run relevant backend tests, OpenAPI checks and scoped lint before each coherent commit. Keep tests with the implementation they exercise.

## Phase 1: Setup

Prepare the existing Django application and disposable validation environment.

- [X] T001 [P] Define default-off COMPLIANCE_ENABLED, lifetime, independent key rings, private storage and approved proxy/trust settings in `zproject/default_settings.py`.
- [ ] T002 [P] Build synthetic two-realm role, clock, key, storage, deterministic queue and independent connection fixtures in `zerver/tests/compliance_helpers.py`.

## Phase 2: Foundational prerequisites

Block all stories until realm isolation and durable event recording work.

- [ ] T003 Cover rollback, denial redaction, foreign IDs and ordinary consumer isolation in `zerver/tests/test_compliance_audit.py`.
- [ ] T004 Register compliance event types in `zerver/models/realm_audit_logs.py` and implement versioned immutable actor, scope and outcome snapshots, atomic success and separate post-rollback failure writes in `zerver/lib/compliance/audit.py`. See [data-model.md](data-model.md) for `RealmAuditLog.extra_data`, `RealmAuditLog.actor_ID`, `RealmAuditLog.display_identity`, `RealmAuditLog.origin`, `RealmAuditLog.token_ID`, `RealmAuditLog.initiating_operator`, `RealmAuditLog.time`, `RealmAuditLog.action`, `RealmAuditLog.outcome`, `RealmAuditLog.reason_code`, `RealmAuditLog.matter`, `RealmAuditLog.job`, `RealmAuditLog.hold`, `RealmAuditLog.schedule`, `RealmAuditLog.attempt`, `RealmAuditLog.effective_scope`, `RealmAuditLog.destination_ID`, `RealmAuditLog.host`, `RealmAuditLog.bucket`, `RealmAuditLog.old_and_new_membership`, `RealmAuditLog.old_and_new_schedule_state`.
- [ ] T005 Restrict compliance rows to dedicated readers in `zerver/models/realm_audit_logs.py`, audit billing and event consumers and exclude confidential rows and tables in `zerver/lib/export.py`.
- [ ] T006 Implement enabled-realm checks, atomic scoped batch resolution, uniform errors, UTC parsing and bounded ID cursors in `zerver/lib/compliance/access.py`.

## Phase 3: User Story 1 - Delegate discovery (P1, MVP)

Allow owners to assign direct authority without changing ordinary rights.

**Independent test** — Compare four roles in two realms using token listing as the protected operation. Deny by default and after revocation. Repeat with holds once US2 lands.

### Tests

- [ ] T007 [P] [US1] Exercise operator and token REST methods, disabled access, CSRF, subgroup bypass, foreign IDs, regrant and unchanged permissions in `zerver/tests/test_compliance_access.py`.
- [ ] T008 [P] [US1] Verify attributable grant, removal and credential events without session, billing, polling or ordinary history leakage in `zerver/tests/test_compliance_audit.py`.

### Implementation

- [X] T009 [US1] Add direct memberships and issuer-bound credentials in `zerver/models/compliance.py`. See [data-model.md](data-model.md) for `Operator_membership.realm`, `Operator_membership.user`. See [data-model.md](data-model.md) for `Credential.public_ID`, `Credential.issuer_ID`, `Credential.label`, `Credential.keyed_digest`, `Credential.creation_time`, `Credential.revocation_time`.
- [ ] T010 [US1] Lock owner-only human membership mutations, issue secrets once, list own metadata and revoke with audit in `zerver/actions/compliance.py`. Invalidate authority and tokens on deactivation and deletion in `zerver/actions/users.py`.
- [X] T011 [US1] Opt in only permitted routes to sessionless bearer verification in `zerver/lib/rest.py`. Check digest in constant time and current database membership in `zerver/lib/compliance/access.py`, denying token delegation and token management.
- [ ] T012 [US1] Expose owner operator list/grant/revoke and human issuer token create/list/revoke in `zerver/views/compliance.py` and `zproject/urls.py` with the REST contract and API documentation.

## Phase 4: User Story 2 - Preserve a matter (P1)

Protect responsive evidence immediately while keeping holds confidential.

**Independent test** — Race five-custodian activation with purge. Verify versions, attribution and bytes through overlapping releases, disablement and revocation. Check ordinary visibility, silence and final cleanup.

### Tests

- [ ] T013 [P] [US2] Test hold routes, invalid sets, repeated release, concurrent writers, capture failures, both account deletion paths and absent notifications in `zerver/tests/test_compliance_holds.py`.
- [ ] T014 [P] [US2] Exercise mixed archives, shared uploads, delayed deletes, overlapping holds and unrelated expiry in `zerver/tests/test_retention.py`.

### Implementation

- [ ] T015 [US2] Persist historical identities, participant indexes, holds, immutable joins, shared revisions and file pins in `zerver/models/compliance.py`. See [data-model.md](data-model.md) for `Custodian_identity.realm`, `Custodian_identity.original_user_ID`, `Custodian_identity.attribution`, `Custodian_identity.status`, `Custodian_identity.permitted_settings`. See [data-model.md](data-model.md) for `Participation.message`, `Participation.participant`, `Participation.provenance`, `Participation.original_send_time`. See [data-model.md](data-model.md) for `Hold.ID`, `Hold.matter`, `Hold.creator`, `Hold.effective_time`, `Hold.custodian_joins`, `Hold.release_actor`, `Hold.release_time`. See [data-model.md](data-model.md) for `Evidence.source_type`, `Evidence.ID`, `Evidence.revision`, `Evidence.capture_time`, `Evidence.deletion_markers`, `Evidence.participants`, `Evidence.reaction_state`, `Evidence.identity_references`, `Evidence.immutable_file_references`, `Evidence.size`, `Evidence.digest`, `Evidence.reference_pins`.
- [ ] T016 [US2] Implement private local and S3 immutable objects, separate wrapped keys, authenticated ordered chunks and length verification in `zerver/lib/compliance/storage.py`. Guard replacement and queued deletion with barrier and pin checks in `zerver/lib/upload/base.py`, `zerver/lib/upload/local.py` and `zerver/lib/upload/s3.py`.
- [ ] T017 [US2] Implement shared realm transaction locks, exclusive transitions, fresh reads, ordered source locks and atomic before/after capture in `zerver/lib/compliance/preservation.py`. Match live and recoverable archives immediately and isolate uncertain evidence until resolved.
- [ ] T018 [US2] Record actual recipients including idle users and protect new sends in `zerver/actions/message_send.py`. Backfill sender, DM and subscription intervals against delivery records and copy held history resumably in `zerver/management/commands/backfill_compliance.py`, tracking ambiguity and prior loss.
- [ ] T019 [US2] Guard edits, reactions and individual/bulk deletes including historical files in `zerver/actions/message_edit.py`, `zerver/actions/reactions.py` and `zerver/actions/message_delete.py`. Abort on capture failure.
- [ ] T020 [US2] Protect identity before either account removal in `zerver/actions/users.py` and guard archive, purge and final release cleanup in `zerver/lib/retention.py`. Reevaluate remaining holds, snapshot pins and ordinary eligibility per source even when disabled.
- [ ] T021 [US2] Implement audited activation after exclusive lock, backfill dispatch and idempotent release with cleanup enqueue in `zerver/actions/compliance.py`.
- [ ] T022 [US2] Expose hold create/list/release only after all writers enforce preservation in `zerver/views/compliance.py` and `zproject/urls.py` with the REST contract and API documentation.

## Phase 5: User Story 3 - Review a faithful snapshot (P1)

Collect and import an isolated, verifiable manual archive.

**Independent test** — Mutate a multi-shard source during staging and reconcile a clean import exactly. Reject corrupted input, incomplete delivery and stale links. Verify ordinary consent remains intact.

### Tests

- [ ] T023 [P] [US3] Test jobs, links and download contracts, mixed IDs, all conversation types, consent override, date edges, deduplication, empty results, missing files, worker crashes and revocation midstream in `zerver/tests/test_compliance_export.py`.
- [ ] T024 [P] [US3] Test bundle v1 layout, unsafe entries, ordinary import refusal, corruption, isolated review and exact source reconciliation in `zerver/tests/test_import_export.py`.
- [ ] T025 [P] [US3] Verify ordinary realm export consent and confidential table exclusions in `zerver/tests/test_realm_export.py`.

### Implementation

- [ ] T026 [US3] Add job lifecycle, staging barriers, bundle metadata and purpose-bound links in `zerver/models/compliance.py`. See [data-model.md](data-model.md) for `Job.ID`, `Job.initiator`, `Job.credential_reference`, `Job.matter`, `Job.job_reference`, `Job.normalized_selection`, `Job.destination_revision`, `Job.schedule`, `Job.due_time`, `Job.snapshot`, `Job.progress_counts`, `Job.lease_generation`, `Job.outcome`, `Job.exceptions`, `Job.completion`, `Job.expiry`. See [data-model.md](data-model.md) for `Snapshot.snapshot_time`, `Snapshot.file_pins`. See [data-model.md](data-model.md) for `Bundle.job`, `Bundle.private_object_key`, `Bundle.wrapped_key_version`, `Bundle.inventory_digest`, `Bundle.expiry`. See [data-model.md](data-model.md) for `Link.nonce_digest`, `Link.job`, `Link.purpose`, `Link.attempt`, `Link.deadline`.
- [ ] T027 [US3] Normalize selections and union live and held IDs by send-time participation, original UTC bounds and explicit channel intersection in `zerver/lib/compliance/selection.py`. Exclude DMs for channel filters and prevent matter or context expansion.
- [ ] T028 [US3] Register deletion barrier before single-connection repeatable read in `zerver/lib/compliance/snapshot.py`. Timestamp first read, stage encrypted projections, independent expected inventory and exact pins in keyset batches before releasing barrier. Fence abandoned transactions before restart.
- [ ] T029 [US3] Build importable gzip tar shards, versioned history, minimal context, nonsecret settings and full manifest per contracts/bundle.md in `zerver/lib/compliance/bundle.py`. Compare IDs, relationships, counts and hashes independently, distinguishing prior losses, incomplete evidence and infrastructure failure.
- [ ] T030 [US3] Queue audited jobs on commit in `zerver/actions/compliance.py` and dispatch leased staging and packaging in `zerver/worker/deferred_work_high_latency.py`. Recheck authority, fence duplicates, publish encrypted verified results and persist progress and outcomes.
- [ ] T031 [US3] Issue scoped nonces and stream authenticated ready archives in `zerver/lib/compliance/download.py`. Recheck access between chunks, reject ranges, disable caching, redirects and nonce logging, audit issuance, start, exhaustion and interruption separately.
- [ ] T032 [US3] Fence deletion and expiry immediately in `zerver/actions/compliance.py`. Schedule stale lease recovery, key destruction and retryable staging, pin and bundle cleanup in `zerver/management/commands/maintain_compliance.py` independently of holds and history.
- [ ] T033 [US3] Expose manual job create/list/detail/delete, link issuance and authenticated binary retrieval in `zerver/views/compliance.py` and `zproject/urls.py` with the REST contract and API documentation.
- [ ] T034 [US3] Reject marked ordinary imports in `zerver/lib/import_realm.py`. Implement explicit review mode via `zerver/management/commands/import_compliance.py` validating paths, schema, migrations, references and digests before remapping IDs, history, deletions and files into a locked fresh realm.
- [ ] T035 [US3] Disable imported access, bots, integrations, mail and initial messages in `zerver/lib/import_realm.py`. Reconcile source relationships, settings, versions and bytes before reporting success and permitting local reviewers only. Exit nonzero and retain isolation on mismatch.

## Phase 6: User Story 4 - Establish accountability (P1)

Supply a durable history to independent reviewers.

**Independent test** — Reconstruct a dated matter after account and bundle removal. Distinguish unused, interrupted and completed links, then repeat with actual delivery events in US5.

### Tests

- [ ] T036 [P] [US4] Test both audit routes, time and matter boundaries, cursor limits, concurrent appends, realm isolation and self-audit in `zerver/tests/test_compliance_audit.py`.
- [ ] T037 [P] [US4] Verify manual and bearer attribution across failed actions, unused links, interrupted streams, expiry and deletion in `zerver/tests/test_compliance_export.py`.

### Implementation

- [X] T038 [US4] Implement operator-only filtered reads and ordered JSON Lines streaming through a fixed upper ID in `zerver/lib/compliance/audit.py`. Record export separately and exclude secrets, evidence and successful polling.
- [ ] T039 [US4] Expose paginated audit history and full filtered export in `zerver/views/compliance.py` and `zproject/urls.py` with the REST contract and API documentation.

## Phase 7: User Story 5 - Automate delivery (P2)

Deliver one-time and recurring collections and advance only on confirmed receipt.

**Independent test** — Run TLS callback and MinIO fixtures across baseline and weekly changes with an outage. Verify one logical delivery, exact replay, audit reconstruction and no bytes after cancellation.

### Tests

- [ ] T040 [P] [US5] Test destination, schedule, job delivery, attempts and retry routes with TLS and MinIO fixtures, duplicate dispatch, lost confirmations, backoff, suspension, revocation, expiry and cancellation in `zerver/tests/test_compliance_delivery.py`.
- [ ] T041 [P] [US5] Cover proxy enforcement, private route approval, certificate failures, redirects and SDK retries in `zerver/tests/test_outgoing_http.py`.
- [ ] T042 [P] [US5] Exercise confirmed-base replay, old edits, reaction removal, tombstones, gaps and duplicate increments in `zerver/tests/test_import_export.py`.
- [ ] T043 [P] [US5] Reconstruct manual and automated destination revisions, schedule transitions and attempt outcomes from sanitized exports in `zerver/tests/test_compliance_audit.py`.

### Implementation

- [ ] T044 [US5] Bind jobs to immutable destinations, persist schedule claims and attempt state with unique logical runs in `zerver/models/compliance.py`. See [data-model.md](data-model.md) for `Destination_revision.type`, `Destination_revision.approved_HTTPS_endpoint`, `Destination_revision.region`, `Destination_revision.bucket`, `Destination_revision.encrypted_credential_reference`. See [data-model.md](data-model.md) for `Schedule.operator`, `Schedule.credential`, `Schedule.selection`, `Schedule.destination`, `Schedule.weekly_UTC_anchor`, `Schedule.next_due`, `Schedule.state`, `Schedule.last_confirmed_snapshot_inventory`, `Schedule.due_time`. See [data-model.md](data-model.md) for `Attempt.job`, `Attempt.ordinal`, `Attempt.destination_revision`, `Attempt.delivery_ID`, `Attempt.lease`, `Attempt.start`, `Attempt.end`, `Attempt.status`, `Attempt.next_retry`, `Attempt.safe_error_code`.
- [ ] T045 [US5] Validate exact approved endpoints at registration and every connection in `zerver/lib/compliance/routing.py`. Enforce verified TLS and proxy address policy across SDK retries and multipart requests. Reject redirects, URL secrets, ambient credentials and bypasses.
- [ ] T046 [US5] Implement audited encrypted destination revisions, retirement, affected schedule suspension, explicit future rebinding, cancellation fences and atomic due claims in `zerver/actions/compliance.py`. Preserve missed due times and block overlapping runs.
- [ ] T047 [US5] Compare canonical records and files against confirmed inventory in `zerver/lib/compliance/bundle.py`. Emit baseline or net changes with context, full changed histories and removals. Apply in dependency order with durable ID maps, exact base checks and idempotence in `zerver/lib/import_realm.py`.
- [ ] T048 [US5] Implement leased attempts, per-chunk authority and cancellation checks, sanitized audit, transient retry policy, manual retry and uncertain receipt reconciliation in `zerver/lib/compliance/delivery.py`. Confirm once under lock with inventory advancement and delivered state before cleanup.
- [ ] T049 [P] [US5] Send contracted OutgoingSession notices and refresh expired links under stable delivery IDs in `zerver/lib/compliance/callback.py`. Confirm only complete destination streams in `zerver/lib/compliance/download.py`, preserving manual expiry.
- [ ] T050 [P] [US5] Implement direct path-style boto3 uploads to the contracted key, checksum and length verification, ambiguous result lookup and multipart abort in `zerver/lib/compliance/s3.py`.
- [ ] T051 [US5] Dispatch due runs and retries from `zerver/management/commands/maintain_compliance.py` through `zerver/worker/deferred_work_high_latency.py`. Rebuild expired scheduled work from last confirmation and stop stale or unauthorized transfers.
- [ ] T052 [US5] Expose sanitized destination and schedule CRUD per supported methods, one-time job destinations, attempt listing and explicit retry in `zerver/views/compliance.py` and `zproject/urls.py` with the REST contract and API documentation.

## Phase 8: Polish and cross-cutting concerns

Validate release readiness across all stories.

- [ ] T053 [P] Document deployment ordering, periodic command invocation, key rotation, routing, recovery, customer copies and rollback retaining guarded writers, audit and keys while draining incompatible workers in `docs/production/compliance.md`.
- [ ] T054 [P] Read `docs/documentation/helpcenter.md` and explain delegated discovery versus ordinary portability in `starlight_help/src/content/docs/compliance-exports.md`.
- [ ] T055 [P] Instrument due-to-confirmation latency once per noncancelled logical job and alerts for overdue work, preservation failure, cleanup stalls and mismatches without evidence labels in `zerver/lib/compliance/metrics.py` and `zerver/management/commands/maintain_compliance.py`.
- [ ] T056 Run `specs/001-compliance-export-ediscovery/quickstart.md`, OpenAPI checks and migration rehearsals. Record security and schema reviews, race results, reconciliation and independent audit evidence in `docs/production/compliance.md` without private data.
- [ ] T057 Benchmark memory, snapshot age, vacuum impact, send and cleanup latency, storage growth and queue lag against partner baseline. Document Cloud pilot gates in `docs/production/compliance.md` for three scheduled adopters and zero incomplete escalations in month one, monthly 99% within 24 hours and SC-003–005 before Server 15.0 expansion.

## Dependencies and execution order

`Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish`

This is the integration order. US2 needs delegated actions, US3 needs protected histories and file pins, and US5 needs verified bundles and the audit reader for acceptance. US4 reader development can begin after US1 using synthetic events. Complete its reconstruction check after US3. Serialize shared migrations, view registration and API documentation edits.

### Parallel examples by story

After each prerequisite, write the indicated tests concurrently before implementing that story. Run them against the completed increment.

- US1 pairs T007 access checks with T008 event checks.
- US2 pairs T013 writer races with T014 retention scenarios.
- US3 splits T023–T025 across collection, import and ordinary consent.
- US4 pairs T036 query tests with T037 lifecycle evidence.
- US5 splits T040–T043 across transport, routing, replay and history. After T048 build T049 and T050 concurrently.

## Implementation strategy

Start with T001–T012 as the delegation MVP in a disposable realm. Keep deployment disabled until writer coverage and review gates pass. Demonstrate preservation before collecting real evidence. Complete US1–US4 for manual discovery, then validate US5 against both receivers. Finish T053–T057 before rollout.
