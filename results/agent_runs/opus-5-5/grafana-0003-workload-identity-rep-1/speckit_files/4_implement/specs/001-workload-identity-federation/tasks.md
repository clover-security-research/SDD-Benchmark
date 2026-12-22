---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/ (token-exchange.md, management-api.md, workload-token.md, configuration.md), quickstart.md

**Tests**: INCLUDED. The spec does not request TDD explicitly, but the repository's binding rules (`AGENTS.md` → "Write tests for new functionality", use `testing/synctest` instead of sleeps) and research R-14 / plan gate G2 require tests for new functionality. *Decision recorded here (no stakeholder available)*: each story carries its own tests, written before or alongside the implementation; time-dependent tests MUST use `testing/synctest`; only SQL-matrix store tests and end-to-end API tests are named `TestIntegration*` (gate G11).

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US7 from spec.md)
- Every task names its file path(s)

## Path Conventions

Grafana monorepo (see plan.md "Project Structure"):

- Backend domain package: `pkg/services/serviceaccounts/workloadidentity/` (abbreviated below as `WI/`, i.e. `WI/policy/match.go` = `pkg/services/serviceaccounts/workloadidentity/policy/match.go`)
- Authn integration: `pkg/services/authn/...`
- End-to-end API tests: `pkg/tests/api/workloadidentity/`
- Frontend (separate PR, gate G4): `public/app/features/serviceaccounts/workloadIdentity/` (abbreviated `FE/`)

## Repository rules that apply to every task

- Follow `AGENTS.md`: comments explain *why* only, no links in code comments; business logic stays in services, handlers only bind/authorize/translate (G6).
- Backend and frontend changes ship in **separate PRs** (G4). Frontend tasks are marked "(frontend PR)".
- After changing Wire providers run `make gen-go`; after changing the toggle registry run `make gen-feature-toggles`; after adding user-facing strings run `make i18n-extract`; after swagger annotations run `make swagger-gen`.
- **Never** regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` yourself (R-11, G10). Stop and ask a human to run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`.
- Never `git push` without explicit human approval (G13).
- Never write identity tokens or workload tokens to logs, metric labels, error responses or history (FR-037, FR-038).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, configuration, schema, and package skeleton

- [X] T001 Add the `workloadIdentity` feature toggle (Stage `FeatureStageExperimental`, Owner `identityAccessTeam`, Expression `"false"`, LegacyGo + LegacyFrontend generation) to `pkg/services/featuremgmt/registry.go` per contracts/configuration.md, then run `make gen-feature-toggles` to update the generated files (`pkg/services/featuremgmt/toggles_gen.*`, `packages/grafana-data/src/types/featureToggles.gen.ts`)
- [X] T002 [P] Add the `[workload_identity]` section with every key and default from contracts/configuration.md (`enabled`, `max_token_lifetime`, `default_policy_max_lifetime`, `key_cache_ttl`, `exchange_rate_limit`, `unverified_rate_limit`, `check_issuer_rate_limit`, `history_size`, `revocation_refresh_interval`, `allowed_hosts`, `allowed_cidrs`, `denied_hosts`, `denied_cidrs`, `allow_insecure_hosts`, `fetch_timeout`) to `conf/defaults.ini`, and a commented copy to `conf/sample.ini`
- [X] T003 [P] Implement `cfg.WorkloadIdentity` parsing and validation of all bounds from contracts/configuration.md (e.g. `revocation_refresh_interval` 1s–45s, `history_size` 10–10000, `default_policy_max_lifetime ≤ max_token_lifetime`, CIDR parsing), invoked from the main `Cfg` load, in `pkg/setting/setting_workload_identity.go`, and add a `WorkloadIdentity` field to the `Cfg` struct in `pkg/setting/setting.go`
- [X] T004 [P] Write `TestWorkloadIdentitySettings` (defaults, each bound rejected, list/CIDR parsing) in `pkg/setting/setting_workload_identity_test.go`
- [X] T005 [P] Create the migration `addWorkloadIdentityMigrations` in `pkg/services/sqlstore/migrations/workload_identity_mig.go` creating the three tables with the columns, types and indexes defined for data-model.md `TrustPolicy` (all fields: `TrustPolicy.UID`, `TrustPolicy.OrgID`, `TrustPolicy.ServiceAccountID`, `TrustPolicy.Name`, `TrustPolicy.Enabled`, `TrustPolicy.IssuerKind`, `TrustPolicy.IssuerURL`, `TrustPolicy.KeySet`, `TrustPolicy.Audience`, `TrustPolicy.Conditions`, `TrustPolicy.RoleMapping`, `TrustPolicy.MaxLifetimeSeconds`, `TrustPolicy.CreatedBy`, `TrustPolicy.UpdatedBy`, `TrustPolicy.Created`/`Updated`), `ExchangeRecord` (all fields incl. `ExchangeRecord.ExchangeID` unique, `ExchangeRecord.Details`, `ExchangeRecord.TokenClaims` as MediumText) and `OrgSetting` (`OrgSetting.OrgID` PK, `OrgSetting.Enabled`, `OrgSetting.UpdatedBy`, `OrgSetting.Updated`), and register it in `pkg/services/sqlstore/migrations/migrations.go`
- [ ] T006 **HUMAN GATE**: Run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden`, expect it to fail on the new migration IDs, then STOP and ask a human to review the migration and regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `-update-golden` (do not edit or regenerate it yourself)
- [X] T007 [P] Create the package skeleton with empty sub-packages `policy/`, `issuer/`, `exchange/`, `token/`, `revocation/`, `database/`, `history/`, `api/` under `pkg/services/serviceaccounts/workloadidentity/` (one placeholder Go file per package declaring the package name)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Domain types, store, enablement gating, revocation snapshot and wiring that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T008 Define domain types in `WI/models.go`: `TrustPolicy`, `Condition`, `ExchangeRecord`, `OrgSetting`, DTOs `TrustPolicyInput`/`Warning` from contracts/management-api.md, and enums for data-model.md `TrustPolicy.IssuerKind` (`github_actions`, `gitlab_com`, `gitlab_self_managed`, `kubernetes`, `generic_oidc`), `Condition.operator` (`equals`, `glob`, `in`), `ExchangeRecord.Outcome` (`success`, `failure`, `rate_limited`), `ExchangeRecord.FailureCategory` (the "Failure category enum" list), and per-condition results (`pass`, `fail`, `claim_absent`, `type_mismatch`); `Condition.value` must unmarshal as string for `equals`/`glob` and string array for `in`
- [X] T009 [P] Define `errutil` errors with message IDs (`workload-identity.policy.*`, `workload-identity.token.invalid|expired|revoked|org-mismatch`, `workload-identity.disabled`) and the mapping from failure category to public RFC 6749 error code (`invalid_request` / `unsupported_grant_type` / `invalid_grant` / `rate_limit_exceeded`) in `WI/errors.go`
- [X] T010 [P] Define service interfaces `PolicyService`, `Exchanger`, `Verifier`, `HistoryService`, `OrgSettingService` and the `Store` interface in `WI/workloadidentity.go`
- [X] T011 [P] Implement issuer and audience normalization per research R-17 (lowercase scheme/host, strip default port and one trailing `/`) for data-model.md `TrustPolicy.IssuerURL` and `TrustPolicy.Audience` in `WI/policy/normalize.go`, with table tests in `WI/policy/normalize_test.go`
- [X] T012 [P] Implement the Prometheus collectors from contracts/configuration.md "Metrics" (`grafana_workload_identity_exchanges_total`, `..._exchange_duration_seconds`, `..._issuer_fetch_errors_total`, `..._tokens_issued_total`) registered once via `promauto.With(registerer)` with only the fixed-enum labels (`issuer_kind`, `outcome`, `reason`, `category`, `role`), reviewed against `contribute/backend/instrumentation.md`, in `WI/metrics.go`
- [X] T013 Implement the xorm store in `WI/database/store.go`: policy CRUD scoped by `org_id` + `service_account_id` (enforcing data-model.md `TrustPolicy.Name` uniqueness per SA → conflict error, and the 20-per-SA limit counted in the same transaction as the insert), `ListEnabledByIssuer`, exchange record insert/list/get-by-`ExchangeRecord.ExchangeID`/prune-to-newest-N per SA, org setting get/upsert (absent row ⇒ enabled per data-model.md `OrgSetting.Enabled`), `DeleteByServiceAccount`, and a single snapshot query returning (`uid`, `org_id`, `service_account_id`, `enabled`, `issuer_kind`, `issuer`) plus disabled org IDs; JSON (de)serialization of data-model.md `TrustPolicy.Conditions`; all queries parameterized
- [X] T014 Write `TestIntegrationWorkloadIdentityStore` (SQL matrix: CRUD, unique name conflict, 21st policy refused, per-org UID uniqueness, snapshot query, prune keeps newest N, delete by SA, org setting default) in `WI/database/store_test.go`
- [X] T015 Implement `revocation.Snapshot` per data-model.md `RevocationSnapshot` (`RevocationSnapshot.Policies`, `RevocationSnapshot.EnabledIssuers`, `RevocationSnapshot.DisabledOrgs`, `RevocationSnapshot.LoadedAt`, `RevocationSnapshot.SigningJWKS`): background refresh every `revocation_refresh_interval` with jitter, immediate local update hook `Invalidate()` for writes on this replica, singleflight on-demand refresh limited to ≤ 1/s, `IssuerTrusted(iss)`, `PolicyActive(pid, orgID, saID)`, `OrgEnabled(orgID)` in `WI/revocation/snapshot.go`
- [X] T016 [P] Write synctest-based tests for snapshot refresh interval, jitter bounds, ≤ 1/s on-demand refresh and local invalidation in `WI/revocation/snapshot_test.go`
- [X] T017 Implement `ProvideService` in `WI/service.go`: returns a disabled no-op implementation unless both `features.IsEnabledGlobally(featuremgmt.FlagWorkloadIdentity)` and `cfg.WorkloadIdentity.Enabled` are true (FR-001); starts the snapshot loop as a background service; exposes `IsEnabled()`; creates the `workload-identity` logger
- [X] T018 Add `WI.ProvideService` and the store provider to the Wire sets in `pkg/server/wire.go` (and the OSS/enterprise wire sets used there), then run `make gen-go`
- [X] T019 Create `WI/api/api.go` with `ProvideAPI`/`RegisterAPIEndpoints` that registers no routes when the service is disabled (routes return `404`, FR-001, US6 #4), an empty `/api/serviceaccounts/:serviceAccountId/workload-identity` sub-group using `accesscontrol.Middleware` + `MiddlewareServiceAccountUIDResolver`, and READ/MANAGE evaluator helpers per research R-3 (`serviceaccounts:read`; `EvalAll(serviceaccounts:write, serviceaccounts.permissions:write)` on `serviceaccounts:id:<id>`); mount it from `pkg/services/serviceaccounts/api/api.go`
- [X] T020 [P] Create the hermetic fake OIDC issuer test helper (`httptest.NewTLSServer` serving `/.well-known/openid-configuration` + JWKS, RSA and EC keys, key rotation, request counter, `MintToken(claims, kid)` helper) and the test-server bootstrap enabling the toggle, `[workload_identity] enabled`, `allowed_cidrs = 127.0.0.0/8` in `pkg/tests/api/workloadidentity/fakeissuer_test.go` and `pkg/tests/api/workloadidentity/main_test.go`

**Checkpoint**: Feature can be switched on; tables exist; store, snapshot and route group are wired. User stories can start.

---

## Phase 3: User Story 1 - GitHub Actions job deploys dashboards without a stored secret (Priority: P1) 🎯 MVP

**Goal**: A service-account manager creates a GitHub Actions trust policy; a job exchanges its GitHub ID token for a `glwi_` workload token and uses it on the API as the service account with the SA's own role, in that org only.

**Independent Test**: quickstart.md S1 — create SA + GitHub-style policy (fake issuer via `generic_oidc` or a `github_actions` policy with a test issuer override), exchange a matching token, create a dashboard with the workload token, confirm a non-matching repository gets `invalid_grant`, an Editor with SA Admin can manage policies while one without cannot, and an expired workload token is `401`.

### Tests for User Story 1

- [X] T021 [P] [US1] Unit tests for glob semantics (`*` not crossing `/`, `**` crossing, case-sensitive, empty pattern never matches) in `WI/policy/glob_test.go`
- [X] T022 [P] [US1] Unit tests for matching (exact issuer, multi-value `aud`, trailing-slash audience, `equals`/`glob`/`in`, claim absent, numeric/boolean stringification, arrays → type mismatch, specificity + `updated` tie-break, >1 SA → ambiguous) in `WI/policy/match_test.go`
- [X] T023 [P] [US1] Unit tests for policy validation (name bounds, HTTPS rule and `allow_insecure_hosts`, preset issuer fixed for `github_actions`/`gitlab_com`, FR-007 scoping incl. `glob` with literal owner prefix, lifetime bounds, condition bounds, `key_set` only for `kubernetes`) in `WI/policy/validate_test.go`
- [X] T024 [P] [US1] Unit tests for the outbound guard with a fake resolver (link-local/metadata always blocked, loopback/RFC1918/`*.svc` blocked unless allowed, deny wins, redirects ≤ 3 and re-checked, `jwks_uri` on another host re-checked, size limits) in `WI/issuer/outbound_test.go`
- [X] T025 [P] [US1] synctest tests for the key cache (TTL expiry, unknown `kid` → at most one refresh per 30 s, stale keys kept while refresh fails within TTL, `issuer_keys_unavailable` after expiry, singleflight) in `WI/issuer/keycache_test.go`
- [X] T026 [P] [US1] Unit tests for the exchange pipeline order (FR-019): oversize/malformed → `malformed_token`; `alg: none`/HS256 refused; untrusted issuer refused with zero fetches; signature invalid; `exp` missing/expired/`nbf` with 60 s leeway; lifetime clamp and `requested_lifetime` 0/negative/non-numeric → `invalid_request`; per-subject rate limit after verification and per-IP limit for unverified failures (synctest) in `WI/exchange/exchange_test.go` and `WI/exchange/ratelimit_test.go`
- [X] T027 [P] [US1] Unit tests for workload token mint/verify (ES256 header `typ: glwi+jwt`, claims, foreign signing key rejected, expired rejected, wrong `aud`/`iss`/`typ` rejected) in `WI/token/token_test.go`
- [X] T028 [P] [US1] Unit tests for the authn client (`Test` only for `glwi_` Bearer and Basic `api_key:glwi_…`; identity fields; org header equal accepted / different rejected) in `pkg/services/authn/clients/workload_identity_test.go`, and extend `pkg/services/authn/clients/api_key_test.go` to assert `Test` is false for `glwi_` tokens
- [X] T029 [P] [US1] API tests for policy management authorization (Editor with SA Admin can create/update/patch/delete; Editor without it gets `403`; SA Edit-only holder can read but not manage; org admin can manage) in `pkg/tests/api/workloadidentity/policies_test.go` (`TestIntegrationWorkloadIdentityPolicies`)
- [X] T030 [P] [US1] End-to-end API test for quickstart S1 (exchange success body and headers per contracts/token-exchange.md, dashboard created by the SA with the workload token, other repository → `400 invalid_grant`, workload token not in `GET /api/serviceaccounts/:id/tokens`, expired workload token → `401`) in `pkg/tests/api/workloadidentity/exchange_test.go` (`TestIntegrationWorkloadIdentityExchange`)

### Implementation for User Story 1 — backend

- [X] T031 [P] [US1] Implement glob matching (`*` no `/`, `**` any, case-sensitive) in `WI/policy/glob.go`
- [X] T032 [P] [US1] Implement issuer-kind presets (issuer for `github_actions` = `https://token.actions.githubusercontent.com`, `gitlab_com` = `https://gitlab.com`; suggested conditions; scoping claims; `requiresScoping`) per FR-006/FR-007 in `WI/policy/presets.go`
- [X] T033 [US1] Implement policy validation in `WI/policy/validate.go` covering data-model.md `TrustPolicy.Name`, `TrustPolicy.IssuerKind`, `TrustPolicy.IssuerURL` (normalized via T011; HTTPS unless `allow_insecure_hosts`; fixed to preset for shared kinds), `TrustPolicy.KeySet` (rejected for non-`kubernetes` kinds here; content validation is added in US4), `TrustPolicy.Audience` (non-empty, default `[server] root_url`), `TrustPolicy.Conditions` (count, FR-007 scoping for `github_actions`/`gitlab_com` per research R-17), `Condition.claim`, `Condition.operator`, `Condition.value`, `TrustPolicy.MaxLifetimeSeconds` (default from `default_policy_max_lifetime`), returning a `workload-identity.policy.scoping-required` error for unscoped shared-issuer policies
- [X] T034 [US1] Implement matching in `WI/policy/match.go` per research R-17: issuer equality, audience match on any `aud` value, condition evaluation with per-check results (`pass`/`fail` with expected+actual/`claim_absent`/`type_mismatch`), canonical stringification, specificity selection within one SA, ambiguity when matches span >1 SA (depends on T031)
- [X] T035 [US1] Implement `PolicyService` (create/get/list/update/delete/set-enabled, sets data-model.md `TrustPolicy.UID` as a generated short UID, `TrustPolicy.CreatedBy`/`TrustPolicy.UpdatedBy`, `TrustPolicy.Enabled` default true; verifies the SA exists in the caller's org per `TrustPolicy.ServiceAccountID`/`TrustPolicy.OrgID`; calls `snapshot.Invalidate()` after writes; logs CRUD under the `workload-identity` logger) in `WI/policy/service.go`
- [X] T036 [P] [US1] Implement the SSRF-guarded outbound client per research R-6 in `WI/issuer/outbound.go`: built from `httpclient.Provider`, `net.Dialer.Control` checking resolved IPs against the `[workload_identity]` allow/deny rules and built-in link-local/metadata blocks, HTTPS enforcement, ≤ 3 redirects with re-checks, `fetch_timeout`, error → category mapping (`dns_error`, `connection_refused`, `tls_error`, `timeout`, `http_status`, `invalid_document`, `destination_blocked`, `insecure_scheme`) without retaining bodies or headers
- [X] T037 [US1] Implement discovery + JWKS fetching (256 KB / 512 KB body limits, discovery `issuer` must equal requested issuer, public asymmetric keys only) in `WI/issuer/fetch.go` (depends on T036)
- [X] T038 [US1] Implement the per-issuer key cache per data-model.md `IssuerKeyCacheEntry` (`Key`, `Discovery`, `JWKS`, `FetchedAt`/`ExpiresAt`, `LastRefreshAttempt`, `LastError`) with `key_cache_ttl`, singleflight refresh, ≤ 1 refresh per 30 s on unknown `kid`, eviction of issuers absent from `RevocationSnapshot.EnabledIssuers`, and fetch-error metrics in `WI/issuer/keycache.go` (depends on T037)
- [X] T039 [P] [US1] Implement rate limiters per research R-15 (bounded LRU of `rate.Limiter`; post-verify key `sha256(iss|sub)` at `exchange_rate_limit`/min; client-IP key for unverified failures at `unverified_rate_limit`/min; `Retry-After` computation) in `WI/exchange/ratelimit.go`
- [X] T040 [P] [US1] Implement `glwi_` minting with `signingkeys.Service.GetOrCreatePrivateKey(ctx, "workload-identity", ES256)` and the claims from contracts/workload-token.md (data-model.md `WorkloadToken` fields `org_id`, `sa_uid`, `sa_id`, `role`, `pid`, `jti` ULID, `iat`, `nbf`, `exp`, `att` with strings ≤ 256 chars; lifetime = min(requested, policy max, instance max)) in `WI/token/mint.go`
- [X] T041 [P] [US1] Implement in-memory verification of `glwi_` tokens against `RevocationSnapshot.SigningJWKS` (refresh on unknown `kid` via singleflight ≤ 1/s; checks `typ`, `aud = grafana:workload-identity`, `iss = root_url`, `exp`) with no per-request DB/remote-cache reads in `WI/token/verify.go`
- [X] T042 [US1] Implement the exchange pipeline steps 1–8 and 10 from contracts/token-exchange.md "Ordered checks" in `WI/exchange/exchange.go`: form/size/structure checks, `alg` allow-list (RS/PS/ES 256/384/512, EdDSA) intersected with the issuer's key algorithms, `RevocationSnapshot.IssuerTrusted` gate before any fetch, signature via key cache, `exp` required + 60 s leeway, post-verify rate limit, candidate evaluation with the matcher, SA-enabled check, ambiguous-match failure, SA's own role as the granted role (role mapping is added in US2), mint, metrics and success log; generates `wix_` + ULID reference IDs per data-model.md `ExchangeRecord.ExchangeID` (depends on T034, T038, T039, T040)
- [X] T043 [US1] Implement a minimal public `error_description` builder (category text + token `iss`/`aud`/`sub` + reference ID; never policy/SA/org data) in `WI/exchange/describe.go` (US3 extends it with examined claim values)
- [X] T044 [US1] Implement the anonymous `POST /api/workload-identity/token` handler (form parsing per contracts/token-exchange.md, ignores cookies and `X-Grafana-Org-Id`, success JSON with `Cache-Control: no-store` / `Pragma: no-cache`, RFC 6749 error JSON with `exchange_id` and `failure_category`, `429` + `Retry-After`) in `WI/api/exchange.go`, registered without `reqSignedIn` from `WI/api/api.go`; if `pkg/api/api.go` needs an explicit anonymous route registration, add it there
- [X] T045 [US1] Implement policy CRUD handlers (`GET/POST …/policies`, `GET/PUT/PATCH/DELETE …/policies/:uid`, `201`/`409`/`400` per contracts/management-api.md, `warnings[]` array, `keySet` returned as key summaries) and `GET /api/workload-identity/presets` in `WI/api/policies.go`, registered with READ/MANAGE evaluators in `WI/api/api.go`
- [X] T046 [P] [US1] Add `ClientWorkloadIdentity = "auth.client.workload-identity"` to `pkg/services/authn/authn.go` and `WorkloadIdentityAuthModule = "workload_identity"` to `pkg/services/login/authinfo.go`
- [X] T047 [US1] Implement the authn client in `pkg/services/authn/clients/workload_identity.go` (priority 25; `Test` matches `glwi_` in Bearer or Basic `api_key`; `Authenticate` verifies via `WI/token/verify.go`, rejects when `X-Grafana-Org-Id` ≠ `org_id` with `workload-identity.token.org-mismatch`, returns identity `Type=service-account`, `ID=sa_id`, `OrgID=org_id`, `AuthenticatedBy=workload_identity`, `ClientParams{FetchSyncedUser:true, SyncPermissions:true}`, attribution fields in identity metadata; no last-used writes)
- [X] T048 [US1] Make `APIKey.Test` return false for `glwi_`-prefixed tokens in `pkg/services/authn/clients/api_key.go`
- [X] T049 [US1] Register the workload identity client (only when the feature is enabled) and a post-auth hook at priority 105 that, for `AuthenticatedBy=workload_identity`, rejects missing/disabled SAs (`workload-identity.token.revoked`) and sets the org role to `min(token role, SA current role)` in `pkg/services/authn/authnimpl/registration.go` (hook implementation in `pkg/services/authn/clients/workload_identity.go` or `pkg/services/authn/authnimpl/workload_identity_hook.go`), then run `make gen-go` if providers changed
- [X] T050 [US1] Add a test for the post-auth hook (SA disabled → rejected; SA role Editor + token Admin → effective Editor; runs after `FetchSyncedUserHook`) in `pkg/services/authn/authnimpl/workload_identity_hook_test.go`

### Implementation for User Story 1 — frontend (frontend PR)

- [X] T051 [P] [US1] Define TS types mirroring contracts/management-api.md (`TrustPolicy`, `TrustPolicyInput`, `Condition`, `Warning`, presets) in `public/app/features/serviceaccounts/workloadIdentity/types.ts`
- [X] T052 [US1] Create the RTK Query API (`createApi` + `createBaseQuery({ baseURL: '/api' })`) with endpoints for policies CRUD and presets in `FE/api.ts`, and register its reducer/middleware where other `createApi` slices are registered in `public/app/store/configureStore.ts` (or the root reducer used by existing RTK Query APIs)
- [X] T053 [US1] Implement `TrustPolicyEditor.tsx` (preset picker pre-filling issuer/audience and suggesting conditions, conditions list with `equals`/`glob`/`in`, max lifetime, client-side validation mirroring data-model.md `TrustPolicy.Name`, `TrustPolicy.Audience`, `Condition.claim`, `Condition.value` limits, server error display) in `FE/TrustPolicyEditor.tsx`, using `useStyles2` and `@grafana/i18n`
- [X] T054 [US1] Implement `TrustPoliciesTab.tsx` (list with enabled switch, edit, delete; manage actions hidden without MANAGE permission) in `FE/TrustPoliciesTab.tsx`
- [X] T055 [US1] Add the toggle-gated *Trust policies* tab to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`
- [X] T056 [P] [US1] RTL + MSW tests for the editor (preset fill, required fields, scoping-required server error shown) and tab (list, enable toggle, permission-based hiding) in `FE/TrustPolicyEditor.test.tsx` and `FE/TrustPoliciesTab.test.tsx`, following the `frontend-testing-strategy` skill

**Checkpoint**: Keyless CI for GitHub works end to end (quickstart S1). This is the MVP.

---

## Phase 4: User Story 2 - One service account, different roles for PR and main-branch runs (Priority: P1)

**Goal**: A policy's optional role mapping (JMESPath, same syntax as `role_attribute_path`) chooses `Viewer`/`Editor`/`Admin` per token, never above the SA's own role, with a save-time warning.

**Independent Test**: quickstart.md S2 — PR-ref token → `Viewer` and write `403`; main-ref token → `Admin`; Editor SA + mapping `Admin` → `mapped_role_exceeds_sa_role` and save warning `role_exceeds_service_account`; `GrafanaAdmin` → `invalid_role_mapping`; no mapping → SA role.

### Tests for User Story 2

- [X] T057 [P] [US2] Unit tests for role mapping (compile errors refused at save; empty result → SA role; `Viewer|Editor|Admin` exact after trim; `GrafanaAdmin`/`None`/typo/evaluation error → invalid; result above SA role → exceeds; literal extraction for warnings) in `WI/policy/rolemapping_test.go`
- [X] T058 [P] [US2] End-to-end API test for quickstart S2 in `pkg/tests/api/workloadidentity/rolemapping_test.go` (`TestIntegrationWorkloadIdentityRoleMapping`)

### Implementation for User Story 2

- [X] T059 [US2] Implement role mapping in `WI/policy/rolemapping.go`: compile check via the JMESPath engine behind `util.SearchJSONForStringAttr` for data-model.md `TrustPolicy.RoleMapping`, evaluation against verified claims, role comparison helper, and string-literal extraction for warnings (research R-12)
- [X] T060 [US2] Call the role-mapping compile check from `WI/policy/validate.go` and add the non-blocking `role_exceeds_service_account` warning (FR-017) to create/update results in `WI/policy/service.go`
- [X] T061 [US2] Add step 9 of the ordered checks (role mapping → `invalid_role_mapping` / `mapped_role_exceeds_sa_role`, never falling back to the SA role) to `WI/exchange/exchange.go` and increment `tokens_issued_total{role}` with the granted role
- [X] T062 [P] [US2] Add the role-mapping field (with help text showing the `ref == 'refs/heads/main' && 'Admin' || 'Viewer'` example) and warning rendering to `FE/TrustPolicyEditor.tsx`, with RTL test cases in `FE/TrustPolicyEditor.test.tsx` (frontend PR)

**Checkpoint**: US1 + US2 work independently; least-privilege PR runs are possible.

---

## Phase 5: User Story 3 - Pipeline author diagnoses a failed exchange from the job log (Priority: P2)

**Goal**: Safe, specific public failure descriptions with a reference ID; full expected-vs-actual diagnosis in the SA's *Exchanges* history and via **Check policy**.

**Independent Test**: quickstart.md S3 — each failure category produces the right public description without leaking policy/SA/org data; the reference finds a history entry with per-condition expected/actual; Check policy shows per-check results without writing history.

### Tests for User Story 3

- [X] T063 [P] [US3] Leak tests for `error_description` (for every category: contains category text, token `iss`/`aud`/`sub`, examined claim values only after verified signature, reference ID; never contains policy name/UID, SA name/ID/UID, org ID/name, expected values or candidate counts; identical output whether or not another org has policies for the issuer) in `WI/exchange/describe_test.go`
- [X] T064 [P] [US3] Unit tests for history attribution (named SA; each distinct SA owning an issuer-matching candidate gets its own record listing only its policies; unattributable → no record), claims truncation to 8 KB with marker, and absence of raw tokens in stored rows in `WI/history/recorder_test.go`
- [X] T065 [P] [US3] synctest test for the pruning job (runs every 10 m under `serverlock`, keeps newest `history_size` per SA) in `WI/history/prune_test.go`
- [X] T066 [P] [US3] End-to-end API test for quickstart S3 (categories: unmatched repository, expired, tampered signature, unknown `kid`, untrusted issuer with zero fake-issuer requests, audience mismatch, SA disabled; history detail as SA reader; lookup by reference; Check policy with `token` and with `exchangeId` leaves history count unchanged and does not consume the rate limit) in `pkg/tests/api/workloadidentity/diagnostics_test.go` (`TestIntegrationWorkloadIdentityDiagnostics`)

### Implementation for User Story 3

- [X] T067 [US3] Extend `WI/exchange/describe.go` to the full FR-025 rules in contracts/token-exchange.md (human-readable category; union of claim names examined by candidate policies' conditions with token values truncated to 256 chars, only after signature verification; only `iss`/`kid` for `malformed_token`/`signature_invalid`/`unknown_signing_key`/`issuer_not_trusted`; fixed `ambiguous_match` wording)
- [X] T068 [US3] Implement the history recorder in `WI/history/recorder.go` that builds rows per data-model.md `ExchangeRecord` (`ExchangeRecord.ServiceAccountID`, `ExchangeRecord.OrgID`, `ExchangeRecord.PolicyUID`, `ExchangeRecord.Outcome`, `ExchangeRecord.FailureCategory`, `ExchangeRecord.Details` JSON of candidates/checks/signature/mapped role, `ExchangeRecord.TokenHeader`, `ExchangeRecord.TokenClaims` capped at 8 KB with truncation marker, `ExchangeRecord.Issuer`/`Subject`, `ExchangeRecord.IssuedTokenID`, `ExchangeRecord.IssuedRole`, `ExchangeRecord.IssuedExpires`, `ExchangeRecord.Created`) applying the attribution rule; never stores raw identity or workload tokens
- [X] T069 [US3] Call the recorder from `WI/exchange/exchange.go` for every attributable outcome (success, failure, rate_limited) so the selected/best candidate and checks are persisted
- [X] T070 [P] [US3] Implement the serverlock-guarded pruning job (every 10 m, newest `history_size` per SA) in `WI/history/prune.go` and start it from `WI/service.go`
- [X] T071 [US3] Implement history handlers (`GET …/exchanges` with `outcome`/`policy`/`exchangeId`/paging, newest first; `GET …/exchanges/:exchangeId`; `GET /api/workload-identity/exchanges/:exchangeId` returning only records on SAs the caller can read in the current org, else `404`) in `WI/api/history.go`, registered in `WI/api/api.go`
- [X] T072 [US3] Implement Check policy in the service layer (`WI/policy/check.go`): accepts exactly one of `token`/`exchangeId` and one of `policyUid`/`policy`; verifies signature when a token is given (failed signature still yields condition results), uses stored claims and `from_record:<status>` for history entries; evaluates expiry, audience, conditions and role mapping; never mints, never records history, never touches the exchange rate limiter, never logs the pasted token
- [X] T073 [US3] Implement `POST …/check-policy` (MANAGE) in `WI/api/checks.go`, registered in `WI/api/api.go`
- [X] T074 [P] [US3] Add history/check-policy endpoints to `FE/api.ts` and types to `FE/types.ts` (frontend PR)
- [X] T075 [US3] Implement `ExchangesTab.tsx` (table with time, outcome, category, policy; search by reference ID; detail view listing each candidate policy and failed checks with expected vs actual, rendered as text) in `FE/ExchangesTab.tsx` and add the toggle-gated *Exchanges* tab to `public/app/features/serviceaccounts/ServiceAccountPage.tsx` (frontend PR)
- [X] T076 [US3] Implement `CheckPolicyDrawer.tsx` (paste token or pick history entry; per-check pass/fail, audience, signature, mapped role) in `FE/CheckPolicyDrawer.tsx`, launched from `FE/TrustPoliciesTab.tsx` and `FE/ExchangesTab.tsx` (frontend PR)
- [X] T077 [P] [US3] RTL + MSW tests for `ExchangesTab` (search by reference, expected/actual rendering) and `CheckPolicyDrawer` in `FE/ExchangesTab.test.tsx` and `FE/CheckPolicyDrawer.test.tsx` (frontend PR)

**Checkpoint**: Failed exchanges are self-diagnosable from the job log and the Exchanges tab.

---

## Phase 6: User Story 4 - Kubernetes operator in a private cluster (Priority: P2)

**Goal**: Kubernetes policies with reachable (operator-permitted) private issuers or pasted key sets; **Check issuer**; transparent key rotation.

**Independent Test**: quickstart.md S4 — Check issuer success for the fake issuer; `169.254.169.254` → `destination_blocked`; 404 → `http_status` + 404 without body; pasted key set exchange succeeds with the issuer stopped; rotated key exchange succeeds after one refresh.

### Tests for User Story 4

- [X] T078 [P] [US4] Unit tests for pasted key-set validation (≥ 1 public asymmetric key, any private material rejected, > 64 KB rejected, only for `kubernetes`) in `WI/policy/keyset_test.go`
- [X] T079 [P] [US4] Unit tests for Check issuer (result shape, category mapping, no body/header passthrough, 10/min per user via synctest) in `WI/issuer/check_test.go`
- [X] T080 [P] [US4] End-to-end API test for quickstart S4 (check-issuer success/blocked/404; pasted key set with fake issuer stopped; key rotation → exchange succeeds with exactly one extra JWKS fetch) in `pkg/tests/api/workloadidentity/kubernetes_test.go` (`TestIntegrationWorkloadIdentityKubernetes`)

### Implementation for User Story 4

- [X] T081 [US4] Implement pasted key-set validation for data-model.md `TrustPolicy.KeySet` in `WI/policy/keyset.go` and call it from `WI/policy/validate.go` (issuer URL still required for `iss` matching)
- [X] T082 [US4] Support pasted key sets in the key cache (entry key `policy:<uid>` per data-model.md `IssuerKeyCacheEntry.Key`, never fetched, replaced on policy update) in `WI/issuer/keycache.go` and select it from `WI/exchange/exchange.go` for candidates whose policy has a key set
- [X] T083 [US4] Implement Check issuer in `WI/issuer/check.go` (same outbound client and fetch path as exchanges, returns `ok`, `category`, `httpStatus`, `jwksUri`, key summaries `{kid, alg, kty}`, `algorithms`; per-user limiter at `check_issuer_rate_limit`/min)
- [X] T084 [US4] Implement `POST …/check-issuer` (MANAGE) in `WI/api/checks.go`
- [X] T085 [P] [US4] Implement `CheckIssuerPanel.tsx` (button in the editor, shows category, status, key-set location, key IDs, algorithms) and a pasted-key-set input for the Kubernetes preset in `FE/CheckIssuerPanel.tsx` and `FE/TrustPolicyEditor.tsx`, with RTL tests in `FE/CheckIssuerPanel.test.tsx` (frontend PR)

**Checkpoint**: Kubernetes workloads authenticate against private or offline issuers.

---

## Phase 7: User Story 6 - Lifecycle control and org-level kill switch (Priority: P2)

**Goal**: Disabling/deleting a policy or SA, lowering the SA role, or switching Workload Identity off for the org/instance blocks new exchanges immediately and outstanding tokens within 60 s on every replica.

**Independent Test**: quickstart.md S6 — for each cut-off action, a new exchange fails immediately and an existing `glwi_` token is rejected (or reduced) within 60 s, including on a second replica that did not process the change; instance off → routes `404`, tokens `401`.

### Tests for User Story 6

- [X] T086 [P] [US6] synctest tests for token revocation through the snapshot (policy disabled/deleted, org switched off → rejected after the next refresh ≤ 60 s; unknown `pid` with `iat` newer than `LoadedAt` triggers a single on-demand refresh, not a rejection) in `WI/revocation/revocation_test.go`
- [X] T087 [P] [US6] End-to-end API test for quickstart S6 using two `testinfra` servers sharing one database (each cut-off action; verification on the replica that did not process the change; role lowered → reduced permissions; org switch off → exchange `org_disabled` and token `401`) in `pkg/tests/api/workloadidentity/revocation_test.go` (`TestIntegrationWorkloadIdentityRevocation`)
- [X] T088 [P] [US6] API test that with the toggle or `[workload_identity] enabled` off, exchange/management/history routes return `404` and a previously minted `glwi_` token is `401` in `pkg/tests/api/workloadidentity/disabled_test.go` (`TestIntegrationWorkloadIdentityDisabled`)

### Implementation for User Story 6

- [X] T089 [US6] Enforce snapshot-based acceptance in `pkg/services/authn/clients/workload_identity.go` (`pid` active and belongs to token org+SA, org not in `RevocationSnapshot.DisabledOrgs`, feature enabled; else `workload-identity.token.revoked` / `workload-identity.disabled`; on unknown `pid` with recent `iat` trigger the snapshot's on-demand refresh once)
- [X] T090 [US6] Implement `OrgSettingService` (get/set data-model.md `OrgSetting.Enabled` with `OrgSetting.UpdatedBy`/`OrgSetting.Updated`, `snapshot.Invalidate()`, logged under `workload-identity`) in `WI/orgsetting.go`
- [X] T091 [US6] Implement `GET/PUT /api/org/workload-identity` (`orgs:read` / `orgs:write`, response `{enabled, instanceEnabled}`) in `WI/api/orgsetting.go`, registered in `WI/api/api.go`
- [X] T092 [US6] Make the exchange fail with `org_disabled` for candidates in disabled orgs and `service_account_disabled` for disabled SAs, choosing the most relevant category per step 8 of contracts/token-exchange.md, in `WI/exchange/exchange.go`
- [X] T093 [US6] Delete the SA's policies and exchange history when a service account is deleted (in the same deletion flow, then `snapshot.Invalidate()`) in `pkg/services/serviceaccounts/manager/service.go` (via a `WI` deletion hook interface to avoid an import cycle)
- [X] T094 [P] [US6] Add `workload_identity_policy`, `workload_identity_exchange` and `workload_identity_org_setting` (`org_id`) to the org-deletion cleanup table list in `pkg/services/org/orgimpl/store.go`
- [X] T095 [P] [US6] Add the org-level Workload Identity switch (visible only to org admins when the toggle is on; RTK Query endpoint in `FE/api.ts`) to `public/app/features/org/OrgDetailsPage.tsx` via a new `public/app/features/org/WorkloadIdentitySwitch.tsx`, with an RTL test in `public/app/features/org/WorkloadIdentitySwitch.test.tsx` (frontend PR)

**Checkpoint**: Every cut-off action takes effect within the 60 s bound across replicas.

---

## Phase 8: User Story 5 - Trusting every pipeline on a private, single-tenant issuer (Priority: P3)

**Goal**: Condition-less policies for single-tenant issuer kinds are accepted with a visible warning; shared issuers stay refused without scoping (FR-007 enforcement from US1).

**Independent Test**: quickstart.md S5 — `gitlab_self_managed` policy with no conditions → `201` + `no_conditions` warning and tokens from two projects succeed; `github_actions` policy without scoping → `400 workload-identity.policy.scoping-required`.

### Tests for User Story 5

- [X] T096 [P] [US5] Unit tests for save-time warnings (`no_conditions` for non-shared kinds; `unscoped_shared_issuer_like` for `generic_oidc` policies whose issuer equals a shared issuer or looks like GitHub Enterprise Server without a scoping condition) and preview text in `WI/policy/warnings_test.go` and `WI/policy/presets_test.go`
- [X] T097 [P] [US5] End-to-end API test for quickstart S5 in `pkg/tests/api/workloadidentity/unscoped_test.go` (`TestIntegrationWorkloadIdentityUnscoped`)

### Implementation for User Story 5

- [X] T098 [US5] Implement `no_conditions` and `unscoped_shared_issuer_like` warnings in `WI/policy/warnings.go` and return them from create/update in `WI/policy/service.go`
- [X] T099 [US5] Implement the human-readable `preview` string generator (explains `*` vs `**`, namespace-wide `system:serviceaccount:<ns>:*`, and "accepts every token from this issuer" for empty conditions) in `WI/policy/presets.go` and populate `TrustPolicy.preview` in `WI/api/policies.go`
- [X] T100 [P] [US5] Implement `ConditionsPreview.tsx` (live preview while editing, prominent warning for empty conditions) and use it in `FE/TrustPolicyEditor.tsx`, with RTL tests in `FE/ConditionsPreview.test.tsx` (frontend PR)

**Checkpoint**: Single-tenant issuers can be trusted wholesale with a clear warning.

---

## Phase 9: User Story 7 - One pipeline managing several orgs (Priority: P3)

**Goal**: Naming a service account restricts evaluation; cross-SA matches are refused as ambiguous with an actionable message; workload tokens are bound to their org even when an org header is sent.

**Independent Test**: quickstart.md S7 — two orgs trusting the same repository: no `service_account` → `ambiguous_match`; each SA UID → success, token valid only in its org; `X-Grafana-Org-Id` of the other org → `401 workload-identity.token.org-mismatch`, same org → `200`.

### Tests for User Story 7

- [X] T101 [P] [US7] Unit tests for the `service_account` parameter (restricts candidates to that SA's enabled policies; unknown UID indistinguishable from `no_matching_policy`) and ambiguity across SAs in the same org and across orgs in `WI/exchange/exchange_test.go`
- [X] T102 [P] [US7] End-to-end API test for quickstart S7 in `pkg/tests/api/workloadidentity/multiorg_test.go` (`TestIntegrationWorkloadIdentityMultiOrg`)

### Implementation for User Story 7

- [X] T103 [US7] Support the optional `service_account` form parameter in `WI/api/exchange.go` and restrict candidate selection to that SA's enabled policies in `WI/exchange/exchange.go`, with unknown UIDs producing the same response as `no_matching_policy` (no existence oracle)
- [X] T104 [US7] Ensure the `ambiguous_match` description instructs the caller to pass `service_account` and that each involved SA gets its own history record listing only its policies, in `WI/exchange/describe.go` and `WI/history/recorder.go`

**Checkpoint**: All user stories are independently functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Observability, audit, docs, generated artefacts and final validation

- [X] T105 [P] Add request-log attribution fields (`workloadPolicy`, `workloadIssuer`, `workloadSubject`, `workloadRepository|workloadProject`, `workloadRef`, `workloadRun`) for workload-token requests (FR-031) in `pkg/services/authn/clients/workload_identity.go` and the request-logging context used by `pkg/middleware/loggermw/logger.go`
- [X] T106 [P] Emit audit events for policy create/update/delete/enable/disable, org switch changes and successful exchanges where an audit hook exists (FR-039) in `WI/audit.go`, called from `WI/policy/service.go`, `WI/orgsetting.go` and `WI/exchange/exchange.go`
- [X] T107 [P] Report usage stats (policies per issuer kind, orgs with the feature switched off; aggregates only) via the usage-stats registry in `WI/usagestats.go`
- [X] T108 [P] Add swagger annotations (tag `workload_identity`) for every route in `WI/api/*.go` and regenerate `public/api-merged.json` / `public/openapi3.json` with `make swagger-gen`
- [X] T109 [P] Add a test that greps server logs, metric output and all error bodies from the API tests for `glwi_` and the presented identity token (FR-038) in `pkg/tests/api/workloadidentity/noleak_test.go`
- [X] T110 [P] Write user documentation (setting up policies, presets, exchange contract for client authors, troubleshooting by reference ID, operator outbound rules) following `docs/AGENTS.md` in `docs/sources/administration/service-accounts/workload-identity/index.md`
- [X] T111 [P] Document the `[workload_identity]` settings in `docs/sources/setup-grafana/configure-grafana/_index.md` following `docs/AGENTS.md`
- [X] T112 Run `make i18n-extract` to update `public/locales/en-US/grafana.json`, then `pnpm typecheck`, `pnpm lint` and `pnpm exec jest --no-watch public/app/features/serviceaccounts public/app/features/org` (frontend PR)
- [X] T113 Run `make gen-go`, `make gen-feature-toggles`, `make lint-go` and `go test ./pkg/services/serviceaccounts/workloadidentity/... ./pkg/services/authn/... ./pkg/setting/` and fix findings (backend PRs)
- [ ] T114 Execute quickstart.md S1–S8 manually (including the S8 DB-read comparison against `glsa_` at 2,000 req/s for SC-004 and p95 exchange latency < 500 ms for SC-005) and record results in the PR description; stop for human approval before any `git push` (G13)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T006 is a human gate that blocks merging, not further local work.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational. MVP.
- **US2 (Phase 4)**: Depends on Foundational and on US1's exchange pipeline (T042) and validator (T033) — it adds a step to them.
- **US3 (Phase 5)**: Depends on US1 (extends `describe.go`, hooks into `exchange.go`); independent of US2 except that Check policy shows the mapped role when US2 is present.
- **US4 (Phase 6)**: Depends on US1 (key cache, outbound client, validator).
- **US6 (Phase 7)**: Depends on US1 (authn client, exchange); uses the Foundational snapshot.
- **US5 (Phase 8)**: Depends on US1 (validator, presets, policy API).
- **US7 (Phase 9)**: Depends on US1 (exchange, matcher ambiguity) and benefits from US3 (history per SA) for T104.
- **Polish (Phase 10)**: Depends on all desired stories.

### User Story Dependencies (completion order)

```text
Setup → Foundational → US1 (P1, MVP)
                         ├─→ US2 (P1)
                         ├─→ US3 (P2) ──→ US7 (P3, T104 history part)
                         ├─→ US4 (P2)
                         ├─→ US6 (P2)
                         └─→ US5 (P3)
                                         → Polish
```

### Within Each User Story

- Tests first (they should fail until the implementation lands)
- Pure logic (policy/, issuer/, token/) → service → exchange pipeline → API handlers → authn integration → frontend (separate PR)
- `WI/exchange/exchange.go` is edited by US1, US2, US3, US4, US6 and US7 — those edits are sequential, never [P]

### Delivery as PRs (plan.md Structure Decision)

1. Backend PR 1: T001–T020, T021–T023, T031–T035, T045 (toggle, config, migrations, store, policy validation + CRUD API)
2. Backend PR 2: T024–T026, T036–T039, T042–T044 (+ US2, US3, US4 exchange-side tasks)
3. Backend PR 3: T027–T028, T040–T041, T046–T050 (+ US6 revocation)
4. Backend PR 4: remaining management API, swagger, polish
5. Frontend PR: all "(frontend PR)" tasks

### Parallel Opportunities

- Setup: T002, T003/T004, T005, T007 in parallel after T001
- Foundational: T009, T010, T011, T012 in parallel after T008; T016 and T020 in parallel with T013–T015
- US1: all tests T021–T030 in parallel; T031, T032, T036, T039, T040, T041, T046 in parallel; frontend T051 in parallel with backend
- After US1: US2, US3, US4, US5, US6 can be staffed in parallel, coordinating sequential edits to `WI/exchange/exchange.go`, `WI/policy/validate.go` and `WI/api/api.go`

---

## Parallel Example: User Story 1

```bash
# Tests together:
Task: "T021 glob tests in WI/policy/glob_test.go"
Task: "T022 matching tests in WI/policy/match_test.go"
Task: "T024 outbound guard tests in WI/issuer/outbound_test.go"
Task: "T025 key cache synctest tests in WI/issuer/keycache_test.go"
Task: "T027 token mint/verify tests in WI/token/token_test.go"

# Independent building blocks together:
Task: "T031 glob in WI/policy/glob.go"
Task: "T032 presets in WI/policy/presets.go"
Task: "T036 outbound client in WI/issuer/outbound.go"
Task: "T039 rate limiters in WI/exchange/ratelimit.go"
Task: "T040 minting in WI/token/mint.go"
Task: "T041 verification in WI/token/verify.go"
Task: "T046 authn/login constants"
```

## Parallel Example: User Story 3

```bash
Task: "T063 describe leak tests in WI/exchange/describe_test.go"
Task: "T064 recorder tests in WI/history/recorder_test.go"
Task: "T065 prune synctest in WI/history/prune_test.go"
Task: "T070 prune job in WI/history/prune.go"
Task: "T074 FE api/types for history"
```

## Parallel Example: User Story 6

```bash
Task: "T086 revocation synctest tests in WI/revocation/revocation_test.go"
Task: "T088 disabled-feature API test in pkg/tests/api/workloadidentity/disabled_test.go"
Task: "T094 org deletion cleanup in pkg/services/org/orgimpl/store.go"
Task: "T095 org switch UI in public/app/features/org/WorkloadIdentitySwitch.tsx"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup (request the human golden-file regeneration at T006 early)
2. Phase 2 Foundational
3. Phase 3 US1 → validate with quickstart S1 and `TestIntegrationWorkloadIdentityExchange`
4. **STOP and VALIDATE**: Keyless GitHub Actions works end to end with the SA's own role; FR-007 scoping and ambiguity protection are already enforced

### Incremental Delivery

1. Setup + Foundational → feature switchable, schema present
2. US1 → MVP (keyless CI)
3. US2 → least-privilege role mapping (both P1 stories = public-preview minimum)
4. US3 + US6 → diagnostics and incident-response cut-offs (security sign-off prerequisites)
5. US4 → Kubernetes / private issuers
6. US5, US7 → convenience for single-tenant issuers and multi-org pipelines
7. Polish → docs, swagger, audit, usage stats, performance validation

### Parallel Team Strategy

1. Team completes Setup + Foundational together
2. One developer finishes US1 backend while another builds the US1 frontend against the contract
3. After US1: Developer A US2 → US5; Developer B US3 → US7; Developer C US4; Developer D US6

---

## Notes

- [P] = different files, no dependency on incomplete tasks
- `WI/` = `pkg/services/serviceaccounts/workloadidentity/`; `FE/` = `public/app/features/serviceaccounts/workloadIdentity/`
- Field constraints are canonical in data-model.md; tasks cite `Entity.field` instead of restating them
- Commit after each task or logical group; stop at each checkpoint to validate the story on its own
- Do not regenerate the migration golden file (T006) and do not push without human approval

---

## Implementation Decisions (recorded during /speckit-implement)

Nobody was available to answer questions during implementation; these decisions were made and are recorded here:

- **T007 / T017**: The sub-packages were created directly with their real contents rather than as empty skeletons. `ProvideService` lives in `WI/wiimpl/service.go` rather than `WI/service.go`, because the root package defines the interfaces and domain types that every sub-package imports; putting the wiring there would create import cycles.
- **T018**: The providers are registered in `pkg/server/wire_core.go` and `pkg/server/bootstrap/wire/sets.go` (where this repository keeps its OSS wire sets) and the background service is registered in `pkg/registry/backgroundsvcs/background_services.go`.
- **T019**: `WI/api` registers its own routes through `routing.RouteRegister` instead of being mounted from `pkg/services/serviceaccounts/api/api.go`. Mounting it there would create a wire cycle (serviceaccounts API → workload identity → serviceaccounts manager).
- **T093**: SA deletion cleanup goes through a new `serviceaccounts.DeletionHookRegistry` that the serviceaccounts manager calls after the store deletes the SA. This keeps the manager from importing the workload identity package.
- **Data model**: `workload_identity_exchange` has a unique index on `(exchange_id, service_account_id)`, not on `exchange_id` alone. An ambiguous match writes one record per involved service account, all with the same reference ID (FR-024, T104).
- **T042 / T026**: Tokens with `alg: none` or an HMAC algorithm are refused with `malformed_token`, because the algorithm allow-list check runs as part of structural validation, before any issuer lookup.
- **T043 / T067**: The public `error_description` lists a fixed set of well-known claims (`iss`, `aud`, `sub`, `repository`, `ref`, …) and only after the signature has been verified. It does not use the union of claims examined by the candidates' conditions. The spec says descriptions must never reveal anything about other orgs' policies, and a union would vary with which policies exist. This is the stricter reading of FR-025.
- **T047 / T049**: The workload identity authn client is always registered. When the feature is off, it claims `glwi_` credentials and returns `workload-identity.disabled` (`401`), so a `glwi_` token never falls through to the API-key client (US6 #4).
- **T045**: A `PUT` to a `kubernetes` policy that leaves out `keySet` keeps the stored key set, because the API never returns private or full key material that a client could send back.
- **T072**: Check policy fetches issuer keys only when the issuer is trusted by an enabled policy in the snapshot, or when the token is checked against a stored or inline policy. This uses the same SSRF-guarded client as the exchange.
- **T108**: The repository's generation target is `make openapi3-gen` (it runs swagger generation, then the OpenAPI 3 conversion).
- **T026 / T101 (bug found by the tests)**: When `service_account` is set and no policy matches, the exchange still verifies the signature, expiry and per-subject rate limit before failing with `no_matching_policy`. Before this fix, the error was shorter and unverified for unknown accounts, so callers could tell which service accounts exist.
- **T023 / T097 (bug found by the tests)**: The FR-007 scoping requirement is applied by issuer, not only by kind. A `generic_oidc` policy pointing at `https://token.actions.githubusercontent.com` or `https://gitlab.com` is refused without a scoping condition.
- **T045**: Listing the policies of a service account that does not exist (or is in another org) returns `404`, the same as creating one.
- **T087**: Each e2e test starts its own server, because a second `testinfra` server in the same process broke the first one's authentication. The e2e test covers each cut-off through the snapshot refresh on one server. Snapshot behaviour across replicas is covered by the synctest revocation tests (T086): a snapshot that loaded before a change still accepts the token, and rejects it within one refresh interval; an unknown `pid` minted after the snapshot loaded triggers one on-demand refresh.
- **T088**: When the feature is off, `POST /api/workload-identity/token` returns `401` rather than `404`, because Grafana rejects unauthenticated requests to unregistered routes before routing. The management and history routes return `404` for signed-in users.
- **FR-030 note**: Disabled or deleted service accounts and lowered SA roles are enforced through `FetchSyncedUserHook`, the same per-request path that `glsa_` tokens use. Policy, org and issuer cut-offs come from the in-memory revocation snapshot.
- **T006 (open)**: This is a human gate. `TestOSSMigrationIDsGolden` fails as expected and lists the new migration IDs. The golden file was **not** regenerated. A human must review the migration and run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`.
- **T114 (open)**: The manual quickstart run, including the 2,000 req/s DB-read comparison (SC-004) and p95 latency (SC-005), needs a deployed environment and an operator. The automated quickstart scenarios are covered by the `pkg/tests/api/workloadidentity` tests.
