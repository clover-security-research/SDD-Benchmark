---
description: "Dependency-ordered implementation tasks for Gitea Apps"
---

# Tasks: Gitea Apps

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [interfaces](contracts/apps.md) and [validation guide](quickstart.md).

Paths start at the repository root. Create missing files. Each [P] task can run alongside the indicated peer once its prerequisites pass. Use the contract's response codes, pagination, secret handling and Swagger annotations for every endpoint. Wire each browser route in `routers/web/web.go` and each REST group in `routers/api/v1/api.go` as its handlers land. Serialize edits to shared routers and `options/locale/locale_en-US.json`. Use localized “bot account” throughout.

## Phase 1: Setup

**Goal** Confirm existing integration points and toolchain.

**Independent check** Identify the next v29 migration and verify the baseline build.

- [ ] T001 [P] Run make help and make build with the versions in go.mod and package.json after reading the five guides listed in AGENTS.md.
- [ ] T002 [P] Trace the decisions in specs/001-add-gitea-apps/research.md against models/auth/oauth2.go, services/webhook/notifier.go and modelmigration/migrations.go and reserve the next migration number.

## Phase 2: Foundational prerequisites

**Goal** Establish shared gates, persistence and identity before exposing Apps.

**Independent check** Load defaults and overrides and compare fresh and upgraded schemas with existing OAuth clients intact.

- [ ] T003 [P] Load and validate all six contract settings in modules/setting/apps.go, document them in custom/conf/app.example.ini and prepare matching external cheat sheet text.
- [ ] T004 [P] Register the complete data-model.md table set for fresh installs in models/apps/schema.go and extend models/webhook/hooktask.go for delivery context, using generated IDs, UTC times and existing foreign IDs.
- [ ] T005 Add the matching additive upgrade in modelmigration/v29/v370.go and modelmigration/migrations.go with unique constraints, bidirectional coverage, digest and deadline indexes.
- [ ] T006 Implement transactional sanitized audit writes in models/apps/audit.go for every FR-022 mutation, excluding bodies and credentials per data-model.md `Audit.actor identity and kind`, `Audit.timestamp`, `Audit.action`, `Audit.target`, `Audit.installation`, `Audit.sanitized changed fields`, `Audit.issuance repository count`, `Audit.permissions`.
- [ ] T007 Define a typed principal and central enabled-state guard in services/auth/apps.go and services/context/apps.go for routes, credentials and workers, preserving independent OAuth2.
- [ ] T008 Define shared permission validation and operation levels in services/apps/permissions.go using FR-003 and data-model.md `Installation token.permission snapshot`.

## Phase 3: User Story 1 - Register an identifiable integration (P1, MVP)

**Goal** Support manual registration and key management without installation.

**Independent check** Register under both owner types, check seats and one-time credentials, rotate two keys and verify deleted proofs fail.

- [ ] T009 [P] [US1] Exercise personal and organization CRUD and key contracts, owner checks, creation switches and one-time responses in tests/integration/apps_registration_test.go.
- [ ] T010 [P] [US1] Cover concurrent quota, slug, bot and third-key conflicts with rollback in services/apps/registration_test.go.
- [ ] T011 [P] [US1] Cover issuer, fingerprint, signature, algorithm, deletion and clock boundaries in services/auth/apps_proof_test.go.
- [ ] T012 [US1] Reserve historical bot identities in models/user/apps.go and block login, independent credentials and seat counting in services/auth/apps_bot.go and models/user/user.go per data-model.md `Bot.UserTypeBot`, `Bot.name`.
- [ ] T013 [US1] Implement shared field validation, owner locking, capacity checks and atomic audited creation with managed OAuth client, hashed secret and encrypted hook secret in services/apps/registration.go and models/apps/app.go per data-model.md `App.owner ID`, `App.slug`, `App.name`, `App.homepage`, `App.description`, `App.public flag`, `App.ordered callbacks`, `App.bot ID`, `App.OAuth client ID`, `App.hook ID`, `App.permission map`, `App.event set`, `App.revision`, `App.credential generation`.
- [ ] T014 [US1] Normalize uploads and linked logos through modules/avatar/apps.go and services/apps/logo.go, enforcing FR-006 total budget, redirect and connection policy, safe diagnostics and atomic local replacement per data-model.md `App.logo object key`.
- [ ] T015 [US1] Implement audited locked RSA generation, one-time private export, listing and immediate removal in services/apps/keys.go and models/apps/key.go per data-model.md `Key.app ID`, `Key.public RSA key`, `Key.SHA-256 fingerprint`, `Key.creation time`.
- [ ] T016 [US1] Verify contract JWTs with jwt/v5 in services/auth/apps_proof.go and restrict proofs to own-app routes including GET /app in routers/api/v1/apps/identity.go.
- [ ] T017 [US1] Implement owner-only read, update and deletion with stable slug, client and key cleanup and inert bot retention in services/apps/registration.go.
- [ ] T018 [US1] Expose personal and organization app and key operations with DTOs in modules/structs/apps.go and routers/api/v1/apps/registration.go.
- [ ] T019 [US1] Build shared owner settings, local logo display, credential reveal and fingerprint controls in routers/web/apps/registration.go and templates/apps/registration.tmpl.

## Phase 4: User Story 2 - Approve and run scoped automation (P1)

**Goal** Authorize selected resources consistently across clients.

**Independent check** Install on alpha and beta, narrow to alpha and publish as the bot. Deny beta and gamma, then verify new repositories in a second all-mode account.

- [ ] T020 [P] [US2] Cover discovery, organization installation, proof isolation, issuance, effective lists, revocation, expiry and invalid or empty subsets in tests/integration/apps_installation_test.go.
- [ ] T021 [P] [US2] Exercise REST, Git HTTP, LFS and registry scope, branch restrictions and bot authorship in tests/integration/apps_protocols_test.go.
- [ ] T022 [P] [US2] Cover request, review, explicit selection and callback in tests/e2e/apps.test.ts.
- [ ] T023 [US2] Persist admin requests without access and notify owners in services/apps/request.go and services/notify/apps.go per data-model.md `Request.requester`, `Request.repository`, `Request.app`, `Request.account`, `Request.pending/resolved state`.
- [ ] T024 [US2] Implement transactional owner approval, private visibility, request resolution and audited coverage in models/apps/installation.go and services/apps/install.go per data-model.md `Installation.app`, `Installation.account`, `Installation.installer`, `Installation.mode`, `Installation.local suspension time`, `Installation.generation`, `Installation.creation time` per data-model.md `Selection.installation`, `Selection.repository`.
- [ ] T025 [US2] Build public directory, direct review, readable permissions and events, explicit confirmation and first callback return in routers/web/apps/install.go and templates/apps/install.tmpl.
- [ ] T026 [US2] Show covering installations and request action in templates/repo/settings/apps.tmpl and routers/web/repo/apps.go.
- [ ] T027 [US2] Serialize issuance against mutations, validate complete subsets, snapshot via set operations and audit issuance in services/apps/token.go and models/apps/token.go per data-model.md `Installation token.digest`, `Installation token.installation`, `Installation token.app generation`, `Installation token.installation generation`, `Installation token.permission snapshot`, `Installation token.expiry`, `Installation token.revocation time`, `Token repository.token` and `Token repository.repository`.
- [ ] T028 [US2] Implement live scope checks in services/apps/access.go and models/perm/access/apps.go per data-model.md `Live decision.current coverage` and `Live decision.token repository membership`, filtering before counts and denying unmapped operations including public reads.
- [ ] T029 [US2] Register proof and bot authentication before generic handlers in routers/api/v1/api.go, routers/web/web.go and routers/api/packages/api.go and propagate the principal through services/auth/apps.go.
- [ ] T030 [US2] Expose own-installation discovery, minting, effective repository list, self-revocation and organization list/create/detail in routers/api/v1/apps/installations.go.
- [ ] T031 [US2] Map REST operations to units and target resources in routers/api/v1/apps/access.go and routers/api/v1/api.go and bind installation publications to the bot.
- [ ] T032 [US2] Carry identity and live contents checks through routers/web/githttp.go, routers/private/hook_pre_receive.go and services/lfs/apps.go including derived transfer expiry.
- [ ] T033 [US2] Bind registry tickets to parent credentials and enforce linked package scope on each operation in routers/api/packages/api.go and services/packages/apps.go.
- [ ] T034 [US2] Limit push, merge and bypass choices to installed bots and enforce branch rules after scope in routers/web/repo/setting/apps.go and services/pull/check.go.

## Phase 5: User Story 3 - Stop or change access (P1)

**Goal** Make owner and administrator changes effective immediately.

**Independent check** Suspend one customer during a job, then suspend globally. Verify isolation, independent restoration, permanent old-token denial and new IDs after reinstall.

- [ ] T035 [P] [US3] Cover organization selection, suspension, restoration and uninstall contracts across two accounts and all protocols in tests/integration/apps_controls_test.go.
- [ ] T036 [P] [US3] Cover transfer, deletion, empty selection, snapshot edits and owner notifications in services/apps/controls_test.go.
- [ ] T037 [US3] Replace selection atomically and permanently prune snapshot links on removal, transfer or deletion including all-mode transitions in services/apps/selection.go and services/repository/apps.go.
- [ ] T038 [US3] Implement audited independent suspension and restoration, uninstall and registration deletion cascades in services/apps/controls.go, capturing lifecycle records before removal per data-model.md `App.global suspension time`, `App.credential generation` per data-model.md `Installation.local suspension time`, `Installation.generation`.
- [ ] T039 [US3] Expose organization PATCH, suspension and deletion in routers/api/v1/apps/installations.go and owner controls for both account types in routers/web/apps/manage.go and templates/apps/manage.tmpl.
- [ ] T040 [US3] Add site-admin-only counts and global actions in routers/web/admin/apps.go and templates/admin/apps.tmpl.
- [ ] T041 [US3] Persist configuration differences, show Updated lines and send before/after in-app and email notices to every installation owner without reapproval in services/apps/registration.go, services/notify/apps.go, services/mailer/apps.go and templates/apps/manage.tmpl per data-model.md `App.revision`, `App.previous configuration diff`.

## Phase 6: User Story 4 - Receive events and report checks (P2)

**Goal** Deliver eligible signed events and enforce required results.

**Independent check** Compare selected and excluded pushes, retry through suspension and verify only successful current-head statuses and checks unblock merge.

- [ ] T042 [P] [US4] Verify exact signatures, deduplication, membership filtering, mandatory notices, retry timing, suspension and replay in services/webhook/apps_test.go.
- [ ] T043 [P] [US4] Cover check creation, update ownership, commit listing, status spoof prevention and protected merges in tests/integration/apps_checks_test.go.
- [ ] T044 [US4] Implement transactional lifecycle capture for creation, deletion, suspension and repository deltas in services/apps/lifecycle.go and persist post-commit dispatch work in models/webhook/hooktask.go per data-model.md `Hook and task.installation/account snapshot`, `Hook and task.repository ID`, `Hook and task.lifecycle flag` and `Hook and task.payload`.
- [ ] T045 [US4] Fan out every contracted event once per eligible installation in services/webhook/notifier.go with installation envelope per data-model.md `Hook and task.destination`, `Hook and task.secret`, `Hook and task.enabled flag`, `Hook and task.event set`, `Hook and task.source event ID` and `Hook and task.installation`.
- [ ] T046 [US4] Recheck live eligibility before every send, honor lifecycle exceptions and global disablement, sign exact bytes, schedule research.md retries and purge terminal deletion secrets in services/webhook/deliver.go per data-model.md `Hook and task.attempt number`, `Hook and task.next attempt` and `Hook and task.outcome`.
- [ ] T047 [US4] Expose owner-only Recent deliveries and revalidated replay in routers/web/apps/deliveries.go and templates/apps/deliveries.tmpl per data-model.md `Hook and task.replay parent`.
- [ ] T048 [US4] Implement originating-app transitions and one event per change in models/apps/check.go and services/apps/check.go per data-model.md `Check run.app`, `Check run.repository`, `Check run.head SHA`, `Check run.name`, `Check run.state`, `Check run.conclusion` and `Check run.timestamps`.
- [ ] T049 [US4] Expose three check routes and scoped status publishing in routers/api/v1/repo/apps.go and modules/structs/apps_checks.go.
- [ ] T050 [US4] Reserve app contexts against ordinary status writes and integrate latest head results with admin requirements in models/git/commit_status.go, templates/repo/settings/protected_branch.tmpl and services/pull/check.go.

## Phase 7: User Story 5 - Publish as the engineer (P2)

**Goal** Intersect user and installation rights and preserve authorship.

**Independent check** Consent with writable alpha, readable beta and uncovered gamma. Verify visibility, write limits, refresh, revocation and historical via labels.

- [ ] T051 [P] [US5] Cover consent refusal, callback matching, exchange, rotation, revocation and delegated repository contract in tests/integration/apps_oauth_test.go.
- [ ] T052 [P] [US5] Verify all five publication types, suspension, grant deletion and historical display in tests/integration/apps_attribution_test.go.
- [ ] T053 [US5] Extend managed grants and atomic renewal in models/auth/oauth2.go and services/apps/delegation.go per data-model.md `Delegation.linked OAuth grant`, `Delegation.user`, `Delegation.access expiry`, `Delegation.rotating refresh digest`, `Delegation.30-day expiry`.
- [ ] T054 [US5] Integrate first-use consent, refusal, authenticated code exchange and settings revocation in routers/web/auth/oauth2_provider.go and templates/user/settings/applications.tmpl.
- [ ] T055 [US5] Enforce live user and installation intersection across all adapters in services/auth/apps.go and services/apps/access.go and expose delegated repository listing in routers/api/v1/apps/installations.go.
- [ ] T056 [US5] Capture durable publication identity for API commits, issues, comments, releases and reviews in models/apps/attribution.go and services/apps/attribution.go and wire their creation paths in routers/api/v1/repo/{file,issue,issue_comment,release,pull}.go per data-model.md `Attribution.actor`, `Attribution.app ID`, `Attribution.display name`, `Attribution.publication type`, `Attribution.object ID`, `Attribution.repository`, `Attribution.SHA`.
- [ ] T057 [US5] Render user via app in templates/shared/apps_attribution.tmpl and integrate into templates/repo/commit_page.tmpl, templates/repo/issue/view_content.tmpl and templates/repo/release/list.tmpl including comments and reviews.

## Phase 8: User Story 6 - Register from a manifest (P2)

**Goal** Reuse registration for a single reviewed handoff.

**Independent check** Submit for either owner, confirm once and race two exchanges. Only one returns credentials. Cancelled and expired attempts return none.

- [ ] T058 [P] [US6] Cover both form routes, session binding, cancellation, expiry and concurrent conversion contract in tests/integration/apps_manifest_test.go.
- [ ] T059 [P] [US6] Exercise FR-006 redirects, allowed internal hosts, byte and time budgets, corrupt images, redaction and offline rendering in services/apps/logo_test.go.
- [ ] T060 [US6] Stage validated settings and logo with derived slug in services/apps/manifest.go and models/apps/preview.go per data-model.md `Preview.session-bound nonce`, `Preview.owner`, `Preview.validated manifest`, `Preview.return URL`, `Preview.staged logo`, `Preview.expiry`.
- [ ] T061 [US6] Add signed-in owner preview, escaped field errors, masked secrets, destination, cancellation and CSRF-protected confirmation in routers/web/apps/manifest.go and templates/apps/manifest.tmpl.
- [ ] T062 [US6] Consume preview once, recheck ownership and quota, create app and first key atomically and redirect only to reviewed destination in services/apps/manifest.go per data-model.md `Conversion.code digest`, `Conversion.app ID`, `Conversion.encrypted credential bundle`, `Conversion.ten-minute deadline`.
- [ ] T063 [US6] Implement atomic claim, deadline enforcement, bundle clearing and no-store exchange in models/apps/conversion.go and routers/api/v1/apps/manifest.go and purge pending conversions on app deletion in services/apps/controls.go.

## Phase 9: Polish and cross-cutting concerns

**Goal** Verify release readiness and adoption reporting.

**Independent check** Reconcile fixture counts and audit redaction, run quickstart.md and record outstanding partner measurements separately.

- [ ] T064 [P] Schedule expiry cleanup for staged objects, handoffs and token snapshots in services/cron/apps.go.
- [ ] T065 [P] Import operator baseline mappings in modules/setting/apps.go and aggregate installation history and distinct later deactivations in models/apps/metrics.go per data-model.md `Metrics.machine user`, `Metrics.target account`, `Metrics.matching app IDs`.
- [ ] T066 Publish low-cardinality aggregates in modules/metrics/collector.go per data-model.md `Metrics.live registrations`, `Metrics.effectively active installations`, `Metrics.issuance rows`, `Metrics.successful attempts`, `Metrics.completed attempts`.
- [ ] T067 Verify upgrades and ordinary OAuth and webhook preservation in modelmigration/v29/v370_test.go and global disablement, audit exclusions and report totals in tests/integration/apps_operations_test.go.
- [ ] T068 Complete schemes, examples and errors in templates/swagger/v1-input.json and modules/structs/apps.go, run make generate-swagger and make swagger-validate and compare interactive docs with specs/001-add-gitea-apps/contracts/apps.md.
- [ ] T069 Run formatting, lint, build, backend, frontend, integration, migration and browser checks from specs/001-add-gitea-apps/quickstart.md across the planned databases and verify migration-first rollout and all-node disablement.
- [ ] T070 Record SC-001–005 evidence against specs/001-add-gitea-apps/quickstart.md including ten-owner and ten-developer trials, suspension isolation, authorship, seats, scope denials and June 2027 partner follow-up.

## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3 → US4 ┐
                       │           └──→ US5 ├→ Polish
                       └──────────────→ US6 ┘
```

Complete both setup tasks before foundation. Run T003 and T004 together, then finish T005–T008 before story work. Within each story write the contract and scenario checks first, implement in order and run the independent check before advancing. US3 records lifecycle changes for US4 to dispatch. Repeat the suspension walkthrough with queued work after US4 and delegated credentials after US5. US6 needs only US1 for registration and exchange. Merge its deletion cleanup with US3 when both land.

## Parallel Examples

| Story | Independent work after prerequisites |
| --- | --- |
| US1 | T009 owner endpoints, T010 registration races and T011 proof validation |
| US2 | T020 REST contracts, T021 protocol coverage and T022 browser journey |
| US3 | T035 control endpoints and T036 selection and notification cases |
| US4 | T042 delivery behavior and T043 merge rules |
| US5 | T051 OAuth contracts and T052 publication history |
| US6 | T058 conversion flow and T059 logo handling |

After all stories, run T064 and T065 together. T066 consumes T065. Finish reporting and compatibility checks before release validation.

## Implementation Strategy

Deliver US1 as the registration MVP. Add US2 and US3 before enabling customer automation. Demonstrate each P2 story separately with the fixtures in [quickstart.md](quickstart.md). Keep long-term adoption measurements separate from automated release checks.

## Notes

The data model uses prose. Citations use the entity and field names from each paragraph, with grouped IDs separated for clarity. Keep v370 aligned with the next available migration number if the base branch advances.
