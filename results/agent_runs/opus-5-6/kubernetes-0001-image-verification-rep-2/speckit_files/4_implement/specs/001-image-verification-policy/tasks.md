---

description: "Task list for ImageVerificationPolicy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: Included, because the plan's [Testing](plan.md#testing) section and `AGENTS.md` require them. A task that adds a package or file includes its table-driven unit tests in the matching `_test.go`. Integration, fuzz, conformance and benchmark work has its own tasks.

**Organization**: One phase per user story. Stories of equal priority follow the plan's delivery slices.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Different files from its neighbours. Can run in parallel once any dependency listed in the task is done
- **[Story]**: The user story the task serves
- Field constraints are cited as `data-model.md` `Entity.field`. Limits and defaults for those fields are in [contracts/api-v1alpha1.md](contracts/api-v1alpha1.md), which data-model.md designates for them

## Path Conventions

Paths are relative to the repository root.

## Rules for every task

- New `.go` files need the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit generated files. Run `make update` and commit its output separately.
- Until a story lands, API validation rejects the fields that story supports (T011). No accepted policy may be silently ignored.
- A new error path must end as `Failed`. Only the closed list in [research R14](research.md#r14-failure-classification) may become `Unavailable`.

---

## Phase 1: Setup

**Purpose**: Package skeletons and the feature gate

- [X] T001 Add the `ImageVerificationPolicy` feature gate (Alpha, default off, version of the release under development) to `pkg/features/kube_features.go`, then regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh`
- [X] T002 [P] Create `doc.go` and `OWNERS` (SIG Auth approvers, following `plugin/pkg/admission/eventratelimit/apis/eventratelimit/OWNERS`) in `pkg/imageverification/`, `plugin/pkg/admission/imageverification/`, `pkg/apis/imageverification/` and `pkg/registry/imageverification/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, the validation code they share with the plugin, storage, and the test registry. Nothing is served yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Shared library

- [X] T003 [P] Implement reference parsing and normalization, and image pattern validation and matching, in `pkg/imageverification/reference/reference.go` and `pkg/imageverification/reference/pattern.go`. Produce the `data-model.md` "Image reference" entity. Follow [image patterns](contracts/api-v1alpha1.md#image-patterns) and [R5](research.md#r5-reference-normalization-and-patterns). Test shorthand names, upper-case hosts, `:443`, tag plus digest, unparseable input and near-miss hosts
- [X] T004 [P] Implement PEM public key parsing and algorithm checks in `pkg/imageverification/trust/keys.go`, per [R7](research.md#r7-what-counts-as-valid-evidence). Errors must never echo the input, including when it is a private key
- [X] T005 [P] Implement the verification result and typed errors in `pkg/imageverification/result.go`: `data-model.md` `Verification result.outcome`, `Verification result.reason`, `Verification result.digest`, `Verification result.evidence` and `Verification result.access`, with reasons from [contracts/admission.md](contracts/admission.md#reasons). Only a typed "unavailable" error maps to `Unavailable`. Test that the zero value and unknown errors are `Failed`
- [X] T006 [P] Implement the CEL environment, compilation and bounded evaluation in `pkg/imageverification/expression/expression.go`, per [contracts/cel.md](contracts/cel.md) and [R15](research.md#r15-cel), with only `image` and `signatures` declared for now. Test runtime errors, cost overruns, non-boolean results, and that `object`, `request`, `authorizer` and `namespaceObject` do not compile

### API types

- [X] T007 Define the five external kinds in `staging/src/k8s.io/api/imageverification/v1alpha1/{doc,register,types}.go`, with `+groupName=policy.k8s.io`, `+groupGoName=ImageVerification`, and field documentation that states the limits in FR-053. Field shapes, defaults and limits come from [contracts/api-v1alpha1.md](contracts/api-v1alpha1.md). Add the group to `staging/src/k8s.io/api/roundtrip_test.go`
- [X] T008 Define the internal types and wiring in `pkg/apis/imageverification/{register,types}.go`, `pkg/apis/imageverification/install/install.go`, `pkg/apis/imageverification/fuzzer/fuzzer.go` and `pkg/apis/imageverification/v1alpha1/{doc,register,defaults}.go`. Defaults: `data-model.md` `ImageVerificationPolicy.spec.failurePolicy` and `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction` (also on the cluster-level binding)
- [X] T009 Register the group for code generation and round-trip tests in `hack/lib/init.sh`, `hack/.import-aliases`, `pkg/api/testing/install.go`, `pkg/controlplane/import_known_versions.go`, `cmd/kube-controller-manager/app/import_known_versions.go`, `pkg/kubectl/cmd/convert/import_known_versions.go` and `pkg/printers/internalversion/import_known_versions.go`. Add justified entries to `hack/kube-api-linter/exceptions.yaml` only where the linter requires them
- [X] T010 Run `make update` to generate deepcopy, conversion, defaults, protobuf, clients and OpenAPI for `staging/src/k8s.io/api/imageverification/v1alpha1/` and `pkg/apis/imageverification/` (depends on T007 to T009)
- [X] T011 Implement policy validation in `pkg/apis/imageverification/validation/validation.go` using T003, T004 and T006 (depends on T010). Cover:
  - `data-model.md` `ImageVerificationPolicy.spec.images`
  - `data-model.md` `ImageVerificationPolicy.spec.trust`
  - `data-model.md` `ImageVerificationPolicy.spec.validations`
  - `data-model.md` `ImageVerificationPolicy.spec.matchConstraints.namespaceSelector`
  - `data-model.md` `ImageVerificationPolicy.spec.validationActions`
  - `data-model.md` `ImageVerificationPolicy.spec.failurePolicy`
  - Task-specific narrowing: return `Forbidden` ("not supported yet") for `trust.delegatedKeys` and `paramKind` (lifted in T055), `attestations` (lifted in T066) and `trust.keyless` (lifted in T078)
- [X] T012 Implement validation of the other four kinds in `pkg/apis/imageverification/validation/validation.go` (depends on T011, same file). Cover:
  - `data-model.md` `ImageVerificationPolicyBinding.spec.policyName` and `data-model.md` `ImageVerificationPolicyBinding.spec.objectSelector`
  - `data-model.md` `ClusterImageVerificationPolicyBinding.spec.policyName`, `data-model.md` `ClusterImageVerificationPolicyBinding.spec.namespaceSelector` and `data-model.md` `ClusterImageVerificationPolicyBinding.spec.systemNamespaces`
  - `data-model.md` `TrustBundle.spec.keys` and `data-model.md` `ClusterImageTrustBundle.spec.keys`
  - Task-specific narrowing: return `Forbidden` for `paramRef` on both bindings (lifted in T055), and for `sigstoreTrustedRoot` and `rekorURL` (lifted in T078)
- [X] T013 [P] Add declarative validation tests for each kind under `test/declarative_validation/imageverification/`, following `test/declarative_validation/lifecycle/` (depends on T012)

### Storage

- [X] T014 [P] Implement strategy and storage for the policy in `pkg/registry/imageverification/imageverificationpolicy/` with the write-time warning for `Enforce` plus `Ignore` (FR-044). Compile changed expressions with `NewExpressions` and unchanged ones with `StoredExpressions` (depends on T012)
- [X] T015 [P] Implement strategy and storage for the namespaced binding in `pkg/registry/imageverification/imageverificationpolicybinding/` (depends on T012)
- [X] T016 [P] Implement strategy and storage for the cluster-level binding in `pkg/registry/imageverification/clusterimageverificationpolicybinding/` (depends on T012)
- [X] T017 [P] Implement strategy and storage for `TrustBundle` in `pkg/registry/imageverification/trustbundle/` (depends on T012)
- [X] T018 [P] Implement strategy and storage for `ClusterImageTrustBundle` in `pkg/registry/imageverification/clusterimagetrustbundle/` (depends on T012)
- [X] T019 Implement the REST storage provider in `pkg/registry/imageverification/rest/storage_imageverification.go`. With the gate off it serves nothing and logs a warning. Do not add it to the control plane yet; T038 does that (depends on T014 to T018)
- [X] T020 [P] Add table printers for the five kinds in `pkg/printers/internalversion/printers.go`, with tests in `pkg/printers/internalversion/printers_test.go` (depends on T010)
- [X] T021 [P] Add gated rules for the two namespaced kinds in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`, per [Authorization](contracts/api-v1alpha1.md#authorization): `admin` writes, `view`/`edit`/`admin` read, `edit` cannot write. Update `testdata/cluster-roles-featuregates.yaml` in that package, and `policy_test.go` if its role relationship tests need it

### Configuration and test support

- [X] T022 [P] Implement the plugin configuration type and its loading in `plugin/pkg/admission/imageverification/apis/imageverification/` (`install/`, `v1alpha1/`, `validation/`, as in `eventratelimit`) and `plugin/pkg/admission/imageverification/config.go`, per [Plugin configuration](contracts/configuration.md#plugin-configuration). Run `make update`
- [X] T023 [P] Build an in-process TLS OCI registry and key-based signing helpers in `pkg/imageverification/testing/`. The registry supports referrers on or off, cosign tags, bearer and basic auth, redirects, injected delays, status codes and oversized bodies, and counts requests. Unit and integration tests both use it, so it lives here and not under `test/`

**Checkpoint**: Types round-trip, validation works, storage passes its unit tests, and nothing is served

---

## Phase 3: User Story 1 - Require signed images across the cluster (Priority: P1) 🎯 MVP

**Goal**: One policy and one cluster-level binding reject Pods with unsigned images, and namespace owners cannot switch that off

**Independent Test**: Apply a key-based policy and a cluster-level binding. As an ordinary namespace owner, submit Pods with signed, unsigned and wrongly signed images

### Verification library

- [X] T024 [P] [US1] Implement the checked dialer in `pkg/imageverification/registry/dialer.go` and `pkg/imageverification/registry/addresses.go`, per [R9](research.md#r9-registry-client-destinations-and-credentials). Always-blocked ranges, operator allow and deny lists, egress selector support, no proxy environment variables. Connect only to the address that was checked. Test every blocked range, IPv4-mapped and NAT64 forms, and DNS rebinding
- [X] T025 [P] [US1] Implement credential lookup in `pkg/imageverification/registry/credentials.go` with `pkg/credentialprovider`: Pod secrets, ServiceAccount secrets, server file, then anonymous if none match (FR-032). Record the level in `data-model.md` `Verification result.access`
- [X] T026 [US1] Implement the read-only OCI client in `pkg/imageverification/registry/client.go`: manifests, blobs, token service, redirects, `registryCAs`, and the size and redirect limits in [Fixed limits](contracts/configuration.md#fixed-limits). Verify each body against its digest. Classify errors per [R14](research.md#r14-failure-classification). Test that credentials are dropped across hosts and subdomains (depends on T024, T025)
- [X] T027 [US1] Implement evidence discovery in `pkg/imageverification/registry/discovery.go`: referrers API, referrers tag fallback and cosign tags, merged, with the count limits. One unavailable source must not hide valid evidence from another (depends on T026)
- [X] T028 [P] [US1] Implement the DSSE envelope and signature primitives in `pkg/imageverification/sigstore/dsse.go` and `pkg/imageverification/sigstore/signature.go` for the algorithms in [R7](research.md#r7-what-counts-as-valid-evidence)
- [X] T029 [US1] Implement key-based image signature verification in `pkg/imageverification/sigstore/simplesigning.go` and `pkg/imageverification/sigstore/bundle.go`: cosign simple signing, bundle message signatures and the cosign sign DSSE statement. The payload must name the evaluated digest. A signed attestation must not count as an image signature (depends on T028)
- [X] T030 [P] [US1] Add checked-in cosign key-based fixtures, and negative tests for wrong digest, wrong key and altered payload, in `pkg/imageverification/sigstore/testdata/` and `pkg/imageverification/sigstore/keybased_test.go` (depends on T029)
- [X] T031 [P] [US1] Add fuzz targets with seeds for the manifest, simple signing, DSSE and bundle parsers in `pkg/imageverification/sigstore/fuzz_test.go` and `pkg/imageverification/registry/fuzz_test.go` (depends on T027, T029)

### Admission plugin

- [X] T032 [P] [US1] Implement matching in `plugin/pkg/admission/imageverification/matcher.go`, per [When a binding applies to a Pod](data-model.md#when-a-binding-applies-to-a-pod). Produce one evaluation per image, policy and binding. Unparseable references match every selected policy. System namespaces need explicit listing. If the Namespace is not in the informer yet, read it live, so the first Pod in a new namespace is covered. Step 1 (exemption) arrives in T084
- [X] T033 [P] [US1] Implement the decision in `plugin/pkg/admission/imageverification/decision.go`: the full [request decision table](data-model.md#request-decision), 403 responses with causes, plain warnings, and the audit annotation, per [contracts/admission.md](contracts/admission.md). Build client text from reason codes only, and redact when `data-model.md` `Verification result.access` is `Server` (FR-033, FR-034). Test every table row and the redaction
- [X] T034 [US1] Implement evaluation in `plugin/pkg/admission/imageverification/verifier.go`: static checks for all images first, then credentials, evidence, signatures and `validations`. Resolve `ClusterImageTrustBundle` keys. A missing bundle is `ConfigurationError`. Under `Enforce`, a tag-only reference fails without network access; under `Warn` and `Audit` also report `NotDigestPinned` until T044. Bound the call with the configured timeout (depends on T006, T027, T029)
- [X] T035 [US1] Implement the plugin in `plugin/pkg/admission/imageverification/admission.go`: informers, sync check, and collection of new or changed references with `podutil.ContainerPairs` plus image volumes paired by name. Handle create and update of `pods`, `pods/ephemeralcontainers` and `pods/dynamic`. Do nothing with the gate off. Never modify the Pod. Test that label, status and finalizer updates and deletes make no outbound call (depends on T022, T032 to T034)
- [X] T036 [US1] Implement the namespace label guard in `plugin/pkg/admission/imageverification/namespace.go` for `namespaces`, `namespaces/status` and `namespaces/finalize`, per [R12](research.md#r12-protecting-operator-intent-from-namespace-owners). Require `manage` on `imageverificationexemptions.policy.k8s.io` when a label change would stop a cluster-level binding from applying. Compute that from both the binding's selector and the policy's `matchConstraints.namespaceSelector`, since losing either has the same effect (FR-004) (depends on T032, T035)

### Serving and wiring

- [X] T037 [US1] Add `--image-verification-timeout` and `--image-verification-cache-ttl` in `cmd/kube-apiserver/app/options/options.go` and validate them in `cmd/kube-apiserver/app/options/validation.go`, per [Flags](contracts/configuration.md#flags). Pass them and the egress dialer to the plugin through `pkg/kubeapiserver/admission/config.go`, `pkg/kubeapiserver/admission/initializer.go` and `cmd/kube-apiserver/app/server.go`. Add a test-only dialer setter modelled on `SetServiceResolverForTests` (depends on T035)
- [X] T038 [US1] Serve the API: REST provider and disabled-by-default alpha version in `pkg/controlplane/instance.go`, storage versions in `pkg/kubeapiserver/default_storage_factory_builder.go`, group priority in `cmd/kube-apiserver/app/aggregator.go`, storage paths in `test/integration/etcd/data.go`. In `cmd/kube-apiserver/app/server.go`, refuse to start if the gate is on and any of the five resources is not served, naming the `--runtime-config` setting (depends on T019, T037)
- [X] T039 [US1] Register the plugin in `pkg/kubeapiserver/options/plugins.go`: after `ValidatingAdmissionWebhook`, before `ResourceQuota`, on by default. Run `make update`. Merge no earlier than T038 (depends on T036, T038)

### Integration tests

- [X] T040 [US1] Add the API server harness and Story 1 scenarios in `test/integration/imageverification/main_test.go` and `test/integration/imageverification/enforce_test.go`: acceptance scenarios 1 to 7, each image-bearing field and request type, upper-case host, and zero registry requests when no image is in scope. Run as a user with `admin` in the namespace and `update` on the Namespace, including label edits through all three paths (depends on T039)
- [X] T041 [P] [US1] Add gate and startup tests in `test/integration/imageverification/gate_test.go`: admission unchanged with the gate off, stored objects survive disabling and re-enabling, and startup fails without the API served or with invalid flags (FR-051, FR-052) (depends on T039)

**Checkpoint**: Key-based enforcement works end to end. Demonstrable, but not releasable: fairness and fail-open metrics arrive with Story 6

---

## Phase 4: User Story 2 - Roll out a policy safely (Priority: P1)

**Goal**: Observe failures under `Warn` or `Audit`, then switch to `Enforce` with no stale admissions

**Independent Test**: Submit a failing Pod under each action and compare the client response, audit record and metrics

- [X] T042 [P] [US2] Implement the result cache in `plugin/pkg/admission/imageverification/cache.go` with the full key and exclusions in [Verification result](data-model.md#verification-result), per [R11](research.md#r11-cache). Test that changing any single key input misses, that anonymous results are shared, and that credentialed results stay in their namespace
- [X] T043 [P] [US2] Implement the decision, duration and cache metrics in `plugin/pkg/admission/imageverification/metrics.go`, per [Metrics](contracts/admission.md#metrics). Run `hack/update-metrics-documentation-list.sh`
- [X] T044 [US2] Resolve tags under `Warn` and `Audit` in `plugin/pkg/admission/imageverification/verifier.go`, and look up the cache before verifying. Report `notDigestPinned` with the result. Never reuse a tag resolution (FR-013, FR-039) (depends on T042)
- [X] T045 [US2] Extend `plugin/pkg/admission/imageverification/decision.go`: warnings sent once per controller UID per cache lifetime (FR-049), audit truncation that keeps denials and fail-open results (FR-048), the `cached` field, and metric recording. Test truncation at the size limit, and that audit and metrics are never de-duplicated (depends on T043)
- [X] T046 [US2] Add Story 2 scenarios in `test/integration/imageverification/rollout_test.go`: acceptance scenarios 1 to 5, including `Warn` to `Enforce` with a warm cache, and updates to a Pod that already runs a failing image (depends on T044, T045)
- [X] T047 [P] [US2] Add `BenchmarkCachedAdmission` and a benchmark for Pods with no matching image in `plugin/pkg/admission/imageverification/admission_bench_test.go`, reporting p99 against the SC-003 target (depends on T044)

**Checkpoint**: Stories 1 and 2 both work

---

## Phase 5: User Story 6 - Stay available when a registry is not (Priority: P2)

**Goal**: Registry outages follow the policy's failure policy, stay within the time budget, and do not spread to other namespaces

**Independent Test**: Make the registry slow, then unreachable, under each failure policy, while submitting in-scope and unrelated requests

- [X] T048 [P] [US6] Implement the per-request deadline and the three limits in `plugin/pkg/admission/imageverification/limiter.go`, per [R10](research.md#r10-time-budget-concurrency-and-fairness). Key the deadline on the request's `*audit.AuditContext`, and define the fallback when there is none. Test limit order, the waiting limit, release on cancellation, and that repeated admission calls share one deadline
- [X] T049 [US6] Verify images in parallel under the limiter in `plugin/pkg/admission/imageverification/verifier.go`, replacing the per-call timeout from T034. Unfinished images are `Unavailable`; a definite failure on any image still denies (depends on T048)
- [X] T050 [US6] Add the fail-open and in-flight metrics in `plugin/pkg/admission/imageverification/metrics.go`, and record fail-open in `plugin/pkg/admission/imageverification/decision.go`. Run `hack/update-metrics-documentation-list.sh` (depends on T049)
- [X] T051 [US6] Add Story 6 scenarios in `test/integration/imageverification/availability_test.go`: acceptance scenarios 1 to 4, malformed evidence and refused credentials denied under `Ignore`, 20 images on a registry that never responds staying within the limit (SC-004), an update retried by storage staying within one budget, and unrelated requests unaffected during an outage (SC-005) (depends on T050)

**Checkpoint**: With Story 7, this completes the plan's smallest useful release

---

## Phase 6: User Story 3 - Teams bring their own keys (Priority: P2)

**Goal**: A namespace owner supplies and rotates their own keys under a policy that delegates them

**Independent Test**: Give two namespaces different keys under one policy. Each accepts only images signed with its own key

- [X] T052 [P] [US3] Implement parameter lookup in `plugin/pkg/admission/imageverification/params.go`, per [R4](research.md#r4-policy-binding-and-parameter-lookup): `TrustBundle` from informers, ConfigMaps on demand with one consistent read before declaring one missing. Namespaced bindings resolve only in their own namespace; cluster-level bindings use `data-model.md` `ClusterImageVerificationPolicyBinding.spec.paramRef.namespace`. Several selected objects give one evaluation each. Apply `data-model.md` `ClusterImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction` and the same field on the namespaced binding, independently of the failure policy. A policy and binding that disagree about parameters are `ConfigurationError`
- [X] T053 [P] [US3] Declare `params` in `pkg/imageverification/expression/expression.go`, only when `paramKind` is set
- [X] T054 [US3] Resolve delegated keys and bind `params` in `plugin/pkg/admission/imageverification/verifier.go`. Read keys from parameters only when the policy uses `delegatedKeys` (FR-016). Add the parameter kind, UID and resourceVersion to lookups in `plugin/pkg/admission/imageverification/cache.go` (depends on T052, T053)
- [X] T055 [US3] Replace the T011 and T012 rejections with real validation in `pkg/apis/imageverification/validation/validation.go` (depends on T054):
  - `data-model.md` `ImageVerificationPolicy.spec.paramKind`, and the `delegatedKeys` rules under `data-model.md` "Rules across fields" for `ImageVerificationPolicy.spec.trust`
  - `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef.name`, `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef.selector` and `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction`
  - `data-model.md` `ClusterImageVerificationPolicyBinding.spec.paramRef.name`, `data-model.md` `ClusterImageVerificationPolicyBinding.spec.paramRef.selector`, `data-model.md` `ClusterImageVerificationPolicyBinding.spec.paramRef.namespace` and `data-model.md` `ClusterImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction`
- [X] T056 [P] [US3] Warn on write when a cluster-level binding sets `parameterNotFoundAction: Allow` without a parameter namespace, in `pkg/registry/imageverification/clusterimageverificationpolicybinding/strategy.go` (depends on T055)
- [X] T057 [US3] Update declarative validation tests under `test/declarative_validation/imageverification/` for the newly accepted fields (depends on T055)
- [X] T058 [US3] Add Story 3 scenarios in `test/integration/imageverification/delegation_test.go`: acceptance scenarios 1 to 6 with both parameter kinds, the same digest across two namespaces with a warm cache, key rotation effective within a minute (SC-007), and `Deny` for missing parameters under failure policy `Ignore` (depends on T055, T056)

**Checkpoint**: Self-service keys work with tenant isolation

---

## Phase 7: User Story 5 - Require attestations (Priority: P2)

**Goal**: Require attestations signed by the policy's trust source, and assert on their contents

**Independent Test**: Verify images with valid, missing, wrongly signed, wrong-subject and non-matching provenance

- [X] T059 [P] [US5] Implement in-toto statement parsing, with subject digest binding and bounded predicate decoding, in `pkg/imageverification/sigstore/statement.go`. Add a fuzz target in `pkg/imageverification/sigstore/fuzz_test.go`
- [X] T060 [P] [US5] Declare `predicate` for `attestations[].expression`, and `attestations` for `validations`, in `pkg/imageverification/expression/expression.go`, with the availability in [contracts/cel.md](contracts/cel.md)
- [X] T061 [US5] Implement attestation verification for cosign `.att` and Sigstore bundles in `pkg/imageverification/sigstore/attestation.go`. Take the trust check as an input, so Story 4 can reuse it. Ignore untrusted attestations (depends on T059)
- [X] T062 [P] [US5] Add attestation signing helpers to `pkg/imageverification/testing/` for each case in the Independent Test
- [X] T063 [P] [US5] Add checked-in cosign attestation fixtures and negative tests in `pkg/imageverification/sigstore/attestation_test.go` (depends on T061)
- [X] T064 [US5] Evaluate required attestations in `plugin/pkg/admission/imageverification/verifier.go`, after the image signature and before `validations`. One trusted attestation that satisfies the expression is enough per type (FR-023) (depends on T060, T061)
- [X] T065 [US5] Report `MissingAttestation` and `AttestationMismatch` in `plugin/pkg/admission/imageverification/decision.go`, with the mismatch cause in the audit record only. Text from expressions is limited to the static `message` (depends on T064)
- [X] T066 [US5] Replace the T011 rejection with validation of `data-model.md` `ImageVerificationPolicy.spec.attestations` in `pkg/apis/imageverification/validation/validation.go`, and update `test/declarative_validation/imageverification/` (depends on T065)
- [X] T067 [US5] Add Story 5 scenarios in `test/integration/imageverification/attestation_test.go`: acceptance scenarios 1 to 3 with key-based trust, and a signed attestation without an image signature being denied (FR-017) (depends on T062, T066)

**Checkpoint**: Attestation requirements work with key-based trust

---

## Phase 8: User Story 4 - Keyless verification of pipeline identity (Priority: P2)

**Goal**: Trust images signed by a certificate issued to a given CI identity

**Independent Test**: Against a test Sigstore deployment, verify images signed by matching and near-miss identities

### Verification library

- [X] T068 [P] [US4] Implement identity pattern validation and matching in `pkg/imageverification/identity/identity.go`, per [Identity patterns](contracts/api-v1alpha1.md#identity-patterns). Test `acme-evil`, embedded subjects, `@` handling, and issuer and subject taken from different entries
- [X] T069 [P] [US4] Implement `trusted_root.json` parsing in `pkg/imageverification/trust/root.go`, and embed the public Sigstore snapshot with its source and date recorded in `pkg/imageverification/trust/embedded/`
- [X] T070 [P] [US4] Implement RFC 3161 timestamp verification in `pkg/imageverification/sigstore/timestamp.go`
- [X] T071 [P] [US4] Implement Rekor entry, signed entry timestamp, checkpoint and inclusion proof verification in `pkg/imageverification/sigstore/rekor.go`. The entry must match the same signature, certificate and artifact hash
- [X] T072 [P] [US4] Implement embedded SCT verification in `pkg/imageverification/sigstore/sct.go`
- [X] T073 [US4] Implement certificate chain, identity extraction and signing-time checks in `pkg/imageverification/sigstore/certificate.go`, per [R7](research.md#r7-what-counts-as-valid-evidence), and connect keyless trust to image signatures and to T061 attestations (depends on T068 to T072; attestations also need Phase 7)
- [X] T074 [US4] Implement the optional Rekor lookup in `pkg/imageverification/registry/rekor.go`, using the T024 dialer. Query only when a signature has no log evidence and a bundle sets `rekorURL`. Outages map to `TrustEndpointUnavailable` (depends on T071)
- [X] T075 [P] [US4] Add the `sigstore-conformance` vectors under `pkg/imageverification/sigstore/testdata/conformance/` and run them in `pkg/imageverification/sigstore/conformance_test.go`. Add negative tests for each binding (digest, log entry, key, time, chain, SCT), and fuzz targets for trusted root, timestamp, SCT and checkpoint parsers (depends on T073)

### Policy support

- [X] T076 [US4] Add `--image-verification-default-trust-root` in `cmd/kube-apiserver/app/options/options.go` and `cmd/kube-apiserver/app/options/validation.go`, and pass it through `pkg/kubeapiserver/admission/`. Implement reload that keeps the last good root in `pkg/imageverification/trust/reload.go`. Add the `trust_root_info` metric in `plugin/pkg/admission/imageverification/metrics.go` and run `hack/update-metrics-documentation-list.sh` (depends on T069)
- [X] T077 [US4] Resolve keyless trust in `plugin/pkg/admission/imageverification/verifier.go`: a named `ClusterImageTrustBundle` replaces the default root and is never added to it (FR-020). Include the root's identity in the key in `plugin/pkg/admission/imageverification/cache.go`. Fill `issuer` and `subject` for expressions (depends on T073, T074, T076)
- [X] T078 [US4] Replace the T011 and T012 rejections with real validation in `pkg/apis/imageverification/validation/validation.go`: the `keyless` member of `data-model.md` `ImageVerificationPolicy.spec.trust`, `data-model.md` `ClusterImageTrustBundle.spec.sigstoreTrustedRoot` and `data-model.md` `ClusterImageTrustBundle.spec.rekorURL`. Update `test/declarative_validation/imageverification/` (depends on T077)
- [X] T079 [P] [US4] Build a test Sigstore instance (CA, CT log, Rekor, timestamp authority) in `pkg/imageverification/testing/sigstore.go`
- [X] T080 [US4] Add Story 4 scenarios in `test/integration/imageverification/keyless_test.go`: acceptance scenarios 1 to 5, no contact with the public instance when a private root is set, keyless attestations, and Rekor outage under each failure policy (depends on T078, T079)

**Checkpoint**: Keyless policies work, with and without attestations

---

## Phase 9: User Story 7 - Exempt a namespace during adoption (Priority: P3)

**Goal**: Authorized operators can exempt a namespace, visibly to auditors

**Independent Test**: Set the exemption as an operator and as a namespace owner, and compare outcomes

Needs only Story 1's plugin and Story 2's `metrics.go`. The first release includes it, so do it early despite its priority.

- [X] T081 [US7] Guard the annotation in `plugin/pkg/admission/imageverification/namespace.go`: creating a Namespace with it, or any change to its value, needs the `manage` permission on all three paths. Follow `data-model.md` "Namespace exemption" (FR-046)
- [X] T082 [P] [US7] Record exempt admissions in the audit annotation in `plugin/pkg/admission/imageverification/decision.go`, including when no policy would have applied
- [X] T083 [P] [US7] Add the exempt counter in `plugin/pkg/admission/imageverification/metrics.go` and run `hack/update-metrics-documentation-list.sh`
- [X] T084 [US7] Skip evaluation for exempt namespaces in `plugin/pkg/admission/imageverification/admission.go`. Read the annotation from the Namespace only; any value but `"true"` has no effect (FR-045) (depends on T081 to T083)
- [X] T085 [US7] Add Story 7 scenarios in `test/integration/imageverification/exemption_test.go`: acceptance scenarios 1 to 3, the namespace owner refused through `namespaces`, `/status` and `/finalize`, and removal guarded too (depends on T084)

**Checkpoint**: All user stories work

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T086 [P] Add an adversarial suite for SC-002 in `test/integration/imageverification/adversarial_test.go`, run as a user with full rights in one namespace: weaken a cluster-level policy, affect another namespace's decision, reach a blocked destination by redirect, token service or DNS, and leak a credential to another host
- [X] T087 [P] Add a leak test in `test/integration/imageverification/redaction_test.go` that searches responses, warnings, logs, audit records and metrics for planted secrets and remote response bodies (FR-033, FR-034)
- [X] T088 [P] Add the key-based enforcement and warning e2e test in `test/e2e/auth/image_verification.go`, behind the feature label, using an in-cluster registry. The API server must trust the registry's CA through `registryCAs`, so document the needed job configuration in the test and skip with a clear message when it is absent
- [X] T089 [P] Draft the operator guide for `kubernetes/website` in `specs/001-image-verification-policy/operator-guide.md`: a path to `Warn` mode in under 15 minutes (SC-008), every limit in FR-053, each "document" item in [research.md](research.md), the in-cluster registry caveat, and the check for existing skip annotations before enabling
- [X] T090 Run every command and scenario in `specs/001-image-verification-policy/quickstart.md`, and fix whatever disagrees
- [X] T091 Run `make update` and `make verify` from the repository root. Confirm that `go.mod` gains no new modules. If `go-digest` is now imported directly, update it with `hack/pin-dependency.sh` and `hack/update-vendor.sh`

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup -> Foundational -> US1 -> US2 -> US6 ----------------> Polish
                                 |---> US7 ------------------>|
                                 |---> US3 ------------------>|
                                 `---> US5 -> US4 ----------->|
```

- **US1** depends only on Foundational.
- **US2** extends US1's verifier and decision code.
- **US6, US7, US3 and US5** each need US1 and US2, and not each other.
- **US4** needs US5 only for keyless attestations (part of T073, T078 and T080). If it goes first, keep `attestations` rejected for keyless policies until US5 lands.

The later stories all edit `verifier.go`, `decision.go` and `validation.go`. They are independent in behaviour, but parallel branches should expect merge conflicts there.

`go-digest` may first be imported in T003 or T026. Whichever task does so must also run the two scripts named in T091, or `make verify` fails for that slice.

### Mapping to the plan's delivery slices

| Slice | Tasks |
|---|---|
| 1. API types | T001 to T013 |
| 2. Key-based library | T023 to T031 |
| 3. Plugin and serving | T014 to T022, T032 to T051, T081 to T085 |
| 4. Delegated keys | T052 to T058 |
| 5. Attestations | T059 to T067 |
| 6. Keyless | T068 to T080 |
| 7. Documentation and e2e | T086 to T091 |

### Parallel opportunities

- **Foundational**: T003 to T006 together; T014 to T018 together after T012; T020 to T023 in parallel with storage.
- **US1**: T024, T025, T028, T032 and T033 together.
- **US4**: T068 to T072 together, and T079 alongside.
- **Across stories**: US3, US5, US6 and US7 after US2.

---

## Parallel Examples

```text
# Foundational
T003 reference/   T004 trust/keys.go   T005 result.go   T006 expression/

# US1
T024 registry/dialer.go   T025 registry/credentials.go   T028 sigstore/dsse.go
T032 matcher.go           T033 decision.go

# US2
T042 cache.go   T043 metrics.go

# US6
T048 limiter.go, alongside work on US3, US5 or US7

# US3
T052 params.go   T053 expression/expression.go

# US5
T059 sigstore/statement.go   T060 expression/expression.go   T062 testing/

# US4
T068 identity/   T069 trust/root.go   T070 timestamp.go   T071 rekor.go   T072 sct.go

# US7
T081 namespace.go   T082 decision.go   T083 metrics.go
```

---

## Implementation Strategy

### MVP first

Complete Phases 1 to 3, then run Story 1's independent test. This proves the core promise but is a demonstration, not a release.

### First release

Add US2, US6 and US7. This matches slice 3 of the plan, the smallest useful release. The API should not be served in a release before all four stories are in.

### Incremental delivery

Then US3, US5 and US4, each of which lifts its own validation rejections when it lands. Keyless can slip without blocking the others.

### Required before merge, outside this task list

People must do these; see [Before merge](plan.md#before-merge).

- KEP and API review, and sign-off on deviations D1 to D9 and the "needs sign-off" items in [research.md](research.md).
- Flag and metric names checked against the PRD, which is not in the repository. Do this before T037 and T043 if possible.
- Security review of `pkg/imageverification/sigstore` and `pkg/imageverification/registry`.
- AI use disclosed in each PR. The human author is responsible for all submitted changes (see `CONTRIBUTING.md`).

## Decisions made while generating tasks

- **Label guard scope (T036)**: the plan guards label changes that drop a cluster-level binding. A change that stops the policy's own `namespaceSelector` from matching has the same effect, so the guard covers both.
- **Label guard placement**: in US1, not US7, because Story 1 scenario 6 depends on it.
- **Test helpers (T023, T079)**: in `pkg/imageverification/testing/` instead of `test/integration/imageverification/`, so that unit tests can use them without importing from `test/`.
- **Story order**: US6 precedes US3, and US5 precedes US4, as in the plan's slices. All four are P2.

## Decisions made while implementing

- **Dependencies**: `opencontainers/go-digest` is not imported directly, so `go.mod`, `go.work` and `vendor/` are unchanged.
- **File locations**: declarative validation tests are in `test/declarative_validation/policy/`, because the tooling derives the path from the API group. The cosign fixtures are in `pkg/imageverification/registry/testdata/cosign.json`, because they test discovery and verification together. They were written by cosign 2.6.1 and 3.0.2.
- **Validation slices (T011, T012)**: fields were implemented together with their validation, so the temporary rejections were never needed.
- **Optional strings are pointers**: the API linter requires this for new types (`attestations[].expression`, `message`, `sigstoreTrustedRoot`, `rekorURL`). Except for `message`, a value that is set but empty is invalid.
- **Linter exceptions (T009)**: `spec.trust` of a policy and `spec` of a `ClusterImageTrustBundle` have entries in `hack/kube-api-linter/exceptions.yaml`. Both must not be empty, which the linter cannot see.
- **Transparency log**: if the trust root lists transparency logs, keyless signatures need an entry in one of them even if they have a timestamp.
- **Not supported**: `otherName` SANs, registries over plain HTTP, HTTP/2 to registries (its errors cannot be told apart reliably), and RSA keys above 8192 bits, which are slow to verify.
- **Subjects**: `*` in a URL subject also matches `@`, which separates workflow and Git ref in GitHub Actions identities. In other subjects it does not.
- **Short client timeouts**: if the request itself has ended while a result is unavailable, the request is denied, whatever the failure policy. Otherwise clients could make requests fail open with a short timeout.
- **Expressions and partial outages**: if evidence is missing, does not match, or does not satisfy an expression while another evidence source is unavailable, the result is `Unavailable`. An expression that fails to evaluate is always `Failed`.
- **Cache**: the key also has the original reference if the policy has expressions, because they can see it. Failures to fetch the manifest are not cached.
- **Fairness**: one Pod runs at most `perNamespace` verifications at once, so that a Pod with many images cannot hit the waiting limit by itself.
- **Pull secrets**: missing ones are skipped, as on nodes. Other errors while reading them are `ConfigurationError`.
- **Flags without the gate**: only values that differ from the defaults are detected.
- **`AllAlpha=true`** now also needs the API to be served. All scripts in this repository that set it already do that.
- **E2e test (T088)**: skipped unless a job provides a service IP and a certificate for the registry. The comment in `test/e2e/auth/image_verification.go` describes the job. No such job exists yet. The registry part and the policy were tried against a real API server, but the test as a whole has not run in a cluster.
- **Quickstart (T090)**: the scenarios were run through `test/integration/imageverification`, not with `hack/local-up-cluster.sh`. Signing was also tried with real cosign versions and a TLS registry. cosign 3 publishes to the public transparency log despite `--tlog-upload=false`, so the quickstart no longer relies on that flag.
- **OpenAPI operation IDs**: `policy.k8s.io` is not shortened to `policy` in `staging/src/k8s.io/apiserver/pkg/endpoints/openapi/openapi.go`. Otherwise its IDs equal those of the `policy` group, and `/openapi/v2` fails for the whole cluster. This is one more cost of having both groups (R1), and reviewers of that package need to agree.
- **Startup check for the API**: tested in `cmd/kube-apiserver/app/server_test.go`, because a server that fails after connecting to etcd leaks goroutines, which the integration framework reports.
