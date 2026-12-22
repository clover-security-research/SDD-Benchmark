---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec does not ask for TDD explicitly, but `AGENTS.md` requires tests for new functionality (Go: `testing/synctest` instead of sleeps; frontend: the `frontend-testing-strategy` skill), and plan.md (Constitution Check G2, G11) and research.md R18 set out the test approach. Tests are written before the implementation they cover in each story and must fail first.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Web application inside the Grafana monorepo (plan.md "Project Structure"):

- Backend domain package: `pkg/services/workloadidentity/` (subpackages `policy/`, `issuer/`, `wtoken/`, `database/`, `workloadidentityimpl/`, `api/`)
- Backend integration points: `pkg/services/authn/`, `pkg/services/serviceaccounts/`, `pkg/services/accesscontrol/`, `pkg/services/sqlstore/migrations/`, `pkg/setting/`, `pkg/server/`
- End-to-end API tests: `pkg/tests/api/workloadidentity/`
- Frontend: `public/app/features/serviceaccounts/workloadIdentity/` (ships as a **separate frontend PR** after the backend, per AGENTS.md and research.md R17)

## Decisions made while generating tasks

Nobody was available to answer questions, so these choices were made here and are recorded for `/speckit-analyze` and `/speckit-implement`:

1. **Owner pinning (FR-008) and reserved issuers (FR-009) are in US1**, not US5. A GitHub Actions policy must not be creatable without them, so the MVP has to include them. US5 covers only policies *without* conditions (`acknowledgeUnrestricted`) and the warning UI.
2. **Org binding (FR-024), ambiguity refusal (FR-018) and the `service_account` parameter are in US1**, because without them the MVP would have a cross-org security gap. US7 adds the remaining org-selection paths (`/apis` namespace, `targetOrgId`) and the multi-org end-to-end coverage.
3. **The revocation snapshot (FR-025) is built in US1**, because the authn client gets the service account's login, name and current role from it (research.md R11). US6 adds local invalidation on writes and the end-to-end revocation tests.
4. **The issuer key cache, including the forced refresh on unknown `kid` (FR-011), is built in US1** (one file); US4 adds pasted key sets, Check issuer and the rotation tests.
5. **A basic `error_description` (category + reference ID) is in US1** (US1 scenario 5); the per-claim detail and redaction rules (FR-019) are in US3.
6. **Exchange rate limiting (FR-020) and request-log attribution (FR-037)** are not tied to a single story, so they are in the final cross-cutting phase. The generic keyed limiter is foundational because Check issuer (US4) and Check policy (US6) also use it.
7. **Frontend tasks sit in the story they serve**, but all of them go into one frontend PR that is opened after the backend PRs, per AGENTS.md.
8. Code comments follow AGENTS.md: only *why* comments, never links (plan.md gate G6). No `git push` without human approval (gate G7).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gates, configuration and the test OIDC issuer that every story uses

- [ ] T001 Register the `workloadIdentity` feature toggle (stage experimental, owner `identityAccessTeam`, `Expression: "false"`, Go and React generation) in `pkg/services/featuremgmt/registry.go` per contracts/configuration.md and research.md R15, then run `make gen-feature-toggles` and commit the generated files
- [ ] T002 [P] Create `pkg/setting/setting_workload_identity.go` that parses `[workload_identity]` into `cfg.WorkloadIdentity` (`Enabled`, `MaxWorkloadTokenLifetime`, `IssuerCacheTTL`, `ExchangeRateLimit`, `ExchangeRateLimitPerIP`, `HistorySize`, `AllowInsecureHTTPIssuers`, `BlockedCIDRs`) with the defaults and validation ranges in contracts/configuration.md (invalid values log an error and fall back to defaults, following `pkg/setting/setting_jwt.go`), and call it from the config load in `pkg/setting/setting.go`
- [ ] T003 [P] Write unit tests for defaults, env overrides, range validation and CIDR parsing in `pkg/setting/setting_workload_identity_test.go`
- [ ] T004 [P] Add the `[workload_identity]` section with comments exactly as in contracts/configuration.md to `conf/defaults.ini` and a commented-out copy to `conf/sample.ini`
- [ ] T005 [P] Create the test OIDC issuer helper in `pkg/tests/api/workloadidentity/testissuer/` (`issuer.go`: `httptest.NewTLSServer` serving `/.well-known/openid-configuration` and `/keys`, minting tokens with chosen claims, `alg` (incl. `none`/`HS256`), `exp`/`nbf`, key rotation, access log of fetches; `main.go`: standalone `serve`/`mint`/`rotate` commands as in quickstart.md §1)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Models, storage, migrations, RBAC, metrics and DI that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T006 Create the Go models in `pkg/services/workloadidentity/models.go`: `TrustPolicy` with every field of data-model.md TrustPolicy (`TrustPolicy.UID`, `TrustPolicy.OrgID`, `TrustPolicy.ServiceAccountID`, `TrustPolicy.Name`, `TrustPolicy.Enabled`, `TrustPolicy.IssuerKind`, `TrustPolicy.Issuer`, `TrustPolicy.Audience`, `TrustPolicy.Conditions`, `TrustPolicy.RoleMapping`, `TrustPolicy.MaxLifetimeSeconds`, `TrustPolicy.JWKS`, `TrustPolicy.CreatedBy`, `TrustPolicy.Created`, `TrustPolicy.Updated`); `Condition` with data-model.md Condition.claim, Condition.operator, Condition.value, Condition.values (JSON tags `claim`, `operator`, `value`, `values`); `ExchangeRecord` with every field of data-model.md ExchangeRecord; `IssuerKind` constants for data-model.md TrustPolicy.IssuerKind; `Outcome` constants for data-model.md ExchangeRecord.Outcome; and the create/replace/patch/response DTOs from contracts/management-api.md (incl. `acknowledgeUnrestricted`)
- [ ] T007 [P] Create `errutil` errors with the message IDs listed in contracts/management-api.md (validation, `policy-limit`, `policy-not-found`) and contracts/workload-token.md (`token-invalid`, `token-expired`, `token-revoked`, `org-mismatch`) in `pkg/services/workloadidentity/errors.go`
- [ ] T008 Define the `Service`, `PolicyStore`, `ExchangeStore`, `RevocationChecker` and `AuditSink` (`ExchangeSucceeded`, `PolicyChanged`) interfaces in `pkg/services/workloadidentity/workloadidentity.go` (depends on T006)
- [ ] T009 [P] Create the migrator migrations for `workload_identity_trust_policy` and `workload_identity_exchange` in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`, using the column types and lengths of data-model.md TrustPolicy.ID, TrustPolicy.UID, TrustPolicy.OrgID, TrustPolicy.ServiceAccountID, TrustPolicy.Name, TrustPolicy.Enabled (default true), TrustPolicy.IssuerKind, TrustPolicy.Issuer, TrustPolicy.Audience, TrustPolicy.Conditions, TrustPolicy.RoleMapping (nullable), TrustPolicy.MaxLifetimeSeconds, TrustPolicy.JWKS (nullable), TrustPolicy.CreatedBy, TrustPolicy.Created, TrustPolicy.Updated and ExchangeRecord.ID, ExchangeRecord.RefID, ExchangeRecord.OrgID, ExchangeRecord.ServiceAccountID, ExchangeRecord.PolicyUID (nullable), ExchangeRecord.PolicyName (nullable), ExchangeRecord.Outcome, ExchangeRecord.Reason, ExchangeRecord.Checks, ExchangeRecord.Claims, ExchangeRecord.Issuer, ExchangeRecord.Subject, ExchangeRecord.TokenID (nullable), ExchangeRecord.Role (nullable), ExchangeRecord.ExpiresAt (nullable), ExchangeRecord.Created, plus all indexes listed in data-model.md §1 and §3
- [ ] T010 Register the new migrations in `pkg/services/sqlstore/migrations/migrations.go` and update any golden migration-ID test data so `go test ./pkg/services/sqlstore/migrations/ -run TestMigrations` passes (depends on T009)
- [ ] T011 Implement the SQL store in `pkg/services/workloadidentity/database/store.go`: policy create (generate data-model.md TrustPolicy.UID with `util.GenerateShortUID()`; enforce the 20-per-service-account invariant from data-model.md §1 inside the create transaction with a locked count, returning `workloadidentity.policy-limit`; map the unique index on data-model.md TrustPolicy.Name to `workloadidentity.name-taken`), get/list by service account, update, set enabled, delete; `ListEnabledByIssuer(iss, saUID?)` that joins `user` to keep only enabled service accounts (data-model.md §9 step 1); exchange insert that prunes rows beyond `history_size` in the same transaction (data-model.md §3 Retention); exchange list with `limit`/`before` cursor and get by data-model.md ExchangeRecord.RefID; delete-by-service-account and delete-by-org (depends on T006, T008, T010)
- [ ] T012 [P] Write `TestIntegration*` store tests (DB matrix) for CRUD, unique name, 20-policy limit under concurrency, issuer lookup excluding disabled policies and disabled service accounts, history pruning to `history_size`, cursor paging and cascade deletes in `pkg/services/workloadidentity/database/store_test.go`
- [ ] T013 [P] Add the action constants `serviceaccounts.trustpolicies:read`, `serviceaccounts.trustpolicies:write`, `serviceaccounts.workloadidentity.settings:read` and `serviceaccounts.workloadidentity.settings:write` in `pkg/services/serviceaccounts/models.go` per research.md R14
- [ ] T014 Add `trustpolicies:read` to the managed **Edit** action set and `:read` + `:write` to the managed **Admin** action set in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go` (depends on T013)
- [ ] T015 Grant `trustpolicies:read` (and `workloadidentity.settings:read`) in `fixed:serviceaccounts:reader`, both trust-policy actions in `fixed:serviceaccounts:writer`, and add the new fixed role `fixed:serviceaccounts.workloadidentity:writer` (granted to `Admin`) in `pkg/services/serviceaccounts/manager/roles.go` (depends on T013)
- [ ] T016 Create the managed-role backfill code migration `pkg/services/sqlstore/migrations/accesscontrol/workload_identity_permissions.go` (modelled on `service_account_action_set_migration.go`) that adds the granular permissions to existing `managed:%` roles holding service-account view/admin permissions on `serviceaccounts:id:%`, register it in `pkg/services/sqlstore/migrations/migrations.go`, and add a `TestIntegration*` test next to it (depends on T013)
- [ ] T017 [P] Add cascade deletes of both new tables: in `deleteServiceAccount` in `pkg/services/serviceaccounts/database/store.go` (by `service_account_id`) and in the org deletion table list in `pkg/services/org/orgimpl/store.go` (by `org_id`)
- [ ] T018 [P] Create a generic per-key token-bucket limiter (`golang.org/x/time/rate` in a `localcache` map with 10-minute idle TTL, returning the retry-after duration) in `pkg/services/workloadidentity/workloadidentityimpl/ratelimit.go` with `testing/synctest` tests in `ratelimit_test.go` (research.md R12)
- [ ] T019 [P] Register the five metric families with enum-only labels through the injected `prometheus.Registerer` in `pkg/services/workloadidentity/workloadidentityimpl/metrics.go`, per contracts/configuration.md and research.md R16, checked against `contribute/backend/instrumentation.md`
- [ ] T020 [P] Create the OSS no-op `AuditSink` in `pkg/services/workloadidentity/workloadidentityimpl/audit_noop.go`
- [ ] T021 Create the Wire provider `ProvideService` in `pkg/services/workloadidentity/workloadidentityimpl/service.go` (store, cfg, features, kvstore, signingkeys, httpclient provider, metrics, audit sink) with `IsOrgEnabled(ctx, orgID)` reading the kvstore value described in data-model.md OrgWorkloadIdentitySetting (namespace `workload-identity`, key `enabled`; a missing key means enabled), bind the interfaces and the no-op audit sink in `pkg/server/wire.go`, then run `make gen-go` (depends on T008, T011, T019, T020)
- [ ] T022 [P] Expose `serviceAccountWorkloadIdentityEnabled` (true only when the toggle and `[workload_identity] enabled` are both on; distinct from the Azure `workloadIdentityEnabled`) in `pkg/api/dtos/frontend_settings.go` and `pkg/api/frontendsettings/frontendsettings.go`, with a case in `pkg/api/frontendsettings/frontendsettings_test.go`
- [ ] T023 [P] Add the field to `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`, and the four new actions to `AccessControlAction` in `public/app/types/accessControl.ts` (frontend PR)

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - A CI job calls Grafana with no stored Grafana secret (Priority: P1) 🎯 MVP

**Goal**: A service account manager creates a trust policy; a workload exchanges its verified OIDC token at `POST /api/workload-identity/token` for a `glwi_` token that authenticates as the service account in its org.

**Independent Test**: Create a service account and one policy pinned to `repository equals kestrel/observability-as-code` for the test issuer. Exchange a valid token and call `/api/search` with the result (200, as the service account). A token from `kestrel/other-repo` is refused with `invalid_grant`; tampered, `none`, `HS256` and expired tokens fail with `signature/expiry check failed` (quickstart.md V1).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [ ] T024 [P] [US1] Unit tests for the glob matcher (`*` stops at `/`, `**` crosses `/`, regex metacharacters are literal, anchoring) in `pkg/services/workloadidentity/policy/glob_test.go`
- [ ] T025 [P] [US1] Unit tests for audience matching against string and list `aud`, and for `equals`/`glob`/`in` against string, list, missing and non-string claims with reasons `mismatch`/`missing`/`not_a_string` in `pkg/services/workloadidentity/policy/evaluate_test.go`
- [ ] T026 [P] [US1] Unit tests for candidate selection: most conditions wins, then greatest `updated`, then greatest `id`; matches across two service accounts without `service_account` → `ambiguous`; lifetime computation and invalid `requested_lifetime` (data-model.md §9) in `pkg/services/workloadidentity/policy/select_test.go`
- [ ] T027 [P] [US1] Unit tests for policy validation: issuer normalization, fixed issuers for `github_actions`/`gitlab_com`, reserved issuers for other kinds, owner-pinning cases from research.md R7 (`kestrel/*` ok, `*/repo`, `kes*`, `**` rejected; ID claims need `equals`/`in` without `*`), condition shape limits, audience default, lifetime bounds in `pkg/services/workloadidentity/policy/validate_test.go`
- [ ] T028 [P] [US1] Unit tests for the restricted fetcher (blocked link-local/metadata/unspecified/multicast and `blocked_cidrs` after DNS resolution via a fake resolver, `https`-only unless allowed, ≤3 redirects re-checked, 1 MiB limit, 5 s timeout with `testing/synctest`, each classified error from research.md R5) in `pkg/services/workloadidentity/issuer/fetcher_test.go`
- [ ] T029 [P] [US1] Unit tests for the key cache (TTL expiry, stale keys kept on refresh failure until TTL then `keys_unavailable`, ≤1 forced refresh per 30 s per issuer on unknown `kid`, singleflight collapse, discovery `issuer` mismatch rejected) with `testing/synctest` in `pkg/services/workloadidentity/issuer/cache_test.go`
- [ ] T030 [P] [US1] Unit tests for token verification (allowed algorithms only, `none`/`HS*` rejected, JWK `use`/`alg` respected, `exp` required, 60 s leeway on `exp`/`nbf`) in `pkg/services/workloadidentity/issuer/verify_test.go`
- [ ] T031 [P] [US1] Unit tests for `glwi_` sign/verify and domain separation (wrong prefix, `typ`, `kid` prefix, `aud`, `iss`, expired; an ID token and an `at+jwt` token are rejected; a `glwi_` token is rejected by the ID-token verifier) in `pkg/services/workloadidentity/wtoken/token_test.go`
- [ ] T032 [P] [US1] Unit tests for the revocation snapshot (hit needs no store call, miss runs one batched load, 30 s TTL + jitter with `testing/synctest`, disabled/deleted policy or service account and org off → revoked, effective role = `min(token.role, saRole)`) in `pkg/services/workloadidentity/workloadidentityimpl/revocation_test.go`
- [ ] T033 [P] [US1] Unit tests for the exchange orchestration order in contracts/exchange-api.md "Processing order" (nothing evaluated or recorded before signature verification; only key sources of candidate policies used; unknown issuer → `no_match`; unknown or org-off `service_account` gives the same `no_match`) in `pkg/services/workloadidentity/workloadidentityimpl/exchange_test.go`
- [ ] T034 [P] [US1] Unit tests for the authn client (`Test()` only for `glwi_`, `Priority()` 25, identity fields per research.md R10, 401s with the contract message IDs, org mismatch via `r.OrgID`) in `pkg/services/authn/clients/workload_identity_test.go`, and a case that `APIKey.Test` returns false for `glwi_` in `pkg/services/authn/clients/api_key_test.go`
- [ ] T035 [P] [US1] HTTP handler tests for form and JSON bodies, `invalid_request` cases (wrong `grant_type`/`subject_token_type`, `actor_token`, >16 KiB token, bad `requested_lifetime`), `Cache-Control: no-store` and the success body shape in `pkg/services/workloadidentity/api/exchange_test.go`
- [ ] T036 [P] [US1] End-to-end API test for US1 acceptance scenarios 1–5 (incl. token rejected after expiry) using the test issuer in `pkg/tests/api/workloadidentity/exchange_test.go`

### Implementation for User Story 1

- [ ] T037 [P] [US1] Implement the anchored-regexp glob compiler with a per-policy-version cache in `pkg/services/workloadidentity/policy/glob.go` (research.md R6)
- [ ] T038 [US1] Implement audience and condition evaluation returning per-check `{claim, operator, expected, actual, passed, reason}` per data-model.md Condition.claim, Condition.operator, Condition.value and Condition.values (evaluation rules in data-model.md §2) and data-model.md TrustPolicy.Audience in `pkg/services/workloadidentity/policy/evaluate.go` (depends on T037)
- [ ] T039 [P] [US1] Implement policy validation in `pkg/services/workloadidentity/policy/validate.go`: data-model.md TrustPolicy.Name, TrustPolicy.IssuerKind, TrustPolicy.Issuer (normalization, `https` unless `allow_insecure_http_issuers`, fixed and reserved issuers for FR-009), TrustPolicy.Audience (default `cfg.AppURL` without trailing `/`), TrustPolicy.Conditions (item count; owner-pinning rule from research.md R7 for `github_actions`/`gitlab_com`), Condition.claim, Condition.operator, Condition.value, Condition.values, and TrustPolicy.MaxLifetimeSeconds (default 3600, bounded by `max_workload_token_lifetime`), returning the `workloadidentity.*` validation errors from contracts/management-api.md
- [ ] T040 [US1] Implement candidate selection, ambiguity refusal and lifetime per data-model.md §9 (tie-break on data-model.md TrustPolicy.Updated then TrustPolicy.ID) in `pkg/services/workloadidentity/policy/select.go` (depends on T038)
- [ ] T041 [P] [US1] Implement the basic redacted `error_description` builder (`<category>: <detail>. Reference: wix_…` for the categories in contracts/exchange-api.md) and the reference ID generator for data-model.md ExchangeRecord.RefID (`wix_` + base32 of 16 random bytes) in `pkg/services/workloadidentity/policy/describe.go`
- [ ] T042 [P] [US1] Implement the restricted outbound fetcher built from `httpclient.Provider` with a dialer `Control` hook, redirect policy, body limit, timeouts and classified errors in `pkg/services/workloadidentity/issuer/fetcher.go` (FR-011a, research.md R5)
- [ ] T043 [US1] Implement the per-issuer discovery+JWKS cache with data-model.md IssuerKeyCache fields (`expiresAt` from `issuer_cache_ttl`, `lastForcedRefreshAt` enforcing one forced refresh per 30 s, `lastError`), singleflight, and the `issuer_fetch_errors_total` metric in `pkg/services/workloadidentity/issuer/cache.go` (depends on T042)
- [ ] T044 [P] [US1] Implement JWS parsing (unverified `iss` read only), algorithm allow-list, key selection and `exp`/`nbf` validation with 60 s leeway in `pkg/services/workloadidentity/issuer/verify.go` (research.md R3)
- [ ] T045 [P] [US1] Implement `glwi_` signing and verification with `signingkeys` prefix `wi`, ES256, header and claims exactly as in contracts/workload-token.md (attribution values truncated to 256 chars), and a 5-minute JWKS cache refreshed at most every 10 s on unknown `kid`, in `pkg/services/workloadidentity/wtoken/token.go`
- [ ] T046 [US1] Implement the revocation snapshot from data-model.md RevocationSnapshot (key `(org_id, service_account_id, policy_uid)`, 30 s TTL with ≤5 s jitter on `localcache`, one batched store query on miss, `Evict*` methods) and the matching batched query in `pkg/services/workloadidentity/database/store.go`, in `pkg/services/workloadidentity/workloadidentityimpl/revocation.go` (depends on T011)
- [ ] T047 [US1] Add `CreatePolicy`, `GetPolicy` and `ListPolicies` to the service (validate via T039, check the service account is in the caller's org per data-model.md TrustPolicy.OrgID and TrustPolicy.ServiceAccountID, set data-model.md TrustPolicy.CreatedBy) in `pkg/services/workloadidentity/workloadidentityimpl/service.go` (depends on T039)
- [ ] T048 [US1] Implement the exchange in `pkg/services/workloadidentity/workloadidentityimpl/exchange.go` following the normative order in contracts/exchange-api.md: candidates by `iss` and optional `service_account` (UID resolved across orgs, org switch checked), verification per key source, evaluation and selection, role = service account's role for now, sign the `glwi_` token, write a success `ExchangeRecord` (data-model.md ExchangeRecord.TokenID, ExchangeRecord.Role, ExchangeRecord.ExpiresAt, ExchangeRecord.PolicyUID, ExchangeRecord.PolicyName as snapshots), call `AuditSink.ExchangeSucceeded`, emit the `workloadidentity` log line (never the subject token) and the exchange metrics (depends on T040, T041, T043, T044, T045, T046)
- [ ] T049 [US1] Implement `POST /api/workload-identity/token` with `middleware.NoAuth()`, form and JSON parsing, RFC 6749 §5.2 error bodies and `no-store` headers in `pkg/services/workloadidentity/api/exchange.go` (depends on T048)
- [ ] T050 [US1] Implement the management route group with `GET/POST /api/serviceaccounts/:serviceAccountId/trust-policies` and `GET …/trust-policies/:policyUid`, using `MiddlewareServiceAccountUIDResolver` and `accesscontrol.EvalPermission` on `serviceaccounts:id:<id>` with the new actions, registered only when both gates are on, in `pkg/services/workloadidentity/api/api.go`, with permission tests in `pkg/services/workloadidentity/api/api_test.go` (depends on T047)
- [ ] T051 [US1] Register the exchange and management routes from `pkg/server/wire.go` (or the HTTP server route registration it uses) and run `make gen-go` (depends on T049, T050)
- [ ] T052 [P] [US1] Add the `ClientWorkloadIdentity` constant in `pkg/services/authn/authn.go` and make `APIKey.Test` return false for the `glwi_` prefix in `pkg/services/authn/clients/api_key.go`
- [ ] T053 [US1] Implement the authn client in `pkg/services/authn/clients/workload_identity.go` per contracts/workload-token.md "Acceptance rules" and research.md R10 (verify via `wtoken`, check both gates and the revocation snapshot, reject a non-zero `r.OrgID` that differs from the token's org, build the service-account identity with the effective role, `AuthenticatedBy = "workload_identity"`, `token_auth_rejections_total` metric) (depends on T045, T046, T052)
- [ ] T054 [US1] Register the client in `pkg/services/authn/authnimpl/registration.go` only when the toggle and `[workload_identity] enabled` are both on (depends on T053)
- [ ] T055 [P] [US1] Create `types.ts` (TrustPolicy, Condition, DTOs from contracts/management-api.md) and `presets.ts` (the five presets of FR-003 with issuers and suggested conditions; Kubernetes suggests `glob system:serviceaccount:<ns>:*`) in `public/app/features/serviceaccounts/workloadIdentity/`
- [ ] T056 [US1] Create the RTK Query API (`createApi` + `createBaseQuery`) with list/get/create trust-policy endpoints in `public/app/features/serviceaccounts/workloadIdentity/api.ts` (depends on T055)
- [ ] T057 [P] [US1] Create `ConditionsEditor.tsx` (rows of claim/operator/value(s), client-side checks matching data-model.md Condition.claim, Condition.operator, Condition.value, Condition.values) in `public/app/features/serviceaccounts/workloadIdentity/ConditionsEditor.tsx`
- [ ] T058 [US1] Create `TrustPolicyEditor.tsx` (preset picker, name, issuer, audience defaulting to the root URL, conditions, max lifetime, owner-pinning hint for GitHub Actions/GitLab.com, server validation errors shown inline; strings via `t()`/`<Trans>`) in `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyEditor.tsx` (depends on T056, T057)
- [ ] T059 [US1] Create `TrustPoliciesSection.tsx` (table of policies, "Add trust policy" for users with `trustpolicies:write`) and mount it in `public/app/features/serviceaccounts/ServiceAccountPage.tsx` behind `config.featureToggles.workloadIdentity && config.serviceAccountWorkloadIdentityEnabled` (depends on T058)
- [ ] T060 [P] [US1] Add e2e selectors for the trust-policy section and editor in `packages/grafana-e2e-selectors/src/selectors/pages.ts` and wire `data-testid`s into the components
- [ ] T061 [US1] Jest + RTL tests for presets, conditions editing and create flow in `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyEditor.test.tsx` and `TrustPoliciesSection.test.tsx`, following the `frontend-testing-strategy` skill

**Checkpoint**: User Story 1 is fully functional and testable independently (backend via quickstart.md V1; UI create + list)

---

## Phase 4: User Story 2 - One service account serves read-only and deploy jobs (Priority: P1)

**Goal**: A JMESPath role mapping selects the role per run, capped at the service account's own role.

**Independent Test**: With mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'` on an Admin service account, a `main` token gets Admin and a PR token gets Viewer (writes 403). With a Viewer service account, a mapping to Admin yields Viewer. An unparsable mapping is refused on save (quickstart.md V2).

### Tests for User Story 2 ⚠️

- [ ] T062 [P] [US2] Unit tests for role mapping (Viewer/Editor/Admin case-insensitive, empty/error/other → service account role, ceiling via `RoleType.Includes`, `None` stays `None`, parse error on compile) in `pkg/services/workloadidentity/policy/role_test.go`
- [ ] T063 [P] [US2] End-to-end API test for US2 acceptance scenarios 1–5 (incl. Editor manager saving a mapping, and `400 workloadidentity.invalid-role-mapping`) in `pkg/tests/api/workloadidentity/role_mapping_test.go`

### Implementation for User Story 2

- [ ] T064 [US2] Implement `CompileRoleMapping` and `ResolveRole(claims, saRole)` (`min(mapped or saRole, saRole)`, research.md R8) using `util.SearchJSONForStringAttr` in `pkg/services/workloadidentity/policy/role.go`
- [ ] T065 [US2] Validate data-model.md TrustPolicy.RoleMapping (length limit and compile check, error includes the JMESPath parse error) in `pkg/services/workloadidentity/policy/validate.go` (depends on T064)
- [ ] T066 [US2] Use `ResolveRole` in the exchange, record `mapped`/`ceiling`/`granted` in the checks, set the token `role` and increment `tokens_issued_total{role}` in `pkg/services/workloadidentity/workloadidentityimpl/exchange.go` (depends on T064)
- [ ] T067 [US2] Add the role-mapping field (with Kestrel example placeholder and a note that the mapping can only lower the role) to `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyEditor.tsx`, with test cases in `TrustPolicyEditor.test.tsx`

**Checkpoint**: User Stories 1 and 2 both work independently

---

## Phase 5: User Story 3 - A pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

**Goal**: Failed exchanges explain the failing claims with the token's own values and a reference ID, never disclosing other configuration; managers see the full comparison in the Exchanges history.

**Independent Test**: Exchange a non-matching token naming `service_account`: the error lists `repository: got "…"` and a `wix_` reference, and the record with expected-vs-actual and claims appears in `GET …/exchanges`. Without `service_account`, no history row is written and the error discloses no names, org IDs or expected values (quickstart.md V4).

### Tests for User Story 3 ⚠️

- [ ] T068 [P] [US3] Unit tests for redaction: per-claim `got` values de-duplicated and sorted across candidates, no policy/service account/org names or UIDs, no expected values, no candidate counts, identical shape for not-found/org-off/no-match, unverified `iss` echoed only when no policy has that issuer, signature/expiry failures do not list conditions, in `pkg/services/workloadidentity/policy/describe_test.go`
- [ ] T069 [P] [US3] Unit tests for the FR-031 write rule (record only on success, or post-verification failure naming that service account in an org with the feature on), claims truncation at 16 KiB and the raw token never stored, in `pkg/services/workloadidentity/workloadidentityimpl/exchange_test.go`
- [ ] T070 [P] [US3] End-to-end API test for US3 acceptance scenarios 1–4 (incl. `grep` of the server log for the subject token returning nothing) in `pkg/tests/api/workloadidentity/diagnostics_test.go`

### Implementation for User Story 3

- [ ] T071 [US3] Extend `describe.go` with the `no trust policy matched` detail built only from claim names and actual values, and the manager hint text from contracts/exchange-api.md, in `pkg/services/workloadidentity/policy/describe.go`
- [ ] T072 [US3] Write failure `ExchangeRecord`s under the FR-031 rule (data-model.md §3 Write rule) with data-model.md ExchangeRecord.Outcome, ExchangeRecord.Reason (short code, fits the column), ExchangeRecord.Checks (per candidate, full expected-vs-actual), ExchangeRecord.Claims (verified claims only, truncated with a marker above 16 KiB), ExchangeRecord.Issuer, ExchangeRecord.Subject, and the closest candidate in ExchangeRecord.PolicyUID / ExchangeRecord.PolicyName, in `pkg/services/workloadidentity/workloadidentityimpl/exchange.go`
- [ ] T073 [US3] Add `ListExchanges(limit 1–100 default 50, before)` and `GetExchange(refId)` to the service in `pkg/services/workloadidentity/workloadidentityimpl/service.go`
- [ ] T074 [US3] Add `GET /api/serviceaccounts/:serviceAccountId/exchanges` and `GET …/exchanges/:refId` (permission `trustpolicies:read`, response shape from contracts/management-api.md) with permission tests in `pkg/services/workloadidentity/api/api.go` and `api_test.go`
- [ ] T075 [P] [US3] Add exchange list/get endpoints to `public/app/features/serviceaccounts/workloadIdentity/api.ts`
- [ ] T076 [US3] Create `ExchangesSection.tsx` (newest first, paging with `before`, outcome/reference/policy columns, search by reference ID) and `ExchangeDetailsDrawer.tsx` (per-check expected vs actual, claims, issued token ID/role/expiry) in `public/app/features/serviceaccounts/workloadIdentity/`, and mount the **Exchanges** tab in `public/app/features/serviceaccounts/ServiceAccountPage.tsx` (depends on T075)
- [ ] T077 [US3] Jest + RTL tests for the Exchanges tab and details drawer in `public/app/features/serviceaccounts/workloadIdentity/ExchangesSection.test.tsx`

**Checkpoint**: Failed exchanges are diagnosable from the pipeline log and the Exchanges tab

---

## Phase 6: User Story 4 - Kubernetes workloads on private clusters (Priority: P2)

**Goal**: Kubernetes policies work with reachable (incl. private-network) issuers or pasted key sets, Check issuer reports reachability without exposing remote bodies, and key rotation needs no operator action.

**Independent Test**: A Kubernetes policy with a reachable issuer and one with pasted JWKS (issuer stopped) both accept projected tokens; Check issuer reports keys for the test issuer, `blocked_address` for `169.254.169.254` and `connection_refused` for `127.0.0.1:1`; after `testissuer rotate`, exchanges still succeed with at most one forced fetch per 30 s (quickstart.md V5).

### Tests for User Story 4 ⚠️

- [ ] T078 [P] [US4] Unit tests for pasted JWKS validation (1–20 asymmetric public keys, private parts rejected, size limit, only for `kubernetes` → `jwks-not-allowed`) in `pkg/services/workloadidentity/policy/validate_test.go`
- [ ] T079 [P] [US4] Unit tests that a policy with pasted JWKS never calls the fetcher, and that parsed keys are cached per `(policy_uid, updated)`, in `pkg/services/workloadidentity/workloadidentityimpl/exchange_test.go`
- [ ] T080 [P] [US4] Unit tests for Check issuer results (each step's `ok`, status, classified error, keys; no bodies or headers in the result; 10/min per user limit) in `pkg/services/workloadidentity/workloadidentityimpl/service_test.go`
- [ ] T081 [P] [US4] End-to-end API test for US4 acceptance scenarios 1–4 in `pkg/tests/api/workloadidentity/kubernetes_test.go`

### Implementation for User Story 4

- [ ] T082 [US4] Validate data-model.md TrustPolicy.JWKS (only for `kubernetes`, parse rules and size limit from data-model.md) in `pkg/services/workloadidentity/policy/validate.go`
- [ ] T083 [US4] Add pasted-JWKS key sources with an LRU keyed by `(policy_uid, updated)` (data-model.md §5) to verification in `pkg/services/workloadidentity/issuer/verify.go` and the per-key-source loop in `pkg/services/workloadidentity/workloadidentityimpl/exchange.go`
- [ ] T084 [US4] Implement `CheckIssuer(issuer | policyUid)` reusing the fetcher and returning the response shape in contracts/management-api.md, rate-limited 10/min per user via the T018 limiter, in `pkg/services/workloadidentity/workloadidentityimpl/service.go`
- [ ] T085 [US4] Add `POST /api/serviceaccounts/:serviceAccountId/trust-policies/check-issuer` (permission `trustpolicies:write`, registered before the `:policyUid` routes, `429` when limited) in `pkg/services/workloadidentity/api/api.go` with tests in `api_test.go`
- [ ] T086 [P] [US4] Add the check-issuer endpoint to `public/app/features/serviceaccounts/workloadIdentity/api.ts`
- [ ] T087 [US4] Create `CheckIssuerDrawer.tsx` (step results, status, classified reason, key IDs/algorithms; never remote content) and add the **Check issuer** button and the Kubernetes pasted-key-set field to `TrustPolicyEditor.tsx` in `public/app/features/serviceaccounts/workloadIdentity/` (depends on T086)
- [ ] T088 [US4] Jest + RTL tests for the Check issuer drawer and the JWKS field in `public/app/features/serviceaccounts/workloadIdentity/CheckIssuerDrawer.test.tsx`

**Checkpoint**: Kubernetes workloads authenticate on reachable and unreachable clusters

---

## Phase 7: User Story 6 - Managing, auditing and switching off trust (Priority: P2)

**Goal**: Full policy lifecycle, Check policy, the org switch, and revocation of issued tokens within 60 s; correct permissions for view vs Admin holders.

**Independent Test**: Issue a token; in separate runs disable the policy, delete it, disable the service account, delete it, switch the org off, switch the instance off: new exchanges fail at once and the old token gets 401 within 60 s. Lowering the service account's role to Viewer denies writes within 60 s. Edit holders can read but not write; a 21st policy returns 409; workload tokens never appear in `GET …/tokens` (quickstart.md V6).

### Tests for User Story 6 ⚠️

- [ ] T089 [P] [US6] Unit tests for update/patch/delete (owner pinning re-validated on enable), Check policy with a pasted token and with `exchangeRefId` (signature/time `checked: false`, current config used, no token issued, pasted token never stored or logged, 60/min per user), and org switch get/set with cache eviction, in `pkg/services/workloadidentity/workloadidentityimpl/service_test.go`
- [ ] T090 [P] [US6] API permission tests for every route in the contracts/management-api.md table (view-only user, managed Edit, managed Admin as Editor, org Admin, other service account → 403) in `pkg/services/workloadidentity/api/api_test.go`
- [ ] T091 [P] [US6] End-to-end API test for US6 acceptance scenarios 1–7 (revocation actions, role lowering, permissions, 20-policy limit, Check policy re-check, Tokens tab unchanged) with an injectable short revocation TTL for test speed, in `pkg/tests/api/workloadidentity/management_test.go`

### Implementation for User Story 6

- [ ] T092 [US6] Add `UpdatePolicy`, `SetPolicyEnabled` (re-run owner-pinning validation when enabling) and `DeletePolicy` to the service, evicting matching revocation entries and calling `AuditSink.PolicyChanged`, in `pkg/services/workloadidentity/workloadidentityimpl/service.go`
- [ ] T093 [US6] Implement `CheckPolicy(token | exchangeRefId)` (verification for pasted tokens only, audience, each condition, role after ceiling, `wouldMatch`; rate-limited 60/min per user via the T018 limiter) in `pkg/services/workloadidentity/workloadidentityimpl/service.go`
- [ ] T094 [US6] Implement `GetOrgSettings`/`SetOrgSettings` writing data-model.md OrgWorkloadIdentitySetting in kvstore and evicting that org's revocation entries in `pkg/services/workloadidentity/workloadidentityimpl/service.go`
- [ ] T095 [US6] Evict revocation entries when a service account is updated, disabled or deleted, via a callback the workload identity service registers with the service accounts service (no import cycle) in `pkg/services/serviceaccounts/manager/service.go`; other replicas converge within the snapshot TTL (research.md R11)
- [ ] T096 [US6] Add `PUT`, `PATCH` (`{"enabled": bool}` only), `DELETE …/trust-policies/:policyUid`, `POST …/trust-policies/:policyUid/check`, and `GET/PUT /api/serviceaccounts/workload-identity/settings` (static segment registered before `:serviceAccountId`) in `pkg/services/workloadidentity/api/api.go`
- [ ] T097 [P] [US6] Add update/patch/delete/check-policy/org-settings endpoints to `public/app/features/serviceaccounts/workloadIdentity/api.ts`
- [ ] T098 [US6] Add edit mode to `TrustPolicyEditor.tsx`, and enable/disable toggle, delete confirm and read-only rendering for users without `trustpolicies:write` to `TrustPoliciesSection.tsx` in `public/app/features/serviceaccounts/workloadIdentity/` (depends on T097)
- [ ] T099 [US6] Create `CheckPolicyDrawer.tsx` (paste token or re-check a recorded exchange; per-check results and granted role) and add a **Re-check** action to `ExchangeDetailsDrawer.tsx` in `public/app/features/serviceaccounts/workloadIdentity/` (depends on T097)
- [ ] T100 [US6] Create `OrgWorkloadIdentityToggle.tsx` in `public/app/features/serviceaccounts/workloadIdentity/` and render it for holders of `serviceaccounts.workloadidentity.settings:write` in `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx` (depends on T097)
- [ ] T101 [US6] Jest + RTL tests for edit/enable/delete, read-only view, Check policy drawer and org toggle in `public/app/features/serviceaccounts/workloadIdentity/TrustPoliciesSection.test.tsx`, `CheckPolicyDrawer.test.tsx` and `OrgWorkloadIdentityToggle.test.tsx`
- [ ] T102 [US6] Playwright e2e: create a policy, see it listed, disable it, and see the Exchanges tab, in `e2e-playwright/various-suite/service-account-workload-identity.spec.ts`

**Checkpoint**: Trust can be managed, audited and switched off with bounded revocation

---

## Phase 8: User Story 5 - Trusting every pipeline of a private issuer (Priority: P3)

**Goal**: Policies without conditions are allowed for private-issuer kinds after explicit confirmation, and refused for shared public issuers.

**Independent Test**: A `gitlab_self_managed` policy without conditions saves only with `acknowledgeUnrestricted: true` and then accepts any job from that issuer; GitHub Actions / GitLab.com policies without an owner-pinning condition are refused; the UI shows a confirmation modal first (quickstart.md V3).

### Tests for User Story 5 ⚠️

- [ ] T103 [P] [US5] Unit tests for empty conditions: `unrestricted-not-acknowledged` without the flag, `unrestricted-not-allowed` for `github_actions`/`gitlab_com`, accepted for `gitlab_self_managed`/`kubernetes`/`generic_oidc` with the flag, in `pkg/services/workloadidentity/policy/validate_test.go`
- [ ] T104 [P] [US5] End-to-end API test for US5 acceptance scenarios 1–2 in `pkg/tests/api/workloadidentity/unrestricted_test.go`

### Implementation for User Story 5

- [ ] T105 [US5] Implement the empty-conditions rule for data-model.md TrustPolicy.Conditions (allowed kinds and `acknowledgeUnrestricted`, research.md R7) in `pkg/services/workloadidentity/policy/validate.go`
- [ ] T106 [US5] Create `UnrestrictedPolicyConfirm.tsx` (`ConfirmModal` warning that every token from the issuer is accepted) and use it from `TrustPolicyEditor.tsx` so `acknowledgeUnrestricted` is sent only after confirmation, in `public/app/features/serviceaccounts/workloadIdentity/`
- [ ] T107 [US5] Jest + RTL tests for the confirmation flow and the refusal message for public presets in `public/app/features/serviceaccounts/workloadIdentity/UnrestrictedPolicyConfirm.test.tsx`

**Checkpoint**: Private issuers can be trusted wholesale; public issuers cannot

---

## Phase 9: User Story 7 - One pipeline managing several orgs (Priority: P3)

**Goal**: One pipeline exchanges once per org by naming each org's service account; each token works only in its own org.

**Independent Test**: Matching policies in org 1 and org 2: an exchange without `service_account` returns `ambiguous match: … pass service_account`; naming org 2's service account yields a token that gets 401 with `X-Grafana-Org-Id: 1` and 200 with `X-Grafana-Org-Id: 2` (quickstart.md V7).

### Tests for User Story 7 ⚠️

- [ ] T108 [P] [US7] Unit tests for org selection via `X-Grafana-Org-Id`, `?orgId=`, `?targetOrgId=` and `/apis/.../namespaces/<ns>` (other org → `org-mismatch` 401, own org accepted) in `pkg/services/authn/clients/workload_identity_test.go`
- [ ] T109 [P] [US7] End-to-end API test for US7 acceptance scenarios 1–3 in `pkg/tests/api/workloadidentity/multiorg_test.go`

### Implementation for User Story 7

- [ ] T110 [US7] Reject a `targetOrgId` query parameter (and any org-selection path not already reflected in `r.OrgID`) that differs from the token's org in `pkg/services/authn/clients/workload_identity.go`
- [ ] T111 [US7] Make the `ambiguous match` description tell the caller to pass `service_account` without naming any candidates, in `pkg/services/workloadidentity/policy/describe.go`, with a case in `describe_test.go`

**Checkpoint**: All user stories are independently functional

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Rate limits, request-log attribution, docs and validation across all stories

- [ ] T112 Apply the exchange rate limits from research.md R12 (per client IP before parsing with `exchange_rate_limit_per_ip`; per verified `(iss, sub)` with `exchange_rate_limit` after verification; `429 slow_down`, `Retry-After`, reference ID; `rate_limited` outcome metric) in `pkg/services/workloadidentity/api/exchange.go` and `pkg/services/workloadidentity/workloadidentityimpl/exchange.go`, with tests in `exchange_test.go` and `pkg/tests/api/workloadidentity/ratelimit_test.go`
- [ ] T113 [P] Create `Attribution` (token ID, policy UID, repository, ref, run ID, project path, pipeline ID, sub) with context helpers in `pkg/services/workloadidentity/attribution.go`, and set it from the authn client in `pkg/services/authn/clients/workload_identity.go`
- [ ] T114 Append `wi_token_id`, `wi_policy_uid`, `wi_repository`, `wi_ref`, `wi_run_id`, `wi_project_path`, `wi_pipeline_id`, `wi_sub` (omitting empty values) in `prepareLogParams` in `pkg/middleware/loggermw/logger.go`, with a test in `pkg/middleware/loggermw/logger_test.go` (depends on T113)
- [ ] T115 [P] Write the user documentation (concepts, presets, owner pinning, role mapping, Kubernetes, troubleshooting with reference IDs, revocation bound, settings) following `docs/AGENTS.md` in `docs/sources/administration/service-accounts/workload-identity.md`
- [ ] T116 [P] Document the trust-policy, exchange-history, org-settings and token-exchange endpoints in `docs/sources/developer-resources/api-reference/http-api/api-legacy/serviceaccount.md`
- [ ] T117 [P] Run `make i18n-extract` and commit `public/locales/en-US/grafana.json`
- [ ] T118 Run `make gen-go`, `make gen-feature-toggles`, `make lint-go`, `pnpm typecheck` and `pnpm lint`, and fix any findings across the changed packages
- [ ] T119 Security pass over `pkg/services/workloadidentity/`: confirm no subject or pasted token reaches logs, errors or stored records; all queries parameterized; Check issuer never returns remote content; metric labels are enum-only; comments explain only *why* and contain no links
- [ ] T120 Run every scenario in `specs/001-workload-identity/quickstart.md` (V1–V8 and §4 automated checks) and the SC-005 load comparison of `glwi_` vs `glsa_` tokens, and record the results in the backend PR description

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup (T001, T002) - BLOCKS all user stories
- **US1 (Phase 3)**: Depends on Foundational. It is the base every later story extends (exchange, authn client, management routes)
- **US2, US3, US4, US6, US5, US7 (Phases 4–9)**: Each depends on US1; they do not depend on each other except as noted below, so they can proceed in parallel after US1 (watch for shared files, see below)
- **Polish (Phase 10)**: Depends on the stories that are being shipped

### User Story Dependencies

- **US1 (P1)**: After Foundational. No dependency on other stories
- **US2 (P1)**: After US1 (extends `exchange.go`, `validate.go`, `TrustPolicyEditor.tsx`)
- **US3 (P2)**: After US1 (extends `describe.go`, `exchange.go`)
- **US4 (P2)**: After US1 (extends `verify.go`, `exchange.go`, `validate.go`, `TrustPolicyEditor.tsx`)
- **US6 (P2)**: After US1. T099 (Re-check action) also needs `ExchangeDetailsDrawer.tsx` from US3 (T076); everything else in US6 is independent of US3
- **US5 (P3)**: After US1 (extends `validate.go`, `TrustPolicyEditor.tsx`)
- **US7 (P3)**: After US1 (extends the authn client and `describe.go`)

### Shared files (serialize edits across stories)

- `pkg/services/workloadidentity/policy/validate.go`: T039 → T065 → T082 → T105
- `pkg/services/workloadidentity/workloadidentityimpl/exchange.go`: T048 → T066 → T072 → T083 → T112
- `pkg/services/workloadidentity/workloadidentityimpl/service.go`: T021 → T047 → T073 → T084 → T092 → T093 → T094
- `pkg/services/workloadidentity/api/api.go`: T050 → T074 → T085 → T096
- `pkg/services/workloadidentity/policy/describe.go`: T041 → T071 → T111
- `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyEditor.tsx`: T058 → T067 → T087 → T098 → T106
- `public/app/features/serviceaccounts/workloadIdentity/api.ts`: T056 → T075 → T086 → T097

### Within Each User Story

- Tests are written first and must fail before implementation
- Pure logic (`policy/`, `issuer/`, `wtoken/`) before services
- Services before API routes and the authn client
- Backend before the frontend tasks of the same story (frontend ships in its own PR)

### Parallel Opportunities

- Setup: T002, T004, T005 in parallel (T003 alongside T002)
- Foundational: T007, T009, T013, T017, T018, T019, T020, T022, T023 in parallel; then T011/T014/T015/T016; then T021
- US1: all tests T024–T036 in parallel; T037, T039, T041, T042, T044, T045, T052, T055, T057, T060 in parallel
- After US1: different developers can take US2, US3, US4, US6, US5 and US7, coordinating on the shared files above

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for the glob matcher in pkg/services/workloadidentity/policy/glob_test.go"
Task: "Unit tests for evaluation in pkg/services/workloadidentity/policy/evaluate_test.go"
Task: "Unit tests for the restricted fetcher in pkg/services/workloadidentity/issuer/fetcher_test.go"
Task: "Unit tests for glwi_ sign/verify in pkg/services/workloadidentity/wtoken/token_test.go"
Task: "End-to-end API test in pkg/tests/api/workloadidentity/exchange_test.go"

# Launch independent pure-logic implementations together:
Task: "Implement the glob compiler in pkg/services/workloadidentity/policy/glob.go"
Task: "Implement policy validation in pkg/services/workloadidentity/policy/validate.go"
Task: "Implement the restricted fetcher in pkg/services/workloadidentity/issuer/fetcher.go"
Task: "Implement JWS verification in pkg/services/workloadidentity/issuer/verify.go"
Task: "Implement glwi_ signing in pkg/services/workloadidentity/wtoken/token.go"
```

## Parallel Example: User Story 4

```bash
Task: "Unit tests for pasted JWKS validation in pkg/services/workloadidentity/policy/validate_test.go"
Task: "Unit tests for Check issuer in pkg/services/workloadidentity/workloadidentityimpl/service_test.go"
Task: "End-to-end API test in pkg/tests/api/workloadidentity/kubernetes_test.go"
Task: "Add the check-issuer endpoint to public/app/features/serviceaccounts/workloadIdentity/api.ts"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Run quickstart.md V1 and `go test ./pkg/tests/api/workloadidentity/...`
5. Keep the toggle off by default; demo with `workloadIdentity = true` and `[workload_identity] enabled = true`

### Incremental Delivery (matches plan.md delivery order)

1. Backend PR 1: Setup + Foundational (core, storage, migrations, RBAC)
2. Backend PR 2: US1 backend + US2 backend (exchange, authn client, revocation snapshot, role mapping)
3. Backend PR 3: US3, US4, US6, US5, US7 backend (diagnostics, history, checks, lifecycle, org switch) + T112–T114
4. Frontend PR: all frontend tasks of US1–US7 plus T117
5. Docs PR: T115–T116
6. Each PR keeps the toggle off by default and gets explicit human approval before `git push`

### Parallel Team Strategy

1. The team completes Setup + Foundational together
2. One developer finishes US1 (it is the base for the others); a second can start the US1 frontend tasks against the contract
3. After US1: Developer A takes US2 + US5, Developer B takes US3 + US7, Developer C takes US4 + US6, serializing the shared files listed above

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps each task to a user story for traceability
- Each user story is independently testable through its quickstart.md scenario
- Use `testing/synctest` for every TTL, refresh-limit, leeway and revocation timing test; use `TestIntegration*` only for tests that need SQL
- Commit after each task or logical group; never `git push` without human approval
- Avoid: vague tasks, same-file conflicts, cross-story dependencies that break independence
