---
description: "Implementation tasks for Workspace Vault"
---

# Tasks: Vault workspace export, backup and migration

Use [the specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [archive contract](contracts/archive.md) and [validation guide](quickstart.md). Paths are repository-relative. New Python and TypeScript files require the repository copyright header. In each story, write the specified tests first and confirm they expose the missing behavior. Tasks marked `[P]` can run together within the indicated group.

## Phase 1 — Setup

Prepare dependencies and reproducible fixtures.

- [X] T001 [P] Select a maintained streaming AEAD implementation compatible with Python 3.12 and the managed key adapters, pin required packages in `apps/api/pyproject.toml` and regenerate `apps/api/uv.lock` with the required uv version.

- [X] T002 [P] Build reusable synthetic source/target workspaces, live and deleted graphs, immutable attachment bytes, controlled transport, clocks, Grants, identity and key-service doubles in `apps/api/plane/tests/fixtures/vault.py`. Preserve expected inventories independently of the exporter.

## Phase 2 — Foundation

Complete these shared admission, persistence and transport primitives before story implementation.

- [X] T003 [P] Implement server-owned FEATURE_VAULT and the six cumulative stages in `apps/api/plane/app/permissions/vault.py`. Expose effective capabilities and current membership, settings-grant and instance creation checks. Fail closed for missing stage dependencies.

- [X] T004 [P] Implement scoped UUID/UTC job persistence and database constraints in `apps/api/plane/db/models/vault.py`, registered in `apps/api/plane/db/models/__init__.py`. Apply [data-model.md](data-model.md) definitions for `Vault job.ID`, `Vault job.operation`, `Vault job.submitting principal or scheduler`, `Vault job.owning workspace for exports`, `Vault job.target for migration`, `Vault job.requested clone name/slug and reserved workspace UUID`, `Vault job.status`, `Vault job.stage`, `Vault job.progress`, `Vault job.lease generation and deadline`, `Vault job.safe error code and record locator`, `Vault job.submission/start/finish times`.

- [X] T005 [P] Implement the shared guarded HTTPS transport in `apps/api/plane/utils/vault/transport.py` using `apps/api/plane/utils/url_security.py`. Enforce the archive contract on each actual connection, including TLS hostname, pinned addresses, retries, provider auth origins, redirects and the operator-scoped private storage exception. Cover the policy with controlled transport doubles in `apps/api/plane/tests/unit/test_vault_transport.py`.

- [X] T006 Add atomic job admission, after-commit enqueue, generation-fenced claims and transitions, stale lease recovery and queued-job reconciliation in `apps/api/plane/bgtasks/vault_jobs.py`. Register periodic reconciliation in `apps/api/plane/celery.py`. Recheck capability and authority on work and publication.

- [X] T007 Generate the foundation migration in `apps/api/plane/db/migrations/` using `uv run python manage.py makemigrations db -n vault_jobs` and retain generated `apps/api/migrations_lockfile.txt`. Repeat this workflow after each later schema task before running its database tests.

## Phase 3 — US1 Export a workspace (P1, MVP)

An admin submits once and a current member can resume the completed download after navigation. Independently compare the archive with expected live rows and bytes, race two submissions, interrupt a worker, and check two-device link reuse, expiry, outsider denial and audit counts.

- [X] T008 [P] [US1] Cover exports, history, detail, download, status codes, range reads, retention and signed webhook payloads against contracts/api.md in `apps/api/plane/tests/contract/test_vault_export.py`, including guest, outsider and revoked member.

- [X] T009 [P] [US1] Test registry completeness, ordered bundle bytes, dual unwrap, deleted parents/children, missing assets and empty inventory against contracts/archive.md in `apps/api/plane/tests/unit/test_vault_archive.py`.

- [X] T010 [P] [US1] Exercise simultaneous submits, failed chunks, lease takeover, concurrent link issuance, outbox retry and independent inventory/byte comparison in `apps/api/plane/tests/smoke/test_vault_export.py`.

- [X] T011 [US1] Add archive and envelope persistence in `apps/api/plane/db/models/vault.py` and generate its migration. Apply [data-model.md](data-model.md) definitions for `Hosted archive.Unique export job`, `Hosted archive.owner`, `Hosted archive.random key under owner prefix`, `Hosted archive.byte size`, `Hosted archive.manifest version`, `Hosted archive.source instance and workspace`, `Hosted archive.completion and expiry times`, `Hosted archive.deletion status`, `Hosted archive.confidential cached bearer URL and expiry`.

- [X] T012 [US1] Integrate trusted managed wrapping/signing services in `apps/api/plane/utils/vault/keys.py` and bind the archive-specific data key and both wraps per contracts/archive.md. Apply [data-model.md](data-model.md) definitions for `Key envelope.Archive identity`, `Key envelope.workspace key reference/version and wrapped data key`, `Key envelope.recovery key reference/version and second wrapping of the same data key`, `Key envelope.archive authentication metadata`.

- [X] T013 [US1] Classify workspace entities, through rows, typed asset and rich-text references, portable identities, roles and grants in `apps/api/plane/utils/vault/registry.py`. Exclude control-plane and secret fields and implement the live row, parent and endpoint predicates.

- [X] T014 [US1] Stream bounded batches from one repeatable-read snapshot and verify immutable asset versions in `apps/api/plane/utils/vault/writer.py`. Emit canonical NDJSON, per-part and aggregate digests, ordered manifest and assets as compressed ZIP64 inside the authenticated signed envelope.

- [X] T015 [US1] Add append-only audit, unique job completion outbox and per-subscription dispatch persistence in `apps/api/plane/db/models/vault.py` and generate the migration. Apply [data-model.md](data-model.md) definitions for `Audit entry.event ID`, `Audit entry.workspace`, `Audit entry.job/archive ID`, `Audit entry.actor ID or service identity`, `Audit entry.kind`, `Audit entry.timestamp`, `Audit entry.normalized path`, `Audit entry.query with secret values masked`, `Audit entry.safe outcome`.

- [X] T016 [US1] Implement fenced private upload and atomic job/archive/event publication, 30-day default retention, source storage accounting, orphan/multipart cleanup and recurring expiry deletion in `apps/api/plane/bgtasks/vault_export.py` and `apps/api/plane/celery.py`. Keep cleanup active when Vault is disabled.

- [X] T017 [US1] Register the opt-in export.completed subscription in `apps/api/plane/db/models/webhook.py` and implement signed, allowlisted, owning-workspace dispatch with stable event IDs, guarded transport and sanitized retries in `apps/api/plane/bgtasks/vault_webhook.py`. Generate any schema migration.

- [X] T018 [US1] Wire scoped export admission, cursor history, detail and download from contracts/api.md in `apps/api/plane/app/views/vault.py` and `apps/api/plane/app/urls/vault.py` into the app URLconf. Lock issuance, cache the encrypted GET link, cap at retention, mask audit queries and suppress secret capture in response, proxy and telemetry logging.

- [X] T019 [US1] Add typed API access and workspace-scoped polling state in `packages/types/src/vault.ts`, `packages/services/src/vault.service.ts` and `apps/web/store/vault.store.ts`. Export and register them through existing package and root store entry points.

- [X] T020 [US1] Add one-action export to `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx` and a discoverable guest-accessible history route at `apps/web/app/(all)/[workspaceSlug]/vault/page.tsx`. Render capabilities, persisted progress and authorized download after reload. Wire route manifests and localized copy.

## Phase 4 — US2 Keep nightly backups (P2)

An admin manages recurring backups and retries delivery. Independently trigger a UTC occurrence twice alongside a manual export, interrupt delivery, retry, then advance past retention. Verify one scheduled job, preserved history and customer copy, including hosted-only operation.

- [X] T021 [P] [US2] Test schedule/destination CRUD, revision scope, write-only secrets and retry responses in `apps/api/plane/tests/contract/test_vault_schedule.py`.

- [X] T022 [P] [US2] Test cron and snapshot rules in `apps/api/plane/tests/unit/test_vault_schedule.py` and run the nightly acceptance journey for all four providers, absent destination, disabled schedule and receiver outage in `apps/api/plane/tests/smoke/test_vault_backup.py`.

- [X] T023 [US2] Add recurring configuration to `apps/api/plane/db/models/vault.py`. Apply [data-model.md](data-model.md) definitions for `Schedule.Workspace`, `Schedule.enabled flag`, `Schedule.validated cron expression`, `Schedule.UTC next due time`, `Schedule.positive retention days (default 30)`, `Schedule.optional destination revision`.

- [X] T024 [US2] Persist immutable scoped configurations in `apps/api/plane/db/models/vault.py`. Apply [data-model.md](data-model.md) definitions for `Destination revision.Owning workspace`, `Destination revision.provider`, `Destination revision.canonical endpoint`, `Destination revision.bucket/prefix or receiving path`, `Destination revision.sealed credential reference`, `Destination revision.credential version`.

- [X] T025 [US2] Add occurrence snapshots and uniqueness to `apps/api/plane/db/models/vault.py`. Apply [data-model.md](data-model.md) definitions for `Occurrence.Schedule`, `Occurrence.UTC due instant`, `Occurrence.unique job`, `Occurrence.retention snapshot and optional destination revision`.

- [X] T026 [US2] Add separate delivery persistence in `apps/api/plane/db/models/vault.py` and generate the backup migration. Apply [data-model.md](data-model.md) definitions for `Delivery.Occurrence`, `Delivery.destination revision`, `Delivery.stable delivery ID and remote object name`, `Delivery.attempts`, `Delivery.last attempt time`, `Delivery.state`, `Delivery.safe error code`.

- [X] T027 [US2] Register a UTC beat dispatcher in `apps/api/plane/celery.py` and implement locked catch-up, occurrence creation and next-due advance in `apps/api/plane/bgtasks/vault_schedule.py`. Invoke the shared export worker with snapshotted retention and queue delivery only after publication.

- [X] T028 [US2] Implement authenticated S3, S3-compatible, GCS and HTTPS delivery in `apps/api/plane/bgtasks/vault_delivery.py`. Use guarded transport, scoped credentials, stable remote keys/receiver idempotency, acknowledged success and independently retryable delivery state.

- [X] T029 [US2] Register schedule, destination and retry routes in `apps/api/plane/app/urls/vault.py` and implement admin validation, sanitized responses, prospective changes, reauthorization on rebinding and expired retry handling in `apps/api/plane/app/views/vault_schedule.py`.

- [X] T030 [US2] Integrate schedule and destination editing, disable, next run, expiry, separate delivery status and retry into settings via `apps/web/components/exporter/vault-schedules.tsx`. Extend `packages/services/src/vault.service.ts` and the typed store, and localize the controls.

## Phase 5 — US3 Clone a template workspace (P3)

Create independently editable workspaces from a supplied bundle. Clone twice and compare all mapped references and asset bytes. Verify creator administration and race a conflicting target name without changing the existing workspace.

- [X] T031 [P] [US3] Test the clone submission/status contract, stable Idempotency-Key conflicts, creator scope, unavailable names and revoked creation rights in `apps/api/plane/tests/contract/test_vault_clone.py`.

- [X] T032 [P] [US3] Validate golden archives for every supported version, bounded reader failures, helper typing, cycles, operation limits and deterministic retries in `apps/api/plane/tests/unit/test_vault_reader.py`.

- [X] T033 [P] [US3] Exercise two clones, collision races, role/invitation behavior, injected failures and cleanup against expected logical records and hashes in `apps/api/plane/tests/smoke/test_vault_clone.py`.

- [X] T034 [US3] Persist attempt/idempotency scope, atomic clone reservations integrated with normal creation, staging and unique mappings in `apps/api/plane/db/models/vault.py`. Generate migration. Follow [data-model.md](data-model.md) for `Restore attempt.submitting principal`, `Restore attempt.target identity`, `Restore attempt.mode`, `Restore attempt.private source object or confidential fetch location`, `Restore attempt.input digest`, `Restore attempt.schema version`, `Restore attempt.lease`, `Restore attempt.frozen transform time`, `Restore attempt.commit marker`, `Staged record.(attempt, entity type, source ID)`, `Staged record.typed references`, `Staged record.transformed values`, `Staged record.validated destination ID`, `Staged record.conflict location`, `Staged asset.(attempt, declared asset ID)`, `Staged asset.original record association`, `Staged asset.length`, `Staged asset.digest` and `Staged asset.private, server-allocated target key`.

- [X] T035 [US3] Implement quarantined, resource-bounded intake in `apps/api/plane/utils/vault/reader.py`. Verify source signature, envelope binding, final stream marker, manifest, versions, names, inventory, part counts and asset/aggregate digests before interpretation. Return sanitized record or entry locators.

- [X] T036 [US3] Compile and evaluate the six ordered directive types and built-in/composed helpers in `apps/api/plane/utils/vault/transforms.py`. Validate the typed field graph and arguments, stable ordering and expanded operation budget. Persist generated values and use the attempt clock.

- [X] T037 [US3] Stage fresh clone IDs, remap all registry references including embedded links, and verify declared attachments at server-chosen target keys in `apps/api/plane/utils/vault/staging.py`. Preflight uniqueness, required links and ownership before activation.

- [X] T038 [US3] Implement verified email and trusted issuer/subject matching, ambiguity detection, target-scoped role recreation, operator assignability checks and compatible pending invitations in `apps/api/plane/utils/vault/identities.py`. Integrate atomic identity-checked grant activation with existing invitation acceptance. Follow [data-model.md](data-model.md) for `Staged identity.source principal`, `Staged identity.trusted issuer/subject or verified email` and `Invitation.(workspace, email)`.

- [X] T039 [US3] Implement locked publication in `apps/api/plane/bgtasks/vault_restore.py`. Recheck creation rights, target reservation, identities and grants, coordinate workspace defaults, install rows/assets, creator admin and deduplicated notification intents in one transaction. Honor commit markers, release failed reservations and reclaim only unreferenced staging outside live attempts.

- [X] T040 [US3] Implement multipart clone admission and creator-scoped status in `apps/api/plane/app/views/vault_clone.py` and register both global routes in `apps/api/plane/app/urls/vault.py`. Check authority before intake, bind retries to payload, and expose safe preflight outcomes.

- [X] T041 [US3] Add localized bundle clone, status and target navigation to `apps/web/components/workspace/create-workspace-form.tsx` using typed clone methods in `packages/services/src/vault.service.ts`. Keep the submission key stable across transport retries.

## Phase 6 — US4 Migrate across instances (P3)

Restore an older trusted archive into an existing target by upload or HTTPS. Test each intake independently on clean targets with different user directories. Compare IDs, transforms, roles, invitation acceptance and bytes. Reject source-only authority before intake and revoke target rights before commit to verify rollback.

- [X] T042 [P] [US4] Cover restore submission/status, exactly-one-source validation, retry timing, source-only denial before network access and sanitized recovery result in `apps/api/plane/tests/contract/test_vault_migration.py`.

- [X] T043 [P] [US4] Exercise rolling fetch limits and trusted key-service scopes in `apps/api/plane/tests/unit/test_vault_migration.py`; compare upload and URL restores across two synthetic instances, including revocation, ambiguous identities, unassignable grants, corrupt archives and preserved-ID collisions, in `apps/api/plane/tests/smoke/test_vault_migration.py`.

- [X] T044 [US4] Add admission persistence and generate the migration in `apps/api/plane/db/models/vault.py` following [data-model.md](data-model.md) for `URL intake.fetch start timestamps` and `URL intake.fenced active-fetch lease per target`. Implement locked rolling-window admission, retry timing and crash-safe lease release in `apps/api/plane/bgtasks/vault_fetch.py`. Bound bytes, elapsed time and validated read redirects through the guarded transport.

- [X] T045 [US4] Implement privileged audited archive recovery and trusted service-to-service rewrap in `apps/api/plane/utils/vault/recovery.py`. Require authenticated operator, target service, source trust, workspace/archive scope and reason before key release, and expose only a reference and outcome. Apply [data-model.md](data-model.md) definitions for `Audit entry.operator` and `Audit entry.reason`.

- [X] T046 [US4] Add existing-target mapping to `apps/api/plane/utils/vault/staging.py` and migration publication to `apps/api/plane/bgtasks/vault_restore.py`. Preserve entity IDs, reject collisions including tombstones, reuse shared identity/asset preflight and revalidate settings grant, identities and uniqueness under publication locks. Preserve unrelated target state.

- [X] T047 [US4] Register restores in `apps/api/plane/app/urls/vault.py` and implement authorized upload/URL intake in `apps/api/plane/app/views/vault_migration.py`. Check the target grant before parsing bytes or scheduling a fetch, enforce stage and idempotency scope, and restrict diagnostics to authorized operators.

- [X] T048 [US4] Integrate localized upload/HTTPS migration, actionable preflight outcomes, Retry-After and reloadable status into target settings via `apps/web/components/exporter/vault-migration.tsx` and typed methods in `packages/services/src/vault.service.ts`.

## Phase 7 — Polish and cross-cutting validation

Release evidence covers the four journeys and the cumulative capability stages.

- [X] T049 [P] Add safe queue, rows, bytes, phase, stale lease and cleanup/delivery lag instrumentation plus the 90-day eligible-workspace adoption measure in `apps/api/plane/utils/vault/metrics.py` and wire into worker transitions. Verify the denominator and 60% target using synthetic enterprise eligibility.

- [X] T050 [P] Add the 100,000-issue workload in `apps/api/plane/tests/smoke/test_vault_capacity.py`. Verify inventory and time accepted request through first authorized redirect against 1,200 seconds, recording configuration, cardinalities, bytes and concurrency per quickstart.

- [X] T051 [P] Exercise all six release gates, queued work, missing integrations and flag-off cleanup in `apps/api/plane/tests/contract/test_vault_rollout.py`. Verify direct web navigation, guest access, role revocation, refresh and two-device behavior against the API contract for each applicable stage.

- [X] T052 Run all four journeys, fidelity/failure comparisons, capacity workload, locale synchronization and web checks per `specs/001-workspace-vault/quickstart.md`. Verify generated migrations and lockfile, private logging and stage evidence before rollout to enterprise design partners, self-managed 1.11 and Cloud GA in order.

## Dependencies and parallel execution

Setup → foundation → US1 → {US2, US3} → US4 → final verification. US2 reuses the published archive and expiry worker. US3 reuses the registry, keys and archive format. US4 reuses US3's intake, preflight and transactional publication. US2 delivery is independent of restore logic. Serialize edits to shared models, generated migrations, route registration and client exports. Capability release follows plan.md even when development overlaps.

| Story | Parallel example after prerequisites |
| --- | --- |
| US1 | T008, T009 and T010 cover separate API, format and worker behaviors. |
| US2 | T021 and T022 cover the API and scheduled-run lifecycle independently. |
| US3 | T031, T032 and T033 cover admission, reader semantics and clone fidelity independently. |
| US4 | T042 and T043 cover target-facing contracts and cross-instance behavior independently. |

## Implementation strategy

Deliver phases 1–3 as the MVP. Validate encrypted export first, then enable member download and audit. Add nightly delivery and validate customer copies and hosted expiry. Exercise the validated reader and transforms with fixtures before enabling clone and uploaded migration. Enable URL intake and cross-instance recovery last. Use the independent test in each story as its acceptance checkpoint. For web changes use the translation workflow for English source and all locale keys, and keep the existing issue exporter available.
