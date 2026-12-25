---

description: "Task list for Workload Identity for Service Accounts (Keyless CI)"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD, but plan.md gates G2 and G9 and research R15 require tests for all new functionality, and plan.md makes the cross-authorizer test matrix a release gate for User Story 4. Tests are written with the code they cover (not test-first), sit beside it, and use `testing/synctest` for anything time-dependent. Only store tests are `TestIntegration*`.

**Organization**: Tasks are grouped by user story, in spec priority order (P1: US1, US2, US7; P2: US3, US4, US5; P3: US6, US8).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Exact file paths are in every description

## Path Conventions

- Backend: `pkg/…` (Go). New code lives under `pkg/services/serviceaccounts/workloadidentity/`.
- Frontend: `public/app/features/serviceaccounts/…` (TypeScript/React).
- Tasks marked **(frontend PR)** go in a separate pull request from the backend tasks (plan.md gate G4). Every story's backend tasks are complete and testable without them.
- Field constraints are defined once, in [data-model.md](./data-model.md). Tasks cite them as `Entity.field` and do not repeat them.

## Decisions made while generating tasks

Nobody was available to answer questions; these were decided here and should be reviewed with the plan's "Decisions for reviewers" (research.md).

| # | Decision | Reason |
|---|---|---|
| TD1 | Test tasks are included although the spec does not request TDD. | plan.md gates G2/G9, research R15, and the US4 release gate require them. |
| TD2 | The outbound guard, policy validation, the store for all four tables and the cascade delete are Foundational. | Both the exchange (US1) and policy saving (US2) need them; plan.md phase A. |
| TD3 | Role-ceiling enforcement in every authorizer (hook, ceiling, deny where it cannot be applied) is part of US1, not US4. | A token must never act above the role it carries (FR-036, SC-006) even without role mapping, for example when the service account's role is raised after issue. US4 adds mapping evaluation and the full test matrix. |
| TD4 | Until US4 is done, an exchange against a policy that has a role mapping fails closed (T035). Until US5 is done, policies with a pasted key set are never honoured at exchange (T034). | An MVP cut after US1 must not issue a token with a role or trust the design has not yet enforced. |
| TD5 | US1 verifies its exchange in Go tests by creating policies through the store. The manual quickstart Scenario 1 needs the create route from US2. | Keeps US1 independent of the management API. |
| TD6 | The org on/off routes are in US7; the exchange and the snapshot honour the org setting from US1. | Turning an org off is a withdrawal of trust; US1 scenario 5 only needs the setting to be respected. |
| TD7 | US1 returns level-1 descriptions and a bare level-2 first line. Claim echo, reference identifier in the response, level 3 and failure history rows are US3. | The safest description is the smallest; US3 adds detail under the disclosure rules. |

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, configuration and the package skeleton. The feature stays off by default.

- [X] T001 Add the `workloadIdentity` feature toggle (experimental, default off, identity-access owner) to `pkg/services/featuremgmt/registry.go`, then run `make gen-feature-toggles` and commit the generated Go and frontend files
- [X] T002 [P] Parse `[workload_identity]` into a `WorkloadIdentitySettings` struct in new `pkg/setting/setting_workload_identity.go` and call it from `pkg/setting/setting.go`: the seven keys, defaults and startup validation in contracts/configuration.md (an invalid value is a startup error, never a silent default); cover defaults, ranges, env override and each rejected value in `pkg/setting/setting_workload_identity_test.go`
- [X] T003 [P] Add the `[workload_identity]` section, exactly as written in contracts/configuration.md, to `conf/defaults.ini`, and the same section commented out to `conf/sample.ini`
- [X] T004 [P] Create the interface package `pkg/services/serviceaccounts/workloadidentity/workloadidentity.go`: `Service`, `TokenVerifier` and `AuditRecorder` interfaces, a no-op `AuditRecorder`, the model structs (trust policy, condition, exchange entry, org setting, workload-token info, check results), the reason codes listed for `Exchange history entry.reason_code` in data-model.md, issuer-kind and outcome constants, and `errutil` errors. It must import nothing from `authn`, `wiimpl` or `store` (plan.md "Dependency direction")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, storage, permissions, policy rules and the outbound guard that every story builds on.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Schema and storage

- [X] T005 Create `pkg/services/sqlstore/migrations/workloadidentity/migrations.go` with the `workload_identity_trust_policy` table and its four indexes, using the migrator's portable types. Columns and constraints are those of data-model.md §1: `Trust policy.id`, `Trust policy.uid`, `Trust policy.org_id`, `Trust policy.service_account_id`, `Trust policy.name`, `Trust policy.enabled`, `Trust policy.issuer`, `Trust policy.issuer_hash`, `Trust policy.issuer_kind`, `Trust policy.audience`, `Trust policy.conditions`, `Trust policy.role_mapping`, `Trust policy.max_lifetime_seconds`, `Trust policy.jwks`, `Trust policy.tokens_valid_after`, `Trust policy.last_disabled_at`, `Trust policy.created_by`, `Trust policy.created`, `Trust policy.updated`
- [X] T006 Add the `workload_identity_exchange` table and its three indexes to `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`, per data-model.md §2: `Exchange history entry.id`, `Exchange history entry.uid`, `Exchange history entry.org_id`, `Exchange history entry.service_account_id`, `Exchange history entry.policy_uid`, `Exchange history entry.policy_name`, `Exchange history entry.reference_id`, `Exchange history entry.outcome`, `Exchange history entry.reason_code`, `Exchange history entry.checks`, `Exchange history entry.claims`, `Exchange history entry.issuer_kind`, `Exchange history entry.token_id`, `Exchange history entry.token_role`, `Exchange history entry.token_expires_at`, `Exchange history entry.revoked_at`, `Exchange history entry.revoked_by`, `Exchange history entry.created`. No column may be able to hold a token
- [X] T007 Add the `workload_identity_revoked_token` and `workload_identity_org_setting` tables to `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`, per data-model.md §3 (`Revoked workload token.id`, `Revoked workload token.token_id`, `Revoked workload token.org_id`, `Revoked workload token.service_account_id`, `Revoked workload token.expires_at`, `Revoked workload token.created`) and §4 (`Org Workload Identity setting.org_id`, `Org Workload Identity setting.enabled`, `Org Workload Identity setting.tokens_valid_after`, `Org Workload Identity setting.updated_by`, `Org Workload Identity setting.updated`)
- [X] T008 Register the new migration package in `pkg/services/sqlstore/migrations/migrations.go` (depends on T005–T007)
- [X] T009 Implement the trust-policy store in `pkg/services/serviceaccounts/workloadidentity/store/policy_store.go`: create (the 20-policy count in the same transaction as the insert, `Trust policy.uid` generated, `Trust policy.issuer_hash` derived), get/list/update/delete always filtered by `org_id`, `service_account_id` and `uid` (FR-054), list enabled by issuer hash then exact issuer, and one query that loads the snapshot rows. Update implements the state transitions in data-model.md §1 for `Trust policy.enabled`, `Trust policy.last_disabled_at` and `Trust policy.tokens_valid_after` (raised on disable and on a change to issuer, audience, conditions, role mapping or key set; never lowered; unchanged on enable, rename or lifetime change). Parameterised queries only
- [X] T010 [P] Implement the exchange-history and revocation store in `pkg/services/serviceaccounts/workloadidentity/store/exchange_store.go`: insert entry, list newest-first with `limit`/`before` capped at the history size, get by `(org, service account, uid)`, mark revoked under the rule on `Exchange history entry.revoked_at` in data-model.md §2 together with the `Revoked workload token` insert in one transaction, load unexpired revoked IDs, prune to the newest N per service account, delete revocations past `Revoked workload token.expires_at`
- [X] T011 [P] Implement the org-setting store in `pkg/services/serviceaccounts/workloadidentity/store/org_setting_store.go`: get (absent row means enabled, per `Org Workload Identity setting.enabled`), upsert that raises `Org Workload Identity setting.tokens_valid_after` when turning off and never lowers it, and load-all for the snapshot
- [X] T012 Write `TestIntegrationWorkloadIdentity*` store tests in `pkg/services/serviceaccounts/workloadidentity/store/store_test.go` (short-mode guard per the backend testing guidelines): 21st policy refused, duplicate name refused, a policy UID addressed under another service account or org is not found, every state transition and watermark rule, history ordering/paging/pruning, revoke rules and idempotency, org-setting default
- [X] T013 Extend `serviceAccountDeletions` in `pkg/services/serviceaccounts/database/store.go` to delete the service account's rows from `workload_identity_trust_policy`, `workload_identity_exchange` and `workload_identity_revoked_token` (SQL only, no import of the new packages), and assert the cascade in `pkg/services/serviceaccounts/database/store_test.go` (FR-042)

### Permissions

- [X] T014 [P] Add `ActionTrustPoliciesRead` (`serviceaccounts.trustpolicies:read`) and `ActionTrustPoliciesWrite` (`serviceaccounts.trustpolicies:write`) to `pkg/services/serviceaccounts/models.go`
- [X] T015 Add the read action to `fixed:serviceaccounts:reader` and both actions to `fixed:serviceaccounts:writer` on `serviceaccounts:*` in `pkg/services/serviceaccounts/manager/roles.go` (depends on T014)
- [X] T016 Add the read action to `ServiceAccountEditActions` and both to `ServiceAccountAdminActions` in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go`, and confirm `pkg/services/authz/rbac/mapper.go`, which reads those lists, still maps correctly (depends on T014)
- [X] T017 Add a test in `pkg/services/accesscontrol/ossaccesscontrol/service_account_test.go` that a pre-existing grant stored only as the `serviceaccounts:edit` / `serviceaccounts:admin` action-set token resolves to the new actions (read for Edit, both for Admin). If it does not hold, add a code migration modelled on `service_account_action_set_migration.go` under `pkg/services/sqlstore/migrations/accesscontrol/` (research R11)

### Policy rules and outbound guard

- [X] T018 [P] Implement the outbound guard in `pkg/services/serviceaccounts/workloadidentity/issuer/guard.go`: a dedicated `http.Client` (`https` only, TLS verification on, no environment proxy, redirects not followed, 5 s per request, 1 MiB body cap), a `net.Dialer.Control` check on the address actually connected to against the blocked ranges in research R6 after unmapping IPv4-mapped/NAT64 forms, the `allowed_private_issuers` allow-list (host, host:port, IP, CIDR), and a `CheckDestination` function for save-time checks that resolves but does not connect
- [X] T019 [P] Test the guard in `pkg/services/serviceaccounts/workloadidentity/issuer/guard_test.go`: loopback, RFC 1918, link-local/metadata, CGNAT, IPv4-mapped and NAT64 destinations refused with nothing connected; allow-list by host, host:port, IP and CIDR; a name that resolves to a blocked address (rebinding) refused at connect; a redirect reported as an HTTP-status failure and not followed; oversized body cut off
- [X] T020 [P] Implement conditions in `pkg/services/serviceaccounts/workloadidentity/policy/conditions.go`: `equals`, `in`, and a linear-time `glob` where `*` matches any run of characters including `/` and the empty string (no regular expression built from input); a claim that is absent or not a JSON string fails; each result carries expected and actual for later description and check output
- [X] T021 [P] Implement the shared-public-issuer pinning rule in `pkg/services/serviceaccounts/workloadidentity/policy/pinning.go` from the table in research R7 (GitHub Actions, GitLab.com and `shared_public_issuers`, matched by issuer string whatever the `Trust policy.issuer_kind`), exported so the same function runs on save and at exchange
- [X] T022 Implement policy validation in `pkg/services/serviceaccounts/workloadidentity/policy/validate.go`, applying the validation table in data-model.md §1 to `Trust policy.name`, `Trust policy.issuer` (including `CheckDestination` from T018 unless a key set is pasted), `Trust policy.audience` (default: instance root URL), `Trust policy.conditions`, `Trust policy.role_mapping` (compile with the JMESPath library behind `util.SearchJSONForStringAttr`), `Trust policy.max_lifetime_seconds` (upper bound: the configured instance maximum), `Trust policy.jwks` and `Trust policy.issuer_kind`, plus the pinning rule from T021. Each refusal returns a `400`-class error whose message names the rule broken (contracts/management-api.md "Refusals") (depends on T018, T020, T021)
- [X] T023 [P] Table-driven tests in `pkg/services/serviceaccounts/workloadidentity/policy/conditions_test.go`, `pinning_test.go` and `validate_test.go`: every operator, absent and non-text claims, glob edge cases and a pathological-pattern timing bound, every pinning row including wildcard owners and ID claims with `glob`, every refusal in the validation table, private-key and symmetric material in a key set
- [X] T024 [P] Implement the claim sanitiser in `pkg/services/serviceaccounts/workloadidentity/exchange/sanitize.go` (truncate, strip control characters and newlines, replace invalid UTF-8, quote-and-escape form for descriptions, the size cap on `Exchange history entry.claims` from data-model.md §2) with tests in `sanitize_test.go` (FR-061)

### Test support and wiring

- [X] T025 [P] Create `pkg/services/serviceaccounts/workloadidentity/witest/issuer.go`: an in-process OIDC issuer on an `httptest` TLS server (discovery document, JWKS, token minting with arbitrary claims and algorithms, key rotation, switchable faults: wrong `issuer` in metadata, redirect, slow response, oversized body, HTTP status), plus fakes for `Service`, `TokenVerifier` and the store in `pkg/services/serviceaccounts/workloadidentity/witest/fakes.go`
- [X] T026 Create `pkg/services/serviceaccounts/workloadidentity/wiimpl/service.go` with `ProvideService` (settings, feature toggles, db, signing keys, service accounts, access control, route register, Prometheus registerer, `AuditRecorder`) and a single `IsEnabled()` = toggle **and** `[workload_identity] enabled`; when off it registers nothing and its `Run` returns at once. Add the providers and the no-op `AuditRecorder` binding to `pkg/server/wire_core.go`, register the background service in `pkg/registry/backgroundsvcs/background_services.go`, and run `make gen-go`
- [X] T027 [P] Add `WorkloadIdentityEnabled` (`workloadIdentityEnabled`) to `pkg/api/dtos/frontend_settings.go` and set it in `pkg/api/frontendsettings/frontendsettings.go` from the toggle and instance setting; nothing else from `[workload_identity]` is sent to the browser

**Checkpoint**: Foundation ready. Migrations run on SQLite, MySQL and PostgreSQL; `go test ./pkg/services/serviceaccounts/workloadidentity/...` passes; the feature is still off.

---

## Phase 3: User Story 1 - A pipeline calls Grafana with no stored Grafana secret (Priority: P1) 🎯 MVP

**Goal**: A workload exchanges a platform identity token at `POST /api/workload-identity/token` for a `glwi_` workload token and uses it on any route that accepts service-account tokens, as that service account, in its org only.

**Independent Test**: With a service account and one trust policy created through the store, present a matching token from the test issuer (its loopback address allow-listed) to the exchange endpoint and use the returned token on an API route the service account may call. Present a non-matching, a badly signed, an expired and a no-expiry token and confirm no token is issued. Turn the instance or org setting off and confirm both exchange and use are refused.

### Implementation for User Story 1 — verifying the presented token

- [X] T028 [P] [US1] Implement discovery and key retrieval in `pkg/services/serviceaccounts/workloadidentity/issuer/client.go` on the guarded client from T018: `GET <issuer>/.well-known/openid-configuration`, metadata `issuer` equal to the policy's byte for byte, `jwks_uri` `https` and through the same guard, 10 s overall, at most 100 keys, and a closed set of failure categories (the `failure` values in contracts/management-api.md) with no response content in any error
- [X] T029 [US1] Implement the issuer key cache in `pkg/services/serviceaccounts/workloadidentity/issuer/cache.go` with the fields of data-model.md §7 (`Issuer key cache.metadataIssuer`, `Issuer key cache.jwksURI`, `Issuer key cache.keys`, `Issuer key cache.fetchedAt`, `Issuer key cache.lastAttemptAt`, `Issuer key cache.lastError`): TTL from `issuer_cache_ttl`, refresh on unknown `kid` and after failure limited as those fields define, concurrent fetches single-flighted, cached keys used until the TTL ends when the issuer is unreachable. A lookup takes an "is this issuer named by an enabled policy" predicate and makes no outbound request when it is false (FR-020). Never populated from pasted key sets (depends on T028)
- [X] T030 [P] [US1] Test client and cache in `pkg/services/serviceaccounts/workloadidentity/issuer/client_test.go` and `cache_test.go` against the test issuer from T025, under `testing/synctest`: each failure category, issuer mismatch, TTL expiry, one refresh per 30 s under a flood of unknown key IDs, failure memo, key rotation picked up, no request for an issuer without an enabled policy
- [X] T031 [US1] Implement presented-token verification in `pkg/services/serviceaccounts/workloadidentity/exchange/verify.go`: `jwt.ParseSigned` with the asymmetric allow-list in research R6; read only `iss` from the unverified payload and `kid`/`alg` from the header; verify with the issuer cache; require `exp`; check `exp`/`nbf`/`iat` with 60 s leeway; return claims re-read from the verified payload and passed through the sanitiser from T024; return a typed level-1 category on failure (FR-022, FR-024)
- [X] T032 [P] [US1] Test verification in `pkg/services/serviceaccounts/workloadidentity/exchange/verify_test.go`: `alg=none`, HS256, wrong key, unknown `kid`, expired, not yet valid, missing `exp`, leeway boundaries (`synctest`), not a JWT, and that a claim present only in a tampered payload never reaches the result

### Implementation for User Story 1 — evaluating policies and issuing the token

- [X] T033 [P] [US1] Implement policy matching and selection in `pkg/services/serviceaccounts/workloadidentity/policy/evaluate.go`: exact issuer; audience matches when one `aud` entry (string or array) equals the policy's; every condition holds; named service account → only its enabled policies; unnamed → all enabled policies for the issuer, one matching service account is used and more than one is `ambiguous_service_account`; within the service account the most conditions wins, then most recently `Trust policy.updated`. Returns a structured result (per policy, per check) that descriptions, history and Check policy reuse (FR-007, FR-025–FR-027)
- [X] T034 [US1] In `pkg/services/serviceaccounts/workloadidentity/policy/evaluate.go`, add the candidate filter applied before matching: drop policies that fail the pinning rule (T021), belong to an external service account (`serviceaccounts.IsExternalServiceAccount`), belong to an org with the feature off, or hold a pasted key set (pasted-key policies stay excluded until T093) (depends on T033)
- [X] T035 [P] [US1] Implement `ResolveRole` in `pkg/services/serviceaccounts/workloadidentity/policy/role.go`: a policy with no role mapping yields the service account's current role (Viewer, Editor or Admin only); a policy that has a role mapping fails the exchange with `role_mapping_no_role` until T086 replaces this branch. It never falls back to the service account's role (FR-011, FR-012)
- [X] T036 [P] [US1] Test evaluation and role resolution in `pkg/services/serviceaccounts/workloadidentity/policy/evaluate_test.go` and `role_test.go`: multi-audience exact match and substring non-match, list-valued claim fails, selection and tie-break, ambiguity across service accounts in one org and across orgs, each candidate filter, mapped policy fails closed
- [X] T037 [P] [US1] Implement workload-token claims and the signer in `pkg/services/serviceaccounts/workloadidentity/token/claims.go` and `signer.go`: header and claims exactly as contracts/workload-token.md, signed through `signingkeys.Service.GetOrCreatePrivateKey(ctx, "wi", jose.ES256)`, `glwi_` prefix, random `jti`, `attr` holding only the six attribution claims after sanitising
- [X] T038 [US1] Implement the workload-token verifier in `pkg/services/serviceaccounts/workloadidentity/token/verifier.go` satisfying `TokenVerifier`: acceptance rules 2–4 of contracts/workload-token.md (prefix, `alg`, `typ`, `kid` with the `wi-` prefix refused before any signature work, signature, `iss`, `aud`, `nbf ≤ now < exp` with no leeway, all claims present, role one of three). Public keys held in memory by key ID; an unknown `wi-` key ID triggers at most one `GetJWKS` call per 10 s (depends on T037)
- [X] T039 [P] [US1] Test signer and verifier in `pkg/services/serviceaccounts/workloadidentity/token/token_test.go`: round trip; an ID token from `pkg/services/auth/idimpl` presented with a `glwi_` prefix is refused; a workload token (with and without prefix) is refused by the ID-token verifier; wrong `typ`, `aud`, `iss`, `kid` prefix, missing claim, role `None`/`GrafanaAdmin`; expiry under `synctest`; key-refresh rate limit (FR-035)
- [X] T040 [P] [US1] Implement the rate limiters in `pkg/services/serviceaccounts/workloadidentity/exchange/ratelimit.go` with `golang.org/x/time/rate` in LRU maps capped at 50,000 keys: verified exchanges per `(iss, sub)` at `exchange_rate_limit`, unverifiable requests at 60/min per client address, each returning the retry delay; tests in `ratelimit_test.go` under `synctest`, including that unverified traffic never draws from a verified bucket and that the maps stay bounded (FR-033)
- [X] T041 [P] [US1] Implement the failure-description builder in `pkg/services/serviceaccounts/workloadidentity/exchange/describe.go` as one function of (structured evaluation result, disclosure level): the five fixed level-1 sentences in contracts/token-exchange.md, with one identical body for unknown issuer, no enabled policy, bad signature, unknown key, unsupported algorithm and not-a-JWT; and for verified tokens only the bare first lines (`No trust policy matched this identity token.`, the several-service-accounts line, the named-service-account line). Nothing about any policy, service account or org; tests in `describe_test.go` (FR-032 rules 1 and 5)
- [X] T042 [US1] Implement the exchange flow in `pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go` following "Processing order" steps 3–12 of contracts/token-exchange.md: limiters, verification (T031), policies and service account read from the database (not the snapshot) so withdrawal is immediate, candidate filter and evaluation (T033, T034), service account exists and is enabled, role (T035), lifetime = min(policy maximum, requested, current instance maximum), sign (T037), write the success row to the history store with claims and the issued token's ID, role and expiry only, and log every attempt under logger `workloadidentity` with the fields in contracts/configuration.md "Logs". A random reference identifier is generated per attempt. No presented or issued token is ever logged or stored (FR-028, FR-029, FR-045) (depends on T029, T031, T033–T035, T037, T040, T041)
- [X] T043 [US1] Implement the HTTP handler in `pkg/services/serviceaccounts/workloadidentity/api/exchange.go` and register `POST /api/workload-identity/token` without sign-in middleware in `pkg/services/serviceaccounts/workloadidentity/api/api.go`, only when `IsEnabled()`: form body only, 64 KiB limit, any exchange parameter in the query string or given twice is `invalid_request`, `requested_lifetime` must be a positive integer, the error table and `429` + `Retry-After` of contracts/token-exchange.md, `Cache-Control: no-store` and `Pragma: no-cache` on every response, success body per FR-030; add swagger annotations (depends on T042)
- [X] T044 [P] [US1] Test the flow and handler in `pkg/services/serviceaccounts/workloadidentity/exchange/exchange_test.go` and `pkg/services/serviceaccounts/workloadidentity/api/exchange_test.go`: US1 acceptance scenarios 1, 3, 4 and 5; requested lifetime longer than the policy, zero and negative; repeat exchange of one token; disabled, missing and external service account; org off returns `invalid_grant`; a token for an issuer with no enabled policy causes no outbound request; forged-token flood leaves the verified budget and the history untouched; the presented and issued tokens appear in no log line or history row; every malformed-request case

### Implementation for User Story 1 — accepting the workload token

- [X] T045 [P] [US1] Implement the trust snapshot in `pkg/services/serviceaccounts/workloadidentity/state/snapshot.go` with the fields of data-model.md §6 (`Trust snapshot.loadedAt`, `Trust snapshot.policies`, `Trust snapshot.enabledIssuers`, `Trust snapshot.revoked`, `Trust snapshot.orgs`), swapped through an atomic pointer, and a `Check(tokenInfo, now)` that applies acceptance rule 6 of contracts/workload-token.md and returns a typed refusal (stale, unknown policy, disabled, issued before watermark, org off, revoked)
- [X] T046 [US1] Implement the refresher in `pkg/services/serviceaccounts/workloadidentity/state/refresher.go`: load policies, org settings and unexpired revocations every 15 s, expose `RefreshNow()` for local mutations, and feed `enabledIssuers` to the issuer cache predicate (T029). Start it from `Run` in `pkg/services/serviceaccounts/workloadidentity/wiimpl/service.go` when enabled (depends on T045, T009–T011, T026)
- [X] T047 [P] [US1] Test snapshot and refresher in `pkg/services/serviceaccounts/workloadidentity/state/state_test.go` under `synctest`: each refusal, `iat` equal to the watermark refused and one second later accepted, all tokens refused once the snapshot is older than the bound on `Trust snapshot.loadedAt` and accepted again after a successful refresh, refresh failure keeps the previous snapshot
- [X] T048 [P] [US1] Add `WorkloadIdentityAuthModule = "workload-identity"` to `pkg/services/login/authinfo.go`
- [X] T049 [P] [US1] Add a `WorkloadToken` field (token ID, policy UID, token role, attribution) and a role-ceiling accessor to `pkg/services/authn/identity.go`; if the in-process `/apis` authorizer needs it on the requester interface, add the accessor to `pkg/apimachinery/identity/requester.go` with a zero-value default in `pkg/apimachinery/identity/static.go`
- [X] T050 [US1] Implement the authn client in `pkg/services/authn/clients/workload_identity.go` (priority 25; `Test` = bearer token has the `glwi_` prefix): verify through `TokenVerifier`, apply the org rule of research R3 to `r.OrgID` (covers namespace, `orgId`/`targetOrgId` and `X-Grafana-Org-Id`), check the snapshot (T045), and return a `TypeServiceAccount` identity with `AuthenticatedBy` from T048, `ClientParams{FetchSyncedUser: true, SyncPermissions: true}` and `WorkloadToken` set. No database read; `401` with a generic public message per category (depends on T038, T045, T048, T049)
- [X] T051 [P] [US1] Add a `glwi_` carve-out to `APIKey.Test` in `pkg/services/authn/clients/api_key.go`, applied whether the feature is on or off, with a case in `pkg/services/authn/clients/api_key_test.go` (FR-041, FR-057)
- [X] T052 [P] [US1] Implement `ApplyWorkloadTokenRoleHook` in new `pkg/services/authn/authnimpl/sync/workload_token_role.go`: for identities with `WorkloadToken` set, refuse if the synced service account's UID differs from the token's `sub` or its org differs, set the org role to min(token role, service account's current role), force `IsGrafanaAdmin = false`, and record the result as the role ceiling; tests in `workload_token_role_test.go` (named `TestApplyWorkloadTokenRole*`) (acceptance rules 7–8, FR-039)
- [X] T053 [US1] Register the client and the hook (priority 105, after `FetchSyncedUserHook`, before `SyncPermissionsHook`) in `pkg/services/authn/authnimpl/registration.go` only when workload identity is enabled; extend `registration_test.go`; run `make gen-go` if the provider signature changes (depends on T050, T052)
- [X] T054 [US1] Honour the role ceiling in the in-process `/apis` authorizer: in `pkg/services/authz/rbac/service.go` use min(database basic role, ceiling) and never server-admin when the caller carries a ceiling, and include the ceiling in the basic-role, permission and denial cache keys in `pkg/services/authz/rbac/cache.go` so a capped result is never served to, or taken from, an uncapped caller (research R4 decision 2) (depends on T049)
- [X] T055 [US1] Deny where the ceiling cannot be applied: when the effective role is below the service account's current role and authorization is delegated to the remote authorization client or Zanzana (`pkg/services/authz/rbac.go`, `pkg/services/authz/zanzana.go`), refuse the request; a token that is not down-scoped is unaffected (research R4 decision 3, acceptance rule 9) (depends on T054)
- [X] T056 [US1] Audit every per-user cache reachable by a capped identity (callers of `GetCacheKey()` in `pkg/services/accesscontrol/cacheutils.go`, `pkg/services/accesscontrol/acimpl/service.go`, `pkg/services/accesscontrol/acimpl/legacy_user_permissions.go`, `pkg/services/authz/rbac/legacypermissions/`, and the search-permission cache): include the ceiling in the key or bypass the cache for capped identities, changing only those that can hold a full-role result (plan.md Risks) (depends on T049)
- [X] T057 [P] [US1] Test the client in `pkg/services/authn/clients/workload_identity_test.go` (named `TestWorkloadIdentity*`): each acceptance rule; another org via header, query and namespace refused and the matching org accepted; zero store calls on the request path (assert with a store fake that fails on any call, SC-010); feature off → no client claims a `glwi_` token and the request is `401`
- [X] T058 [P] [US1] Test the ceiling in `pkg/services/authz/rbac/workload_ceiling_test.go`: a token carrying Viewer whose service account is now Admin is refused a write in-process; cache entries of capped and uncapped callers do not mix; a down-scoped token is denied on the remote and Zanzana paths and a full-role token is not
- [X] T059 [US1] End-to-end test in `pkg/tests/api/workloadidentity/exchange_test.go` using the test server helpers and the test issuer: exchange → call a legacy route and an `/apis` route as the service account → the token is absent from `GET /api/serviceaccounts/{id}/tokens` → another org's selector is `401` (US1 scenarios 1–2, SC-006)

**Checkpoint**: A workload can exchange and call the API. Policies with a role mapping or a pasted key set are refused at exchange. Do not enable the feature anywhere before Phase 5 (US7) is also complete.

---

## Phase 4: User Story 2 - A service account manager manages trust policies without an org admin (Priority: P1)

**Goal**: Anyone holding Admin on a service account can list, create, edit, enable, disable and delete its trust policies through the API and the service account page, and nobody else's.

**Independent Test**: As an Editor with Admin on one service account only, create, edit, disable, enable and delete a policy there; the same calls on another service account, or with another service account's policy UID under this one's path, are refused; a user with Edit only can list but not change.

### Implementation for User Story 2 (backend)

- [X] T060 [P] [US2] Implement the preset catalogue in `pkg/services/serviceaccounts/workloadidentity/policy/presets.go` (the five presets of FR-003 with the fields in contracts/management-api.md "Presets"; `sharedPublicIssuer` computed from the pinning rule's issuer set, without listing operator-added issuers) and `GET /api/workload-identity/presets` (signed in) in `pkg/services/serviceaccounts/workloadidentity/api/presets.go`
- [X] T061 [P] [US2] Implement save-time warnings in `pkg/services/serviceaccounts/workloadidentity/policy/warnings.go`: `no_conditions` for a condition-less policy on a non-shared issuer, returned as data and never blocking (FR-009)
- [X] T062 [US2] Implement policy management in `pkg/services/serviceaccounts/workloadidentity/wiimpl/policies.go`: list, create, update, delete. Each resolves the service account in the caller's org, refuses external service accounts (FR-016), validates with T022, stores with T009, calls `RefreshNow()` (T046), logs the change under `workloadidentity` with the acting user's ID and UID, and returns the policy with its warnings (depends on T061)
- [X] T063 [US2] Implement the handlers in `pkg/services/serviceaccounts/workloadidentity/api/policies.go` and register `GET`/`POST /api/serviceaccounts/{id}/trust-policies` and `PUT`/`DELETE …/{uid}` in `pkg/services/serviceaccounts/workloadidentity/api/api.go` under the existing `/api/serviceaccounts` group conventions (`accesscontrol.Middleware` with the new actions on `serviceaccounts.ScopeID`, the UID-resolver pattern from `pkg/services/serviceaccounts/api/api.go`), only when `IsEnabled()`. Request, response and status codes per contracts/management-api.md, including `jwks` returned as `null` with `hasPastedKeys` and `409` for a duplicate name; add swagger annotations and run `make swagger-gen` (depends on T062)
- [X] T064 [P] [US2] Handler tests in `pkg/services/serviceaccounts/workloadidentity/api/policies_test.go` (test names contain `TrustPolic`): US2 acceptance scenarios 1–6; Edit-only user can list but gets `403` on create/update/delete; another service account's policy UID under own path is `404`; another org's service account is `404`; every refusal row of the contract; presets response; routes are `404` when the feature is off

### Implementation for User Story 2 (frontend PR)

- [X] T065 [P] [US2] (frontend PR) Add `ServiceAccountsTrustPoliciesRead` and `ServiceAccountsTrustPoliciesWrite` to `public/app/types/accessControl.ts`, and `workloadIdentityEnabled` to `packages/grafana-data/src/types/config.ts` and `packages/grafana-runtime/src/config.ts`
- [X] T066 [P] [US2] (frontend PR) Create the RTK Query slice `public/app/features/serviceaccounts/api/workloadIdentityApi.ts` with types for the trust policy, warnings and presets objects of contracts/management-api.md and endpoints for presets and policy list/create/update/delete with cache tags; register its reducer and middleware in the store configuration under `public/app/store/`
- [X] T067 [P] [US2] (frontend PR) Build `public/app/features/serviceaccounts/components/TrustPoliciesTable.tsx`: name, issuer kind, issuer, condition count, enabled switch, edit and delete; write controls hidden or disabled without the write action; the limit from the list response shown when reached
- [X] T068 [US2] (frontend PR) Build `public/app/features/serviceaccounts/components/TrustPolicyForm.tsx`: preset picker that fills issuer and audience and offers the suggested claims, conditions editor (`equals`/`glob`/`in`), maximum-lifetime field, a live preview of the conditions as text, server validation messages inline, and a confirmation step when the save would return `no_conditions`. All values rendered as text only (depends on T066)
- [X] T069 [US2] (frontend PR) Add the trust-policies section below Tokens in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`, rendered only when `config.workloadIdentityEnabled` and the user holds the read action (depends on T065, T067, T068)
- [X] T070 [P] [US2] (frontend PR) Tests following the `frontend-testing-strategy` skill in `public/app/features/serviceaccounts/components/TrustPoliciesTable.test.tsx`, `TrustPolicyForm.test.tsx` and `public/app/features/serviceaccounts/ServiceAccountPage.test.tsx`: preset pre-fill and suggested conditions, save and list, limit and pinning refusals shown, read-only user sees no write controls, section absent when the feature is off; then run `make i18n-extract`

**Checkpoint**: Quickstart Scenario 4 passes; with US1, Scenario 1 passes end to end.

---

## Phase 5: User Story 7 - Access is cut off when trust is withdrawn (Priority: P1)

**Goal**: Disabling or deleting a policy or service account, lowering the service account's role, or turning the org off stops new exchanges at once and stops issued tokens within 60 seconds, and a token issued before a disable stays refused after re-enable.

**Independent Test**: Issue a token; in turn disable the policy, re-enable it, disable and re-enable the service account, lower its role, turn the org off, delete the policy; after each, a new exchange fails immediately and the old token is refused within the bound (quickstart Scenario 3).

### Implementation for User Story 7

- [X] T071 [US7] In `UpdateServiceAccount` and `EnableServiceAccount` in `pkg/services/serviceaccounts/database/store.go`, raise `tokens_valid_after` on every policy of the service account in the same transaction as `is_disabled = true` (SQL only; rule for `Trust policy.tokens_valid_after` in data-model.md §1 and §8), with cases in `pkg/services/serviceaccounts/database/store_test.go` including that enabling does not lower it
- [X] T072 [P] [US7] In `pkg/services/serviceaccounts/workloadidentity/state/refresher.go`, on each refresh also load disabled service accounts that own policies and stamp the watermark on any policy that lacks one newer than the disable (defence for other writers of the `user` table, research R5)
- [X] T073 [P] [US7] In `pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go`, issue tokens with `iat` = max(now, policy watermark + 1 s, org watermark + 1 s) so a token issued after re-enable is always accepted (research R5)
- [X] T074 [US7] In `pkg/services/authn/clients/workload_identity.go`, on an unknown policy UID trigger one synchronous snapshot refresh (single-flighted, at most one per 5 s, through a method added to `pkg/services/serviceaccounts/workloadidentity/state/refresher.go`) and re-check; a still-unknown policy is refused (depends on T072)
- [X] T075 [US7] Implement the org switch in `pkg/services/serviceaccounts/workloadidentity/api/org_setting.go` and register `GET`/`PUT /api/org/workload-identity` in `pkg/services/serviceaccounts/workloadidentity/api/api.go`, requiring the read / write action on scope `serviceaccounts:*`; the `PUT` uses T011, calls `RefreshNow()`, and logs the acting user; swagger annotations and `make swagger-gen` (FR-055)
- [X] T076 [P] [US7] Tests under `synctest` in `pkg/services/serviceaccounts/workloadidentity/state/withdrawal_test.go` and `pkg/services/serviceaccounts/workloadidentity/api/org_setting_test.go`: US7 acceptance scenarios 1, 2, 4 and 5 against store, refresher and client together; a policy edit that narrows conditions invalidates earlier tokens and a rename does not; a token for a policy created on "another instance" is accepted after the synchronous refresh; a manager of one service account gets `403` on the org `PUT`
- [X] T077 [US7] Extend `pkg/tests/api/workloadidentity/` with `withdrawal_test.go`: the table in quickstart Scenario 3 end to end, plus US7 scenario 3 (service account role lowered to Viewer → a token carrying Admin is refused a write on a legacy and an `/apis` route) (depends on T059)
- [X] T078 [P] [US7] (frontend PR) Add org-setting endpoints to `public/app/features/serviceaccounts/api/workloadIdentityApi.ts` and an on/off switch to `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx` for holders of the org-wide write action, with a confirmation that turning it off invalidates issued tokens; test in `public/app/features/serviceaccounts/ServiceAccountsListPage.test.tsx`

**Checkpoint**: All P1 stories are done. This is the earliest point at which the feature may be enabled anywhere (plan.md "Delivery phases").

---

## Phase 6: User Story 3 - A pipeline author fixes a failed exchange from the pipeline log (Priority: P2)

**Goal**: A failed exchange tells the pipeline author what their token presented and, when they name the service account and the token proves it belongs there, which check failed and what was expected, without turning the endpoint into a directory of the instance.

**Independent Test**: Exchange a validly signed token that fails one condition, once with `service_account` and once without, and compare both descriptions with the three levels in contracts/token-exchange.md; then read the failure from the history store.

### Implementation for User Story 3

- [X] T079 [US3] Extend `pkg/services/serviceaccounts/workloadidentity/exchange/describe.go` with full level 2: the token's own `iss`, `aud`, `sub` and attribution claims, the hint to send `service_account`, and the reference identifier, in the layout of contracts/token-exchange.md; token-derived values quoted, escaped and truncated to 128 characters with T024
- [X] T080 [US3] Add level 3 and its gate to `pkg/services/serviceaccounts/workloadidentity/exchange/describe.go`: the gate is that the named service account exists, is enabled, and the token's issuer and audience equal those of one of its enabled policies; otherwise level 2 with the named-service-account first line, worded identically whether the service account is missing, disabled, org-off or has no such policy. Inside level 3: policy name, service account name, org ID and name and every failed condition for policies whose audience matched; name and expected/actual audience only for same-issuer policies whose audience did not; `got nothing` and `got a non-text value` forms (FR-032 rules 3–4, research R8) (depends on T079)
- [X] T081 [US3] Wire the levels into `pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go`: choose the level from what the caller proved, return the reference identifier in every verified failure, and keep `server_error` descriptions to the reference identifier only (depends on T080)
- [X] T082 [P] [US3] Implement failure history in `pkg/services/serviceaccounts/workloadidentity/exchange/history.go` and call it from step 12 of the flow: rows only for verified tokens, only for a service account that was named or whose policy audience the token matched, throttled to one per `(service account, issuer, subject)` per 10 s through a bounded map, each carrying the full per-check result in `Exchange history entry.checks` (data-model.md §2) whatever the response disclosed; rate-limited attempts are logged and write no row (FR-046, research R10)
- [X] T083 [P] [US3] Disclosure tests in `pkg/services/serviceaccounts/workloadidentity/exchange/describe_test.go` and `history_test.go`: US3 acceptance scenarios 1–4 with exact expected text; a table over (verified?, named?, gate passed?, audience matched?) asserting that no policy name, service account name, org ID or name, or expected value appears below its level; byte-identical bodies for the indistinguishable level-1 cases and for the four not-passed-gate cases; throttle under `synctest`; a stranger's verified token writes no row to a service account it did not name and whose audience it did not match (SC-007)

**Checkpoint**: Quickstart Scenario 1 steps 4–5 pass.

---

## Phase 7: User Story 4 - One service account serves read-only and deploy jobs (Priority: P2)

**Goal**: A policy's role mapping lowers the role of the issued token per workload, never above the service account's own role, and the lower role holds on every authorization path.

**Independent Test**: On an Admin service account with mapping `ref == 'refs/heads/main' && 'Admin' || 'Viewer'`, exchange a `main` token and another-ref token; the responses carry Admin and Viewer, and the Viewer token is refused a write on a legacy route and on an `/apis` route (quickstart Scenario 2).

**⚠️ Release gate**: this story does not ship until T089 passes (plan.md).

### Implementation for User Story 4

- [X] T084 [P] [US4] Add role-mapping warnings to `pkg/services/serviceaccounts/workloadidentity/policy/warnings.go`: `role_mapping_exceeds_service_account_role` when the expression names a role above the service account's current role, and `direct_permissions_apply` whenever a mapping is set, with the messages in contracts/management-api.md (FR-013); pass the service account's role from `pkg/services/serviceaccounts/workloadidentity/wiimpl/policies.go`
- [X] T085 [P] [US4] Tests for the warnings in `pkg/services/serviceaccounts/workloadidentity/policy/warnings_test.go`
- [X] T086 [US4] Replace the fail-closed branch from T035 in `pkg/services/serviceaccounts/workloadidentity/policy/role.go`: evaluate `Trust policy.role_mapping` (data-model.md §1) over the verified claims with `util.SearchJSONForStringAttr`; the result must be exactly `Viewer`, `Editor` or `Admin`, and anything else, including `None`, `GrafanaAdmin`, empty or an evaluation error, fails the exchange with `role_mapping_no_role`; the issued role is min(result, service account's role) (FR-010–FR-012)
- [X] T087 [US4] Report the mapping outcome: `role mapping produced no role` in level-3 descriptions in `pkg/services/serviceaccounts/workloadidentity/exchange/describe.go` (only for policies whose audience matched) and in the failure row's checks (depends on T086; if US3 is not yet done, only the reason code and history row apply)
- [X] T088 [P] [US4] Tests in `pkg/services/serviceaccounts/workloadidentity/policy/role_test.go` and `pkg/services/serviceaccounts/workloadidentity/exchange/exchange_test.go`: US4 acceptance scenarios 1–5; mapping returning `GrafanaAdmin`, a number, a list, an empty string and an evaluation error; mapping returning Admin on a Viewer service account yields Viewer; response `role` equals the token's `role` claim
- [X] T089 [US4] Cross-authorizer matrix in `pkg/tests/api/workloadidentity/role_ceiling_test.go`: a Viewer-mapped token on an Admin service account fails a write, and an Admin-mapped token succeeds, on (a) a legacy `/api` route, (b) an `/apis` route with the in-process authorizer, (c) the remote authorizer mode and (d) Zanzana where enabled (denied, not evaluated at full role); a second request with the full-role token after a capped one, and the reverse, proves no cache carries a result across; the mapped token is never server admin (SC-006) (depends on T054–T056, T086)
- [X] T090 [P] [US4] (frontend PR) Add the role-mapping field to `public/app/features/serviceaccounts/components/TrustPolicyForm.tsx` and show the save response's warnings inline, including the standing note that directly assigned permissions apply to every token; test in `TrustPolicyForm.test.tsx`

**Checkpoint**: Quickstart Scenario 2 passes and the release gate T089 is green.

---

## Phase 8: User Story 5 - A private Kubernetes cluster or self-managed GitLab is trusted (Priority: P2)

**Goal**: An operator-allowed private issuer can be checked and trusted, an unreachable cluster can be trusted through a pasted key set used for that policy alone, and nothing private is contacted unless allowed.

**Independent Test**: With the test issuer's loopback `host:port` in `allowed_private_issuers`, create a Kubernetes policy, run Check issuer and exchange a token; remove the entry and confirm save, check and exchange are refused with nothing contacted; exchange a token signed by a pasted key set (quickstart Scenario 5).

### Implementation for User Story 5

- [X] T091 [P] [US5] Implement Check issuer in `pkg/services/serviceaccounts/workloadidentity/issuer/check.go`: the same retrieval as an exchange through T028 (bypassing the enabled-policy predicate, since a permitted user asked), returning either issuer, key location and each key's `kid`/`kty`/`alg`/`use`, or one failure category plus the HTTP status code where applicable; never a body, header, resolved address, certificate detail or network error string (FR-049)
- [X] T092 [US5] Add a per-user limiter (30/min, shared by Check issuer and Check policy) to `pkg/services/serviceaccounts/workloadidentity/exchange/ratelimit.go`, and the handler `POST /api/serviceaccounts/{id}/trust-policies/check-issuer` (write action; always `200` when the check ran; `429` + `Retry-After`) in `pkg/services/serviceaccounts/workloadidentity/api/check_issuer.go`, registered in `api.go` before the `{uid}` routes so `check-issuer` is not read as a policy UID; swagger annotations and `make swagger-gen` (FR-051) (depends on T091)
- [X] T093 [US5] Verify with pasted key sets in `pkg/services/serviceaccounts/workloadidentity/exchange/verify.go`: candidate key sets also include `Trust policy.jwks` (data-model.md §1) of enabled policies with the token's issuer; the result records which policy's key set verified the token. Remove the pasted-key exclusion from T034 in `pkg/services/serviceaccounts/workloadidentity/policy/evaluate.go` and replace it with: a token verified only by a pasted key set is a candidate for that policy alone, and a pasted-key policy is never matched by a token verified from the issuer cache. Pasted keys never enter the issuer cache and such policies never add to `Trust snapshot.enabledIssuers` (FR-015)
- [X] T094 [P] [US5] Tests in `pkg/services/serviceaccounts/workloadidentity/issuer/check_test.go`, `pkg/services/serviceaccounts/workloadidentity/api/check_issuer_test.go` and `pkg/services/serviceaccounts/workloadidentity/exchange/verify_test.go`: US5 acceptance scenarios 1–6; every failure category with no response content in the result (seed the test issuer's body with a marker string and assert it never appears); metadata, loopback and private destinations refused with no connection; `jwks_uri` on a private address refused; a redirect to a private address refused; a token signed by policy A's pasted keys does not match policy B with the same issuer; a condition-less self-managed GitLab policy issues a token; key rotation succeeds without admin action (SC-009, SC-011)
- [X] T095 [P] [US5] (frontend PR) Add a check-issuer mutation to `public/app/features/serviceaccounts/api/workloadIdentityApi.ts`, build `public/app/features/serviceaccounts/components/CheckIssuerResult.tsx` (identity, key location, key list, or the failure category as a readable message), and add the **Check issuer** button and the Kubernetes pasted-key-set field to `TrustPolicyForm.tsx`; tests in `CheckIssuerResult.test.tsx`

**Checkpoint**: Quickstart Scenario 5 passes.

---

## Phase 9: User Story 6 - A manager reviews exchanges and tests a policy (Priority: P3)

**Goal**: The service account page shows recent exchanges; a manager can revoke an issued token and dry-run a policy against a pasted token or a past attempt without issuing anything.

**Independent Test**: After one successful and one failed exchange, list the history and confirm both entries and that neither token can be recovered; run Check policy from an entry and from a pasted token and confirm no new entry; revoke the success entry and confirm the token stops working (quickstart Scenario 6).

### Implementation for User Story 6 (backend)

- [X] T096 [P] [US6] Implement `GET /api/serviceaccounts/{id}/exchanges` (read action; `limit` default 100, maximum 500; `before`; never more than the configured history size in total) in `pkg/services/serviceaccounts/workloadidentity/api/exchanges.go`, with the entry shape of contracts/management-api.md including `token.revoked` and `token.revocable`
- [X] T097 [US6] Implement `POST /api/serviceaccounts/{id}/exchanges/{entry}/revoke` (write action; `204`; `400` for a failure entry or an expired token; idempotent) in `pkg/services/serviceaccounts/workloadidentity/api/exchanges.go`, using T010, calling `RefreshNow()`, and logging the acting user and token ID (FR-047) (depends on T096)
- [X] T098 [P] [US6] Implement Check policy in `pkg/services/serviceaccounts/workloadidentity/policy/check.go` and `pkg/services/serviceaccounts/workloadidentity/api/check_policy.go` (`POST …/trust-policies/{uid}/check`, write action, per-user limiter from T092): body is exactly one of `token` or `entry`; with `token`, verify first with this policy's keys (issuer cache or its pasted key set) and return only `signature.verified = false` and a category on failure; with `entry`, the entry must belong to this service account and its recorded claims are evaluated against the policy as it is now; result shape per the contract with `effectiveRole` after the cap; issues nothing, writes no history row, and never stores or logs the pasted token (FR-050)
- [X] T099 [US6] Register the three routes in `pkg/services/serviceaccounts/workloadidentity/api/api.go` with swagger annotations and run `make swagger-gen` (depends on T096–T098)
- [X] T100 [P] [US6] Add the pruning job to `pkg/services/serviceaccounts/workloadidentity/wiimpl/service.go`: every 10 minutes under `serverlock`, keep the newest `history_size` rows per service account and delete expired revocations (FR-043)
- [X] T101 [P] [US6] Tests in `pkg/services/serviceaccounts/workloadidentity/api/exchanges_test.go`, `check_policy_test.go` (test names contain `Exchange`) and `pkg/services/serviceaccounts/workloadidentity/wiimpl/prune_test.go`: US6 acceptance scenarios 1–5; an Edit-only user can list but gets `403` on check and revoke; an entry of another service account is `404`; the serialised history response and captured logs contain neither the presented nor the issued token (SC-008); Check policy adds no row; a revoked token is refused by the authn client after refresh; pruning interval under `synctest`

### Implementation for User Story 6 (frontend PR)

- [X] T102 [P] [US6] (frontend PR) Add history, revoke and check-policy endpoints to `public/app/features/serviceaccounts/api/workloadIdentityApi.ts`
- [X] T103 [US6] (frontend PR) Build `public/app/features/serviceaccounts/components/ExchangesTab.tsx` (time, policy, outcome, reason, expandable claims and per-check detail, issued token ID/role/expiry, **Revoke** for revocable entries with the write action) and add Overview / Exchanges tabs to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`; claims and all token-derived values rendered as text only, never as HTML or links (depends on T102)
- [X] T104 [US6] (frontend PR) Build `public/app/features/serviceaccounts/components/CheckPolicyModal.tsx`, opened from a policy row (pasted token) or a history entry, showing signature, issuer, audience, each condition with expected and actual, mapped and effective role, and `wouldIssue`; the pasted token is held in component state only (depends on T102)
- [X] T105 [P] [US6] (frontend PR) Tests in `public/app/features/serviceaccounts/components/ExchangesTab.test.tsx` and `CheckPolicyModal.test.tsx`, including that a claim value containing markup is shown as literal text; then run `make i18n-extract`

**Checkpoint**: Quickstart Scenario 6 passes.

---

## Phase 10: User Story 8 - An instance operator controls and observes the feature (Priority: P3)

**Goal**: The operator's settings govern the feature, exchanges are counted and logged, and an API request can be traced to the pipeline run that made it.

**Independent Test**: With defaults, the endpoint and management routes are `404` and `glwi_` tokens are `401`; a 13-hour policy lifetime is refused under a 12-hour maximum; after exchanges the four metrics exist with closed labels; a request made with a workload token shows its attribution in the request log (quickstart Scenario 7).

### Implementation for User Story 8

- [X] T106 [P] [US8] Define the four metrics in `pkg/services/serviceaccounts/workloadidentity/wiimpl/metrics.go` with the names, types and closed label sets of contracts/configuration.md, registered once through the injected `prometheus.Registerer` after reading `contribute/backend/instrumentation.md`; a helper maps any value to its closed set (`issuer_kind` is `unknown` for unverified requests) so no label value can come from a token
- [X] T107 [US8] Instrument `pkg/services/serviceaccounts/workloadidentity/exchange/exchange.go` (exchanges by issuer kind and outcome, duration, tokens issued by role) and `pkg/services/serviceaccounts/workloadidentity/issuer/cache.go` (fetch errors by issuer kind) through a small metrics interface declared in `workloadidentity.go` (depends on T106)
- [X] T108 [P] [US8] In `pkg/services/contexthandler/contexthandler.go`, next to the existing `saTokenId` fields, add `wiTokenId`, `wiPolicy` and each present attribution value (`wiRepository`, `wiRef`, `wiRunId`, `wiProjectPath`, `wiPipelineId`, `wiSub`) to the request logger when `Identity.WorkloadToken` is set (FR-061)
- [X] T109 [US8] Call the `AuditRecorder` for successful exchanges (`exchange/exchange.go`), policy create/update/enable/disable/delete (`wiimpl/policies.go`), org on/off (`api/org_setting.go`) and revocation (`api/exchanges.go`) under `pkg/services/serviceaccounts/workloadidentity/`, passing the acting user where there is one and never a token (FR-060) (after T107: both edit `exchange/exchange.go`)
- [X] T110 [P] [US8] Tests in `pkg/services/serviceaccounts/workloadidentity/wiimpl/metrics_test.go`, `pkg/services/contexthandler/contexthandler_test.go` and `pkg/tests/api/workloadidentity/gating_test.go`: label values stay in their closed sets when tokens carry hostile `iss`/`sub`; no duplicate registration; attribution fields present and sanitised in the request log; US8 acceptance scenarios 1–3 (default config → `404` on every route and `401` for a `glwi_` token; toggle on with setting off, and the reverse, behave the same); the audit recorder receives each event

**Checkpoint**: All user stories are independently functional. Quickstart Scenario 7 passes.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, the security regression set, generated code and end-to-end validation.

- [X] T111 [P] Document `[workload_identity]` in `docs/sources/setup-grafana/configure-grafana/_index.md` and add `docs/sources/administration/service-accounts/workload-identity.md` (trust policies, presets, exchange request and failure levels, role mapping and its cap, revocation bounds, private issuers and pasted key sets, permissions, metrics and logs), following `docs/AGENTS.md`
- [X] T112 [P] Add a command wrapper for manual runs at `pkg/services/serviceaccounts/workloadidentity/witest/cmd/wi-test-issuer/main.go` (serve over TLS on loopback, print the key set, sign a token from `--claims`), as quickstart.md assumes
- [X] T113 Walk the security regression set in research R15 and confirm each item has a named test from the phases above; add any that is missing to the test file of the package that owns the behaviour under `pkg/services/serviceaccounts/workloadidentity/` or `pkg/services/authn/clients/`
- [X] T114 [P] Add a benchmark in `pkg/services/authn/clients/workload_identity_bench_test.go` showing one ES256 verification and zero store calls per authenticated request (SC-010)
- [X] T115 Review every new log line, error and response under `pkg/services/serviceaccounts/workloadidentity/` for presented tokens, issued tokens, pasted key sets and issuer response content, and every comment against the `AGENTS.md` comment rules (why only, no links)
- [X] T116 Run `make gen-go && make gen-feature-toggles && make swagger-gen` and confirm `git diff --exit-code` is clean; run `make lint-go`; run the "Automated verification" block of quickstart.md, including `make test-go-integration-postgres` and the MySQL equivalent for the store tests
- [X] T117 (frontend PR) Run `make i18n-extract`, `pnpm typecheck`, `pnpm lint` and `pnpm exec jest --no-watch public/app/features/serviceaccounts`
- [X] T118 Run quickstart.md Scenarios 1–7 against `make run` with the wrapper from T112 and record any deviation as a fix task
- [X] T119 Prepare the backend and frontend change summaries for human review. Do not `git push` or open a pull request without explicit approval (`AGENTS.md` "Human Review Gates"); list research.md "Decisions for reviewers" D1–D12 and TD1–TD7 above in the summary for confirmation

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on Foundational; T062 calls `RefreshNow()` from T046 (US1). If US2 is built before US1, make that call through the `Service` interface and leave it a no-op until T046 lands
- **US7 (Phase 5)**: depends on US1 (snapshot, client, exchange); its end-to-end test uses the policy routes from US2
- **US3 (Phase 6)**: depends on US1
- **US4 (Phase 7)**: depends on US1 (T035, T054–T056); T084 extends T061/T062 from US2; T087 is fuller once US3 is done
- **US5 (Phase 8)**: depends on US1 (T028, T031, T034); the check route sits beside US2's routes
- **US6 (Phase 9)**: depends on US1 (history rows, snapshot) and on T092 (US5) for the shared per-user limiter; failure entries exist once US3 is done
- **US8 (Phase 10)**: depends on US1; T109 touches files from US2, US6 and US7 and covers whichever exist
- **Polish (Phase 11)**: depends on all stories being delivered

### User Story Dependency Graph

```text
Setup ─► Foundational ─┬─► US1 (P1, MVP) ─┬─► US7 (P1) ──► feature may be enabled
                       │                  ├─► US3 (P2)
                       │                  ├─► US4 (P2)  [release gate T089]
                       │                  ├─► US5 (P2) ──► US6 (P3)
                       │                  └─► US8 (P3)
                       └─► US2 (P1) ──────┴─► (routes used by US7, US4, US5, US6 tests and UI)
```

### Within Each User Story

- Package-level code before the flow that composes it; the flow before its HTTP handler; handlers before end-to-end tests
- Tests are written with the code they cover and must pass before the story's checkpoint
- Backend tasks before the same story's **(frontend PR)** tasks; all frontend tasks depend on T065 and T066

### Parallel Opportunities

- Setup: T002, T003, T004 together (T001 touches generated files)
- Foundational: T010, T011 alongside T009; T014 then T015/T016; T018–T021 and T024, T025, T027 together; T022 after T018/T020/T021
- US1: three tracks after Foundational — presented-token verification (T028–T032), policy and token (T033–T041), acceptance (T045–T058) — joined by T042/T043 and T059
- After US1: US7, US3, US4, US5 and US8 can be staffed in parallel; they share `exchange/exchange.go`, `exchange/describe.go` and `api/api.go`, so coordinate edits to those three files
- The frontend PR can start as soon as US2's backend contract (T063) is merged

---

## Parallel Example: User Story 1

```bash
# Track A - verifying presented tokens:
Task: "T028 discovery and key retrieval in pkg/services/serviceaccounts/workloadidentity/issuer/client.go"

# Track B - policy and token, all different files:
Task: "T033 policy matching and selection in pkg/services/serviceaccounts/workloadidentity/policy/evaluate.go"
Task: "T035 ResolveRole in pkg/services/serviceaccounts/workloadidentity/policy/role.go"
Task: "T037 claims and signer in pkg/services/serviceaccounts/workloadidentity/token/"
Task: "T040 rate limiters in pkg/services/serviceaccounts/workloadidentity/exchange/ratelimit.go"
Task: "T041 description builder in pkg/services/serviceaccounts/workloadidentity/exchange/describe.go"

# Track C - accepting workload tokens:
Task: "T045 trust snapshot in pkg/services/serviceaccounts/workloadidentity/state/snapshot.go"
Task: "T048 auth module constant in pkg/services/login/authinfo.go"
Task: "T049 WorkloadToken and role ceiling in pkg/services/authn/identity.go"
Task: "T051 glwi_ carve-out in pkg/services/authn/clients/api_key.go"
Task: "T052 ApplyWorkloadTokenRoleHook in pkg/services/authn/authnimpl/sync/workload_token_role.go"
```

## Parallel Example: User Story 2

```bash
Task: "T060 preset catalogue in pkg/services/serviceaccounts/workloadidentity/policy/presets.go"
Task: "T061 save-time warnings in pkg/services/serviceaccounts/workloadidentity/policy/warnings.go"
# frontend PR, once T063 is merged:
Task: "T065 access-control actions and config flag"
Task: "T066 RTK Query slice in public/app/features/serviceaccounts/api/workloadIdentityApi.ts"
Task: "T067 TrustPoliciesTable.tsx"
```

## Parallel Example: User Stories 3–8

```bash
# US3:  T082 (history.go) alongside T079 → T080 → T081 (describe.go, exchange.go)
# US4:  T084, T085, T090 alongside T086 → T087 → T089
# US5:  T091 → T092 alongside T093; T094 and T095 after
# US6:  T096, T098, T100 together; T102 then T103, T104
# US7:  T072, T073 alongside T071; T075 alongside; T076 and T078 after
# US8:  T106, T108 together; T107 after T106, then T109 (shares exchange.go with T107)
```

---

## Implementation Strategy

### MVP First (User Story 1)

1. Phase 1 Setup, then Phase 2 Foundational
2. Phase 3 US1
3. **Stop and validate**: the US1 independent test and T059
4. The MVP proves the exchange and acceptance path. It is **not** enough to enable the feature: plan.md requires acceptance and revocation to land together, so the first enablement (design-partner preview) needs US1 + US2 + US7

### Incremental Delivery

1. Setup + Foundational → schema, storage, permissions, policy rules (feature off)
2. US1 → exchange and acceptance, proven in tests
3. US2 → managers create policies; quickstart Scenario 1 works by hand
4. US7 → withdrawal of trust; **earliest enablement point**
5. US3 → actionable failures; US4 → role mapping (gate T089); US5 → private issuers, pasted keys, Check issuer
6. US6 → history, Check policy, revoke; US8 → metrics, audit, request-log attribution
7. Polish → docs, regression set, quickstart run, review summary

### Two pull-request streams

- **Backend**: every task not marked (frontend PR). Can be split along plan.md phases A–E; each split leaves the feature off by default.
- **Frontend**: T065–T070, T078, T090, T095, T102–T105, T117. Starts when T063 is merged and follows the backend story by story.

### Parallel Team Strategy

1. Everyone on Setup + Foundational
2. US1 in three tracks (see the parallel example); one developer starts US2 backend at the same time
3. After US1: one developer each on US7, US3, US4, US5; a frontend developer follows US2 → US7 → US4 → US5 → US6
4. US6 and US8 last, then Polish

---

## Notes

- [P] tasks touch different files and have no dependency on an incomplete task
- Constraints on stored and in-memory fields are cited from data-model.md, not copied; if a constraint changes, change data-model.md
- Comments explain why only, and carry no links (`AGENTS.md`)
- Regenerate after the tasks that say so: `make gen-feature-toggles` (T001), `make gen-go` (T026, T053), `make swagger-gen` (T043, T063, T075, T092, T099), `make i18n-extract` (T070, T105, T117)
- Commit after each task or logical group; never `git push` without human approval (T119)
- The plan's constitution check ran against `AGENTS.md` because `.specify/memory/constitution.md` is still an unfilled template (research.md D11); nothing in this task list depends on a ratified constitution

## Implementation Notes

Recorded by `/speckit-implement`. Decisions were made without a reviewer present and need confirmation together with research.md D1–D12 and TD1–TD7 (T119).

### Decisions taken during implementation

- **Role ceiling transport (T053–T056, T089)**: the in-process authorizer's client starts a new context for every request, so a context value does not reach the server. The ceiling is therefore sent as a suffix of the request subject (`identity.SubjectWithRoleCeiling`), which the RBAC server strips and applies in `Check`, `BatchCheck`, `List` and `GetUserPermissions`. A server that does not know the suffix rejects the subject, so the failure mode is refusal. Remote and Zanzana authorizers are still not sent a ceiling: a down-scoped token is denied there.
- **Ceiling on storage-layer checks**: `/apis` checks see an identity rebuilt from the ID token Grafana signs for the request. The ID token now carries `authenticatedBy` for workload tokens (`workload-identity`, or `workload-identity-downscoped` when the token's role is below the service account's), and the ceiling is read from that claim and the token's `role` claim. An unreadable role is treated as no role.
- **Matching uses the verified claims as received**; the sanitised copy is only stored, logged and shown.
- **`PUT` without `jwks` keeps the stored key set**; an empty string clears it, and it is cleared when the issuer kind changes away from `kubernetes`.
- **Check policy** reports a failed signature as `signature.failure`.
- **`workloadIdentityEnabled`** is a top-level frontend setting, set in `pkg/api/bootdata.go`. The separate frontend-service settings path does not set it.
- **Save-time destination check** blocks a policy only for `destination_not_permitted`; an unreachable issuer is a warning.
- **Service-account UID resolution, org switch and revocation** live in `wiimpl` behind the API package's own interface, without a dependency on `serviceaccounts.Service`.
- **Metrics** are registered only when the feature is enabled. `TokenIssued` ignores values that are not one of the three roles.
- **Middleware** keeps a `Pragma: no-cache` that a handler set; other `Pragma` values are still removed.
- **Routes when disabled**: nothing is registered, so the exchange route answers like any unknown `/api` route (`401` unauthenticated, `404` signed in).
- **Client address** for the unverified-request limiter comes from `web.RemoteAddr`.

### Verification performed

- `go build ./pkg/...`; unit tests of every touched package; `golangci-lint` on every touched package (0 issues).
- `make gen-go`, `make gen-feature-toggles`, `make swagger-gen` (plus the OpenAPI 3 conversion): generated files are current.
- End-to-end tests in `pkg/tests/api/workloadidentity/` (exchange, gating, withdrawal, role ceiling) on SQLite.
- `TestIntegration*` of `workloadidentity/...` and `serviceaccounts/database` on Postgres and MySQL (`make devenv sources=postgres_tests,mysql_tests`).
- Frontend: `jest` for `public/app/features/serviceaccounts` (65 tests), `eslint` and `prettier` on the changed files, `pnpm typecheck`, `make i18n-extract` (no change).
- T118: quickstart Scenarios 1, 2 (steps 1–3), 3 (policy disable), 6.1 and 7.3–7.4 were run with `curl` and `wi-test-issuer` against a standalone server binary. Scenarios 4, 5 and the remaining rows of 3 were not run by hand; the Go API and end-to-end tests cover them.

### Deviations and open points

- T116: the whole-repository `make lint-go` and `make test-go-integration-postgres` were not run; lint and database tests were limited to the touched packages.
- T118: the server was started from a built binary with environment overrides rather than `make run`.
- Remote and Zanzana authorizer behaviour is covered by unit tests only; neither runs inside the test server.
- A service account disabled and re-enabled within one snapshot refresh interval (15 s) on an instance that did not make the change can have an earlier token accepted until that instance's next refresh, as for every other withdrawal.
- `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` was regenerated but carries the skip-worktree bit in this checkout, so the change does not show in `git status`.
- Documentation UI labels and navigation paths in `docs/sources/administration/service-accounts/workload-identity.md` were not checked against a running frontend.
- In this checkout the core plugin folders contain `node_modules` symlinks that stop the plugin loader (`pkg/api` `TestIntegrationCallResource` and server start fail in the loader's directory walk, which this feature does not touch). They were moved aside for end-to-end runs and put back.
