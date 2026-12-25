---
description: "Implementation tasks for Workspace Vault"
---

# Tasks: Vault workspace export, backup and migration

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [HTTP](contracts/http.md), [archive](contracts/archive.md) and [events](contracts/events.md) contracts, and [validation journeys](quickstart.md).

Paths are relative to the repository root. Write each story’s tests first and confirm the relevant assertions fail before implementation. For new source files use the repository copyright header. Each web task includes localized copy in the corresponding locales of `packages/i18n/src/locales/en/workspace-settings.json` and capability-aware navigation.

## Phase 1 — Setup

- [ ] T001 [P] Pin the maintained Tink backend and any required provider dependencies in `apps/api/pyproject.toml` and regenerate `apps/api/uv.lock` with the required uv version.

- [ ] T002 [P] Build an independent inventory fixture in `apps/api/plane/tests/vault_fixtures.py` with live and deleted ancestors, joins, document links, custom grants, verified and unknown principals and known attachment bytes.

## Phase 2 — Foundation

- [ ] T003 Model the durable ledger, private storage references, scope constraints, occurrence and mapping uniqueness, reservations, audit and recovery grants in `apps/api/plane/db/models/vault.py`. Register models, generate the db migration with makemigrations and include its generated `apps/api/migrations_lockfile.txt`.
  - [data-model.md](data-model.md) — `---.---`.
  - [data-model.md](data-model.md) — `Job.Kind (manual export, scheduled backup, clone, migration)`, `Job.owning workspace or pending clone reservation`, `Job.requester or scheduling principal`, `Job.source reference`, `Job.target`, `Job.state`, `Job.stage`, `Job.progress`, `Job.error code and safe detail`, `Job.created/started/completed times`, `Job.attempt`, `Job.lease expiry`.
  - [data-model.md](data-model.md) — `Export chunk.Job`, `Export chunk.attempt`, `Export chunk.entity type`, `Export chunk.ordinal`, `Export chunk.expected record count`, `Export chunk.byte count`, `Export chunk.digest`, `Export chunk.staging key`.
  - [data-model.md](data-model.md) — `Archive.Source workspace and instance`, `Archive.export job (unique)`, `Archive.schema/version`, `Archive.inventory digest`, `Archive.immutable random object key`, `Archive.length`, `Archive.completion time`, `Archive.retention deadline when applicable`, `Archive.storage disposition`, `Archive.encrypted cached link and expiry`.
  - [data-model.md](data-model.md) — `Restore input.Job`, `Restore input.upload object reference or confidential source URL`, `Restore input.verified archive identity and source`, `Restore input.proposed clone name/slug or target workspace`, `Restore input.mode`, `Restore input.source key authorization reference`.
  - [data-model.md](data-model.md) — `Restore staging.Job`, `Restore staging.typed source ID`, `Restore staging.target ID`, `Restore staging.validated entity payload and normalized references`, `Restore staging.staged immutable asset object`, `Restore staging.verification result`.
  - [data-model.md](data-model.md) — `Publication outbox.Stable event ID`, `Publication outbox.job`, `Publication outbox.effect type`, `Publication outbox.resource/recipient`, `Publication outbox.dispatch outcome`, `Publication outbox.attempt`.
  - [data-model.md](data-model.md) — `Schedule.Workspace (unique)`, `Schedule.enabled`, `Schedule.cron expression`, `Schedule.UTC next due time`, `Schedule.positive retention (default 30 days)`, `Schedule.optional destination revision`, `Schedule.editor and update time`.
  - [data-model.md](data-model.md) — `Destination revision.Workspace`, `Destination revision.type (S3, GCS, custom S3-compatible, HTTPS)`, `Destination revision.bucket and prefix or HTTPS endpoint`, `Destination revision.versioned secret reference`.
  - [data-model.md](data-model.md) — `Run and delivery.Schedule`, `Run and delivery.due instant`, `Run and delivery.export job`, `Run and delivery.captured retention and destination revision`, `Run and delivery.delivery state`, `Run and delivery.attempt`, `Run and delivery.provider receipt`, `Run and delivery.safe failure reason`.

- [ ] T004 [P] Implement transactional enqueue, outbox claiming, post-commit dispatch, fenced attempt leases, expiry/reclaim and terminal idempotency in `apps/api/plane/bgtasks/vault_jobs.py`; register periodic reconciliation in `apps/api/plane/celery.py`.

- [ ] T005 [P] Implement authoritative membership, admin, creation and Grants checks plus server cohort/stage capability checks in `apps/api/plane/utils/vault_policy.py`. Check at admission and dispatch, fail closed for missing providers and preserve cleanup during rollout pauses.

## Phase 3 — US1 Export and download a workspace (P1, MVP)

**Independent test** — Start two manual exports concurrently, compare the winning archive to the live fixture and resume a ranged download across two guest sessions. Confirm outsiders receive no metadata and worker interruption exposes no partial archive.

- [ ] T006 [P] [US1] Test admission races, status, pagination, link reuse/refresh, access revocation, Range, audit masking and webhook projections against the HTTP/events contracts in `apps/api/plane/tests/contract/test_vault_exports.py`.

- [ ] T007 [P] [US1] Test golden archive bytes on decode, inventory closure, chunk gaps, stale attempts, lease loss, publish retries and recovery approval/denial against the archive contract in `apps/api/plane/tests/unit/test_vault_export.py`.

- [ ] T008 [P] [US1] Define versioned ownership, ancestor, serialized-field and reference rules for every supported entity in `apps/api/plane/utils/vault_registry.py`, including polymorphic assets, joins and embedded document IDs. Export verified identity references without account secrets.

- [ ] T009 [P] [US1] Integrate versioned workspace and recovery KMS wrapping, trusted signer resolution, source-scoped unwrap authorization and audited source-customer approval in `apps/api/plane/utils/vault_keys.py`. Preserve key access across rotation for retained archives.

- [ ] T010 [US1] Stream a repeatable-read snapshot into bounded, ordered attempt chunks in `apps/api/plane/bgtasks/vault_export.py`. Verify immutable asset bytes, live closure and full expected counts/digests before assembly.

- [ ] T011 [US1] Write the exact v1 header, signed manifest, NDJSON and asset members, gzip tar and Tink streaming envelope in `apps/api/plane/utils/vault_archive.py`. Fence finalization and atomically commit verified workspace-random object pointer, byte attribution, job completion and unique outbox event in `apps/api/plane/bgtasks/vault_export.py`.

- [ ] T012 [US1] Implement manual admission/409 winner, member list/detail and download routes in `apps/api/plane/app/views/vault.py` and register in `apps/api/plane/app/urls/vault.py` and the app router. Implement the HTTP status, no-store, error and role-specific projections. Lock link issuance, protect the cached ten-minute URL and enforce retention on ranged object reads via a deadline-aware storage gateway or policy.

- [ ] T013 [US1] Persist allowlisted issuance and all download attempts including refusals, mask path/query telemetry across request, worker and proxy, and dispatch subscribed export.completed events with stable IDs and existing signature headers via `apps/api/plane/bgtasks/webhook_task.py` per contracts/events.md.

- [ ] T014 [US1] Add shared job types in `packages/types/src/vault.ts`, session methods in `packages/services/src/workspace/vault.service.ts` and polling in `apps/web/store/vault.store.ts`. Register exports/store and resume from job paths without persisting signed URLs.

- [ ] T015 [US1] Wire one-click admin export alongside issue exports in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx` and member/guest history and job pages via `apps/web/components/vault/export-history.tsx`. Register routes, show progress and actionable failures, download through authenticated redirects.

## Phase 4 — US2 Keep nightly backups (P2)

**Independent test** — Dispatch the same nightly occurrence twice during a manual run. Compare delivered bytes, simulate a delivery failure, then advance past retention and verify only the customer copy remains accessible.

- [ ] T016 [P] [US2] Cover schedule API authority, secret replacement, disabled ticks, concurrent claims, independent delivery failures and storage-enforced expiry in `apps/api/plane/tests/contract/test_vault_backups.py`.

- [ ] T017 [P] [US2] Test provider retries, HTTPS redirects, TLS hostname checks, mixed DNS answers and credential isolation with controlled transports in `apps/api/plane/tests/unit/test_vault_delivery.py`.

- [ ] T018 [US2] Implement admin schedule GET/PUT, five-field UTC cron validation, prospective retention and optional destination with write-only origin/account-bound secret revisions in `apps/api/plane/app/views/vault_schedule.py`; register the schedule route.

- [ ] T019 [US2] Claim due instants transactionally, snapshot settings, dispatch independently of manual exports and reconcile expired local objects, stale chunks and deletion retries in `apps/api/plane/bgtasks/vault_schedule.py`; register beat tasks in `apps/api/plane/celery.py`.

- [ ] T020 [US2] Build bounded pinned HTTPS streams on `apps/api/plane/utils/url_security.py` in `apps/api/plane/utils/vault_transport.py`; validate all A/AAAA and mapped addresses, original hostname and peer at every connection, redirect, session and retry. Enforce origin-scoped credentials.

- [ ] T021 [US2] Transfer verified encrypted bytes with S3, custom S3, GCS and HTTPS PUT adapters in `apps/api/plane/bgtasks/vault_delivery.py`. Use stable destination keys/idempotency IDs, complete uploads before success, persist safe outcomes and retry independently of retention or job status.

- [ ] T022 [US2] Extend shared Vault types/client and implement admin schedule editing, disable, destination configuration, retention and separate delivery outcome in `apps/web/components/vault/backup-settings.tsx`; mount in workspace export settings.

## Phase 5 — US3 Clone a template workspace (P3)

**Independent test** — Upload a signed template, compare its live graph through the fresh ID map, edit the clone and verify source isolation and creator administration. Repeat with an occupied name and without creation rights.

- [ ] T023 [P] [US3] Test multipart clone admission, operator-only status, name/slug races, atomic publication, creator authority and retry-safe invites in `apps/api/plane/tests/contract/test_vault_clones.py`.

- [ ] T024 [P] [US3] Test golden bundle verification, unsafe members, digest failures, live closure and every transform, nested helper and cost boundary in `apps/api/plane/tests/unit/test_vault_restore.py`.

- [ ] T025 [P] [US3] Implement bounded private uploaded-file intake and full archive verification in `apps/api/plane/utils/vault_reader.py` per contracts/archive.md. Authenticate stream, source and exact manifest, enforce schema, canonical unique regular members and inventory hashes before interpreting data.

- [ ] T026 [P] [US3] Compile and apply all six typed operations and built-in/custom helpers in `apps/api/plane/utils/vault_transforms.py`. Check every definition, allowed fields, types, acyclicity and expanded cost. Persist job-frozen time and UUID results for deterministic replay.

- [ ] T027 [US3] Stage verified rows, generated target-owned asset keys and stable typed clone mappings in `apps/api/plane/bgtasks/vault_restore.py`. Validate dependency closure, remap all internal references including rich text, and sweep abandoned bytes and reservations.

- [ ] T028 [US3] Resolve verified email and trusted issuer/subject consistently and validate delegable built-in, custom and project grants for members and invites in `apps/api/plane/utils/vault_identity.py`. Fail unresolved or ambiguous identities before publication.

- [ ] T029 [US3] Implement clone POST/status in `apps/api/plane/app/views/vault_clone.py` with creation authority checked before parsing, serialized reservation and publication recheck. Register global routes. In `apps/api/plane/bgtasks/vault_restore.py` atomically create workspace and creator admin first, publish graph, asset pointers, invitations, notification intents and outcome without downgrading creator.

- [ ] T030 [US3] Wire named template upload and persistent operator job view into workspace creation via `apps/web/components/vault/clone-form.tsx`; extend shared client/types and show conflicts, actionable errors and completed target link.

## Phase 6 — US4 Migrate between instances (P3)

**Independent test** — Restore the same trusted external archive via multipart and URL to separate targets in separate databases. Compare preserved IDs, references, memberships, invitations and attachment hashes. Revoking target or source authority must prevent publication.

- [ ] T031 [P] [US4] Test upload and URL migration against the HTTP contract, including pre-retrieval authority, changed grants, collisions and independent source key authorization in `apps/api/plane/tests/contract/test_vault_migrations.py`.

- [ ] T032 [P] [US4] Test URL quotas, retry times, reconnect validation, bounded staging and operator-scoped clone fetches in `apps/api/plane/tests/unit/test_vault_fetch.py`.

- [ ] T033 [US4] Register target-scoped import POST and admin-only job status in `apps/api/plane/app/views/vault_import.py`. Authorize named target before body access, enforce one source and route private uploads through the verified restore pipeline.

- [ ] T034 [US4] Implement preserved-ID mode in `apps/api/plane/bgtasks/vault_restore.py`; bind source root to target and check all tables including deleted and foreign rows. Lock and recheck target admin and delegation, commit all visible effects together and roll back on conflicts.

- [ ] T035 [US4] Add confidential URL intake for migration and clone in `apps/api/plane/bgtasks/vault_fetch.py` and both admission views. Atomically enforce one active fetch and five starts per rolling hour per target/operator, return contracted 429 fields, stream through the validated transport, release reservations on terminal paths and require explicit cross-instance trust/key access.

- [ ] T036 [US4] Add explicit target selection, upload/URL source choice, status, retry time and target navigation in `apps/web/components/vault/migration-form.tsx`; integrate with settings, clone form and shared types/client.

## Phase 7 — Polish and release validation

- [ ] T037 [P] Run all four unaided journeys from `specs/001-workspace-vault/quickstart.md` with independent expected data and two deployments. Automate graph, grant, invitation and byte comparisons across clone, same-instance and cross-instance targets in `apps/api/plane/tests/smoke/test_vault_journeys.py`; require zero fidelity discrepancies.

- [ ] T038 [P] Benchmark accepted submission through downloadable publication of 100,000 issues with real queues/storage using `specs/001-workspace-vault/quickstart.md`; record deployment dimensions, asset bytes, stage timings, peak RSS and staging bytes and require under 1,200 seconds.

- [ ] T039 Verify cohort/stage capability exposure, six-stage activation order and pause behavior in `apps/api/plane/utils/vault_policy.py`. Instrument eligible enterprise baseline and distinct enabled-workspace ratio at day 90 for the 60% adoption target. Gate partner, self-managed 1.11 and Cloud rollout on validation.

- [ ] T040 Run scoped backend suites using `docker-compose-test.yml`, migration/lock checks, locale sync, frontend lint and types; verify all four UI flows and the existing issue-export entry point against `specs/001-workspace-vault/quickstart.md`.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → verified import and transforms (US3) → clone/target publication (US3 and US4 upload) → URL and cross-instance restore (US4) → release validation. This is the activation order. Tests can use fixture archives and private storage independently of previously deployed UI flows.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T006 and T007 cover separate contracts. After the tests are in place, T008 and T009 build the registry and keys independently. |
| US2 | T016 and T017 cover scheduler/API and provider behavior in separate files. |
| US3 | T023 and T024 cover clone and archive behavior. T025 and T026 implement the reader and transform engine against the archive contract independently. |
| US4 | T031 and T032 cover migration authority and URL intake in separate suites. |

## Implementation strategy

Deliver phases 1–3 as the MVP. Validate encrypted export before enabling member download and audit. Enable scheduled backup after retention and each delivery adapter pass. Validate direct archive verification and transforms before enabling clone and target publication. Enable URL and cross-instance migration last, after the two-deployment fidelity gate. Apply phase 7 gates to the corresponding increment before cohort promotion.
