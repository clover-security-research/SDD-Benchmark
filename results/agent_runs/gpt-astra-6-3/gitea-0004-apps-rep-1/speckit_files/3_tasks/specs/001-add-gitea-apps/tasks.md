# Tasks: Gitea Apps

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [data model](data-model.md), [contract](contracts/apps.md) and [quickstart](quickstart.md).

Paths start at repository root. New paths are proposed. Field references use the record headings and descriptive field names in data-model.md. Each reference includes the corresponding row invariants and transaction rules. Apply contracts/apps.md to every endpoint, including error codes, pagination, authentication, no-store responses and typed Swagger annotations. Use CSRF protection on web mutations and options/locale/locale_en-US.json for all UI strings.

## Phase 1: Setup

Prepare the existing checkout and verify the baseline.

- [ ] T001 [P] Run make help and check Go, Node, pnpm and database prerequisites against go.mod, package.json and specs/001-add-gitea-apps/quickstart.md.
- [ ] T002 [P] Review docs/guidelines-backend.md, docs/guidelines-frontend.md, docs/testing.md, docs/development.md and docs/guidelines-refactoring.md against the integration points and prior art in specs/001-add-gitea-apps/research.md.

## Phase 2: Foundational prerequisites

Complete before any story. Verify portable storage, disabled behavior and isolated test accounts.

- [ ] T003 [P] Load and validate all contract defaults and lifetime limits in modules/setting/apps.go and document switches in custom/conf/app.example.ini.
- [ ] T004 [P] Create portable tables, indexes and migration coverage for every data-model.md row in modelmigration/v29/v370.go and modelmigration/v29/v370_test.go, registering in modelmigration/migrations.go after checking the next free version.
- [ ] T005 [P] Define shared permission and event types, metadata defaults, level ordering and member restrictions in models/apps/permissions.go with table cases in models/apps/permissions_test.go.
- [ ] T006 Implement enablement, owner and administrator guards with transactional rechecks in services/apps/policy.go. Add allowlisted mutation recording in models/audit/action.go and services/apps/audit.go. See data-model.md `Audit and adoption.actor`, `Audit and adoption.target`, `Audit and adoption.time`, `Audit and adoption.action`, `Audit and adoption.allowlisted changes`.
- [ ] T007 Build TestGiteaApps with two accounts, distinct roles, thirteen plus one repositories, test clock and captured mail and hooks in tests/integration/gitea_apps_test.go using specs/001-add-gitea-apps/quickstart.md.

## Phase 3: User Story 1 - Register an identifiable integration (Priority: P1)

**Goal** Register a seat-free identity and rotate keys.

**Independent test** Race the last slot, verify one complete app and unchanged seats, deny bot login and a third key, then revoke one proof while the other succeeds.

### Tests

- [ ] T008 [P] [US1] Cover both owner APIs, rollback, disabled personal creation, secret handoff and retirement in tests/integration/gitea_apps_registration_test.go.
- [ ] T009 [P] [US1] Cover wrong issuer, algorithm, fingerprint, time boundaries, rotation and proof route isolation in services/auth/app_test.go.

### Implementation

- [ ] T010 [US1] Map linked registration, client and dedicated hook in models/apps/app.go and keep app hooks out of ordinary enumeration in models/webhook/apps.go. See data-model.md `App.ID`, `App.owner ID`, `App.slug`, `App.display name`, `App.homepage`, `App.description`, `App.local logo key`, `App.public flag`, `App.bot ID`, `App.OAuth client ID`, `App.hook ID`, `App.requested levels`, `App.event set`, `App.revision`, `App.site suspension time`, `App.deletion time`, `App.callbacks`, `App.destination`, `App.enabled flag`, `App.protected secret`.
- [ ] T011 [P] [US1] Reserve slug[bot] creation in services/user/app_bot.go and exclude linked identities from seat queries in models/user/apps.go, login, recovery and standalone credentials in services/auth/app_bot.go and routers/web/auth/apps.go. Preserve unrelated bots.
- [ ] T012 [P] [US1] Validate registration fields and normalize bounded uploads to local avatar storage in services/apps/registration.go and services/apps/logo.go. Keep old images on failure.
- [ ] T013 [US1] Serialize owner quota and atomic app, bot, confidential client and hook creation in services/apps/app.go. Audit edits and retirement, reserve historical identity, disable bot and clear all live dependencies. Block generic client management and auth bypass in services/oauth2_provider/apps.go.
- [ ] T014 [US1] Serialize RSA generation and deletion, return PEM once, erase pending claims and track successful verification in models/apps/key.go and services/apps/key.go. See data-model.md `AppKey.App ID`, `AppKey.slot`, `AppKey.fingerprint`, `AppKey.RSA public key`, `AppKey.creation time`, `AppKey.last successful use time`.
- [ ] T015 [US1] Verify contract JWTs with jwt/v5 against current keys in services/auth/app.go, prevent fallback in services/auth/group.go and restrict GET /app to proofs in routers/api/v1/app/identity.go.
- [ ] T016 [US1] Wire personal and organization registration CRUD and key operations plus identity routes in routers/api/v1/api.go and routers/api/v1/app/registration.go with payloads in modules/structs/apps.go.
- [ ] T017 [US1] Mount shared settings and one-time credential downloads in routers/web/web.go, routers/web/apps/registration.go and templates/apps/registration.tmpl. Run T008–T009.

## Phase 4: User Story 2 - Choose and stop access (Priority: P1)

**Goal** Let owners control account coverage and independent holds.

**Independent test** Request without granting, select twelve in A and all in B, verify callback and future scope, then compare live eligibility through both holds, transfer, empty selection and reinstall.

### Tests

- [ ] T018 [P] [US2] Exercise owner and proof installation endpoints, privacy, duplicate creation and state transitions in tests/integration/gitea_apps_installation_test.go.
- [ ] T019 [P] [US2] Check selection counts and mode changes in web_src/js/features/apps.test.ts and owner confirmation in tests/e2e/gitea-apps.test.ts.

### Implementation

- [ ] T020 [US2] Implement indexed coverage and live state joins in models/apps/installation.go. See data-model.md `Installation.ID`, `Installation.app ID`, `Installation.account ID`, `Installation.installer ID`, `Installation.mode`, `Installation.account suspension time`, `Installation.created time`. See data-model.md `SelectedRepository.installation ID`, `SelectedRepository.repository ID`.
- [ ] T021 [US2] Implement eligible install, atomic selection replacement, independent holds, resume and uninstall in services/apps/installation.go. Audit each transition, invalidate grants and persist lifecycle snapshots in models/apps/delivery.go before deletion. See data-model.md `Delivery.source event ID`, `Delivery.installation ID`, `Delivery.lifecycle snapshot`, `Delivery.account`, `Delivery.repository`, `Delivery.required level`, `Delivery.hook ID`.
- [ ] T022 [US2] Remove selection and grant membership inside services/repository/transfer.go and services/repository/delete.go, recording repository deltas even for all-mode coverage changes.
- [ ] T023 [US2] Expose both account installation collections, item actions and suspension plus proof-only own installation reads in routers/api/v1/app/installation.go and routers/api/v1/api.go.
- [ ] T024 [US2] Mount public directory, detail and owner controls in routers/web/web.go, routers/web/apps/installation.go and templates/apps/install.tmpl. Show plain-language rights, events and future coverage with counts in web_src/js/features/apps.ts. Redirect to first callback with installation_id.
- [ ] T025 [US2] Show repository coverage and notify owners of eligible admin requests without grants in routers/web/repo/apps.go, templates/repo/settings/apps.tmpl, models/activities/apps.go and services/uinotification/apps.go.
- [ ] T026 [US2] Wire administrator-only site holds in routers/web/admin/apps.go and templates/admin/apps.tmpl through routers/web/web.go. Run T018–T019.

## Phase 5: User Story 3 - Automate releases as a bot (Priority: P1)

**Goal** Publish and report checks with scoped bot credentials.

**Independent test** Narrow to one repository, publish only there as bot, verify required checks preserve other rules and reject expired, revoked and removed access on every protocol.

### Tests

- [ ] T027 [P] [US3] Exercise issuance, narrowing, lists, revocation, protected branches and check ownership in tests/integration/gitea_apps_token_test.go.
- [ ] T028 [P] [US3] Exercise REST, HTTP Git, LFS and linked packages before and immediately after scope loss across nodes in tests/integration/gitea_apps_protocol_test.go.

### Implementation

- [ ] T029 [US3] Implement serialized snapshot issuance with bulk membership inserts, digest lookup, expiry, permanent pruning and self-revocation in models/apps/grant.go and services/apps/token.go. Audit issuance. See data-model.md `BotGrant.token digest`, `BotGrant.installation ID`, `BotGrant.issue time`, `BotGrant.expiry time`, `BotGrant.revoked time`, `BotGrant.permission snapshot`. See data-model.md `GrantRepository.grant ID`, `GrantRepository.repository ID`. See data-model.md `Audit and adoption.installation ID`, `Audit and adoption.repository count`, `Audit and adoption.levels`.
- [ ] T030 [US3] Dispatch recognized bearer and actor-password credentials exclusively in services/auth/group.go and services/auth/app_token.go. Resolve bot and grant once and enforce live coverage plus snapshot levels in services/apps/access.go.
- [ ] T031 [US3] Mount proof-only minting, effective repositories and token deletion in routers/api/v1/app/token.go and routers/api/v1/api.go. Map every supported resource and compound action, filter before pagination and deny unmapped, public out-of-scope, sudo and unrelated operations.
- [ ] T032 [P] [US3] Carry grant through routers/web/repo/githttp.go and routers/private/hook_pre_receive.go and recheck every ref including tags against contents and branch policy.
- [ ] T033 [P] [US3] Bind secondary credentials and mediate every object transfer in services/lfs/server.go without independent download URLs.
- [ ] T034 [P] [US3] Carry grant through protocol exchanges in routers/api/packages/api.go and enforce linked repository rights for each operation in services/packages/apps.go.
- [ ] T035 [US3] Limit push, merge and bypass bot choices to covering installations in templates/repo/settings/protected_branch.tmpl and revalidate entries in models/git/apps.go at enforcement.
- [ ] T036 [US3] Implement installation-bound check creation and updates in models/apps/check.go and routers/api/v1/repo/check_run.go, mount in routers/api/v1/api.go and publish stable required contexts in models/git/commit_status.go. Run T027–T028. See data-model.md `Check run.installation`, `Check run.app`, `Check run.repository`, `Check run.commit SHA`, `Check run.name`, `Check run.state`, `Check run.conclusion`, `Check run.timestamps`.

## Phase 6: User Story 4 - Act as the signed-in engineer (Priority: P2)

**Goal** Authorize personal actions with durable provenance.

**Independent test** Decline then accept consent, compare writable, read-only and absent repositories, revoke both credentials and inspect historical badges after deletion.

### Tests

- [ ] T037 [P] [US4] Cover exact redirects, state, rotation, reconsent, repository filtering and delegated protocol denial in tests/integration/gitea_apps_oauth_test.go.
- [ ] T038 [P] [US4] Exercise consent denial, acceptance and revocation in tests/e2e/gitea-apps.test.ts.

### Implementation

- [ ] T039 [US4] Implement app-linked code exchange, rotating renewal and generation revocation in models/apps/delegation.go and services/oauth2_provider/apps.go while preserving ordinary OAuth. See data-model.md `Delegation.user`, `Delegation.client`, `Delegation.access digest`, `Delegation.refresh digest`, `Delegation.grant generation`, `Delegation.expiry`, `Delegation.revocation`.
- [ ] T040 [US4] Enforce registered callbacks, state and informed first consent or access_denied in routers/web/auth/oauth2_provider.go and templates/user/auth/apps.tmpl. Wire user revocation in routers/web/user/setting/apps.go.
- [ ] T041 [US4] Resolve human credentials in services/auth/app_token.go, intersect live user and installation rights across protocols in services/apps/access.go and filter ordinary and installation repository lists in routers/api/v1/user/apps.go and routers/api/v1/api.go.
- [ ] T042 [US4] Persist provenance transactionally for API commits, issues, comments, reviews and releases using models/apps/attribution.go and services/apps/attribution.go integrated into each write path. See data-model.md `Attribution.object type`, `Attribution.object ID`, `Attribution.repository`, `Attribution.commit SHA`, `Attribution.user ID`, `Attribution.app ID`, `Attribution.display name`.
- [ ] T043 [US4] Load historical attribution in routers/web/repo/apps.go and include templates/shared/app_attribution.tmpl beside the human on all five surfaces. Run T037–T038 and verify tag and release authorship.

## Phase 7: User Story 5 - Receive events and review changes (Priority: P2)

**Goal** Deliver eligible events and explain registration changes.

**Independent test** Capture selected and excluded pushes, verify exact signatures, retry while eligible, suspend before draining and check final notices plus both change channels.

### Tests

- [ ] T044 [P] [US5] Test contract event mapping, deduplication, signing, recovery and withheld replay in services/webhook/apps_test.go.
- [ ] T045 [P] [US5] Test owner-only outcomes, lifecycle retention and Updated removals by mail and in-app in tests/integration/gitea_apps_events_test.go.

### Implementation

- [ ] T046 [US5] Persist ordinary references and linked attempt history in models/apps/delivery.go and models/webhook/hooktask.go. Retain final signing references through policy retention. See data-model.md `Delivery.ordinary event reference`, `Delivery.parent`, `Delivery.status`, `Delivery.time`, `Delivery.outcome`.
- [ ] T047 [US5] Connect all contract events in services/notify/apps.go and services/webhook/webhook.go before ordinary early returns. Gate, minimize and deduplicate per installation. Enqueue committed lifecycle and ordinary work with recovery in services/webhook/apps.go.
- [ ] T048 [US5] Recheck eligibility at send, retry and replay in services/webhook/deliver.go. Apply destination policy and global gate to lifecycle exceptions, add installation context and sign exact JSON per contract.
- [ ] T049 [US5] Wire owner-only Recent deliveries, linked outcomes and replay in routers/web/apps/delivery.go, routers/web/web.go and templates/apps/deliveries.tmpl.
- [ ] T050 [US5] Capture revision differences on registration edits in services/apps/app.go and models/apps/change.go. Reference each affected account in models/activities/apps.go. See data-model.md `Change.App ID`, `Change.revision`, `Change.actor`, `Change.timestamp`, `Change.old level`, `Change.new level`, `Change.old subscription`, `Change.new subscription`, `Change.affected account IDs`, `Change.account`.
- [ ] T051 [US5] Recheck recipients and deliver differences via services/uinotification/apps.go and services/mailer/apps.go. Mark changed and removed lines Updated in templates/apps/changes.tmpl. Run T044–T045.

## Phase 8: User Story 6 - Register from a manifest (Priority: P2)

**Goal** Create an app from one confirmed preview and exchange once.

**Independent test** Preview an approved internal image, block unsafe or invalid inputs without creation, confirm once and race conversions. Verify one winner and expiry on another claim.

### Tests

- [ ] T052 [P] [US6] Cover external form submissions, session binding, quota, concurrent conversion and expiry in tests/integration/gitea_apps_manifest_test.go.
- [ ] T053 [P] [US6] Cover redirect, size, timeout, decode, diagnostic and replacement failures in services/apps/logo_test.go and one-confirmation preview in tests/e2e/gitea-apps.test.ts.

### Implementation

- [ ] T054 [US6] Apply contract connection and redirect policy, total timeout, bounded decode and safe diagnostic excerpts to preview and later replacements in services/apps/logo.go and routers/web/apps/registration.go.
- [ ] T055 [US6] Implement private staging and atomic preview-to-claim transition in models/apps/manifest.go and services/apps/manifest.go. Revalidate ownership and quota, generate first key and secrets, encrypt with instance material and release only after commit. See data-model.md `Preview and claim.session`, `Preview and claim.owner`, `Preview and claim.canonical validated fields`, `Preview and claim.staged logo`, `Preview and claim.confirmed return URL`, `Preview and claim.expiry`, `Preview and claim.code digest`, `Preview and claim.app ID`, `Preview and claim.key ID`, `Preview and claim.encrypted credential bundle`, `Preview and claim.deadline`.
- [ ] T056 [US6] Mount both signed-in external preview forms and CSRF-protected confirmation in routers/web/web.go and routers/web/apps/manifest.go. Show derived slug, escaped values and safe inline errors in templates/apps/manifest.tmpl. Block invalid confirmation and redirect with code alone.
- [ ] T057 [US6] Redact sensitive URLs in services/context/access_log.go and modules/web/routing/logger.go and implement code-only atomic conversion with uniform failures in routers/api/v1/app/manifest.go and routers/api/v1/api.go. Run T052–T053.

## Phase 9: Polish & cross-cutting concerns

- [ ] T058 [P] Schedule expired grant, preview, orphan image and ciphertext cleanup in services/cron/apps.go respecting lifecycle retention.
- [ ] T059 [P] Record partner baseline matches and deactivations in models/apps/adoption.go. Implement admin-only totals, active counts, UTC issuance, completed delivery ratio and distinct replacement rate including unavailable baseline in routers/web/admin/apps.go and templates/admin/apps.tmpl. See data-model.md `Audit and adoption.partner account`, `Audit and adoption.machine user ID`, `Audit and adoption.matched app ID`, `Audit and adoption.baseline date`, `Audit and adoption.installation time`, `Audit and adoption.subsequent deactivation time`.
- [ ] T060 Verify FR-24–26 including aggregate privacy, audit redaction, personal and global switches, unchanged OAuth and ordinary webhooks in tests/integration/gitea_apps_test.go.
- [ ] T061 Run make fmt, changed-area lint targets, make generate-swagger, swagger-validate and swagger-check against routers/api/v1/api.go. Compare interactive reference with specs/001-add-gitea-apps/contracts/apps.md.
- [ ] T062 Execute specs/001-add-gitea-apps/quickstart.md build, migration and test matrix plus pnpm exec vitest web_src/js/features/apps.test.ts. Verify disabled mixed-version rollout and retained data before enabling all nodes.
- [ ] T063 Record SC-01–06 evidence in specs/001-add-gitea-apps/acceptance.md per specs/001-add-gitea-apps/quickstart.md, distinguishing outstanding partner and usability observations from verified results.

## Dependencies & Execution Order

```text
Setup → Foundation → US1 → US2 → US3 → US4
                      │     └────────→ US5
                      └──────────────→ US6
US4 + US5 + US6 → Polish
```

US5 can start with US2 lifecycle records. Complete check-run event integration after US3. US6 needs only US1 registration and keys. Serialize shared edits to route registries, locale strings, browser tests and registration services. Within each story prepare the tests first, then complete implementation in order except for the parallel groups below. Revisit US2 with US3 protocols, US4 delegation and US5 queued deliveries.

## Parallel examples by user story

| Story | Concurrent work after prerequisites |
| --- | --- |
| US1 | T008 and T009 cover registration and proofs. After T010 split T011 and T012. |
| US2 | T018 and T019 cover account APIs and selection UI. |
| US3 | T027 and T028 cover tokens and protocols. After T031 split T032–T034 by transport. |
| US4 | T037 and T038 cover OAuth exchange and browser consent. |
| US5 | T044 and T045 cover delivery policy and owner notifications. |
| US6 | T052 and T053 cover claims and logo preview. |

## Implementation Strategy

Use US1 as the identity MVP. Demonstrate registration and key rotation before adding installations. Complete US2 and US3 for the first end-to-end automated release. Add delegation, event delivery and manifest setup incrementally, checking each independent scenario before integration. Finish operational reporting and rollout checks before enabling Apps across the instance.
