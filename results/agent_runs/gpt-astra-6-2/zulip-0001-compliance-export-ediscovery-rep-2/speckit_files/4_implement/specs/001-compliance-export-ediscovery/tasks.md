---
description: "Implementation tasks for the Compliance Export & eDiscovery API"
---

# Tasks: Compliance Export & eDiscovery API

**Input** — [Specification](spec.md), [plan](plan.md), [research decisions](research.md), [data model](data-model.md), [API contract](contracts/api.md), [bundle contract](contracts/bundle.md) and [acceptance exercises](quickstart.md).

Paths are repository-relative except for linked design documents. Each model task includes its Django migration and registration in `zerver/models/__init__.py` where required. The data model uses descriptive rows rather than a Django field dictionary. Field references below qualify those rows by entity and link to their canonical definitions. For each API increment, document its operations, examples, errors and feature level in `zerver/openapi/zulip.yaml` and `api_docs/changelog.md` using `tools/create-api-changelog`. Write the indicated tests first and run them with the implementation in the same reviewable increment.

## Phase 1: Setup

- [X] T001 [P] Define default-off enablement, Cloud partner realm allowlist, local expiry, encrypted storage and approved route configuration in `zproject/default_settings.py`. Require explicit encryption configuration covering database, staging, spool, bundles and versioned destination secrets before enabling access.
- [X] T002 [P] Build reusable two-realm fixtures and an independently enumerated source inventory in `zerver/tests/compliance_fixtures.py` for the actors, membership intervals, private conversations, history and file cases in [quickstart.md](quickstart.md).

## Phase 2: Foundation

- [X] T003 Introduce [Realm.can_manage_compliance_group](data-model.md) in `zerver/models/realms.py`. Stage the nullable addition, per-realm empty anonymous group backfill and required reference in successive Django migrations under `zerver/migrations/`; initialize new realms in `zerver/actions/create_realm.py`. Verify upgrade from the preceding schema.
- [X] T004 Define confidential RealmAuditLog event types in `zerver/models/realm_audit_logs.py` and a transaction-bound append helper in `zerver/lib/compliance_audit.py`. Implement [Compliance audit event.event type, Compliance audit event.DB time, Compliance audit event.immutable actor ID/label, Compliance audit event.delegated/scheduled identity, Compliance audit event.matter or organization-wide marker, Compliance audit event.scope, Compliance audit event.destination label/revision and Compliance audit event.outcome in extra_data](data-model.md). Keep historical records independent of mutable profiles and disposable objects.
- [X] T005 Exclude authority, confidential events, and compliance-only tables from ordinary realm and single-user export paths in `zerver/lib/export.py`; initialize empty authority on import in `zerver/lib/import_realm.py`. Extend export table classifications with each subsequent migration. Verify portability consent, support export, ordinary audit visibility and fresh imported authority in `zerver/tests/test_import_export.py`.
- [X] T006 Implement shared server/realm rollout checks, current active direct-human membership and realm-qualified missing-resource handling in `zerver/lib/compliance_access.py`. Provide independent entry checks for owner bootstrap, operator requests, workers and download redemption. Preserve ordinary session CSRF rules.

## Phase 3: US1 — Delegate discovery authority (P1, MVP)

**Independent test** — Replace the empty operator set, exercise the same protected permission check before, during and after assignment with existing credentials, and verify ordinary administration rights throughout.

- [X] T007 [P] [US1] Cover owner-only GET/PUT authority, empty replacement, atomic rejection of foreign/inactive users, disabled realms, ordinary admins and immediate revocation in `zerver/tests/test_compliance_authority.py`.
- [X] T008 [P] [US1] Cover generic membership edits, nested-group grants, generic realm-setting changes and unaffected ordinary permissions in `zerver/tests/test_user_groups.py`.
- [X] T009 [US1] Restrict authority membership writes to the owner replacement action in `zerver/actions/user_groups.py` and `zerver/actions/realm_settings.py`; serialize replacements and log each actual grant or removal transactionally via T004.
- [X] T010 [US1] Implement owner-authenticated authority reads/replacements in `zerver/views/compliance.py` and mount the compliance namespace in `zproject/urls.py`. Verify removal with both an existing session and ordinary API credential.

## Phase 4: US2 — Preserve evidence for a matter (P1)

**Independent test** — Hold five custodians, overlap one in a second matter, then edit, delete, expire, purge and remove an account. Inspect preserved identities, versions and bytes through both releases while checking the member sees ordinary deletion without notice.

- [X] T011 [P] [US2] Test hold create/list/release, organization isolation, ordinary member views, historical membership, overlapping matters and account removal in `zerver/tests/test_compliance_holds.py`.
- [X] T012 [P] [US2] Exercise both PostgreSQL commit orders for activation versus purge, release versus backfill and file cleanup versus capture in `zerver/tests/test_compliance_concurrency.py`. Assert unrelated records remain eligible for disposal.
- [X] T013 [US2] Model [Matter.realm and Matter.matter reference; Custodian.immutable realm, Custodian.source user ID, Custodian.live profile reference, Custodian.point-in-time attribution and Custodian.allowed settings; Hold.matter, Hold.custodian set, Hold.operator, Hold.activation cutoff, Hold.released_at and Hold.released_by](data-model.md) in `zerver/models/compliance.py`, including realm-qualified keys and release transition.
- [X] T014 [US2] Add [Evidence version.realm, Evidence version.source type/ID, Evidence version.revision, Evidence version.original send time, Evidence version.participation, Evidence version.payload and Evidence version.dependency references; Coverage.hold, Coverage.snapshot or pending increment, Coverage.versions and Coverage.immutable attachment objects](data-model.md) in `zerver/models/compliance.py`; index scoped scans and deduplicate shared versions and files. Introduce job/interval relationships with their respective migrations.
- [X] T015 [US2] Implement the shared scope resolver in `zerver/lib/compliance_scope.py`: validate all references and UTC bounds before writes, union authorship with original-send subscription intervals and personal/group DM recipients, apply explicit channel filters, and disclose gaps when contemporaneous delivery evidence is incomplete.
- [X] T016 [US2] Implement realm-first transaction locking, cutoff activation, idempotent bounded live/archive backfill, before-image capture and release in `zerver/actions/compliance_holds.py`. Recheck active coverage before writing edges; retain evidence until all references and ordinary retention permit disposal.
- [X] T017 [US2] Wire transactional capture into `zerver/actions/message_send.py`, `zerver/actions/message_edit.py`, `zerver/actions/message_delete.py`, `zerver/actions/reactions.py`, `zerver/actions/streams.py` and `zerver/actions/users.py`. Track membership changes, old/new locations, edits with history disabled, tombstones, configuration and attribution before identity scrubbing.
- [X] T018 [US2] Pin immutable bytes including history-only uploads before source unlink; guard archive purge, ordinary retention and orphan cleanup against pending baseline and active references in `zerver/lib/retention.py`, `zerver/actions/uploads.py` and `zerver/lib/upload/__init__.py`. Recheck under lock before local or S3 deletion.
- [X] T019 [US2] Expose confidential hold creation, paged list and idempotent release in `zerver/views/compliance.py` and `zproject/urls.py`; audit transitions and enqueue backfill after commit via `zerver/worker/deferred_work_high_latency.py`. Gate activation on capture and cleanup readiness across workers; keep preservation active when access is disabled.

## Phase 5: US3 — Reconstruct a scoped conversation (P1)

**Independent test** — Export overlapping custodians and import into a clean same-version realm. Reconcile every expected message, setting, version and file against the source inventory, including zero matches. Interrupt staging or remove a required file and verify the reported outcome and access to bytes.

- [X] T020 [P] [US3] Exercise job creation/list/detail, links, deletion, expiry, foreign references, snapshot races and restart before/after sealing in `zerver/tests/test_compliance_export.py`.
- [X] T021 [P] [US3] Test the [bundle contract](contracts/bundle.md) by same-version import in `zerver/tests/test_compliance_import.py`: cover held/deleted evidence, open and exact bounds, explicit channels, nonconsent, shared files, empty results, missing files, secret exclusions and out-of-scope conversations.
- [X] T022 [US3] Implement [Job.sequential PK, Job.realm, Job.matter, Job.immutable operator/token/schedule identity, Job.normalized scope, Job.state, Job.snapshot timestamp/cutoff, Job.sealed staging generation, Job.inventory, Job.counts, Job.failure stage and Job.affected IDs; Bundle.job, Bundle.private storage key, Bundle.byte count, Bundle.checksum, Bundle.completed_at, Bundle.expires_at and Bundle.removed_at; Grant.digest of random secret, Grant.issuing operator/credential, Grant.job, Grant.purpose and Grant.deadline](data-model.md) in `zerver/models/compliance.py`.
- [X] T023 [US3] Implement job admission, generated standalone matter references, paged list and detail in `zerver/views/compliance.py` and `zproject/urls.py`. Persist normalized scope and audit creation before queueing only the job ID after commit. Return immediately; integrate optional destination validation in US4.
- [X] T024 [US3] Acquire the realm fence before establishing a single primary PostgreSQL repeatable-read snapshot in `zerver/lib/compliance_snapshot.py`. Protect candidate blobs before GC can proceed, keyset-stage live and held rows, record database snapshot time and replace temporary protection with exact pins at seal. Fail an established but unsealed snapshot on loss; resume only sealed generations.
- [X] T025 [US3] Isolate reusable logical archive writers in `zerver/lib/export.py` as a behavior-preserving change. Build the allowlisted import closure, zero-result scaffolding, reviewer manifest and bounded batch/file writers in `zerver/lib/compliance_bundle.py` following [bundle.md](contracts/bundle.md). Normalize historical and removed content for review and retain source IDs through importer remapping.
- [X] T026 [US3] Reconcile staged IDs, closure, counts, relative paths, byte lengths and SHA-256 digests before atomic publication in `zerver/lib/compliance_bundle.py`. Dispatch via `zerver/worker/deferred_work_high_latency.py` including deployment fallback. Record redacted stage/item failures and clean abandoned staged output and barriers.
- [X] T027 [US3] Implement grant issuance, gated TLS streaming, job retry and tombstoned deletion in `zerver/views/compliance.py` and `zproject/urls.py`. Revalidate originating authority, credential, deadline and availability; distinguish issuance/start/interruption/full transmission in the trail. Manual fetch leaves the bundle available. Suppress raw capability paths in app and proxy logs including `puppet/zulip/templates/nginx.conf.template.erb`.
- [X] T028 [US3] Implement periodic expiry, lease recovery and idempotent byte cleanup in `zerver/management/commands/process_compliance_jobs.py` and register it in `puppet/zulip/manifests/cron.pp`. Revoke grants and audit atomically before cleanup; fence stale workers against publication after deletion or expiry.

## Phase 6: US4 — Deliver evidence on demand or on schedule (P2)

**Independent test** — Submit with a scoped token, fetch a callback bundle and run two weekly MinIO intervals across a failed transfer, lost acknowledgement and older-message changes. Verify one confirmed transfer per interval, contiguous coverage and quiet polling.

- [X] T029 [P] [US4] Test the token and destination/schedule CRUD contracts, paused and disabled states, credential revocation and ordinary session/activity isolation in `zerver/tests/test_compliance_automation.py`.
- [X] T030 [P] [US4] Test callback notice versus full fetch, approved on-premises MinIO, route changes, retries, lease loss, terminal failure and gap-free independently importable increments in `zerver/tests/test_compliance_delivery.py`.
- [X] T031 [US4] Model [Destination revision.realm, Destination revision.type, Destination revision.immutable revision, Destination revision.approved route, Destination revision.callback URL, Destination revision.S3 endpoint/region/bucket/prefix and Destination revision.encrypted credential reference; Automation token.token ID, Automation token.realm, Automation token.operator, Automation token.scope, Automation token.digest and Automation token.created/revoked timestamps](data-model.md) in `zerver/models/compliance.py`. Pin revisions and retain redacted labels.
- [X] T032 [US4] Model [Schedule.realm, Schedule.operator, Schedule.matter, Schedule.scope, Schedule.destination revision, Schedule.cadence, Schedule.UTC next due, Schedule.confirmed cutoff and Schedule.paused status; Change journal.transaction-ordered cursor, Change journal.source/version IDs and Change journal.tombstones; Delivery attempt.job, Delivery attempt.interval, Delivery attempt.ordinal, Delivery attempt.lease/fencing generation, Delivery attempt.timestamps, Delivery attempt.next retry, Delivery attempt.redacted result and Delivery attempt.object key/checksum or callback receipt](data-model.md) in `zerver/models/compliance.py`. Constrain interval identity by schedule and both cutoffs.
- [X] T033 [US4] Implement own-token issuance, metadata listing and permanent revocation in `zerver/views/compliance.py` and operational bearer authentication in `zerver/decorator.py`. Reveal the secret once, recheck operator/token on use, exclude bearer access to authority and token management, and prevent routine polling from updating ordinary sessions, activity or audit listings.
- [X] T034 [US4] Implement versioned destination CRUD, weekly anchored schedule CRUD/pause/resume and routing in `zerver/views/compliance.py` and `zproject/urls.py`. Validate the entire request, audit changes, bind jobs to revisions, apply updates to future intervals and start a new baseline on evidence scope changes.
- [X] T035 [US4] Extend mutation capture in `zerver/actions/compliance_holds.py` and interval selection in `zerver/lib/compliance_snapshot.py` to journal in commit order from schedule creation, including scope exits, edits and deletions. Lock one outstanding interval, freeze its upper bound, export baseline then changes with complete import closure. Retain pending versions and pins through disablement and failure until confirmation or cancellation.
- [X] T036 [US4] Implement deployment-approved HTTPS callback and S3 transports in `zerver/lib/compliance_delivery.py` using `zerver/lib/outgoing_http.py` and boto3. Enforce per-realm origin, connect-time address, TLS trust and bucket/prefix restrictions on both paths; disable redirects, endpoint discovery and ambient credentials. Stream multipart uploads with stable keys, verify size and checksum, reconcile ambiguous acknowledgements and clean abandoned uploads.
- [X] T037 [US4] Integrate leased attempts, bounded exponential backoff with jitter and retry of the same delivery/interval in `zerver/management/commands/process_compliance_jobs.py` and `zerver/lib/compliance_delivery.py`. Recheck authority, token, route approval and tombstone before I/O; log attempts before I/O and sanitized outcomes afterward. Renew callback grants on retry. After expiry rebuild only from identical retained evidence or fail explicitly.
- [X] T038 [US4] Integrate full callback transmission in `zerver/views/compliance.py` with the same fenced confirmation used for verified uploads in `zerver/lib/compliance_delivery.py`. Atomically advance the cutoff once, revoke grants, mark delivered and queue local disposal; preserve unconfirmed coverage on acknowledgement alone, suspension or interruption.

## Phase 7: US5 — Account for evidence months later (P2)

**Independent test** — Export one realm's audit history after disposal; reconstruct manual, token and scheduled actions across a matter using only the trail. Distinguish unused grants, interrupted streams and completed downloads.

- [X] T039 [P] [US5] Test audit filtering, frozen pagination during concurrent writes, single export event and foreign realm isolation through the API in `zerver/tests/test_compliance_audit.py`.
- [X] T040 [P] [US5] Exercise the reconstruction scenario in `zerver/tests/test_compliance_audit_history.py` with account, credential, destination and bundle removal. Compare events to an independent expected timeline, including organization-wide changes; inspect ordinary exports and listings for leakage.
- [X] T041 [US5] Implement read-only GET audit in `zerver/views/compliance.py` and `zproject/urls.py` using `zerver/lib/compliance_audit.py`. Freeze an upper bound, order by database time and ID, scope cursors to realm and filters, support matter and UTC bounds, and record the export once across pages. Verify all FR-012 transitions retain actor, delegation, effective scope, redacted destination and outcome after disposal.

## Phase 8: Polish and cross-cutting verification

- [X] T042 [P] Document operator assignment, confidential holds, historical limits, recovery and delivery confirmation in `starlight_help/src/content/docs/compliance-exports.md`; document encryption, authorized private routes, worker readiness, expiry and rollback with live holds in `docs/production/export-and-import.md`.
- [X] T043 [P] Rehearse [quickstart.md](quickstart.md) with local storage and approved MinIO; run its targeted regression suites, new compliance suites, OpenAPI example validation and `tools/lint`. On partner-sized data measure request latency, worker memory, staging bytes, lock waits, baseline duration, vacuum lag and cleanup under concurrent ordinary traffic.
- [X] T044 Document the staged rollout and acceptance report procedure in `docs/production/export-and-import.md`. Require security, migration and performance review before the three-realm Q1 2027 Cloud pilot, then opt-in Server 15.0. Measure distinct partners completing scheduled delivery, incomplete-export escalations and distinct accepted delivery jobs confirmed in-window during month one against SC-001–003. Rehearse disabling outbound work while keeping holds, keys and pending intervals recoverable.

## Dependencies and execution order

Setup → foundation → US1 → US2 → US3. US4 builds on sealed jobs, guarded fetches and mutation capture. US5's reader can start after the audit foundation and US1 authorization; its full reconstruction checkpoint follows US4. Complete all five checkpoints before final rollout verification. Use the numbered order within a phase except for the independent pairs below.

## Parallel execution examples

| Story | Tasks that can start together once prerequisites are ready |
|---|---|
| US1 | T007 authority API cases and T008 generic group protections |
| US2 | T011 hold lifecycle cases and T012 database concurrency cases |
| US3 | T020 job lifecycle cases and T021 clean-import reconciliation |
| US4 | T029 automation API cases and T030 transport/interval cases |
| US5 | T039 pagination cases and T040 historical reconstruction cases |

T001/T002 and T042/T043 also touch independent files. Keep schema migrations, shared route registration and feature-level changelog updates ordered.

## Implementation strategy

Use phases 1–3 for the delegation MVP. Demonstrate immediate revocation and unchanged ordinary permissions before granting access to evidence. Add preservation next and verify both deletion race orders before activating real holds. US3 is the first end-to-end discovery milestone: reconcile a clean import before enabling downloads. Add confirmed delivery and audit export incrementally, validating each story against its independent test. Keep rollout gated until the final rehearsal.

## Implementation verification

The local PostgreSQL rehearsal covered both commit orders for activation and archive purge, release and backfill, and activation and file cleanup. A separate connection committed an edit during snapshot staging. Tests verified that the archive contained the prior content and that changing a sealed file prevented publication.

The HTTPS transport rehearsal ran against a MinIO server built from upstream release RELEASE.2025-09-07T16-13-09Z, using a pinned loopback address, hostname verification and a private test CA. After a lost acknowledgement, the same job verified the remote object and confirmed its 23-message baseline. The next weekly interval began at the confirmed cutoff and delivered one changed message with two versions. Both remote archives imported independently into clean review realms. A separate integration test exercised a multipart upload and the same lost-acknowledgement recovery against that server.

A local synthetic run with 4,119 responsive messages, concurrent reads and an edit took 35.28 seconds for the baseline. The server logged 62 ms for admission. Peak process RSS was 266,652 KiB, peak observed staging was 4,833,040 bytes, the edit waited 23 ms for the realm fence, and the slowest sampled read took 50 ms. The maximum observed PostgreSQL snapshot age was 345 transaction IDs. Byte cleanup took 81 ms. These are single-run measurements from the development environment.

For partner sizing, the rehearsal assumed 100,000 synthetic source messages, five custodians, 20,000 in-scope messages and sixteen 1 MiB uploads, each shared by two messages. The sealed inventory matched all 20,000 expected messages and all 16 files. Admission took 32 ms in the application and 1.36 seconds through the cold test client. The baseline completed in 175.54 seconds. Peak process RSS was 343,580 KiB and peak observed private storage was 117,267,148 bytes. Starting a concurrent edit transaction and acquiring its capture fence took 268 ms. The slowest sampled ordinary read took 35 ms. Peak observed snapshot age was 20,871 transaction IDs. During staging, PostgreSQL vacuum reported one dead tuple still retained. The first vacuum after sealing reclaimed it and reported zero dead tuples awaiting removal. Terminal byte cleanup took 156 ms. These synthetic timings are a sizing assumption for review against each partner's actual volume.

The test run included the optional real MinIO transport test. Django system checks, migration drift checks, static typing and the help center build passed. The repository lint command encountered a missing upstream/main reference in its commit-message check. The checkout has no new commits and its upstream fetch is disabled. Repository lint with only gitlint excluded passed.

The help article uses the repository's .mdx extension. Periodic recovery is registered alongside the existing retention jobs in the app frontend cron manifest. The rollout remains disabled by default.
