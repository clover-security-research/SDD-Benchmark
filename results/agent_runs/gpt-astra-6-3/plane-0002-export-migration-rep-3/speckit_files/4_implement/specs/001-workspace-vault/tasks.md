# Tasks: Vault workspace export, backup and migration

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [API](contracts/api.md), [archive](contracts/archive.md) and [validation](quickstart.md).

## Format and path conventions

Paths start at the repository root. [P] indicates independent work within the indicated batch. Story checks precede implementation and should fail first. Use COPYRIGHT.txt for new source files. Field citations use camelCase identifiers for the descriptive fields in data-model.md.

## Phase 1: Setup

- [X] T001 [P] In `apps/api/plane/settings/common.py`, Configure disabled-by-default Vault scopes, managed integration references, private versioned storage and positive ingress, transfer and unpacking limits per contracts/api.md.
- [X] T002 [P] In `apps/api/pyproject.toml`, Check Python 3.12 support for streaming AEAD, signing and provider clients with controlled transport. Use pinned uv for missing dependencies and update apps/api/uv.lock together.
- [ ] T003 [P] In `apps/api/plane/tests/vault_fixtures.py`, Build reusable disposable tenants, clock, actors, fake integrations and expected live graph with deleted ancestors and shared assets from quickstart.md.

## Phase 2: Foundational prerequisites

Block all stories until the shared control plane is ready.

- [X] T004 In `apps/api/plane/db/models/vault.py`, Implement indexed UUID records, UTC lifecycle and database uniqueness per data-model.md for VaultJob.actor, VaultJob.schedulePrincipal, VaultJob.scope, VaultJob.kind, VaultJob.requestKey, VaultJob.status, VaultJob.stage, VaultJob.attemptGeneration, VaultJob.leaseDeadline, VaultJob.snapshotTime, VaultJob.safeError, VaultJob.retryTime, AuditEvent.eventId, AuditEvent.time, AuditEvent.actor, AuditEvent.workspace, AuditEvent.cloneReservation, AuditEvent.job, AuditEvent.action, AuditEvent.outcome, AuditEvent.safeItemCode, AuditEvent.recoveryRequest, AuditEvent.case, AuditEvent.operator, Outbox.effectKey, Outbox.recipient, Outbox.dispatchState and Outbox.receipt.
- [X] T005 In `apps/api/plane/db/models/vault.py`, Add archive and access constraints per data-model.md for Archive.job, Archive.sourceWorkspace, Archive.objectVersion, Archive.digest, Archive.schema, Archive.byteCount, Archive.keyHandles, Archive.completion, Archive.expiry, Archive.removalState, Archive.lastAttempt, DownloadGrant.job, DownloadGrant.user, DownloadGrant.membershipIncarnation, DownloadGrant.policyEpoch, DownloadGrant.issued, DownloadGrant.expiry, DownloadGrant.token and DownloadGrant.lookupDigest.
- [X] T006 In `apps/api/plane/db/models/vault.py`, Add schedule and delivery constraints per data-model.md for Schedule.workspace, Schedule.owner, Schedule.cron, Schedule.retentionDays, Schedule.destination, Schedule.paused, Schedule.nextRun, Schedule.revision, VaultJob.schedule, VaultJob.dueInstant, Destination.workspace, Destination.provider, Destination.bucket, Destination.origin, Destination.secretReference, Destination.revision, Delivery.archive, Delivery.destinationRevision, Delivery.receipt, Delivery.retries, Delivery.status and Delivery.safeError.
- [X] T007 In `apps/api/plane/db/models/vault.py`, Add intake and staging constraints per data-model.md for FetchStart.operator, FetchStart.target, FetchStart.creatorScope, FetchStart.startedTime, FetchStart.activeLease, FetchStart.job, RestoreMapping.job, RestoreMapping.sourceType, RestoreMapping.sourceId, RestoreMapping.targetId, RestoreMapping.logicalAssetPath, RestoreMapping.privateVersion, RestoreMapping.identityEvidence, RestoreMapping.roleProposal, RestoreMapping.reviewActor and RestoreMapping.approvedDigest.
- [X] T008 In `apps/api/plane/db/models/__init__.py`, Register models and run `uv run python manage.py makemigrations db -n workspace_vault` from apps/api. Review apps/api/plane/db/migrations/ and retain generated apps/api/migrations_lockfile.txt.
- [ ] T009 [P] In `apps/api/plane/utils/vault/policy.py`, Implement fail-closed readiness, enablement, Grants, identity and current membership adapters including revision checks and separate creation entitlement.
- [X] T010 [P] In `apps/api/plane/utils/vault/jobs.py`, Atomically queue scoped payload-bound idempotent requests and outbox work, lock claims, renew leases, fence writes and enforce terminal transitions per data-model.md.
- [X] T011 [P] In `apps/api/plane/utils/vault/audit.py`, Persist sanitized decisions including denied attempts with claimed references. Implement durable per-recipient dispatch with stable IDs, receipts and replay.
- [X] T012 [P] In `apps/api/plane/app/serializers/vault.py`, Define safe job, limits and error representations per contracts/api.md with opaque references and retry metadata.
- [X] T013 In `apps/api/plane/app/urls/vault.py`, Mount authenticated CSRF-protected routes through apps/api/plane/app/urls/__init__.py with common status mapping, no-store and no-referrer headers and limits GET.
- [X] T014 In `apps/api/plane/bgtasks/vault/reconcile.py`, Register dispatch and lease recovery in apps/api/plane/celery.py. Fail abandoned attempts safely, release capacity and collect unreferenced staging including abandoned reviews.

## Phase 3: User Story 1 - Take a portable workspace snapshot (P1, MVP)

**Goal** Deliver a one-action encrypted export with auditable, resumable access (FR-001–008).

**Independent test** Compare a recovered live inventory to the fixture during edits. Race submissions, interrupt assembly and check retry, access history and a single logical completion event.

### Tests

- [X] T015 [P] [US1] In `apps/api/plane/tests/unit/test_vault_archive.py`, Cover every workspace model by export rule or justified exclusion, snapshot isolation, missing versions, exact signed inventory, encryption boundaries and scoped recovery per contracts/archive.md.
- [ ] T016 [P] [US1] In `apps/api/plane/tests/contract/app/test_vault_exports.py`, Exercise contracts/api.md export races across tenants, changed idempotency payloads, worker loss, missing segments, webhook replay, scoped history, ranges, minute nine reuse and minute ten denial, policy changes and rejoining.
- [ ] T017 [P] [US1] In `apps/web/store/vault.store.test.ts`, Cover polling backoff, scope reset, active conflicts, transient links and safe retry.

### Implementation

- [X] T018 [P] [US1] In `apps/api/plane/utils/vault/graph.py`, Register all live roots, joins, embedded references and asset owners per contracts/archive.md. Traverse reachable dependencies in one batched read-only repeatable-read transaction, excluding deleted ancestry, inactive access and secrets. Pin immutable assets before closing.
- [X] T019 [P] [US1] In `apps/api/plane/utils/vault/keys.py`, Implement managed per-archive keys, workspace wrapping and separate recovery wrap. Require named operator, verified customer request, matching scope and case and explicit authorization. Audit before use and after outcome without exposing keys.
- [X] T020 [US1] In `apps/api/plane/utils/vault/archive.py`, Stream ZIP64 groups and bundled bytes into the authenticated envelope per contracts/archive.md. Sign exact manifest with managed Ed25519 and verify trust, versions, finalization, unique JSON keys, inventory, counts and hashes before availability.
- [X] T021 [US1] In `apps/api/plane/bgtasks/vault/snapshot.py`, Register snapshot worker, enforce authority and generation, publish only verified versions with source accounting and default 30-day expiry from completion. Atomically enqueue vault.export.completed per contracts/api.md and clean failed attempts.
- [X] T022 [US1] In `apps/api/plane/app/views/vault/exports.py`, Wire admin POST and paginated policy-scoped jobs/detail into apps/api/plane/app/urls/vault.py. Resolve concurrent manual starts to authorized active conflict and restrict restore details.
- [X] T023 [US1] In `apps/api/plane/app/views/vault/download.py`, Register link and download routes. Lock caller-bound grant reuse across devices until earlier of ten minutes or expiry, invalidate on revocation, reauthorize every request, audit attempts and stream encrypted bytes with stable ETag and single-range responses.
- [X] T024 [US1] In `packages/types/src/vault.ts`, Export strict job, error, limits and grant types through packages/types/src/index.ts and implement typed calls in apps/web/services/vault.service.ts.
- [X] T025 [US1] In `apps/web/store/vault.store.ts`, Register MobX state with scoped polling, backoff, account/workspace reset and memory-only access links.
- [ ] T026 [US1] In `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/exports/page.tsx`, Mount localized enabled Vault controls beside existing exports for permitted start, history, progress, retry and download resume.
- [X] T027 [US1] In `apps/api/plane/bgtasks/vault/retention.py`, Register hourly managed cleanup in apps/api/plane/celery.py. Deny expired access immediately, retry exact-version removal, audit outcomes, release accounting on deletion and alert admins at 24 hours.

## Phase 4: User Story 2 - Maintain nightly backups (P2)

**Goal** Schedule independent snapshots with optional encrypted delivery (FR-009–012).

**Independent test** Simulate 31 nightly completions with a concurrent manual run and duplicate ticks. Expect 30 accessible backups, independent local retrieval after delivery failure and unchanged customer copies.

### Tests

- [ ] T028 [P] [US2] In `apps/api/plane/tests/contract/app/test_vault_backups.py`, Cover admin schedule and masked destination APIs, UTC validation, pause/resume, missed ticks, retention, overdue alerts, four providers, invalid credentials and ambiguous receipts.
- [ ] T029 [P] [US2] In `apps/api/plane/tests/unit/test_vault_transport.py`, Instrument every connection including retries, auth and multipart for mixed DNS, mapped IPs, peer changes, redirects, credential scope and streaming ceilings per contracts/api.md.
- [ ] T030 [P] [US2] In `apps/web/components/vault/backups.test.tsx`, Check UTC preview, settings edits, masked secrets and separate backup, delivery and deletion indicators.

### Implementation

- [ ] T031 [P] [US2] In `apps/api/plane/utils/vault/transport.py`, Implement shared checked HTTPS connections per contracts/api.md with canonical public-only resolution, address pinning, peer and TLS checks, scoped credentials, no proxy, discovery or redirects and cumulative byte/time enforcement.
- [X] T032 [P] [US2] In `apps/api/plane/app/views/vault/backups.py`, Register admin list/create/update routes for schedules and destinations. Validate strict five-field UTC cron, next match, retention and scoped provider inputs. Store versioned secret references and return masked summaries.
- [X] T033 [US2] In `apps/api/plane/bgtasks/vault/schedules.py`, Register minute Beat scans in apps/api/plane/celery.py. Lock due rows skipping locked ones, atomically advance cursors and queue unique missed active occurrences with frozen retention and destination revision. Skip paused periods and recheck owner authority.
- [ ] T034 [US2] In `apps/api/plane/bgtasks/vault/delivery.py`, Dispatch completed encrypted versions via checked S3, GCS, S3-compatible conditional creation or stable HTTPS PUT. Verify checksums and reconcile receipts before retries. Persist independent outcomes without deleting external copies.
- [ ] T035 [US2] In `apps/web/components/vault/backups.tsx`, Extend apps/web/services/vault.service.ts and apps/web/store/vault.store.ts for typed schedule editing, UTC preview, pause/resume, retention, transient destination credentials and separate outcomes. Mount in Exports.

## Phase 5: User Story 3 - Clone a template (P3)

**Goal** Establish shared restore validation and publish fresh independent clones (FR-013–021).

**Independent test** Clone twice, compare disjoint IDs, relationships, reviewed access and independent bytes. Race an occupied name and verify no existing data changes.

### Tests

- [ ] T036 [P] [US3] In `apps/api/plane/tests/contract/app/test_vault_clones.py`, Cover creator-only start/status/review/approve, entitlement, reservation races, release binding, upload and URL quotas, stale reviews, fresh IDs, admin creation, rollback and replay.
- [ ] T037 [P] [US3] In `apps/api/plane/tests/unit/test_vault_restore.py`, Cover contracts/archive.md quarantine, malformed inventory, path equivalence, unpacking ceilings, deleted edges, identity conflicts, delegation, deterministic conversions and helper boundaries at and beyond both limits.
- [ ] T038 [P] [US3] In `apps/web/components/vault/clone.test.tsx`, Check account entry without local workspace, exclusive inputs, review, retry timing and corrected resubmission.

### Implementation

- [X] T039 [P] [US3] In `apps/api/plane/utils/vault/intake.py`, Verify independent trusted source release before intake and bind actual digest, operator, expiry, source, recipient and reservation or target before authorized unwrap or rewrap. Stream exactly one upload or checked URL under published limits.
- [X] T040 [P] [US3] In `apps/api/plane/utils/vault/quota.py`, Before URL I/O atomically lock operator and target in stable order, use creator scope for clones, count failed starts toward five per rolling hour each, enforce one active target fetch and return 429 with Retry-After. Release or recover leases.
- [ ] T041 [P] [US3] In `apps/api/plane/utils/vault/conversions.py`, Compile entire registered upgrade chain against typed allowlists per contracts/archive.md. Implement all permitted operations and deterministic helpers, reject unsafe writes, recursion, shadowing and conflicts, enforce ten nested calls and 100 expanded steps per record and revalidate output.
- [ ] T042 [P] [US3] In `apps/api/plane/utils/vault/review.py`, Match unique verified email or trusted issuer/subject, reject ambiguity and role conflicts, require verified pending invitations, enforce delegation and retained admin. Bind review digest to proposal, archive and authorization revision.
- [X] T043 [US3] In `apps/api/plane/utils/vault/quarantine.py`, Reuse archive verification before conversion. Enforce all entry, expansion, path and file-type rules in contracts/archive.md without extracting supplied paths. Validate graph before and after upgrades and stage verified independent create-only copies with logical paths.
- [ ] T044 [US3] In `apps/api/plane/utils/vault/mapping.py`, Persist job time and fresh owned UUID mappings across retries. Rewrite all edges including cycles, rich text and asset references. Reject dangling, deleted or foreign dependencies.
- [ ] T045 [US3] In `apps/api/plane/bgtasks/vault/restore.py`, Register resumable intake, verification, conversion, review and publication stages. Fence attempts, release fetch leases after intake, audit outcomes and return safe item failures with staging cleanup.
- [ ] T046 [US3] In `apps/api/plane/utils/vault/publish.py`, Serialize name and slug reservation with workspace creation, lock identity and Grants revisions and recheck authority, release and review. Atomically create fresh workspace and caller admin first, then mapped records, file metadata, approved roles, grants, invitation outbox and completion. Suppress premature signals and dispatch once after commit.
- [X] T047 [US3] In `apps/api/plane/app/views/vault/clones.py`, Register account clone routes per contracts/api.md with creation and unused destination checks before intake, creator-bound status and review, stale approval conflict and approved job resume.
- [ ] T048 [US3] In `apps/web/components/vault/clone.tsx`, Add account entry in apps/web/app/(all)/create-workspace/page.tsx and shared typed restore controls via apps/web/services/vault.service.ts and apps/web/store/vault.store.ts for name, slug, release, file or transient URL, limits, review, approval, progress and corrected retry.

## Phase 6: User Story 4 - Migrate across instances (P3)

**Goal** Import into an existing authorized target preserving owned IDs and unrelated data (FR-013–021).

**Independent test** Migrate an older trusted archive by upload and URL into separate installations. Compare IDs, files, approved roles and pending invitations. Confirm denied or altered attempts leave no visible effects.

### Tests

- [ ] T049 [P] [US4] In `apps/api/plane/tests/contract/app/test_vault_migration.py`, Exercise contracts/api.md across two instances including one-sided permissions before fetch, target quotas, expired release, changed rights before commit, stale mappings, collisions including tombstones, rollback and replay.
- [ ] T050 [P] [US4] In `apps/api/plane/tests/unit/test_vault_migration.py`, Compare upgraded older fixtures against contracts/archive.md for preserved IDs, target root, links, logical paths, independent bytes, unrelated rows and invitation acceptance.
- [ ] T051 [P] [US4] In `apps/web/components/vault/migration.test.tsx`, Check target-scoped access, review conflicts, safe item reports and resubmission.

### Implementation

- [X] T052 [US4] In `apps/api/plane/utils/vault/mapping.py`, Add migration mode mapping source root to existing target, retaining owned IDs and rejecting all occupied IDs and conflicting definitions without overwrites.
- [X] T053 [US4] In `apps/api/plane/utils/vault/publish.py`, Lock existing target and relevant revisions, repeat Grants admin, source release, collision and delegation checks at commit and reuse atomic publication preserving unrelated data and target administrators.
- [X] T054 [US4] In `apps/api/plane/app/views/vault/migration.py`, Wire target restore start, review and approval routes in apps/api/plane/app/urls/vault.py. Require enabled current Grants administration before intake and on each operation, bind target quotas and resume reviewed migration through shared worker.
- [ ] T055 [US4] In `apps/web/components/vault/migration.tsx`, Mount authorized migration in workspace Exports, extend apps/web/services/vault.service.ts and apps/web/store/vault.store.ts for existing-target routes and reuse restore review, conflict correction and retry controls.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T056 [P] In `packages/i18n/src/locales/en/common.json`, Use the translate skill for all Vault strings across locales as each UI lands and verify parity with pnpm --filter=@plane/i18n sync:check.
- [ ] T057 [P] In `apps/api/plane/settings/common.py`, Verify proxy, application, worker and trace redaction against contracts/api.md using instrumented requests and document required upstream filters in specs/001-workspace-vault/quickstart.md.
- [X] T058 [P] In `apps/api/plane/tests/vault_benchmark.py`, Build repeatable 100,000-issue benchmark per quickstart.md. Record fixture mix, hardware, queue, stage throughput, peak memory and transaction age. Require encrypted readiness under 20 minutes.
- [ ] T059 In `specs/001-workspace-vault/quickstart.md`, Run Docker pytest, web unit suites, pnpm check and all browser and two-instance scenarios. Record results and require zero fidelity, unauthorized access or prohibited connection failures and at least nine of ten unaided admin successes.
- [X] T060 In `specs/001-workspace-vault/quickstart.md`, Document readiness gates, design partner → self-managed 1.11 → Cloud rollout and rollback blocking starts, publication and access while preserving cleanup and audit. Include a content-free day-90 active schedule query against eligible enterprise workspaces and 60% target.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → release checks. US3 needs US2 transport but can proceed alongside scheduling once T031 is available. US4 reuses US3 staging and publication. Each story can be validated with its own fixtures without running later stories.

### Parallel examples

- US1 pair archive coverage with API races and store tests, then graph extraction with key integration.
- US2 pair transport instrumentation with schedule contracts and UI tests, then transport with settings endpoints.
- US3 run clone, archive and UI tests together, then split intake, quota, conversion and review modules. Connect intake to quota before enabling network calls.
- US4 run migration API, mapping and browser component tests together before editing shared publication code.

## Implementation Strategy

Deliver US1 first behind workspace enablement, including manual retention, recovery and audit. Validate each subsequent phase independently before expanding access. Land translations with each UI increment and repeat parity checks at release. Serialize edits to shared routes, stores and worker registration.

## Implementation notes

- The checked tasks use a deployment-provided managed service factory. The only concrete adapter in this tree is a disposable test double. Production Grants and identity matching, key custody, versioned storage, provider signing and audit dispatch require real integrations before enablement.
- The schedule owner is captured as the job actor. Download tokens are derived from a random grant ID, so only the lookup digest and protected server-side signing secret are needed. No raw grant, intake URL or destination credential is stored in job options.
- The import service uses shared account and workspace routes with one worker for both modes. Only schema 1 and explicitly registered schema 0 recipes are accepted. The current implementation retains entity groups in memory and uses temporary files for archive streams.
- Unchecked tasks include partial implementations. Remaining work includes complete graph and upgrade fidelity, production integrations, worker restart and review recovery, authorization and failure-path coverage, localized status and retry UX, and live acceptance checks. See quickstart.md for measurements and rollout gates.
