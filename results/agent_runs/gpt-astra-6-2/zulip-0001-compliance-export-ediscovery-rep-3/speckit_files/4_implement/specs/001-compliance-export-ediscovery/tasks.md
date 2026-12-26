---
description: "Implementation tasks for the compliance export and eDiscovery API"
---

# Tasks: Compliance export and eDiscovery API

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [REST contract](contracts/api.md), [bundle contract](contracts/bundle.md) and [validation guide](quickstart.md).

Paths are repository-relative. A [P] marks tasks that can run together within the indicated batch. Story labels follow the specification’s numbering. Write each story’s tests first, observe the expected failures, then land passing tests with their implementation. Model citations below use the record and field descriptions from the design table, which groups several models per row.

## Phase 1 — Setup

- [X] T001 Add the disabled deployment flag and configurable bundle lifetime in `zproject/default_settings.py`. Keep existing realm portability settings independent.
- [X] T002 Prepare reusable two-realm fixtures and an independent source inventory in `zerver/tests/test_compliance_export.py` per quickstart.md, including membership boundaries, overlapping custodians, archived evidence, attachment hashes and unrelated controls.

## Phase 2 — Foundation

- [X] T003 Register the discovery group setting in `zerver/models/realms.py`. Stage its nullable FK, populate existing realms, then enforce the final constraint in additive migrations starting at `zerver/migrations/0819_compliance_authority.py`. Initialize new realms identically in `zerver/actions/create_realm.py` per data-model.md `Realm authority.can_manage_compliance_group`.
- [X] T004 Establish typed events and a transactional, sanitized append helper in `zerver/models/realm_audit_logs.py` and `zerver/actions/compliance_audit.py` per data-model.md `Realm audit log.timestamp`, `Realm audit log.realm`, `Realm audit log.stable responsible operator`, `Realm audit log.automated/system actor`, `Realm audit log.matter`, `Realm audit log.job/hold/token identifiers`, `Realm audit log.resolved scope or durable scope reference`, `Realm audit log.sanitized destination` and `Realm audit log.outcome`. Preserve attribution when resources and accounts disappear.
- [X] T005 Create the shared matter and job registry in `zerver/models/compliance.py`, register models in `zerver/models/__init__.py` and generate its migration. Implement data-model.md `Matter.reference` and `Job and snapshot.ID`, `Job and snapshot.realm`, `Job and snapshot.operator`, `Job and snapshot.initiating token ID`, `Job and snapshot.matter`, `Job and snapshot.normalized custodian/channel sets`, `Job and snapshot.UTC bounds`, `Job and snapshot.revision`, `Job and snapshot.snapshot time`, `Job and snapshot.schedule interval`, `Job and snapshot.lifecycle state`, `Job and snapshot.cursor`, `Job and snapshot.item counts` and `Job and snapshot.missing-item diagnostics`. Index realm-scoped pagination and enforce realm consistency for references.
- [X] T006 Add shared live-operator authorization, same-realm resource lookup and bounded stable-ID pagination in `zerver/lib/compliance.py` for views and workers. Keep permission to delegate separate from permission to read evidence.

## Phase 3 — US1 · Delegate discovery authority (P1, MVP)

**Independent test.** Exercise job listing with an empty group, then grant and remove an ordinary member. Repeat via token and with the flag off. Verify ordinary private-channel and administration permissions throughout.

- [X] T007 [P] [US1] Cover owner-only direct assignment, protected group mutation paths, realm isolation, role/flag transitions and listing responses in `zerver/tests/test_compliance_export.py`.
- [X] T008 [P] [US1] Cover interactive token CRUD, Bearer scope, secret disclosure, revocation, inactivity, rate limits and absence from ordinary activity/session listings in `zerver/tests/test_compliance_tokens.py`.
- [X] T009 [US1] Implement and migrate token storage in `zerver/models/compliance.py` per data-model.md `Automation token.realm`, `Automation token.issuer`, `Automation token.lookup ID`, `Automation token.verifier`, `Automation token.creation and revocation times` and `Automation token.fixed compliance scope`.
- [X] T010 [US1] Implement owner delegation through `zerver/views/realm.py` and `zerver/actions/realm_settings.py`. Enforce the setting’s membership rules across `zerver/actions/user_groups.py`, including ordinary group edits. Audit actual membership differences in the transaction.
- [X] T011 [US1] Implement compliance-only Bearer authentication in `zerver/decorator.py` with actor context, rate limiting and live issuer/token checks. Add interactive-only own-token issuance/list/revocation with audit and realm job listing for session, API-key and scoped callers in `zerver/views/compliance.py`. Register routes in `zproject/urls.py`.

## Phase 4 — US2 · Preserve evidence for an open matter (P1)

**Independent test.** Place overlapping holds before edits, deletions and retention. Compare held evidence and attribution after account deletion, flag disablement and each release with an unheld control. Check ordinary visibility and notification channels.

- [X] T012 [P] [US2] Test hold create/list/release contracts, confidentiality, idempotent release, overlap, baseline progress and foreign IDs in `zerver/tests/test_compliance_export.py`.
- [X] T013 [P] [US2] Test baseline/writer ordering, restart, archived rows, file unlink, account deletion, disabled-flag capture and final disposal via production mutation paths in `zerver/tests/test_compliance_preservation.py`.
- [X] T014 [US2] Add hold, scope, version and pin models, indexes, uniqueness constraints and additive migrations in `zerver/models/compliance.py`. Implement data-model.md `Hold.ID`, `Hold.matter`, `Hold.actor`, `Hold.activation revision/time`, `Hold.release revision/time`, `Hold.baseline cursor`, `Hold custodian.(hold, custodian ID)`, `Realm boundary and scope.counter`, `Realm boundary and scope.membership intervals`, `Realm boundary and scope.original message time`, `Realm boundary and scope.channel at send`, `Realm boundary and scope.participants`, `Evidence record and version.(Realm, type, source ID, revision)`, `Evidence record and version.operation`, `Evidence record and version.effective interval`, `Evidence record and version.sanitized payload`, `File and pin.immutable file version`, `File and pin.private storage key`, `File and pin.size`, `File and pin.digest` and `File and pin.links from evidence versions to files`.
- [X] T015 [US2] Implement transactional realm revisions, boundary registration, preimage capture and participation resolution in `zerver/lib/compliance_evidence.py`. Reconstruct membership from subscription audit boundaries, match authors and DM addressees at send time, and persist gaps for diagnostics.
- [X] T016 [US2] Capture relevant versions in the same transaction as sends, edits/moves, deletes, reactions, membership, identity and review-configuration changes through `zerver/actions/message_send.py`, `zerver/actions/message_edit.py`, `zerver/actions/message_delete.py`, `zerver/actions/reactions.py`, `zerver/actions/streams.py`, `zerver/actions/users.py` and `zerver/actions/realm_settings.py`. Cover bulk mutations and dependent records.
- [X] T017 [US2] Protect bytes before destructive operations in `zerver/lib/retention.py` and `zerver/lib/upload/base.py`, including local and S3 disposal. Verify immutable copies before unlink and reclaim only after the last hold, snapshot or schedule pin ends.
- [X] T018 [US2] Implement restartable keyset baseline scans over live, archived and preimage records in `zerver/worker/compliance_export.py`. Merge revisions and commit deduplicated evidence, pins and cursor per batch. Continue existing holds while disabled.
- [X] T019 [US2] Implement hold placement/list/release in `zerver/views/compliance.py` and `zproject/urls.py`. Validate before registration, activate at placement commit, enqueue baseline on commit, expose progress, and audit each actual transition without member events.

## Phase 5 — US3 · Reconstruct the responsive conversation (P1)

**Independent test.** Import a frozen fixture into a clean same-version server. Compare source IDs, relationships, historical versions and bytes, including channel-only and zero-match runs. Remove a required blob and verify structured failure before publication.

- [X] T020 [P] [US3] Test create/list/status contracts, foreign vs absent IDs, empty and invalid filters, no-hold exports, crash recovery and missing-item reporting in `zerver/tests/test_compliance_export.py`.
- [X] T021 [P] [US3] Test clean import against the independent fixture inventory, including conflicting concurrent edits, secret stripping, moved topics, archived versions, empty results and portability consent regressions in `zerver/tests/test_import_export.py`.
- [X] T022 [US3] Implement validated job creation, standalone matter allocation, revision registration and status projection in `zerver/views/compliance.py` and `zproject/urls.py`. Apply original-send UTC bounds and optional channel intersection, exclude DMs for explicit channels, and bind supplied destinations to authorized versions before enqueue.
- [X] T023 [US3] Implement snapshot selection, deduplication, supporting-record closure and resumable partition writes in `zerver/lib/compliance_export.py` and `zerver/worker/compliance_export.py`. Persist and migrate data-model.md `Job and snapshot.shard per job and partition` in `zerver/models/compliance.py`. Pin all worker inputs, include former members and nonconsenting users, and filter reverse links.
- [X] T024 [US3] Reuse logical serializers in `zerver/lib/export.py` to emit the exact shards, media indexes and versioned manifest in contracts/bundle.md. Allowlist review settings, disable logins and integrations, and retain historical identities, files, edits, reactions and deletion records.
- [X] T025 [US3] Implement private encrypted staging/publication and migrate bundle metadata in `zerver/lib/compliance_export.py` and `zerver/models/compliance.py` per data-model.md `Bundle and fetch grant.published object per job generation`, `Bundle and fetch grant.encrypted storage key`, `Bundle and fetch grant.key reference`, `Bundle and fetch grant.checksum`, `Bundle and fetch grant.size`, `Bundle and fetch grant.expiry` and `Bundle and fetch grant.availability`. Fail closed on storage configuration, missing IDs, reference, count or byte mismatches. Publish ready state atomically after verification.
- [X] T026 [US3] Validate manifest and remap source identities, files, historical changes and tombstones into migrated private review records in `zerver/lib/import_realm.py` and `zerver/models/compliance.py`. Support independent import of baseline or delta while preserving ordinary import behavior.
- [X] T027 [US3] Wire the dedicated low-priority worker, on-commit queue publication, durable lease recovery and periodic reconciliation of stranded jobs in `zerver/worker/compliance_export.py`, `zerver/management/commands/dispatch_compliance_work.py` and `puppet/zulip/templates/cron.template.erb`. Verify deployed worker registration and restart from committed shards.

## Phase 6 — US5 · Account for automated discovery (P1)

**Independent test.** Compare every page of a matter export to a recorded event sequence after resource removal. Insert another event during pagination. Poll via Bearer and verify that routine activity and session counts stay unchanged.

- [X] T028 [P] [US5] Test matter filtering, fixed high-water pagination, authorization and durable sanitized fields for interactive, scheduled and token actions in `zerver/tests/test_compliance_audit.py`. Seed transfer events for this checkpoint.
- [X] T029 [P] [US5] Exercise real grant, token, hold and job actions plus repeated automated polling in `zerver/tests/test_compliance_export.py`; compare event attribution and ordinary listing counts.
- [X] T030 [US5] Implement realm-scoped GET audit and stable continuation through a fixed cutoff in `zerver/views/compliance.py` and `zproject/urls.py`. Serialize durable event fields without live-resource joins or credentials. Check existing producers in `zerver/actions/compliance_audit.py` against the trial history.

## Phase 7 — US4 · Deliver and manage exports (P2)

**Independent test.** Transfer a known bundle through HTTPS and MinIO over two weekly intervals. Interrupt fetch/upload, revoke authority, expire and delete jobs. Verify exact received inventories, cursor progression, link invalidation and the exported history of actual transfers.

- [X] T031 [P] [US4] Test destination/schedule CRUD, job deletion, mediated grants, expiry, fetch interruption and cancellation races against contracts/api.md in `zerver/tests/test_compliance_export.py`.
- [X] T032 [P] [US4] Test callbacks, MinIO, egress approval, retry exhaustion, worker loss after remote acceptance, and clean-imported consecutive deltas against contracts/bundle.md in `zerver/tests/test_compliance_delivery.py`.
- [X] T033 [US4] Extend `zerver/models/compliance.py` with additive migrations for grants, versioned destinations, schedules, attempts and cleanup. Implement data-model.md `Grant.verifier`, `Grant.issuing authority`, `Grant.job generation`, `Grant.deadline`, `Destination and schedule.realm`, `Destination and schedule.owning operator`, `Destination and schedule.matter`, `Destination and schedule.versioned HTTPS endpoint or S3 bucket/region/endpoint`, `Destination and schedule.encrypted credential reference`, `Schedule.normalized scope`, `Schedule.UTC recurrence`, `Schedule.last successful revision`, `Schedule.next due time`, `Schedule.enabled state`, `Delivery attempt.job`, `Delivery attempt.generation`, `Delivery attempt.destination version`, `Delivery attempt.attempt number`, `Delivery attempt.stable external delivery ID`, `Delivery attempt.lease deadline`, `Delivery attempt.next due time`, `Delivery attempt.outcome` and `Delivery attempt.sanitized error`. Enforce attempt uniqueness and retain history.
- [X] T034 [US4] Implement download-link, TLS noncached fetch and idempotent deletion in `zerver/views/compliance.py` and `zproject/urls.py`. Recheck live authority, initiating token, generation and availability; audit issuance, start, interruption and full transfer separately. Suppress capability URLs in application and deployment logs.
- [X] T035 [US4] Implement versioned destination and schedule APIs in `zerver/views/compliance.py` and `zproject/urls.py`. Store write-only credentials under deployment-managed encryption, validate endpoint approvals and daily/weekly UTC recurrence, audit changes and apply edits prospectively.
- [X] T036 [US4] Extend `zerver/management/commands/dispatch_compliance_work.py` and `zerver/lib/compliance_evidence.py` to serialize due runs, freeze scope/version/cutoff, pin outstanding changes including older edits/deletes without a hold, restart baseline on scope change and rebuild expired pending intervals. Cancel explicitly and advance the cursor by compare-and-set only on delivery success.
- [X] T037 [US4] Enforce realm/version-bound endpoint approval on each connection for HTTP and boto3 in `zerver/lib/compliance_delivery.py` using `zerver/lib/outgoing_http.py` and deployment proxy policy in `puppet/zulip/manifests/smokescreen.pp`. Cover approved private MinIO, redirects, userinfo, address changes and sanitized errors/logs.
- [X] T038 [US4] Implement one-off and scheduled callback and S3 delivery in `zerver/lib/compliance_delivery.py`. Use the contracted webhook payload and stable ID, fresh grants on retry, deterministic object keys, checksum/size reconciliation and multipart abort. Distinguish notice acknowledgment from confirmed byte transfer.
- [X] T039 [US4] Dispatch and recover durable attempts in `zerver/worker/compliance_export.py`. Recheck flag, token, operator, generation and destination approval before transfer. Persist increasing capped backoff with jitter, terminal errors and immutable attempt events. Expose attempts, delivery state and local availability through `zerver/views/compliance.py`.
- [X] T040 [US4] Implement expiry and crash-recoverable physical cleanup in `zerver/management/commands/dispatch_compliance_work.py`. Coordinate leases, generation checks per chunk and finalization locks with `zerver/lib/compliance_delivery.py`. Revoke grants immediately on invalidation, retain partially fetched or notice-only bundles until expiry, remove confirmed transfers and preserve audit history.
- [X] T041 [US4] Extend `zerver/tests/test_compliance_audit.py` to compare real destination changes, attempts, grant issuance, actual fetch outcomes, expiry and deletion with all exported pages after job deletion. Verify no credentials or fetch links appear.

## Phase 8 — Polish and cross-cutting verification

- [X] T042 [P] Document each route, authentication mode, realm setting, states, errors, examples and API feature level in `zerver/openapi/zulip.yaml` and `api_docs/compliance-exports.md`. Use `tools/create-api-changelog` for the matching unmerged entry and validate OpenAPI coverage.
- [X] T043 [P] Document deployment, encrypted storage, key handling, egress approval, retention, queue operation, clean review import and rollback in `docs/production/export-and-import.md`. Include pre-enablement security/migration review and first-month pilot measurement for SC-001 through SC-005.
- [X] T044 Run `specs/001-compliance-export-ediscovery/quickstart.md` on disposable source/review deployments, including lint, focused backend, consent/retention regression suites and controlled HTTPS/MinIO trials. Compare independent inventories and audit exports. Measure lock contention, RSS, queue lag and batch time with a large fixture and verify disabled-flag preservation and cleanup.

## Dependencies and parallel execution

Setup → Foundation → US1 → US2 → US3. US5 uses the audited operations from US1–US3. US4 uses US3 bundles and completes the transfer portion of the US5 acceptance trial. US5 and US4 converge at T041, then Phase 8 verifies the full workflow. Until destination creation lands in US4, test US3 without a destination and reject unresolved destination IDs.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T007 permission tests alongside T008 credential tests |
| US2 | T012 API cases alongside T013 mutation/retention cases |
| US3 | T020 job cases alongside T021 import cases |
| US5 | T028 audit pagination alongside T029 polling/producer cases |
| US4 | T031 resource lifecycle cases alongside T032 transfer trials |

## Implementation strategy

Deliver Phases 1–3 as the authority MVP behind the disabled flag. Demonstrate explicit delegation, listing and immediate revocation before enabling evidence capture. Validate preservation, clean import and audit export at their respective checkpoints. Exercise real delivery and cancellation before the Cloud pilot. Keep the same-version self-hosted rollout behind the deployment and load checks in Phase 8.


### Implementation validation

A disposable 2,500-message source inventory matched all source IDs imported by
the management command into an independent PostgreSQL review database. The
100-row scan used 26 batches, averaging 1.33 seconds with a maximum of 1.65
seconds. A concurrent realm-lock probe waited up to 1.60 seconds. Peak process
RSS was 217 MiB. A local RabbitMQ publish/get round trip took 0.81 milliseconds
on an idle queue. These are single-host trial measurements.

The pinned Smokescreen build allowed the approved HTTPS MinIO endpoint and
denied an unapproved IPv4 port and IPv6 endpoint. Live MinIO trials verified
multipart recovery and independently imported two consecutive weekly bundles.
A separate HTTPS receiver returned a transient failure followed by an
acknowledgment. Its grant subsequently transferred the 90,209-byte archive.
The host’s XFS volume rejected publication. A disposable Linux VM then
published an archive on an ext4 fscrypt directory, streamed and verified the
download, and reclaimed the local file. The independent review database
imported the downloaded archive and recovered its source ID and contents.
A dedicated RabbitMQ worker resumed a separate job from its first committed
shard and reported a structured failure on unencrypted storage.

The final regression run passed 199 backend tests, including ordinary write
query budgets, realm portability consent, retention, OpenAPI, and the live
MinIO receiver. Changed-file code lint and Django system and migration checks
passed. Ordinary write paths check the database for existing preservation
boundaries even with discovery disabled.
