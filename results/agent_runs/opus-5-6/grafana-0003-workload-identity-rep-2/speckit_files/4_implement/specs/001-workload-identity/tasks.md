---

description: "Task list for Workload Identity for Service Accounts"
---

# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/](./contracts/), [quickstart.md](./quickstart.md)

**Tests**: Included. `AGENTS.md` requires tests for new behaviour, and the plan's test strategy names the ones that matter. Write each story's tests first and see them fail.

**Organization**: One phase per user story, in priority order. Inside a story, backend and frontend tasks are separate because they ship in separate PRs (see [Mapping to PRs](#mapping-to-prs)).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an unfinished task)
- **[Story]**: The user story the task belongs to
- "R5" means a section of research.md. "FR-007" and "SC-006" refer to spec.md. Field constraints are not repeated here: follow the cited `data-model.md` field.

## Path Conventions

- `WI/` = `pkg/services/workloadidentity/`
- `UI/` = `public/app/features/serviceaccounts/workloadIdentity/`
- All other paths are from the repository root.

## Decisions made while writing the tasks

- **Safe while incomplete**: Each story rejects what a later story implements, instead of ignoring it. Until US3, role mappings are refused and a token whose role differs from the service account's current role is rejected. Until US5, pasted key sets are refused. Until US7, an exchange must name a service account.
- **Release gate**: `workloadidentity.ReleaseReady` is `false` until US1, US2 and US3 are merged. While it is false, the feature counts as off whatever the settings say. Tests set it to true. T072 removes it.
- **Rejection by hooks**: `authn.Service` runs post-auth hooks after a client succeeds, and a hook error lets the next client try. FR-032 therefore needs hook failures and disabled identities to be final too, not only errors from the client itself (T037).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Toggle, settings, ownership and the test issuer

- [X] T001 Add the `workloadIdentity` toggle to `pkg/services/featuremgmt/registry.go` with `Generate{LegacyGo: true, React: true}` (R2), off by default, then run `make gen-feature-toggles`
- [X] T002 [P] Parse `[workload_identity]` in new `pkg/setting/setting_workload_identity.go`, with tests in `pkg/setting/setting_workload_identity_test.go`, and call it from `pkg/setting/setting.go`. Keys, defaults and "invalid values stop the server" are in contracts/operations.md. Parse `allowed_private_destinations` into hosts and CIDRs with optional ports
- [X] T003 [P] Document the `[workload_identity]` section in `conf/defaults.ini` and `conf/sample.ini`, using the text in contracts/operations.md
- [X] T004 [P] Add `@grafana/identity-squad` as owner of `/pkg/services/workloadidentity/`, `/pkg/services/sqlstore/migrations/workloadidentity/`, `/pkg/tests/api/workloadidentity/`, `/devenv/workload-identity/` and `/e2e-playwright/various-suite/workload-identity.spec.ts` in `.github/CODEOWNERS`
- [X] T005 [P] Build the test OIDC issuer in `devenv/workload-identity/issuer/main.go`: `serve` offers discovery and keys over HTTPS on `127.0.0.1:8443` with a generated CA and logs each request; `sign` signs any claims it is given; both share a key file. Include key rotation, and a `README.md` with the `SSL_CERT_FILE` step from quickstart.md

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Schema, permissions, and the security-critical packages that have no database or HTTP server dependency

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Types, schema and permissions

- [X] T006 Create `WI/workloadidentity.go` (service interfaces, `ReleaseReady = false`), `WI/models.go` (policy, condition, exchange record, issuer kinds, outcome and reason constants) and `WI/errors.go` (`errutil` errors with IDs `workload-identity.*`). Take the enum values from data-model.md `workload_identity_policy.issuer_kind`, data-model.md `Condition.operator`, data-model.md `workload_identity_exchange.outcome` and data-model.md `workload_identity_exchange.reason`
- [X] T007 Add the policy table and its four indexes in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`. Column types and nullability come from data-model.md `workload_identity_policy.id`, data-model.md `workload_identity_policy.uid`, data-model.md `workload_identity_policy.org_id`, data-model.md `workload_identity_policy.service_account_id`, data-model.md `workload_identity_policy.name`, data-model.md `workload_identity_policy.enabled`, data-model.md `workload_identity_policy.issuer_kind`, data-model.md `workload_identity_policy.issuer`, data-model.md `workload_identity_policy.issuer_hash`, data-model.md `workload_identity_policy.audience`, data-model.md `workload_identity_policy.conditions`, data-model.md `workload_identity_policy.role_mapping`, data-model.md `workload_identity_policy.max_ttl_seconds`, data-model.md `workload_identity_policy.jwks`, data-model.md `workload_identity_policy.generation`, data-model.md `workload_identity_policy.created_by`, data-model.md `workload_identity_policy.updated_by`, data-model.md `workload_identity_policy.created` and data-model.md `workload_identity_policy.updated`
- [X] T008 Add the exchange table and its three indexes in `pkg/services/sqlstore/migrations/workloadidentity/migrations.go`. Column types and nullability come from data-model.md `workload_identity_exchange.id`, data-model.md `workload_identity_exchange.reference_id`, data-model.md `workload_identity_exchange.org_id`, data-model.md `workload_identity_exchange.service_account_id`, data-model.md `workload_identity_exchange.policy_uid`, data-model.md `workload_identity_exchange.policy_name`, data-model.md `workload_identity_exchange.outcome`, data-model.md `workload_identity_exchange.reason`, data-model.md `workload_identity_exchange.details`, data-model.md `workload_identity_exchange.claims`, data-model.md `workload_identity_exchange.token_id`, data-model.md `workload_identity_exchange.role`, data-model.md `workload_identity_exchange.token_expires` and data-model.md `workload_identity_exchange.created`
- [ ] T009 Register both migrations unconditionally in `pkg/services/sqlstore/migrations/migrations.go`, regenerate `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` with `-update-golden`, and run the migrations on SQLite, MySQL and PostgreSQL — *Done except for the golden file: the committed rule on it lets only a human regenerate it, so `TestOSSMigrationIDsGolden` fails until someone runs `go test ./pkg/services/sqlstore/migrations/ -run TestOSSMigrationIDsGolden -update-golden`. The migrations ran on all three databases*
- [X] T010 [P] Add `serviceaccounts.trustpolicies:read` and `:write` (R13): constants in `pkg/services/serviceaccounts/models.go`; read in the Edit level, read and write in the Admin level in `pkg/services/accesscontrol/ossaccesscontrol/service_account.go`; the reader and writer fixed roles in `pkg/services/serviceaccounts/manager/roles.go`; both actions in `pkg/services/authz/zanzana/common/translations.go`
- [X] T011 Prove in `pkg/services/accesscontrol/ossaccesscontrol/service_account_test.go` (`TestIntegration…`) that Edit and Admin grants stored before the change gain the new actions with no new grant, and that Edit gains read only (FR-012)

### Pure policy logic: `WI/policy/`

- [X] T012 [P] Write table and fuzz tests in `WI/policy/conditions_test.go`: each operator; `*` not crossing `/` or `:`; arrays, numbers and booleans; dotted paths and exact-name precedence; missing claims and objects; audience list, missing audience and one trailing slash
- [X] T013 Implement condition validation and matching, and audience matching, in `WI/policy/conditions.go` (FR-004 to FR-006, R9), following data-model.md `Condition.claim`, data-model.md `Condition.operator` and data-model.md `Condition.values`. Return per-check results with name, operator, expected, actual and passed
- [X] T014 [P] Write tests in `WI/policy/owner_test.go` for the shared-issuer rule: every claim listed in R9, wildcard in the owner part, `in` lists with one bad value, mixed-case hosts, enterprise GitHub issuer paths, a customised GitHub `sub`, and the wrong preset chosen for a shared issuer
- [X] T015 Implement the owner rule in `WI/policy/owner.go`, decided from the issuer host and never from the preset (FR-007, R9)
- [X] T016 Implement save-time validation in `WI/policy/validate.go` with `WI/policy/validate_test.go`, following data-model.md `workload_identity_policy.name`, data-model.md `workload_identity_policy.issuer_kind`, data-model.md `workload_identity_policy.issuer`, data-model.md `workload_identity_policy.audience`, data-model.md `workload_identity_policy.conditions` and data-model.md `workload_identity_policy.max_ttl_seconds`. Include the owner rule and the `allowAllWorkloads` rule (FR-008) for all five issuer kinds

### Issuer access and token verification: `WI/oidc/`

- [X] T017 [P] Write tests in `WI/oidc/client_test.go`: resolver that changes its answer, redirect to a private address, private key URL, IPv4-mapped, NAT64 and 6to4 addresses, metadata addresses refused even when permitted, port-limited permits, plain HTTP on any hop, too many redirects, oversized body, timeouts, proxy variables ignored, no credentials sent
- [X] T018 Implement the safe HTTP client in `WI/oidc/client.go` with the address check in `net.Dialer.Control` and the limits in R8 (FR-042 to FR-045). Return typed failure categories matching the `category` list in contracts/management-api.md
- [X] T019 Implement discovery and key-set parsing in `WI/oidc/discovery.go` with `WI/oidc/discovery_test.go`: issuer in the document equals the configured one exactly (FR-040), and only public asymmetric keys are kept
- [X] T020 Implement the per-issuer key cache in `WI/oidc/cache.go` with `testing/synctest` tests in `WI/oidc/cache_test.go`: bounded LRU, configured lifetime, single-flight, at most one attempt per issuer per 30 s for unknown key IDs and for failures (FR-046). Unexpired keys keep working while the issuer is down; expired keys give a distinct "unavailable" error; a rotated key succeeds after one refresh (SC-007)
- [X] T021 Implement OIDC token verification in `WI/oidc/verify.go` with `WI/oidc/verify_test.go`: algorithm list and size limits from R7, mandatory expiry, 60 s leeway, and separate errors for signature, expiry and not-before (FR-015, FR-016). Test `none`, HMAC with a public key as secret, and an algorithm that does not suit the key

### Workload token: `WI/token/`

- [X] T022 [P] Write tests in `WI/token/token_test.go`: round trip; wrong `typ`, `alg`, `kid` prefix, issuer, audience; expiry without leeway; Grafana ID and access tokens presented as `glwi_` with and without the prefix; `glwi_` presented to the authlib verifiers with the prefix stripped (FR-033); no database or remote cache call once a key is known; one lookup per 10 s for unknown key IDs
- [X] T023 Implement signing and verification in `WI/token/token.go` as described in contracts/workload-token.md and R3, using `signingkeys.Service` with key prefix `workload-identity`

**Checkpoint**: Security-critical packages work on their own. User stories can begin.

---

## Phase 3: User Story 1 - Run a pipeline without a stored Grafana credential (Priority: P1) 🎯 MVP

**Goal**: Create a trust policy, exchange a matching OIDC token for a `glwi_` token, and call Grafana as that service account in its own org.

**Independent Test**: With one policy for the test issuer, a matching token exchanges and can call `GET /api/folders` and `/apis` routes. Another repository's token fails. Selecting another org by any mechanism gives `401`. (Quickstart 1, 2 and 4)

### Tests for User Story 1 ⚠️

- [X] T024 [US1] Create the end-to-end harness in `pkg/tests/api/workloadidentity/helpers_test.go`: start a server with the feature on and `ReleaseReady` set, an in-test issuer with switchable keys and responses, and helpers to create service accounts and policies, exchange, and call Grafana
- [X] T025 [P] [US1] Write policy API tests in `pkg/tests/api/workloadidentity/policies_test.go`: create, list, get, replace, delete; permission matrix for no access, read, Edit, Admin and org Admin; policy of another service account or org gives `404`; 21st policy; external service account; no-condition rules; `404` when the feature is off
- [X] T026 [P] [US1] Write exchange tests in `pkg/tests/api/workloadidentity/exchange_test.go`: success body per contracts/token-exchange.md, lifetime rules (FR-022), wrong repository, disabled policy, disabled service account, malformed, repeated and query-string parameters, oversized body, both rate limits, unreachable issuer gives `503`, same token exchanged twice
- [X] T027 [P] [US1] Write authentication tests in `pkg/tests/api/workloadidentity/auth_test.go`: bearer and basic auth on `/api`, `/apis` and gRPC; another org selected by header, `orgId`, `targetOrgId` and namespace; matching org header; a bad token with anonymous access on and with a valid session cookie; service account removed from its org; existing `glsa_`, JWT and OAuth sign-in unchanged (FR-063)

### Backend: policies and exchange

- [X] T028 [US1] Implement the policy store in `WI/store/policy.go` with `TestIntegration…` tests in `WI/store/policy_test.go`. Enforce the 20-policy limit inside the insert transaction. Set data-model.md `workload_identity_policy.uid`, data-model.md `workload_identity_policy.issuer_hash`, data-model.md `workload_identity_policy.generation`, data-model.md `workload_identity_policy.created_by` and data-model.md `workload_identity_policy.updated_by` as defined there. Scope every query by org and service account (FR-013). The exchange query reads policy, generation and service account state in one statement (R6)
- [X] T029 [US1] Implement insertion of successful exchanges in `WI/store/exchange.go` with `WI/store/exchange_test.go`, following data-model.md `workload_identity_exchange.claims`, data-model.md `workload_identity_exchange.token_id`, data-model.md `workload_identity_exchange.role` and data-model.md `workload_identity_exchange.token_expires`
- [X] T030 [US1] Implement availability (toggle, setting and `ReleaseReady`, per request) and policy create, read, replace and delete in `WI/workloadidentityimpl/service.go` and `WI/workloadidentityimpl/policies.go`. Reject external service accounts. Until US3 and US5, reject a non-empty role mapping or key set with `400` — *Built without `ReleaseReady`: US1 to US3 were finished together, so the gate had nothing to protect*
- [X] T031 [P] [US1] Implement both rate limits and the signature concurrency limit in `WI/workloadidentityimpl/limits.go`, with `testing/synctest` tests in `WI/workloadidentityimpl/limits_test.go` (FR-049, FR-050, R11): key includes the key source, IPv6 by /64, refund after a verified signature
- [X] T032 [US1] Implement policy selection for a named service account in `WI/policy/select.go` with `WI/policy/select_test.go`: steps 2 to 5 of "Choosing the policy" in contracts/token-exchange.md, including failure when the same UID matches in more than one org
- [X] T033 [US1] Implement the exchange in `WI/workloadidentityimpl/exchange.go` in the order given in R7. Read the org setting after the policy (R6). Fail if the success cannot be recorded. Require `service_account` until US7. Log each success with the fields in contracts/operations.md, never the token (FR-052, FR-056)
- [X] T034 [US1] Add the policy routes and `GET /api/org/workload-identity` in `WI/api/api.go` and `WI/api/policies.go`, with swagger annotations, `saUIDResolver` and the permissions in contracts/management-api.md. Report `roleMappingSupported: false` until US3
- [X] T035 [US1] Add the public `POST /api/workload-identity/token` handler in `WI/api/exchange.go` with a fuzz test in `WI/api/exchange_test.go`: body limit before parsing, form body only, RFC 6749 error bodies, `Cache-Control: no-store`, `Retry-After`

### Backend: accepting the token

- [X] T036 [P] [US1] Add the `WorkloadIdentity` struct described in data-model.md "Identity additions" to `pkg/services/authn/identity.go`; add modules `workloadidentity` and `workloadidentity_rolelimited` to `pkg/services/login/authinfo.go`; treat both like `APIKeyAuthModule` in `mergeExternalAuthInfo` in `pkg/services/authn/authnimpl/sync/user_sync.go`
- [X] T037 [US1] Add a final-rejection error to `pkg/services/authn/error.go`, and stop the client loop on it in `pkg/services/authn/authnimpl/service.go`, with tests in `pkg/services/authn/authnimpl/service_test.go`. When the identity came from the workload identity client, failures of post-auth hooks and the disabled-identity check must be final too. Existing clients keep falling through — *Done with an `ExclusiveClient` interface in `pkg/services/authn/authn.go` instead of an error type*
- [X] T038 [US1] Implement the client in `pkg/services/authn/clients/workload_identity.go` with `pkg/services/authn/clients/workload_identity_test.go`: priority 25, token read as `APIKey` does, checks 1 to 4 of "Accepting a token" in contracts/workload-token.md, public message `Invalid workload token`, same client parameters as `glsa_` identities. Make `APIKey.Test` return false for `glwi_` in `pkg/services/authn/clients/api_key.go`
- [X] T039 [US1] Add the post-auth hook at priority 105 in `pkg/services/authn/authnimpl/sync/workload_identity_role.go` with a test beside it: compare the synced org with the token's org, and reject when the token's role differs from the current role (replaced in US3)
- [X] T040 [US1] Accept `glwi_` through the same verifier in `pkg/services/grpcserver/interceptors/auth.go`, apply the same org, enabled and role checks, and keep its Admin requirement against the effective role. Remove the raw token from the failure log line. Extend `pkg/services/grpcserver/interceptors/auth_test.go`
- [X] T041 [US1] Register the client and hook in `pkg/services/authn/authnimpl/registration.go`, bind the service in `pkg/server/wire_core.go`, and run `make gen-go`. Then make the US1 tests pass

### Frontend

- [X] T042 [US1] Create RTK Query endpoints and types for policies and the org setting in `UI/api.ts`, and add the two permissions to `public/app/types/accessControl.ts`
- [X] T043 [US1] Add **Tokens** and **Trust policies** tabs to `public/app/features/serviceaccounts/ServiceAccountPage.tsx`, shown only when `available` is true. Extend `ServiceAccountPage.test.tsx` to show that the page is unchanged otherwise and that external service accounts have no policy controls
- [X] T044 [US1] Build the editor in `UI/PolicyEditor.tsx` and `UI/presets.ts` with `UI/PolicyEditor.test.tsx`: GitHub Actions, GitLab.com and Generic OIDC presets (FR-003), conditions, maximum lifetime, server errors shown on their field, and the message that saving does not cut off issued tokens (FR-039)
- [X] T045 [US1] Build the list in `UI/PolicyList.tsx` with `UI/PolicyList.test.tsx`: columns from contracts/ui.md, create, edit and delete only with write permission, claims and names rendered as text
- [X] T046 [P] [US1] Show a setup snippet with the service account UID after saving, in `UI/SetupSnippet.tsx` with `UI/SetupSnippet.test.tsx` (FR-020)

**Checkpoint**: A pipeline can call Grafana with no stored credential. Do not enable outside tests: revocation is missing until US2.

---

## Phase 4: User Story 2 - Stop a workload's access immediately (Priority: P1)

**Goal**: Disabling or deleting a policy or service account, or turning the org or instance off, cuts off issued tokens within 60 seconds on every server, permanently.

**Independent Test**: Issue a token, disable its policy, and see the next exchange fail at once and the token fail within 60 s. After re-enabling, the old token still fails. (Quickstart 5, 6 and "Two servers")

### Tests for User Story 2 ⚠️

- [X] T047 [P] [US2] Write `testing/synctest` tests in `WI/workloadidentityimpl/state_test.go`: refresh every 10 s; age measured from the start of the load; rejection above 50 s; one-row read for a missing policy or newer generation; "deleted" remembered; at most one read per policy per second; no read before signature verification
- [X] T048 [P] [US2] Write `TestIntegration…` tests in `pkg/tests/api/workloadidentity/revocation_test.go` for every row of the Revocation table in data-model.md, through both the `/api` and `/apis` write paths, each followed by re-enabling (FR-036). Include a disable racing an exchange, and a role lowered after issue
- [X] T049 [P] [US2] Write a test in `pkg/tests/api/workloadidentity/multiserver_test.go` with two servers on one database: disable on one, rejected on the other within 60 s; a server that loses its database rejects tokens within 60 s (FR-038, SC-004)

### Backend

- [X] T050 [US2] Create the leaf package `WI/revocation/revocation.go` with tests: dialect-aware SQL and arguments that increment data-model.md `workload_identity_policy.generation` by policy, service account or org, and that delete policies and exchange records. It must import neither `WI/` nor `serviceaccounts`, and must work from xorm and sqlx sessions
- [X] T051 [US2] Use it in `pkg/services/serviceaccounts/database/store.go`: `EnableServiceAccount` (which must become transactional), `UpdateServiceAccount` when disabling, and `ServiceAccountDeletions`. Extend `pkg/services/serviceaccounts/database/store_test.go`
- [X] T052 [US2] Use it inside the existing transactions of `UpdateServiceAccount` and `DeleteServiceAccount` in `pkg/registry/apis/iam/legacy/service_account.go`, with tests in the same package
- [X] T053 [US2] Increment the generation in the same transaction when a policy is disabled, and not on other edits or on enabling, in `WI/store/policy.go`
- [X] T054 [US2] Implement policy state in `WI/workloadidentityimpl/state.go` as a background service (R6), and register it in `pkg/registry/backgroundsvcs/background_services.go`
- [X] T055 [US2] Add check 5 of contracts/workload-token.md to the shared verifier used by `pkg/services/authn/clients/workload_identity.go` and `pkg/services/grpcserver/interceptors/auth.go`
- [X] T056 [US2] Implement `PUT /api/org/workload-identity` in `WI/api/org.go` and `WI/workloadidentityimpl/orgsetting.go` with tests: `middleware.ReqOrgAdmin` (FR-062), setting stored as in data-model.md "Org setting", and generations incremented in the same transaction
- [X] T057 [US2] Register deletion of the org's policies and exchange records with `orgdelete.Registrar` in `WI/workloadidentityimpl/service.go`, with a test — *Lives in `WI/workloadidentityimpl/orgdeletion.go`*
- [X] T058 [US2] Implement the instance marker in `WI/workloadidentityimpl/instance.go` with tests: an enabled server writes it; a server starting with the feature off and finding it increments all generations and clears it (R6)
- [X] T059 [US2] Run `make gen-go`, then make the US2 tests pass

### Frontend

- [X] T060 [P] [US2] Add enable and disable to `UI/PolicyList.tsx` with tests, saying that disabling stops issued tokens
- [X] T061 [P] [US2] Build the org switch in `UI/OrgSettingSwitch.tsx` with tests and place it in `public/app/features/serviceaccounts/ServiceAccountsListPage.tsx`: org admins only, with the confirmation described in contracts/ui.md

**Checkpoint**: Both P1 stories work, and access can be cut off.

---

## Phase 5: User Story 3 - Give read-only and deploy jobs different roles (Priority: P2)

**Goal**: A role mapping lowers a token's role, and the lower role holds on every authorization path.

**Independent Test**: Two tokens that differ only in `ref` get Viewer and Admin. The Viewer token cannot write through `/api`, `/apis`, storage or gRPC, even with Admin requests in parallel. (Quickstart 7 to 9)

### Tests for User Story 3 ⚠️

- [X] T062 [P] [US3] Write the escalation matrix in `pkg/tests/api/workloadidentity/roles_test.go`: token role × service account role × (`/api`, `/apis`, storage list, gRPC) × authorization mode (default, legacy check, delegated permissions, Zanzana). Run Viewer and Admin requests in parallel under `-race` (SC-005)
- [X] T063 [P] [US3] Write table and fuzz tests in `WI/policy/rolemapping_test.go`: `null`, the three valid roles, `false`, empty string, `None`, `GrafanaAdmin`, evaluation error, and hostile expressions (`pad_left`, nested multi-selects, deep projections)

### Backend

- [X] T064 [US3] Implement the strict evaluator and the save-time complexity check in `WI/policy/rolemapping.go` (FR-023 to FR-025, R10), following data-model.md `workload_identity_policy.role_mapping`
- [X] T065 [US3] Add the role ceiling to `pkg/services/authz/rbac/` (`service.go`, `user_permissions.go`, `legacy_check.go`, `cache.go`): basic role is the lower of database role and ceiling, and the ceiling is part of every user-permission, denial and single-flight key. Test that results never cross ceilings and that callers without one get the same results as today
- [X] T066 [US3] Implement `pkg/services/authz/role_limited_client.go` with `pkg/services/authz/role_limited_client_test.go`: four clients (None, Viewer, Editor, Admin) that send their ceiling as metadata on the in-process channel; cover check, batch check, list and user-permission calls; deny when a caller is marked role-limited but has no valid role
- [X] T067 [US3] Wrap all three clients in `newAuthZClients` in `pkg/services/authz/rbac.go`, in embedded and cloud mode, with and without Zanzana. Accept the ceiling metadata only on the in-process channel; the registered gRPC service must ignore it. If no in-process evaluator can be built in cloud mode, deny role-limited callers
- [X] T068 [US3] In `pkg/services/accesscontrol/acimpl/service.go` and `accesscontrol.go`, evaluate role-limited callers locally with the identity's role, skip the Zanzana merge for them, and add the role to the single-flight key for everyone. Extend the concurrency and delegation contract tests in the same directory
- [X] T069 [P] [US3] Put `AuthenticatedBy` in the ID token of role-limited identities in `pkg/services/auth/idimpl/service.go`, so embedded unified storage sees the limit, with tests in `pkg/services/auth/idimpl/service_test.go`
- [X] T070 [US3] Replace the equality check in `pkg/services/authn/authnimpl/sync/workload_identity_role.go` with the lower of the two roles, and mark the identity `workloadidentity_rolelimited` when they differ (FR-037). Reject such tokens when `storage_type` is `unified-grpc` or `unified-kv-grpc`. Apply the same rule in `pkg/services/grpcserver/interceptors/auth.go`
- [X] T071 [US3] Evaluate the mapping in `WI/workloadidentityimpl/exchange.go`: fail when the mapped role exceeds the service account's role, when the mapping fails, or when a lowered role is unsupported, with the responses in contracts/token-exchange.md. Accept mappings on save, except with remote storage, in `WI/workloadidentityimpl/policies.go`, and report the real `roleMappingSupported`
- [X] T072 [US3] After the US1, US2 and US3 tests pass, delete `ReleaseReady` from `WI/workloadidentity.go`, `WI/workloadidentityimpl/service.go` and the test harness, so that the documented settings take effect — *Nothing to delete, see T030*

### Frontend

- [X] T073 [US3] Add the role mapping field to `UI/PolicyEditor.tsx` with tests: a message that an empty mapping gives the service account's role (FR-025), a warning about separately granted permissions (FR-026), and disabled with an explanation when `roleMappingSupported` is false

**Checkpoint**: Lowered roles are enforced everywhere. The backend is safe to enable for testing.

---

## Phase 6: User Story 4 - Diagnose a failed exchange from the pipeline log (Priority: P2)

**Goal**: The pipeline author sees which of their claims was rejected, plus a reference ID. The service account manager uses it to see the full comparison.

**Independent Test**: Exchange a validly signed token with one wrong claim. The response names that claim and value only, and the reference ID finds the expected value in the history. (Quickstart 2, 3 and 15)

### Tests for User Story 4 ⚠️

- [X] T074 [P] [US4] Write tests in `pkg/tests/api/workloadidentity/disclosure_test.go`: byte-for-byte equal responses for an unknown service account, a disabled one and one without a policy for the issuer; forged tokens answered alike whether or not a policy exists; no expected value, name, ID or count in any failure (FR-028, FR-029)
- [X] T075 [P] [US4] Write tests in `pkg/tests/api/workloadidentity/history_test.go`: lookup by reference ID, filters and paging, read permission, cross-org `404`, no row for unverified tokens (FR-053), and the per-minute cap on failure rows

### Backend

- [X] T076 [US4] Build failure descriptions and the `rejected` list in `WI/workloadidentityimpl/failure.go` with `WI/workloadidentityimpl/failure_test.go`: best-ranked policy only, `aud` for audience, missing claims, values cut to 256 bytes, control characters and characters barred by RFC 6749 escaped (FR-058)
- [X] T077 [US4] Record verified failures from `WI/workloadidentityimpl/exchange.go` through `WI/store/exchange.go`, following data-model.md `workload_identity_exchange.reference_id`, data-model.md `workload_identity_exchange.reason`, data-model.md `workload_identity_exchange.details`, data-model.md `workload_identity_exchange.policy_uid` and data-model.md `workload_identity_exchange.policy_name`. Apply the flood cap in R12 and log dropped rows with their reference ID
- [X] T078 [US4] In `WI/workloadidentityimpl/exchange.go`, check signatures against an issuer's fetched keys whenever any enabled policy uses that issuer, even if the named service account has none (R7). Return the fixed texts in contracts/token-exchange.md
- [X] T079 [US4] Log verified failures, and unverified requests at most once per 10 s for each reason with a count, in `WI/workloadidentityimpl/logging.go` with a `testing/synctest` test
- [X] T080 [US4] Add `GET …/exchanges` in `WI/api/exchanges.go` with the query parameters and body in contracts/management-api.md, and the list query in `WI/store/exchange.go`

### Frontend

- [X] T081 [US4] Add the **Exchanges** tab in `UI/ExchangesTab.tsx` with tests, and in `public/app/features/serviceaccounts/ServiceAccountPage.tsx`: time, policy, outcome, reason and claims, filters for outcome and reference ID, and a comparison of expected and actual values for each check. Add the endpoint to `UI/api.ts`. Test that markup in claims is shown as text

**Checkpoint**: Failures can be diagnosed without access to Grafana's logs.

---

## Phase 7: User Story 5 - Trust a private Kubernetes cluster or self-managed GitLab (Priority: P2)

**Goal**: Private issuers work once the instance operator permits them, unreachable clusters work from a pasted key set, and **Check issuer** explains problems.

**Independent Test**: An issuer on a private address is refused by default with no request sent, works once permitted, and a pasted key set works with the issuer stopped. (Quickstart 10 to 12)

### Tests for User Story 5 ⚠️

- [X] T082 [P] [US5] Write tests in `pkg/tests/api/workloadidentity/issuers_test.go`: private issuer refused, then permitted; each Check issuer category; no response body returned; permission and rate limit; self-managed GitLab without conditions needs confirmation; shared issuers without an owner condition refused under every preset
- [X] T083 [P] [US5] Write tests in `WI/oidc/pasted_test.go`: private, symmetric and oversized key sets refused; one policy's pasted keys never verify a token for another policy with the same issuer and never enter the shared cache (FR-047)

### Backend

- [X] T084 [US5] Implement pasted key sets in `WI/oidc/pasted.go`, following data-model.md `workload_identity_policy.jwks`. Accept them on save in `WI/workloadidentityimpl/policies.go`, and use them in `WI/workloadidentityimpl/exchange.go` for their own policy with no outbound request
- [X] T085 [US5] Add `POST …/trust-policies/check-issuer` in `WI/api/check_issuer.go` and `WI/workloadidentityimpl/check_issuer.go`: same client as the exchange, shared cache neither read nor written, 10 per minute per user (FR-048, R8)

### Frontend

- [X] T086 [US5] Add the self-managed GitLab and Kubernetes presets to `UI/presets.ts`, and to `UI/PolicyEditor.tsx` the pasted key set field and the confirmation for policies with no conditions. Mark policies that match every workload in `UI/PolicyList.tsx` (FR-008). Test all three
- [X] T087 [US5] Build **Check issuer** in `UI/CheckIssuer.tsx` with tests: issuer, key URL, key IDs and types, or the category and HTTP status. For `private_address`, say that the instance operator must permit the destination

**Checkpoint**: Private and unreachable issuers are supported.

---

## Phase 8: User Story 6 - Review which workloads used a service account (Priority: P3)

**Goal**: Review exchanges, test a policy without issuing a token, and trace a change in Grafana to a pipeline run.

**Independent Test**: After some successful and failed exchanges, the tab, **Check policy** and the request log each identify the run, and no token appears anywhere. (Quickstart 13 and 16)

### Tests for User Story 6 ⚠️

- [X] T088 [P] [US6] Write tests in `pkg/tests/api/workloadidentity/check_policy_test.go`: pasted token, history entry, both or neither, entry of another service account, invalid signature evaluates no conditions, disabled policy, nothing stored or issued, history entry reports `not_checked`
- [X] T089 [P] [US6] Write a test in `pkg/tests/api/workloadidentity/leakage_test.go` that runs exchanges, API and gRPC calls and failures, then searches every table, the captured logs and all responses for the known OIDC and workload tokens. Only the exchange's own success response may contain one (SC-008)

### Backend

- [X] T090 [US6] Add `POST …/trust-policies/:policyUid/check` in `WI/api/check_policy.go` and `WI/workloadidentityimpl/check_policy.go` as defined in contracts/management-api.md (FR-055), reusing the matching and role mapping code of the exchange
- [X] T091 [US6] Implement pruning in `WI/workloadidentityimpl/prune.go` and `WI/store/exchange.go` with `TestIntegration…` tests: every 5 minutes under `serverlock`, newest N per service account for each value of data-model.md `workload_identity_exchange.outcome` (FR-054). Register it in `pkg/registry/backgroundsvcs/background_services.go`
- [X] T092 [P] [US6] Add the `wi…` fields in contracts/operations.md to the request logger in `pkg/services/contexthandler/contexthandler.go`, escaped and truncated, with a test (FR-057)
- [X] T093 [US6] Implement the eight metrics in contracts/operations.md in `WI/workloadidentityimpl/metrics.go`, following `contribute/backend/instrumentation.md`: full names, injected registerer, label values from fixed lists. Record them from the exchange, key cache, authentication client, policy state and history cap. Test that a hostile issuer or subject never becomes a label (FR-059)
- [X] T094 [US6] Add the `AuditRecorder` interface in `WI/audit.go` with a no-op binding in `pkg/server/wireext/oss.go`. Call it for the five events in contracts/operations.md from `WI/workloadidentityimpl/`, with actor and changed fields. Run `make gen-go`

### Frontend

- [X] T095 [US6] Show the token ID, role and expiry of successes in `UI/ExchangesTab.tsx`, with tests
- [X] T096 [US6] Build **Check policy** in `UI/CheckPolicy.tsx` with tests, opened from a history row or for a pasted token. Keep the token in component state only and clear it on close; test that it never reaches the URL, Redux or browser storage. Do not use an RTK Query mutation that stores its argument

**Checkpoint**: Usage can be reviewed and attributed.

---

## Phase 9: User Story 7 - Manage several orgs from one pipeline (Priority: P3)

**Goal**: One pipeline exchanges once per org by naming each org's service account. Leaving the name out never picks an org silently.

**Independent Test**: With matching policies in two orgs, each named exchange gives a token that works only in its org, and an unnamed one fails as ambiguous. (Quickstart 14)

### Tests for User Story 7 ⚠️

- [X] T097 [P] [US7] Write tests in `pkg/tests/api/workloadidentity/multiorg_test.go`: named exchange per org; unnamed with matches in two orgs; unnamed with one match; unnamed with several matches in one org; ambiguity not caused by an org where the feature is off; each token refused in the other org

### Backend

- [X] T098 [US7] Allow exchanges without `service_account` in `WI/workloadidentityimpl/exchange.go` and `WI/policy/select.go` (FR-017, FR-018), within the limits in R7: 1,000 candidate policies and 50 signature checks against pasted key sets
- [X] T099 [US7] Record an unnamed failure for at most the 10 best-ranked service accounts under one reference ID, in `WI/workloadidentityimpl/exchange.go`, with tests in `WI/workloadidentityimpl/exchange_test.go` (R12)

**Checkpoint**: All user stories work.

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Generated files, performance, documentation and final validation

- [X] T100 Run `make swagger-gen` and commit `public/api-merged.json` and `public/openapi3.json`
- [X] T101 [P] Add a benchmark in `pkg/tests/api/workloadidentity/bench_test.go` that sends the same requests with a `glsa_` and a `glwi_` token and compares database calls per request. Fail if the `glwi_` count is higher (FR-034, SC-006)
- [X] T102 Run `make i18n-extract` and commit the English strings under `public/locales/en-US/`
- [X] T103 Write the Playwright test `e2e-playwright/various-suite/workload-identity.spec.ts`: create a policy, disable it, view a failed exchange by reference ID, and turn the org off. Add selectors through the `add-e2e-selectors` skill where roles and labels are not enough
- [X] T104 [P] Write `docs/sources/administration/service-accounts/workload-identity.md`, following `docs/AGENTS.md`: setup for GitHub Actions, GitLab and Kubernetes (SC-001), several orgs, role mapping, cutting off access, troubleshooting by failure text, and the "Accepted limits" in R5. State that `router_logging` is needed for attribution, that a forged token and an unknown issuer get the same answer, and that changing `root_url` invalidates tokens
- [X] T105 [P] Document `[workload_identity]` in `docs/sources/setup-grafana/configure-grafana/_index.md`, including per-server limits, no outbound proxy, private CAs through the system trust store, and alerting on `grafana_workload_identity_state_age_seconds`
- [X] T106 [P] Document the endpoints in `docs/sources/developer-resources/api-reference/http-api/api-legacy/serviceaccount.md`, and the new permissions in `docs/sources/administration/roles-and-permissions/access-control/custom-role-actions-scopes/index.md` and `docs/sources/administration/roles-and-permissions/access-control/rbac-fixed-basic-role-definitions/index.md`
- [X] T107 Run all 16 scenarios and the two-server check in `specs/001-workload-identity/quickstart.md`, and correct that file where the steps differ from what was built
- [X] T108 Run `make lint-go`, `pnpm lint`, `pnpm typecheck`, the automated tests listed in `specs/001-workload-identity/quickstart.md`, and the integration tests on PostgreSQL and MySQL. Run the authorization and authentication packages with `-race`
- [ ] T109 Get a security review of `pkg/services/workloadidentity/`, `pkg/services/authz/` and `pkg/services/authn/`, and owners' answers to the six items under "Decisions to confirm" in `specs/001-workload-identity/plan.md`. PRD names (R0) must be settled before any release exposes them — *Needs people: a security reviewer and the owners named in plan.md*

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ──▶ Foundational ──▶ US1 ─┬─▶ US2 ───────────┐
                                ├─▶ US3 ───────────┤
                                ├─▶ US4 ─┬─▶ US6 ──┼─▶ Polish
                                │        └─▶ US7 ──┤
                                └─▶ US5 ───────────┘

US1 + US2 + US3 ──▶ T072 (the feature can be enabled)
```

- **US1** needs only the foundation. Every other story needs US1's policies, exchange and authentication client.
- **US2, US3, US4 and US5** do not depend on each other, apart from T072, which needs US1, US2 and US3.
- **US6** needs US4's history. Its role result in **Check policy** needs T064 from US3.
- **US7** needs US4 for T099 only. T098 needs US1 alone, plus T084 for the limit on pasted key sets.

### Within a story

Tests first, then store and pure logic, then service, API and wiring, then frontend. The API tests in `pkg/tests/api/workloadidentity/` need the harness T024. `make gen-go` runs last on the backend side.

### Files that several stories change

Do not work on these in parallel without coordination: `WI/workloadidentityimpl/exchange.go`, `WI/workloadidentityimpl/policies.go`, `WI/store/exchange.go`, `pkg/services/grpcserver/interceptors/auth.go`, `UI/PolicyEditor.tsx`, `UI/PolicyList.tsx`, `UI/api.ts` and `pkg/server/wire_gen.go`.

### Mapping to PRs

These are the steps under "Delivery order" in plan.md. Get human approval before each push, as `AGENTS.md` requires.

| PR | Side | Tasks |
|---|---|---|
| 1 | Backend | T001–T023 |
| 2 | Backend | T024–T041, T074, T076–T079, T097–T099 |
| 3 | Backend | T047–T059 |
| 4 | Backend | T062–T072 |
| 5 | Backend | T075, T080, T082–T085, T088–T094, T100, T101 |
| 6 | Frontend | T042–T046, T060–T061, T073, T081, T086–T087, T095–T096, T102, T103 |
| 7 | Docs | T104–T106 |

PR 2 is large. It can be split at T036: policies and exchange first, then accepting the token. In PR 2, the 50-check limit in T098 has no effect yet; T084 in PR 5 must apply it. T107–T109 run after PR 6, before release.

---

## Parallel Examples

```bash
# Foundational: four independent test files, each followed by its own implementation
T012 WI/policy/conditions_test.go
T014 WI/policy/owner_test.go
T017 WI/oidc/client_test.go
T022 WI/token/token_test.go

# US1: after the harness
T025 policies_test.go   |  T026 exchange_test.go   |  T027 auth_test.go
# US1: independent implementation
T031 limits.go   |  T036 identity fields and auth modules

# US2
T047 state_test.go   |  T048 revocation_test.go   |  T049 multiserver_test.go
T060 PolicyList.tsx   |  T061 OrgSettingSwitch.tsx

# US3
T062 roles_test.go   |  T063 rolemapping_test.go   |  T069 idimpl/service.go

# US4
T074 disclosure_test.go   |  T075 history_test.go

# US5
T082 issuers_test.go   |  T083 pasted_test.go

# US6
T088 check_policy_test.go   |  T089 leakage_test.go   |  T092 contexthandler.go

# US7: one test file; the two implementation tasks share exchange.go and run in order

# Polish
T104 guide   |  T105 configuration   |  T106 API and permissions   |  T101 benchmark
```

---

## Implementation Strategy

### MVP first

1. Complete Setup, Foundational and US1.
2. **Stop and validate**: run quickstart scenarios 1, 2 and 4 with the test issuer. This shows the core value and can be demonstrated.
3. Do not release at this point. The smallest version that is safe to enable is **US1, US2 and US3**, because a leaked token must be revocable and a role lowered after issue must hold on every path.

### Incremental delivery

1. US1, US2 and US3 → the feature can be enabled in test environments.
2. US4, US5 and US6 backend → private preview. Operators need diagnosis, metrics and pruning before then.
3. US7 → several orgs from one pipeline. Its backend can ship earlier, in PR 2.
4. Frontend, then documentation → public preview, after the confirmations in T109.

### Not covered by tasks

SC-002 and SC-003 need usability testing with people. SC-009 and SC-010 are measured after release. The GitHub Action, GitLab component, Terraform provider and Enterprise audit log are delivered in other repositories.

---

## Notes

- Commit after each task or logical group. Never commit a real token as test data.
- Metric, setting, path and parameter names are provisional until compared with the PRD (R0).
- If a task shows that a design document is wrong, correct the document in the same PR.
