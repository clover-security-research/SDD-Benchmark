---
description: "Dependency-ordered implementation tasks for Git Sync"
---

# Git Sync implementation tasks

**Input** — [Specification](spec.md), [plan](plan.md), [research](research.md), [data model](data-model.md), [interface contracts](contracts/git-sync.md), and [validation quickstart](quickstart.md).

**Checklist** — IDs are sequential. [P] identifies work that can proceed alongside other marked tasks once their prerequisites are met. Story labels match the specification.

## Phase 1 — Setup

- [ ] T001 Establish the Git Sync service package in `apps/api/plane/utils/git_sync/__init__.py` and provider fixture package in `apps/api/plane/tests/unit/git_sync/__init__.py`. Use the existing Django, Celery, requests, cryptography and pytest dependencies and apply the repository copyright header convention to new source files.

## Phase 2 — Foundations

- [ ] T002 [P] Add workspace-scoped Cloud gating and self-managed default enablement, versioned credential key configuration with rotation support, and instance app/OAuth configuration keys in `apps/api/plane/settings/common.py` and `apps/api/plane/utils/git_sync/config.py`. Capture the Cloud beta and GA targets and self-managed 1.16 enablement in the rollout configuration.
- [ ] T003 [P] Add shared provider destination and TLS policy in `apps/api/plane/utils/git_sync/transport.py`. Verify approved HTTPS origins and addresses at connection time and on redirects and pagination, support approved private destinations, custom ports and connection CAs, and sanitize request metadata and response excerpts before handing them to diagnostics. Apply distributed Redis admission at 50 calls per second per connection and safe retry handling honoring provider timing.
- [ ] T004 [P] Define shared session/public DTOs and UI operation states in `packages/types/src/git-sync.ts`.
- [ ] T005 Implement shared session/public permission helpers for rollout, workspace role, project membership, issue view/edit and guest visibility in `apps/api/plane/utils/git_sync/permissions.py`. Require project membership for workspace admins acting on project links.

## Phase 3 — US1 Connect a code host and link a repository (P1)

**Goal** — Support workspace and personal connections and independently configured project links.

**Independent test** — Connect a supported provider, including private GitLab with its own CA, and link a repository to two projects without changing Plane host configuration. Verify an expired connection exposes the owner and status while preserving credential confidentiality.

### Tests

- [ ] T006 [P] [US1] Cover connection CRUD, probes, one-time setup secrets, personal authorization, pagination and link/default permissions against the session contracts in `apps/api/plane/tests/integration/test_git_sync_connections.py`.
- [ ] T007 [P] [US1] Cover transport destination checks, probe classification, credential encryption, owner grant checks, and default-state resolution in `apps/api/plane/tests/unit/git_sync/test_connections.py`.

### Implementation

- [ ] T008 [US1] Add repository, connection, authorization-session and project-link models in `apps/api/plane/db/models/integration/git_sync.py` and export them from `apps/api/plane/db/models/__init__.py`. Implement canonical definitions in [data-model.md](data-model.md) for `Provider repository.provider`, `Provider repository.canonical host identity`, `Provider repository.stable remote repository ID`, `Provider repository.display path`, `Provider repository.URL`, `Provider repository.default ref`, `Provider repository.visibility`, `Connection.workspace`, `Connection.provider/host`, `Connection.credential kind`, `Connection.account/group or installation identity`, `Connection.connected-by member`, `Connection.personal owner`, `Connection.share grants`, `Connection.destination policy/CA`, `Connection.capability and health status`, `Connection.encrypted credential`, `Connection.webhook secret`, `Connection.key version`, `Connection.authorization attempts`, `Connection.opaque webhook routes`, `Project repository link.workspace`, `Project repository link.project`, `Project repository link.repository`, `Project repository link.connection`, `Project repository link.activation state`, `Project repository link.five nullable project state IDs`, and `Project repository link.legacy source key`. Generate the additive migration under `apps/api/plane/db/migrations/` and regenerate `apps/api/migrations_lockfile.txt` with Django.
- [ ] T009 [P] [US1] Implement GitHub.com App, customer GHES App and GitLab token adapters in `apps/api/plane/utils/git_sync/providers/github.py` and `apps/api/plane/utils/git_sync/providers/gitlab.py`. Discover identity, capabilities and stable delivery support, run independent version and installation/group probes, register GitLab hooks when permitted and supply manual setup otherwise. Browse within grants up to 5,000 results with opaque cursors and truncation.
- [ ] T010 [P] [US1] Implement versioned authenticated encryption in `apps/api/plane/utils/git_sync/credentials.py` and wire instance-admin write-only app/OAuth settings in `apps/api/plane/license/api/views/git_sync.py` and `apps/api/plane/license/urls.py`.
- [ ] T011 [US1] Implement workspace connection management, one-time webhook secret issuance, health transitions and owner-only reauthorization in `apps/api/plane/utils/git_sync/connections.py`. Add GitHub and GitLab personal OAuth start/callback with expiring single-use member/workspace/host-bound state and approved sharing grants in `apps/api/plane/authentication/views/app/git_sync.py` and wire it in `apps/api/plane/authentication/urls.py`.
- [ ] T012 [US1] Implement repository link CRUD with project role and grant checks, deactivation on unlink or disconnect, and workspace defaults resolved by unique state group and normalized name in `apps/api/plane/utils/git_sync/links.py`. Expose connections, probes, browsing, defaults and links via `apps/api/plane/app/views/git_sync_connections.py`, `apps/api/plane/app/serializers/git_sync_connections.py` and `apps/api/plane/app/urls/git_sync.py`, registering with `apps/api/plane/app/urls/__init__.py`. Return per-probe HTTP status where available, timing, classified failures and sanitized excerpts up to 2 KB.
- [ ] T013 [P] [US1] Build workspace connection and profile authorization screens with owner/status, pre-authorization sharing disclosure, GitLab API scope and role guidance, probe details and webhook setup instructions in `apps/web/components/integration/git-sync/connections.tsx`, using `apps/web/services/integrations/git-sync.service.ts` and `apps/web/store/git-sync.store.ts`. Mount workspace controls in the existing settings routes under `apps/web/app/routes/` and profile controls in `apps/web/app/(all)/settings/profile/[profileTabId]/page.tsx`.
- [ ] T014 [P] [US1] Build project repository search, link management and five independent state mappings with workspace defaults in `apps/web/components/integration/git-sync/repository-links.tsx`, including unavailable credentials and truncated results. Mount the controls in the project settings routes under `apps/web/app/routes/`.
- [ ] T015 [P] [US1] Build instance app and OAuth credential configuration in `apps/admin/components/authentication/git-sync-config.tsx` and add its instance settings entry alongside `apps/admin/app/(all)/(dashboard)/authentication/github/page.tsx`.

## Phase 4 — US2 Follow development and automate work-item states (P1)

**Goal** — Project authenticated Git activity into Development and apply eligible state mappings exactly once.

**Independent test** — Seed repository links and deliver a monorepo event, fork merge, draft readiness, CI update and closing push. Verify authorized guest reads, unmapped cross-project references, attribution and replay-safe transitions, including protection of Completed items.

### Tests

- [ ] T016 [P] [US2] Cover shared and per-connection ingress authentication, durable acknowledgement, duplicates, unsupported events, broker outage and delayed deliveries in `apps/api/plane/tests/integration/test_git_sync_ingress.py`.
- [ ] T017 [P] [US2] Cover reference boundaries, ambiguity, edits, independent CI/lifecycle freshness, unlink history, closing keywords, actor resolution and completion guards in `apps/api/plane/tests/unit/git_sync/test_development.py`.
- [ ] T018 [P] [US2] Cover session and public Development contract, guest access, cross-workspace isolation, 20-commit ordering and exactly-once state/activity/notification effects in `apps/api/plane/tests/integration/test_git_sync_development.py`.

### Implementation

- [ ] T019 [US2] Add delivery, attempts, artifact, reference, actor association and shared effect records in `apps/api/plane/db/models/integration/git_sync_events.py` and export them from `apps/api/plane/db/models/__init__.py`. Implement canonical definitions in [data-model.md](data-model.md) for `Delivery and attempt.auth scope`, `Delivery and attempt.provider delivery ID`, `Delivery and attempt.event type`, `Delivery and attempt.repository`, `Delivery and attempt.received time`, `Delivery and attempt.encrypted replay input`, `Delivery and attempt.status`, `Delivery and attempt.retry timing`, `Delivery and attempt.associated link scopes`, `Delivery and attempt.outcomes`, `Delivery and attempt.sanitized errors`, `Development artifact.workspace`, `Development artifact.repository`, `Development artifact.kind`, `Development artifact.native identity`, `Development artifact.authoritative freshness cursor`, `Development artifact.title`, `Development artifact.author`, `Development artifact.timestamp`, `Development artifact.URL`, `Development artifact.draft/lifecycle`, `Development artifact.CI state`, `Work-item reference.workspace`, `Work-item reference.issue`, `Work-item reference.artifact`, `Work-item reference.source fields`, `Work-item reference.closing intent`, `Work-item reference.preserved references`, `Effect and provider operation.durable unique key`, `Effect and provider operation.outcomes`, `Effect and provider operation.provider result identity`, `Actor association.personal connection host/account IDs`, `Actor association.workspace bot`, `Actor association.resolved actor`, and `Actor association.origin`. Generate the additive migration in `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`.
- [ ] T020 [US2] Implement shared GitHub and opaque connection webhooks in `apps/api/plane/web/views.py` and `apps/api/plane/web/urls.py`. Verify original-body signatures or configured GitLab signed/token authentication, match scope, persist encrypted delivery and pending work atomically, record ignored authenticated events, return 202 after commit and return a retryable error on persistence failure.
- [ ] T021 [US2] Add post-commit dispatch, leased work recovery, bounded retries and periodic sweeping via `apps/api/plane/bgtasks/git_sync_task.py`, `apps/api/plane/celery.py` and `apps/api/plane/settings/common.py`. Recheck current authorization before processing and expire replay input at 30 days.
- [ ] T022 [US2] Normalize branch, PR/MR, push and CI events, enforce repository entitlement and workspace fan-out, apply facet freshness and refresh ambiguous provider state in `apps/api/plane/utils/git_sync/events.py`. Resolve live issue references case-insensitively with identifier boundaries and closing intent, recompute edits, preserve unlinked history, and schedule 90-day unreferenced commit cleanup in `apps/api/plane/utils/git_sync/references.py`.
- [ ] T023 [US2] Apply opened, readiness, branch, merge and unmerged close mappings, including closing references on default-branch pushes, via `apps/api/plane/utils/git_sync/automation.py`. Evaluate once per logical event/item across ingress scopes, require an active mapped link, lock issue and effect together, skip no-ops and moves outside Completed, and reuse issue mutation, activity, cycle and notification paths with durable deduplication and artifact provenance. Resolve the actor by host/account, verified unique member email or scoped workspace bot.
- [ ] T024 [US2] Expose Development via existing issue view rules in `apps/api/plane/app/views/git_sync_development.py`, `apps/api/plane/app/urls/git_sync.py`, `apps/api/plane/api/views/git_sync_development.py` and `apps/api/plane/api/urls/git_sync.py`. Return provider links, draft indicators, CI and 20 newest commits with a stable tie-breaker. Apply public token scope and mount routes in the existing URL registries.
- [ ] T025 [US2] Integrate the Development panel into work-item detail in `apps/web/components/issues/git-sync/development.tsx` and fetch scoped data using `apps/web/services/integrations/git-sync.service.ts`.

## Phase 5 — US3 Read work-item context in the code host (P2)

**Goal** — Maintain one managed comment per PR/MR with current, explicitly approved details.

**Independent test** — Approve an item for the repository audience, reference it alongside a restricted item on a fork, update the PR and item state, and verify one comment with only approved fields. Remove the last reference and disable summaries.

### Tests

- [ ] T026 [P] [US3] Test settings and approval permissions, comment refresh, removal of prior details and disablement in `apps/api/plane/tests/integration/test_git_sync_summaries.py`.
- [ ] T027 [P] [US3] Test audience decisions, Markdown escaping, six-field rendering, long-list fallback, coalescing and uncertain-write reconciliation in `apps/api/plane/tests/unit/git_sync/test_summaries.py`.

### Implementation

- [ ] T028 [US3] Add summary and approval records in `apps/api/plane/db/models/integration/git_sync_publication.py` and export them from `apps/api/plane/db/models/__init__.py`. Implement canonical definitions in [data-model.md](data-model.md) for `Managed summary.provider repository/PR or MR identity`, `Managed summary.owner link`, `Managed summary.remote comment ID`, `Managed summary.publishable reference dependencies`, `Managed summary.content digest`, `Managed summary.due time`, `Managed summary.revision`, `Publication approval.workspace`, `Publication approval.issue`, `Publication approval.repository`, `Publication approval.audience`, `Publication approval.approving admin`, and `Publication approval.revisions`. Generate the migration under `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`.
- [ ] T029 [US3] Implement the workspace summary switch (enabled by default subject to approval), explicit approval/revocation including public and fork audiences, and current eligibility checks in `apps/api/plane/utils/git_sync/publication.py` and `apps/api/plane/app/views/git_sync_settings.py`. Wire settings routes in `apps/api/plane/app/urls/git_sync.py` and build controls in `apps/web/components/integration/git-sync/publication.tsx`.
- [ ] T030 [US3] Enqueue revision-aware refreshes on reference edits, approval changes and issue state changes. Serialize per PR/MR, coalesce for five seconds, recheck eligibility at render and write, and render identifier, title, state, priority, assignees and Plane link with neutral empty content and collapsible lists beyond ten items when supported. Implement in `apps/api/plane/utils/git_sync/summaries.py` and wire the worker in `apps/api/plane/bgtasks/git_sync_task.py`.
- [ ] T031 [US3] Implement provider comment create, edit, cleanup and lookup in `apps/api/plane/utils/git_sync/providers/comments.py`. Retain an authorized owner or choose the earliest eligible link, reconcile uncertain results before retrying, and report blocked cleanup while suppressing duplicate comments.

## Phase 6 — US4 Start Git work from an item (P2)

**Goal** — Let item editors create a branch and draft PR/MR using an authorized repository link.

**Independent test** — Create `web-123-fix-login-redirect` from the default branch, push a change and open a draft against the default branch with WEB-123 in the title. Exercise multiple candidates, a branch conflict and revoked write permissions.

### Tests

- [ ] T032 [P] [US4] Test the operations contract, item edit/repository write checks, conflict responses and operation status in `apps/api/plane/tests/integration/test_git_sync_operations.py`.
- [ ] T033 [P] [US4] Test branch naming, draft targets, missing changes, missing default refs, operation key conflicts and reconciliation after uncertain writes in `apps/api/plane/tests/unit/git_sync/test_operations.py`.

### Implementation

- [ ] T034 [US4] Implement branch and draft operations in `apps/api/plane/utils/git_sync/operations.py` and provider writes in `apps/api/plane/utils/git_sync/providers/operations.py`. Revalidate selected active link and write grants, resolve default and source refs, use durable operation keys and reconcile remote identity before safe retry. Surface ambiguity and actionable failures.
- [ ] T035 [US4] Expose operation submission and status via `apps/api/plane/app/views/git_sync_operations.py` and `apps/api/plane/app/urls/git_sync.py`, and dispatch through `apps/api/plane/bgtasks/git_sync_task.py`.
- [ ] T036 [US4] Integrate branch and draft actions into Development using `apps/web/components/issues/git-sync/operations.tsx` and `apps/web/components/issues/git-sync/development.tsx`. Auto-select a sole eligible candidate, prompt on ambiguity and show pending, success, provider URL and recovery feedback.

## Phase 7 — US5 Operate Git Sync and migrate legacy links (P2)

**Goal** — Provide scoped diagnostics and replay while retaining legacy links and historical issue-sync data.

**Independent test** — Open settings twice on a legacy workspace, verify one migration with intact history, recover a failed delivery by replay, and compare workspace and project admin log visibility.

### Tests

- [ ] T037 [P] [US5] Cover log/replay and public link list/create contracts with eligible and ineligible credentials, expired deliveries and cross-project redaction in `apps/api/plane/tests/integration/test_git_sync_admin.py`.
- [ ] T038 [P] [US5] Cover legacy source mapping, duplicate-free retry, failure reporting, history preservation and sanitized diagnostic fields in `apps/api/plane/tests/unit/git_sync/test_admin.py`.

### Implementation

- [ ] T039 [US5] Add migration journal and sync log storage in `apps/api/plane/db/models/integration/git_sync_admin.py` and export it from `apps/api/plane/db/models/__init__.py`. Implement canonical definitions in [data-model.md](data-model.md) for `Migration journal and sync log.workspace`, `Migration journal and sync log.source row identity`, `Migration journal and sync log.source-to-destination mapping`, `Migration journal and sync log.status`, `Migration journal and sync log.recoverable error`, `Migration journal and sync log.method`, `Migration journal and sync log.destination`, `Migration journal and sync log.headers`, `Migration journal and sync log.duration`, `Migration journal and sync log.response excerpt`, `Migration journal and sync log.viewer scopes`, and `Migration journal and sync log.legacy issue-sync rows`. Generate the migration under `apps/api/plane/db/migrations/` with `apps/api/migrations_lockfile.txt`.
- [ ] T040 [P] [US5] Adopt legacy integrations and links transactionally by stable source key and retain history reads through 1.17 in `apps/api/plane/utils/git_sync/legacy.py`. Report resumable migration status and failures, and produce a workspace-level reconciliation report in `apps/api/plane/db/management/commands/reconcile_git_sync.py`.
- [ ] T041 [P] [US5] Implement scoped inbound and outbound logging and workspace-admin replay of retained authenticated input in `apps/api/plane/utils/git_sync/diagnostics.py`. Revalidate scope, enqueue a fresh attempt on the same delivery and reuse durable effect keys. Record required inbound and outbound fields, redact per viewer, cap sanitized response excerpts at 2 KB, and attach connection identity to error reporting while excluding raw payload breadcrumbs.
- [ ] T042 [P] [US5] Expose public project link GET/POST with the shared link service, public pagination, rollout and token authorization in `apps/api/plane/api/views/git_sync_links.py`, `apps/api/plane/api/urls/git_sync.py` and `apps/api/plane/api/urls/__init__.py`.
- [ ] T043 [US5] Wire migration on first settings entry and expose log, replay and legacy history using `apps/api/plane/app/views/git_sync_settings.py`, `apps/api/plane/app/views/git_sync_log.py` and `apps/api/plane/app/urls/git_sync.py`. Provide paginated logs, retry results and a read-only legacy migration banner in `apps/web/components/integration/git-sync/sync-log.tsx` and `apps/web/components/integration/git-sync/legacy-history.tsx`.

## Phase 8 — Polish and cross-cutting validation

- [ ] T044 [P] Instrument connection/link counts, referenced PR/MR share, weekly transitions, event-to-panel latency and comment edits per PR/MR in `apps/api/plane/utils/git_sync/metrics.py` and wire their producers.
- [ ] T045 [P] Localize Git Sync routes, forms, accessibility labels and errors using the repository translation workflow in `packages/i18n/src/locales/en/integration.json` and matching locale namespaces. Run `pnpm --filter=@plane/i18n sync:check`.
- [ ] T046 Run the Docker unit and integration suite, `pnpm check`, and the acceptance scenarios in `specs/001-add-git-sync/quickstart.md`. Record setup time, acknowledgement and panel latency, provider throttling, first-attempt branch/draft completion and replay outcomes. Reconcile all 214 affected workspaces before legacy retirement and record gaps against the spec targets.

## Dependencies and execution order

- T001 → T002–T004 in parallel. T005 follows T002, and US1 follows the completed foundation.
- US1 → US2 through the connection, provider and repository-link services. US2 can be verified using seeded links.
- US2 → US3 through current references and normal issue mutations. US3 can be verified using seeded approvals and PR/MR references.
- US1 and US2 → US4 through writable links, durable effects and the Development entry point. US4 can be verified with a seeded item and writable link.
- US1 and US2 → US5 through links, deliveries and effect records. US5 can be verified with seeded legacy rows and a failed delivery.
- US3, US4 and US5 → final validation. Across those phases, serialize model exports, migration generation, shared URL registries and Celery wiring. Complete tests with expected failures before implementing the corresponding behavior.

## Parallel execution examples

| Story | Work that can proceed together |
|---|---|
| US1 | T006 and T007 write separate test suites. After T008, T009 and T010 implement independent infrastructure. After T012, T013–T015 build separate settings surfaces. |
| US2 | T016–T018 exercise ingress, domain rules and Development in separate test files. |
| US3 | T026 and T027 cover the settings contract and summary rules in separate test files. |
| US4 | T032 and T033 cover the operation contract and provider operation behavior in separate test files. |
| US5 | T037 and T038 cover the admin contracts and migration rules in separate test files. After T039, T040–T042 implement separate migration, diagnostics and public API modules. |

## Implementation strategy

1. Complete setup, foundations and US1 for the first demoable checkpoint. Verify private-host setup and independent links to a shared repository.
2. Complete US2 for the full P1 release scope. Verify Development permissions, event processing and automation before broader rollout.
3. Deliver US3, US4 and US5 as independently verified increments. Finish cross-cutting acceptance and legacy reconciliation before retirement.
