---

description: "Task list for Namespaced Workload Identity Federation"
---

# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec's acceptance scenarios and success criteria (SC-002 to SC-005) are written as test cases, research.md R17 defines the test strategy, and AGENTS.md requires relevant tests. Test tasks inside each story come before its implementation tasks and must fail first.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story the task belongs to (US1–US8)
- Field constraints are not repeated here. Tasks cite the canonical definition as `data-model.md` §N Entity → `field`

## Path Conventions

Kubernetes monorepo layout per plan.md: public API, structured-authn config, OIDC verifier and kubectl in `staging/src/k8s.io/`; registry, authenticator and wiring in `pkg/`; tests in `test/`.

Rules for every task:
- Every new `.go` file carries the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, clientsets, listers, informers, applyconfigurations, OpenAPI or `api/` docs. Run `make update`.
- Never import `k8s.io/kubernetes` from staging. Never run `go mod tidy`; no new dependencies are needed.

## Decisions recorded during task generation

No one was available to answer questions, so these were decided here:

- **D1 Gate location**: The `WorkloadIdentityFederation` gate is declared in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go` and listed in `pkg/features/kube_features.go` under `genericfeatures`, like `StructuredAuthenticationConfigurationEgressSelector`. The plan named only `pkg/features`, but staging validation of the config stanza must read the gate and can't import `pkg/`.
- **D2 Namespace defaulting**: `WorkloadIdentityFederation.spec.serviceAccountRef.namespace` is filled from `metadata.namespace` in the registry strategy's `PrepareForCreate`/`PrepareForUpdate`, not in `v1alpha1/defaults.go`. The namespace usually comes from the request path and isn't known at decode time.
- **D3 Fail-closed increments**: Until US4 lands, the authenticator rejects every cross-namespace ServiceAccount reference. Until US6 lands, validation rejects non-empty `claimMappings`. Until US2 lands, there is no authentication cache. Each later story removes its guard. Partial delivery is never less safe than the full feature.
- **D4 Loopback issuers in tests**: The `allowedCIDRs` override ships in US1 because the integration tests' TLS issuers listen on loopback, which the default policy blocks. US5 adds host-suffix rules, `.svc` egress and reload re-fetch.
- **D5 Test issuer helpers**: Integration tests use `k8s.io/kubernetes/test/utils/oidc` (`TestServer`, handlers). Helpers in `test/integration/apiserver/oidc/*_test.go` can't be imported and are copied only when small.

## Decisions recorded during implementation

No one was available to answer questions during `/speckit-implement`, so these were decided while implementing:

- **I1 Gate version 1.38, not 1.39**: `DefaultKubeBinaryVersion` in this tree is 1.38. A gate introduced at 1.39 would be pre-alpha and couldn't be enabled, so T001 uses `{Version: 1.38, Default: false, PreRelease: Alpha}`, and the types' `+k8s:prerelease-lifecycle-gen:introduced` tag is 1.38.
- **I2 One codegen pass**: The grant types (T065) were added with T004 so that `hack/update-codegen.sh` ran once for both resources.
- **I3 D3 guards skipped**: Claim mappings (T080), the grant check (T069) and the cache (T047/T048) were built directly in their final form, so the interim D3 guards were never added. The tests check the final behaviour.
- **I4 Declarative validation**: The types carry `+k8s:` tags, but the strategy doesn't run declarative validation. The hand-written validation in `pkg/apis/authentication/validation` is authoritative. Both kinds are listed in `test/declarative_validation/coverage-allowlist.yaml`, so the generated coverage tests don't demand declarative parity for an alpha API.
- **I5 Extra fetch reason**: `ConnectionFailed` was added to the closed reason set as the fallback for network errors that aren't refused, timed out, DNS or TLS failures.
- **I6 Host suffixes**: `allowedHostSuffixes` applies to any host, not only `.svc`. A matching host skips the IP check, which is how operators allow an internal issuer whose IPs are private. `.svc`/`.svc.cluster.local` hosts are allowed only by host suffix and go through the egress `Cluster` dialer.
- **I7 No body-derived URLs in JWKS-phase messages**: For JWKS failures the message names the discovery URL from the spec ("jwks_uri advertised by <discoveryURL>"), never the `jwks_uri` value or host taken from the response body. This keeps SC-005 strict.
- **I8 Keep-alives disabled**: The issuer HTTP client disables keep-alives so every request dials, and so passes the destination policy again. A pooled connection would otherwise survive a policy narrowing on reload.
- **I9 Last-observed time in messages**: `Conflicting` and `ClaimMappingValid` keep their last observation time in the message suffix ("; last observed <RFC 3339>"). Every API server can then compute the 10-minute revert from the stored object alone.
- **I10 Wiring**: `BuiltInAuthenticationOptions.ApplyTo` takes the merged `APIResourceConfigSource`. It builds a single `federation.Runtime` only when the gate is on and `workloadidentityfederations` is served, and exposes it through controlplane `Extra`. That feeds the registry (policy, cached lister), the `start-workload-identity-federation` post-start hook and `SetClusterRanges` with the service CIDRs. On a valid config reload the policy holder is replaced; invalid reloads keep the old one.
- **I11 403 checks in storage**: The per-namespace limit and the `serviceaccounts/token` check return the contract's 403 Forbidden errors, so they run in the federation `REST.Create`/`Update` wrapper (`Strategy.AdmitCreate`/`AdmitUpdate`). They don't run in `Validate`, which can only produce 422. The grant check follows the RBAC `policybased` precedent. Both take `authorizer.UnconditionalAuthorizer`.
- **I12 Storage version**: The authentication group prefers v1, which lacks these kinds, so both resources are pinned to `v1alpha1` in `pkg/kubeapiserver/default_storage_factory_builder.go`. `authentication.k8s.io/v1alpha1` was added to `staging/src/k8s.io/api/roundtrip_test.go`, generating compatibility fixtures. That also added fixtures for the existing v1alpha1 `SelfSubjectReview`.
- **I13 Test issuers**: The integration harness uses a small `httptest` TLS issuer instead of `test/utils/oidc` (a change to D5). The US3/US5 scenarios need failure modes (404, HTML redirect, request counting, sentinel bodies) that the mock server doesn't offer.
- **I14 Startup refusal test placement**: "Config stanza refused with the gate off" is tested in `pkg/kubeapiserver/options` (`TestToAuthenticationConfig_WorkloadIdentityFederation`), not by starting a test server. A failed `StartTestServer` leaks goroutines and trips `framework.EtcdMain`'s leak check. `gate_test.go` covers 404 and 401 with the gate off.
- **I15 Second issuer address (T073)**: The US5 test blocks the loopback issuer with `allowedCIDRs: ["::1/128"]`, then reloads with `127.0.0.1/32`. A `127.0.0.2` listener would need its own certificate.
- **I16 Cache returns copies**: The integration tests showed that `WrapAudienceAgnosticToken` sets `Audiences` on the response it receives. The token cache therefore stores and returns copies, otherwise the second TokenReview of a cached token failed.
- **I17 T094 not executed**: The implement step had to leave all changes uncommitted in the working tree, so the six-slice commit split was not done. The slices in plan.md still apply when the author commits.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and package skeletons

- [X] T001 Add the `WorkloadIdentityFederation` gate (`{Version: 1.39, Default: false, PreRelease: Alpha}`, SIG Auth) to `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, list it in `pkg/features/kube_features.go` (versioned specs and dependency map, per D1), and regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh`
- [X] T002 [P] Create package skeletons with `doc.go` and boilerplate: `pkg/kubeapiserver/authenticator/federation/doc.go`, `pkg/kubeapiserver/authenticator/federation/issuer/doc.go`, `pkg/registry/authentication/workloadidentityfederation/doc.go`; add an `OWNERS` file (sig-auth approvers, copied from `pkg/registry/authentication/OWNERS`) in `pkg/kubeapiserver/authenticator/federation/OWNERS`
- [X] T003 [P] Create `test/integration/apiserver/workloadidentityfederation/main_test.go` calling `framework.EtcdMain(m.Run)`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, operator config stanza, policy holder and integration harness that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 [P] Add external types `WorkloadIdentityFederation`, `WorkloadIdentityFederationList`, `WorkloadIdentityFederationSpec`, `FederationIssuer`, `FederatedServiceAccountReference`, `FederationClaimValidationRule`, `FederationClaimMappings`, `FederationPrefixedClaimOrExpression`, `FederationExtraMapping`, `WorkloadIdentityFederationStatus`, `FederationRecentSubject` to `staging/src/k8s.io/api/authentication/v1alpha1/types.go`, exactly as in `contracts/api-authentication-v1alpha1.md`, with full API doc comments, protobuf tags, `+k8s:prerelease-lifecycle-gen:introduced=1.39`, and declarative `+k8s:` tags (research R16) for `data-model.md` §1 WorkloadIdentityFederation → `spec.issuer.url`, `spec.issuer.discoveryURL`, `spec.issuer.certificateAuthority`, `spec.audiences`, `spec.subjects`, `spec.serviceAccountRef.name`, `spec.serviceAccountRef.namespace`, `spec.claimValidationRules`, `spec.claimMappings.groups`, `spec.claimMappings.extra`, `status.conditions`, `status.recentSubjects`, `status.observationsUpdateTime`, `status.issuerConfigurationHash`
- [X] T005 Register `WorkloadIdentityFederation` and `WorkloadIdentityFederationList` in `addKnownTypes` in `staging/src/k8s.io/api/authentication/v1alpha1/register.go` (depends on T004)
- [X] T006 [P] Add the matching internal types to `pkg/apis/authentication/types.go` and register them in `pkg/apis/authentication/register.go`
- [X] T007 [P] Add round-trip fuzz functions for the new types in `pkg/apis/authentication/fuzzer/fuzzer.go` (keep `spec.claimMappings.groups.prefix` pointer nil/non-nil cases and `status.recentSubjects` within `data-model.md` §1 WorkloadIdentityFederation → `status.recentSubjects`)
- [X] T008 [P] Add the `workloadIdentityFederation` stanza types (`WorkloadIdentityFederationConfig`, `WorkloadIdentityFederationNetworkPolicy`, `WorkloadIdentityFederationGroupPrefixGrant`, field `AuthenticationConfiguration.WorkloadIdentityFederation`) to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/types.go` and the served versions `staging/src/k8s.io/apiserver/pkg/apis/apiserver/{v1alpha1,v1beta1,v1}/types.go`, per `contracts/authentication-configuration.md`, for `data-model.md` §3 Operator federation policy → `maxFederationsPerNamespace`, `cacheTTL`, `issuerNetworkPolicy.allowedCIDRs`, `issuerNetworkPolicy.allowedHostSuffixes`, `groupPrefixGrants`
- [X] T009 Add defaulting for `data-model.md` §3 Operator federation policy → `maxFederationsPerNamespace` and `cacheTTL` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/{v1alpha1,v1beta1,v1}/defaults.go` (depends on T008)
- [X] T010 [P] Write failing table tests for stanza validation in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation_test.go`: gate off + stanza present → `Forbidden: requires the WorkloadIdentityFederation feature gate`; out-of-range limit and TTL; bad CIDR; host suffix not lower-case or not starting with `.`/exact host; grant prefix empty, missing trailing `:`, `system:*` or `wif:*`; grant namespace list empty or invalid
- [X] T011 Implement stanza validation inside `ValidateAuthenticationConfiguration` in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`, reading the gate via `utilfeature.DefaultFeatureGate`, for `data-model.md` §3 Operator federation policy → `maxFederationsPerNamespace`, `cacheTTL`, `issuerNetworkPolicy.allowedCIDRs`, `issuerNetworkPolicy.allowedHostSuffixes`, `groupPrefixGrants` (depends on T008, T010)
- [X] T012 Run `make update` to generate deepcopy, conversion, defaults, protobuf, OpenAPI, prerelease-lifecycle, clientset, listers, informers, applyconfigurations, `api/discovery` and `api/openapi-spec` for T004–T011; commit only generator output (depends on T004–T011)
- [X] T013 Implement the operator policy holder in `pkg/kubeapiserver/authenticator/federation/policy.go`: an immutable compiled `Policy` (limit, TTL, parsed CIDRs, host suffixes, `namespace → []prefix` map) built from the internal stanza, defaults applied when the stanza is absent (research R5), held in an `atomic.Pointer[Policy]` with `Load()`/`Store()` and a list of change listeners; covers `data-model.md` §3 Operator federation policy → `maxFederationsPerNamespace`, `cacheTTL`, `issuerNetworkPolicy.allowedCIDRs`, `issuerNetworkPolicy.allowedHostSuffixes`, `groupPrefixGrants`. Unit tests in `pkg/kubeapiserver/authenticator/federation/policy_test.go` (depends on T012)
- [X] T014 Plumb the policy holder through `pkg/kubeapiserver/options/authentication.go` (build from the loaded `AuthenticationConfiguration`; on each successful reload in `updateAuthenticationConfig` call `Store()`; invalid reloads keep the last good policy) and expose it on the authenticator `Config` in `pkg/kubeapiserver/authenticator/config.go` and on the control-plane config in `pkg/controlplane/apiserver/config.go` so the registry can read it (depends on T013)
- [X] T015 Create the integration harness in `test/integration/apiserver/workloadidentityfederation/harness_test.go`: start `kubeapiserverapptesting.StartTestServerOrDie` with `--feature-gates=WorkloadIdentityFederation=true`, `--runtime-config=authentication.k8s.io/v1alpha1=true`, an `--authentication-config` file with a `workloadIdentityFederation` stanza whose `allowedCIDRs` contains `127.0.0.0/8` and `::1/128` (D4), plus helpers to start TLS issuers via `k8s.io/kubernetes/test/utils/oidc` (D5), mint signed/unsigned/expired tokens, rewrite the config file for reload, poll with a measured deadline, and read metrics (depends on T012, T014)

**Checkpoint**: Types generate, the config stanza validates and reloads, the harness starts. Nothing is served or authenticated yet.

---

## Phase 3: User Story 1 - Team trusts its own CI repository for a deployer ServiceAccount (Priority: P1) 🎯 MVP

**Goal**: A namespace admin creates a federation; a token from the trusted issuer and subject authenticates as the same-namespace ServiceAccount with full verification on every request.

**Independent Test**: Create SA + RoleBinding + federation for a test issuer and subject, present a token, confirm the SA identity and RBAC; confirm wrong branch, forged signature, expired token, `edit`-user create and gate-off all fail (spec US1 scenarios 1–6).

### Tests for User Story 1 ⚠️

> Write these first and make sure they fail before implementing.

- [X] T016 [P] [US1] Validation table tests in `pkg/apis/authentication/validation/validation_test.go` for every rule on `data-model.md` §1 WorkloadIdentityFederation → `spec.issuer.url`, `spec.issuer.discoveryURL`, `spec.issuer.certificateAuthority`, `spec.audiences`, `spec.subjects`, `spec.serviceAccountRef.name`, `spec.serviceAccountRef.namespace`, `spec.claimValidationRules`, `status.conditions`, `status.recentSubjects`, `status.issuerConfigurationHash`; assert the exact messages in `contracts/api-authentication-v1alpha1.md` (Error contract) and that non-empty `claimMappings` is rejected (D3 guard)
- [X] T017 [P] [US1] Strategy tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`: status reset on main-resource update, spec ignored on `/status`, `generation` bumps on spec change only, namespace defaulting (D2), subject-delimiter warning text, same-namespace static-overlap warning (research R8), per-namespace limit `Forbidden` message naming `workloadIdentityFederation.maxFederationsPerNamespace` and `--authentication-config`, and the same-namespace `create serviceaccounts/token` authorizer check (research R9) using a fake authorizer and lister
- [X] T018 [P] [US1] OIDC federation-mode tests in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc_test.go`: `exp` required; `exp`, `nbf`, `iat` accepted within 60 s skew and rejected beyond it; `_claim_sources` never fetched (test server counts zero requests); no `jwt_issuer_hash` metrics registered; supplied `KeySet` used synchronously
- [X] T019 [P] [US1] `CompileAndValidateWorkloadIdentityFederationJWT` tests in `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation_test.go`: same claim-validation-rule and CEL errors as `CompileAndValidateJWTAuthenticator`, non-empty `userValidationRules` rejected, issuer equal to the cluster SA issuer accepted
- [X] T020 [P] [US1] Network policy and transport tests in `pkg/kubeapiserver/authenticator/federation/issuer/transport_test.go`: default policy refuses `127.0.0.1`, `::1`, `169.254.169.254`, `10.x`, `172.16.x`, `192.168.x`, IPv4-mapped IPv6 forms and the service CIDR; `allowedCIDRs` re-allows exactly its range; redirect to `http` refused; 11 hops refused; DNS rebinding via a fake resolver refused at dial; body over 512 KiB refused; 10 s timeout; `HTTPS_PROXY` in the environment ignored; custom CA only trusts that CA
- [X] T021 [P] [US1] Key set tests in `pkg/kubeapiserver/authenticator/federation/issuer/keyset_test.go`: verify with cached keys; unknown `kid` triggers one refresh; refreshes beyond `rate.NewLimiter(0.1, 3)` are refused immediately, not queued (mirror the commit `85a87b21f80` test); two issuer configurations with the same `url` but different `discoveryURL` never share keys
- [X] T022 [P] [US1] Authenticator unit tests in `pkg/kubeapiserver/authenticator/federation/authenticator_test.go`: unknown `iss` → `(nil, false, nil)`; subject exact/prefix matching; effective default audience; `TestForgedTokenAfterValidToken` (S1); two accepting federations → failure with `conflict` result (S7); identity shape exactly per `contracts/authentication-behavior.md` with no pod/node extra keys and `credential-id` only when `jti` is set; missing SA → rejection; cross-namespace reference → rejection (D3 guard); metric results `success`, `no_match`, `invalid`, `conflict`
- [X] T023 [P] [US1] Subject matcher tests in `pkg/kubeapiserver/authenticator/federation/subjects_test.go` covering exact, prefix, and the `repo:vantor/claims-api*` vs `repo:vantor/claims-api-evil:...` case
- [X] T024 [P] [US1] Integration tests in `test/integration/apiserver/workloadidentityfederation/us1_test.go` for spec US1 scenarios 1–5 plus: missing `exp`, future `nbf`, TokenReview returns the same user, SelfSubjectReview shows `authentication.k8s.io/federation`, audit event (policy level `Metadata`) carries the SA user and federation extra, and a federated token with `iss` equal to the cluster SA issuer but a foreign key is never accepted by the SA authenticator (FR-018)
- [X] T025 [P] [US1] Gate-off integration test in `test/integration/apiserver/workloadidentityfederation/gate_test.go`: with the gate off the resource returns 404, the config stanza is refused at startup, and a matching token gets 401
- [X] T026 [P] [US1] Add storage-path entries for `workloadidentityfederations` in `test/integration/etcd/data.go` (gated, v1alpha1)

### Implementation for User Story 1

- [X] T027 [US1] Add `CompileAndValidateWorkloadIdentityFederationJWT(compiler, api.JWTAuthenticator, fldPath)` to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/validation/validation.go`, sharing issuer, audience, claim-validation-rule and claim-mapping logic with `CompileAndValidateJWTAuthenticator`, synthesizing `username = {claim: "sub", prefix: ""}`, rejecting `userValidationRules`, empty `disallowedIssuers` (research R2) (makes T019 pass)
- [X] T028 [US1] Add `Options.WorkloadIdentityFederation bool` to `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go`: skip distributed-claims resolution, set `SkipExpiryCheck` and enforce `exp` required plus 60 s skew on `exp`/`nbf`/`iat` from the verified payload, skip `instrumentedAuthenticator` and per-issuer metrics (research R2) (makes T018 pass)
- [X] T029 [US1] Implement `ValidateWorkloadIdentityFederation`, `ValidateWorkloadIdentityFederationUpdate` and `ValidateWorkloadIdentityFederationStatusUpdate` in `pkg/apis/authentication/validation/validation.go` for `data-model.md` §1 WorkloadIdentityFederation → `spec.issuer.url`, `spec.issuer.discoveryURL`, `spec.issuer.certificateAuthority`, `spec.audiences`, `spec.subjects`, `spec.serviceAccountRef.name`, `spec.serviceAccountRef.namespace`, `spec.claimValidationRules`, `status.conditions`, `status.recentSubjects`, `status.issuerConfigurationHash`; compile claim validation rules by converting the spec to an internal `apiserver.JWTAuthenticator` and calling T027; reject any non-empty `spec.claimMappings` with `Forbidden: claim mappings are not supported yet` (D3, removed in T080); return subject-delimiter warnings separately (depends on T027; makes T016 pass)
- [X] T030 [US1] Implement `pkg/registry/authentication/workloadidentityfederation/strategy.go` (namespaced; `PrepareForCreate` clears status and defaults `serviceAccountRef.namespace` per D2; `PrepareForUpdate` keeps status and bumps generation on spec change; status strategy resets spec; `WarningsOnCreate/Update` return subject-delimiter and same-namespace overlap warnings) and the create-time checks: per-namespace count from the federation lister against `data-model.md` §3 Operator federation policy → `maxFederationsPerNamespace` (research R12), and for same-namespace refs an authorizer check for `create serviceaccounts/token` on the referenced SA (research R9) (depends on T029; makes T017 pass)
- [X] T031 [US1] Implement `pkg/registry/authentication/workloadidentityfederation/storage/storage.go` (`REST` with short name `wif`, category none, table convertor placeholder from `printerstorage`, and `StatusREST` for `/status`) (depends on T030)
- [X] T032 [US1] Re-add `v1alpha1Storage` in `pkg/registry/authentication/rest/storage_authentication.go` serving `workloadidentityfederations` and `workloadidentityfederations/status` only when the gate is on; pass the policy holder, authorizer and federation lister into `RESTStorageProvider` from `pkg/controlplane/apiserver/config.go` (alpha group version stays disabled by default; adjust `pkg/kubeapiserver/default_storage_factory_builder.go` only if the resource needs explicit enablement) (depends on T031, T014; makes T026 pass)
- [X] T033 [P] [US1] Add `admin` (all verbs incl. `deletecollection`) and `edit`/`view` (get/list/watch) rules for `workloadidentityfederations` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, gated, no `/status` grant; regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml` via the golden-update flag of `make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy`
- [X] T034 [P] [US1] Implement `pkg/kubeapiserver/authenticator/federation/issuer/netpolicy.go`: always-blocked default set from `data-model.md` §3 (incl. IPv4-mapped forms and `--service-cluster-ip-range`, pod CIDRs when known), `allowedCIDRs` override per `data-model.md` §3 Operator federation policy → `issuerNetworkPolicy.allowedCIDRs` (D4), reading the current `Policy` from T013 on every check
- [X] T035 [US1] Implement `pkg/kubeapiserver/authenticator/federation/issuer/transport.go`: `net.Dialer.Control` checking each connection's resolved IP against netpolicy, TLS 1.2+ with `RootCAs` from `data-model.md` §1 WorkloadIdentityFederation → `spec.issuer.certificateAuthority` or system roots, `Proxy: nil`, 512 KiB body cap, 10 s client timeout, `CheckRedirect` allowing only `https` and ≤ 10 hops, plus an observer round-tripper that records requested URL, final URL, status and content type but never the body (research R3) (depends on T034; makes T020 pass)
- [X] T036 [US1] Implement `pkg/kubeapiserver/authenticator/federation/issuer/keyset.go`: an `oidc.KeySet` over parsed go-jose JWKs with unknown-`kid` refresh through a refuse-not-queue limiter, per `data-model.md` §4 Issuer configuration state → `keySet` and `limiter` (makes T021 pass)
- [X] T037 [US1] Implement `pkg/kubeapiserver/authenticator/federation/issuer/manager.go`: one entry per configuration key, refcounted by federation UID, eager first fetch, discovery (`discoveryURL` or `/.well-known/openid-configuration`; require 2xx, JSON, matching `issuer`, `https` `jwks_uri`) then JWKS, refresh every 10 min with ±10 % jitter, loop stops when unreferenced; raw errors logged at `klog.V(4)` only; for `data-model.md` §4 Issuer configuration state → `key`, `refs`, `keySet`, `lastObservation`, `nextRefresh` (depends on T035, T036)
- [X] T038 [P] [US1] Implement the subject matcher (exact set + prefix list) in `pkg/kubeapiserver/authenticator/federation/subjects.go` for `data-model.md` §1 WorkloadIdentityFederation → `spec.subjects` (makes T023 pass)
- [X] T039 [US1] Implement `pkg/kubeapiserver/authenticator/federation/index.go`: federation informer handlers (add/update/delete) that compile each object into a `compiledFederation` (effective audiences per `data-model.md` §1 WorkloadIdentityFederation → `spec.audiences`, subject matcher, OIDC verifier with `Options{WorkloadIdentityFederation: true, KeySet: <manager key set>}`, resolved SA ref, `generation`), keyed by `issuer.url`, and acquire/release issuer manager entries (depends on T028, T037, T038)
- [X] T040 [US1] Implement `pkg/kubeapiserver/authenticator/federation/metrics.go` with `attempts_total{result}` and `federations` gauge under subsystem `apiserver_authentication_workload_identity_federation`, ALPHA, closed label sets (research R11)
- [X] T041 [US1] Implement `pkg/kubeapiserver/authenticator/federation/authenticator.go` per `contracts/authentication-behavior.md`: untrusted `iss` lookup, unverified `aud`/`sub` prefilter, full verification per candidate with signature memoized per key set within the request, claim validation rules, SA lookup from the SA lister, reject cross-namespace refs (D3, removed in T069), fail on ≥ 2 accepting federations, build the identity (`MakeUsername`, live SA UID, `MakeGroupNames`, `authentication.k8s.io/federation`, `credential-id` from `jti`), non-sensitive aggregated error, record metrics; no cache (D3) (depends on T039, T040; makes T022 pass)
- [X] T042 [US1] Wire the authenticator in `pkg/kubeapiserver/authenticator/config.go` as a separate union member after the cached token union, wrapped with `authenticator.WrapAudienceAgnosticToken(apiAudiences, …)`, also used for the websocket protocol authenticator (research R1); construct it only when the gate is on and `authentication.k8s.io/v1alpha1` is enabled, else log a startup warning (research R14)
- [X] T043 [US1] Start the federation and ServiceAccount informers and the issuer manager from a post-start hook in `pkg/controlplane/apiserver/server.go` using the loopback client, and pass informers through `pkg/kubeapiserver/options/authentication.go` (depends on T042; makes T024, T025 pass)

**Checkpoint**: US1 is fully functional and testable on its own: same-namespace federations authenticate with full verification; no cache, no status, no cross-namespace refs, no claim mappings.

---

## Phase 4: User Story 2 - Revocation within 60 seconds (Priority: P1)

**Goal**: Deleting the federation, the SA, or a subject ends access within 60 s; a recreated SA resumes with its new UID; a token-keyed cache adds speed without weakening any of this; `ServiceAccountFound` reflects reality.

**Independent Test**: Authenticate repeatedly, then delete the federation / delete the SA / remove the subject, and measure time to rejection (spec US2 scenarios 1–4).

### Tests for User Story 2 ⚠️

- [X] T044 [P] [US2] Cache tests in `pkg/kubeapiserver/authenticator/federation/cache_test.go`: key is an HMAC of exact token bytes (a different signature misses); entry expires at `min(insert + cacheTTL, exp)`; hit is discarded when federation UID/generation or SA UID changed; TTL 0 disables caching; LRU cap; `cache_entries`/`cache_hits_total` metrics
- [X] T045 [P] [US2] Status writer tests for state-derived conditions in `pkg/kubeapiserver/authenticator/federation/status_test.go`: writes `ServiceAccountFound` only when the computed value differs from the informer copy; uses `/status` only
- [X] T046 [P] [US2] Integration tests in `test/integration/apiserver/workloadidentityfederation/us2_test.go`: with a cache TTL of 5m, delete federation / delete SA / remove subject while polling → 401 within 60 s (assert measured duration); recreate SA → success with the new UID within 60 s; `ServiceAccountFound` goes False then True

### Implementation for User Story 2

- [X] T047 [US2] Implement `pkg/kubeapiserver/authenticator/federation/cache.go`: `k8s.io/utils/lru` (10 000 entries default), random per-process HMAC key, entry fields per `data-model.md` §6 Authentication cache entry → `key`, `expiresAt`, `deps`, with TTL from `data-model.md` §3 Operator federation policy → `cacheTTL` read on insert; add `cache_entries` and `cache_hits_total` to `metrics.go` (makes T044 pass)
- [X] T048 [US2] Use the cache in `pkg/kubeapiserver/authenticator/federation/authenticator.go`: look up before verification, re-check every dependency against the informers on hit, insert only after a single-federation success, never cache failures or conflicts (depends on T047)
- [X] T049 [US2] Implement the coalescing status writer in `pkg/kubeapiserver/authenticator/federation/status.go` (loopback client as `system:apiserver`, `UpdateStatus` with resourceVersion preconditions, retry on 409) for `data-model.md` §1 WorkloadIdentityFederation → `status.conditions`, starting with `ServiceAccountFound` (`ServiceAccountExists`/`ServiceAccountNotFound`) driven by SA informer add/delete events and federation add/update (research R10) (makes T045 pass)
- [X] T050 [US2] Start the status writer from the post-start hook in `pkg/controlplane/apiserver/server.go` and confirm the index in `pkg/kubeapiserver/authenticator/federation/index.go` recompiles on spec update and drops on delete, releasing issuer manager refs (depends on T049; makes T046 pass)

**Checkpoint**: US1 + US2 together are the shippable P1 increment.

---

## Phase 5: User Story 3 - Team debugs a failing issuer without API server logs (Priority: P2)

**Goal**: `kubectl describe wif` shows classified issuer failures, SA presence, conflicts and recent subjects; no response body bytes ever reach an API object.

**Independent Test**: Federations against an unreachable host, untrusted cert, HTML 200, 404, policy-blocked host and missing SA each show a distinct, actionable message to a `view` user (spec US3 scenarios 1–5).

### Tests for User Story 3 ⚠️

- [X] T051 [P] [US3] Classification tests in `pkg/kubeapiserver/authenticator/federation/issuer/observation_test.go`: one case per reason (`DNSFailure` … `NoUsableKeys`), message format exactly per `contracts/authentication-behavior.md`, and a fuzz test placing a sentinel string in every response body asserting it never appears in any observation or condition message (SC-005)
- [X] T052 [P] [US3] Observation status tests in `pkg/kubeapiserver/authenticator/federation/status_test.go`: `IssuerReady` fan-out to every federation sharing a key; `recentSubjects` merged newest-first, capped at 20, subjects truncated to 512 B; skipped flush when `observationsUpdateTime` is under 60 s old; 409 loser defers; `Conflicting` lists ≤ 5 others then "and N more" and reverts after 10 min quiet
- [X] T053 [P] [US3] Printer tests in `pkg/printers/internalversion/printers_test.go` for the `wif` columns and wide columns in `contracts/kubectl.md`
- [X] T054 [P] [US3] Describer test in `staging/src/k8s.io/kubectl/pkg/describe/describe_test.go` producing the `kubectl describe wif` layout in `contracts/kubectl.md`
- [X] T055 [P] [US3] Integration tests in `test/integration/apiserver/workloadidentityfederation/us3_test.go`: issuers returning 404, HTML 200 behind a redirect, an untrusted cert, an unreachable port, and a policy-blocked address produce `IssuerReady=False` with the right reason and final URL; status JSON contains none of the issuer's body sentinel; a `view` user can read status; recent subjects appear within ~1 min; two accepting federations both show `Conflicting=True` naming each other and `conflict` metric increments

### Implementation for User Story 3

- [X] T056 [US3] Implement `pkg/kubeapiserver/authenticator/federation/issuer/observation.go`: map transport/discovery/JWKS errors to the stable reason set, build messages only from `data-model.md` §4 Issuer configuration state → `lastObservation` fields, include the `DestinationNotPermitted` operator hint and an API server ID hash; add `issuer_fetch_total{result}`, `issuer_fetch_duration_seconds{result}` and `issuer_configurations` to `pkg/kubeapiserver/authenticator/federation/metrics.go` (makes T051 pass)
- [X] T057 [US3] Have `pkg/kubeapiserver/authenticator/federation/issuer/manager.go` publish each observation to listeners, and extend `pkg/kubeapiserver/authenticator/federation/status.go` to write `IssuerReady` and `data-model.md` §1 WorkloadIdentityFederation → `status.issuerConfigurationHash` for every federation referencing the key (depends on T056)
- [X] T058 [US3] Extend `pkg/kubeapiserver/authenticator/federation/status.go` with buffered observations for `data-model.md` §1 WorkloadIdentityFederation → `status.recentSubjects` and `status.observationsUpdateTime`, plus the `Conflicting` condition; record successes and conflicts from `pkg/kubeapiserver/authenticator/federation/authenticator.go` without blocking the request path (makes T052 pass)
- [X] T059 [P] [US3] Add the `WorkloadIdentityFederation` table handler (`ISSUER`, `SERVICE ACCOUNT`, `ISSUER READY`, `SA FOUND`, `AGE`; wide: `AUDIENCES`, `SUBJECTS`) to `pkg/printers/internalversion/printers.go` and use it in `pkg/registry/authentication/workloadidentityfederation/storage/storage.go` (makes T053 pass)
- [X] T060 [P] [US3] Add `WorkloadIdentityFederationDescriber` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` and register it for `authentication.k8s.io/v1alpha1` (makes T054 pass)

**Checkpoint**: US3 works with US1; T055 passes.

---

## Phase 6: User Story 4 - Central CI platform deploys into onboarded product namespaces (Priority: P2)

**Goal**: Cross-namespace ServiceAccount references work only while the target namespace holds a `WorkloadIdentityFederationGrant`, which only credential-holders can create or change.

**Independent Test**: Federation in A → SA in B rejected until B grants it, accepted after, rejected within 60 s of grant removal; `kube-system` refs never work; grant creation without `serviceaccounts/token` is forbidden (spec US4 scenarios 1–5).

### Tests for User Story 4 ⚠️

- [X] T061 [P] [US4] Grant validation tests in `pkg/apis/authentication/validation/validation_test.go` for `data-model.md` §2 WorkloadIdentityFederationGrant → `spec.serviceAccountName` and `spec.federations`
- [X] T062 [P] [US4] Policy-based storage tests in `pkg/registry/authentication/workloadidentityfederationgrant/policybased/storage_test.go`: create/update need `create serviceaccounts/token` for the new SA and, on rename, the old SA; delete needs RBAC only; 403 message per `contracts/api-authentication-v1alpha1.md`
- [X] T063 [P] [US4] Authenticator tests in `pkg/kubeapiserver/authenticator/federation/authenticator_test.go`: cross-namespace ref succeeds only when any grant in the target namespace lists `<fed-ns>/<fed-name>` for that SA; cache hit discarded when the grant's UID or resourceVersion changes
- [X] T064 [P] [US4] Integration tests in `test/integration/apiserver/workloadidentityfederation/us4_test.go` for spec US4 scenarios 1–5 incl. `ServiceAccountAllowed=False` with `GrantNotFound` and removal → 401 within 60 s; add `workloadidentityfederationgrants` storage entries to `test/integration/etcd/data.go`

### Implementation for User Story 4

- [X] T065 [P] [US4] Add `WorkloadIdentityFederationGrant`, `WorkloadIdentityFederationGrantList`, `WorkloadIdentityFederationGrantSpec`, `FederationReference` to `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and `register.go`, and internal types to `pkg/apis/authentication/types.go`/`register.go` and `pkg/apis/authentication/fuzzer/fuzzer.go`, for `data-model.md` §2 WorkloadIdentityFederationGrant → `spec.serviceAccountName`, `spec.federations`; run `make update`
- [X] T066 [US4] Implement `ValidateWorkloadIdentityFederationGrant`/`…Update` in `pkg/apis/authentication/validation/validation.go` for `data-model.md` §2 WorkloadIdentityFederationGrant → `spec.serviceAccountName`, `spec.federations` (depends on T065; makes T061 pass)
- [X] T067 [US4] Implement `pkg/registry/authentication/workloadidentityfederationgrant/strategy.go`, `storage/storage.go` (short name `wifgrant`) and `policybased/storage.go` following `pkg/registry/rbac/rolebinding/policybased/storage.go`, and serve the resource from `v1alpha1Storage` in `pkg/registry/authentication/rest/storage_authentication.go` (depends on T066; makes T062 pass)
- [X] T068 [P] [US4] Add `admin`/`edit`/`view` rules for `workloadidentityfederationgrants` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` and regenerate `testdata/cluster-roles.yaml`
- [X] T069 [US4] Add a grant informer/lister to `pkg/kubeapiserver/authenticator/federation/index.go`; in `pkg/kubeapiserver/authenticator/federation/authenticator.go` replace the D3 cross-namespace guard with the grant check; add `grantUID`/`grantRV` to `data-model.md` §6 Authentication cache entry → `deps` in `cache.go` (if US2 is done) (depends on T067; makes T063 pass)
- [X] T070 [US4] Write `ServiceAccountAllowed` (`SameNamespace`, `GrantFound`, `GrantNotFound` naming the target namespace and needed grant) from `pkg/kubeapiserver/authenticator/federation/status.go` on grant add/update/delete (requires T049 from US2)
- [X] T071 [P] [US4] Add the `wifgrant` table handler (`SERVICE ACCOUNT`, `FEDERATIONS`, `AGE`) in `pkg/printers/internalversion/printers.go` and `WorkloadIdentityFederationGrantDescriber` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go` (makes T064 pass together with T069, T070)

**Checkpoint**: Cross-namespace trust works only with explicit consent.

---

## Phase 7: User Story 5 - Cluster-to-cluster trust (Priority: P2)

**Goal**: The operator allows a private issuer once; a build-cluster Job token authenticates in the runtime cluster; blocked issuers are never contacted; in-cluster `.svc` issuers go through the egress selector.

**Independent Test**: Second issuer on a non-allowed address → zero requests and `DestinationNotPermitted`; allow it in config → `IssuerReady=True` and a Job-style token authenticates; a token without `exp` is rejected (spec US5 scenarios 1–3).

### Tests for User Story 5 ⚠️

- [X] T072 [P] [US5] Unit tests in `pkg/kubeapiserver/authenticator/federation/issuer/netpolicy_test.go` and `transport_test.go`: `.svc`/`.svc.cluster.local` hosts use the egress `Cluster` dialer and are allowed only by `allowedHostSuffixes` (exact host and `.suffix` forms); default policy allows no `.svc` host; narrowing the policy triggers a re-fetch and drops keys
- [X] T073 [P] [US5] Integration test in `test/integration/apiserver/workloadidentityfederation/us5_test.go`: start with a config whose `allowedCIDRs` omits the second issuer's loopback address (use `127.0.0.2` or a dedicated `::1` listener), assert the test server sees 0 requests and `DestinationNotPermitted`; reload config allowing it, assert `IssuerReady=True` and a token with `sub=system:serviceaccount:build:job` authenticates through a `system:serviceaccount:build:*` pattern; a token without `exp` gets 401

### Implementation for User Story 5

- [X] T074 [US5] Add `allowedHostSuffixes` matching for `data-model.md` §3 Operator federation policy → `issuerNetworkPolicy.allowedHostSuffixes` in `pkg/kubeapiserver/authenticator/federation/issuer/netpolicy.go`, and route `.svc`/`.svc.cluster.local` hosts through `egressselector.Lookup(Cluster)` in `transport.go` with the hostname check (research R3)
- [X] T075 [US5] Register a policy-change listener in `pkg/kubeapiserver/authenticator/federation/issuer/manager.go` that re-fetches every configuration immediately when the network policy changes, dropping keys of now-blocked ones (`contracts/authentication-configuration.md` Semantics) (depends on T074; makes T072, T073 pass)

**Checkpoint**: Private issuers work only with an operator allowance.

---

## Phase 8: User Story 6 - Reuse existing group-based RBAC for pipeline runs (Priority: P3)

**Goal**: Group and extra claim mappings with prefixes confined to `wif:<ns>:` or operator-granted prefixes; `system:` groups and reserved extra keys never granted.

**Independent Test**: With and without an `oidc:` grant, static and expression mappings produce groups only under allowed prefixes; `system:masters` never appears; reserved extra keys are rejected (spec US6 scenarios 1–4, SC-004).

### Tests for User Story 6 ⚠️

- [X] T076 [P] [US6] Validation tests in `pkg/apis/authentication/validation/validation_test.go` for `data-model.md` §1 WorkloadIdentityFederation → `spec.claimMappings.groups` and `spec.claimMappings.extra`, incl. `system:` prefix and reserved keys `authentication.k8s.io/federation` and `authentication.kubernetes.io/credential-id`, with the messages in `contracts/api-authentication-v1alpha1.md`
- [X] T077 [P] [US6] Strategy tests in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`: static prefix `oidc:` rejected without a grant and accepted with one for that namespace
- [X] T078 [P] [US6] Group enforcement tests in `pkg/kubeapiserver/authenticator/federation/groups_test.go`: unset/empty prefix → `wif:<ns>:`; expression output outside allowed prefixes or starting with `system:` fails authentication with `invalid`; a grant revoked by reload fails authentication on the next request even for static prefixes
- [X] T079 [P] [US6] Integration tests in `test/integration/apiserver/workloadidentityfederation/us6_test.go` for spec US6 scenarios 1–4 incl. `ClaimMappingValid=False` with `GroupPrefixNotAllowed`/`SystemGroupNotAllowed`

### Implementation for User Story 6

- [X] T080 [US6] Remove the D3 claim-mapping guard and validate `data-model.md` §1 WorkloadIdentityFederation → `spec.claimMappings.groups`, `spec.claimMappings.extra` in `pkg/apis/authentication/validation/validation.go`, compiling mappings via T027 (makes T076 pass)
- [X] T081 [US6] Check static group prefixes against `data-model.md` §3 Operator federation policy → `groupPrefixGrants` for the object's namespace in `pkg/registry/authentication/workloadidentityfederation/strategy.go` (makes T077 pass)
- [X] T082 [US6] Implement `pkg/kubeapiserver/authenticator/federation/groups.go` (auto-prefix, runtime check of every mapped group against the current policy, `system:` refusal per research R13) and call it from `authenticator.go`; include mapped extra in the identity (makes T078 pass)
- [X] T083 [US6] Add the `ClaimMappingValid` condition (`GroupPrefixNotAllowed`, `SystemGroupNotAllowed`, `MappingEvaluationFailed`, reverts after 10 min quiet) to `pkg/kubeapiserver/authenticator/federation/status.go` (requires T058 from US3) (makes T079 pass)

**Checkpoint**: Group mappings can't reach outside the namespace's granted prefixes.

---

## Phase 9: User Story 7 - One workflow step works against every cluster (Priority: P3)

**Goal**: The cluster-independent default audience works across clusters; an explicit `audiences` list replaces the default.

**Independent Test**: The same default-audience token is accepted by two API servers with matching federations; a federation with `audiences: [k8s-prod-eu]` rejects it (spec US7 scenarios 1–2).

### Tests for User Story 7 ⚠️

- [X] T084 [P] [US7] Integration test in `test/integration/apiserver/workloadidentityfederation/us7_test.go`: two test API servers (separate etcd prefixes) with federations leaving `data-model.md` §1 WorkloadIdentityFederation → `spec.audiences` empty both accept one default-audience token; setting `audiences: ["k8s-prod-eu"]` on one makes it reject that token; TokenReview with `spec.audiences` behaves as for `jwt[]` tokens

### Implementation for User Story 7

- [X] T085 [US7] Expose the default audience as an exported constant `WorkloadIdentityFederationDefaultAudience = "kubernetes.io/workload-identity"` in `staging/src/k8s.io/api/authentication/v1alpha1/types.go` and use it in `pkg/kubeapiserver/authenticator/federation/index.go` and the `kubectl describe` "(default)" output in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`; fix any gap T084 exposes

**Checkpoint**: Fleet-wide workflows behave as specified.

---

## Phase 10: User Story 8 - kubectl support (Priority: P3)

**Goal**: `kubectl create workloadidentityfederation` (alias `wif`) builds the same object as the reference YAML.

**Independent Test**: Run the command with `--dry-run=client -o yaml` and compare with the YAML in `contracts/kubectl.md` (spec US8 scenarios 1–2).

### Tests for User Story 8 ⚠️

- [X] T086 [P] [US8] Tests in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation_test.go`: `--issuer=github`/`gitlab` expansion; `http://` and garbage issuers rejected with the contract message; missing `--subject` error with the issuer-specific example; `--service-account=ns/name` sets `serviceAccountRef.namespace`; repeatable `--subject`/`--audience`; output equals the contract YAML

### Implementation for User Story 8

- [X] T087 [US8] Implement `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` following `create_serviceaccount.go` (standard create flags, server-side dry run, field manager, warnings printed via the existing handler) (makes T086 pass)
- [X] T088 [US8] Register the subcommand and alias `wif` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`

**Checkpoint**: All user stories are independently functional.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Performance proof, e2e, verification gates

- [X] T089 [P] Add `BenchmarkAuthenticate` (cold and warm paths, RSA-2048 and ES256, 1 and 5 candidate federations sharing a key set) in `pkg/kubeapiserver/authenticator/federation/authenticator_bench_test.go` for SC-006
- [X] T090 [P] Add the e2e test `test/e2e/auth/workload_identity_federation.go` tagged `[FeatureGate:WorkloadIdentityFederation] [Alpha]`: federate the cluster's own SA issuer served by an in-cluster agnhost issuer allowed via `allowedHostSuffixes`, run a Pod that obtains a projected token for the federation audience, and assert `kubectl auth whoami` output including the federation extra (research R17)
- [X] T091 [P] Add a `kubectl auth whoami` assertion for the federation extra in `test/integration/apiserver/workloadidentityfederation/us1_test.go` via SelfSubjectReview output formatting from `staging/src/k8s.io/kubectl/pkg/cmd/auth/whoami.go` (FR-032)
- [X] T092 Run every command in `specs/001-workload-identity-federation/quickstart.md` sections 1 and 2; fix failures in the owning story's files
- [X] T093 Run `make verify WHAT="codegen openapi-spec api-groups featuregates prerelease-lifecycle-tags import-boss gofmt boilerplate golangci-lint"` and then `make verify`; regenerate with `make update` where needed, never hand-edit generated files
- [X] T094 Split commits along the six delivery slices in `specs/001-workload-identity-federation/plan.md` (API + gate; operator config; OIDC mode; issuer fetching; authenticator + status; kubectl + e2e); commit messages carry no `@mentions` or `fixes #` keywords — *not executed: changes stay uncommitted per the implement instructions (I17)*

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: depends on Setup; blocks every story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (cache and status writer wrap the US1 authenticator)
- **US3 (Phase 5)**: depends on US1; its status work extends T049 from US2
- **US4 (Phase 6)**: depends on US1; T070 needs T049 (US2)
- **US5 (Phase 7)**: depends on US1; its `DestinationNotPermitted` status assertion needs US3
- **US6 (Phase 8)**: depends on US1; T083 needs T058 (US3)
- **US7 (Phase 9)**: depends on US1
- **US8 (Phase 10)**: depends on Foundational types only (client side); its server-side dry-run check needs T032 from US1
- **Polish (Phase 11)**: after the stories being shipped

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─► US2 ─┬─► US3 ─┬─► US6 (status part)
                            │        │        └─► US5 (status assertion)
                            │        └─► US4 (status part)
                            ├─► US7
                            └─► US8 (after T032)
```

Without the status writer, US4, US5 and US6 still enforce correctly (authentication never reads status); only their condition assertions wait.

### Within Each User Story

- Tests first, failing
- Types → validation → registry → runtime (issuer, index, authenticator) → wiring → status
- Codegen (`make update`) after any type change, before code that uses generated clients/listers

### Parallel Opportunities

- T002, T003 in Setup
- T004, T006, T007, T008, T010 in Foundational
- In US1: all tests T016–T026; then T033, T034, T038 alongside the T027→T029→T030→T031→T032 registry chain
- In US3: T051–T055 tests; T059 and T060 alongside T056–T058
- In US4: T061–T064 tests; T068 and T071 alongside T066–T067
- US7 and US8 can run in parallel with US2–US6 once US1 is done

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 together:
Task: "Validation table tests in pkg/apis/authentication/validation/validation_test.go"
Task: "Strategy tests in pkg/registry/authentication/workloadidentityfederation/strategy_test.go"
Task: "OIDC federation-mode tests in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc_test.go"
Task: "Network policy and transport tests in pkg/kubeapiserver/authenticator/federation/issuer/transport_test.go"
Task: "Key set tests in pkg/kubeapiserver/authenticator/federation/issuer/keyset_test.go"
Task: "Authenticator unit tests in pkg/kubeapiserver/authenticator/federation/authenticator_test.go"

# Independent implementation files:
Task: "RBAC rules in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
Task: "Network policy in pkg/kubeapiserver/authenticator/federation/issuer/netpolicy.go"
Task: "Subject matcher in pkg/kubeapiserver/authenticator/federation/subjects.go"
```

## Parallel Example: User Story 3

```bash
Task: "Classification tests in pkg/kubeapiserver/authenticator/federation/issuer/observation_test.go"
Task: "Printer tests in pkg/printers/internalversion/printers_test.go"
Task: "Describer test in staging/src/k8s.io/kubectl/pkg/describe/describe_test.go"
```

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Phase 1 Setup, Phase 2 Foundational
2. Phase 3 US1 → validate with T024/T025
3. Phase 4 US2 → validate with T046. The spec ties revocation to Story 1 ("must ship with Story 1"), so US1 alone is a demo, US1 + US2 is the MVP.

### Incremental Delivery

1. Foundation → US1 → US2: shippable alpha core
2. US3: debuggability (status, describe, printers)
3. US4: cross-namespace grants
4. US5: private issuers
5. US6, US7, US8: mappings, fleet audience proof, kubectl

Each step keeps the D3 guarantees: anything not yet implemented fails closed.

### Parallel Team Strategy

After US1: one developer on US2 → US3 (status chain), one on US4, one on US5 + US7, one on US8. US6 joins after US3.

---

## Notes

- [P] tasks = different files, no dependencies on incomplete tasks
- [Story] label maps the task to its user story
- Constrained fields are cited, not restated; `data-model.md` is canonical
- The KEP and API review (plan gate G9) happen outside this repository
- The human author is responsible for all submitted changes; see `CONTRIBUTING.md`, and disclose AI use in the PR
