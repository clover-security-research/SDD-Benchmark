# Tasks: Plugin Hub

Use [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [contracts/hub.md](contracts/hub.md) and [quickstart.md](quickstart.md). Paths start at the repository root. [P] marks independent work within the indicated batch. Model citations use the record heading and field phrase from [data-model.md](data-model.md). Apply its global tenant, timestamp, identity and revision rules throughout.

## Phase 1 — Setup

- [X] T001 [P] Register pluginHub default off and run make gen-feature-toggles in `pkg/services/featuremgmt/registry.go`
- [X] T002 [P] Define coordinator, target identity, licensing, store, protected signer and confidential transport interfaces with disabled OSS defaults in `pkg/services/pluginhub/providers.go`
- [X] T003 Build deterministic provider fixtures for quickstart accounts, roles, roots, signer, distribution, startup marker and offline targets in `pkg/services/pluginhub/testutil/fleet.go`

## Phase 2 — Foundational prerequisites


- [X] T004 [P] Register independent submit and curate actions alongside existing target install rights in `pkg/services/pluginsintegration/pluginaccesscontrol/accesscontrol.go`
- [X] T005 [P] Register additive account-prefixed policy, stack, internal ID, audit and observation tables via pkg/services/sqlstore/migrations/migrations.go in `pkg/services/sqlstore/migrations/pluginhub.go`
- [X] T006 [P] Cover toggle, license, enrollment, foreign IDs, worker binding, membership and independent roles against the contract in `pkg/services/pluginhub/access_test.go`
- [X] T007 Resolve live Enterprise or Cloud eligibility, ownership before lookups and caches, target rights and revocable automated grants per data-model.md Stack.Stable ID, Stack.authenticated service identity, Stack.destination org, Stack.canonical root including subpath, Stack.consent, Stack.authorization revision in `pkg/services/pluginhub/access.go`
- [X] T008 Implement revisioned admin enrollment, signer seeding callback and disablement barrier for scheduling, claims and commits while retaining managed markers per data-model.md Account policy.Enabled, Account policy.isolated mode, Account policy.active signing handle, Account policy.positive deployment limit, Account policy.revision, Account policy.Child internal IDs in `pkg/services/pluginhub/settings.go`
- [X] T009 Persist sanitized successes and failures plus separate durable measurements per data-model.md Audit and observations.action, Audit and observations.actor or service, Audit and observations.account, Audit and observations.plugin, Audit and observations.version, Audit and observations.stack or account scope, Audit and observations.time, Audit and observations.outcome, Audit and observations.safe reason, Audit and observations.eligibility snapshot, Audit and observations.completion times, Audit and observations.adoption, Audit and observations.unsigned-policy observations in `pkg/services/pluginhub/audit.go`
- [X] T010 Register authenticated /api/plugin-hub routes via pkg/api/api.go with PUT settings, bootstrap capabilities, mutation protection, account cursors, safe contract errors (404, 403, 409, 422) and body redaction in `pkg/api/pluginhub.go`
- [X] T011 Bind providers, authorization and lifecycle through Wire, run make gen-go and verify disabled startup in `pkg/server/wire.go`

## Phase 3 — User Story 1 — Publish and review a private build · MVP (P1)

**Independent test** — Submit two versions as author. Verify first submission, predecessor diff, denied submit-only approval and account-wide curator attribution.

### Contract and acceptance tests

- [X] T012 [P] [US1] Exercise settings, submissions, catalog list/detail, approve and revoke including foreign IDs, stale decisions and replay in `pkg/api/pluginhub_catalog_test.go`
- [X] T013 [P] [US1] Cover all three plugin types, legacy signing, altered versions, first review, predecessor changes and atomic outbox failure in `pkg/services/pluginhub/review_test.go`
- [X] T014 [P] [US1] Check accessible escaped inventory, origin badges, capabilities and curator decisions with React Testing Library in `public/app/features/plugins/admin/hub/Review.test.tsx`

### Implementation

- [X] T015 [US1] Add registered trust, source, release, review and transactional outbox tables and fingerprint indexes in `pkg/services/sqlstore/migrations/pluginhub_catalog.go`
- [X] T016 [US1] Seed enrollment and resolve scoped signing and verification material per data-model.md Authority.Fingerprint, Authority.public key, Authority.class, Authority.status, Authority.validity and rotation timestamps in `pkg/services/pluginhub/trust.go`
- [X] T017 [US1] Bind immutable distribution descriptors and default-deny isolated access per data-model.md Source.Stable ID, Source.class, Source.canonical origin, Source.path prefix, Source.allowed network destinations, Source.local flag, Source.revision, Source.enabled state in `pkg/services/pluginhub/source.go`
- [X] T018 [US1] Stream bounded archives without execution, reject unsafe paths, duplicate normalized entries, links, special files and expansion excess, verify complete regular-file inventory excluding MANIFEST.txt in `pkg/plugins/manager/hub_archive.go`
- [X] T019 [US1] Derive canonical authenticated snapshots and enforce immutable replay per data-model.md Release.Unique source, Release.plugin ID, Release.SemVer, Release.Type, Release.publisher, Release.compatibility, Release.signature class, Release.signed manifest, Release.signer, Release.covered roots, Release.canonical permissions, Release.platform variants, Release.reviewed URLs, Release.archive digests, Release.file and asset maps, Release.optional template ID, Release.review digest in `pkg/services/pluginhub/release.go`
- [X] T020 [US1] Authorize private uploads, sign MANIFEST.txt for registered roots using protected handles, store privately and independently verify stored bytes before accepting in `pkg/services/pluginhub/submission.go`
- [X] T021 [US1] Implement lineage diffs including assets and settings, digest-checked transitions, audit and atomic approval event with eligibility snapshot per data-model.md Review.Release, Review.digest, Review.predecessor, Review.submitter, Review.decision actor, Review.time, Review.state, Review.revision in `pkg/services/pluginhub/review.go`
- [X] T022 [US1] Wire multipart submissions, scoped catalog reads, approve and revoke with contract DTOs and statuses in `pkg/api/pluginhub_catalog.go`
- [X] T023 [US1] Implement typed RTK Query catalog, settings and decision calls with scoped cache invalidation in `public/app/features/plugins/admin/hub/api.ts`
- [X] T024 [US1] Gate Hub routes and navigation while exposing eligible admin enrollment through hub/Settings.tsx in `public/app/features/plugins/admin/routes.tsx`
- [X] T025 [US1] Build localized accessible catalog, private upload and legacy signing, review diff and decision controls using useStyles2 and server capabilities in `public/app/features/plugins/admin/hub/Review.tsx`

## Phase 4 — User Story 2 — Install a trusted plugin (P1)

**Independent test** — Install approved public and private fixtures on A1 only and open a dashboard. Foreign IDs disclose nothing and invalid builds never trigger startup.

### Contract and acceptance tests

- [X] T026 [P] [US2] Cover public references, target install, status and retry responses, action checks and mismatched idempotency replay in `pkg/api/pluginhub_install_test.go`
- [X] T027 [P] [US2] Exercise quickstart 7 on install and restart with seeded policy and pin fixtures including cached assets, internal IDs, unsigned exceptions and unmanaged regression in `pkg/plugins/manager/hub_test.go`
- [X] T028 [P] [US2] Use synctest for lease loss, stale completion and retries plus TestIntegration cases for replica contention and journal interruption in `pkg/services/pluginhub/worker_test.go`
- [X] T029 [P] [US2] Automate quickstart 1–2 including same-ID origins, dashboard use and foreign access in `e2e-playwright/plugin-catalog-suite/hub-install.spec.ts`

### Implementation

- [X] T030 [US2] Register slot, job, request replay, due-work index and target journal tables in `pkg/services/sqlstore/migrations/pluginhub_work.go`
- [X] T031 [US2] Check scheme, exact origin, path and resolved destination before each dial including redirects, retries and prefetch, bind checked addresses and disable ambient proxies in `pkg/services/pluginhub/transport.go`
- [X] T032 [US2] Adapt pkg/plugins/repo through restricted transport for unapproved listings and server-resolved public submissions, authenticate Grafana keys, variants and assets without rehosting in `pkg/services/pluginhub/public.go`
- [X] T033 [US2] Enforce approval, explicit origin choice, local conflicts and scoped command replay per data-model.md Installation.Unique stack and plugin ID, Installation.bound source, Installation.installed and desired release, Installation.optional pin, Installation.generation, Installation.status, Installation.safe error, Installation.owned data source UID, Installation.last applied settings revision in `pkg/services/pluginhub/install.go`
- [X] T034 [US2] Implement transactional capacity and slot claims, deduplication, renewal, fencing, reclaim, bounded retry and cancellation per data-model.md Deployment.Unique stack, Deployment.release, Deployment.desired generation, Deployment.cause, Deployment.actor, Deployment.grant, Deployment.approval time, Deployment.attempt, Deployment.next retry, Deployment.lease owner, Deployment.expiry, Deployment.fencing token, Deployment.outcome in `pkg/services/pluginhub/queue.go`
- [X] T035 [US2] Inject policy before discovery, registration, reload, cache and asset serving, verify named signer, class, manifest, identity, version, checksums, root and release digest before unsigned allowances in `pkg/plugins/manager/hub_policy.go`
- [X] T036 [US2] Bind live policy, deny unavailable authority and revoked loads, flag running copies and guard managed slots against legacy install, sync and update in `pkg/services/pluginsintegration/hub.go`
- [X] T037 [US2] Authenticate target pull, renewal, commit and completion, stage reviewed variants and verified media outside discovery and serialize final contract checks with policy changes under a commit lease in `pkg/services/pluginhub/worker.go`
- [X] T038 [US2] Journal paths, protected configuration and generation under slot lock, publish after healthy startup and readback, restore eligible predecessors before serving, reconcile lost acknowledgments and clean staging in `pkg/services/pluginhub/recovery.go`
- [X] T039 [US2] Connect public catalog resolution, install, deployments and retry to audited services and register worker lifecycle via pkg/server/wire.go then regenerate Wire in `pkg/api/pluginhub_install.go`
- [X] T040 [US2] Extend hub/api.ts for source-qualified public selection, one-action install, accessible progress, safe failures, retry and revoked warnings in `public/app/features/plugins/admin/hub/Install.tsx`

## Phase 5 — User Story 5 — Govern trust in an isolated fleet (P1)

**Independent test** — Record browser and server traffic through local publication and install. Require zero external attempts and reject old cached builds after retirement while accepting the new key.

### Contract and acceptance tests

- [X] T041 [P] [US5] Check GET trust and PUT trust kinds for admin scope, revision conflicts, impacted versions and signer handle secrecy in `pkg/api/pluginhub_trust_test.go`
- [X] T042 [P] [US5] Automate quickstart 6 through installation with denied networking, request capture, rotation overlap, immediate distrust and off-source prefetch in `e2e-playwright/plugin-catalog-suite/hub-isolated.spec.ts`

### Implementation

- [X] T043 [US5] Implement source and internal ID administration, authenticated connected Grafana key sync, rotation impact, overlap, retirement and immediate policy invalidation in `pkg/services/pluginhub/trust_admin.go`
- [X] T044 [US5] Expose revisioned trust operations with fingerprint and affected release projections in `pkg/api/pluginhub_trust.go`
- [X] T045 [US5] Enforce local allowlists across providers, distribution, signing, keys, background checks and telemetry including mode changes and pending work in `pkg/services/pluginhub/isolation.go`
- [X] T046 [US5] Suppress isolated remote catalog, CDN, preload, tracking and update requests across admin entry points and serve only verified local media in `public/app/features/plugins/admin/api.ts`
- [X] T047 [US5] Add admin source, internal ID, isolation and key lifecycle controls with impact confirmation and server capabilities in `public/app/features/plugins/admin/hub/Trust.tsx`

## Phase 6 — User Story 3 — Provision a fleet with shared settings (P2)

**Independent test** — Approve with A2 offline, query on A1, retry A2 twice and verify one connection each, none on A3, matching safe previews and no sentinel disclosure.

### Contract and acceptance tests

- [X] T048 [P] [US3] Test consent, write-only submission, safe reads, replacement revision conflicts and grant-bound secret delivery in `pkg/api/pluginhub_template_test.go`
- [X] T049 [P] [US3] Exercise seven targets and two replicas under TestIntegration, capacity changes, offline retry, missing secrets, override conflicts and rollback in `pkg/services/pluginhub/fleet_test.go`
- [X] T050 [P] [US3] Automate quickstart 3 including query access, sentinel checks across Redux and diagnostics, and repeat under isolation in `e2e-playwright/plugin-catalog-suite/hub-provision.spec.ts`

### Implementation

- [X] T051 [US3] Register template and owned configuration revision storage in `pkg/services/sqlstore/migrations/pluginhub_templates.go`
- [X] T052 [US3] Validate and bind versioned Secrets Manager inputs to review digest and safe previews per data-model.md Template.Data sources only, Template.Validated destination, Template.auth mode, Template.allowlisted public defaults, Template.required secret names, Template.account-namespaced immutable secret refs in `pkg/services/pluginhub/template.go`
- [X] T053 [US3] Persist revisioned consent and consume approval outbox snapshots for consenting targets, selecting highest compatible stable initial releases and respecting conflicting origins and pins in `pkg/services/pluginhub/fleet.go`
- [X] T054 [US3] Resolve secrets over confidential transport for approved grant and connection only, apply via data source service with owned UID, preserve overrides, reject unsafe merges, verify readback and recover or clean unused versions in `pkg/services/pluginhub/configure.go`
- [X] T055 [US3] Bind consent, multipart secret writes, identical preview DTOs and revision-specific replacement consent to submission and install in `pkg/api/pluginhub_template.go`
- [X] T056 [US3] Add transient direct credential submission outside Redux, safe pre/post previews, replacement choice, stack consent and per-target progress in `public/app/features/plugins/admin/hub/Template.tsx`

## Phase 7 — User Story 4 — Control updates per stack (P2)

**Independent test** — Pin A1 and advance A2 through a minor release. Reject automatic major upgrades, catch up on unpin and retain the prior eligible version on failure.

### Contract and acceptance tests

- [X] T057 [P] [US4] Test PUT and DELETE pins, target rights, approved same-source selection, revisions and returned desired state in `pkg/api/pluginhub_pins_test.go`
- [X] T058 [P] [US4] Use synctest for hourly and event reconciliation, manual enrollment, prereleases, major boundaries, supersession and mid-transfer grant, pin or approval changes in `pkg/services/pluginhub/updates_test.go`
- [X] T059 [P] [US4] Automate quickstart 4 and repeat quickstart 7 on update with configuration recovery in `e2e-playwright/plugin-catalog-suite/hub-updates.spec.ts`

### Implementation

- [X] T060 [US4] Snapshot eligible updates at approval and reconcile hourly and on approval, retry or unpin for managed installs independent of initial consent, selecting higher compatible stable same-major releases in `pkg/services/pluginhub/updates.go`
- [X] T061 [US4] Serialize audited pin and unpin with desired generation changes, cancel stale jobs and recheck pins, grants, trust and revocation at activation in `pkg/services/pluginhub/pins.go`
- [X] T062 [US4] Wire revisioned pin routes and explicit major install selection, register reconciliation lifecycle in pkg/server/wire.go and run make gen-go in `pkg/api/pluginhub_pins.go`
- [X] T063 [US4] Add stack pin, unpin, catch-up status and explicit major controls with scoped RTK Query refresh in `public/app/features/plugins/admin/hub/Updates.tsx`

## Phase 8 — Polish and cross-cutting concerns

- [X] T064 [P] Verify admin-only scoped GET reports and quickstart 5 fixture counts, incomplete durations, cancellations and coverage in `pkg/api/pluginhub_reports_test.go`
- [X] T065 [P] Follow docs/AGENTS.md and document enrollment, signing, review, isolation, provisioning, retry, recovery, annual rotation, pins and safe rollback in `docs/sources/administration/plugin-management/plugin-hub.md`
- [X] T066 Aggregate publication, approval, install, pin coverage and SC-001–004 per data-model.md observations including outstanding ages, exclusions, paired cohorts and local-only isolation in `pkg/services/pluginhub/reports.go`
- [X] T067 Serve scoped reports and connect a local reporting dashboard in public/app/features/plugins/admin/hub/Reports.tsx in `pkg/api/pluginhub_reports.go`
- [X] T068 Verify accessible dashboard and restricted controls, run make i18n-extract and frontend checks for public/app/features/plugins/admin in `public/app/features/plugins/admin/hub/Reports.test.tsx`
- [X] T069 Run documented Go, SQL matrix, Jest and Playwright checks across all seven scenarios and record SC-006 and restore results in `specs/001-plugin-hub/quickstart.md`
- [X] T070 Record provider readiness, security review, six-admin SC-005 preview results and phased Enterprise then Cloud gates with day-90 measurement owners and outstanding evidence in `specs/001-plugin-hub/quickstart.md`

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US5 → US3 → US4 → Polish.

This is the recommended delivery order. US5 precedes the P2 stories because isolation is P1. US5 and US3 both build on US2. US3 needs US5 for its isolated query run. US4 uses US2 activation and US3 reconciliation and configuration recovery. Seed approved entries, prior installations and policy through fixtures to test each story independently. Keep isolation unavailable until both server and browser restrictions are wired.

Write each phase's tests first, confirm the expected failures, then implement storage, services, API and UI in order. Run the matching quickstart scenarios before moving on. Register each migration and connect new services to Wire as introduced. Keep backend and frontend changes in separate reviews.

## Parallel execution examples

| Work | Independent tasks |
|---|---|
| Setup and foundation | T001 with T002, then T004–T006 after T003 |
| US1 | T012–T014 cover HTTP, review logic and UI |
| US2 | T026–T029 cover API, loader, worker and browser |
| US5 | T041 and T042 cover administration and isolated traffic |
| US3 | T048–T050 cover credentials, fleet and query journeys |
| US4 | T057–T059 cover pin routes, scheduling and recovery |
| Polish | T064 and T065 cover reporting tests and operator guidance |

## Implementation strategy

Deliver T001–T025 as the publication and review MVP behind the disabled toggle. Verify that a review decision persists without activating any build. Add trusted installation, isolated operation, shared provisioning and controlled updates incrementally. Keep production enablement gated on provider integration and the rollout evidence in plan.md. Record unavailable external evidence as pending.

## Implementation verification notes

T029, T042, T050 and T059 use the plugin catalog suite's existing `tests/` directory and share `hub-fleet.spec.ts` for the live deployment journey. T069 records the local checks run across the seven scenarios. The live test skipped without a licensed disposable fleet. Production SC-006, a full restore drill and partner evidence remain pending release gates as detailed in [quickstart.md](quickstart.md).
