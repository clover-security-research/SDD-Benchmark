---
description: "Implementation tasks for the account-scoped Plugin Hub"
---

# Tasks: Private Plugin Catalog & In-App Provisioning

**Inputs** — [Plan](plan.md), [specification](spec.md), [design decisions](research.md), [data model](data-model.md), [interface contract](contracts/hub.md) and [validation guide](quickstart.md).

Paths start at the repository root. New filenames identify proposed implementation locations. Within a story, write the contract and behavior tests first and confirm they fail for the expected missing behavior. Use the repository frontend testing strategy for React tests, synctest for time-dependent Go behavior and TestIntegration-prefixed tests for the SQL matrix. A parallel marker applies within the batch described under execution order.

## Phase 1 — Setup

Establish the rollout switch and reusable edition test environment.

- [ ] T001 [P] Register the default-off pluginHub toggle and regenerate tracked outputs with make gen-feature-toggles. See `pkg/services/featuremgmt/registry.go`.
- [ ] T002 [P] Build reusable fixtures for two accounts, three separately registered targets, distinct role identities, signer and local artifact store per quickstart.md. See `pkg/services/pluginhub/hubtest/fixture.go`.

## Phase 2 — Foundation

Complete the account boundary, persistence and shared API guard before exposing story operations.

- [ ] T003 [P] Define and wire coordinator and target interfaces for entitlement, authenticated membership, stack directory, encrypted target transport and opaque signing. Supply Enterprise coordinator and Cloud directory bindings at edition injection points, with deny-by-default OSS and missing-provider behavior. See `pkg/services/pluginhub/bindings.go`.
- [ ] T004 [P] Add and register additive SQL migrations for all seven data-model.md records, encrypted reference versions, transactional outbox and rollout measurements. Include account in keys, foreign references and lookups, use UTC times and enforce uniqueness and revision checks. See `pkg/services/sqlstore/migrations/plugin_hub.go`.
- [ ] T005 Append state changes and outbox events in one transaction, deduplicate deliveries by ID and separately record safe denied/failed attempts. Implement the canonical fields in [data-model.md](data-model.md): `Audit event.Event ID`, `Audit event.actor or service identity`, `Audit event.account`, `Audit event.scope`, `Audit event.action`, `Audit event.plugin`, `Audit event.version`, `Audit event.optional target`, `Audit event.time`, `Audit event.result and safe reason code`. See `pkg/services/pluginhub/audit.go`.
- [ ] T006 Mount /api/plugin-hub/v1 in pkg/api/api.go. Resolve entitlement, toggle, membership and target scope per request, map 403/404/409/422 per contract and return individual capabilities. Register submit and curate actions through pluginaccesscontrol and bind services in pkg/server/wire.go. Run make gen-go. See `pkg/api/plugin_hub.go`.
- [ ] T007 Exercise account isolation, concurrent revision changes and outbox rollback on SQLite and the PostgreSQL/MySQL matrix. Check disabled or unentitled access and unchanged local management in pkg/api/plugin_hub_test.go. See `pkg/services/pluginhub/store_test.go`.

## Phase 3 — US1 · Submit an internal release (P1, MVP)

**Independent test** — Sign and submit as an author. A member sees a private submitted revision. Approval, deployment and trust administration are denied to that author.

- [ ] T008 [P] [US1] Cover signature, submission, trust update/import/retirement and member list/detail contracts, invalid declarations, stale revision and role separation. Assert private bytes stay at the account source. See `pkg/api/plugin_hub_submission_test.go`.
- [ ] T009 [P] [US1] Exercise capability gating, signing, submission and readback of submitted status using same-origin mocked endpoints. See `public/app/features/plugins/admin/pages/HubSubmission.test.tsx`.
- [ ] T010 [US1] Implement admin-only source and internal-ID registration, concurrency setting, versioned key rotation, overlap, local import and retirement. Separate upstream Grafana public key maintenance from account verification. Disable external refresh in disconnected mode. Implement the canonical fields in [data-model.md](data-model.md): `Trust configuration.Account`, `Trust configuration.revision`, `Trust configuration.registered origins`, `Trust configuration.internal plugin IDs`, `Trust configuration.concurrency limit`, `Trust configuration.key ID`, `Trust configuration.authority`, `Trust configuration.public key`, `Trust configuration.opaque signing handle`, `Trust configuration.activation/retirement times`. See `pkg/services/pluginhub/trust.go`.
- [ ] T011 [US1] Validate defaults, envelope-encrypt write-only input via Grafana secrets, version replacements and expose a presence-only read model. Implement the canonical fields in [data-model.md](data-model.md): `Template revision.Release reference`, `Template revision.data-source type`, `Template revision.ordinary defaults`, `Template revision.secret field names mapped to immutable encrypted secret references`. See `pkg/services/pluginhub/template.go`.
- [ ] T012 [US1] Sign private and designated legacy builds through server-selected opaque handles. Validate signed declarations, persist immutable snapshots, bind source, inventory, permissions and template, and create a submitted decision and audit event. Implement the canonical fields in [data-model.md](data-model.md): `Release revision.ID`, `Release revision.plugin ID`, `Release revision.semantic version`, `Release revision.provenance`, `Release revision.signature level`, `Release revision.exact origin and archive digest`, `Release revision.manifest identity`, `Release revision.file path/checksum inventory`, `Release revision.declared asset locations/digests`, `Release revision.permission set`, `Release revision.root URLs`, `Release revision.template revision`, `Release revision.author`, `Release revision.submission time`. See `pkg/services/pluginhub/submission.go`.
- [ ] T013 [US1] Implement submitter signing/submission, administrator trust routes and paginated member reads in contracts/hub.md. Return sanitized data and prevent installation of submitted revisions. See `pkg/api/plugin_hub_submission.go`.
- [ ] T014 [US1] Add the member Hub route before the plugin wildcard in public/app/features/plugins/admin/routes.tsx. Implement capability-gated author signing/submission, write-only template inputs and submitted detail using same-origin RTK Query in public/app/features/plugins/admin/hubApi.ts. Hide Hub when unavailable. See `public/app/features/plugins/admin/pages/HubSubmission.tsx`.

## Phase 4 — US2 · Review a release once for the account (P1)

**Independent test** — Seed an approval and changed submission. Verify the complete diff, approve as curator and read the same decision from two stacks. Check the first-release view and deny cross-account reads.

- [ ] T015 [P] [US2] Cover review detail, approve/revoke contracts, stale and repeated decisions, changed secret revision, shared approval and account isolation. See `pkg/api/plugin_hub_review_test.go`.
- [ ] T016 [P] [US2] Check manifest, complete file and asset lists, permissions, added/removed/changed items, first release, defaults and capability-gated review actions. See `public/app/features/plugins/admin/pages/HubReview.test.tsx`.
- [ ] T017 [US2] Compare against the last approved revision for the same account, identity and provenance. Implement generation-checked decisions, record the original approver and audit revocation. Make authoritative decision changes available transactionally for fleet reconciliation. Implement the canonical fields in [data-model.md](data-model.md): `Approval.Account and release revision`, `Approval.state`, `Approval.approver`, `Approval.approval/revocation timestamps`, `Approval.decision generation`. See `pkg/services/pluginhub/review.go`.
- [ ] T018 [US2] Expose approve/revoke mutations and augment member details with prior approval diff, decision and actor. Reject attempts to reuse approval for changed material. See `pkg/api/plugin_hub_review.go`.
- [ ] T019 [US2] Render review detail and curator actions via hubApi.ts, refresh decision state after conflicts and show shared approver and revision. See `public/app/features/plugins/admin/pages/HubReview.tsx`.

## Phase 5 — US3 · Install a reviewed plugin (P1)

**Independent test** — Seed approved public and private releases. Enroll two targets and install manually on the third. Verify a first query with one install action, idempotent retry, safe failures and zero unauthorized requests.

- [ ] T020 [P] [US3] Cover consent, manual install/replay, target status and authenticated lease/ack contracts including target isolation, stale workers and withdrawn authority. See `pkg/api/plugin_hub_install_test.go`.
- [ ] T021 [P] [US3] Cover lease cap, crash recovery, retry of outstanding targets, public identity conflicts, credential absence, redacted outputs, stable data-source UID and preserved ACLs. See `pkg/services/pluginhub/deployment_test.go`.
- [ ] T022 [P] [US3] Exercise verified startup, reload and cache paths with changed bytes/assets, wrong key/root, missing files, retired key, revoked approval and unavailable authority. Observe request destinations for redirects and offline source failure. See `pkg/services/pluginsintegration/loader/hub_test.go`.
- [ ] T023 [P] [US3] Check combined public/private browse, defaults and presence flags, consent controls, one-action install and restored pending, incomplete or failed status. See `public/app/features/plugins/admin/pages/HubInstall.test.tsx`.
- [ ] T024 [US3] Federate public metadata without rehosting archives. Apply reviewed scheme, origin and permitted network destination on connection and each redirect for archives, assets and catalog media. Resolve private media through authenticated same-origin handlers and report local source unavailable without fallback. See `pkg/plugins/repo/client.go`.
- [ ] T025 [US3] Stage archive and declared assets side by side, verify digest, identity, scoped signature, named private key, roots, complete file inventory and asset integrity. Journal staged/active revisions and persist protected Hub provenance outside archive before atomic selection. See `pkg/plugins/manager/installer.go`.
- [ ] T026 [US3] Integrate mandatory verification into actual startup and reload paths for persistently managed plugins, including caches, internal IDs and disabled Hub. Require current approval/key status, defer if unavailable and mark revoked installations action-required. See `pkg/services/pluginsintegration/loader/hub.go`.
- [ ] T027 [US3] Persist scoped stack enrollment/withdrawal, selectors and desired state. Resolve target org and installation authority, enforce identity/provenance ownership and invalidate obsolete generations. Implement the canonical fields in [data-model.md](data-model.md): `Target consent and installation.Account`, `Target consent and installation.stack`, `Target consent and installation.target org`, `Target consent and installation.selector`, `Target consent and installation.consenting actor`, `Target consent and installation.enabled flag`, `Target consent and installation.plugin ID`, `Target consent and installation.provenance`, `Target consent and installation.desired and active revision`, `Target consent and installation.optional approved pin`, `Target consent and installation.managed data-source UID`, `Target consent and installation.status and reason`. See `pkg/services/pluginhub/targets.go`.
- [ ] T028 [US3] Snapshot matching consents and enqueue on approval in its transaction. Queue authorized explicit requests idempotently, enforce account lease cap, bounded backoff and fencing, and retry outstanding work only. Stop new deployments when disabled. Implement the canonical fields in [data-model.md](data-model.md): `Rollout and attempt.Approval and target snapshot`, `Rollout and attempt.eligibility time`, `Rollout and attempt.target`, `Rollout and attempt.desired generation`, `Rollout and attempt.operation ID`, `Rollout and attempt.lease expiry`, `Rollout and attempt.attempts`, `Rollout and attempt.result times`. See `pkg/services/pluginhub/rollout.go`.
- [ ] T029 [US3] Use target-only secret delivery and AddDataSource/UpdateDataSource for local encryption under a stable owned UID. Preserve ACLs and previous working configuration, reject ownership conflicts and report incomplete when required settings are missing. See `pkg/services/pluginhub/provision.go`.
- [ ] T030 [US3] Pull desired state over authenticated encrypted stack transport. Serialize per-target/plugin activation, recheck authority, approval, trust, generation and lease at commit, recover interrupted stages and record target outcome plus audit atomically. See `pkg/services/pluginhub/worker.go`.
- [ ] T031 [US3] Bind consent, manual install, target read and registered worker lease/ack to services. Return operation IDs, safe failure reasons, desired/active revisions and scoped access per contract. See `pkg/api/plugin_hub_install.go`.
- [ ] T032 [US3] Integrate federated catalog with provenance labels and protected media. Show safe preview, authorized manual install and fleet consent, and resume per-target operation status after navigation. See `public/app/features/plugins/admin/pages/HubInstall.tsx`.

## Phase 6 — US4 · Keep routine updates flowing around pins (P2)

**Independent test** — Pin one of two installed stacks. Approve a minor then a major, verify automatic selection, remove the pin and explicitly select the major. A failed replacement preserves the previous eligible release.

- [ ] T033 [P] [US4] Cover PUT/DELETE pin, target permission, stale generation, unpin reconciliation, explicit major install and revocation overriding a pin. See `pkg/api/plugin_hub_pin_test.go`.
- [ ] T034 [P] [US4] Test semantic ordering, provenance, pending lag, failed replacements and fencing when pin or approval changes during update. See `pkg/services/pluginhub/updates_test.go`.
- [ ] T035 [P] [US4] Check authorized pin and unpin, selected version, stale state and explicit major selection. See `public/app/features/plugins/admin/pages/HubPin.test.tsx`.
- [ ] T036 [US4] Select the highest approved eligible same-major release for unpinned stacks. Reconcile approval, pin, unpin and revocation with generation fencing. Reuse verified activation, preserve previous eligible revision and config on failure, and audit automated updates and pin changes. See `pkg/services/pluginhub/updates.go`.
- [ ] T037 [US4] Bind expected-generation pin/unpin and explicit authorized major selection to target state. Reject revoked/conflicting selections and expose action-required outcomes. See `pkg/api/plugin_hub_pin.go`.
- [ ] T038 [US4] Integrate pin/unpin and explicit major upgrade in the target view with capability and revision checks, including updated status after conflict. See `public/app/features/plugins/admin/pages/HubPin.tsx`.

## Phase 7 — Polish and release validation

Validate cross-story outcomes and collect release evidence.

- [ ] T039 [P] Register aggregate collection once per contribute/backend/instrumentation.md. Count publications, approvals, installs and pin coverage. Snapshot Enterprise GA denominator and adoption/day-90 unsigned-setting cohorts. Measure approval-to-all-eligible completion and unpinned approval-to-install lag including pending ages. Omit identifying labels and route disconnected aggregates locally, suppressing browser and server external exports. See `pkg/infra/usagestats/plugin_hub.go`.
- [ ] T040 [P] Write the GA administrator guide per docs/AGENTS.md covering entitlement, signing, trust rotation, local sources and offline reporting, review/revocation, consent, credentials, updates and pins. See `docs/sources/administration/plugin-management/plugin-hub.md`.
- [ ] T041 Run the connected/disconnected acceptance scenarios, generated-code checks, Go unit and SQL matrix suites, Jest and browser first-query flow with edition bindings. Inspect secret redaction and offline egress. Compare telemetry with target records, including failures and pending ages. Record preview and fleet timing evidence; track 90-day outcomes after GA and require scheduled AppSec sign-off before GA and phased Cloud release. See `specs/001-plugin-hub/quickstart.md`.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → release validation. This is the integrated delivery order. US2 can validate with seeded submissions, US3 with approved revisions and US4 with existing installations. Within each story, land compatible backend contracts before the separate frontend PR.

## Parallel execution examples

After setup, T003 and T004 can proceed together. At the start of each story the following test files can be developed independently.

- US1 — T008 and T009 cover the API and author UI.
- US2 — T015 and T016 cover review contracts and the curator view.
- US3 — T020–T023 cover API, deployment, loader and UI fixtures.
- US4 — T033–T035 cover pin contracts, version selection and the target view.

## Implementation strategy

Deliver US1 after the foundation as the private submission MVP. Demonstrate account review next. Add verified manual and fleet installation before enabling routine updates. Exercise the independent test at each checkpoint and use the final validation phase for edition-wide release readiness.
