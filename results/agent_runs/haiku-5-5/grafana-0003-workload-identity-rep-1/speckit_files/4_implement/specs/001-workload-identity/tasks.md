# Tasks: Workload Identity for Service Accounts ("Keyless CI")

**Input**: Design documents from `/specs/001-workload-identity/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec does not ask for TDD explicitly, but AGENTS.md requires tests for new functionality and plan.md defines the test approach (`testing/synctest` for time behavior, `TestIntegration*` for the SQL matrix, Jest, Playwright). Each story's test tasks come before the implementation they cover.

**Organization**: Tasks are grouped by user story (spec.md priorities P1, then P2, then P3) so each story can be implemented and tested independently.

**Separate pull requests**: Backend tasks (`pkg/`) ship in the backend PR. Tasks marked **Frontend (separate PR)** (`public/app/`, `e2e/`) ship in a second PR that follows the API contract (plan.md, AGENTS.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story the task belongs to (US1 to US7); Setup, Foundational and Polish tasks have no story label
- Field citations use the form `(data-model.md: Entity.field)`. Constraints are not restated; see data-model.md for the canonical definition.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature toggle, settings and package skeleton used by every later phase

- [X] T001 Add the `workloadIdentity` toggle (stage experimental, default off) to `pkg/services/featuremgmt/registry.go` and run `make gen-feature-toggles`
- [X] T002 [P] Create the `[workload_identity]` settings (instance maximum lifetime default 12h, issuer key cache 15m, per-minute exchange limit 600, history size 500, feature enabled flag) in `pkg/setting/setting_workload_identity.go` and add the `[workload_identity]` section to `conf/defaults.ini`
- [X] T003 Create the package skeleton in `pkg/services/serviceaccounts/workloadidentity/` with `service.go`, `store.go`, `exchange.go`, `policy.go`, `glob.go`, `rolemapping.go`, `issuerkeys.go`, `verify.go`, `token.go`, `ratelimit.go` and `metrics.go` (package declarations and doc comments only)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Persistence, policy model, validation, key handling, token format and limits. These are needed by every user story and MUST be complete before any story phase starts.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Create `pkg/services/sqlstore/migrations/workload_identity_mig.go` with the three tables `workload_identity_policy` (indexes `(issuer, enabled)`, `(org_id, service_account_id)`, unique `(org_id, uid)`), `workload_identity_exchange` (indexes on `org_id` and on `service_account_id` with `created`) and `workload_identity_org_setting` (primary key `org_id`), using the columns in data-model.md; keep varchar lengths from `Trust policy.uid`, `Trust policy.name` and `Trust policy.issuer`, and from `Exchange record.subject`, `Exchange record.issued_token_id`, `Exchange record.outcome` and `Exchange record.issued_role`; register the migration in the migration list
- [X] T005 Implement `pkg/services/serviceaccounts/workloadidentity/store.go`: policy create, read, update, delete and list scoped by `org_id` and service account; count policies per service account; list enabled policies by issuer (FR-009, FR-013; `Trust policy.issuer`, `Trust policy.enabled`); insert, list newest first, and get exchange records (`Exchange record.service_account_id`, `Exchange record.created`); org setting read (absence means off) and write (`Organization setting.enabled`)
- [X] T006 [P] Implement the glob matcher in `pkg/services/serviceaccounts/workloadidentity/glob.go`: `*` matches any run of characters including `/`, `?` matches one character, the match is anchored to the full value (research R4); table-driven tests in `pkg/services/serviceaccounts/workloadidentity/glob_test.go` covering `system:serviceaccount:ns:*` and `repo:org/name:*`
- [X] T007 [P] Implement role mapping in `pkg/services/serviceaccounts/workloadidentity/rolemapping.go`: compile the JMESPath expression with `github.com/jmespath-community/go-jmespath` at save time and return the parse location on error (`Trust policy.role_mapping`); evaluate it against token claims at exchange time; accept only `Viewer`, `Editor`, `Admin` or null/empty; tests in `rolemapping_test.go`
- [X] T008 [P] Implement `pkg/services/serviceaccounts/workloadidentity/policy.go`: issuer presets `github`, `gitlab_com`, `gitlab_self_managed`, `kubernetes` and `generic_oidc` with their suggested conditions (`Trust policy.issuer_preset`); operator validation (`Condition.operator`), `in` requires a non-empty list (`Condition.value`); condition storage (`Trust policy.conditions`); selection rule (most conditions, then most recent `Trust policy.updated`); tests in `policy_test.go`
- [X] T009 Implement `pkg/services/serviceaccounts/workloadidentity/service.go` policy CRUD and validation: `Trust policy.name` required; `Trust policy.issuer` must be an absolute https URL except where the preset allows otherwise; `Trust policy.audience` defaults to the instance root URL and is editable; a Kubernetes policy has exactly one of `Trust policy.issuer` or `Trust policy.static_key_set`; `Trust policy.max_lifetime_seconds` is between 1 and the instance maximum; role mapping validated through `rolemapping.go`; at most 20 policies per service account enforced inside a transaction (FR-001); unit tests in `service_test.go`
- [X] T010 [P] Implement `pkg/services/serviceaccounts/workloadidentity/issuerkeys.go` per-issuer key cache: entries fresh for 15 minutes keyed by `Trust policy.issuer`; one refresh on an unknown key ID; at most one refresh per issuer every 30 seconds (FR-016); published discovery addresses for GitHub and GitLab.com (FR-014); generic metadata and key-set fetch for other issuers; tests in `issuerkeys_test.go` use `testing/synctest` for TTL and throttle behavior with no sleeps
- [X] T011 [P] Implement `pkg/services/serviceaccounts/workloadidentity/verify.go` with go-jose v4: signature check against the issuer's current keys, `exp` and `nbf` checks with 60 seconds of leeway (FR-010), audience check; return distinct error kinds for signature and time failures (used by US3); tests in `verify_test.go` with `testing/synctest`
- [X] T012 [P] Implement `pkg/services/serviceaccounts/workloadidentity/token.go`: issue `glwi_` RS256 JWTs signed with the instance key from the `signingkeys` service (`GetOrCreatePrivateKey`, default key ID); claims per data-model.md "Workload token" (`iss`, `aud`, `sub` as `service-account:<UID>`, `jti`, `iat`, `exp`, `org_id`, `sa_id`, `sa_uid`, `role`, `policy_uid`, `attr_*`); parse and verify for the authn client; tests in `token_test.go`
- [X] T013 [P] Implement `pkg/services/serviceaccounts/workloadidentity/ratelimit.go`: in-memory sliding window of 600 exchanges per minute keyed by issuer and subject (FR-034; `Exchange record.issuer`, `Exchange record.subject`), returning a retry-after duration; tests in `ratelimit_test.go` with `testing/synctest`
- [X] T014 [P] Implement `pkg/services/serviceaccounts/workloadidentity/metrics.go`: counters for exchanges by outcome and bounded reason class, an exchange latency histogram, and counters for issuer key fetches by outcome (research R10); labels never include policy names, subjects or issuer URLs; register per `contribute/backend/instrumentation.md`; registration test in `metrics_test.go`
- [X] T015 [P] Create `pkg/services/serviceaccounts/workloadidentity/store_integration_test.go` with `TestIntegrationWorkloadIdentityStore` covering policy CRUD, the 20-policy limit in a transaction, enabled-by-issuer lookup and the three tables on SQLite (Postgres and MySQL run in Polish)
- [X] T016 Implement the organization switch in `service.go` and `store.go` (`Organization setting.enabled`, absence means off, policies kept when off) and add the `GET /api/org/workload-identity` and `PUT /api/org/workload-identity` handlers in `pkg/services/serviceaccounts/api/workloadidentity.go` (FR-027; org admin only)
- [X] T017 Wire the workload identity service, store, issuer key fetcher and token issuer into the provider set in `pkg/server/wire.go`, gate routes and clients on the `workloadIdentity` toggle and `[workload_identity]` settings, then run `make gen-go`

**Checkpoint**: Foundation ready. Policy model, storage, key handling, token format and limits exist and are tested. User story work can start.

---

## Phase 3: User Story 1 - A GitHub Actions job manages Grafana without a stored secret (Priority: P1) 🎯 MVP

**Goal**: A GitHub Actions policy scoped to one repository lets a job exchange its identity token for a `glwi_` token and call the API as the service account.

**Independent Test**: Create a GitHub Actions policy for `acme/observability` on a test service account, exchange a token from that repository (expect `200`, `glwi_` prefix, 1 hour lifetime), call the API with the token, and confirm a token from another repository is refused.

### Tests for User Story 1

- [X] T018 [P] [US1] Create `pkg/services/serviceaccounts/workloadidentity/exchange_test.go`: a GitHub policy on `repository = acme/observability` succeeds with the default 1 hour lifetime; a token from `acme/observability-v2` is refused and no token is issued; a requested lifetime above the policy maximum is capped (SC-004); a requested shorter lifetime is honored
- [X] T019 [P] [US1] Create `pkg/services/authn/clients/workload_identity_test.go`: a `glwi_` bearer token authenticates as the service account; a token sent with an organization header for a different organization is refused (FR-019); non-`glwi_` bearer tokens are not claimed by this client; no policy or service-account lookup happens per request (FR-020)
- [X] T020 [P] [US1] Create `pkg/services/serviceaccounts/workloadidentity/exchange_integration_test.go` with `TestIntegrationWorkloadIdentityExchange`: automated form of quickstart Scenario 1 against the SQL store and a test issuer that serves a JWKS

### Implementation for User Story 1

- [X] T021 [US1] Add the `ClientWorkloadIdentity` constant in `pkg/services/authn/authn.go`
- [X] T022 [US1] Implement `pkg/services/authn/clients/workload_identity.go`: claim bearer tokens with the `glwi_` prefix; verify through `token.go` with no store lookup (FR-020); build the identity for the service account with the role carried by the token; refuse a request whose organization differs from `org_id` (FR-019); attach attribution claims (repository or project, ref, run ID, pipeline ID, subject; `Workload token` `attr_*`) to the request log (FR-021)
- [X] T023 [US1] Register the workload identity client in `pkg/services/authn/authnimpl/registration.go` before the API key client (research R7)
- [X] T024 [US1] Implement the main flow in `pkg/services/serviceaccounts/workloadidentity/exchange.go`: refuse when the organization switch is off (FR-027); look up enabled policies by issuer (`Trust policy.issuer`, `Trust policy.enabled`) before contacting the issuer (FR-013); match audience and conditions (`Condition.claim`, `Condition.operator`, `Condition.value`); select the policy with `policy.go`; verify with `verify.go` and `issuerkeys.go`; issue the token with lifetime min(requested `expires_in`, `Trust policy.max_lifetime_seconds`, instance maximum); refuse when the service account is disabled or deleted (FR-023); write one server log line per exchange (FR-029)
- [X] T025 [US1] Implement the handler in `pkg/services/serviceaccounts/api/workloadidentity.go`: `POST /api/workload-identity/token` reading the form-encoded RFC 8693 fields (`grant_type`, `subject_token`, `subject_token_type`, optional `service_account`, optional `expires_in`); no session or API key middleware; `200` response per `contracts/token-exchange.md`; `400 invalid_grant` on failure; `429` with `Retry-After` when `ratelimit.go` refuses; register the route in `pkg/services/serviceaccounts/api/api.go`

**Checkpoint**: User Story 1 works. A GitHub Actions policy can exchange a token and call the API. This is the MVP.

---

## Phase 4: User Story 2 - Service-account managers set up trust policies without an org admin (Priority: P1)

**Goal**: Holders of Admin on a service account manage its trust policies; holders of View can only read them; disabling or deleting a policy stops exchanges at once.

**Independent Test**: As a user with Admin on a service account but not an org admin, create, edit, disable, re-enable and delete a policy. As a user with View only, confirm the list is visible and every change is refused.

### Tests for User Story 2

- [X] T026 [P] [US2] Create `pkg/services/serviceaccounts/api/workloadidentity_test.go`: View-only users can list policies and are refused create, edit, delete and check (FR-031, FR-032); Admin users can manage them; org admins can manage any service account's policies
- [X] T027 [P] [US2] Add `TestIntegrationWorkloadIdentityPolicyLimit` in `pkg/services/serviceaccounts/workloadidentity/service_integration_test.go`: the 21st policy on one service account is refused with a clear `409` message; other service accounts are not affected
- [X] T028 [P] [US2] Create `pkg/services/serviceaccounts/workloadidentity/disable_integration_test.go` with `TestIntegrationWorkloadIdentityDisableStopsExchange`: after `Trust policy.enabled` is set to false, or the policy is deleted, or the service account is disabled or deleted, a matching exchange is refused (SC-006)

### Implementation for User Story 2

- [X] T029 [US2] Add policy routes to `pkg/services/serviceaccounts/api/workloadidentity.go`: `GET` and `POST` on `/api/serviceaccounts/:serviceAccountId/workload-identity/policies`; `GET`, `PATCH` and `DELETE` on `.../policies/:policyUid`; resolve the service account with `saUIDResolver`; `serviceaccounts:read` for reads and `serviceaccounts:write` or org admin for changes (FR-031, FR-032); validation errors `400` with the field name
- [X] T030 [US2] Register the policy routes and the organization switch routes in `pkg/services/serviceaccounts/api/api.go` beside the existing service-account routes, behind the `workloadIdentity` toggle; no new accesscontrol actions (research R6)
- [X] T031 [US2] Make `PATCH` changes to `Trust policy.enabled` and deletes take effect on the next exchange (no cache of policy rows in `store.go` or `exchange.go`), so FR-023 holds
- [X] T032 [P] [US2] Frontend (separate PR): create `public/app/features/serviceaccounts/api/workloadIdentityApi.ts` with RTK Query endpoints for policy list, create, get, edit and delete per `contracts/management-api.md`
- [X] T033 [US2] Frontend (separate PR): add a Trust policies section to `public/app/features/serviceaccounts/ServiceAccountPage.tsx` and the policy form with preset picker and live condition preview in `public/app/features/serviceaccounts/components/WorkloadIdentity/PolicyForm.tsx`; hide change controls for View-only users
- [X] T034 [P] [US2] Frontend (separate PR): Jest tests in `public/app/features/serviceaccounts/components/WorkloadIdentity/PolicyForm.test.tsx` for preset defaults and View-only behavior (run with `pnpm exec jest --no-watch`)

**Checkpoint**: Service-account managers can self-serve trust policies. Permission boundaries hold.

---

## Phase 5: User Story 3 - A pipeline author sees why an exchange failed from the job log alone (Priority: P1)

**Goal**: Every failed exchange returns an invalid-grant description that names the policy, service account, organization and each failed check with expected and actual values, or names the failed signature or time check.

**Independent Test**: Present a token from `brightline/dashboards-v2` to a policy requiring `brightline/dashboards` and confirm the description names the policy, service account, organization ID and name, and `repository: expected "brightline/dashboards", got "brightline/dashboards-v2"`.

### Tests for User Story 3

- [X] T035 [P] [US3] Create `pkg/services/serviceaccounts/workloadidentity/exchange_failure_test.go`: a failed `repository` condition yields a description containing the policy name, service account name, organization ID and name, and `repository: expected "...", got "..."` (SC-003)
- [X] T036 [P] [US3] Create `pkg/services/serviceaccounts/workloadidentity/exchange_reason_test.go`: an expired or not-yet-valid token reports the time check failed without listing conditions; a bad signature reports the signature check failed; an issuer with no enabled policy reports "no enabled trust policy exists for this issuer on this instance" and the issuer fetcher is never called; a disabled policy is named as disabled; a caller-named service account mismatch names that service account

### Implementation for User Story 3

- [X] T037 [US3] Implement the failure description builder in `pkg/services/serviceaccounts/workloadidentity/exchange.go`: format `trust policy "<name>" on service account "<sa>" (org <id> "<org name>"): <check>` with expected and actual values per `contracts/token-exchange.md`; separate branches for signature, time, no-policy, disabled policy and service-account mismatch; when several candidate policies fail, describe the most specific candidate (most conditions, then most recent `Trust policy.updated`)

**Checkpoint**: Pipeline authors can read the cause of any refusal from the job log.

---

## Phase 6: User Story 4 - One service account serves read-only and deploy jobs (Priority: P2)

**Goal**: A role mapping on a policy gives the issued token a role (Viewer, Editor or Admin) chosen from the token's claims, falling back to the service account's own role when the mapping is empty.

**Independent Test**: With a mapping that returns Admin for the main branch and Viewer otherwise, exchange a main-branch token and a pull-request token and confirm the issued roles.

### Tests for User Story 4

- [X] T038 [P] [US4] Create `pkg/services/serviceaccounts/workloadidentity/rolemapping_exchange_test.go`: main-branch token yields Admin; pull-request token yields Viewer; no mapping, or a mapping that returns nothing, yields the service account's own role; a value such as `Owner` refuses the exchange with a description naming the mapping and the returned value

### Implementation for User Story 4

- [X] T039 [US4] In `pkg/services/serviceaccounts/workloadidentity/exchange.go`, evaluate `Trust policy.role_mapping` against the claims (via `rolemapping.go`); use the returned role when it is Viewer, Editor or Admin, else the service account's role; refuse a value outside that set (spec Assumptions: no silent fallback); carry the role in the `role` claim (`token.go`). Mapped roles are not capped at the service account's own role (spec Assumptions, open item)
- [X] T040 [P] [US4] Frontend (separate PR): create `public/app/features/serviceaccounts/components/WorkloadIdentity/RolePreview.tsx` showing the role the mapping would return before save, with Jest tests in `RolePreview.test.tsx`

**Checkpoint**: One service account can serve PR and main-branch jobs with different roles.

---

## Phase 7: User Story 5 - Kubernetes workloads and private clusters (Priority: P2)

**Goal**: Kubernetes policies work with issuers reachable only from the customer's network, or with a pasted key set; an issuer check shows what Grafana would fetch and why a fetch failed.

**Independent Test**: Add a Kubernetes policy whose issuer is reachable only from inside a test network; run the issuer check from inside and outside and confirm the results differ and are reported accurately.

### Tests for User Story 5

- [X] T041 [P] [US5] Create `pkg/services/serviceaccounts/workloadidentity/issuerkeys_static_test.go`: a policy with a static key set verifies a token signed by a key in the set without calling the issuer; a token whose key ID is not in the set is refused with "the token's key ID is not in the pasted key set"
- [X] T042 [P] [US5] Create `pkg/services/serviceaccounts/workloadidentity/exchange_fetch_failure_test.go`: an unreachable issuer refuses the exchange with a description saying the issuer's keys could not be fetched, including the HTTP status and response body when one was received; the fetch is not retried in a loop
- [X] T043 [P] [US5] Create `pkg/services/serviceaccounts/workloadidentity/kubernetes_exchange_test.go`: a Kubernetes policy with a `sub` condition using glob (`system:serviceaccount:ns:*`) accepts a matching pod identity and refuses a different one

### Implementation for User Story 5

- [X] T044 [US5] Add the static key set path to `pkg/services/serviceaccounts/workloadidentity/issuerkeys.go`: parse `Trust policy.static_key_set` and verify only against it, never contacting the issuer (FR-015)
- [X] T045 [US5] Report fetch failures in `issuerkeys.go` and `exchange.go` with the HTTP status and response body when received (FR-017), and record a `reason` class for metrics in `metrics.go`
- [X] T046 [US5] Implement the issuer check in `pkg/services/serviceaccounts/workloadidentity/service.go` and expose `POST /api/serviceaccounts/:serviceAccountId/workload-identity/issuers/check` in `pkg/services/serviceaccounts/api/workloadidentity.go`: fetch metadata and key set as an exchange would; return the metadata and key set on success, or the HTTP status and body on failure (FR-017); `serviceaccounts:write` required
- [X] T047 [P] [US5] Frontend (separate PR): add the Kubernetes preset option with issuer or pasted key set in `PolicyForm.tsx`, and the Check issuer control in `public/app/features/serviceaccounts/components/WorkloadIdentity/IssuerCheck.tsx`, with Jest tests in `IssuerCheck.test.tsx`

**Checkpoint**: Kubernetes operators work from private clusters and with pasted key sets.

---

## Phase 8: User Story 6 - Managers review exchanges and test policies (Priority: P2)

**Goal**: Every exchange that resolves to a service account is recorded and listed on an Exchanges tab; managers can run a policy check on a presented token without issuing a token; history stays at the newest 500 per service account.

**Independent Test**: Perform one successful and one failed exchange; confirm both appear in history with correct outcomes and reasons; run the policy check on the failed token and confirm it reports the same failing condition and issues no token.

### Tests for User Story 6

- [X] T048 [P] [US6] Create `pkg/services/serviceaccounts/workloadidentity/history_test.go`: success and failure both recorded with `Exchange record.outcome`, `Exchange record.reason` and `Exchange record.claims`; list is newest first; a success stores `Exchange record.issued_token_id`, `Exchange record.issued_role` and `Exchange record.issued_expires_at`; issued tokens never appear in the service account's token list (FR-024)
- [X] T049 [P] [US6] Create `pkg/services/serviceaccounts/workloadidentity/check_test.go`: the policy check accepts `subjectToken` or `exchangeId`; it lists each condition with expected and actual values and the mapped role; `tokenIssued` is false and no token row is created; a View-only user is refused (FR-032)
- [X] T050 [P] [US6] Create `pkg/services/serviceaccounts/workloadidentity/history_prune_integration_test.go` with `TestIntegrationWorkloadIdentityHistoryPrune`: the newest 500 records per service account are kept (`Exchange record.service_account_id`); a record inserted during a prune batch is not deleted

### Implementation for User Story 6

- [X] T051 [US6] Record each exchange that resolves to a service account in `pkg/services/serviceaccounts/workloadidentity/exchange.go` through `store.go`: `Exchange record.outcome` (`success` or `failure`), `Exchange record.reason`, `Exchange record.issuer`, `Exchange record.subject`, `Exchange record.claims`, `Exchange record.presented_token`, `Exchange record.policy_id`, and for successes `Exchange record.issued_token_id`, `Exchange record.issued_role`, `Exchange record.issued_expires_at`; refusals with no matching service account stay in the server log only (research spec tension 1)
- [X] T052 [US6] Implement pruning in `store.go` and start a background loop from `service.go` that runs at least every 10 minutes, keeps the newest 500 records per service account (`Exchange record.service_account_id`, `Exchange record.created`), and deletes in batches using an id cutoff so concurrent inserts survive (FR-035)
- [X] T053 [US6] Implement the policy check in `service.go` and expose `POST /api/serviceaccounts/:serviceAccountId/workload-identity/policies/check` in `pkg/services/serviceaccounts/api/workloadidentity.go`: accepts `subjectToken` or `exchangeId`; evaluates one policy; returns `passed`, `conditions`, `signature`, `time`, `mappedRole` and `tokenIssued: false` per `contracts/management-api.md`; `serviceaccounts:write` required (FR-026, FR-032); `Exchange record.presented_token` is returned only to readers of the service account
- [X] T054 [US6] Add `GET /api/serviceaccounts/:serviceAccountId/workload-identity/exchanges` (newest first, up to 500) and `GET .../exchanges/:exchangeId` in `pkg/services/serviceaccounts/api/workloadidentity.go` and register them in `api.go`; `serviceaccounts:read` required (FR-031)
- [X] T055 [P] [US6] Frontend (separate PR): add the Exchanges tab to `public/app/features/serviceaccounts/ServiceAccountPage.tsx` with the history table in `public/app/features/serviceaccounts/components/WorkloadIdentity/ExchangeHistory.tsx` (time, policy, outcome, reason, claims, presented token; issued token ID, role and expiry for successes)
- [X] T056 [P] [US6] Frontend (separate PR): add the policy check panel in `public/app/features/serviceaccounts/components/WorkloadIdentity/PolicyCheck.tsx`, reachable from a failed history row, showing condition results and the mapped role, with Jest tests in `PolicyCheck.test.tsx`

**Checkpoint**: Managers can answer "which pipeline run did this?" and test policies without issuing tokens.

---

## Phase 9: User Story 7 - GitLab pipelines post annotations for every job on a self-managed GitLab (Priority: P3)

**Goal**: A self-managed GitLab policy with no conditions accepts every token from that GitLab issuer, and only from that issuer.

**Independent Test**: Create a self-managed GitLab policy with no conditions; tokens from two projects on that GitLab both succeed; a token from a different issuer is refused.

### Tests for User Story 7

- [X] T057 [P] [US7] Create `pkg/services/serviceaccounts/workloadidentity/exchange_gitlab_test.go`: a policy with no conditions for `https://gitlab.halvorsen.internal` accepts tokens from two different projects; a token from another issuer is refused without an issuer fetch

### Implementation for User Story 7

- [X] T058 [US7] Accept zero conditions in `pkg/services/serviceaccounts/workloadidentity/service.go` and `policy.go` (FR-005; `Trust policy.conditions`), and map the `gitlab_self_managed` preset to the GitLab's own issuer address (`Trust policy.issuer`) with discovery from its published metadata (FR-014)
- [X] T059 [P] [US7] Frontend (separate PR): add the self-managed GitLab preset with an explicit "no conditions" option to `PolicyForm.tsx`, with a Jest test in `PolicyForm.test.tsx`

**Checkpoint**: All seven user stories are implemented.

---

## Final Phase: Polish & Cross-Cutting Concerns

**Purpose**: Cross-cutting checks, documentation, database matrix, and release readiness

- [X] T060 Review `pkg/services/serviceaccounts/workloadidentity/metrics.go` against `contribute/backend/instrumentation.md`: registration, duplicate registration, bounded label cardinality, and name stability
- [X] T061 Add the Enterprise audit extension point for successful exchanges and policy changes (FR-029) in `pkg/services/serviceaccounts/workloadidentity/service.go`; a no-op in OSS builds
- [X] T062 [P] Write docs under `docs/sources/` for trust policy setup, a GitHub Actions example, failure messages, limits and the feature toggle, following `docs/AGENTS.md`
- [X] T063 Run `make gen-go` and `make gen-feature-toggles` and confirm no diff; run `make lint-go`; confirm no comments with links in the new files (AGENTS.md)
- [X] T064 Run `make devenv sources=postgres_tests,mysql_tests` then `make test-go-integration-postgres` and the MySQL equivalent for the migration and `TestIntegrationWorkloadIdentity*` tests
- [X] T065 Run quickstart.md Scenarios 1 to 6 against a local instance and record the results in the PR description
- [X] T066 Confirm `git diff --stat` shows no changes under `pkg/storage/unified/` and no new accesscontrol actions (research R6, AGENTS.md)
- [X] T067 Frontend (separate PR): run `pnpm lint`, `pnpm typecheck` and `pnpm exec jest --no-watch public/app/features/serviceaccounts/` and the Playwright trust policy and exchange history specs under `e2e/` (`pnpm e2e:playwright`)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational. US1 is the MVP. US3, US4, US5 and US6 extend the exchange flow that US1 builds, so they start after US1's exchange (T024) lands. US2 (management) and US7 need only Foundational plus the exchange path
- **Polish (Final Phase)**: Depends on the stories you ship

### User Story Dependencies

- **US1 (P1)**: Starts after Foundational. No story dependencies
- **US2 (P1)**: Starts after Foundational. Uses the exchange path only for T031 and T028 tests
- **US3 (P1)**: Depends on US1 (T024 exchange flow) for T037
- **US4 (P2)**: Depends on US1 (T024)
- **US5 (P2)**: Depends on US1 (T024) and Foundational `issuerkeys.go` (T010)
- **US6 (P2)**: Depends on US1 (T024) for recording exchanges (T051)
- **US7 (P3)**: Depends on US1 (T024); zero-condition policies are a validation change only

### Within Each User Story

- Tests are written first and fail before their implementation
- Store and policy model before service; service before exchange; exchange before handler
- Backend tasks land in the backend PR; Frontend (separate PR) tasks follow the API contract
- Story complete before the next priority starts

### Parallel Opportunities

- Setup: T002 runs alongside T001
- Foundational: T006, T007, T008, T010, T011, T012, T013, T014, T015 touch different files and can run in parallel after T004 and T005
- US1 tests T018, T019 and T020 run in parallel
- Stories US2, US5, US6 and US7 can be staffed in parallel once US1's exchange lands
- Frontend tasks run in parallel with backend tasks once the API contract is stable

---

## Parallel Example: User Story 1

```bash
# Launch the US1 tests together:
Task: "T018 exchange_test.go: GitHub success, other repo refused, lifetime cap"
Task: "T019 authn clients workload_identity_test.go: glwi_ bearer, org boundary"
Task: "T020 exchange_integration_test.go: quickstart Scenario 1"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: run quickstart Scenario 1 with a GitHub-style token against a test issuer
5. Demo if ready

### Incremental Delivery

1. Setup + Foundational: foundation ready
2. US1: GitHub exchange works (MVP)
3. US2 and US3: managers self-serve policies; authors can read failures
4. US4 and US5: role mapping and Kubernetes or private clusters
5. US6: history and policy check
6. US7 and Polish: GitLab shortcut, docs, database matrix, release readiness

---

## Notes

- Tasks T001 to T067 are in execution order; IDs are sequential
- Story-to-priority mapping follows spec.md: P1 = US1, US2, US3; P2 = US4, US5, US6; P3 = US7
- **Decisions taken without a reviewer** (recorded here per the planning step's research.md):
  - Tests are included even though the spec does not request TDD, because AGENTS.md and plan.md require them
  - The org switch (FR-027) sits in Foundational because it gates every exchange and is not owned by one story
  - Rate limiting is applied in the exchange handler (T025) and implemented in Foundational (T013)
  - When several candidate policies fail, the description names the most specific candidate (T037); the spec does not say which to show
  - Mapped roles are not capped at the service account's own role (T039), matching the spec's current position
  - Refusals with no matching service account are logged, not stored in history (T051), per research spec tension 1
- **Open before the affected work lands** (research.md, plan.md "Open items"): product sign-off on unmatched-exchange history (T051); Access Control review of role mapping raising roles (T039); Access Control review and encryption-at-rest decision for stored identity tokens in `Exchange record.presented_token` (T051, T053); the feature toggle and constitution ratification
- The constitution file is still an unfilled template, so no constitutional gate is checked; AGENTS.md gates are used instead
- Frontend tasks are not part of the backend PR; they follow the API contract and ship separately
- Decisions made during implementation (no reviewer available):
  - Tokens are signed ES256, not RS256 as research R1 says, because `signingkeys.GetOrCreatePrivateKey` only accepts ES256. Confirm before release.
  - Static key set policies keep the token's `iss` as an opaque string and never fetch; symmetric keys are refused in pasted sets.
  - The 30-second refresh throttle covers every refresh, not only unknown key IDs; failed attempts count.
  - Mapped roles are not capped at the service account's own role (open Access Control item).
  - `presented_token` is stored unencrypted in history (open Access Control item; research spec tension 2).
  - Policy routes, the role-preview route and the issuer check live in `WorkloadIdentityAPI.RegisterAPIEndpoints`; the org switch is gated on the `workloadIdentity` toggle and `[workload_identity] enabled`.
  - Enterprise audit goes through an `AuditSink` with an OSS no-op bound in `pkg/server/wireext/oss.go`; Enterprise builds must bind the real sink.
  - Quickstart Scenarios 1 to 6 were verified as automated SQLite tests, not against a live instance (T065). Postgres and MySQL matrix runs passed (T064).
  - The Playwright specs (T067) pass with the sandbox workarounds described in the E2E run; `scripts/grafana-server/custom.ini` enables `workloadIdentity` for the test server.
  - `pkg/services/sqlstore/migrations/testdata/migration_ids.txt` is marked skip-worktree in this checkout; clear it before committing.
- Commit after each task or logical group
