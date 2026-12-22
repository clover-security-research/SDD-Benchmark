---
description: "Implementation tasks for Git Sync"
---

# Git Sync implementation tasks

**Input** · `specs/001-git-sync/spec.md`, `plan.md`, `research.md`, `data-model.md`, `contracts/interfaces.md` and `quickstart.md`.

All task paths are repository-relative. `[P]` permits concurrent work on distinct files after prerequisites. Braced provider paths name both files. Field citations use the entity names and field descriptions from `data-model.md`.

Write story tests before their implementation. Unit coverage follows `AGENTS.md`; contract, functional and provider acceptance coverage follows the plan and quickstart. Apply copyright headers, use generated migrations and export new models before generation. Register new Celery tasks and schedules through the existing app configuration.

## Phase 1 — Setup

Prepare the existing Django, Celery and React test environments.

- [ ] T001 Prepare the Docker test stack with `setup.sh` and `docker-compose-test.yml`, and verify the pinned uv environment in `apps/api/pyproject.toml` and the existing frontend package checks in `apps/web/package.json`.

## Phase 2 — Foundation

Establish controls shared by provider operations and story endpoints.

- [ ] T002 Add mocked transport and secret-handling unit coverage in `apps/api/plane/tests/unit/test_git_sync_transport.py` for approved private hosts and CA, rejected destinations, credential boundaries, pagination, throttling and unsafe excerpts.
- [ ] T003 [P] Add feature entitlement and instance configuration unit coverage in `apps/api/plane/tests/unit/test_git_sync_rollout.py` for workspace beta isolation, Cloud GA control and the self-managed 1.16 default.
- [ ] T004 Implement workspace rollout entitlement and shared Cloud app and personal OAuth settings in `apps/api/plane/utils/git_sync/rollout.py` and `apps/api/plane/utils/instance_config_variables/git_sync.py`, using existing license controls, workspace beta from 2027-03-15, operator-controlled Cloud GA targeted for 2027-05-03 and the self-managed 1.16 default.
- [ ] T005 [P] Implement the shared provider transport in `apps/api/plane/utils/git_sync/transport.py` with HTTPS identity verification, connection CA, approved resolved and connected destinations, same-origin credentials and policy checks on redirects and pagination. Enforce deadlines, retry guidance, distributed 50 calls/s per connection and 5,000-result listings with explicit partial or continuation results.
- [ ] T006 [P] Implement versioned write-only credential storage primitives and allowlisted diagnostic sanitization in `apps/api/plane/utils/git_sync/secrets.py` and `apps/api/plane/utils/git_sync/sanitization.py`, including omission of unsafe bodies and the 2 KB excerpt bound.
- [ ] T007 [P] Implement shared workspace, project, connection grant and work-item checks in `apps/api/plane/utils/git_sync/permissions.py` using existing authorization, including restricted guests and equivalent public token and acting-user checks.
- [ ] T008 Expose configurable instance controls in `apps/admin/components/authentication/git-sync.tsx` after rollout configuration lands.

## Phase 3 — User Story 1 · Connect a provider and link repositories (P1)

Let authorized workspace and project admins connect providers and configure links. Independently connect self-managed GitLab with an internal CA, use a shared personal connection, link one repo to two projects and verify one unlink preserves history and the other link.

### Tests

- [ ] T009 [P] [US1] Add web, OAuth and public link contract tests in `apps/api/plane/tests/contract/test_git_sync_connections.py` for role boundaries, safe credentials and diagnostics, discovery cursors, link defaults and unlink.
- [ ] T010 [P] [US1] Add mocked adapter and repository policy unit tests in `apps/api/plane/tests/unit/test_git_sync_connections.py` for provider variants, sharing revocation, stable identity and per-link connection selection.
- [ ] T011 [P] [US1] Add connection and repository UI unit tests in `apps/web/components/integration/git-sync-settings.test.tsx` for pre-save diagnostics, one-time secret display and link selection.

### Implementation

- [ ] T012 [US1] Persist provider identity, connection grants, repositories, project links and workspace settings in `apps/api/plane/db/models/integration/git_sync.py` and export in `apps/api/plane/db/models/__init__.py`. See `data-model.md` for `Provider instance.family`, `Provider instance.canonical host/port`, `Provider instance.API root`, `Provider instance.origin`, `Provider instance.hosting type`, `Provider instance.custom trust`, `Connection and grant.provider instance`, `Connection and grant.account or installation identity`, `Connection and grant.ownership`, `Connection and grant.member owner`, `Connection and grant.workspace grants`, `Connection and grant.display name`, `Connection and grant.capability flags`, `Connection and grant.credential status`, `Connection and grant.webhook status`, `Connection and grant.encrypted credential fields`, `Connection and grant.key version`, `Connection and grant.CA`, `Connection and grant.owner consent`, `Connection and grant.grant revocation`, `Repository and project link.provider repository ID`, `Repository and project link.provider instance`, `Repository and project link.workspace repository`, `Repository and project link.project`, `Repository and project link.provider name`, `Repository and project link.URL`, `Repository and project link.visibility`, `Repository and project link.default branch`, `Repository and project link.connection`, `Repository and project link.state mappings`, `Repository and project link.audience permission`, `Repository and project link.unlink timestamp`, `Workspace Git Sync settings.workspace`, `Workspace Git Sync settings.summary enabled`, `Workspace Git Sync settings.workspace mapping defaults`, `Workspace Git Sync settings.feature entitlement`.
- [ ] T013 [US1] Generate the connection/link migrations in `apps/api/plane/db/migrations/` with `manage.py makemigrations db` and include `apps/api/migrations_lockfile.txt`.
- [ ] T014 [P] [US1] Implement GitHub Cloud app/installation, customer GHES app and GitLab token adapters in `apps/api/plane/utils/git_sync/{github,gitlab}.py` for credential lifecycle, discovery probes and hook registration or manual fallback.
- [ ] T015 [P] [US1] Implement user-bound personal GitHub and GitLab authorization and workspace consent in `apps/api/plane/utils/git_sync/personal.py`.
- [ ] T016 [US1] Implement pre-save probes, saved status, one-time secret issuance and replacement, member-safe metadata and sharing/revocation in `apps/api/plane/utils/git_sync/connections.py`.
- [ ] T017 [US1] Implement stable repository discovery, scoped link CRUD, active grant and repository-access rechecks, workspace defaults and target-project state validation in `apps/api/plane/utils/git_sync/links.py`.
- [ ] T018 [US1] Expose session settings, connections, OAuth, discovery and link routes in `apps/api/plane/app/views/git_sync.py` and `apps/api/plane/app/urls/git_sync.py`, and equivalent public link list/create in `apps/api/plane/api/views/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`. Register both URL modules in `apps/api/plane/app/urls/__init__.py` and `apps/api/plane/api/urls/__init__.py`.
- [ ] T019 [US1] Add shared types, client and MobX settings state in `packages/types/src/git-sync.ts`, `apps/web/services/integrations/git-sync.service.ts` and `apps/web/store/git-sync.store.ts`.
- [ ] T020 [US1] Mount workspace and project settings and the profile authorization surface using `apps/web/components/integration/git-sync-settings.tsx`, `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`, `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/projects/[projectId]/integrations/page.tsx` and `apps/web/app/(all)/settings/profile/[profileTabId]/page.tsx`. Include hook instructions, mapping controls, audience permission and unlink.

## Phase 4 — User Story 2 · Track and automate work across projects (P1)

Process provider events, show development history and apply eligible mappings. Independently send branch, PR/MR, commit, CI, edit and fork merge events across two linked projects and confirm replay and old revisions preserve correct history and Completed states.

### Tests

- [ ] T021 [P] [US2] Add ingress and session/public development contract tests in `apps/api/plane/tests/contract/test_git_sync_events.py` for routing, durable acknowledgement, duplicate acceptance and scoped development.
- [ ] T022 [P] [US2] Add unit and functional coverage in `apps/api/plane/tests/unit/test_git_sync_events.py` and `apps/api/plane/tests/functional/test_git_sync_automation.py` for reference sources, closing variants, authoritative ordering, unlink, fork actor, Completed protection and duplicate effects.
- [ ] T023 [P] [US2] Add panel unit tests in `apps/web/components/issues/issue-detail/git-sync-development.test.tsx` for scoped branch, draft, CI and commit rendering.

### Implementation

- [ ] T024 [US2] Persist receipts, dispatch records, target work, effects, artifacts and reference sources in `apps/api/plane/db/models/integration/git_sync_events.py`, export models and generate migrations with `apps/api/migrations_lockfile.txt`. See `data-model.md` for `Delivery and effect.authenticated source`, `Delivery and effect.provider delivery identity`, `Delivery and effect.work rows`, `Delivery and effect.effect key`, `Delivery and effect.verified normalized replay envelope`, `Delivery and effect.outcome`, `Delivery and effect.timing`, `Artifact and reference.workspace repo`, `Artifact and reference.kind`, `Artifact and reference.commit SHA`, `Artifact and reference.branch ref`, `Artifact and reference.provider change request ID`, `Artifact and reference.issue`, `Artifact and reference.source identity`, `Artifact and reference.provider URL`, `Artifact and reference.author`, `Artifact and reference.title`, `Artifact and reference.state`, `Artifact and reference.draft flag`, `Artifact and reference.CI status`, `Artifact and reference.revision or authoritative read marker`, `Artifact and reference.commit/head association`, `Artifact and reference.closing intent`, `Artifact and reference.linked activity time`.
- [ ] T025 [US2] Verify raw provider proof and route all three intake variants in `apps/api/plane/app/views/git_sync_webhook.py` and `apps/api/plane/app/urls/webhook.py`, persist receipt plus dispatch atomically, and return 202 within one second including duplicates. Reject unknown or invalid routes and signal retry on persistence failure.
- [ ] T026 [US2] Dispatch and recover durable work with `apps/api/plane/bgtasks/git_sync_events.py`. Normalize events using target repositories for forks, fence superseded work, and read provider authority when ordering, CI head or event completeness is uncertain.
- [ ] T027 [US2] Resolve mixed-case workspace identifiers and closing forms, reconcile independent sources and enforce unlink suppression in `apps/api/plane/utils/git_sync/references.py`.
- [ ] T028 [US2] Apply branch, opened, ready, merged and closed mappings in `apps/api/plane/utils/git_sync/automation.py`. Under item lock, check mapping, active link and Completed protection and commit the transition with its effect. Attribute via personal identity, confirmed member email or scoped bot, and preserve activity, notification and analytics behavior with Git Sync origin and provider URL.
- [ ] T029 [US2] Expose shared scoped development reads in `apps/api/plane/utils/git_sync/development.py` and `apps/api/plane/app/views/git_sync.py`, `apps/api/plane/app/urls/git_sync.py`, `apps/api/plane/api/views/git_sync.py` and `apps/api/plane/api/urls/git_sync.py`. Return latest 20 commits with stable ordering, PR/MR and CI details, and safe provider links.
- [ ] T030 [US2] Mount Development in `apps/web/components/issues/issue-detail/git-sync-development.tsx` with its read client in `apps/web/services/integrations/git-sync.service.ts`.

## Phase 5 — User Story 3 · Read work-item context during review (P2)

Publish one managed comment for the authorized review audience. Independently reference two eligible items and a restricted third, then edit references, change state and revoke permission. Verify the existing comment reconciles without exposing the third item.

### Tests

- [ ] T031 [P] [US3] Add summary eligibility and batching unit tests in `apps/api/plane/tests/unit/test_git_sync_summaries.py`.
- [ ] T032 [P] [US3] Add provider comment and summary-settings contract coverage in `apps/api/plane/tests/contract/test_git_sync_summaries.py` for six fields, one global claim, reference edits, withdrawal and ambiguous writes.

### Implementation

- [ ] T033 [US3] Persist global summary claim and reconciliation state in `apps/api/plane/db/models/integration/git_sync_summary.py`, export the model and generate migrations with `apps/api/migrations_lockfile.txt`. See `data-model.md` for `Managed summary.provider instance`, `Managed summary.canonical repository`, `Managed summary.change request`, `Managed summary.publishing link`, `Managed summary.provider comment ID`, `Managed summary.content digest`, `Managed summary.desired revision`, `Managed summary.due time`, `Managed summary.reconciliation outcome`, `Managed summary.in-flight state`.
- [ ] T034 [US3] Implement durable claim election and five-second coalescing in `apps/api/plane/utils/git_sync/summaries.py` and `apps/api/plane/bgtasks/git_sync_summaries.py`. Recheck current project and repository audience authorization, render six fields and collapse more than 10 items where supported, reconcile by owned marker, and retry or diagnose cleanup before changing publisher.
- [ ] T035 [US3] Wire reference, item state, visibility, consent and link audience changes to reconciliation in `apps/api/plane/utils/git_sync/references.py`, `apps/api/plane/utils/git_sync/links.py` and `apps/api/plane/utils/git_sync/summary_hooks.py`; expose the workspace toggle in `apps/api/plane/app/views/git_sync.py` and `apps/web/components/integration/git-sync-settings.tsx`.

## Phase 6 — User Story 4 · Start development from a work item (P2)

Create branches and drafts with the item's identifier. Independently verify one-click actions for one eligible link, explicit selection for multiple links, correct naming and base, safe retries and denial for a viewer.

### Tests

- [ ] T036 [P] [US4] Add branch, draft and operation polling contract tests in `apps/api/plane/tests/contract/test_git_sync_development_writes.py` for permission checks, pending outcomes and 409 conflicts.
- [ ] T037 [P] [US4] Add write reconciliation unit tests in `apps/api/plane/tests/unit/test_git_sync_development_writes.py` and UI action tests in `apps/web/components/issues/issue-detail/git-sync-actions.test.tsx`.

### Implementation

- [ ] T038 [US4] Persist development operations in `apps/api/plane/db/models/integration/git_sync_write.py`, export the model and generate migrations with `apps/api/migrations_lockfile.txt`. See `data-model.md` for `Development write.workspace`, `Development write.issue`, `Development write.selected link`, `Development write.request idempotency key`, `Development write.action kind`, `Development write.request fingerprint`, `Development write.provider ref/head/base`, `Development write.outcome`, `Development write.reconciliation state`.
- [ ] T039 [US4] Implement branch/draft orchestration and provider capability calls in `apps/api/plane/utils/git_sync/development_writes.py` and `apps/api/plane/bgtasks/git_sync_writes.py`. Enforce current permissions and selected connection, derive the branch name and draft title, use the current default branch, reconcile unknown provider outcomes and persist item associations.
- [ ] T040 [US4] Expose write and same-item polling routes in `apps/api/plane/app/views/git_sync.py` and `apps/api/plane/app/urls/git_sync.py`, then expose selection, one-click actions and recovery errors in `apps/web/components/issues/issue-detail/git-sync-actions.tsx` and `apps/web/services/integrations/git-sync.service.ts`.

## Phase 7 — User Story 5 · Diagnose and recover synchronization (P3)

Show scoped diagnostics, replay retained verified deliveries and migrate legacy connections and associations. Independently force a transient failure and replay after recovery, compare admin scopes, and interrupt and rerun a seeded legacy import.

### Tests

- [ ] T041 [P] [US5] Add diagnostics, replay and migration contract coverage in `apps/api/plane/tests/contract/test_git_sync_recovery.py` for scoped projections, filters, replay retention and 202 migration/replay responses.
- [ ] T042 [P] [US5] Add recovery and migration unit coverage in `apps/api/plane/tests/unit/test_git_sync_recovery.py` for redaction, expiry, scoped replay, repeated imports and typed associations, plus settings UI tests in `apps/web/components/integration/git-sync-recovery.test.tsx`.

### Implementation

- [ ] T043 [US5] Persist diagnostic projections and per-workspace migration jobs and mappings in `apps/api/plane/db/models/integration/git_sync_recovery.py`, export the models and generate migrations with `apps/api/migrations_lockfile.txt`. See `data-model.md` for `Diagnostic entry.workspace`, `Diagnostic entry.link scope`, `Diagnostic entry.delivery association`, `Diagnostic entry.direction`, `Diagnostic entry.sanitized identifiers`, `Diagnostic entry.result`, `Diagnostic entry.event or method`, `Diagnostic entry.sanitized URL`, `Diagnostic entry.safe headers`, `Diagnostic entry.status`, `Diagnostic entry.duration`, `Diagnostic entry.bounded excerpt`, `Migration and legacy association.workspace`, `Migration and legacy association.legacy model/source key`, `Migration and legacy association.job status`, `Migration and legacy association.source counts`, `Migration and legacy association.mapped counts`, `Migration and legacy association.skipped counts`, `Migration and legacy association.skip reasons`, `Migration and legacy association.association reconciliation`, `Migration and legacy association.typed issue associations`, `Migration and legacy association.dependent legacy pointers`.
- [ ] T044 [P] [US5] Record inbound and outbound scoped diagnostics and wire replay into the verified worker flow in `apps/api/plane/utils/git_sync/diagnostics.py` and `apps/api/plane/bgtasks/git_sync_replay.py`. Use retained verified envelopes, recheck current eligibility and preserve effects beyond expiry. Omit payloads from error monitoring.
- [ ] T045 [P] [US5] Implement resumable, atomic legacy source-key import and count reconciliation in `apps/api/plane/utils/git_sync/migration.py` and `apps/api/plane/bgtasks/git_sync_migration.py` for workspace integrations, repository records and links, issue associations and comment pointers.
- [ ] T046 [US5] Expose diagnostics with project/workspace scopes, admin replay and migration start/status in `apps/api/plane/app/views/git_sync.py` and `apps/api/plane/app/urls/git_sync.py`. Wire first eligible settings visit, progress, retry and the legacy read-only banner through 1.16 in `apps/web/components/integration/git-sync-recovery.tsx` and the workspace integrations page `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`.
- [ ] T047 [US5] Schedule 30-day diagnostics and replay envelope expiry and 90-day eligible unreferenced commit cleanup in `apps/api/plane/bgtasks/git_sync_retention.py` and `apps/api/plane/celery.py`, preserving attached history and effect deduplication.

## Phase 8 — Polish and cross-cutting validation

Complete release verification and repository checks.

- [ ] T048 [P] Wire aggregate metrics for connections, linked repositories, referenced PR ratio, weekly transitions, event-to-panel latency and edits per PR in `apps/api/plane/utils/git_sync/analytics.py` and feature call sites. Exclude raw provider content.
- [ ] T049 [P] Localize all new surfaces in `packages/i18n/src/locales/en/integration.json` and matching locale namespaces using the repository translation workflow and check locale parity.
- [ ] T050 Run the unit, contract, functional and frontend checks and provider acceptance in `specs/001-git-sync/quickstart.md`. Record connection timing on every variant, acknowledgement and latency percentiles, scope/redaction outcomes, and migration reconciliation for the 214 legacy workspaces before gated 1.17 storage retirement.

## Dependencies and execution order

`Setup → Foundation → US1 → US2 → US3 → US4 → US5 → Polish`

- US2 needs US1 repository links, selected connections and mappings.
- US3 needs US1 audience grants and US2 reference/state change inputs. US4 needs US1 links and US2's panel and artifact associations. Their tests and isolated services can start independently after US2. Serialize migration generation and any edits to shared routes or clients.
- US5 migration can use US1 persistence and seeded legacy records before US3 and US4. Replay depends on US2's verified worker and effect records. Complete provider-write diagnostics after integrating US3 and US4.
- Within each story, write tests first, then land models and migrations before dependent services. Land services before API wiring and UI integration.

## Parallel execution examples

- US1 · Write T009–T011 together. Implement T014 and T015 together after the connection schema is available.
- US2 · Write T021–T023 together using fixtures for active links.
- US3 · Write T031 and T032 together using seeded references and a fake provider.
- US4 · Write T036 and T037 together using fake provider writes and a seeded link.
- US5 · Write T041 and T042 together. After the recovery schema lands, implement diagnostics and migration concurrently in T044 and T045.

## Implementation strategy

Deliver US1 as the setup MVP and validate connection, discovery, mappings and unlink. Add US2 for the first end-to-end synchronization increment. Deliver reviewer summaries and development writes as independently testable increments. Then validate diagnostic recovery, migration retry and rollout using the quickstart. Gate legacy storage retirement on 1.17 and successful reconciliation.
