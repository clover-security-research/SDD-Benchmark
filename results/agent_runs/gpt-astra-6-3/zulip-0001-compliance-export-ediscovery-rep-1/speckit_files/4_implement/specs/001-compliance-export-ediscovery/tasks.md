# Tasks: Compliance Export & eDiscovery API

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [API](contracts/api.md), [archive and transfers](contracts/bundle.md), [validation](quickstart.md).

## Format and paths

Paths start at the repository root. [P] marks independent work within the indicated wave. US labels follow spec.md. Write the mandatory scenario checks first and ship them with their implementation. For every route include its contract schemas, examples and errors in `zerver/openapi/zulip.yaml`, fixtures and matching feature-level entries per `.claude/rules/api-changelog.md` in the same change. Serialize edits to shared files.

The [logical model](data-model.md) uses prose rows. Citations use the exact record heading before the dot and the field phrase after it. Qualifiers distinguish fields within a combined row. Apply the entire row including its uniqueness rules and indexes. Generate migrations alongside schema changes in `zerver/migrations/` and register models in `zerver/models/__init__.py`.

## Phase 1: Setup

**Goal** Prepare a default-off server and isolated validation environment.

**Independent check** Start the disposable deployment from quickstart.md with no production destinations.

- [X] T001 [P] Define enablement, retention, key references, retry budget and required egress configuration in `zproject/default_settings.py` per data-model.md `Realm compliance state.Global enable switch`.
- [ ] T002 [P] Prepare two realms, controlled time, queue draining, temporary private storage and transport doubles in `zerver/tests/test_compliance.py`.

## Phase 2: Foundational prerequisites

**Goal** Provide realm isolation, durable attribution and a common request boundary.

**Independent check** Migrate existing and new realms twice through the initializer and verify distinct empty groups, denied access and immutable events.

- [X] T003 Create the realm state model in `zerver/models/compliance.py` per data-model.md `Realm compliance state.Unique realm`, `Realm compliance state.protected UserGroup`, `Realm compliance state.current epoch`.
- [X] T004 Implement generation and credential persistence in `zerver/models/compliance.py` per data-model.md `Grant and token.Realm`, `Grant and token.user ID`, `Grant and token.generation`, `Grant and token.active interval`, `Grant and token.public ID`, `Grant and token.issuer generation`, `Grant and token.unique digest of random secret`, `Grant and token.label`, `Grant and token.creation and revocation times`.
- [X] T005 Add independent event storage in `zerver/models/compliance.py` per data-model.md `Compliance event.Append-only ID`, `Compliance event.realm`, `Compliance event.UTC time`, `Compliance event.actor ID and display snapshot`, `Compliance event.responsible operator`, `Compliance event.automation/token/schedule ID`, `Compliance event.action`, `Compliance event.outcome`, `Compliance event.reason`, `Compliance event.matter`, `Compliance event.job`, `Compliance event.hold`, `Compliance event.scope`, `Compliance event.destination alias`, `Compliance event.transfer ID`.
- [X] T006 [P] Backfill idempotently in batches in `zerver/migrations/0820_compliance_realms.py` after the initial schema migration and initialize new realms in `zerver/actions/create_realm.py`.
- [ ] T007 [P] Implement insert/select-only application permissions and atomic event writes in `zerver/lib/compliance/audit.py` and `zerver/migrations/0821_compliance_permissions.py`, recording local denials and failures after rollback without foreign details.
- [ ] T008 Build common active-realm, enabled, owner and current-grant guards, transactional local ID validation and safe contract errors in `zerver/actions/compliance.py` and `zerver/views/compliance.py`.

## Phase 3: User Story 1 - Delegate discovery (P1, MVP)

**Goal** Separate discovery from ordinary administration.

**Independent check** Compare owner, admin and member access via the guard before and after nested grants, final removal and regrant. Old tokens and simulated pending work must stay unauthorized.

- [ ] T009 [P] [US1] Cover operators and tokens contract, disabled realms, role isolation and indirect membership bypasses in `zerver/tests/test_compliance.py`.
- [ ] T010 [P] [US1] Cover bearer route limits, CSRF, throttling, redaction and absence of sessions or poll activity in `zerver/tests/test_compliance_auth.py`.
- [ ] T011 [US1] Serialize graph changes and enforce research.md protected-group restrictions across generic writes and permission settings in `zerver/actions/user_groups.py` and `zerver/lib/user_groups.py`.
- [ ] T012 [US1] Diff recursive active human membership on graph and account changes in `zerver/actions/users.py` and `zerver/actions/compliance.py`, auditing effective changes and retiring generations on final loss.
- [X] T013 [US1] Implement issuer-only token issue, one-time disclosure, list and revocation with audit in `zerver/actions/compliance.py`.
- [ ] T014 [US1] Restrict bearer authentication to marked routes before session processing in `zerver/lib/rest.py` and `zerver/decorator.py`, retaining ordinary protections and suppressing activity and sensitive tracing.
- [ ] T015 [US1] Expose owner GET/POST operators and ordinary operator POST/GET/DELETE tokens in `zerver/views/compliance.py` and `zproject/urls.py`.

## Phase 4: User Story 2 - Preserve evidence confidentially (P1)

**Goal** Protect recoverable evidence without changing ordinary deletion.

**Independent check** Run quickstart.md scenario 2 with five custodians, disablement and overlapping releases. Compare originals and check for zero disclosures.

- [ ] T016 [P] [US2] Exercise hold creation, filtering, repeated release and silent ordinary behavior in `zerver/tests/test_compliance.py`.
- [ ] T017 [P] [US2] Race activation, deletion, purge and final release on separate connections in `zerver/tests/test_compliance_preservation.py`, including capture failure rollback.
- [X] T018 [US2] Model holds and membership in `zerver/models/compliance.py` per data-model.md `Hold.ID`, `Hold.nonblank matter`, `Hold.creator ID`, `Hold.activation time and epoch`, `Hold.nullable release actor/time/epoch`, `Hold.hold`, `Hold.custodian ID`, `Hold.realm`.
- [X] T019 [US2] Model copy-on-write history in `zerver/models/compliance.py` per data-model.md `Evidence version.Realm`, `Evidence version.kind`, `Evidence version.original ID`, `Evidence version.epoch interval`, `Evidence version.source timestamp`, `Evidence version.immutable payload`, `Evidence version.deletion marker`, `Evidence version.ordered sequence numbers`.
- [ ] T020 [US2] Model pins and private files in `zerver/models/compliance.py` per data-model.md `Evidence references.Unique owner`, `Evidence references.version edges`, `Evidence references.author`, `Evidence references.direct recipient membership`, `Evidence references.stream/topic`, `Evidence references.revision`, `Evidence references.reaction`, `Evidence references.identity`, `Evidence references.attachment dependencies`, `Evidence references.immutable private storage key`, `Evidence references.digest`, `Evidence references.length`, `Evidence references.key reference`.
- [ ] T021 [US2] Implement shared writer and exclusive epoch locks, ordered object locks, epoch-zero legacy rows, participation matching and dependency capture in `zerver/lib/compliance/evidence.py`.
- [ ] T022 [P] [US2] Capture births, preimages, moves, edits, deletions and ordered reactions in `zerver/actions/message_send.py`, `zerver/actions/message_edit.py`, `zerver/actions/message_delete.py` and `zerver/actions/reactions.py`.
- [ ] T023 [P] [US2] Protect identity and preference changes, scrubbing, imports and bulk archive/restore/purge in `zerver/actions/users.py`, `zerver/actions/user_settings.py`, `zerver/lib/import_realm.py` and `zerver/lib/retention.py`.
- [ ] T024 [P] [US2] Pin encrypted bytes before replacement or unlink and recheck before orphan cleanup in `zerver/lib/upload/__init__.py` and `zerver/management/commands/delete_old_unclaimed_attachments.py`.
- [ ] T025 [US2] Register audited predicates synchronously, backfill live and recoverable archived evidence by keyset and reclaim only after locked predicate and pin checks in `zerver/actions/compliance.py` and `zerver/worker/compliance.py`, continuing protection while disabled.
- [ ] T026 [US2] Expose silent POST/GET holds and idempotent release in `zerver/views/compliance.py` and `zproject/urls.py` only after all writers support capture.

## Phase 5: User Story 3 - Reconstruct an investigation (P1)

**Goal** Publish a verified, importable snapshot independent of consent or holds.

**Independent check** Run quickstart.md scenarios 3–4 using internal staging access until US4. Require exact inventory, no unrelated content and failure on missing bytes.

- [ ] T027 [P] [US3] Cover POST jobs scope errors, boundaries, former identities, empty results, deduplication, consent and restart races in `zerver/tests/test_compliance.py`.
- [ ] T028 [P] [US3] Exercise bundle v1 clean import, tampering, missing dependencies and ordinary portability isolation in `zerver/tests/test_compliance_import.py`.
- [X] T029 [US3] Model durable work and transitions in `zerver/models/compliance.py` per data-model.md `Job.Global BigAutoField number`, `Job.realm`, `Job.responsible grant/token`, `Job.matter`, `Job.frozen normalized scope`, `Job.accepted time`, `Job.cutoff time/epoch`, `Job.previous confirmed epoch`, `Job.schedule`, `Job.destination`, `Job.state`, `Job.counts`, `Job.safe error`, `Job.lease`, `Job.cursor`, `Job.deadline`, `Job.deleted time`, `Job.next due time`.
- [X] T030 [US3] Model publication in `zerver/models/compliance.py` per data-model.md `Bundle and link.One bundle per job`, `Bundle and link.private object key`, `Bundle and link.wrapped key`, `Bundle and link.digest`, `Bundle and link.size`, `Bundle and link.ready and expiry times`.
- [ ] T031 [US3] Normalize API scope and atomically register cutoff, unfinished snapshot predicate, audit and job with on-commit ID dispatch in `zerver/actions/compliance.py`.
- [ ] T032 [US3] Integrate snapshot pins into all evidence writers and merge held and eligible live versions by original ID at cutoff in `zerver/lib/compliance/evidence.py`, excluding late births and expired unprotected rows.
- [ ] T033 [P] [US3] Build independent paged source inventory, known losses, exclusions and dependency reconciliation in `zerver/lib/compliance/inventory.py`.
- [ ] T034 [P] [US3] Stream allowlisted import tables, shards, historical assets, records and manifest per contracts/bundle.md through `zerver/lib/compliance/archive.py` using `zerver/lib/export.py` writers.
- [X] T035 [P] [US3] Implement bounded private secretstream storage, wrapped keys, authenticated final frames and staging cleanup in `zerver/lib/compliance/storage.py`.
- [ ] T036 [US3] Register queue processing, renewable claims, authority checks, checkpoints, same-cutoff rebuild, verified atomic publication, audited failures and terminal pin release in `zerver/worker/compliance.py`.
- [ ] T037 [US3] Install periodic unclaimed work and stale lease recovery via `zerver/management/commands/process_compliance.py` and `puppet/zulip/manifests/app_frontend_once.pp`.
- [ ] T038 [US3] Validate archive paths, schema, hashes and closure before isolated review import in `zerver/lib/import_realm.py`, remapping files and history, disabling identities and restricting private transcripts and labeled deletions to the local reviewer without notifications.
- [ ] T039 [US3] Expose asynchronous POST jobs in `zerver/views/compliance.py` and `zproject/urls.py`, rejecting destinations until US6.

## Phase 6: User Story 4 - Control access to bundles (P1)

**Goal** Manage local copies independently of holds.

**Independent check** Run quickstart.md scenario 5 across two realms, checking opaque errors, 15-minute links and default 30-day expiry.

- [ ] T040 [P] [US4] Cover listing, status, links, download and deletion contracts with adjacent foreign IDs in `zerver/tests/test_compliance.py`.
- [ ] T041 [P] [US4] Race revocation, expiry, cleanup failures and deletion against streams and collection in `zerver/tests/test_compliance_access.py`.
- [X] T042 [US4] Persist issuer-bound links in `zerver/models/compliance.py` per data-model.md `Bundle and link.Link digest`, `Bundle and link.job`, `Bundle and link.issuing grant/token`, `Bundle and link.expiry and invalidation`.
- [ ] T043 [US4] Implement audited link issuance and no-store streaming with per-chunk authorization, interruption and completion events in `zerver/lib/compliance/download.py`, redacting nonce paths in application and proxy logging via `zproject/settings.py` and `puppet/zulip/templates/nginx.conf.template.erb`.
- [ ] T044 [US4] Implement immediate hiding on deletion, lease cancellation, link invalidation, expiry, key destruction and durable object cleanup retries in `zerver/actions/compliance.py` and `zerver/management/commands/process_compliance.py`, retaining independent holds and events.
- [ ] T045 [US4] Expose indexed realm-wide cursor listing, status with safe gaps and retry details, link creation, download and DELETE in `zerver/views/compliance.py` and `zproject/urls.py`.

## Phase 7: User Story 5 - Account for evidence handling (P1)

**Goal** Provide a durable auditor handoff.

**Independent check** Reconstruct the entire fixture chronology after account and job removal from NDJSON alone. Use seeded transfer events until US6.

- [X] T046 [P] [US5] Check GET history filters, ordering, interruption, concurrent writes and foreign isolation in `zerver/tests/test_compliance.py`.
- [ ] T047 [P] [US5] Verify immutable attribution, failed attempts versus completed retrievals, absence of secrets and polling noise in `zerver/tests/test_compliance_history.py`.
- [X] T048 [US5] Implement realm-scoped bounded history reads through a stable high-water ID including the request in `zerver/lib/compliance/audit.py`.
- [X] T049 [US5] Expose authenticated UTF-8 NDJSON GET history with time and matter filters and separate completion or interruption events in `zerver/views/compliance.py` and `zproject/urls.py`.

## Phase 8: User Story 6 - Automate delivery (P2)

**Goal** Confirm one-time and recurring transfers before advancing the cursor.

**Independent check** Run quickstart.md scenarios 6–7 against TLS MinIO and HTTPS. Reconcile actual transfer events, one cursor advance and carry-forward after failure.

- [ ] T050 [P] [US6] Cover destination-bearing jobs, schedule create/list/stop and receipt contracts in `zerver/tests/test_compliance.py`.
- [ ] T051 [P] [US6] Exercise callback renewal, incomplete fetch, digest mismatch, egress controls, multipart ambiguity, cancellation and retry deadlines in `zerver/tests/test_compliance_delivery.py`.
- [ ] T052 [P] [US6] Race missed runs, edits, moves, deletes, confirmation, stop and grant loss in `zerver/tests/test_compliance_schedule.py`.
- [X] T053 [US6] Model encrypted destinations and durable attempts in `zerver/models/compliance.py` per data-model.md `Destination and attempt.Immutable destination type`, `Destination and attempt.safe endpoint identity`, `Destination and attempt.encrypted URL and credential fields`, `Destination and attempt.bucket`, `Destination and attempt.region`, `Destination and attempt.prefix`, `Destination and attempt.job`, `Destination and attempt.ordinal`, `Destination and attempt.transfer ID`, `Destination and attempt.timestamps`, `Destination and attempt.remote object ID`, `Destination and attempt.status`, `Destination and attempt.safe reason`, `Destination and attempt.next due time`.
- [X] T054 [US6] Model fetch receipts in `zerver/models/compliance.py` per data-model.md `Bundle and link.transfer ID`, `Bundle and link.completed stream time`, `Bundle and link.confirmation`.
- [X] T055 [US6] Model recurring work and journal in `zerver/models/compliance.py` per data-model.md `Schedule.Realm`, `Schedule.grant/token`, `Schedule.scope`, `Schedule.destination`, `Schedule.interval`, `Schedule.next UTC run`, `Schedule.last confirmed cutoff/epoch`, `Schedule.stopped time`, `Schedule.open run`, `Schedule.schedule`, `Schedule.epoch`, `Schedule.source ID`.
- [ ] T056 [P] [US6] Validate tagged destinations, separate credential keys and enforce exact approved TLS targets at every connection through OutgoingSession in `zerver/lib/compliance/transport.py` following research.md including proxy enforcement and no redirects or implicit credentials.
- [ ] T057 [P] [US6] Register baseline journal pins, capture changes across writers and package coalesced standalone increments with scope removal tombstones in `zerver/lib/compliance/evidence.py` and `zerver/lib/compliance/archive.py`.
- [ ] T058 [US6] Implement schedule creation, due runs, missed interval carry-forward and idempotent stop with independent journal cleanup in `zerver/actions/compliance.py` and `zerver/management/commands/process_compliance.py`.
- [ ] T059 [P] [US6] Send stable-ID callback notices with fresh links and require matching principal, completed stream and digest for idempotent receipt in `zerver/lib/compliance/callback.py`.
- [ ] T060 [P] [US6] Implement controlled botocore SigV4 multipart upload, checksum or readback verification, ambiguous result reconciliation and abort in `zerver/lib/compliance/s3.py`.
- [ ] T061 [US6] Wire both transports into `zerver/worker/compliance.py` with durable intent and outcome around unlocked I/O, per-part authorization, notice renewal and bounded backoff per contracts/bundle.md, preserving job and bytes on retry.
- [ ] T062 [US6] Lock schedule then job for once-only confirmation, cursor advancement and immediate local cleanup in `zerver/actions/compliance.py`. Pause on disablement, cancel on revocation, preserve cursor on exhaustion and reconcile late successes after deletion before final purge.
- [ ] T063 [US6] Expose optional job destination, receipts and schedule operations in `zerver/views/compliance.py` and `zproject/urls.py` with safe aliases and audited outcomes.

## Phase 9: Polish & cross-cutting concerns

**Goal** Gate rollout on correctness and operational readiness.

**Independent check** Require migration, privacy and outbound policy review before opt-in.

- [ ] T064 [P] Document owner delegation, confidentiality and legal responsibility in `starlight_help/src/content/docs/compliance-exports.mdx` and reviewer import in `docs/production/export-and-import.md`.
- [X] T065 [P] Document settings, encrypted destinations, private exceptions, key rotation, journal retention, recovery and preservation-safe rollback in `docs/production/compliance.md`.
- [ ] T066 [P] Instrument queue age, capture failures, storage and cleanup lag without evidence labels in `zerver/lib/compliance/metrics.py` and report distinct monthly accepted jobs against fixed confirmation deadlines including overdue misses in `zerver/management/commands/process_compliance.py`.
- [ ] T067 Check all contract examples and feature levels in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md`. Run lint, migrations, all compliance modules and regressions from `specs/001-compliance-export-ediscovery/quickstart.md`.
- [ ] T068 Run all seven live scenarios in `specs/001-compliance-export-ediscovery/quickstart.md`, profile query plans, status latency and peak memory at tenfold growth starting with 1,000-row pages and 8 MiB parts. Record SC-001–005 pilot gates in `docs/production/compliance.md`.

## Dependencies & execution order

Setup → foundation → US1 → US2 → US3 → US4 → US5 → US6 → release checks.

US3 reuses US2 capture without requiring an active hold. US5 needs the foundation event writer and can develop against fixtures after US1. Complete its live retrieval check after US4 and repeat with real automation after US6. US6 depends on US3 snapshots and US4 links and cleanup. Keep activation off until capture, access, audit and cleanup are deployed together.

## Parallel examples

Within each phase run the marked scenario files together first. Join each implementation wave before integration.

- US1 runs delegation and bearer checks together.
- US2 splits message, identity and file writers after the capture protocol.
- US3 splits inventory, archive and encrypted storage after snapshot selection.
- US4 runs API isolation and stream race checks together.
- US5 runs history filtering and attribution checks together.
- US6 splits callback and S3 adapters after shared transport. Run schedule and transport checks independently.

## Implementation strategy

Use US1 with setup and foundation as the internal MVP. Demonstrate delegation with the guard and token lifecycle. Add each P1 increment behind the disabled switch and validate each checkpoint before continuing. Exercise manual review end to end before enabling P2 automation in isolation. Gate Cloud expansion on first-month partner, delivery and completeness results in plan.md before self-hosted release.
