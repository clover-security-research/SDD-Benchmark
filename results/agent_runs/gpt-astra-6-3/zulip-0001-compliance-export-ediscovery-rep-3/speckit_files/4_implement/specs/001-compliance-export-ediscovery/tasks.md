# Tasks: Compliance Export & eDiscovery API

**Input** — [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [API](contracts/api.md), [archive](contracts/bundle.md) and [validation guide](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] identifies independent work within the indicated parallel group. Story numbers follow the specification even when priority changes execution order. In each implementing task, the data-model.md citation governs every following Entity.field reference. Field labels use the model's prose, including spaces, since it supplies no schema identifiers. Apply shared rules in T003 to every later migration.

## Phase 1: Setup (Shared Infrastructure)

- [X] T001 [P] Define default-off discovery, private storage and separate key references, limits, expiry, retry and realm route settings in `zproject/default_settings.py` following research.md.
- [ ] T002 [P] Build two-realm fixtures, controlled clock, disposable keys, independent evidence inventory and dated action ledger from quickstart.md in `zerver/tests/compliance_fixtures.py`.

## Phase 2: Foundational (Blocking Prerequisites)

- [ ] T003 Add shared realm ownership, opaque identifiers, UTC and source snapshot conventions, matching-parent checks and realm indexes in `zerver/models/compliance.py` and register in `zerver/models/__init__.py`. Apply data-model.md opening paragraph to all operational rows and data-model.md `ComplianceEvent.realm_id`, `ComplianceEvent.matter`, `ComplianceEvent.time`, `ComplianceEvent.ID`, `ComplianceEvent.actor ID`, `ComplianceEvent.identity snapshot`, `ComplianceEvent.automation references`, `ComplianceEvent.action`, `ComplianceEvent.outcome`, `ComplianceEvent.sanitized reason`, `ComplianceEvent.scope`, `ComplianceEvent.cutoff`, `ComplianceEvent.relevant object IDs`, `ComplianceEvent.destination alias`, `ComplianceEvent.timestamps`.
- [X] T004 Generate additive event schema in `zerver/migrations/`, enforce append-only retention across parent deletion and exclude compliance tables from ordinary portability in `zerver/lib/export.py`. Repeat migration and exclusion checks with each schema increment.
- [ ] T005 [P] Implement transactional event writes, separate denial and rollback recording, redaction, automated status polling exception and historical linkage in `zerver/lib/compliance/audit.py` per data-model.md `ComplianceEvent.historical authority`, `ComplianceEvent.destination references`.
- [ ] T006 [P] Implement realm-bound object resolution, typed validation, cursor limits, sanitized status mapping and sensitive parameter masking per contracts/api.md in `zerver/views/compliance.py`.
- [ ] T007 Establish on-commit work publication and durable retry conventions in `zerver/lib/compliance/work.py` using `zerver/lib/queue.py`. Enforce the data-model.md lock order and pair every subsequent transition with T005.

## Phase 3: User Story 1 - Delegate discovery authority (P1) 🎯 MVP

**Goal** — Restrict discovery to current delegates without extra administrative powers.

**Independent test** — Run the role matrix in quickstart.md with simulated pending work. Removal stops access, regrant cannot revive old authority and preservation remains enabled.

- [X] T008 [P] [US1] Test delegation GET/PUT, revision conflicts, disabled access, role isolation, foreign IDs, nested grants and unchanged operator powers in `zerver/tests/test_compliance.py`.
- [ ] T009 [P] [US1] Race graph replacement, deactivation and regrant against an authority check in `zerver/transaction_tests/test_compliance.py`, asserting event consistency and stale work rejection.
- [X] T010 [US1] Model and migrate delegated membership in `zerver/models/compliance.py` and `zerver/migrations/` per data-model.md `ComplianceGroup.realm_id`, `ComplianceGroup.root`, `ComplianceGroup.membership edges`, `Authority.realm_id`, `Authority.realm`, `Authority.user`, `Authority.epoch`. Seed empty roots for existing realms and initialize new ones in `zerver/actions/create_realm.py`.
- [ ] T011 [US1] Implement effective membership reconciliation, revision checks, live authorization and disablement invalidation in `zerver/actions/compliance.py`. Bind dependent operations per data-model.md `Authority.issuer`, `Authority.epoch`, `Authority.token ID`.
- [ ] T012 [US1] Guard reachable group changes including join, management, nesting and reactivation in `zerver/actions/user_groups.py` and `zerver/actions/users.py` using research.md eligibility rules. Invalidate dependent work on loss without releasing holds.
- [X] T013 [US1] Route owner-only delegation reads and atomic replacements in `zerver/views/compliance.py` and `zproject/urls.py`. Document and exercise both operations in `zerver/openapi/zulip.yaml`.

## Phase 4: User Story 2 - Preserve evidence confidentially (P1)

**Goal** — Protect existing and future evidence from activation through final applicable release.

**Independent test** — Compare five custodians and unrelated controls through quickstart.md preservation races, overlapping releases and disabled discovery. Verify ordinary visibility, notices and retention.

- [ ] T014 [P] [US2] Test human hold creation, listing, progress, invalid membership, replayed release, complete protected history and silent ordinary surfaces in `zerver/tests/test_compliance.py`.
- [ ] T015 [P] [US2] Race activation, backfill and release against destructive mutations and shared file cleanup, including capture failure rollback, in `zerver/transaction_tests/test_compliance.py`.
- [ ] T016 [US2] Add preservation schema in `zerver/models/compliance.py` and `zerver/migrations/` per data-model.md `Matter.realm_id`, `Matter.reference`, `Matter.realm`, `Matter.creator`, `Matter.creation time`, `Hold.realm_id`, `Hold.matter`, `Hold.name`, `Hold.activation boundary`, `Hold.actor`, `Hold.time`, `Hold.release actor`, `Hold.release boundary`, `Hold.release time`, `HoldCustodian.realm_id`, `HoldCustodian.hold`, `HoldCustodian.local source user`.
- [ ] T017 [US2] Add version and pin tables with bidirectional indexes in `zerver/models/compliance.py` and `zerver/migrations/` per data-model.md `EvidenceVersion.realm_id`, `EvidenceVersion.realm`, `EvidenceVersion.source kind`, `EvidenceVersion.ID`, `EvidenceVersion.change sequence`, `EvidenceVersion.original timestamps`, `EvidenceVersion.text`, `EvidenceVersion.rendered content`, `EvidenceVersion.edit and deletion details`, `EvidenceVersion.recipient and participant provenance`, `EvidenceVersion.reactions`, `EvidenceVersion.identity/configuration snapshots`, `Blob.realm_id`, `Blob.private storage key`, `Blob.size`, `Blob.digest`, `Blob.encryption key reference`, `EvidenceRef.realm_id`, `EvidenceRef.owner`, `EvidenceRef.version`.
- [ ] T018 [US2] Index mutations in `zerver/models/compliance.py` and `zerver/migrations/` per data-model.md `Change.realm_id`, `Change.realm`, `Change.sequence`, `Change.source ID`, `Change.kind`, `Change.before and after scope membership`. Implement shared writer and exclusive boundary advisory locks with committed watermarks in `zerver/lib/compliance/boundaries.py`.
- [ ] T019 [US2] Resolve send-time participation using research.md subscription intervals, authors, DM participants and corroborating receipts in `zerver/lib/compliance/scope.py`. Flag ambiguous gaps and exclude later grants.
- [ ] T020 [US2] Implement atomic activation, immutable membership, conditional release and preimage capture with durable private blob pins in `zerver/lib/compliance/preservation.py`. Separate eligibility from references and fail closed.
- [ ] T021 [P] [US2] Capture sends, edits, topic and channel moves, reactions and individual or bulk deletes in `zerver/actions/message_send.py`, `zerver/actions/message_edit.py`, `zerver/actions/reactions.py` and `zerver/actions/message_delete.py`.
- [ ] T022 [P] [US2] Capture subscription, configuration, identity and channel changes before rewrites or cascades in `zerver/actions/streams.py`, `zerver/actions/realm_settings.py` and `zerver/actions/users.py`.
- [ ] T023 [P] [US2] Protect archived rows, bulk SQL purge paths and linked uploads before destruction in `zerver/lib/retention.py` and `zerver/lib/upload/__init__.py`, including deferred physical deletion.
- [ ] T024 [US2] Register resumable backfill and batched release workers in `zerver/worker/queue_processors.py`. Merge live, archived and preserved versions, honor earlier cutoffs and sweep only eligible unreferenced copies even when discovery is off.
- [ ] T025 [US2] Wire human hold create, list and release with progress in `zerver/views/compliance.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`.

## Phase 5: User Story 3 - Produce a reviewable snapshot (P1)

**Goal** — Collect a fixed, verifiable inventory with or without a hold and import it safely.

**Independent test** — Reconcile the full quickstart.md snapshot fixture after restart and clean import. Verify zero unrelated records, failure on missing files and loss of access after deletion or expiry.

- [ ] T026 [P] [US3] Test job, link and download contracts, invalid scopes, empty results, consent independence, missing evidence, ciphertext, revocation and expiration in `zerver/tests/test_compliance.py`.
- [ ] T027 [P] [US3] Test contracts/bundle.md full archive, unsafe entries, corruption, mapping, deleted evidence, replay and inert isolated import in `zerver/tests/test_compliance_import.py`.
- [ ] T028 [P] [US3] Race cutoff, late commits, restart, duplicate chunks, cancellation and publication in `zerver/transaction_tests/test_compliance.py`.
- [ ] T029 [US3] Freeze and validate selections in `zerver/lib/compliance/scope.py` per data-model.md `Scope.realm_id`, `Scope.custodian IDs`, `Scope.channel IDs`, `Scope.start`, `Scope.end`. Merge eligible sources by original ID and apply cutoff and conversation rules.
- [ ] T030 [US3] Add durable collection and replay constraints in `zerver/models/compliance.py` and `zerver/migrations/` per data-model.md `Job.realm_id`, `Job.matter`, `Job.scope`, `Job.authority`, `Job.cutoff time`, `Job.sequence`, `Job.lower checkpoint`, `Job.schedule`, `Job.destination revision`, `Job.cursor`, `Job.counts`, `Job.sanitized errors`, `Job.lease`, `Job.state`, `Job.phase`, `Job.chunk`. Reserve schedule and revision identifiers for US4.
- [ ] T031 [US3] Migrate storage and access records in `zerver/models/compliance.py` and `zerver/migrations/` per data-model.md `Bundle.realm_id`, `Bundle.job`, `Bundle.manifest digest`, `Bundle.wrapped key`, `Bundle.private path`, `Bundle.completion`, `Bundle.expiry`, `Bundle.state`, `Grant.realm_id`, `Grant.job`, `Grant.recipient`, `Grant.authority`, `Grant.digest of nonce`, `Grant.expiry`, `Grant.consumption state`.
- [ ] T032 [US3] Accept standalone or existing matters, pin pending snapshots at the barrier and enqueue bounded keyset batches with per-realm concurrency limits and resumable leases in `zerver/lib/compliance/collection.py` and `zerver/worker/queue_processors.py`.
- [ ] T033 [P] [US3] Stream allowlisted logical export files, version history, inert context, manifest and category counts per contracts/bundle.md in `zerver/lib/compliance/archive.py`. Include empty collections and known coverage limits.
- [ ] T034 [P] [US3] Implement authenticated chunk encryption, deployment key wrapping, encrypted staging, grant issuance and recipient-checked streaming with per-chunk revalidation in `zerver/lib/compliance/storage.py`.
- [ ] T035 [US3] Independently enumerate expected keys and reconcile payloads, links and digests in `zerver/lib/compliance/collection.py`. Persist actionable gaps, block incomplete output and atomically publish only after fresh authorization.
- [ ] T036 [US3] Implement cancellation, listing removal, access tombstones and periodic expiry, abandoned staging cleanup, lease recovery and retryable byte removal in `zerver/actions/compliance.py` and `zerver/management/commands/process_compliance.py`.
- [ ] T037 [US3] Expose job submission, list, detail, delete, links and no-store digest downloads in `zerver/views/compliance.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`. Mask grant paths in request logging.
- [ ] T038 [US3] Persist review mappings, run IDs and staged progress in `zerver/models/compliance.py` and `zerver/migrations/`. Implement validated resumable full review import in `zerver/lib/import_realm.py` and `zerver/management/commands/import.py` per contracts/bundle.md, exposing only reconciled isolated targets.

## Phase 6: User Story 5 - Reconstruct a matter (P1)

**Goal** — Give an independent reviewer a durable history through a stated boundary.

**Independent test** — Compare exported JSON Lines with the dated ledger after release, account removal and expiry. Seed automation events for this phase and repeat with real transfers in T057.

- [ ] T039 [P] [US5] Test human-only audit download, realm isolation, immutable history, attribution, redaction, denied outcomes and polling exclusion in `zerver/tests/test_compliance.py`.
- [ ] T040 [P] [US5] Test concurrent export boundaries, interrupted streams, rollback events and survival across deletion in `zerver/transaction_tests/test_compliance.py`.
- [ ] T041 [US5] Implement indexed historical joins for delegation, token and destination references in `zerver/lib/compliance/audit.py`. Include the request in the ordered snapshot and record stream completion or failure separately.
- [ ] T042 [US5] Serve versioned UTF-8 JSON Lines through the matter audit route in `zerver/views/compliance.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml` per contracts/api.md.

## Phase 7: User Story 4 - Deliver recurring exports (P2)

**Goal** — Automate authorized one-off and weekly transfers with confirmed coverage.

**Independent test** — Exercise callback acceptance, retrieval and receipt separately. Interrupt a weekly MinIO upload, recover across two intervals and reconcile ordered deltas without duplication or checkpoint loss.

- [ ] T043 [P] [US4] Test token lifecycle and route limits, destination revisions, weekly schedules, callback receipts, direct uploads, retries, expiry and log redaction with isolated TLS and MinIO fixtures in `zerver/tests/test_compliance_delivery.py`.
- [ ] T044 [P] [US4] Test delta archive dependencies, intervening edits, tombstones, foreign baselines, ordering and replay in `zerver/tests/test_compliance_import.py`.
- [ ] T045 [P] [US4] Race due claims, stale confirmations, stop, deletion, revocation and worker crashes against streaming and checkpoint advancement in `zerver/transaction_tests/test_compliance.py`.
- [ ] T046 [US4] Add credentials and revisions in `zerver/models/compliance.py` and `zerver/migrations/` per data-model.md `Token.realm_id`, `Token.public prefix`, `Token.secret digest`, `Token.issuer`, `Token.epoch`, `Token.label`, `Token.created`, `Token.last used`, `Token.revoked`, `DestinationRevision.realm_id`, `DestinationRevision.kind`, `DestinationRevision.approved endpoint`, `DestinationRevision.region`, `DestinationRevision.bucket`, `DestinationRevision.callback identity`, `DestinationRevision.encrypted secret reference`.
- [ ] T047 [US4] Migrate recurrence, job relationships and transfer constraints in `zerver/models/compliance.py` and `zerver/migrations/` per data-model.md `Schedule.realm_id`, `Schedule.authority`, `Schedule.scope`, `Schedule.matter`, `Schedule.destination`, `Schedule.weekly UTC due time`, `Schedule.enabled state`, `Schedule.confirmed sequence`, `Delivery.realm_id`, `Delivery.stable ID`, `Delivery.job`, `Delivery.destination revision`, `Delivery.attempt count`, `Delivery.next attempt`, `Delivery.receipt`, `Delivery.state`.
- [ ] T048 [P] [US4] Implement human issuance, one-time secret return, inventory, terminal revocation and route-scoped Bearer validation in `zerver/lib/compliance/tokens.py`. Keep credentials separate from ordinary sessions and realm audit.
- [ ] T049 [P] [US4] Implement approved revision registration, separate secret wrapping, supersession cancellation and schedule suspension in `zerver/lib/compliance/destinations.py`. Enforce connection-time endpoint checks, verified TLS, redirect rejection and isolated private routes.
- [ ] T050 [US4] Claim weekly runs and retries with skip-locked transactions in `zerver/management/commands/process_compliance.py` and `zerver/lib/compliance/schedules.py`. Freeze baseline or interval, serialize outstanding work and preserve unconfirmed changes across failures.
- [ ] T051 [US4] Extend `zerver/lib/compliance/collection.py` and `zerver/lib/compliance/archive.py` for ordered changed dependencies, scope exits, old edits and changed files per contracts/bundle.md. Prune pins only after obligations end.
- [ ] T052 [US4] Apply validated incremental archives against durable mappings in `zerver/lib/import_realm.py` and `zerver/management/commands/import.py` with exact predecessor checks and idempotent replay.
- [ ] T053 [US4] Register ready-only delivery workers in `zerver/worker/queue_processors.py` and `zerver/lib/compliance/delivery.py`. Audit before unlocked I/O, recheck authority and cancellation each chunk, reconcile uncertain attempts, implement contracts/api.md retry timing and atomically confirm, advance and tombstone once.
- [ ] T054 [P] [US4] Implement OutgoingSession notification, stable idempotency keys, replacement grants, authenticated retrieval tracking and digest receipt validation in `zerver/lib/compliance/callback.py`. Keep operator downloads independent.
- [ ] T055 [P] [US4] Implement direct boto3 multipart upload, deterministic object naming, size and checksum verification, uncertain-response readback and abandoned upload cleanup in `zerver/lib/compliance/s3.py`.
- [ ] T056 [US4] Wire token, destination, schedule and receipt operations, recipient authentication, optional job delivery and separate delivery status in `zerver/views/compliance.py`, `zproject/urls.py` and `zerver/openapi/zulip.yaml`. Connect both transports in `zerver/lib/compliance/delivery.py`.
- [ ] T057 [US4] Reconcile actual automated attempts and receipts with the US5 ledger after expiry in `zerver/tests/test_compliance_delivery.py`. Verify lost authority stops pending work while holds survive.

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T058 [P] Complete API examples in `api_docs/compliance.md`, verify route coverage in `zerver/openapi/zulip.yaml` and generate the matching entry under `api_docs/unmerged.d/` using `tools/create-api-changelog`. Include corresponding documentation in each API commit.
- [ ] T059 [P] Document deployment order, writer drain, periodic command, key rotation, route approvals, recovery, guarded rollback and isolated review in `docs/production/export-and-import.md`.
- [ ] T060 [P] Instrument aggregate outcomes in `zerver/lib/compliance/work.py` and document SC-001–005 denominators, pilot checks and thresholds in `specs/001-compliance-export-ediscovery/quickstart.md`. Measure large-fixture memory, queue lag, mutation latency and lock contention without sensitive labels.
- [ ] T061 Run lint, OpenAPI checks, portability regressions, compliance suites and disposable end-to-end scenarios from `specs/001-compliance-export-ediscovery/quickstart.md`. Review migrations, authorization and egress before enabling discovery.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US5 → US4 → Polish.

US3 reuses US2 participation and preimages even without a hold. US5 consumes the event writer introduced before US1. Its export can be developed against fixtures after Foundation, with lifecycle validation after US3. US4 needs US3 for publication and US5 for final history reconciliation. Run tests first in each phase and land them with their implementation. Serialize edits to shared files and migrations.

## Parallel examples by user story

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T008 role matrix alongside T009 transaction races |
| US2 | T014 and T015, then T021–T023 after T020 |
| US3 | T026–T028, then T033 and T034 after T032 |
| US5 | T039 API coverage alongside T040 boundary races |
| US4 | T043–T045, T048 and T049 after T047, T054 and T055 after T053 |

## Implementation Strategy

Validate US1 first as the delegation MVP behind the disabled flag. Add preservation before collecting sensitive content. Require reconciliation and matter history for the full P1 review workflow. Introduce automation only after local review works. Run T058 documentation work incrementally and T059–T060 in parallel before T061. Keep preservation guards deployed while obligations remain.
