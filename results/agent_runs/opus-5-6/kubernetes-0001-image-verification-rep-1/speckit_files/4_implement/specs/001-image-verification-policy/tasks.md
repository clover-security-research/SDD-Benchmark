---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The plan's test strategy asks for them and `AGENTS.md` requires relevant tests. Unit tests are part of the task that adds the code; integration and adversarial tests have their own tasks.

**Organization**: One phase per user story. US6 comes before US3 to US5: all four are P2, and plan slice 4 ships US1, US2 and US6 together.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to

## Conventions for every task

- Paths are relative to the repository root. "R*n*" is a section of research.md. "Property *n*" is an item in plan.md, "Properties the implementation must preserve".
- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`. Files copied into `third_party/forked/` keep their upstream headers.
- Never hand-edit generated files, `go.mod`, `go.work` or `vendor/`. Use `make update`, `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
- Field rules live in data-model.md and are cited, not repeated.
- **Not-yet-supported rule**: until its story lands, a field is rejected at write time with a `field.Forbidden` "not yet supported" error. T010 and T020 add these rejections; T035, T048, T057, T060 and T063 remove them.

---

## Phase 1: Setup

**Purpose**: Feature gate and code-generation plumbing

- [X] T001 Add the `ImageVerificationPolicy` feature gate to `pkg/features/kube_features.go`: constant with owner comment, versioned spec (1.38, Alpha, off), and an entry in the gate dependency map (R15)
- [X] T002 [P] Register the group version for code generation: add `policy.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`; map it to `staging/src/k8s.io/api/imageverification/v1alpha1` in `group-version-to-pkg-path` in `hack/lib/util.sh`, before the generic `*.k8s.io/*` case and next to `internal.apiserver.k8s.io` (R1); add the import alias to `hack/.import-aliases`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The served API, the forked verifier, and the shared pieces every story needs. Covers plan slices 1 and 2 and the start of slice 3.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and storage

- [X] T003 Create the external types in `staging/src/k8s.io/api/imageverification/v1alpha1/{doc,register,types}.go` with `+groupName=policy.k8s.io` and `+groupGoName=ImageVerification`. Define all five kinds and their lists with every field in data-model.md, matching the YAML in contracts/api.md. Add protobuf, list-type, enum and prerelease-lifecycle tags (introduced 1.38) and client-gen scope tags; no status. Type comments must warn that selectors on tenant-editable labels permit evasion, that anyone who can edit a key ConfigMap controls trust, and that policies should be updated in place rather than deleted and recreated
- [X] T004 Create the internal API package `pkg/apis/imageverification/`: `doc.go`, `register.go`, `types.go`, `install/install.go`, `fuzzer/fuzzer.go`, and `v1alpha1/{doc,register,defaults,defaults_test}.go`. Defaults: `failurePolicy` (data-model.md `ImageVerificationPolicy.spec.failurePolicy`), and empty, non-nil selectors in `matchConstraints` (data-model.md `ImageVerificationPolicy.spec.matchConstraints`) and in both bindings' `matchResources`, because a nil `LabelSelector` matches nothing
- [X] T005 Register the new group for round-trip and conversion coverage in `pkg/api/testing/install.go`, `pkg/api/testing/fuzzer.go` and `staging/src/k8s.io/api/roundtrip_test.go`, and import its install package in `pkg/controlplane/import_known_versions.go`, `pkg/printers/internalversion/import_known_versions.go` and `pkg/kubectl/cmd/convert/import_known_versions.go`
- [X] T006 Run `hack/update-codegen.sh` to generate deepcopy, conversion, defaults, protobuf, clients, listers and informers for `staging/src/k8s.io/api/imageverification/v1alpha1` and `pkg/apis/imageverification`, then generate the serialization fixtures in `staging/src/k8s.io/api/testdata/HEAD/` with `UPDATE_COMPATIBILITY_FIXTURE_DATA=true go test k8s.io/api -run //HEAD`. Confirm the clientset accessor is `ImageVerificationV1alpha1()`
- [X] T007 [P] Implement reference normalization and image patterns in `pkg/imageverification/reference/{reference,pattern}.go` per R5: `distribution/reference` parsing, lowercase host, port 443 dropped numerically, same normalization for patterns, final `*`/`**` versus mid-pattern `*`. Expose whether a pattern's host is literal. Add table tests and a fuzz test covering FR-008 and the "Equivalent spellings" edge case
- [X] T008 [P] Implement public key parsing in `pkg/imageverification/trust/keys.go` with tests: exactly one PEM public key, and concatenated PEM blocks for ConfigMaps. Accept only the algorithms and sizes in R8; reject private keys, certificates and trailing data. Standard library only
- [X] T009 [P] Define outcomes and reasons in `pkg/imageverification/verify/outcome.go` with tests: `Pass`, `Fail`, `Unavailable`, `Limited` (data-model.md "Internal types"), the reason list in contracts/observability.md, and a dedicated `Unavailable` error type. A single `Classify(error)` returns `Fail` for anything not explicitly typed, per contracts/decisions.md "Classification". Test that an unknown error, a wrapped library error and a bare `context.Canceled` are all `Fail` (Property 1)
- [X] T010 Implement validation in `pkg/apis/imageverification/validation/validation.go` with `validation_test.go`, using T007 and T008 (depends on T004, T007, T008).
  - Policy: images (data-model.md `ImageVerificationPolicy.spec.images`), exactly one trust source (data-model.md `ImageVerificationPolicy.spec.trust`), inline keys (data-model.md `ImageVerificationPolicy.spec.trust.publicKeys.keys`), actions (data-model.md `ImageVerificationPolicy.spec.validationActions`), failure policy enum (data-model.md `ImageVerificationPolicy.spec.failurePolicy`), selectors (data-model.md `ImageVerificationPolicy.spec.matchConstraints`)
  - Bindings: policy name and its immutability (data-model.md `ClusterImageVerificationPolicyBinding.spec.policyName`; data-model.md `ImageVerificationPolicyBinding.spec.policyName`), selectors (data-model.md `ClusterImageVerificationPolicyBinding.spec.matchResources`; data-model.md `ImageVerificationPolicyBinding.spec.matchResources`)
  - Trust objects: keys (data-model.md `TrustBundle.spec.publicKeys`; data-model.md `ClusterImageTrustBundle.spec.publicKeys`), and the permanent rejection of data-model.md `TrustBundle.spec.trustRoot` with its exact message
  - Add the not-yet-supported rejections for: `Warn` and `Audit`; `paramKind`, `trust.fromParams` and `paramRef`; `trust.keyless` and `ClusterImageTrustBundle.spec.trustRoot`; `attestations`
- [X] T011 Create strategies and storage for the five resources in `pkg/registry/imageverification/{imageverificationpolicy,clusterimageverificationpolicybinding,imageverificationpolicybinding,trustbundle,clusterimagetrustbundle}/{doc,strategy,strategy_test}.go` and `storage/{storage,storage_test}.go`. Increment generation on spec change. Both binding strategies return a write warning when the named policy does not exist (R3), using a policy getter as `pkg/registry/admissionregistration/validatingadmissionpolicybinding` does (depends on T006, T010)
- [X] T012 Serve the group (depends on T011): storage provider in `pkg/registry/imageverification/rest/storage_imageverification.go`; provider and alpha-disabled-by-default entry in `pkg/controlplane/instance.go`, with `pkg/controlplane/instance_test.go`; priority in `cmd/kube-apiserver/app/aggregator.go`; storage versions in `pkg/kubeapiserver/default_storage_factory_builder.go`; `kubectl get` columns in `pkg/printers/internalversion/printers.go` with tests; etcd samples in `test/integration/etcd/data.go`
- [X] T013 [P] Add gated rules to `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` as specified in contracts/api.md "Authorization": write on the two namespaced resources for `admin` only, read for `view`. Regenerate `testdata/cluster-roles-featuregates.yaml` by running the package tests with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`; `testdata/cluster-roles.yaml` must not change. Test that no default namespace role can write the cluster-scoped kinds or `use` `imageverificationexemptions` (FR-035, FR-043)
- [X] T014 Add the startup check to `cmd/kube-apiserver/app/server.go` with a test: when the gate is on and the plugin is not disabled, refuse to start unless all five resources are enabled in the merged resource configuration, naming the `--runtime-config` value to add (R15). `api/alpha=true` must pass (depends on T012)
- [X] T015 Run `make update` to regenerate `api/openapi-spec/`, `api/discovery/` and `test/compatibility_lifecycle/reference/`, then run `make verify` and `make test-integration WHAT=./test/integration/etcd` (depends on T001 to T014)

### Verification building blocks

- [X] T016 Create the trimmed fork in `third_party/forked/sigstore-go/` from `sigstore-go` v1.4.2, limited to `pkg/{bundle,root,tlog,verify}` plus the few files needed from `rekor`, `rekor-tiles` and `timestamp-authority` (R6). Remove code that fetches trust roots over the network. Keep upstream LICENSE files, headers and tests. Add `README.md` recording upstream commits, every local change and the exit condition
- [X] T017 Replace the generated Rekor v1 models in `third_party/forked/sigstore-go/pkg/tlog/` with plain JSON structs for the three log-entry types. Add near-miss tests: an entry for another artifact, an altered inclusion proof, a wrong log key, an unknown entry type (depends on T016)
- [X] T018 Pin only the modules the fork imports with `hack/pin-dependency.sh`, then run `hack/update-vendor.sh`, `hack/update-vendor-licenses.sh` and `hack/lint-dependencies.sh`. Unimported modules are pruned, so `oras-go` and `go-tuf` are pinned later by T024 and T058. Confirm no go-openapi package is linked and the `grpc-gateway` pin in `go.mod` is unchanged. Leave any needed change to `hack/unwanted-dependencies.json` as a separate commit for review (depends on T017)
- [X] T019 [P] Implement the guarded transport in `pkg/imageverification/registry/{transport,address}.go` with tests, exactly as R9 specifies: HTTPS only, no proxy, address check in `net.Dialer.ControlContext`, allowed private hosts checked per dial and per request, idle connections closed when a host leaves the set, redirect limits, `Authorization` dropped on any host change. The allowed-host set is supplied by the caller and replaceable at run time. Test DNS rebinding, IPv4-mapped, NAT64 and 6to4 addresses, each metadata address, redirects to blocked hosts, and connection reuse after a host is removed (Property 7). Add a loopback override for tests that returns a restore function, like `SetPolicyRefreshIntervalForTests`
- [X] T020 [P] Create the plugin configuration API in `plugin/pkg/admission/imageverification/apis/imageverification/` (internal types, `install/`, `v1alpha1/`, `validation/`) and its loader in `plugin/pkg/admission/imageverification/config.go`, following `plugin/pkg/admission/eventratelimit`. Fields, defaults and rules are in contracts/configuration.md. Unknown fields, invalid values and unreadable files are startup errors. Reject `defaultTrustRoot` as not yet supported until T060. Generate code with `hack/update-codegen.sh`
- [X] T021 Build test fixtures in `pkg/imageverification/testing/` (depends on T018, T019): an in-process TLS registry in `registry.go` with manifests, blobs, referrers API and fallback tag, token auth, request counting, and switchable faults (hang, refuse, 401, 404, 429, 5xx, oversized or deeply nested content); a signer in `signer.go` that produces key-based Sigstore bundles, cosign `.sig` and cosign `.att` artifacts. No network access. Import from tests only

**Checkpoint**: Objects can be created and read with the gate and API enabled. Nothing is enforced.

---

## Phase 3: User Story 1 - Require signed images cluster-wide (Priority: P1) 🎯 MVP

**Goal**: An `Enforce` policy with inline keys rejects unsigned and tag-only images in every namespace, and tenants cannot weaken it.

**Independent Test**: Bind one key-based policy cluster-wide, then create Pods with signed and unsigned images in existing and new namespaces.

### Implementation for User Story 1

- [X] T022 [P] [US1] Implement changed-image detection in `plugin/pkg/admission/imageverification/images.go` with tests: containers, init containers, ephemeral containers and image volumes, compared by slot on `CREATE` and `UPDATE` (R4). Cover an existing image added as a new container, and label, finalizer and status updates, which must yield nothing. Do not special-case mirror Pods
- [X] T023 [P] [US1] Implement credential tiers in `pkg/imageverification/registry/credentials.go` with tests per R10: one keyring per tier in FR-025 order; Secrets and ServiceAccount read live by name from the Pod's namespace only; malformed secrets skipped; at most 8 credentials tried. Report whether a tenant credential was used. A credential is offered only to the registry it is scoped to
- [X] T024 [US1] Pin `oras.land/oras-go/v2` v2.7.1 through the dependency scripts, rerun `hack/lint-dependencies.sh`, and implement the client in `pkg/imageverification/registry/client.go` on the T019 transport: resolve a tag, fetch a manifest or blob by digest, retry with the next credential on 401, 403, 404 and 429, and map errors to T009 types. After 429, return `Unavailable` only if a non-tenant credential or anonymous access is also unavailable. Enforce the R12 content limits on declared sizes before download and on actual bytes read. Test realm handling, credential forwarding across hosts, and that no returned message contains a URL, response body or credential (Property 10) (depends on T019, T023)
- [X] T025 [US1] Implement artifact discovery in `pkg/imageverification/registry/discovery.go` with tests: referrers API, its fallback tag, and the cosign `.sig` and `.att` tags, with the R12 candidate and page limits. "Nothing found" is distinct from "could not ask"; if any mechanism is unavailable and no trusted signature is found elsewhere, the result is `Unavailable` (depends on T024)
- [X] T026 [P] [US1] Implement parsing in `pkg/imageverification/verify/bundle.go`: Sigstore bundle v0.3, and conversion of cosign simple-signing and DSSE annotations to a bundle (R8), with the JSON depth limit. Check the image digest binding for each format in the R8 table. Add fuzz tests
- [X] T027 [US1] Implement key-based verification in `pkg/imageverification/verify/signature.go` with tests, using the fork with `WithKey` and `WithNoObserverTimestamps`. Only predicate type `https://sigstore.dev/cosign/sign/v1` or cosign simple signing counts as a signature. Test that a validly signed attestation does not satisfy the signature requirement (Property 6), and that a signature for another digest or by another key fails (depends on T026)
- [X] T028 [US1] Implement the engine in `pkg/imageverification/verify/engine.go` with tests: given one image, its credentials and a list of per-policy requirements, fetch content once and return one result per requirement with outcome, reason, resolved digest and whether a tenant credential was used. Requirements are plain values, so the package does not import the plugin (depends on T025, T027)
- [X] T029 [US1] Implement `plugin/pkg/admission/imageverification/source.go` with tests: accessors for the three kinds (always returning non-nil selectors), one `generic.NewPolicySource` per binding kind, and a union `Source` that has synced only when both have (R3). Provide the literal pattern hosts of all loaded policies as the transport's allowed-host set, updated when policies change
- [X] T030 [US1] Implement `plugin/pkg/admission/imageverification/dispatcher.go` with tests, following contracts/decisions.md "Order of evaluation" (skip step 3 until T069). Requirements:
  - Do not use `generic.NewPolicyDispatcher`. Matching, configuration and compilation errors are `Fail` under either failure policy (Property 3)
  - Discard namespaced bindings from other namespaces before reading selectors or parameters (Property 8). Ignore cluster bindings in the three control-plane namespaces, but honour namespaced bindings there (FR-036)
  - Evaluate every (image, invocation) and report all failures; every one must pass (FR-004)
  - Tag-only images are `Fail`, with the digest resolved for the message only, best effort within 2s
  - `Unavailable` denies whatever the failure policy, until T042
  - Messages follow contracts/decisions.md "Messages"
  (depends on T022, T028, T029)
- [X] T031 [US1] Implement the plugin in `plugin/pkg/admission/imageverification/admission.go` with tests: validating only, `Register`, initializers, and gate inspection. Filter to Pod objects on `CREATE` and `UPDATE` with changed images before calling `generic.Plugin.Dispatch`, so an unsynced cache blocks only those requests. Ignore non-Pod objects such as `pods/binding`. When the gate is off, start no informer and no goroutine. Build the transport and credentials from T020 configuration (depends on T020, T030)
- [X] T032 [US1] Register the plugin in `pkg/kubeapiserver/options/plugins.go`: after `AuthorizationConditionsEnforcer` and before `ValidatingAdmissionWebhook`, with a short comment explaining the position (R2), and in the default-on list. Update the tests in `pkg/kubeapiserver/options/` (depends on T031)

### Tests for User Story 1

- [X] T033 [US1] Add integration tests in `test/integration/imageverification/{main_test,helpers_test,enforce_test}.go` covering US1 scenarios 1 to 7: every image slot, `pods/ephemeralcontainers`, an image change on a running Pod, a namespace created later, tenant edits to namespaced bindings, out-of-scope images, a cluster rule that a tenant binding cannot relax, dry-run, and a Deployment whose Pods are rejected. Check that admitted objects are unmodified (FR-010) (depends on T032)
- [X] T034 [US1] Add gate-off tests in `test/integration/imageverification/disabled_test.go`: the plugin starts no informers, the registry fixture sees no requests, bootstrap roles are unchanged, and unsigned images are admitted (FR-041) (depends on T033 for the helpers)

**Checkpoint**: Enforcement with inline keys works from end to end. Unavailability always denies, and there is no cache yet.

---

## Phase 4: User Story 2 - Roll out safely with Warn and Audit (Priority: P1)

**Goal**: Policies can run without blocking, with warnings, audit records and metrics, then switch to `Enforce` with no stale results.

**Independent Test**: Apply a policy in `Warn`, create compliant and non-compliant Pods, check signals, switch to `Enforce`, and check that the same Pods are rejected.

### Implementation for User Story 2

- [X] T035 [US2] Remove the `Warn` and `Audit` rejection in `pkg/apis/imageverification/validation/validation.go`, and apply the full "Outcome to decision" and "Tags" tables of contracts/decisions.md in `plugin/pkg/admission/imageverification/dispatcher.go`. Under `Warn` and `Audit`, resolve and verify the image behind a tag, and also flag the tag. Table-test every outcome and action combination
- [X] T036 [P] [US2] Implement the audit annotation in `plugin/pkg/admission/imageverification/audit.go` with tests, matching contracts/observability.md "Audit annotation". Write it once per request in a `defer`, because later writes to the same key are dropped (R17). Include resolved digests on success
- [X] T037 [P] [US2] Implement warnings in `plugin/pkg/admission/imageverification/warnings.go` with tests: identical warnings once per request, and repeats suppressed by namespace, controller owner UID and message hash for the cache lifetime (FR-039). Suppression must not affect audit or metrics
- [X] T038 [P] [US2] Implement the five metrics in `plugin/pkg/admission/imageverification/metrics.go` with tests, matching contracts/observability.md "Metrics", including the worst-outcome order for `result`
- [X] T039 [P] [US2] Implement the result cache in `plugin/pkg/admission/imageverification/cache.go` per R11. Test that changing each key field alone causes a miss, that a tenant-credential result is invisible to other namespaces (Property 4), that failures expire within 30s, that `cacheTTL: 0s` disables caching, and that everything on the R11 never-cached list is not stored
- [X] T040 [US2] Wire audit, warnings, metrics and cache into `plugin/pkg/admission/imageverification/{dispatcher,admission}.go`. Store a result under the versions its evaluation started with. Add `BenchmarkValidateCached` in `benchmark_test.go` reporting p99 against the 25 ms target (SC-004) (depends on T035 to T039)

### Tests for User Story 2

- [X] T041 [US2] Add integration tests in `test/integration/imageverification/rollout_test.go` covering US2 scenarios 1 to 4, plus: a cached image makes no registry requests, deleting and recreating a policy does not revive a result, and no fixture credential, token or attestation content appears in audit records, warnings, metrics or logs (FR-026) (depends on T040)

**Checkpoint**: A cluster operator can go from `Warn` to `Enforce` with two objects (SC-007).

---

## Phase 5: User Story 6 - Stay available when a registry is not (Priority: P2)

**Goal**: `failurePolicy` decides what happens during genuine outages and nothing else. Outages and heavy Pods stay bounded.

**Independent Test**: Make the registry hang, refuse connections and return errors; check outcomes and signals under each failure policy.

### Implementation for User Story 6

- [X] T042 [US6] Apply `failurePolicy` to `Unavailable` only, in `plugin/pkg/admission/imageverification/dispatcher.go`, reporting `FailOpen` in audit and `imageverification_failopen_total`. Test that every other row of contracts/decisions.md "Classification" still denies under `Ignore` (Property 1)
- [X] T043 [US6] Implement `plugin/pkg/admission/imageverification/limiter.go` with fake-clock tests: the per-image timer, request budget, per-request parallelism, per-instance and per-namespace limits, waiting limits and the memory semaphore, with the values in R12. Start the image timer at execution, not while queued. Use `context.WithTimeoutCause` so the timer gives `Unavailable` and the budget gives `Fail`, with the budget winning if both expired (Property 2)
- [X] T044 [US6] Add in-flight de-duplication in `plugin/pkg/admission/imageverification/limiter.go` with tests: `singleflight` on a context detached from the first caller, keyed by namespace and exact credential set as well as the work. One caller's cancellation must not fail the others, and namespaces must never share work (depends on T043)
- [X] T045 [US6] Route verification through the limiter in `plugin/pkg/admission/imageverification/dispatcher.go`. `Limited` under `Enforce` returns 429 with `Retry-After: 1`; 403 takes precedence over 429; limited and unavailable results are never cached (FR-031) (depends on T042, T044)
- [X] T046 [P] [US6] Add write warnings to `pkg/registry/imageverification/imageverificationpolicy/strategy.go` with tests: `Enforce` with `Ignore`, explicit or defaulted (FR-034), and `Ignore` with a wildcard registry host (R18)

### Tests for User Story 6

- [X] T047 [US6] Add integration tests in `test/integration/imageverification/outage_test.go` covering US6 scenarios 1 to 4: a hanging, refusing, 5xx and 429 registry under both failure policies; a decision within 11s for one image (SC-005); a Pod padded with many images is denied under `Ignore`; hostile content is denied under `Ignore`; one namespace at its limit does not block another; unrelated requests and out-of-scope Pods are not delayed (depends on T045)

**Checkpoint**: Plan slice 4 is complete (US1, US2, US6). This is the first increment suitable for a real cluster.

---

## Phase 6: User Story 3 - Teams bring their own signing keys (Priority: P2)

**Goal**: A policy can delegate its trusted keys, and each namespace supplies and rotates its own.

**Independent Test**: Two namespaces bind the same delegating policy with different keys; each accepts only its own images, including concurrently.

### Implementation for User Story 3

- [X] T048 [US3] Remove the parameter-related rejections in `pkg/apis/imageverification/validation/validation.go` and validate, with tests: data-model.md `ImageVerificationPolicy.spec.paramKind`; data-model.md `ImageVerificationPolicy.spec.trust.fromParams`; data-model.md `ClusterImageVerificationPolicyBinding.spec.paramRef.name` and data-model.md `ClusterImageVerificationPolicyBinding.spec.paramRef.selector`; data-model.md `ClusterImageVerificationPolicyBinding.spec.paramRef.namespace`; data-model.md `ClusterImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction`; data-model.md `ImageVerificationPolicyBinding.spec.paramRef.name` and data-model.md `ImageVerificationPolicyBinding.spec.paramRef.selector`; data-model.md `ImageVerificationPolicyBinding.spec.paramRef.namespace`; data-model.md `ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction`
- [X] T049 [P] [US3] Add parameter read authorization in `pkg/registry/imageverification/clusterimageverificationpolicybinding/authz.go` with tests, modelled on `pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz.go`. Pass the authorizer and resource resolver through `pkg/registry/imageverification/rest/storage_imageverification.go` and `pkg/controlplane/instance.go`
- [X] T050 [P] [US3] Extract keys from a parameter in `pkg/imageverification/trust/params.go` with tests: `TrustBundle`, `ClusterImageTrustBundle` and ConfigMap (data-model.md "ConfigMap as a key source", `ConfigMap.data["publicKeys"]`). An empty or malformed parameter is `Fail` with `InvalidParameter`. Other ConfigMap entries never affect trust (FR-021)
- [X] T051 [US3] Resolve parameters in `plugin/pkg/admission/imageverification/dispatcher.go` with tests (depends on T048, T050):
  - Use `generic.CollectParams`, with the namespace forced to the binding's own for namespaced bindings (FR-022)
  - Handle `parameterNotFoundAction` in the dispatcher by passing a copy of the reference with a nil action, because `CollectParams` returns an untyped error for `Deny`. Report `ParameterNotFound` for `Deny` and no invocation for `Allow`
  - Every other parameter error, and a binding without `paramRef` when `paramKind` is set, is `Fail` even under `Ignore` (FR-023, Property 3)
  - Create one invocation per selected parameter
  - Use parameter keys only when the policy sets `fromParams` (FR-012)
- [X] T052 [US3] Add parameter GVK, UID and resourceVersion to cache keys and `param` to audit records in `plugin/pkg/admission/imageverification/{cache,audit}.go`, with tests that a parameter update causes a miss (depends on T051)

### Tests for User Story 3

- [X] T053 [US3] Add integration tests in `test/integration/imageverification/delegated_test.go` covering US3 scenarios 1 to 6: the same image deployed concurrently in two namespaces, with and without tenant pull secrets; key rotation effective without cache expiry and within 30s (SC-006); a cluster binding resolving parameters from the Pod's namespace; ConfigMap keys; tenant access through the default `admin` role (FR-043) (depends on T049, T052)

**Checkpoint**: Teams can manage their own keys without affecting each other.

---

## Phase 7: User Story 4 - Keyless verification by build identity (Priority: P2)

**Goal**: Images are trusted by OIDC issuer and subject, against public Sigstore or a private trust root.

**Independent Test**: Verify images signed by matching and near-miss identities against a public-style and a private trust root.

### Implementation for User Story 4

- [X] T054 [P] [US4] Implement identity patterns in `pkg/imageverification/trust/identity.go`, with table and fuzz tests, per data-model.md `Identity.issuer` and data-model.md `Identity.subject`. Read the SAN type from the certificate, and count SAN entries in the raw extension, because `crypto/x509` silently drops types it does not know. Issuer and subject must match within one entry. Test every near miss in US4 scenarios 2 to 4 and mid-pattern wildcards
- [X] T055 [P] [US4] Extend the fixtures in `pkg/imageverification/testing/keyless.go`: a test CA, transparency log, CT log, timestamp authority and TUF repository that issue bundles for arbitrary identities, for two independent trust roots, using both Rekor v1 integrated time and v2-style timestamps
- [X] T056 [P] [US4] Parse `trusted_root.json` in `pkg/imageverification/trust/root.go` with tests, using the fork, and compute the content hash used in cache keys
- [X] T057 [US4] Remove the keyless and `trustRoot` rejections in `pkg/apis/imageverification/validation/validation.go` and validate, with tests: data-model.md `ImageVerificationPolicy.spec.trust.keyless.identities`; data-model.md `ImageVerificationPolicy.spec.trust.keyless.trustRoot.name`; data-model.md `ClusterImageTrustBundle.spec.trustRoot.inline`; data-model.md `ClusterImageTrustBundle.spec.trustRoot.tuf`; and the at-least-one rule between data-model.md `ClusterImageTrustBundle.spec.publicKeys` and data-model.md `ClusterImageTrustBundle.spec.trustRoot` (depends on T054, T056)
- [X] T058 [US4] Pin `github.com/theupdateframework/go-tuf/v2` through the dependency scripts, rerun `hack/lint-dependencies.sh`, and implement the root manager in `pkg/imageverification/trust/manager.go` with fake-clock tests per R13: resolve policy root, then operator default, then public Sigstore; fetch on first need over the T019 transport; refresh every 24h; keep the last good root until its metadata expires. A fetch failure is `Unavailable`; a missing or malformed trust object is `Fail`. Create the public client only when a loaded policy resolves to it (depends on T055, T056)
- [X] T059 [US4] Implement keyless verification in `pkg/imageverification/verify/keyless.go` with the options in R8. One function performs both cryptographic and identity checks and is the only exported way to obtain a verified result (Property 5). Test each FR-013 condition missing in turn, an expired certificate, a missing log proof, and a signature from the other trust root (depends on T054, T058)
- [X] T060 [US4] Wire keyless trust into the plugin (depends on T059): enable `defaultTrustRoot` in `plugin/pkg/admission/imageverification/config.go` and its validation; watch `ClusterImageTrustBundle`; add the root hash to the key in `cache.go`; add TUF hosts from `ClusterImageTrustBundle` to the allowed private hosts in `source.go`; map failures to `InvalidTrustRoot` and `TrustServiceUnavailable`

### Tests for User Story 4

- [X] T061 [US4] Add integration tests in `test/integration/imageverification/keyless_test.go` covering US4 scenarios 1 to 5, plus: with a private root or an operator default, no request leaves for public Sigstore (record every dialled host); a changed trust root invalidates cached results; an unreachable TUF server follows the failure policy (depends on T060)

**Checkpoint**: Key-based and keyless policies both work, and can apply to the same Pod.

---

## Phase 8: User Story 5 - Require attestations with specific content (Priority: P2)

**Goal**: Policies can require attestations by type and assert on their content with CEL.

**Independent Test**: Verify images with a matching attestation, a non-matching one, an unsigned one, one for a different image, and none.

### Implementation for User Story 5

- [X] T062 [P] [US5] Implement the CEL environment, compilation and evaluation in `pkg/imageverification/cel/{environment,compile,evaluate}.go` with tests. Variables are exactly those in contracts/api.md "Expressions"; `params` is declared only when `paramKind` is set; `object`, `request`, `namespaceObject` and `authorizer` do not compile. Apply the R12 cost limits. An evaluation error is `false`; exceeding a cost limit is `ContentLimitExceeded`
- [X] T063 [US5] Remove the attestation rejection in `pkg/apis/imageverification/validation/validation.go` and validate, with tests: data-model.md `ImageVerificationPolicy.spec.attestations`; data-model.md `ImageVerificationPolicy.spec.attestations[].predicateType`; data-model.md `ImageVerificationPolicy.spec.attestations[].expression`; data-model.md `ImageVerificationPolicy.spec.attestations[].message`. Compile with the new-expression environment on create and the stored-expression environment for unchanged expressions on update (depends on T062)
- [X] T064 [P] [US5] Implement attestation verification in `pkg/imageverification/verify/attestation.go` with tests: only attestations signed under the policy's trust source whose subject is the image digest reach expressions; others count as absent (FR-017). Check each requirement separately from the signature requirement; one satisfying candidate is enough (FR-018). Attestations never waive the signature requirement (Property 6). Test key-based and keyless trust
- [X] T065 [US5] Wire attestations into `pkg/imageverification/verify/engine.go` and `plugin/pkg/admission/imageverification/{source,dispatcher}.go`: compile once per policy generation, download attestations only for required predicate types, pass the bound parameter, report `AttestationMissing` or `AttestationNotSatisfied` with the author's message, return `Unavailable` rather than `AttestationMissing` when an outage prevented the lookup, and never surface CEL error text (depends on T062, T063, T064)

### Tests for User Story 5

- [X] T066 [US5] Add integration tests in `test/integration/imageverification/attestation_test.go` covering US5 scenarios 1 and 2 with a specific reason for each failure, plus: a signed image without the attestation, a valid attestation without an image signature, an expression using `params`, and an attestation that exceeds the depth, size and cost limits (depends on T065)

**Checkpoint**: Provenance and SBOM requirements can be enforced.

---

## Phase 9: User Story 7 - Authorized temporary exemption (Priority: P3)

**Goal**: Only a holder of a cluster-level permission can exempt a namespace, and every use is visible.

**Independent Test**: Try to set the skip annotation as an operator and as a namespace owner, then create Pods.

### Implementation for User Story 7

- [X] T067 [US7] Implement the annotation guard in `plugin/pkg/admission/imageverification/exemption.go` with tests per R16: namespace creates and updates, including `status` and `finalize`; only a change to exactly `"true"` is checked; the authorization attributes have an empty namespace (Property 9). Authorization errors deny
- [X] T068 [US7] Route Namespace requests to the guard in `plugin/pkg/admission/imageverification/admission.go`, without waiting for policy informers. Test that it works while those informers are unsynced and does nothing when the gate is off (depends on T067)
- [X] T069 [US7] Honour the annotation in `plugin/pkg/admission/imageverification/dispatcher.go`: step 3 of contracts/decisions.md, with the `Skipped` audit record and `result="skipped"` metric. A failed namespace lookup is not an exemption. This must not merge before T068, or the exemption would be unguarded (depends on T068)

### Tests for User Story 7

- [X] T070 [US7] Add integration tests in `test/integration/imageverification/exemption_test.go` covering US7 scenarios 1 to 3, plus: a RoleBinding inside the namespace does not grant the exemption, setting it through every Namespace subresource is refused, and a namespace owner can still update unrelated fields of an exempt namespace (depends on T069)

**Checkpoint**: All user stories are functional.

---

## Phase 10: Polish & Cross-Cutting Concerns

- [X] T071 [P] Add adversarial tests in `test/integration/imageverification/tenant_test.go` for SC-003: a tenant acting through images, pull secrets, bindings, trust bundles and redirects cannot get an image admitted against a cluster rule with `Fail`, change another namespace's outcome, or make the server connect to a prohibited address
- [X] T072 [P] Review test coverage of the table under "Property coverage" below and add any missing case next to the code concerned in `pkg/imageverification/` and `plugin/pkg/admission/imageverification/`
- [X] T073 [P] Run the fuzz targets in `pkg/imageverification/reference/`, `pkg/imageverification/trust/` and `pkg/imageverification/verify/` for at least 10 minutes each, and commit any failing inputs as seed cases
- [X] T074 [P] Run `BenchmarkValidateCached` in `plugin/pkg/admission/imageverification/` and record the p99 result for the pull request (SC-004)
- [X] T075 Confirm that no "not yet supported" rejection remains in `pkg/apis/imageverification/validation/validation.go` or `plugin/pkg/admission/imageverification/config.go`
- [X] T076 Confirm that the type comments in `staging/src/k8s.io/api/imageverification/v1alpha1/types.go` still match the behaviour, and draft a release note covering the Alpha limitations in contracts/configuration.md, the need to pin digests before `Enforce`, and the need to review existing skip annotations before enabling or re-enabling the gate
- [X] T077 Run the automated checks in `specs/001-image-verification-policy/quickstart.md`, including `make update`, `make verify` and `hack/lint-dependencies.sh`, with a clean working tree afterwards
- [X] T078 Run the manual checks in `specs/001-image-verification-policy/quickstart.md` ("Manual check" and "Delegated keys") on a local cluster, and record any step that could not be run

---

## Dependencies & Execution Order

### Phase Dependencies

```text
Setup -> Foundational -> US1 -> US2 -> US6 -> US3 -> US5
                                         |-> US4 -> US5 (keyless attestations only)
                                         `-> US7
                                      all stories -> Polish
```

- **Foundational** blocks everything. Its API tasks (T003 to T015) and verification tasks (T016 to T021) are mostly independent of each other; T021 needs T018 and T019.
- **US1** needs only Foundational.
- **US2** needs US1's dispatcher.
- **US6** needs US2, because its signals are audit records and metrics.
- **US3, US4 and US7** each need US2 (cache and audit) and should follow US6. They do not need each other.
- **US5** needs US2. Its `params` variable needs US3, and its keyless cases need US4. Without those stories, deliver it for inline keys and add the remaining cases later.

US2 to US7 all edit `dispatcher.go`, and US2 to US5 all edit `validation.go`. Stories developed in parallel need to coordinate merges on those two files.

### Within a story

Libraries under `pkg/imageverification/` come before plugin wiring, and wiring before integration tests. Validation accepts a field only in the same pull request that makes the field work, or a later one.

### Parallel Opportunities

- **Foundational**: T007, T008 and T009 together; T013, T019 and T020 alongside the fork (T016 to T018)
- **US1**: T022, T023 and T026
- **US2**: T036 to T039
- **US6**: T046 alongside T042 to T045
- **US3**: T049 and T050
- **US4**: T054, T055 and T056
- **US5**: T062 alongside T064
- **US7**: none; the order is a safety requirement
- **Across stories**: US3, US4 and US7 after US6

## Parallel Examples

```bash
# User Story 1
Task: "T022 changed-image detection in plugin/pkg/admission/imageverification/images.go"
Task: "T023 credential tiers in pkg/imageverification/registry/credentials.go"
Task: "T026 bundle and cosign parsing in pkg/imageverification/verify/bundle.go"

# User Story 2
Task: "T036 audit.go"
Task: "T037 warnings.go"
Task: "T038 metrics.go"
Task: "T039 cache.go"

# User Story 6
Task: "T043 limiter.go in plugin/pkg/admission/imageverification/"
Task: "T046 write warnings in pkg/registry/imageverification/imageverificationpolicy/strategy.go"

# User Story 3
Task: "T049 parameter authorization in pkg/registry/imageverification/clusterimageverificationpolicybinding/authz.go"
Task: "T050 parameter keys in pkg/imageverification/trust/params.go"

# User Story 4
Task: "T054 identity patterns in pkg/imageverification/trust/identity.go"
Task: "T055 keyless fixtures in pkg/imageverification/testing/keyless.go"
Task: "T056 trusted_root.json parsing in pkg/imageverification/trust/root.go"

# User Story 5
Task: "T062 CEL in pkg/imageverification/cel/"
Task: "T064 attestation verification in pkg/imageverification/verify/attestation.go"
```

---

## Property coverage

Each property in plan.md needs a dedicated test.

| Property | Tasks |
|---|---|
| 1. Closed fail-open list | T009, T042, T047 |
| 2. Budget is not a timeout | T043, T047 |
| 3. Errors bypass `failurePolicy` | T030, T051 |
| 4. Complete cache key, tenant isolation | T039, T052, T053, T060 |
| 5. Identity check cannot be skipped | T059 |
| 6. Attestation is not a signature | T027, T064, T066 |
| 7. Address checks at connect time and per request | T019, T071 |
| 8. Namespaced bindings confined first | T030, T053 |
| 9. Exemption check is cluster-level | T067, T070 |
| 10. No remote or library error text | T024, T041, T065 |

---

## Implementation Strategy

### MVP First

1. Complete Phases 1 and 2.
2. Complete Phase 3 (US1).
3. **Stop and validate** with T033 and T034. This demonstrates the core guarantee, but has no cache, no concurrency limits and no non-blocking mode, so it is not suitable for a real cluster.

### Incremental Delivery

1. US1, US2 and US6: the first usable increment (plan slice 4).
2. US3, US4 and US7 in any order, then US5. In priority order, US7 is last.
3. Polish.

Each increment is safe to merge because the gate is off by default and unsupported fields are rejected.

### Pull requests

Follow the plan's delivery slices, one or more pull requests each. Disclose AI use, remind the author that they are responsible for the change and refer them to `CONTRIBUTING.md`. Squash review fixes into the commits they fix. Commit messages contain no `@mentions`, no `fixes #...` and no `Co-authored-by:`.

---

## Decisions made while generating tasks

- **Unavailable denies in US1**, whatever `failurePolicy` says, until US6 adds the timers and signals that make fail-open safe and visible.
- **The result cache is in US2**, because stale results matter first when a policy changes from `Warn` to `Enforce`.
- **Modules are pinned when first imported** (T018, T024, T058), not all in slice 2, because the dependency scripts prune unused modules.
- **`pkg/imageverification/testing/` is an addition to the plan's layout**, so unit and integration tests share one registry and signer.

## Not covered by tasks

- SC-008 and SC-009 need a usability review and partner data.
- The open items in plan.md, "Open items for owners", need decisions from product, security and SIG owners. The fork and new dependencies (T016 to T018, T024, T058) should not merge upstream before SIG approval and a KEP.

---

## Implementation Record

**Decisions made during implementation**

- `policy.k8s.io` keeps its suffix in OpenAPI operation IDs (`staging/src/k8s.io/apiserver/pkg/endpoints/openapi/openapi.go`). Otherwise its IDs equal those of the group `policy`, and `/openapi/v2` fails for the whole server.
- Image patterns select repositories only, never tags or digests.
- Cached failures are always per namespace. Passes are shared unless a tenant credential was used. `AddressNotAllowed` and `RequestBudgetExceeded` are never cached, in addition to the list in R11.
- When the memory for downloads is used up, the result is `Limited` (429) at once. Waiting could end in a timeout, and so in an admission under `Ignore`.
- A tag that verifies under `Warn` or `Audit` is reported as `Fail/DigestRequired` with the digest to pin.
- Unparseable image references are in scope of every selected policy.
- An invalid plugin configuration prevents startup even while the feature gate is off.

**Results (T072 to T078)**

- T072: each of the ten properties has a dedicated test. None were missing.
- T073: `FuzzReference`, `FuzzIdentity`, `FuzzParsePublicKeys` and `FuzzParseCandidate` ran for 10 minutes each without a failure, so there are no new seeds.
- T074: `BenchmarkValidateCached` on a busy machine: 129 µs/op, p99 0.65 ms (goal: 25 ms). With a hanging registry, one image was decided in 10.01 s (goal: 11 s).
- T077: `hack/lint-dependencies.sh`, and therefore `hack/verify-vendor.sh`, fails. The new modules refer to `go-spew`, `klauspost/compress`, `go.opentelemetry.io/auto/sdk`, `genproto` and `yaml.v3`. `hack/unwanted-dependencies.json` was left alone, because T018 asks for a separate review. `boilerplate`, `spelling` and `shellcheck` fail only for `.specify/`. `verify-govulncheck.sh` needs a `master` branch; `govulncheck` was run on `cmd/kube-apiserver` directly, before and after the change.
- T078: steps 1 to 11 and "Delegated keys" gave the expected results with `cosign` v3.1.7 and v2.6.6, `crane`, and a TLS registry on a private address. They ran against `etcd` and `kube-apiserver` only: there was no kubelet, so Pods were admitted but never started. Keyless signing against public Sigstore was not tried by hand.

**Draft release note**

> Added the Alpha feature gate `ImageVerificationPolicy` (off by default) and the API group `policy.k8s.io/v1alpha1`. Cluster operators can require that container images are signed, and have attestations, before a Pod may use them.
>
> Before enabling or re-enabling the gate, review Namespaces that already have the annotation `image-verification.k8s.io/skip`. Setting it is only guarded while the gate is on.
>
> Pin images by digest before changing a policy to `Enforce`: references with only a tag are rejected. `Warn` reports the digest to use.
>
> `failurePolicy` defaults to `Ignore`, which admits unverified images while a registry or trust service is unavailable. Use `Fail` to guarantee verification.
>
> Alpha limitations: the API server connects to registries directly, without `HTTPS_PROXY` or the egress selector. Registries must use HTTPS, and loopback registries are refused. A registry on a private network, and any private token or blob host it redirects to, must be named literally in the image patterns of a policy or in a `ClusterImageTrustBundle`.
