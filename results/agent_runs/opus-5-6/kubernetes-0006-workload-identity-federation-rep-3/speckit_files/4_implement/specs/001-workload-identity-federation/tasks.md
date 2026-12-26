# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's [test strategy](./plan.md#test-strategy) requires them, SC-004 to SC-006 are security-test outcomes, and `AGENTS.md` requires relevant tests. No coverage padding.

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story from spec.md (US1 to US7)
- Paths are relative to the repository root. `FED` below means `plugin/pkg/auth/authenticator/token/federation`.

## Rules for every task

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never edit `zz_generated.*`, `generated.pb.go` or `generated.proto`. Run `make update`. Never run `go mod tidy`.
- Code under `staging/` never imports `k8s.io/kubernetes`.
- `data-model.md` is the only source for field limits and rules. Tasks cite `Entity.field` there and do not repeat the rules.
- Messages must contain the facts fixed in [contracts/api.md](./contracts/api.md#required-error-messages).

## Decisions made while generating tasks

| Topic | Decision |
|---|---|
| Unfinished stories | Each story fails closed on what a later story adds. Until US3, a federation targeting another namespace never authenticates. Until US7, one with `claimMappings` never authenticates. Until US5, Service-shaped hosts and proxied connections are always refused. |
| Status | The controller starts in US1 with `Accepted` and `effectiveAudiences` (FR-008). US2 adds `ServiceAccountFound`; US4 adds `IssuerReady` and recent subjects. |
| Destination rules | All rules for direct connections are in US1, because no fetcher may exist without them. US5 adds only the cluster egress and proxy paths. |
| Namespace limit | Research R11 enforces it in `Create`. Server-side apply creates objects through `Update` with `forceAllowCreate`, which bypasses `Create`, so T033 covers both. |
| Integration tests | One file per story, instead of the plan's single `federation_test.go`, so that stories can be built in parallel. Test names start with `TestWorkloadIdentityFederation`, so the quickstart command still selects them. |

---

## Phase 1: Setup

**Purpose**: Make the gate and API possible

- [X] T001 Check `DefaultKubeBinaryVersion` in `staging/src/k8s.io/component-base/version/base.go`. If it is still `1.38`, rebase onto the upstream 1.39 bump, or carry the bump as a separate first commit to be dropped on rebase (research R14). Run `make update` for the files that depend on it
- [X] T002 Add the `WorkloadIdentityFederation` gate (alpha, 1.39, default off) to the constants and versioned specs in `pkg/features/kube_features.go`, then run `hack/update-featuregates.sh` to refresh `test/compatibility_lifecycle/reference/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, operator policy, shared rules, and storage

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types

- [X] T003 [P] Add `WorkloadIdentityFederation`, its list, spec and status types to `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and register them in `register.go` there. Follow `contracts/api.md`; generate a client with status and set `introduced=1.39`. Canonical field definitions: `data-model.md` `WorkloadIdentityFederation.issuer.url`, `data-model.md` `WorkloadIdentityFederation.issuer.discoveryURL`, `data-model.md` `WorkloadIdentityFederation.issuer.certificateAuthority`, `data-model.md` `WorkloadIdentityFederation.audiences`, `data-model.md` `WorkloadIdentityFederation.subjects`, `data-model.md` `WorkloadIdentityFederation.serviceAccountRef.name`, `data-model.md` `WorkloadIdentityFederation.serviceAccountRef.namespace`, `data-model.md` `WorkloadIdentityFederation.claimValidationRules`, `data-model.md` `WorkloadIdentityFederation.claimMappings.groups`, `data-model.md` `WorkloadIdentityFederation.claimMappings.extra`, `data-model.md` `WorkloadIdentityFederation.effectiveAudiences`, `data-model.md` `WorkloadIdentityFederation.conditions`, `data-model.md` `WorkloadIdentityFederation.recentSubjects`
- [X] T004 [P] Add `AllowedFederations` (protobuf field 5) and its element type to `ServiceAccount` in `staging/src/k8s.io/api/core/v1/types.go`, marked as gated by `WorkloadIdentityFederation`; canonical definition: `data-model.md` `ServiceAccount.allowedFederations`
- [X] T005 [P] Add the internal federation types to `pkg/apis/authentication/types.go` and register them in `pkg/apis/authentication/register.go`
- [X] T006 [P] Add the internal consent field to `ServiceAccount` in `pkg/apis/core/types.go`
- [X] T007 [P] Add `WorkloadIdentityFederationConfiguration` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go`, `register.go`, `v1alpha1/types.go`, `v1alpha1/register.go` and `v1alpha1/defaults.go`, with JSON shape as in `contracts/operator-config.md`. Default the limit per `data-model.md` `WorkloadIdentityFederationConfiguration.maxFederationsPerNamespace` and the ports per `data-model.md` `WorkloadIdentityFederationConfiguration.permittedDestinations`
- [X] T008 Run `make update` to generate deepcopy, conversion, protobuf, client-go, apply configurations, OpenAPI under `api/`, and compatibility data under `staging/src/k8s.io/api/testdata/HEAD/`; fix hand-written source, never the output (depends on T003 to T007)
- [X] T009 [P] Extend `pkg/apis/authentication/fuzzer/fuzzer.go` so federations round-trip, and run the round-trip tests under `pkg/api/testing/` (depends on T008). Outcome: the round-trip tests pass without a custom fuzzer, because no federation field is defaulted or normalized, so the file is unchanged

### Operator policy and shared rules

- [X] T010 [P] Add `ValidateWorkloadIdentityFederationConfiguration` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` with table tests in `validation_test.go`. Rules: `data-model.md` `WorkloadIdentityFederationConfiguration.clusterAudience`, `data-model.md` `WorkloadIdentityFederationConfiguration.maxFederationsPerNamespace`, `data-model.md` `WorkloadIdentityFederationConfiguration.permittedDestinations`, `data-model.md` `WorkloadIdentityFederationConfiguration.groupApprovals`, `data-model.md` `WorkloadIdentityFederationConfiguration.extraApprovals` (depends on T008)
- [X] T011 Add an exported variant of `CompileAndValidateJWTAuthenticator` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go` that validates only issuer, claim rules and extra mappings under a caller-supplied field path, and returns the CEL mapper. It must not require a username mapping or audiences. Existing callers keep their exact behaviour and messages; add tests (depends on T010, same file)
- [X] T012 [P] Add a compiler constructor with a caller-supplied cost limit to `staging/src/k8s.io/apiserver/pkg/authentication/cel/compile.go`. Test in `compile_test.go` that an expression over a 50,000 limit fails at evaluation, and that the default compiler is unchanged (research R12)
- [X] T013 Implement the policy store in `pkg/serviceaccount/federation/policy.go`: strict decoding from file or bytes, an immutable snapshot with a version behind an atomic pointer, change listeners, defaults when no file is set, and an accessor for live operator credentials (JWT issuer and audience pairs, API audiences, own issuers including the legacy one). Test decoding and defaults in `policy_test.go` (depends on T010)
- [X] T014 [P] Implement issuer trust identity in `pkg/serviceaccount/federation/trust.go`: a hash of URL, discovery URL and parsed CA certificates that ignores PEM whitespace and order. Test in `trust_test.go` (depends on T008)
- [X] T015 [P] Implement audience derivation and reservation in `pkg/serviceaccount/federation/audience.go` as pure functions of a snapshot and operator credentials, following `data-model.md` `WorkloadIdentityFederation.audiences` and `data-model.md` `WorkloadIdentityFederationConfiguration.clusterAudience`. Test derived, foreign-derived, API server and operator audiences in `audience_test.go` (depends on T013)
- [X] T016 [P] Implement approval matching in `pkg/serviceaccount/federation/approval.go` on the full issuer trust, claim, prefix and federation namespace, following `data-model.md` `WorkloadIdentityFederationConfiguration.groupApprovals` and `data-model.md` `WorkloadIdentityFederationConfiguration.extraApprovals`. Test in `approval_test.go` that a different discovery URL or CA does not match (depends on T013, T014)
- [X] T017 [P] Implement `Allows(serviceAccount, federationNamespace, federationName)` in `pkg/serviceaccount/federation/consent.go`, following `data-model.md` `ServiceAccount.allowedFederations`. Same namespace needs no consent. Test in `consent_test.go` (depends on T008)

### Validation, storage and flags

- [X] T018 Implement structural federation validation in `pkg/apis/authentication/validation/validation.go`, with the public-issuer table from research R15 and the CEL cost limit from T012. Rules: `data-model.md` `WorkloadIdentityFederation.issuer.url`, `data-model.md` `WorkloadIdentityFederation.issuer.discoveryURL`, `data-model.md` `WorkloadIdentityFederation.issuer.certificateAuthority`, `data-model.md` `WorkloadIdentityFederation.audiences`, `data-model.md` `WorkloadIdentityFederation.subjects`, `data-model.md` `WorkloadIdentityFederation.serviceAccountRef.name`, `data-model.md` `WorkloadIdentityFederation.serviceAccountRef.namespace`, `data-model.md` `WorkloadIdentityFederation.claimValidationRules`, `data-model.md` `WorkloadIdentityFederation.claimMappings.groups`, `data-model.md` `WorkloadIdentityFederation.claimMappings.extra`. Also validate status: `data-model.md` `WorkloadIdentityFederation.effectiveAudiences`, `data-model.md` `WorkloadIdentityFederation.conditions`, `data-model.md` `WorkloadIdentityFederation.recentSubjects` (depends on T011, T012)
- [X] T019 Add table tests for every rule in T018 to `pkg/apis/authentication/validation/validation_test.go`. Include FR-004: `*`, `repo:*` and `repo:vantor*` refused, `repo:vantor/*` accepted, exact values accepted; and issuer host variants in case, port and trailing slash (depends on T018)
- [X] T020 [P] Validate consent entries in `ValidateServiceAccount` in `pkg/apis/core/validation/validation.go` per `data-model.md` `ServiceAccount.allowedFederations`, with tests in `validation_test.go`. Updates that leave an existing value unchanged must not newly fail (depends on T008)
- [X] T021 [P] Drop the consent field in `PrepareForCreate` and `PrepareForUpdate` in `pkg/registry/core/serviceaccount/strategy.go` when the gate is off, unless the old object has it. Test the gate and old-object combinations in `strategy_test.go` (depends on T008)
- [X] T022 Implement the strategy and status strategy in `pkg/registry/authentication/workloadidentityfederation/strategy.go`, constructed with the policy store: generation handling, status and spec isolation, reset fields for server-side apply, and the [validation timing table](./data-model.md#validation-timing). Audience, issuer and approval checks run on create and on spec change only (depends on T015, T016, T018)
- [X] T023 Test T022 in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`: spec edits after an approval is withdrawn fail; metadata, finalizer and status updates succeed; messages do not reveal who reserves an audience (depends on T022)
- [X] T024 Add table columns to `pkg/printers/internalversion/printers.go` per `contracts/kubectl.md` (`READY` from all three conditions, `AUDIENCES` in wide), with tests in `printers_test.go` (depends on T008)
- [X] T025 Implement etcd storage with a `/status` subresource and short name `wif` in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go`, with standard registry tests in `storage_test.go` (depends on T022, T024)
- [X] T026 Serve the resource: add a `v1alpha1` storage map, only when the gate is on, in `pkg/registry/authentication/rest/storage_authentication.go`; carry the policy store in `Extra` in `pkg/controlplane/apiserver/config.go`; pass it in both `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/apis.go`; add the `v1alpha1` encoding override in `pkg/kubeapiserver/default_storage_factory_builder.go` (depends on T013, T025)
- [X] T027 Add `--workload-identity-federation-config` to `pkg/kubeapiserver/options/authentication.go` and build the policy store when options complete in `pkg/controlplane/apiserver/options/options.go`. The flag without the gate, or an invalid file, stops startup with a message naming the fix. Test in `pkg/kubeapiserver/options/authentication_test.go` (depends on T013)

**Checkpoint**: The resource can be stored and validated under policy. Nothing authenticates yet.

---

## Phase 3: User Story 1 - Trust a CI repository for a team ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: A matching CI token runs as the team's ServiceAccount, set up without the operator.

**Independent Test**: With a test issuer, create a federation, present a matching token, and confirm the request has exactly the ServiceAccount's permissions. Wrong branch, forged signature and expired token get `401`.

### Tests for User Story 1

> Write these first. They fail until the implementation tasks are done.

- [X] T028 [P] [US1] Create shared fixtures in `test/integration/auth/federation_helpers_test.go`: a TLS issuer on a non-loopback host address, permitted by CIDR in a policy file, with settable discovery, keys, faults and a request counter; a token signer; and a starter for one or two API servers sharing etcd
- [X] T029 [P] [US1] Write destination tests with a fake resolver and dialer in `FED/issuer/destination_test.go`: IPv4-mapped, NAT64 and 6to4 forms, all metadata addresses in research R8, DNS answers changing between hops, a public control-plane address, a CIDR permit that overlaps an always-refused range, and `ports` limits
- [X] T030 [P] [US1] Write fetcher tests in `FED/issuer/fetcher_test.go`: `https` on every hop, five-redirect limit, size and time limits, exact discovery issuer, unusable keys, and no credentials or cookies sent
- [X] T031 [P] [US1] Write authenticator tests in `FED/authenticator_test.go` for every token check and selection row in the plan's test strategy: forged signature straight after a valid token, `alg: none` and HMAC, wrong key type, missing `exp`, `iat` or `sub`, 60 s skew edges, several audiences, duplicate claims, oversized token, operator-owned and own-issuer tokens, and zero, one or two matches. Include a fuzz target that never panics or accepts an unsigned token
- [X] T032 [P] [US1] Write the story's integration tests in `test/integration/auth/federation_test.go`: acceptance scenarios 1 to 6, `TokenReview` parity, audit annotations, WebSocket bearer tokens, gate off, and `AllAlpha=true` with the API not served (server becomes ready, federation inactive)

### Implementation for User Story 1

- [X] T033 [US1] Enforce the namespace limit in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go`, reading `data-model.md` `WorkloadIdentityFederationConfiguration.maxFederationsPerNamespace` from the current snapshot: take a per-namespace lock, list consistently, then create. Cover both `Create` and object creation through `Update` with `forceAllowCreate` (server-side apply). Return 403 with the limit and count. Test both paths, updates while over the limit, and parallel creates in `storage_test.go`
- [X] T034 [P] [US1] Let `admin` write, and `admin`, `edit` and `view` read federations when the gate is on, with no access to `/status`, in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Regenerate fixtures in `testdata/` with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true` and confirm the gate-off fixtures are unchanged
- [X] T035 [P] [US1] Move the claim-to-CEL helpers (claims value, string-list conversion, rule evaluation, unescaping) from `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` to a new `staging/src/k8s.io/apiserver/pkg/authentication/cel/claims.go`, export what is needed, and use them from `oidc.go`. No behaviour change: existing oidc tests pass unmodified in substance
- [X] T036 [P] [US1] Define typed fetch failures (stage, reason, HTTP status, sanitized media type, redirect host) in `FED/issuer/errors.go`, with reasons matching the `IssuerReady` list in `data-model.md` `WorkloadIdentityFederation.conditions`. `Error()` must not include the wrapped error
- [X] T037 [US1] Implement destination rules for direct connections in `FED/issuer/destination.go`: address classification, permits per `data-model.md` `WorkloadIdentityFederationConfiguration.permittedDestinations`, Service-shaped and single-label names refused before DNS, and the `net.Dialer.ControlContext` check. Take control-plane addresses from an interface; if they are not yet known, refuse the fetch (depends on T036)
- [X] T038 [US1] Implement the fetcher in `FED/issuer/fetcher.go` with the limits in research R7: a new client per refresh, manual redirects, discovery then keys, exact issuer match, and key filtering. Until T072, refuse when a proxy would apply (depends on T037)
- [X] T039 [US1] Implement the key store in `FED/issuer/store.go`: one entry per trust with owners, 10-minute jittered refresh, backoff, rate-limited background refresh on an unknown key ID, 32 global and 2 per-namespace fetch slots, one-hour maximum age, and keys usable only under the destination policy version they were fetched with. Reads never block or do I/O (depends on T014, T038)
- [X] T040 [US1] Test T039 with a fake clock in `FED/issuer/store_test.go`: rotation, a forged-key-ID flood with bounded fetches, stale keys at one hour, a shared trust, and 50 hanging issuers in one namespace not delaying another (depends on T039)
- [X] T041 [P] [US1] Implement the byte-wise exact, prefix and match-all matcher in `FED/subjects.go`, following `data-model.md` `WorkloadIdentityFederation.subjects`, with tests in `subjects_test.go`
- [X] T042 [P] [US1] Implement parsing and time checks in `FED/claims.go`: 32 KiB limit, compact three-part JWS, duplicate-claim rejection, string or array `aud`, and the required claims and skew in `contracts/authentication.md` step 4.4
- [X] T043 [US1] Define `attempts_total`, `duration_seconds`, `issuer_fetch_total`, `issuer_fetch_duration_seconds` and `config_reload_total` in `FED/metrics.go` as in `contracts/authentication.md`, and record fetch metrics from `FED/issuer/store.go` through a callback, so `issuer` does not import its parent (depends on T039)
- [X] T044 [US1] Implement the informer-backed index in `FED/index.go`: compile once per UID and generation, index by issuer and effective audience, register trusts with the key store, rebuild on policy change, and drop objects with a deletion timestamp (depends on T011, T012, T015, T039, T041)
- [X] T045 [US1] Implement the decision procedure in `FED/authenticator.go` as in `contracts/authentication.md`: operator ownership before verification, every candidate checked fully, one signature check per distinct trust, ServiceAccount from the lister only and unusable 60 s after `deletionTimestamp`, exactly one pass. Refuse cross-namespace targets and any `claimMappings`. Build the identity with `ServiceAccountInfo`, write the two reserved extra keys last, and add audit annotations only after success (depends on T035, T042, T043, T044)
- [X] T046 [US1] Store the live operator JWT issuers and audiences in `jwtAuthenticatorWithCancel` in `pkg/kubeapiserver/authenticator/config.go`, so they change atomically with the authenticator on reload, and expose them to the policy store. Place federation in an outer union, last and outside `tokencache`, wrapped as audience-agnostic. Create the bearer and WebSocket authenticators even if federation is the only token authenticator. Test order, cache position and reload in `config_test.go` in that directory (depends on T045)
- [X] T047 [US1] Add `FED/runtime.go`, which owns the index, key store and background loops, and wire it in `BuildGenericConfig` in `pkg/controlplane/apiserver/config.go` and `ApplyTo` in `pkg/kubeapiserver/options/authentication.go`. Build it and its informers only if the gate is on and `authentication.k8s.io/v1alpha1` is served in the merged resource config; otherwise log a warning. Start loops from a post-start hook that returns at once (depends on T026, T027, T046)
- [X] T048 [US1] Supply control-plane addresses to T037 from `pkg/controlplane/apiserver/config.go`: host interfaces, advertised address, etcd endpoints, and a filtered informer on the `default/kubernetes` EndpointSlices. Pass Service CIDRs from `cmd/kube-apiserver/app/options/completion.go` (depends on T047)
- [X] T049 [US1] Create the status controller in `pkg/controlplane/controller/workloadidentityfederation/controller.go`, writing `Accepted` with the reasons in `data-model.md` `WorkloadIdentityFederation.conditions` and the audiences in `data-model.md` `WorkloadIdentityFederation.effectiveAudiences`. Write only on change and re-evaluate on policy change. All status writes go through one shared limiter per federation. Test in `controller_test.go` (depends on T015, T016)
- [X] T050 [US1] Add a lease-name parameter to `RunWithLeaderElection` in `pkg/controlplane/controller/leaderelection/run_with_leaderelection.go`, keeping the existing lease name for the caller in `pkg/controlplane/apiserver/server.go`, and update its tests. Run the status controller under its own lease from the T047 hook (depends on T047, T049)
- [X] T051 [P] [US1] Implement `kubectl create workloadidentityfederation` (alias `wif`) in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go`, register it in `create.go`, and test in `create_workloadidentityfederation_test.go`: `github` and `gitlab` expansion, commas in subjects, `[NAMESPACE:]NAME`, missing flags, dry run (`contracts/kubectl.md`)
- [X] T052 [P] [US1] Add federations to the etcd storage test in `test/integration/etcd/data.go`, stored as `v1alpha1`
- [X] T053 [US1] Add benchmarks and a paced load test in `FED/benchmark_test.go`: RS256 and ES256, 10,000 federations, distinct tokens, 1,000 requests/s, reporting p99 of the full path. Record the figures in `specs/001-workload-identity-federation/research.md` under R12. If p99 exceeds 2 ms, stop and use only the signature-check fallback in R3 (depends on T045)

**Checkpoint**: T028 to T032 pass. Same-namespace federation works end to end from a public issuer.

---

## Phase 4: User Story 2 - End access quickly (Priority: P1)

**Goal**: Deleting or narrowing trust ends access on every API server within 60 seconds.

**Independent Test**: With two API servers, authenticate in a loop, delete the federation or ServiceAccount, and time the last success on each.

### Tests for User Story 2

- [X] T054 [P] [US2] Write `test/integration/auth/federation_revocation_test.go` with two API servers: acceptance scenarios 1 to 4, a federation held by a finalizer, and withdrawal of an audience and of a permitted destination through the policy file. Assert under 60 s on each server
- [X] T055 [P] [US2] Write reload tests in `pkg/serviceaccount/federation/reload_test.go`: atomic file replacement, a symlink swap as used by mounted ConfigMaps, the poll fallback, and an invalid file keeping the last good snapshot

### Implementation for User Story 2

- [X] T056 [US2] Implement reload in `pkg/serviceaccount/federation/reload.go` with `filesystem.WatchUntil` and a 10 s poll: swap valid snapshots, keep the last good one on error, log the error, and report results through a callback that feeds `config_reload_total`. Start it from the runtime in `FED/runtime.go`
- [X] T057 [US2] React to snapshot changes in `FED/issuer/store.go`: make keys unusable when destinations change until refetched, refetch at once, and drop keys when a destination is no longer permitted. Test in `store_test.go` (depends on T056)
- [X] T058 [US2] Add the `ServiceAccountFound` condition for the federation's own namespace to `pkg/controlplane/controller/workloadidentityfederation/controller.go`, driven by ServiceAccount events, per `data-model.md` `WorkloadIdentityFederation.conditions`. For another namespace always report `ServiceAccountUnavailable` until US3. Test in `controller_test.go`

**Checkpoint**: US1 and US2 pass. This is the smallest set worth demonstrating.

---

## Phase 5: User Story 3 - Central CI platform deploys into product namespaces (Priority: P2)

**Goal**: A federation can use a ServiceAccount elsewhere only if that ServiceAccount opts in.

**Independent Test**: As admin of only `ci-system`, target `payments/deployer`: fails without consent, works with it, stops when it is withdrawn.

### Tests for User Story 3

- [X] T059 [P] [US3] Write `test/integration/auth/federation_consent_test.go`: acceptance scenarios 1 to 4, a target in `kube-system`, consent by namespace and by name, and a one-namespace admin gaining nothing elsewhere (SC-005)

### Implementation for User Story 3

- [X] T060 [US3] Replace the cross-namespace refusal in `FED/authenticator.go` with the check from `pkg/serviceaccount/federation/consent.go` on every request, enforcing `data-model.md` `ServiceAccount.allowedFederations`. In `authenticator_test.go`, prove that an unconsented federation does not make another's match ambiguous
- [X] T061 [US3] Evaluate consent for foreign targets in `pkg/controlplane/controller/workloadidentityfederation/controller.go`. "Missing" and "not consented" must give the same reason, message and transition time, with no write when moving between them. Test in `controller_test.go`

**Checkpoint**: Central CI works with consent enforced. `claimMappings` is still refused until US7.

---

## Phase 6: User Story 4 - Diagnose a failing issuer (Priority: P2)

**Goal**: A `view` user can name the fault from `kubectl describe wif`, and no response content leaks.

**Independent Test**: Point federations at issuers with each fault and identify every one from `describe` alone.

### Tests for User Story 4

- [X] T062 [P] [US4] Write `test/integration/auth/federation_status_test.go`: acceptance scenarios 1 to 4, every failure category in FR-034, a request counter proving no connection to a refused destination, and recent subjects merged from two API servers
- [X] T063 [P] [US4] Write leak tests in `FED/issuer/errors_test.go`: a canary in the body, headers, certificate, `issuer`, `jwks_uri` and redirect path never appears in messages or captured logs (FR-035)

### Implementation for User Story 4

- [X] T064 [US4] Render `IssuerReady` messages from fixed templates in `FED/issuer/errors.go` as in `contracts/api.md`: configured URL, stage, reason, status and media type, redirect host only, and the time last good keys stop working
- [X] T065 [US4] Write `IssuerReady` from the leader's key store in `pkg/controlplane/controller/workloadidentityfederation/controller.go`, with `Unknown`/`Pending` before the first attempt, per `data-model.md` `WorkloadIdentityFederation.conditions`. Test in `controller_test.go` (depends on T064)
- [X] T066 [US4] Implement the per-server subject recorder in `pkg/controlplane/controller/workloadidentityfederation/subjects.go`: non-blocking intake, at most 20 pending per federation, merge with conflict retry, the T049 limiter, and rewriting a known subject only after 5 minutes (research R10). Limits: `data-model.md` `WorkloadIdentityFederation.recentSubjects`. Test in `subjects_test.go`
- [X] T067 [US4] Send successful subjects from `FED/authenticator.go` to the recorder through an interface, and start the recorder on every API server, not only the leader, from the runtime hook in `pkg/controlplane/apiserver/config.go` (depends on T066)
- [X] T068 [P] [US4] Add the describer to `staging/src/k8s.io/kubectl/pkg/describe/describe.go` with the layout in `contracts/kubectl.md`, escaping control characters in subjects and showing the CA only as set with a count. Test in `describe_test.go`
- [X] T069 [P] [US4] Add a case for the federation extra key to `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami_test.go`; no command change is needed

**Checkpoint**: Every failure category is visible without API server logs.

---

## Phase 7: User Story 5 - Deploy from a build cluster to a runtime cluster (Priority: P2)

**Goal**: Operator-permitted internal issuers work, including through the cluster egress or a proxy.

**Independent Test**: Permit the build cluster's issuer and `jwks_uri` hosts on the runtime cluster and authenticate a projected token.

### Tests for User Story 5

- [X] T070 [P] [US5] Write `test/integration/auth/federation_cluster_test.go` with two separate clusters: acceptance scenarios 1 to 4, including `jwks_uri` on a different host that needs its own permit, and no fetch when it is missing
- [X] T071 [P] [US5] Write path tests in `FED/issuer/egress_test.go`: Service-shaped names use the `Cluster` dialer when configured, unpermitted hosts are refused on proxy and egress paths, a CIDR permit alone is not enough there, IP-literal hosts are still checked, and `NO_PROXY` is honoured

### Implementation for User Story 5

- [X] T072 [US5] Add path selection to `FED/issuer/destination.go` and `FED/issuer/fetcher.go` as in `contracts/operator-config.md`: cluster egress for permitted Service hosts, `HTTPS_PROXY` and `NO_PROXY` for others, and an explicit `host` permit per `data-model.md` `WorkloadIdentityFederationConfiguration.permittedDestinations` whenever the final address is unknown. Replace the refusals from T037 and T038
- [X] T073 [US5] Pass the egress selector lookup from `pkg/controlplane/apiserver/config.go` to `FED/runtime.go` and on to the fetcher (depends on T072)

**Checkpoint**: Internal issuers work only where the operator permits them.

---

## Phase 8: User Story 6 - Reuse one workflow step across clusters (Priority: P3)

**Goal**: The same step works against many clusters, each token only where it was addressed.

**Independent Test**: Run one step template against two clusters, changing only its inputs, and replay each token on the other.

### Tests for User Story 6

- [X] T074 [P] [US6] Write `test/integration/auth/federation_audience_test.go`: acceptance scenarios 1 to 3 with two `clusterAudience` values, shared custom audiences with one and two matches in both creation orders, and a token with several audiences

### Implementation for User Story 6

- [X] T075 [US6] Make ambiguity visible in `FED/authenticator.go`: return the distinct ambiguity error from `contracts/authentication.md`, count `result="ambiguous"`, and log the federation names, rate-limited, without the token or subject. Assert in `authenticator_test.go` that the returned error names no federation

**Checkpoint**: Cross-cluster replay fails, and operators can see ambiguous setups.

---

## Phase 9: User Story 7 - Carry issuer groups into pipeline runs (Priority: P3)

**Goal**: Operator-approved groups and extra values reach the identity; nothing else does.

**Independent Test**: Submit a group mapping without an approval, with one, and with a different discovery URL or CA; compare the identities.

### Tests for User Story 7

- [X] T076 [P] [US7] Write `test/integration/auth/federation_mapping_test.go`: acceptance scenarios 1 to 4, an approval restricted to namespaces, extra key approval, and approval withdrawal within 60 s with `Accepted=False`

### Implementation for User Story 7

- [X] T077 [US7] Implement mapping evaluation in `FED/mappings.go`: group claim as a string or list of strings, prefix added before the `system:` check, failure on any bad value, no distributed-claim resolution, and extra values through the compiled CEL mapper. Follow `data-model.md` `WorkloadIdentityFederation.claimMappings.groups` and `data-model.md` `WorkloadIdentityFederation.claimMappings.extra`. Test in `mappings_test.go` prefix `sys` with value `tem:masters`, `_claim_names` causing no request, and reserved keys
- [X] T078 [US7] Replace the `claimMappings` refusal in `FED/authenticator.go` with a per-request approval check from `pkg/serviceaccount/federation/approval.go` and T077. If any mapping is not approved, the whole federation fails; it never authenticates with fewer groups. Extend `authenticator_test.go` (depends on T077)

**Checkpoint**: All stories work independently.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T079 [P] Add an alpha e2e test in `test/e2e/auth/workload_identity_federation.go` that needs no operator file: API lifecycle, default roles, consent field, and `DestinationNotPermitted` for an in-cluster issuer. Use explicit audiences and tag it with the feature gate
- [X] T080 [P] Test downgrade and disablement in `test/integration/auth/federation_disablement_test.go`: stored federations survive with the gate off, become active when it returns, an existing consent field is kept on unrelated updates, and other authentication is unchanged (SC-010)
- [X] T081 Review every path in `plugin/pkg/auth/authenticator/token/federation/` against SC-004 to SC-006: no network or API call during a request, no token or body in logs at any level, and no tenant value in metric labels. Fix what is found
- [X] T082 Run `make update` and `make verify` from the repository root and fix findings in source, including import aliases in `hack/.import-aliases` if required (depends on all earlier tasks)
- [X] T083 Run all automated checks and scenarios 1 to 8 in `specs/001-workload-identity-federation/quickstart.md`; time scenario 1 against SC-001 (depends on T082)
- [X] T084 Draft the pull request text in `pull-request.md` from `.github/PULL_REQUEST_TEMPLATE.md`: release note (including that stored federations become active on re-enable), documentation input (`TokenReview` client caches, one policy file for all servers, prefer the derived audience, treat federation write access as token creation), the ten departures needing SIG Auth confirmation, API review of `allowedFederations`, AI disclosure, and the reminder in `CONTRIBUTING.md` that the author is responsible for all changes

---

## Dependencies & Execution Order

```text
Setup (T001-T002)
  └─ Foundational (T003-T027)
       └─ US1 (P1, MVP)
            ├─ US2 (P1)
            │    └─ US7 (P3, withdrawal test needs policy reload)
            ├─ US3 (P2, withdrawal needs only US1's informers)
            ├─ US4 (P2)
            ├─ US5 (P2)
            └─ US6 (P3)
                 └─ Polish (after all wanted stories)
```

- US1 blocks every other story, because it contains the authenticator they extend. US3, US4, US5 and US6 do not depend on each other.
- T061 replaces a branch added by T058, so finish US2 before T061 if one person does both.
- Within a story, write tests first, then implement in the order listed unless a task names its dependencies.

### Files shared between stories

| File | Tasks | Rule |
|---|---|---|
| `FED/authenticator.go` | T045, T060, T067, T075, T078 | One at a time |
| `pkg/controlplane/controller/workloadidentityfederation/controller.go` | T049, T058, T061, T065 | One at a time |
| `FED/issuer/{store,fetcher,destination}.go` | T037 to T039, T043, T057, T072 | One at a time |
| `pkg/controlplane/apiserver/config.go` | T026, T047, T048, T067, T073 | One at a time |

### Commit series

Tasks follow stories; commits follow the plan's [delivery order](./plan.md#delivery-order).

| Plan step | Tasks |
|---|---|
| 1 Version | T001 |
| 2 Gate, types, validation | T002 to T006, T008, T009, T011, T012, T018 to T021 |
| 3 Policy | T007, T010, T013 to T017, T027, T055, T056 |
| 4 Registry, roles, printers | T022 to T026, T033, T034, T052 |
| 5 Issuer store | T029, T030, T036 to T040, T057, T063, T072, T064, T071 |
| 6 Authenticator | T031, T035, T041, T042, T044, T045, T053, T060, T075, T077, T078 |
| 7 Wiring, integration | T028, T032, T043, T046 to T048, T054, T059, T070, T073, T074, T076 |
| 8 Status | T049, T050, T058, T061, T062, T065 to T067 |
| 9 kubectl | T051, T068, T069 |
| 10 e2e, release | T079 to T084 |

Each commit must compile and pass `make verify`, so commits that touch types include their own generated output from T008. Shared files such as T011 or T013 may be split between commits.

---

## Parallel Examples

```text
Foundational: T003, T004, T005, T006, T007            then T008
              T009, T010, T012, T014, T017, T020, T021
              T015, T016 after T013
US1 tests:    T028, T029, T030, T031, T032
US1 code:     T034, T035, T036, T041, T042, T051, T052
US2:          T054, T055
US3:          T059 alongside T060
US4:          T062, T063, T068, T069
US5:          T070, T071
US6:          T074 alongside T075
US7:          T076 alongside T077
Polish:       T079, T080
```

After US1, separate developers can take US2, US4 and US5, within the shared-file rules above.

---

## Implementation Strategy

### MVP

1. Complete Setup and Foundational.
2. Complete US1, then stop and run quickstart scenario 1. T053 is a gate: do not continue if SC-003 is missed.
3. Complete US2 before showing it to anyone outside the team. Both are P1, and trust that cannot be withdrawn quickly is not acceptable.

### Incremental delivery

US3, US4 and US5 next, in any order, then US6 and US7. Later stories fail closed until built, so each checkpoint is safe to run in a test cluster.

### Release rule

No released version may contain authentication without consent and policy enforcement (plan steps 2 to 7). Ship US1, US2 and US3 together at least. If US7 is cut, keep the `claimMappings` refusal from T045 and reject such federations on write too, so users are not left with an accepted but unusable object.

---

## Notes

- [P] means different files and no dependency on an incomplete task.
- Squash review fixes into the commits they fix. Commit messages carry no `@mentions`, `fixes #` keywords or `Co-authored-by:`.
