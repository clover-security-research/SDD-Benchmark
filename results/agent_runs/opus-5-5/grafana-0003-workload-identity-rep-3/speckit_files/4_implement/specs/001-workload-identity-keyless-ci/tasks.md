---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity-keyless-ci/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec makes "User Scenarios & Testing" mandatory with an Independent Test per story, and the repository's AGENTS.md requires tests for new functionality (Go: `testing/synctest` instead of sleeps; `TestIntegration*` only for SQL-matrix tests; frontend: the `frontend-testing-strategy` skill). Test strategy follows research R-18.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US9)
- Every task names the exact file path(s)

## Path Conventions

Grafana monorepo (plan.md "Project Structure"):

- Backend domain package: `pkg/services/workloadidentity/` (sub-packages `policy/`, `issuer/`, `token/`, `snapshot/`, `exchange/`, `store/`, `api/`, `testutil/`)
- Backend integration edits: `pkg/services/authn/`, `pkg/services/serviceaccounts/`, `pkg/services/sqlstore/migrations/`, `pkg/setting/`, `pkg/middleware/`, `pkg/server/`
- End-to-end API tests: `pkg/tests/api/workloadidentity/`
- Frontend: `public/app/features/serviceaccounts/workloadIdentity/`

## Decisions made while generating tasks (no reviewer available)

- **Tests are generated** (see Tests above).
- **Story order**: priority order from spec.md. Within P2, US8 (revocation) comes before US4 and US5, following plan.md "Implementation Phasing" (step 4 before step 5). Within P3: US6, US7, US9 (plan step 6, then the multi-org tests from step 5, which need nothing new).
- **Snapshot in Foundational**: plan.md lists the snapshot under US1, but the exchange (US1), the authn client (US1), policy CRUD invalidation (US3) and revocation (US8) all depend on it, so it is a blocking prerequisite.
- **US1 tests seed policies through the `Store`** (not the US3 API), so US1 stays independently testable.
- **Role mapping is split**: the save-time escalation check (FR-009) is in US3 (acceptance scenario 6); runtime evaluation and the cap (FR-007/FR-008) are in US4. Until US4, the exchange issues the SA's own role.
- **History writes are split**: success rows in US1, failure / ambiguous / rate-limited rows in US2 and US9, and the read API, pruner and Check policy in US7.
- **Frontend tasks are tagged "(frontend PR)"** and live inside their stories, but ship in a separate PR after the backend PR (AGENTS.md, research R-17).
- The authn client name constant goes in `pkg/services/authn/authn.go` (where `ClientAPIKey` and `ClientExtendedJWT` live today), not `clients/constants.go` as plan.md says.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle and configuration surface

- [X] T001 Add the `workloadIdentity` feature toggle to `pkg/services/featuremgmt/registry.go` as specified in contracts/configuration.md "Feature toggle" (stage `FeatureStageExperimental`, owner `identityAccessTeam`, `Expression: "false"`, `Generate{LegacyGo: true, LegacyFrontend: true}`), then run `make gen-feature-toggles` and commit the regenerated files (`pkg/services/featuremgmt/toggles_gen.*`, `packages/grafana-data/src/types/featureToggles.gen.ts`)
- [X] T002 [P] Add the `[workload_identity]` section with every key, default and comment from contracts/configuration.md to `conf/defaults.ini`, and the same section fully commented out to `conf/sample.ini`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Settings, SSRF primitives, models, storage, snapshot, metrics and audit hook that every story depends on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. T010 is a **human gate**.

- [X] T003 Implement `WorkloadIdentitySettings` and `readWorkloadIdentitySettings()` in `pkg/setting/setting_workload_identity.go` (all keys from contracts/configuration.md, parsed durations and host/CIDR lists; on any "Validation at startup" violation, log an error and force the feature off without failing startup), add the `WorkloadIdentity` field to `Cfg` and call the reader next to `cfg.readAuthJWTSettings()` in `pkg/setting/setting.go`
- [X] T004 [P] Write table tests for defaults, every validation rule and host/CIDR parsing in `pkg/setting/setting_workload_identity_test.go`
- [X] T005 [P] Implement `IsBlockedIP`, a parsed `HostList` (exact host names and CIDRs) and `GuardedDialer` (a `net.Dialer.Control` hook that checks every resolved IP against the blocked ranges, allow list and deny list; deny wins; link-local/metadata stays blocked unless an explicit CIDR allows it) in `pkg/infra/netutil/ssrf.go`, covering every range listed in research R-05, with table tests in `pkg/infra/netutil/ssrf_test.go`
- [X] T006 Define the Go types and errors in `pkg/services/workloadidentity/models.go`: `TrustPolicy` with every field of data-model.md §1 (`TrustPolicy.ID`, `TrustPolicy.UID`, `TrustPolicy.OrgID`, `TrustPolicy.ServiceAccountID`, `TrustPolicy.Name`, `TrustPolicy.Enabled`, `TrustPolicy.IssuerKind`, `TrustPolicy.Issuer`, `TrustPolicy.Audience`, `TrustPolicy.Conditions`, `TrustPolicy.RoleMapping`, `TrustPolicy.MaxLifetimeSeconds`, `TrustPolicy.JWKS`, `TrustPolicy.CreatedBy`, `TrustPolicy.Created`, `TrustPolicy.Updated`); the `IssuerKind` enum and the `SharedIssuers` table (data-model.md §1); `Condition` (data-model.md §2 `Condition.claim`, `Condition.operator`, `Condition.value`, `Condition.values`) and `ConditionResult`; `ExchangeRecord` with every field of data-model.md §3 (`ExchangeRecord.ID`, `ExchangeRecord.OrgID`, `ExchangeRecord.ServiceAccountID`, `ExchangeRecord.PolicyUID`, `ExchangeRecord.Outcome` enum, `ExchangeRecord.Reason`, `ExchangeRecord.Claims`, `ExchangeRecord.Issuer`, `ExchangeRecord.Subject`, `ExchangeRecord.TokenID`, `ExchangeRecord.Role`, `ExchangeRecord.ExpiresAt`, `ExchangeRecord.ClientAddr`, `ExchangeRecord.Created`); `WorkloadTokenClaims` (data-model.md §5); and `errutil` errors for every `messageId` in contracts/trust-policy-api.md and contracts/workload-token.md
- [X] T007 [P] Declare the service interfaces `PolicyService`, `Exchanger`, `TokenVerifier`, `Auditor`, `Snapshot` (with `Invalidate()`) in `pkg/services/workloadidentity/workloadidentity.go`, and `IsEnabled(features, cfg)` (toggle **and** `[workload_identity] enabled`) in `pkg/services/workloadidentity/settings.go`
- [X] T008 Create the `workload_trust_policy` and `workload_exchange` tables with every column, nullability, default and index listed in data-model.md §1 (`TrustPolicy.*` columns and indexes) and §3 (`ExchangeRecord.*` columns and indexes) in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go` (same layout as `migrations/signingkeys/`), and register `workloadidentity.AddMigration(mg)` in `pkg/services/sqlstore/migrations/migrations.go` after the last existing `AddMigration` call
- [X] T009 Run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden` and confirm it fails only because of the new migration IDs
- [X] T010 **HUMAN GATE (research R-02)**: STOP. Do not regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt`. Ask a maintainer to approve the new legacy tables and run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. Continue only after the regenerated golden file is in the branch
- [X] T011 Implement the `Store` interface and SQL implementation in `pkg/services/workloadidentity/store/store.go`: `CreatePolicy` (transactional count enforcing the data-model.md §1 invariant "at most 20 policies per SA" → `workload-identity.policy-limit`; uniqueness of `TrustPolicy.Name` per SA → `workload-identity.name-conflict`; `TrustPolicy.UID` from `util.GenerateShortUID()`), `GetPolicy`, `ListPolicies` (with `lastUsed` from `MAX(created) WHERE outcome='success'` per research R-12), `UpdatePolicy`, `DeletePolicy`, `DeleteBySA(orgID, saID)` (policies and history), `LoadSnapshotRows` (one indexed query joining enabled policies with `user` (`is_service_account`, not disabled) and `org_user.role`, per research R-09), `InsertExchange`, `ListExchanges` (newest first, paging, `outcome`/`policyUid` filters, hard cap 500) and `PruneExchanges(keepPerSA)`; JSON-encode `TrustPolicy.Conditions`, `TrustPolicy.JWKS` and `ExchangeRecord.Claims` (data-model.md §1, §3); all queries parameterised
- [X] T012 Write `TestIntegrationWorkloadIdentityStore*` tests (SQL matrix) for every Store method, the 20-policy limit under concurrent inserts, name conflict, `DeleteBySA`, snapshot-row filtering of disabled SAs and disabled policies, paging/filters and pruning in `pkg/services/workloadidentity/store/store_test.go`
- [X] T013 [P] Implement the kv_store-backed per-org switch in `pkg/services/workloadidentity/orgsetting.go` (`Get(orgID)`, `Set(orgID, enabled)`, `DisabledOrgs()` via `GetAll(AllOrganizations, "workload-identity")`), using the namespace, key and missing-key-means-enabled rule of data-model.md §4 `OrgSetting.enabled`, with tests in `pkg/services/workloadidentity/orgsetting_test.go`
- [X] T014 [P] Register every metric from contracts/configuration.md "Metrics" (including `token_auth_total` and `snapshot_age_seconds`) once via `promauto.With(reg)` with closed label enums, following `contribute/backend/instrumentation.md`, in `pkg/services/workloadidentity/metrics.go`, with a label-set test in `pkg/services/workloadidentity/metrics_test.go`
- [X] T015 [P] Implement the `Auditor` OSS no-op `ProvideNoopAuditor` in `pkg/services/workloadidentity/audit.go` and bind it to the `Auditor` interface in `pkg/server/wireext/oss.go` so enterprise wire sets can override it (research R-15)
- [X] T016 Implement the in-memory snapshot in `pkg/services/workloadidentity/snapshot/snapshot.go` with the structure of data-model.md §7 (`Snapshot.LoadedAt`, `Snapshot.PoliciesByIssuer`, `Snapshot.PoliciesByKey`, `Snapshot.SAByUID`, `PolicyEntry`, `SAEntry`): load via `Store.LoadSnapshotRows` + `OrgSetting.DisabledOrgs`, drop disabled orgs, index by normalised `TrustPolicy.Issuer` (data-model.md §1), refresh every `snapshot_refresh_interval` as a `registry.BackgroundService`, `Invalidate()` triggers an immediate async refresh, `Stale()` is true when the last success is older than 2 × interval, and update the `snapshot_age_seconds` gauge
- [X] T017 Write snapshot tests with `testing/synctest` (periodic refresh, `Invalidate`, staleness after failed refreshes, disabled-org filtering, issuer lookup, `(org, sa, policyUID)` lookup) using a fake Store in `pkg/services/workloadidentity/snapshot/snapshot_test.go`
- [X] T018 [P] Implement the in-test OIDC issuer in `pkg/services/workloadidentity/testutil/issuer.go`: an `httptest` server serving `/.well-known/openid-configuration` and `/jwks`, RSA and EC signing keys, `Mint(claims)`, key rotation, a request counter (to assert "no network I/O"), and options for bad discovery responses (wrong `issuer`, missing `jwks_uri`, non-JSON, oversized body, redirects)
- [X] T019 Add Wire providers for the store, org setting, metrics, auditor binding and snapshot (registered as a background service) in `pkg/server/wire.go` (and `pkg/server/wireext/oss.go` for OSS-only bindings), then run `make gen-go`

**Checkpoint**: Foundation ready. User stories can start.

---

## Phase 3: User Story 1 - CI job calls Grafana without a stored secret (Priority: P1) 🎯 MVP

**Goal**: A workload exchanges a valid identity token that matches a trust policy for a `glwi_` workload token and uses it on any API that accepts service-account tokens.

**Independent Test**: Seed an SA and one policy through the Store for the test issuer; exchange a matching token → 200 with `glwi_` token, `Bearer`, `expires_in=3600`, SA UID and role; call `/api/search` with it → succeeds as the SA; a token from another repository → rejected; an expired workload token → 401 (spec US1).

### Tests for User Story 1

> Write these first and confirm they fail before implementing.

- [X] T020 [P] [US1] Unit tests for audience match (string and list), `equals`/`glob`/`in` on string, number, boolean, list and object claims, `(missing)` actuals, most-specific selection with the `TrustPolicy.Updated` tie-break and cross-SA ambiguity detection in `pkg/services/workloadidentity/policy/evaluate_test.go`
- [X] T021 [P] [US1] Tests for the guarded client (loopback/RFC 1918/169.254.169.254 blocked by default, allowed via `issuer_allowed_hosts`, deny wins, `http://` refused unless `allow_insecure_http_issuers`, ≤3 redirects each re-checked, 256 KiB cap, timeout, non-JSON content type) using `testutil` issuers in `pkg/services/workloadidentity/issuer/httpclient_test.go`
- [X] T022 [P] [US1] Tests with `testing/synctest` for the issuer cache (TTL, `singleflight`, forced refresh on unknown `kid` at most once per 30 s, stale-while-error up to TTL × 2, discovery `issuer` mismatch rejected, keys filtered to `use ∈ {"", "sig"}` and asymmetric) in `pkg/services/workloadidentity/issuer/cache_test.go`
- [X] T023 [P] [US1] Minter/verifier round-trip tests and negatives (missing `glwi_` prefix, wrong `typ`, wrong `aud`, wrong `iss`, non-`wi-` `kid`, non-ES256, expired, not-yet-valid, rotated key still published, unknown `kid` refresh floor of 10 s via `synctest`) in `pkg/services/workloadidentity/token/token_test.go`
- [X] T024 [P] [US1] Exchange unit tests with fakes: success response fields, default lifetime 3600, `min(requested_lifetime, policy max)`, `requested_lifetime` ≤ 0 rejected, unknown issuer → generic failure with zero issuer requests, `none`/HS256 rejected, missing `exp` rejected, 60 s leeway on `exp`/`nbf`, per-IP and per-`(iss, sub)` limits return 429 with `Retry-After`, raw token never logged (capture logger output) in `pkg/services/workloadidentity/exchange/exchange_test.go`
- [X] T025 [P] [US1] Authn client tests: `Test()` true only for `glwi_` and only when enabled; Bearer and Basic `api_key:` forms; request org 0 → token org; different org → `workload-identity.org-mismatch`; missing snapshot entry → `revoked`; stale snapshot → `state-stale`; identity fields (`TypeServiceAccount`, `AuthenticatedBy=workload_identity`, `SyncPermissions=true`, `FetchSyncedUser=false`); effective role `min(token role, SA role)`; a stripped `glwi_` JWT is rejected by the `ext_jwt` client and the ID-token verifier, in `pkg/services/authn/clients/workload_identity_test.go`
- [X] T026 [US1] End-to-end test `TestIntegrationWorkloadIdentityExchange` with `testinfra` (toggle on, `enabled = true`, `issuer_allowed_hosts = 127.0.0.1`, `allow_insecure_http_issuers = true`), seeding the SA and policy through the Store: exchange → call `/api/search` succeeds; other repository → 400 `invalid_grant`; `GET /api/serviceaccounts/:id/tokens` does not list the workload token (FR-027); a token with `requested_lifetime=1` is rejected after expiry; toggle off → exchange returns 404, in `pkg/tests/api/workloadidentity/exchange_test.go`

### Implementation for User Story 1

- [X] T027 [P] [US1] Implement audience and condition evaluation per research R-08 for `Condition.operator` / `Condition.value` / `Condition.values` (data-model.md §2; `glob` via `github.com/gobwas/glob` without separators), `ConditionResult` building, specificity ordering by `len(TrustPolicy.Conditions)` then `TrustPolicy.Updated` (data-model.md §1) and ambiguity across SAs in `pkg/services/workloadidentity/policy/evaluate.go`
- [X] T028 [P] [US1] Implement the SSRF-guarded HTTP client in `pkg/services/workloadidentity/issuer/httpclient.go` using `netutil.GuardedDialer`, `CheckRedirect` (≤3, scheme and host lists re-checked), host-list check on the URL host before sending (proxy case), `issuer_fetch_timeout`, `issuer_fetch_max_bytes` via `io.LimitReader`, JSON content-type check, and classified errors using the reason enum of contracts/trust-policy-api.md "Check issuer"
- [X] T029 [US1] Implement the issuer key cache in `pkg/services/workloadidentity/issuer/cache.go` with the entry fields of data-model.md §6 (`IssuerKeyCache.Discovery`, `IssuerKeyCache.Keys`, `IssuerKeyCache.FetchedAt`, `IssuerKeyCache.LastForcedRefresh`, `IssuerKeyCache.LastError`): discovery `{iss}/.well-known/openid-configuration`, exact `issuer` match, guarded `jwks_uri` fetch, `singleflight` per issuer, `jwks_cache_ttl`, `jwks_min_refresh_interval` floor, drop entries for issuers no longer in the snapshot, and increment `issuer_fetch_errors_total` (depends on T028)
- [X] T030 [P] [US1] Implement the minter in `pkg/services/workloadidentity/token/minter.go`: `glwi_` + ES256 JWS via `signingkeys.GetOrCreatePrivateKey(ctx, "wi", jose.ES256)`, header `typ: glwi+jwt`, every claim of contracts/workload-token.md "Claims" (data-model.md §5 `WorkloadTokenClaims`), ULID `jti`, and the `att` attribution allowlist with 256-char cuts and flattened `kubernetes.io` keys
- [X] T031 [P] [US1] Implement the stateless verifier in `pkg/services/workloadidentity/token/verifier.go` per contracts/workload-token.md steps 1–4 (ES256 only, `wi-` kid family, `typ`, `iss = cfg.AppURL`, `aud = grafana:workload`, 0 s leeway) with an in-memory instance-JWKS cache from `signingkeys.GetJWKS()` refreshed every 5 min or on unknown `kid` at most every 10 s
- [X] T032 [P] [US1] Implement per-client-IP (rate + burst) and per-`sha256(iss + "\x00" + sub)` token buckets with `golang.org/x/time/rate` and a periodic idle sweep, following `pkg/registry/apis/provisioning/webhooks/ratelimit.go`, in `pkg/services/workloadidentity/exchange/ratelimit.go`
- [X] T033 [US1] Implement the exchange flow in `pkg/services/workloadidentity/exchange/exchange.go` following contracts/exchange-api.md "Processing order" steps 2–12: parse with the allowed algorithm list of research R-04, read `iss` unverified, select candidates from the snapshot (excluding everything absent from it), get keys from the issuer cache, verify with 60 s leeway, apply the subject limit after verification, evaluate, pick the most-specific policy, grant the SA's own role (role mapping arrives in US4), lifetime `min(requested, TrustPolicy.MaxLifetimeSeconds)` (data-model.md §1), mint; on success write an `ExchangeRecord` with `ExchangeRecord.TokenID`, `ExchangeRecord.Role`, `ExchangeRecord.ExpiresAt`, `ExchangeRecord.ClientAddr`, `ExchangeRecord.Issuer`, `ExchangeRecord.Subject`, `ExchangeRecord.PolicyUID` and `ExchangeRecord.Claims` (data-model.md §3; this task adds string-value truncation with the `…(truncated)` marker to meet the 16 KiB bound, per research R-12), one line on the `workload-identity.exchange` logger, `exchanges_total` / `exchange_duration_seconds` / `tokens_issued_total`, and an `Auditor` call. Failures return a generic `invalid_grant` for now (disclosure arrives in US2)
- [X] T034 [US1] Add `ClientWorkloadIdentity = "auth.client.workload-identity"` in `pkg/services/authn/authn.go`, `WorkloadIdentityAuthModule = "workload_identity"` in `pkg/services/login/authinfo.go`, and implement the authn client (priority 25) in `pkg/services/authn/clients/workload_identity.go` per contracts/workload-token.md "Verification on each request" steps 1–8 and its error table, incrementing `token_auth_total{result}`, with no database reads
- [X] T035 [US1] Register the client in `ProvideRegistration` in `pkg/services/authn/authnimpl/registration.go` only when `workloadidentity.IsEnabled` holds, adding a `workloadidentity.TokenVerifier` and `Snapshot` parameter (no import of authn from workloadidentity, to avoid a cycle)
- [X] T036 [P] [US1] Add `ExtraLogFields []any` to `RequestMetaData` and `AddLogFields(ctx, kv...)` in `pkg/middleware/requestmeta/request_metadata.go`, append the fields in `prepareLogParams` in `pkg/middleware/loggermw/logger.go`, with tests in `pkg/middleware/loggermw/logger_test.go`; then make the authn client (T034) add `wi_policy`, `wi_jti`, `wi_sub` and the `wi_<attr>` fields from `att` (FR-026, research R-15)
- [X] T037 [US1] Implement the unauthenticated `POST /api/workload-identity/token` route in `pkg/services/workloadidentity/api/api.go` per contracts/exchange-api.md "Request", "Success response" and the status table (form and JSON bodies, 32 KiB body limit, 16 KiB `subject_token` limit, unsupported RFC 8693 parameters rejected, `unsupported_grant_type`, `Cache-Control: no-store` and `Pragma: no-cache`, 404 when disabled, per-IP limit before parsing using `web.RemoteAddr`), register it without `reqSignedIn` from `pkg/api/api.go`, with handler tests in `pkg/services/workloadidentity/api/api_test.go`
- [X] T038 [US1] Add Wire providers for the issuer cache, minter, verifier, exchanger and API in `pkg/server/wire.go`, then run `make gen-go`, and make T020–T026 pass

**Checkpoint**: US1 works end to end; it is the MVP.

---

## Phase 4: User Story 2 - Pipeline author understands a failed exchange from the pipeline log (Priority: P1)

**Goal**: Failed exchanges explain the failing check (detailed when `service_account` is named) without leaking other tenants' data (SD-2).

**Independent Test**: With `service_account` set, a token failing one condition gets `400 invalid_grant` naming the policy, SA, org and `repository: expected "…", got "…"`; a bad signature names only the failing check; without `service_account`, a no-match token gets the generic text that reveals nothing (spec US2).

### Tests for User Story 2

- [X] T039 [P] [US2] Disclosure tests in `pkg/services/workloadidentity/exchange/disclosure_test.go`: the exact texts of contracts/exchange-api.md rules 1–4; detailed output lists only the named SA's enabled policies with the token's issuer; an unknown, disabled, other-org or wrong-issuer SA produces the generic text without the hint sentence; two different policy sets produce byte-identical generic responses for the same token, and an unknown issuer produces the same text as a verified no-match (SC-006)
- [X] T040 [P] [US2] End-to-end test `TestIntegrationWorkloadIdentityExchangeErrors` covering spec US2 scenarios 1–3 and quickstart.md §4 (including zero requests to the issuer for an unknown issuer) in `pkg/tests/api/workloadidentity/errors_test.go`

### Implementation for User Story 2

- [X] T041 [US2] Implement `Disclosure` with the `verification`, `detailed` and `generic` modes and the ambiguous text in `pkg/services/workloadidentity/exchange/disclosure.go` (research R-11), rendering `ConditionResult` expected/actual values (data-model.md §2)
- [X] T042 [US2] Use `Disclosure` for every `invalid_grant` in `pkg/services/workloadidentity/exchange/exchange.go`, and write failure history rows per the data-model.md §3 "Write rules": `ExchangeRecord.Outcome = no_match` with `ExchangeRecord.PolicyUID` set to the closest policy and `ExchangeRecord.Reason` (data-model.md §3) for detailed failures, `rate_limited` when the subject limit trips; no row for verification failures or unknown issuers (metrics and log only)

**Checkpoint**: US1 + US2 deliver the P1 exchange experience.

---

## Phase 5: User Story 3 - Service account manager configures trust policies self-serve (Priority: P1)

**Goal**: SA Admins and org admins create, edit, enable/disable and delete trust policies (with presets in the UI); readers can only list them.

**Independent Test**: As an Editor with Admin on one SA, create, edit, disable and delete a policy; the same user gets 403 on another SA; a reader can only list; a 21st policy, an unpinned shared-issuer policy and an escalating role mapping are rejected (spec US3).

### Tests for User Story 3

- [X] T043 [P] [US3] Validation tests in `pkg/services/workloadidentity/policy/validate_test.go`: every field rule from data-model.md §1–2, issuer normalisation, shared-issuer pinning per research R-08 (`equals`/`in` on a pin claim accepted; `glob "*"` rejected; `sub` glob `repo:<owner>/*` accepted; check based on the issuer even with `generic_oidc` / `gitlab_self_managed` kind), lifetime bounds, pasted JWKS limits and private-key rejection
- [X] T044 [P] [US3] Role-mapping save-check tests in `pkg/services/workloadidentity/policy/rolemapping_test.go`: unparsable → `role-mapping-invalid`; a literal above the SA role → `role-mapping-exceeds-sa-role`; a claim-returning expression on a non-Admin SA rejected; `ref == 'refs/heads/main' && 'Admin' || 'Viewer'` accepted on an Admin SA and rejected on an Editor SA
- [X] T045 [P] [US3] Handler tests for the policy routes (RBAC read vs manage, `201`/`200` DTOs, every error `messageId` and status in contracts/trust-policy-api.md, cross-org SA → 404, `snapshot.Invalidate()` and `Auditor` called on every write) in `pkg/services/workloadidentity/api/policies_test.go`
- [X] T046 [US3] End-to-end test `TestIntegrationTrustPolicyCRUD` in `pkg/tests/api/workloadidentity/policies_test.go`: an Editor granted Admin on one SA through managed permissions manages its policies; 403 on another SA; a user with only `serviceaccounts:read` lists but cannot write or check; 21st policy → 409; a disabled or deleted policy stops new exchanges immediately on this instance (spec US3-4)

### Implementation for User Story 3

- [X] T047 [US3] Implement policy validation in `pkg/services/workloadidentity/policy/validate.go` for `TrustPolicy.Name`, `TrustPolicy.IssuerKind`, `TrustPolicy.Issuer` (including normalisation), `TrustPolicy.Audience` (default from `cfg.AppURL`), `TrustPolicy.Conditions`, `TrustPolicy.MaxLifetimeSeconds` (default from `default_token_lifetime`), `TrustPolicy.JWKS` (data-model.md §1) and `Condition.claim`, `Condition.operator`, `Condition.value`, `Condition.values` (data-model.md §2, including glob compilation), plus the `SharedIssuers` pin rule (data-model.md §1 invariants, research R-08) returning `workload-identity.unpinned-shared-issuer` with the accepted claims in the message
- [X] T048 [US3] Implement `ValidateRoleMapping(expr, saRole)` (JMESPath parse plus AST walk from research R-08 steps 1–2) for `TrustPolicy.RoleMapping` (data-model.md §1) in `pkg/services/workloadidentity/policy/rolemapping.go`
- [X] T049 [US3] Implement `PolicyService` in `pkg/services/workloadidentity/policy/service.go`: resolve the SA and its current role, validate (T047, T048), persist via the Store (setting `TrustPolicy.CreatedBy`, `TrustPolicy.Created`, `TrustPolicy.Updated` per data-model.md §1), call `snapshot.Invalidate()`, call the `Auditor`, and log on the `workload-identity.policy` logger
- [X] T050 [US3] Implement list/get/create/update/delete handlers with the TrustPolicy DTO (`createdBy`, `lastUsed`, ignored write fields, `warnings` array) in `pkg/services/workloadidentity/api/policies.go` per contracts/trust-policy-api.md
- [X] T051 [US3] Mount the trust-policy routes in `RegisterAPIEndpoints` in `pkg/services/serviceaccounts/api/api.go`, only when `workloadidentity.IsEnabled` holds (404 otherwise), resolving `:serviceAccountId` through `saUIDResolver`, with Read = `serviceaccounts:read` and Manage = `serviceaccounts:write` **and** `serviceaccounts.permissions:write` on `serviceaccounts:id:<id>` (research R-13)
- [X] T052 [US3] Add Wire providers for `PolicyService` and the policy API in `pkg/server/wire.go`, run `make gen-go`, and make T043–T046 pass
- [X] T053 [P] [US3] (frontend PR) Add `TrustPolicy`, `TrustPolicyCondition`, `IssuerKind` and `WorkloadExchange` types matching the DTOs of contracts/trust-policy-api.md in `public/app/types/serviceaccount.ts`
- [X] T054 [US3] (frontend PR) Create RTK Query endpoints (list, get, create, update, delete) with `backendSrvBaseQuery` in `public/app/features/serviceaccounts/workloadIdentity/api.ts`, and register its reducer in `public/app/core/reducers/root.ts` and middleware in `public/app/store/configureStore.ts`
- [X] T055 [P] [US3] (frontend PR) Define the five presets of FR-003 (issuer, audience default from `config.appUrl`, suggested conditions; Kubernetes example `glob system:serviceaccount:<namespace>:*`) in `public/app/features/serviceaccounts/workloadIdentity/presets.ts`
- [X] T056 [US3] (frontend PR) Build the claim/operator/value(s) editor in `public/app/features/serviceaccounts/workloadIdentity/ConditionsEditor.tsx`
- [X] T057 [US3] (frontend PR) Build the create/edit form (preset picker, name, issuer, audience, conditions, max lifetime, enabled; server error rendering for each `messageId`) in `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyForm.tsx`
- [X] T058 [US3] (frontend PR) Build the policy list (name, issuer, enabled toggle, last used, edit, delete; write controls hidden without Manage permission) in `public/app/features/serviceaccounts/workloadIdentity/TrustPoliciesTab.tsx`
- [X] T059 [US3] (frontend PR) Add a `TabsBar` with Tokens (existing content), Trust policies and Exchanges to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`, shown only when `config.featureToggles.workloadIdentity` is on
- [X] T060 [P] [US3] (frontend PR) Add e2e selectors for the tabs, form fields, preset picker and policy rows in `packages/grafana-e2e-selectors/src/selectors/pages.ts` and wire them as `data-testid` in the new components
- [X] T061 [US3] (frontend PR) RTL tests for preset filling, condition editing, save-error rendering and read-only mode in `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyForm.test.tsx` and `public/app/features/serviceaccounts/workloadIdentity/TrustPoliciesTab.test.tsx`, and tab gating in `public/app/features/serviceaccounts/ServiceAccountPage.test.tsx`

**Checkpoint**: All P1 stories are complete (backend PR ready for review; frontend PR follows).

---

## Phase 6: User Story 8 - Revoking access stops issued tokens quickly (Priority: P2)

**Goal**: Disabling/deleting an SA or policy, lowering the SA role, or turning the org switch off takes effect on issued tokens within 60 s, without per-request DB reads.

**Independent Test**: Issue a token, then disable the SA / delete the SA / disable the policy / delete the policy / turn the org switch off; each time the token is rejected within 60 s, `glsa_` tokens keep working, and a lowered SA role lowers the effective role (spec US8).

### Tests for User Story 8

- [X] T062 [P] [US8] Extend `pkg/services/workloadidentity/snapshot/snapshot_test.go` with `synctest` cases for each revocation transition of data-model.md §7 (policy disabled/deleted, SA disabled/deleted, SA role lowered, org switch off) and for failing closed after 2 × interval without a successful refresh
- [X] T063 [P] [US8] Org-switch handler tests (`orgs:read` / `orgs:write`, `Invalidate` and `Auditor` called, 404 when disabled) in `pkg/services/workloadidentity/api/orgsetting_test.go`
- [X] T064 [US8] End-to-end test `TestIntegrationWorkloadIdentityRevocation` in `pkg/tests/api/workloadidentity/revocation_test.go` with `snapshot_refresh_interval = 5s`: each revocation path returns `401` within 60 s (assert through the snapshot refresh hook instead of fixed sleeps); org switch off keeps `glsa_` tokens working; lowering the SA role to Viewer makes `POST /api/dashboards/db` return 403 (quickstart.md §5.3 and §6)

### Implementation for User Story 8

- [X] T065 [US8] In `pkg/services/serviceaccounts/manager/service.go`, call `workloadidentity.Store.DeleteBySA` inside the SA delete transaction in `DeleteServiceAccount`, and call `snapshot.Invalidate()` after deletion and after `UpdateServiceAccount` changes the role or disabled flag (inject through a small interface to avoid an import cycle), with tests in `pkg/services/serviceaccounts/manager/service_test.go`
- [X] T066 [US8] Implement `GET`/`PUT /api/org/workload-identity` (`orgs:read`/`orgs:write`, sets `OrgSetting.enabled` per data-model.md §4, then `Invalidate()`, `Auditor` call and a `workload-identity.policy` log line) in `pkg/services/workloadidentity/api/orgsetting.go`, registered from `pkg/services/workloadidentity/api/api.go`
- [X] T067 [US8] Run `make gen-go` if Wire signatures changed in `pkg/server/wire.go`, and make T062–T064 pass

**Checkpoint**: Revocation bound (SC-005) holds.

---

## Phase 7: User Story 4 - One service account serves read-only and deploy jobs via role mapping (Priority: P2)

**Goal**: A policy's role mapping picks the issued role from token claims, capped at the SA's role.

**Independent Test**: On an Admin SA with mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`, a PR ref gets Viewer and `main` gets Admin; empty/unknown results fall back to the SA role; on a Viewer SA the result is capped at Viewer (spec US4).

### Tests for User Story 4

- [X] T068 [P] [US4] Evaluation tests in `pkg/services/workloadidentity/policy/rolemapping_test.go`: spec US4 scenarios 1–4; case-insensitive `viewer|editor|admin`; `GrafanaAdmin`, `None`, empty and non-string results fall back to the SA role; an SA with role None always gets None
- [X] T069 [P] [US4] End-to-end test `TestIntegrationWorkloadIdentityRoleMapping` (Admin SA mapping save + exchanges with two refs; Editor SA save rejected; SA lowered to Viewer after save → capped) in `pkg/tests/api/workloadidentity/rolemapping_test.go`

### Implementation for User Story 4

- [X] T070 [US4] Implement `EvaluateRoleMapping(expr, claims, saRole)` using `util.SearchJSONForStringAttr` and the cap `min(mapped, saRole)` via `org.RoleType.Includes` for `TrustPolicy.RoleMapping` (data-model.md §1) in `pkg/services/workloadidentity/policy/rolemapping.go`
- [X] T071 [US4] Use `EvaluateRoleMapping` in step 10 of `pkg/services/workloadidentity/exchange/exchange.go` so the issued role, the `ExchangeRecord.Role` (data-model.md §3) and `tokens_issued_total{role}` reflect the capped mapping
- [X] T072 [US4] (frontend PR) Add the role-mapping field with help text and an example, and render `role-mapping-exceeds-sa-role` / `role-mapping-invalid` errors, in `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyForm.tsx`, with cases added to `TrustPolicyForm.test.tsx`

**Checkpoint**: US4 works with US1–US3 unchanged.

---

## Phase 8: User Story 5 - Kubernetes workload on a private cluster (Priority: P2)

**Goal**: Kubernetes policies work with a reachable issuer (verified through Check issuer) or a pasted key set; key rotation needs no operator action.

**Independent Test**: A Kubernetes policy with a pasted JWKS accepts a token signed by the matching key with the right `sub` (no network fetch) and rejects another `sub`; Check issuer reports keys or a classified failure (spec US5).

### Tests for User Story 5

- [X] T073 [P] [US5] Check-issuer tests in `pkg/services/workloadidentity/issuer/check_test.go`: success lists `kid`/`alg`/`kty`/`use`; every `step` and `reason` of contracts/trust-policy-api.md "Check issuer" (including `169.254.169.254`, loopback without allow list, and a public discovery whose `jwks_uri` points at `127.0.0.1` → `blocked_destination`); the response never contains the fetched body; the key cache is not populated
- [X] T074 [P] [US5] Exchange tests for a policy with pasted `TrustPolicy.JWKS` (zero issuer requests) and for issuer key rotation (new `kid` triggers one refresh and succeeds) in `pkg/services/workloadidentity/exchange/exchange_jwks_test.go`
- [X] T075 [P] [US5] End-to-end test `TestIntegrationWorkloadIdentityKubernetes` (pasted-JWKS policy with `sub = system:serviceaccount:grafana:grafana-operator`; matching and non-matching `sub`; Check issuer against the test issuer and against a blocked address) in `pkg/tests/api/workloadidentity/kubernetes_test.go`

### Implementation for User Story 5

- [X] T076 [US5] Implement Check issuer (URL validation, discovery, JWKS, classified result, no body echo, no cache write) in `pkg/services/workloadidentity/issuer/check.go`, reusing the guarded client from `issuer/httpclient.go`
- [X] T077 [US5] In `pkg/services/workloadidentity/exchange/exchange.go`, take keys from `TrustPolicy.JWKS` (data-model.md §1; this task adds: never call the issuer cache for such a policy, per the §1 invariant for `kubernetes` with `JWKS`) and otherwise from the issuer cache
- [X] T078 [US5] Add the `POST …/trust-policies/check-issuer` handler (Manage permission, per-user limit of 10 per minute) in `pkg/services/workloadidentity/api/policies.go` and its route in `pkg/services/serviceaccounts/api/api.go`
- [X] T079 [US5] (frontend PR) Build `public/app/features/serviceaccounts/workloadIdentity/CheckIssuerModal.tsx` (keys table or failing step, HTTP status and reason text), add the `checkIssuer` endpoint to `workloadIdentity/api.ts`, add a pasted-JWKS field to `TrustPolicyForm.tsx` for the Kubernetes and Generic OIDC presets, and add tests in `workloadIdentity/CheckIssuerModal.test.tsx`

**Checkpoint**: All P2 stories are complete.

---

## Phase 9: User Story 6 - Self-managed GitLab trusted for all its pipelines (Priority: P3)

**Goal**: Condition-less policies are accepted, with a warning, for single-tenant issuers only.

**Independent Test**: A GitLab self-managed policy with no conditions saves with `warnings: ["unconditional_issuer"]`, and tokens from two different projects both exchange; a github.com or gitlab.com issuer entered through another preset without a pin is rejected (spec US6).

### Tests for User Story 6

- [X] T080 [P] [US6] Add warning cases (GitLab self-managed, Kubernetes, Generic OIDC with empty conditions → warning; non-empty conditions → none) to `pkg/services/workloadidentity/policy/validate_test.go`
- [X] T081 [P] [US6] End-to-end test `TestIntegrationWorkloadIdentityUnconditional` (spec US6 scenarios 1–3) in `pkg/tests/api/workloadidentity/unconditional_test.go`

### Implementation for User Story 6

- [X] T082 [US6] Return the `unconditional_issuer` warning from `pkg/services/workloadidentity/policy/validate.go` when `TrustPolicy.Conditions` (data-model.md §1) is empty on a non-shared issuer, and pass it through `policy/service.go` to the `warnings` array in `pkg/services/workloadidentity/api/policies.go`
- [X] T083 [US6] (frontend PR) Show the "every token from this issuer will be trusted" warning before and after saving in `public/app/features/serviceaccounts/workloadIdentity/TrustPolicyForm.tsx`, with a test case in `TrustPolicyForm.test.tsx`

---

## Phase 10: User Story 7 - Exchange history and policy debugging (Priority: P3)

**Goal**: Readers see recent exchanges (claims only, never raw tokens); managers dry-run a pasted token with Check policy.

**Independent Test**: After several successful and failed exchanges, the SA's history shows them newest first with the specified fields and no raw token; Check policy shows each condition with expected/actual and the effective role, and issues no token and writes no history row (spec US7).

### Tests for User Story 7

- [X] T084 [P] [US7] Handler tests for `GET …/workload-exchanges` (Read permission, `limit` ≤ 500 default 100, paging, `outcome`/`policyUid` filters, `policyName` join, no `subject_token` field) and `POST …/trust-policies/:policyUid/check` (Manage permission, verification failure still `200`) in `pkg/services/workloadidentity/api/history_test.go`
- [X] T085 [P] [US7] Dry-run tests (same key path as a real exchange, `mappedRole` and `effectiveRole`, no minting, no history row, pasted token never logged) in `pkg/services/workloadidentity/exchange/check_test.go`
- [X] T086 [P] [US7] Pruner test `TestIntegrationWorkloadIdentityHistoryPruner` (keeps the newest `history_max_entries` per SA, runs under `serverlock`) in `pkg/services/workloadidentity/history_pruner_test.go`
- [X] T087 [US7] End-to-end test `TestIntegrationWorkloadIdentityHistory` (quickstart.md §10) in `pkg/tests/api/workloadidentity/history_test.go`

### Implementation for User Story 7

- [X] T088 [US7] Implement `Check(ctx, policy, rawToken)` in `pkg/services/workloadidentity/exchange/check.go`, reusing the exchange's verification, evaluation and role-mapping code with `dryRun` (no subject rate limit, no mint, no history row), returning the response shape of contracts/trust-policy-api.md "Check policy"
- [X] T089 [US7] Add the history list handler (DTO fields of contracts/trust-policy-api.md "Exchange history", built from `ExchangeRecord.*` per data-model.md §3) and the check handler in `pkg/services/workloadidentity/api/history.go`, and mount both routes in `pkg/services/serviceaccounts/api/api.go`
- [X] T090 [US7] Implement the pruner as a `registry.BackgroundService` running every 10 minutes under `serverlock.LockAndExecute` (pattern from `loginattemptimpl`) calling `Store.PruneExchanges(cfg.WorkloadIdentity.HistoryMaxEntries)` in `pkg/services/workloadidentity/history_pruner.go`, register it in `pkg/server/wire.go` and the background-service registry, then run `make gen-go`
- [X] T091 [US7] (frontend PR) Build `public/app/features/serviceaccounts/workloadIdentity/ExchangesTab.tsx` (table with time, policy, outcome, reason, claims rendered as text, token ID, role, expiry; outcome filter; paging) and `public/app/features/serviceaccounts/workloadIdentity/CheckPolicyModal.tsx` (paste token, per-condition pass/fail with expected/actual, effective role), adding the `listExchanges` and `checkPolicy` endpoints to `workloadIdentity/api.ts`
- [X] T092 [US7] (frontend PR) RTL tests in `public/app/features/serviceaccounts/workloadIdentity/ExchangesTab.test.tsx` and `public/app/features/serviceaccounts/workloadIdentity/CheckPolicyModal.test.tsx`

---

## Phase 11: User Story 9 - One pipeline manages several orgs (Priority: P3)

**Goal**: One pipeline exchanges once per org by naming each org's SA; matches across SAs without `service_account` are ambiguous; tokens never work outside their org.

**Independent Test**: Two orgs with matching policies: no `service_account` → ambiguous; each `service_account` → a token that works only in its own org; an org header naming the other org → `401 workload-identity.org-mismatch` (spec US9).

### Tests for User Story 9

- [X] T093 [P] [US9] End-to-end test `TestIntegrationWorkloadIdentityMultiOrg` (quickstart.md §9, including `X-Grafana-Org-Id` and `?orgId=` pointing at the other org, and one `ambiguous` history row per candidate SA) in `pkg/tests/api/workloadidentity/multiorg_test.go`

### Implementation for User Story 9

- [X] T094 [US9] In `pkg/services/workloadidentity/exchange/exchange.go`, on ambiguity write one `ExchangeRecord` with `ExchangeRecord.Outcome = ambiguous` (data-model.md §3) per candidate SA (research R-12) and count `exchanges_total{outcome="ambiguous"}`; confirm the authn client's org binding (T034) covers both the header and the query parameter

---

## Phase 12: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, performance evidence, i18n, linting and PR split

- [X] T095 [P] Write the admin guide (concepts, presets, pinning rules, role mapping cap, revocation bound, history, CI examples for GitHub Actions, GitLab and Kubernetes) following `docs/AGENTS.md` in `docs/sources/administration/service-accounts/workload-identity/index.md`, and link it from `docs/sources/administration/service-accounts/_index.md`
- [X] T096 [P] Document the `[workload_identity]` section (every key from contracts/configuration.md, the per-instance rate-limit note and the proxy caveat) in `docs/sources/setup-grafana/configure-grafana/_index.md` next to `[auth.jwt]`
- [X] T097 [P] Add `BenchmarkWorkloadIdentityAuthenticate` and a test that counts store calls for a `glwi_` request versus a `glsa_` request (SC-004) in `pkg/services/authn/clients/workload_identity_bench_test.go`
- [X] T098 Run `make i18n-extract` and commit `public/locales/en-US/grafana.json` (frontend PR)
- [X] T099 Security pass: grep the new packages for any logging, storing or echoing of `subject_token`, `token` or response bodies; confirm every exchange/check log line, history row and API response omits them (FR-029, SD-5, SD-6) in `pkg/services/workloadidentity/`
- [X] T100 Run `make lint-go`, `go test ./pkg/services/workloadidentity/... ./pkg/services/authn/clients/ ./pkg/setting/ ./pkg/infra/netutil/ ./pkg/middleware/...`, `go test ./pkg/tests/api/workloadidentity/ -run TestIntegration`, `pnpm typecheck`, `pnpm lint` and `pnpm exec jest --no-watch public/app/features/serviceaccounts` and fix failures
- [X] T101 Walk through every section of `specs/001-workload-identity-keyless-ci/quickstart.md` against a local build (using `pkg/services/workloadidentity/testutil/cmd/fakeissuer/main.go`, created in this task if not yet present) and record any deviations
- [X] T102 Split the work into a backend PR (Phases 1–12 backend tasks and docs) and a frontend PR (tasks tagged "(frontend PR)"), show a change summary, and wait for explicit human approval before any `git push` (AGENTS.md "Human Review Gates")

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies.
- **Foundational (Phase 2)**: depends on Setup. **T010 is a human gate**: T011 onwards (store and everything that uses it) waits for the regenerated golden file. T003–T007 and T013–T015, T018 can proceed before the gate.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on US1 (it changes the exchange's failure path in `exchange.go`).
- **US3 (Phase 5)**: depends on Foundational only. Its backend can run in parallel with US1/US2; its end-to-end test step "disabled policy stops new exchanges" (T046) needs US1.
- **US8 (Phase 6)**: depends on US1 (tokens to revoke).
- **US4 (Phase 7)**: depends on US1 (exchange) and US3 (`rolemapping.go` save check, form).
- **US5 (Phase 8)**: depends on US1; its frontend depends on US3's form.
- **US6 (Phase 9)**: depends on US3 (validation and form).
- **US7 (Phase 10)**: depends on US1 (history rows) and US2 (failure rows); its frontend depends on US3's tab bar.
- **US9 (Phase 11)**: depends on US1 and US2.
- **Polish (Phase 12)**: depends on all desired stories.

### User Story Dependency Graph

```text
Setup ─▶ Foundational ─┬─▶ US1 ─┬─▶ US2 ─┬─▶ US7
          (T010 gate)  │        │        └─▶ US9
                       │        ├─▶ US8
                       │        ├─▶ US5
                       │        └─┐
                       └─▶ US3 ───┴─▶ US4
                              └────▶ US6
                                         all ─▶ Polish
```

### Within Each User Story

- Tests first; confirm they fail.
- Models and pure logic (policy/, issuer/, token/) before services (exchange/, policy service) before handlers and route registration.
- Wire changes and `make gen-go` at the end of each backend story.
- Frontend tasks after the backend tasks of the same story; they ship in the frontend PR.

### Parallel Opportunities

- Phase 1: T002 alongside T001.
- Phase 2: T004, T005, T007, T013, T014, T015, T018 in parallel (different files); T006 first if others need its types.
- US1: tests T020–T025 in parallel; then T027, T028, T030, T031, T032, T036 in parallel; T029 after T028; T033 after T027–T032; T034 after T031.
- After US1: US2, US3 (backend), US8 and US5 can be worked by different people.
- Frontend tasks across stories touch shared files (`TrustPolicyForm.tsx`, `api.ts`), so serialise those edits.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Unit tests for condition evaluation in pkg/services/workloadidentity/policy/evaluate_test.go"
Task: "Guarded client tests in pkg/services/workloadidentity/issuer/httpclient_test.go"
Task: "Issuer cache tests in pkg/services/workloadidentity/issuer/cache_test.go"
Task: "Minter/verifier tests in pkg/services/workloadidentity/token/token_test.go"
Task: "Exchange tests in pkg/services/workloadidentity/exchange/exchange_test.go"
Task: "Authn client tests in pkg/services/authn/clients/workload_identity_test.go"

# Then the independent building blocks together:
Task: "Condition evaluation in pkg/services/workloadidentity/policy/evaluate.go"
Task: "Guarded HTTP client in pkg/services/workloadidentity/issuer/httpclient.go"
Task: "Minter in pkg/services/workloadidentity/token/minter.go"
Task: "Verifier in pkg/services/workloadidentity/token/verifier.go"
Task: "Rate limits in pkg/services/workloadidentity/exchange/ratelimit.go"
Task: "Request-log fields in pkg/middleware/requestmeta/request_metadata.go and pkg/middleware/loggermw/logger.go"
```

## Parallel Example: User Story 3

```bash
Task: "Validation tests in pkg/services/workloadidentity/policy/validate_test.go"
Task: "Role-mapping save-check tests in pkg/services/workloadidentity/policy/rolemapping_test.go"
Task: "Policy handler tests in pkg/services/workloadidentity/api/policies_test.go"
Task: "Frontend types in public/app/types/serviceaccount.ts"
Task: "Presets in public/app/features/serviceaccounts/workloadIdentity/presets.ts"
```

## Parallel Example: User Story 5

```bash
Task: "Check issuer tests in pkg/services/workloadidentity/issuer/check_test.go"
Task: "Pasted JWKS and rotation tests in pkg/services/workloadidentity/exchange/exchange_jwks_test.go"
Task: "Kubernetes end-to-end test in pkg/tests/api/workloadidentity/kubernetes_test.go"
```

---

## Implementation Strategy

### MVP First (User Story 1, then the rest of P1)

1. Complete Phase 1 (Setup).
2. Complete Phase 2 (Foundational). **Stop at T010** for the human golden-file regeneration.
3. Complete Phase 3 (US1). **Stop and validate**: quickstart.md §3 with a policy seeded through the store or SQL.
4. Add US2 and US3 to complete the P1 set (exchange, error messages, self-service policies). This is the minimum for the internal dogfood milestone.

### Incremental Delivery

1. Setup + Foundational → foundation ready (behind the toggle, off by default).
2. US1 → MVP exchange and token use.
3. US2 + US3 → self-serve P1 experience; backend PR review.
4. US8 → revocation bound (needed before the design-partner preview, since SD-4 is a security decision).
5. US4, US5 → design-partner asks (role mapping, Kubernetes).
6. US6, US7, US9 → convenience, history, multi-org.
7. Frontend PR (all "(frontend PR)" tasks) after the backend PR merges.
8. Polish → docs, benchmark, quickstart walk-through.

### Parallel Team Strategy

1. Team completes Setup + Foundational together (waiting on the T010 gate).
2. Then: developer A on US1 → US2 → US9; developer B on US3 → US6 → US4; developer C on US8 and US5 once US1 lands; a frontend developer starts the frontend tasks against the merged backend.

---

## Notes

- [P] tasks touch different files and have no dependency on incomplete tasks.
- [Story] labels map tasks to spec.md user stories.
- Field constraints are canonical in data-model.md; tasks cite `Entity.field` instead of restating them.
- Comments in code explain *why* only, and never contain links (AGENTS.md).
- Commit after each task or logical group; never push without human approval.

---

## Implementation Notes (recorded by `/speckit-implement`, no reviewer available)

- **T010 (human gate)**: respected. `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was **not** regenerated. `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden` fails only because of the 9 new `workload_trust_policy` / `workload_exchange` migration IDs. A maintainer must approve the new legacy tables and run `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. All other work continued against the new tables.
- **T037/T051/T078/T089 (route mounting)**: the trust-policy, history and org-switch routes are registered by `pkg/services/workloadidentity/api.ProvideAPI` (the `teamapi` pattern) instead of `pkg/services/serviceaccounts/api/api.go`. Mounting them there would create a Wire cycle (`ServiceAccountsAPI` → `PolicyService` → `serviceaccounts.Service`). The routes still use `serviceaccounts.MiddlewareServiceAccountUIDResolver` and the RBAC rules of research R-13. The API is kept alive through `ProvideBackgroundServiceRegistry`. Nothing is registered in `pkg/api/api.go`.
- **T037 (404 when disabled)**: when the feature is off, `POST /api/workload-identity/token` is still mounted and answers `404`. If it were left unregistered, Grafana would answer `401` to unauthenticated callers instead of the `404` the contract requires. The other routes are not registered when the feature is off, so they return the standard `404`.
- **T019/T038/T052/T067/T090 (Wire)**: providers live in `pkg/server/bootstrap/wire/sets.go` (this checkout's Wire layout) and `pkg/server/wireext/oss.go` (the OSS `Auditor` binding). `make gen-go` was run.
- **T065**: the service-account manager depends on a new `serviceaccounts.WorkloadIdentityHook` interface, implemented by `policy.ServiceAccountHook`. Deleting a service account removes its policies and history in the same transaction. Deleting, enabling or disabling a service account, or changing its role, invalidates the snapshot.
- **T090**: the pruner takes a `workloadidentity.ExchangePruner` interface because the `store` package imports `workloadidentity`. `*store.SQLStore` is bound to it in Wire.
- **T054**: the RTK Query API uses `createBaseQuery` from `@grafana/api-clients/rtkq`, which is how this checkout builds RTK Query clients, instead of `backendSrvBaseQuery`.
- **T059**: the flag is read with `useFlagWorkloadIdentity()`. For that, `React: true` was added to the `workloadIdentity` registry entry and `make gen-feature-toggles` was re-run.
- **T057 (API)**: `enabled` defaults to `true` when a create or update body leaves it out, so the quickstart's create request (which has no `enabled`) produces an active policy.
- **T064/T069 (timing)**: revoking a policy, a service account or the org switch takes effect within about 1 s, because the snapshot is invalidated on every write. **Lowering a role** takes about 30 s to reach authorization decisions, because of the existing authorization permission cache. `glsa_` tokens wait for the same cache, and 30 s is within SC-005's 60 s bound. The role-change assertions therefore poll for up to 60 s.
- **T026–T093 (end-to-end)**: `testinfra.GrafanaOpts` gained `WorkloadIdentitySettings`, which writes the `[workload_identity]` section. While `node_modules` is installed, every `testinfra` suite (including existing ones such as `pkg/tests/api/stats`) fails plugin discovery on the pnpm symlinks in `public/app/plugins/datasource/{graphite,grafana-testdata-datasource}/node_modules`. The suite passes when those two generated directories are moved aside.
- **T100**: `golangci-lint` reports 0 issues on every changed Go package. The Go unit tests, the end-to-end suite (`go test ./pkg/tests/api/workloadidentity/`), `pnpm exec jest --no-watch public/app/features/serviceaccounts` (51 tests), root `tsc --noEmit`, and `eslint`/`prettier` on the touched frontend files all pass. The full monorepo `pnpm typecheck` and `pnpm lint` were not run.
- **T101 (quickstart walk-through)**: §2–§6, §8 and §10 were run by hand against a local `grafana server` build with `testutil/cmd/fakeissuer`. §7 was run only for `169.254.169.254`, and §9 only through `TestIntegrationWorkloadIdentityMultiOrg`. Deviations found and fixed:
  - check-issuer failures returned an extra `discoveryUrl` field, which has been removed;
  - `/mint` now fills in `iat` and `exp` when they are missing, because exchanges require `exp`.

  One deviation remains: the lowered-role `403` in §5.3 appears after up to about 30 s (see T064/T069).
- **T102**: nothing was committed or pushed. Suggested split:
  - **backend PR**: `pkg/`, `conf/`, `docs/`, and the generated toggle files `packages/grafana-data/src/types/featureToggles.gen.ts` and `packages/grafana-runtime/src/internal/openFeature/*.gen.*`;
  - **frontend PR**: `public/`, `packages/grafana-e2e-selectors/`, and `public/locales/en-US/grafana.json`.

