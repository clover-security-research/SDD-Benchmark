---
description: "Implementation tasks for Git Sync for GitHub and GitLab"
---

# Tasks: Git Sync for GitHub and GitLab

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/git-sync.md) and [acceptance scenarios](quickstart.md).

Paths are repository-relative. New files are proposed implementation locations. Each story starts with regression tests. Write them against the documented behavior and confirm they fail before implementing it. A parallel marker applies within the indicated group after its prerequisites. Each schema task includes registering its models, generating the Django migration via `uv run python manage.py makemigrations` in `apps/api`, and committing the generated migration and `apps/api/migrations_lockfile.txt` together. Serialize migration generation.

Model citations use the record and field labels in the data model tables, which describe most fields in prose rather than ORM attribute names.

## Phase 1 — Setup

Establish shared module and test entry points using the pinned dependencies.

- [ ] T001 Initialize the shared Django service package and provider adapter package with repository copyright headers in `apps/api/plane/git_sync/__init__.py`, `apps/api/plane/git_sync/providers/__init__.py`.

- [ ] T002 Build reusable two-workspace, shared-repository, role and controlled-provider fixtures for the quickstart scenarios in `apps/api/plane/tests/conftest.py`.

## Phase 2 — Foundation

Complete the shared tenancy, credential and transport boundary before any story.

- [ ] T003 Register the shared configuration records with BaseModel audit and soft deletion, project scoping and active uniqueness. Implement [data-model.md](data-model.md#configuration-and-tenancy) `Workspace settings.workspace`, `Workspace settings.Summary writes`, `Workspace settings.workspace default choices`, `Workspace settings.workspace bot user`, `Workspace settings.migration version`, `Workspace settings.completion time`; [data-model.md](data-model.md#configuration-and-tenancy) `Connection.Workspace`, `Connection.provider`, `Connection.canonical instance base`, `Connection.scope`, `Connection.owner`, `Connection.connecting member`, `Connection.provider account or installation ID`, `Connection.login`, `Connection.CA bundle`, `Connection.external hook ID`, `Connection.health`, `Connection.last successful sync`; [data-model.md](data-model.md#configuration-and-tenancy) `Credential material.token`, `Credential material.refresh token`, `Credential material.app private key`, `Credential material.webhook secret`, `Credential material.expiry`, `Credential material.rotation metadata`; [data-model.md](data-model.md#configuration-and-tenancy) `Repository.provider`, `Repository.canonical instance base`, `Repository.immutable external repository ID`, `Repository.Path`, `Repository.name`, `Repository.visibility`, `Repository.URL`, `Repository.default branch`; [data-model.md](data-model.md#configuration-and-tenancy) `Project repository link.Workspace`, `Project repository link.project`, `Project repository link.repository`, `Project repository link.connection`, `Project repository link.creator`, `Project repository link.link/unlink timestamps`, `Project repository link.five nullable state FKs`. Define the schema in `apps/api/plane/db/models/integration/git_config.py`.

- [ ] T004 Implement fail-closed credential encryption using the existing license encryption facility, serialized refresh and safe metadata projection in `apps/api/plane/git_sync/credentials.py`.

- [ ] T005 [P] Implement shared Valkey rolling 50 calls/s per connection, 15s connect and 30s read deadlines, Retry-After and bounded jittered retries. Preserve private host/port/path and CA trust, validate each redirect/page destination, protect metadata/control-plane addresses and scope credential forwarding in `apps/api/plane/git_sync/transport.py`.

- [ ] T006 [P] Implement sanitization before persistence, truncation or error reporting across URLs, headers, structured data and echoed response text. Emit only safe connection IDs and outcomes to monitoring in `apps/api/plane/git_sync/redaction.py`.

- [ ] T007 [P] Implement workspace rollout and object authorization helpers for session, API key, ingress, workers and egress. Support per-workspace Cloud beta from March 15 2027, reviewed GA target May 3 and self-managed 1.16 default. Preserve history when effects are disabled in `apps/api/plane/git_sync/access.py`.

## Phase 3 — US1 Connect a code host and choose repositories (P1, MVP)

**Independent test** — Connect private GitLab with a custom CA. Verify separate probe outcomes, register or manually configure the hook, then link a contractor-accessible repository as a project lead. Repeat setup for all four host types.

- [ ] T008 [P] [US1] Cover independent probes, HTML login pages, redirects, pagination, credential redaction, rate limits across workers, retry timing and token refresh concurrency in `apps/api/plane/tests/unit/test_git_transport.py`.

- [ ] T009 [P] [US1] Exercise all session settings, connection, personal consent and project repository/link operations plus v1 link list/create against the contract role matrix, including guest, owner and non-project workspace admin in `apps/api/plane/tests/contract/app/test_git_connections.py`, `apps/api/plane/tests/contract/api/test_git_links.py`.

- [ ] T010 [P] [US1] Implement GitHub App installation and GHES customer App discovery, separate version and access probes with status, elapsed time and sanitized first 2 KB, repository search/pagination through 5,000 results, and hook registration or actionable manual setup in `apps/api/plane/git_sync/providers/github.py`.

- [ ] T011 [P] [US1] Implement hosted and private GitLab token discovery, separate version and access probes with status, elapsed time and sanitized first 2 KB, repository search/pagination through 5,000 results, and hook registration or actionable manual setup in `apps/api/plane/git_sync/providers/gitlab.py`.

- [ ] T012 [US1] Expose write-only hosted App and personal OAuth application configuration to instance admins and wire its settings form in `apps/api/plane/license/api/views/instance.py`, `apps/admin/components/git-sync/app-settings.tsx`.

- [ ] T013 [US1] Implement workspace provisioning, one-time secret handoff, unique hook routing, revocation, and personal consent/callback with expiring single-use host/workspace/user state. Persist identity separately from Plane login in `apps/api/plane/git_sync/connections.py`.

- [ ] T014 [US1] Validate repository access through the selected connection and atomically create, update, tombstone or relink project associations. Seed project-local defaults in sequence/ID order and provision bot membership per [data-model.md](data-model.md#configuration-and-tenancy) `Workspace bot.User`, `Workspace bot.workspace membership` and `Workspace bot.project-admin membership` in `apps/api/plane/git_sync/links.py`.

- [ ] T015 [US1] Register gated settings, probe, consent, callback, connection and project repository/link session routes plus v1 link list/create. Share services, safe serializers, pagination, validation and contract status codes in `apps/api/plane/app/urls/git_sync.py`, `apps/api/plane/api/urls/git_sync.py`, `apps/api/plane/app/urls/__init__.py`, `apps/api/plane/api/urls/__init__.py`.

- [ ] T016 [US1] Export typed DTOs and wire settings requests and MobX state for workspace, profile and project screens in `packages/types/src/git-sync.ts`, `apps/web/services/integrations/git-sync.service.ts`, `apps/web/store/git-sync.store.ts`.

- [ ] T017 [US1] Mount workspace connection setup and profile authorization, and project search/link/edit/unlink controls in settings routes. Show safe connection labels/status, separate probes as text, partial hook registration and owner-only controls in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`, `apps/web/app/routes.ts`, `apps/web/components/integration/github/select-repository.tsx`.

## Phase 4 — US2 See development progress on a work item (P1)

**Independent test** — Deliver a fork MR referencing WEB and API, then CI and 21 commits. Verify both authorized panels, draft filtering, guest access, workspace isolation and frozen history after unlink.

- [ ] T018 [P] [US2] Test raw webhook authentication, durable ack failure, duplicate and missed enqueue, stale CI, edited references and unlink/relink across workspaces with a real DB/worker recovery scenario in `apps/api/plane/tests/contract/app/test_git_webhooks.py`.

- [ ] T019 [P] [US2] Test session and API-key Development read parity, item permissions, drafts, distinct artifacts and stable commit limit in `apps/api/plane/tests/contract/api/test_git_development.py`.

- [ ] T020 [US2] Persist the durable inbox, captured link generations, inbound/outbound diagnostics and recoverable outbox with constraints and lookup indexes. Implement [data-model.md](data-model.md#delivery-effects-and-diagnostics) `Delivery.authenticated source`, `Delivery.provider delivery ID`, `Delivery.workspace`, `Delivery.repository external ID`, `Delivery.event`, `Delivery.received time`, `Delivery.retained sanitized payload`, `Delivery.normalized replay fields`, `Delivery.status`, `Delivery.processing leases`; [data-model.md](data-model.md#delivery-effects-and-diagnostics) `Sync log.Direction`, `Sync log.workspace`, `Sync log.connection`, `Sync log.repository`, `Sync log.captured link scopes`, `Sync log.timestamp`, `Sync log.outcome/error`, `Sync log.delivery`, `Sync log.method`, `Sync log.sanitized URL/headers`, `Sync log.status`, `Sync log.duration`, `Sync log.redacted response excerpt`; [data-model.md](data-model.md#delivery-effects-and-diagnostics) `Pending work.delivery IDs`, `Pending work.notification recipients/activity IDs`, `Pending work.summary work keys`, `Pending work.due time`, `Pending work.attempts`, `Pending work.lease`, `Pending work.outcome`, `Pending work.activity/recipient/effect`. Define the schema in `apps/api/plane/db/models/integration/git_delivery.py`.

- [ ] T021 [US2] Create artifact storage, revisioned workspace evidence and project-scoped historical projections. Implement [data-model.md](data-model.md#development-evidence) `Branch.Repository`, `Branch.full head ref`, `Branch.branch name`, `Branch.head SHA`, `Branch.provider URL`, `Branch.creation/deletion generations`; [data-model.md](data-model.md#development-evidence) `Pull/merge request.Target repository`, `Pull/merge request.number or IID`, `Pull/merge request.provider ID`, `Pull/merge request.source repository/ref`, `Pull/merge request.base branch`, `Pull/merge request.head SHA`, `Pull/merge request.title`, `Pull/merge request.description`, `Pull/merge request.author identity/login`, `Pull/merge request.draft flag`, `Pull/merge request.state`, `Pull/merge request.provider URL`, `Pull/merge request.provider revision/time`, `Pull/merge request.CI rollup`; [data-model.md](data-model.md#development-evidence) `Commit.Repository`, `Commit.SHA`, `Commit.subject/message`, `Commit.provider URL`, `Commit.commit author identity/email`, `Commit.committed timestamp`, `Commit.branch observation`; [data-model.md](data-model.md#development-evidence) `Item reference.Workspace`, `Item reference.existing issue`, `Item reference.branch/PR/commit FK`, `Item reference.matching field`, `Item reference.closing flag`, `Item reference.observed artifact revision`. Define the schema in `apps/api/plane/db/models/integration/git_evidence.py`.

- [ ] T022 [US2] Wire shared GitHub and per-connection webhook endpoints, verify raw signatures/tokens and installation identity before retention, snapshot eligible generations and commit receipt plus work before 202 within one second. Deduplicate and reject unknown sources in `apps/api/plane/app/urls/git_sync.py`, `apps/api/plane/git_sync/ingress.py`.

- [ ] T023 [US2] Drain and lease committed work after commit with periodic recovery. Normalize push/create, PR/MR lifecycle and CI against the base repository, skip unsupported events, reject stale revisions and check current head for CI in `apps/api/plane/bgtasks/git_sync.py`, `apps/api/plane/celery.py`, `apps/api/plane/git_sync/events.py`.

- [ ] T024 [US2] Resolve whole case-insensitive identifiers via [data-model.md](data-model.md#development-evidence) `Project.identifier` and `Issue.sequence_id`. Parse every specified closing verb, diff each changed field, combine matches, intersect receipt and live eligibility, and freeze projection on unlink in `apps/api/plane/git_sync/references.py`, `apps/api/plane/git_sync/links.py`.

- [ ] T025 [US2] Expose item-scoped session and v1 Development reads using distinct evidence, provider metadata, unknown CI fallback, draft toggle and stable latest-20 ordering in `apps/api/plane/git_sync/development.py`, `apps/api/plane/app/urls/git_sync.py`, `apps/api/plane/api/urls/git_sync.py`.

- [ ] T026 [US2] Integrate typed Development requests and a refreshing, permission-scoped panel with provider links, CI, draft filter and commit list into the item detail widget in `apps/web/services/integrations/git-sync.service.ts`, `apps/web/components/issues/issue-detail-widgets/root.tsx`.

## Phase 5 — US3 Move work forward from Git (P1)

**Independent test** — Open a fork PR as an unmatched contributor and merge as a matched maintainer. Verify the actor, source and single transition after replay. Compare closing pushes to topic and default branches.

- [ ] T027 [P] [US3] Cover all five optional mappings, invalid states, cross-project authority, completed-state protection, closing verbs, branch generations and default-ref commits in `apps/api/plane/tests/unit/test_git_transitions.py`.

- [ ] T028 [P] [US3] Exercise actor fallback, repeated hooks, simultaneous links and partial worker failure through activity, notification and cycle reporting in `apps/api/plane/tests/contract/app/test_git_effects.py`.

- [ ] T029 [US3] Store durable logical occurrence receipts and actor/source provenance beyond diagnostics expiry. Implement [data-model.md](data-model.md#delivery-effects-and-diagnostics) `Event effect.workspace`, `Event effect.issue`, `Event effect.provider artifact`, `Event effect.logical occurrence`, `Event effect.effect kind`, `Event effect.selected actor`, `Event effect.old/new state`, `Event effect.source URL`, `Event effect.transition outcome`, `Event effect.activity ID`. Define the schema in `apps/api/plane/db/models/integration/git_effect.py`.

- [ ] T030 [US3] Resolve the event-specific actor by provider/host identity then unique active member email then workspace bot, distinguishing commit author and merging maintainer in `apps/api/plane/git_sync/actors.py`.

- [ ] T031 [US3] Apply the five optional project-authorized mappings under issue lock. Ignore missing/archived states and backward moves from Completed, coalesce closing and merge evidence, and atomically record unique effects plus activity intent in `apps/api/plane/git_sync/transitions.py`, `apps/api/plane/git_sync/events.py`.

- [ ] T032 [US3] Drain durable effect work idempotently into standard activity, notifications and cycle reporting with credited actor, Git Sync origin and provider URL in `apps/api/plane/bgtasks/issue_activities_task.py`, `apps/api/plane/bgtasks/git_sync.py`.

- [ ] T033 [US3] Expose workspace default and per-link mapping editors for all five events, including clearing selections, through existing settings contracts in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`, `apps/web/components/integration/git-state-mappings.tsx`.

## Phase 6 — US6 Migrate and diagnose an integration (P1)

**Independent test** — Open settings twice and concurrently on a legacy workspace. Compare every original relationship. Replay a retained failure as a project admin and verify only pending authorized effects run.

- [ ] T034 [P] [US6] Test concurrent/failed imports with per-sync credentials, canonical repository collisions, issue/comment associations, rollback and repeat visits in `apps/api/plane/tests/unit/test_git_migration.py`.

- [ ] T035 [P] [US6] Contract-test workspace and project log list/filter/replay, role and link-generation isolation, redaction, partial success and 30-day expiry with a controlled clock in `apps/api/plane/tests/contract/app/test_git_diagnostics.py`.

- [ ] T036 [US6] Create legacy-to-target mappings and retain relationship identities. Implement [data-model.md](data-model.md#migration-and-reconciliation) `Migration mapping.legacy table`, `Migration mapping.legacy primary key`, `Migration mapping.new connection, global repository or project link`; [data-model.md](data-model.md#migration-and-reconciliation) `GithubRepository.repository_id`; [data-model.md](data-model.md#migration-and-reconciliation) `GithubRepositorySync.relationship`; [data-model.md](data-model.md#migration-and-reconciliation) `GithubIssueSync.issue/repository-sync`; [data-model.md](data-model.md#migration-and-reconciliation) `GithubCommentSync.issue-sync`. Define the schema in `apps/api/plane/db/models/integration/git_legacy.py`.

- [ ] T037 [US6] Run lazy import on first settings GET under a workspace lock. Distinguish Plane and provider tokens, encrypt and verify copies before removing legacy secrets, preserve overrides and revoked records, reconcile all keys before advancing version, and roll back on failure in `apps/api/plane/git_sync/migration.py`, `apps/api/plane/app/urls/git_sync.py`.

- [ ] T038 [US6] Make legacy integration reads secret-safe and controls read-only during rollout, and mount migration guidance on the legacy page until 1.17 in `apps/api/plane/app/serializers/integration.py`, `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`.

- [ ] T039 [US6] Capture sanitized inbound/outbound telemetry including failed probes and writes. Expose paginated filtered logs and replay with event-time scopes, current authorization and project-safe payloads, preserving original delivery and completed effects in `apps/api/plane/git_sync/diagnostics.py`, `apps/api/plane/git_sync/transport.py`, `apps/api/plane/app/urls/git_sync.py`.

- [ ] T040 [US6] Schedule daily physical expiry of diagnostic bodies, headers, excerpts and logs including soft-deleted copies, retaining durable identities and panel evidence in `apps/api/plane/bgtasks/git_sync.py`, `apps/api/plane/celery.py`.

- [ ] T041 [US6] Wire scoped log filtering, inspection and replay into workspace and project settings, including actionable error and reauthorization states in `apps/web/components/integration/git-sync-logs.tsx`, `apps/web/services/integrations/git-sync.service.ts`.

## Phase 7 — US4 Read work-item context during review (P2)

**Independent test** — Edit a PR’s references, change an item state, clear and restore eleven references, then disable comments. Verify one comment ID, current fields, collapse count and suppression of queued edits.

- [ ] T042 [P] [US4] Test rendering, distinct references, zero/ten/eleven items and disabled summaries in `apps/api/plane/tests/unit/test_git_summaries.py`.

- [ ] T043 [P] [US4] Exercise concurrent writers, fork targets, workspace isolation, revoked writer and uncertain remote creates with provider stubs in `apps/api/plane/tests/contract/app/test_git_summary_writes.py`.

- [ ] T044 [US4] Persist permanent writer and comment identity with recoverable publication state. Implement [data-model.md](data-model.md#development-evidence) `Summary comment.workspace/target PR identity`, `Summary comment.original authorized connection/link`, `Summary comment.provider comment ID`, `Summary comment.stable reconciliation marker`, `Summary comment.published content digest`, `Summary comment.desired generation`, `Summary comment.due time`, `Summary comment.last published generation`, `Summary comment.write outcome`. Define the schema in `apps/api/plane/db/models/integration/git_summary.py`.

- [ ] T045 [US4] Queue transactional work on PR evidence or item state changes from Git or Plane. Coalesce for five seconds and render the current distinct identifier, title, state, priority, assignees and Plane link for each item in `apps/api/plane/git_sync/summaries.py`, `apps/api/plane/git_sync/references.py`, `apps/api/plane/bgtasks/issue_activities_task.py`.

- [ ] T046 [US4] Implement GitHub/GitLab comment create/edit and marker/author lookup. Lease by workspace/target PR, recheck enablement and original authorization, reconcile ambiguous creates, clear empty details and retain pending work on revocation in `apps/api/plane/git_sync/providers/github.py`, `apps/api/plane/git_sync/providers/gitlab.py`, `apps/api/plane/bgtasks/git_sync.py`.

- [ ] T047 [US4] Bind the admin summaries switch to workspace settings and show saved state in `apps/web/app/(all)/[workspaceSlug]/(settings)/settings/(workspace)/integrations/page.tsx`.

## Phase 8 — US5 Start a branch or draft PR from Plane (P2)

**Independent test** — As an item editor select a linked repository, create web-123-fix-login-redirect at its default tip and open a draft after adding a commit. Verify branch collision preserves content and revocation reports failure.

- [ ] T048 [P] [US5] Contract-test editor actions, selected-link authorization, personal connection delegation, conflicts and confirmed 201 responses in `apps/api/plane/tests/contract/app/test_git_actions.py`.

- [ ] T049 [P] [US5] Test provider action semantics and recovery after ambiguous writes for both providers in `apps/api/plane/tests/unit/test_git_action_providers.py`.

- [ ] T050 [US5] Implement branch and draft creation through both adapters. Read current default ref, derive item slug, use associated branch and identifier title, reconcile uncertain writes by exact operation identity and preserve existing refs in `apps/api/plane/git_sync/actions.py`, `apps/api/plane/git_sync/providers/github.py`, `apps/api/plane/git_sync/providers/gitlab.py`.

- [ ] T051 [US5] Register both editor-only session POST routes, resolve selected active project link, and return confirmed provider identity/URL, actionable permission errors or conflict in `apps/api/plane/app/urls/git_sync.py`.

- [ ] T052 [US5] Connect editor-only branch and draft controls to typed services, prompt for repository when multiple exist and refresh panel only after confirmation in `apps/web/components/issues/issue-detail-widgets/development-actions.tsx`, `apps/web/components/issues/issue-detail-widgets/root.tsx`, `apps/web/services/integrations/git-sync.service.ts`.

## Phase 9 — Polish and cross-cutting validation

Finish all stories before release acceptance.

- [ ] T053 [P] Instrument FR-029 using distinct active connections, repositories and observed target PR cohort, weekly committed effects, event-to-readable-panel latency and successful edits per workspace/PR. Verify replay leaves counts stable in `apps/api/plane/git_sync/metrics.py`, `apps/api/plane/tests/unit/test_git_metrics.py`.

- [ ] T054 [P] Localize all new web and admin labels using the translation workflow and mirror English keys across every locale in `packages/i18n/src/locales/en/workspace-settings.json`, `packages/i18n/src/locales/en/work-item.json`.

- [ ] T055 Implement a read-only reconciliation command listing source counts, target identities, missing relationships and duplicates per workspace. Validate all 214 legacy workspaces on authorized data before rollout in `apps/api/plane/db/management/commands/reconcile_git_sync.py`.

- [ ] T056 Run unit/contract and real-worker recovery checks with docker-compose-test.yml, pnpm check and locale sync:check, then execute all host, role, API-key and restart scenarios. Record SC-001–007 measurements and outstanding release gates against the acceptance criteria in `specs/001-git-sync/quickstart.md`.

## Dependencies and execution order

Setup → Foundation → US1 → US2. US2 supplies verified evidence for US3 and US4, and the item panel for US5. US6 uses US1 provisioning and US2 receipt scopes. Validate its effect replay with US3. US4 also listens to ordinary Plane state changes independently of US3. All six stories → final validation.

## Parallel execution examples

Within each story, run its two leading test tasks together after prerequisites are ready. US1 can then split the two provider adapters. US2 pairs ingress recovery coverage with Development API coverage. US3 pairs mapping tests with downstream attribution tests. US6 pairs legacy fixtures with diagnostics contract tests. US4 pairs rendering tests with publication recovery tests. US5 pairs endpoint authorization tests with provider write tests. Coordinate changes to shared routes, adapters, settings and migration locks before merging.

## Implementation strategy

Deliver the connection-and-link journey through US1 as the demonstrable MVP on a fresh workspace. Add Development evidence, then transition automation and migration/diagnostics to finish P1. Gate existing-customer enablement on successful reconciliation. Deliver summaries and editor actions as separate P2 increments. Run each story’s independent test at its checkpoint and complete the quickstart acceptance review before GA.
