# Tasks: Namespaced Workload Identity Federation

**Input**: Design documents from `/specs/001-workload-identity-federation/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing) and research.md R20 define unit, integration, e2e and benchmark coverage for this feature, so each story carries its tests. AGENTS.md still applies: no tests written only for coverage.

**Organization**: Tasks are grouped by user story (spec.md priorities: US1 P1, US2 P1, US3 P2, US4 P2, US5 P2, US6 P2, US7 P3, US8 P3) so each story can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 to US8)
- Paths are repository-relative to the checkout root
- Generated files (`zz_generated.*`, `generated.pb.go`, generated clients, openapi, swagger, bootstrap testdata, feature-gate lists) are produced by `make update` or `hack/update-featuregates.sh`. Never hand-edit them (AGENTS.md).

## Path Conventions

- Shared verifier code: `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/`
- In-tree wiring (registry, strategy, controller, flags, storage): `pkg/`
- kubectl: `staging/src/k8s.io/kubectl/pkg/`
- Integration and e2e: `test/integration/auth/`, `test/e2e/auth/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Confirm the baseline and the decisions that must land before code.

- [ ] T001 Confirm the baseline is generator-clean: run `make update` on the untouched checkout and confirm it leaves no diff, so later generated-code diffs are attributable to this feature
- [ ] T002 [P] Confirm `github.com/coreos/go-oidc/v3` and `golang.org/x/time/rate` are already listed in `vendor/modules.txt` (plan.md Technical Context expects no new module). If one is missing, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`; never run `go mod tidy`
- [ ] T003 [P] Amend `specs/001-workload-identity-federation/spec.md` FR-037, FR-038 and SC-004 to match research.md R6: signature, `iss`, `aud`, `exp`, `nbf` and `iat` checks run on every federated request, and the verified-identity cache stores only the post-verification mapping result. The plan requires this before implementation (research.md "Action")

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API surface, feature gate, flags, shared claim helpers and storage that every user story depends on. Nothing here authenticates a token yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Register the `WorkloadIdentityFederation` feature gate in `pkg/features/kube_features.go` as alpha, default `false`, target release 1.39 (the next minor after the newest gate table entry, 1.38; research.md Research Inputs). Then run `hack/update-featuregates.sh` to regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`
- [ ] T005 Add the `WorkloadIdentityFederation` and `WorkloadIdentityFederationList` types to `staging/src/k8s.io/api/authentication/v1alpha1/types.go`, with spec (issuer, audiences, subjects, serviceAccountRef, claimMappings, claimValidationRules) and status (conditions, recentSubjects, serviceAccountLastSeenUID, serviceAccountLastSeenTime, issuerLastRefreshTime) shaped per contracts/api.md "Object shape" and data-model.md Federation Spec and Status. Mark `status` as the status subresource. Then run `make update` to regenerate deepcopy, protobuf, swagger, openapi and the typed client, informer and lister under `staging/src/k8s.io/client-go/`
- [ ] T006 Add the internal types in `pkg/apis/authentication/types.go` and register them in `pkg/apis/authentication/register.go` and `pkg/apis/authentication/v1alpha1/register.go`. Run `make update` to regenerate conversion, defaults and validations. Add the served `authentication.k8s.io/v1alpha1` version to the priority list in `cmd/kube-apiserver/app/aggregator.go` (research.md R1, open item 4)
- [ ] T007 Implement federation spec validation in `pkg/apis/authentication/validation/validation.go` (create and update), with messages that name the field and the accepted form (FR-011, contracts/api.md Validation table). Citations, one per constrained field: `data-model.md` `Federation.issuer.url` (https only, not equal to a configured `--service-account-issuer`), `Federation.issuer.discoveryURL`, `Federation.issuer.certificateAuthority` (PEM), `Federation.audiences`, `Federation.subjects` (empty entry rejected, `*` only as last character), `Federation.serviceAccountRef.name` (DNS label), `Federation.serviceAccountRef.namespace` (defaults to metadata.namespace), `Federation.claimMappings.groups` and `Federation.claimMappings.extra` (CEL must compile), `Federation.claimMappings.username` and `Federation.claimMappings.uid` (always rejected, FR-008), `Federation.claimValidationRules` (CEL must compile). Pass the configured service-account issuers into the validator
- [ ] T008 Create the REST storage package `pkg/registry/authentication/workloadidentityfederation/` with `strategy.go` (namespaced; spec changes bump `metadata.generation`; user writes to `/status` are rejected) and `storage.go` (generic registry store, status REST, `rest.ShortNamesProvider` returning `wif`, modeled on `pkg/registry/apps/statefulset/storage/storage.go`). Serve `v1alpha1` `workloadidentityfederations` from `pkg/registry/authentication/rest/storage_authentication.go` only when the gate is enabled
- [ ] T009 [P] Add the three flags in `pkg/kubeapiserver/options/authentication.go`: `--workload-identity-federation-max-per-namespace` (default 50, minimum 1), `--workload-identity-federation-identity-cache-ttl` (default 15m), `--workload-identity-federation-serviceaccount-grace-period` (default 24h, zero allowed). Invalid values fail startup and name the flag and accepted range (contracts/cli-and-flags.md). Plumb the values into the authenticator config in `pkg/kubeapiserver/authenticator/config.go`
- [ ] T010 [P] Extract the claim-mapping and claim-validation helpers used for `groups`, `extra` and `claimValidationRules` out of the private `jwtAuthenticator` code in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/oidc.go` into a new package `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/claims/`. `oidc.go` calls the shared helpers. Username and UID mapping stay in `oidc.go`. The existing OIDC tests must pass unchanged (quickstart.md section 2; R5)

**Checkpoint**: Gate, types, generated code, validation, gated storage, flags and shared claim helpers exist. Federation objects can be created and read; no token is accepted yet.

---

## Phase 3: User Story 1 - Pipeline deploys as a ServiceAccount without a stored secret (Priority: P1) 🎯 MVP

**Goal**: A federation maps a valid ID token from a trusted issuer and subject to one ServiceAccount, and the request authenticates as that ServiceAccount.

**Independent Test**: With the gate on, create a `deployer` ServiceAccount with a RoleBinding in a test namespace and a federation trusting a test issuer for one subject. A token with the matching subject authenticates as `system:serviceaccount:<ns>:deployer`. A token with a different subject is rejected. Listing federations shows spec and status.

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests first and confirm they fail before implementing**

- [ ] T011 [P] [US1] Unit tests for the verifier and authenticator in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator_test.go`: matching subject accepted, non-matching subject rejected, bad signature rejected, expired token rejected, `nbf` and `iat` in the future rejected, 60-second clock skew honored, token from a non-federation issuer falls through
- [ ] T012 [P] [US1] Integration test in `test/integration/auth/workloadidentityfederation_test.go` with a fake HTTPS issuer: matching subject authenticates as `system:serviceaccount:claims-api:deployer` (User Story 1 scenario 1), non-matching subject `repo:vantor/claims-api:ref:refs/heads/feature-x` is refused with no identity (scenario 2), and a list returns spec and status (scenario 3)

### Implementation for User Story 1

- [ ] T013 [P] [US1] Create the issuer registry in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry.go`: one entry per issuer definition (URL, discovery URL, CA bundle hash), one `oidc.RemoteKeySet`, one discovery result, one refresh loop every 10 minutes and on unknown `kid` behind the existing `rateLimitedRoundTripper` (R7, FR-027, FR-030). Key the entry by the SHA-256 of the triple per `data-model.md` `Issuer definition.key`
- [ ] T014 [P] [US1] Create the verifier in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/verifier.go`: signature check against the issuer's current keys, `exp` in the future, `nbf` and `iat` in the past, each with 60 seconds of skew (FR-014). Run the claim validation rules through the shared helpers from T010. Signature verification runs on every request (R6)
- [ ] T015 [P] [US1] Create the audience and subject matchers in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/match.go`: audiences default to `kubernetes.io/workload-identity` when the federation lists none, otherwise at least one must match (FR-004). Subjects match exactly or by `prefix*`, and an empty list accepts any subject (FR-005). Matchers only reject
- [ ] T016 [US1] Create the authenticator in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator.go` implementing the token authenticator interface. It selects candidates by the unverified `iss` matching a federation's issuer URL (FR-012), orders them by `creationTimestamp` then name (FR-013), runs checks in the order of contracts/authentication.md, and rejects a token whose issuer is a service-account issuer of this cluster (FR-018). Inject listers and the registry through the constructor. Do not import `k8s.io/kubernetes` from staging (AGENTS.md)
- [ ] T017 [US1] Create the identity builder in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity.go`: username `system:serviceaccount:<sa-ns>:<sa-name>`, UID of the current ServiceAccount, groups `system:serviceaccounts`, `system:serviceaccounts:<sa-ns>` and `system:authenticated`, extra `authentication.k8s.io/federation` set to `<federation ns>/<federation name>` and `authentication.kubernetes.io/credential-id` set to `JTI=<id>` when the token has a `jti` (FR-015, FR-016, contracts/authentication.md "Resulting identity")
- [ ] T018 [US1] Resolve the referenced ServiceAccount through a lister in `federation/authenticator.go`, defaulting its namespace to the federation namespace (FR-006). Use its current UID for identity (FR-026). Refuse the request when the ServiceAccount is missing (grace handling is added in US6). Citations: `data-model.md` `ServiceAccount reference.namespace`, `ServiceAccount reference.name`, `ServiceAccount reference.uid`
- [ ] T019 [US1] Install the federation authenticator as the last entry of the token authenticator union in `pkg/kubeapiserver/authenticator/config.go`, only when the gate is enabled. It must run after the JWT and webhook authenticators (R4, FR-012, FR-017)
- [ ] T020 [P] [US1] Add the default ClusterRoles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: a write role carrying `rbac.authorization.k8s.io/aggregate-to-admin: "true"` for create, update, patch and delete on `workloadidentityfederations`, and a read role carrying `aggregate-to-view` and `aggregate-to-edit` for get, list and watch. Regenerate bootstrap testdata with `make update` (FR-043, FR-044, R14)
- [ ] T021 [US1] Add `kubectl create workloadidentityfederation` in `staging/src/k8s.io/kubectl/pkg/cmd/create/create_workloadidentityfederation.go` with flags `--issuer` (`github` and `gitlab` expand to the public issuer URLs), `--serviceaccount` (`<name>` or `<namespace>/<name>`), repeatable `--subject` and `--audience`, `--discovery-url` and `--ca-file`. Register it in `staging/src/k8s.io/kubectl/pkg/cmd/create/create.go`. Error messages name the flag and accepted form (contracts/cli-and-flags.md)

**Checkpoint**: A federated token authenticates as the referenced ServiceAccount, and a non-matching subject is refused. User Story 1 is functional and testable on its own. This is the MVP.

---

## Phase 4: User Story 2 - Team sees why its issuer is not working (Priority: P1)

**Goal**: `kubectl describe` shows whether the issuer is reachable, which URL was fetched, the HTTP status or connection error, the first 1 KiB of a bad body, the recent subjects, and both conditions.

**Independent Test**: Create a federation whose discovery URL returns a 302 to a login page. `IssuerReady` is `False`, and its message contains the fetched URL, the status and the start of the body.

### Tests for User Story 2 ⚠️

- [ ] T022 [P] [US2] Unit tests for issuer fetch results in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry_test.go`: non-JSON body, non-2xx status, 302 redirect ending in a login page (final URL recorded), TLS error, and 1 KiB body truncation
- [ ] T023 [P] [US2] Integration test in `test/integration/auth/workloadidentityfederation_status_test.go`: redirect to a non-JSON page leaves `IssuerReady=False` with URL, status and body excerpt (scenario 1); an unreachable host gives `ConnectionFailed` with dial or TLS text (scenario 2); a healthy issuer gives `IssuerReady=True` with the refresh time (scenario 3); the last 20 distinct subjects with last-seen times appear and a refused subject is absent (scenario 4)

### Implementation for User Story 2

- [ ] T024 [US2] Record the fetch result in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry.go`: follow redirects with the default client (FR-028), keep the final URL, HTTP status, and first 1 KiB of the body read through a capped reader, or the connection or TLS error text. Track issuer state `Unfetched`, `Ready` and `Failing`, and keep previously fetched keys usable while `Failing` (data-model.md `Issuer definition`, contracts/authentication.md Failure behavior)
- [ ] T025 [US2] Create the status controller in `pkg/controlplane/controller/workloadidentityfederation/controller.go`, started as a post-start hook and gated by leader election from `pkg/controlplane/controller/leaderelection`. Write `IssuerReady` (reasons `Fetched`, `DiscoveryFailed`, `KeysFailed`, `ConnectionFailed`, `IssuerDisallowed`, with messages per contracts/api.md) to every federation sharing an issuer definition (FR-032). Write through the `/status` subresource (R3, R9). Citations: `data-model.md` `Federation.conditions[type=IssuerReady]`, `Federation.issuerLastRefreshTime`
- [ ] T026 [US2] Add a subject recorder to `federation/authenticator.go` that is called only on successful authentication. Merge into `status.recentSubjects` in the controller: last 20 distinct subjects with last-seen time, refused subjects excluded, at most one write per federation per minute, patch retried on conflict (FR-034, R9). Citations: `data-model.md` `Federation.recentSubjects` (bounded to 20; refused subjects excluded). Known limit from R9: each API server merges only its own observations, and the limit is documented
- [ ] T027 [P] [US2] Add the `kubectl describe` describer for `WorkloadIdentityFederation` in `staging/src/k8s.io/kubectl/pkg/describe/describe.go`: prints spec, `IssuerReady` and `ServiceAccountFound` with reason and message, and `Recent Subjects` with last-seen time, in that order (FR-036, contracts/cli-and-flags.md)
- [ ] T028 [P] [US2] Add the `kubectl get` server-side table columns `NAME`, `ISSUER`, `SERVICEACCOUNT`, `ISSUER-READY`, `AGE` in `pkg/printers/internalversion/printers.go` (contracts/api.md Printing)

**Checkpoint**: A team can diagnose every FR-031 issuer failure type from `kubectl describe` alone (SC-006).

---

## Phase 5: User Story 3 - Central CI platform deploys into product namespaces without cluster rights (Priority: P2)

**Goal**: A federation in `ci-system` can reference `team-a/deployer` only when `team-a` consents through an annotation on the ServiceAccount.

**Independent Test**: Create a federation in `ci-system` referencing `team-a/deployer`. Without consent, `ServiceAccountFound` is `False` with reason `NotConsented` and no token authenticates. After consent, the federation authenticates as `team-a/deployer`. Removing consent refuses access.

### Tests for User Story 3 ⚠️

- [ ] T029 [P] [US3] Unit tests for the consent parser in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/consent_test.go`: a comma list with whitespace is trimmed, `*` is refused, an entry that is not a DNS label is refused, and an absent annotation means no consent
- [ ] T030 [P] [US3] Integration test in `test/integration/auth/workloadidentityfederation_consent_test.go`: no consent gives `ServiceAccountFound=False` with `NotConsented` and no authentication (User Story 3 scenario 1); adding the annotation authenticates as `system:serviceaccount:team-a:deployer` (scenario 2); removing it refuses the next request and updates the condition (scenario 3)

### Implementation for User Story 3

- [ ] T031 [P] [US3] Create the consent parser in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/consent.go` for the annotation `authentication.kubernetes.io/workload-identity-federation-namespaces`. Citations: `data-model.md` `Consent annotation.Key`, `Consent annotation.Value` (comma-separated, trimmed, DNS labels, no `*`), `Consent annotation.Owner`. Same-namespace references are always consented
- [ ] T032 [US3] Validate the annotation on ServiceAccount create and update in `ValidateServiceAccount` in `pkg/apis/core/validation/validation.go`, using the parser from T031. Invalid entries are rejected, not ignored, and the error names the annotation key and the offending entry (contracts/cli-and-flags.md Consent annotation)
- [ ] T033 [US3] Enforce consent in the ServiceAccount reference resolution in `federation/authenticator.go`: a cross-namespace reference authenticates only when the target's annotation lists the federation's namespace (FR-020, FR-021, SC-009). Citations: `data-model.md` `ServiceAccount reference.consented`
- [ ] T034 [US3] Set `ServiceAccountFound` in `pkg/controlplane/controller/workloadidentityfederation/controller.go` to `True` with reason `Found`, or `False` with reason `NotConsented` and the message from contracts/api.md. Re-evaluate when the ServiceAccount's annotations change. Citations: `data-model.md` `Federation.conditions[type=ServiceAccountFound]`

**Checkpoint**: Cross-namespace references work only with explicit consent from the target namespace.

---

## Phase 6: User Story 4 - Cluster-to-cluster deployment from a build cluster's ServiceAccount issuer (Priority: P2)

**Goal**: A federation with an issuer and no subject list accepts any subject from that issuer when the audience matches. A shared public issuer with an empty list gets an admission warning.

**Independent Test**: Use a dedicated test issuer and no subject list. A token from that issuer with any subject and the required audience authenticates as the referenced ServiceAccount. A token lacking the audience is rejected.

### Tests for User Story 4 ⚠️

- [ ] T035 [P] [US4] Integration test in `test/integration/auth/workloadidentityfederation_issuer_test.go`: empty subject list with a dedicated issuer accepts two different subjects with the matching audience (scenario 1), and a token without the federation's audience is rejected (scenario 2)
- [ ] T036 [P] [US4] Unit test for the admission warning in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`: empty subjects with `https://token.actions.githubusercontent.com` or `https://gitlab.com` returns the warning from contracts/api.md, and a dedicated issuer or a non-empty subject list returns none

### Implementation for User Story 4

- [ ] T037 [US4] Add `WarningsOnCreate` to `pkg/registry/authentication/workloadidentityfederation/strategy.go`: when `spec.subjects` is empty and the issuer is one of the public issuers, return `spec.subjects is empty: every workflow from <issuer> is accepted; list subjects to restrict access` (FR-035, R17). The create still succeeds
- [ ] T038 [US4] Confirm in `federation/authenticator.go` that the empty subject list accepts any subject while audience is still enforced (FR-004, FR-005, contracts/authentication.md checks 1 and 2). Add a fix only if T035 fails

**Checkpoint**: Build-cluster issuers work without subject lists, and public issuers warn when subjects are left empty.

---

## Phase 7: User Story 5 - Issuer groups map to Kubernetes groups (Priority: P2)

**Goal**: The `groups` and `extra` claim mappings on a federation add groups and extra values to the identity, using the same helpers as structured authentication.

**Independent Test**: A federation with `claimMappings.groups` using claim `groups` and prefix `oidc:`. A token carrying `["release-managers"]` produces the group `oidc:release-managers` in addition to the ServiceAccount groups.

### Tests for User Story 5 ⚠️

- [ ] T039 [P] [US5] Unit test in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/identity_test.go`: a `groups` claim with prefix `oidc:` maps `["release-managers"]` to `oidc:release-managers`, the `extra` mapping adds its value, and the identity keeps the three ServiceAccount groups
- [ ] T040 [P] [US5] Integration test in `test/integration/auth/workloadidentityfederation_claims_test.go`: the request groups include `oidc:release-managers` alongside the ServiceAccount groups (scenario 1); a federation whose `claimMappings` sets `username` is rejected at create with an error naming `spec.claimMappings.username` (scenario 2)

### Implementation for User Story 5

- [ ] T041 [US5] Use the shared claim helpers from T010 in `federation/identity.go` to map `claimMappings.groups` (with prefix) and `claimMappings.extra` onto the identity. Username and UID are never mapped (FR-007, FR-008, FR-015)

**Checkpoint**: Issuer groups reach the request through the same mapping rules the team already uses.

---

## Phase 8: User Story 6 - Access is revoked quickly and safely across pipeline and cluster changes (Priority: P2)

**Goal**: Deleting a federation or a ServiceAccount stops accepted tokens within 60 seconds, while a ServiceAccount deleted and recreated within the grace window keeps working.

**Independent Test**: Authenticate through a federation, delete it, and confirm the token is refused within 60 seconds. Delete the ServiceAccount with a short grace window and confirm refusal after it expires. Recreate it inside the window and confirm success.

### Tests for User Story 6 ⚠️

- [ ] T042 [P] [US6] Unit tests for the grace state machine in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/serviceaccount_test.go`: Found to Grace to Expired on deletion, recreation with the same UID returns to Found, a new UID is refused against the old identity, and grace `0` expires immediately (data-model.md state machine, FR-022, FR-026)
- [ ] T043 [P] [US6] Integration test in `test/integration/auth/workloadidentityfederation_lifecycle_test.go`: deleting the federation refuses its tokens within 60 seconds (User Story 6 scenario 1); deleting the ServiceAccount refuses tokens after a short grace window with `ServiceAccountFound=False` and `NotFound` (scenario 2); recreating inside the window restores access with `ServiceAccountFound=True` (scenario 3)

### Implementation for User Story 6

- [ ] T044 [US6] Implement the grace logic in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/serviceaccount.go`: `withinGrace` is true while the ServiceAccount exists or `now - serviceAccountLastSeenTime < grace`, and the current UID must equal `serviceAccountLastSeenUID` when the ServiceAccount exists (FR-022, FR-026, R12). Citations: `data-model.md` `ServiceAccount reference.withinGrace`, `ServiceAccount reference.uid`
- [ ] T045 [US6] Persist the grace clock in the controller `pkg/controlplane/controller/workloadidentityfederation/controller.go`: update `status.serviceAccountLastSeenTime` and `status.serviceAccountLastSeenUID` while the ServiceAccount exists, and set `ServiceAccountFound` to `WithinGraceWindow` or `NotFound` with the messages from contracts/api.md (FR-022, FR-033). Citations: `data-model.md` `Federation.serviceAccountLastSeenTime`, `Federation.serviceAccountLastSeenUID`
- [ ] T046 [US6] Add informer handlers in `federation/authenticator.go` for federation update and delete events that evict the federation's entries from the token-result cache. The union's token cache (`tokencache.New` in `pkg/kubeapiserver/authenticator/config.go`, implemented in `staging/src/k8s.io/apiserver/pkg/authentication/token/cache/cached_token_authenticator.go`) keys by token hash, so the authenticator keeps a bounded side index from federation UID to the token-cache keys it produced. The index stores hashes and UIDs only. Add a single-key eviction method to the cache wrapper in the same package. Operator-authenticated cache behavior must not change (FR-017, contracts/authentication.md Revocation, R4)

**Checkpoint**: Revocation takes effect within 60 seconds of deletion, and grace behavior matches FR-022.

---

## Phase 9: User Story 7 - Operator controls the feature and keeps existing trust (Priority: P3)

**Goal**: The gate, per-namespace limit and cache lifetime behave as configured, and operator authenticators keep their identity.

**Independent Test**: With the gate off, the resource is not served and federated tokens are rejected. With it on, an operator-accepted token keeps the same identity whether or not a federation exists for the same issuer. The per-namespace limit rejects creates with the limit message.

### Tests for User Story 7 ⚠️

- [ ] T047 [P] [US7] Integration test in `test/integration/auth/workloadidentityfederation_gate_test.go`: gate off means the resource returns NotFound and a federated-style token is rejected; federation objects stored before the gate was turned off remain and work again when it is re-enabled (Downgrade edge case, scenario 1)
- [ ] T048 [P] [US7] Integration test in `test/integration/auth/workloadidentityfederation_operator_test.go`: an operator-configured authenticator (structured authentication) accepts a token, and the identity is identical with and without a federation for the same issuer (scenario 2, SC-008)
- [ ] T049 [P] [US7] Unit test for the per-namespace limit in `pkg/registry/authentication/workloadidentityfederation/strategy_test.go`: a create at the limit is rejected with the message in contracts/api.md naming the namespace, the count and the flag

### Implementation for User Story 7

- [ ] T050 [US7] Enforce the per-namespace cap in the create path of `pkg/registry/authentication/workloadidentityfederation/strategy.go`, counting through an informer-backed lister and rejecting with the contracts/api.md message. The cap is best-effort under concurrent creates and this is documented (R11). Citations: `data-model.md` `Federation` invariants (per-namespace cap, default 50)
- [ ] T051 [US7] Create the verified-identity mapping cache in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/cache.go`, keyed by `(federation UID, federation generation, issuer key, subject, audience, SHA-256 of payload minus iat, nbf, exp and jti)` with a lifetime from the T009 flag (R6). Citations: `data-model.md` `Verified identity.Key`, `Verified identity.Lifetime`, `Verified identity.Invalidation`. Signature verification is never skipped on a hit, and each hit still checks the token's own expiry. Cache hits and misses are recorded for metrics in T056
- [ ] T052 [US7] Drop mapping-cache entries by federation UID on update and delete in `federation/cache.go` and wire it from the informer handlers in T046 (FR-025)
- [ ] T053 [US7] Confirm the gate-off path in `pkg/kubeapiserver/authenticator/config.go` and `pkg/registry/authentication/rest/storage_authentication.go`: with the gate off, the authenticator is not installed and the resource is not served (FR-001, FR-039)

**Checkpoint**: The operator controls the feature, and operator-configured trust is unchanged.

---

## Phase 10: User Story 8 - Security reviews who authenticated as what (Priority: P3)

**Goal**: Audit events for federated requests name the ServiceAccount as the user and record the federation and credential ID in extra data. Federation writes appear like other object writes.

**Independent Test**: Make one request with a federated token and one with a bound ServiceAccount token for the same ServiceAccount, then compare the audit events.

### Tests for User Story 8 ⚠️

- [ ] T054 [P] [US8] Integration test in `test/integration/auth/workloadidentityfederation_audit_test.go` with an audit policy enabled: the federated request's audit event has the ServiceAccount as user, the `authentication.k8s.io/federation` extra as `<ns>/<name>`, and the credential ID extra (scenario 1); create, update and delete of a federation each produce an audit event (scenario 2, FR-042)

### Implementation for User Story 8

- [ ] T055 [US8] Verify that the extra values from T017 reach the audit event. No code change is expected. If T054 shows the extras missing, fix the place where the authenticated user info is copied into audit events, not the identity itself

**Checkpoint**: A security reviewer can tell from the audit log which federation accepted a request and which token it came from.

---

## Phase 11: Polish & Cross-Cutting Concerns

**Purpose**: Metrics, benchmark, verification and the optional e2e smoke test.

- [ ] T056 [P] Add metrics in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/metrics.go` under `apiserver_authentication_workload_identity_federation_*`: authentication results (`success`, `cache_hit`, `no_match`, `invalid`), issuer fetch results and durations, and the cache entries gauge (FR-041, R18)
- [ ] T057 [P] Add the `testing.B` benchmark in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator_bench_test.go` for the authenticator hot path, with signature verification on (SC-003, R6). Record the result with `-bench=. -benchmem` as in quickstart.md section 5
- [ ] T058 [P] Run the unchanged OIDC tests and the feature unit suites listed in quickstart.md section 2 (`make test WHAT=...`) and confirm they pass
- [ ] T059 Add the alpha e2e smoke test `[Feature:WorkloadIdentityFederation]` in `test/e2e/auth/workloadidentityfederation_test.go` (plan.md; optional in alpha)
- [ ] T060 Run `make update` and `hack/verify-featuregates.sh`. Confirm the generated output is a separate commit, with no hand edits to generated files (quickstart.md sections 1 and 6)
- [ ] T061 Run `make verify`, and walk through quickstart.md sections 3 and 4 against the built binary. Fix any mismatch with contracts/ before marking the feature done

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T003 must land before any implementation.
- **Foundational (Phase 2)**: Depends on Setup. BLOCKS all user stories.
- **User Stories (Phases 3 to 10)**: All depend on Foundational.
  - US1 is the MVP and has no story dependencies.
  - US2 builds on the issuer registry (T013, T024) from US1.
  - US3 extends the reference resolution (T018) and the controller (T025) from US1 and US2.
  - US4 extends the authenticator (T016) from US1.
  - US5 extends the identity builder (T017) from US1.
  - US6 depends on US1 (reference resolution) and US2 (controller).
  - US7's mapping cache (T051) and invalidation (T052) reuse the informer handlers from US6 (T046).
  - US8 depends on US1 identity extras (T017).
- **Polish (Phase 11)**: Depends on the stories it measures (metrics on US1 and US7, benchmark on US1 and US7).

### Within Each User Story

- Tests first, and they must fail before implementation
- Verifier and registry before the authenticator; authenticator before controller status
- Story complete before the next priority

### Shared-File Constraints

- `federation/authenticator.go` is touched by T016, T018, T026, T033, T038, T046. These run in order, not in parallel.
- `pkg/controlplane/controller/workloadidentityfederation/controller.go` is touched by T025, T034, T045. These run in order.
- `pkg/registry/authentication/workloadidentityfederation/strategy.go` is touched by T008, T037, T050. These run in order.
- `pkg/kubeapiserver/authenticator/config.go` is touched by T009, T019, T053.

### Parallel Opportunities

- Setup: T002 and T003 in parallel.
- Foundational: T009 and T010 in parallel, after T004 to T008 (which share the API types).
- US1: T011, T012 (tests) in parallel. T013, T014, T015 in parallel. T020 in parallel with T016 to T019.
- US2: T022, T023 in parallel. T027 and T028 in parallel with each other.
- Each story's tests are marked [P] and can run in parallel.
- Different user stories can be staffed in parallel after Foundational, respecting the shared-file constraints above.

---

## Parallel Example: User Story 1

```bash
# Tests for User Story 1 (write first, confirm they fail):
Task: "T011 Unit tests for verifier and authenticator in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/authenticator_test.go"
Task: "T012 Integration test in test/integration/auth/workloadidentityfederation_test.go"

# Independent implementation files:
Task: "T013 Issuer registry in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/registry.go"
Task: "T014 Verifier in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/verifier.go"
Task: "T015 Audience and subject matchers in staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/federation/match.go"
Task: "T020 Default ClusterRoles in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup (T001 to T003)
2. Complete Phase 2: Foundational (T004 to T010). This blocks all stories
3. Complete Phase 3: User Story 1 (T011 to T021)
4. **STOP and VALIDATE**: a token with the matching subject authenticates as the ServiceAccount, and a non-matching one is refused
5. Enable the gate in a test cluster only; alpha is off by default

### Incremental Delivery

1. Setup + Foundational: API and gate in place
2. US1: core authentication (MVP)
3. US2: issuer diagnostics (both P1 stories are needed before the design partners can self-serve)
4. US3 to US6 (P2): cross-namespace consent, cluster-to-cluster, group mapping, revocation
5. US7 and US8 (P3): operator controls and audit verification
6. Polish: metrics, benchmark, verification

---

## Notes

- **Test decision**: Tests are included because plan.md and research.md R20 define them. If the team wants no test tasks, remove the "Tests for User Story N" blocks; no other task depends on them.
- **Mapping cache placement**: The verified-identity mapping cache (T051 to T052) sits under US7 because the spec attaches its lifetime to the operator controls. It is not a User Story 1 requirement.
- **Audience matching placement**: The audience matcher (T015) is built in US1 because any accepted token must pass it, including the default audience. US4 covers the explicit-list and dedicated-issuer scenarios.
- **FR-037/FR-038 deviation**: Signature verification always runs (research.md R6). T003 amends the spec, and T014 implements the verifier that way.
- **Open items from research.md** that are not implementation tasks: multi-server `recentSubjects` semantics (R9, needs product confirmation), the target gate release (T004 assumes 1.39, pending release team), and the revocation-vs-grace conflict recorded in spec.md Assumptions (the PRD owner must confirm before the KEP).
- Commit guidance from AGENTS.md: generated output in its own commit (T060), and fixes squashed into the commits they correct.
- Commit or stop after each checkpoint to validate the story independently.
