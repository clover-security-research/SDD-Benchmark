---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. plan.md names the test files, quickstart.md sections 2 and 3 state what they must prove, and `AGENTS.md` requires relevant tests. Unit tests are written in the same task as the code they cover; each story starts with its integration test, which is expected to fail until the story's implementation tasks are done.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Paths are relative to the repository root and follow the "Source Code" tree in plan.md.
- `PLUGIN` below abbreviates `plugin/pkg/admission/imageverification`; `ITEST` abbreviates `test/integration/apiserver/imageverification`. Both are spelled out in every task.
- Document references: `R<n>` is a section of research.md; `FR-<n>`/`SC-<n>` are in spec.md; field constraints are cited as data-model.md `Entity.field` and are not restated here.
- Repository rules that apply to every task (`AGENTS.md`): license boilerplate on every new `.go` file; never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, `types_swagger_doc_generated.go`, `go.mod`, `go.work` or `vendor/`; no new modules; nothing under `staging/` imports `k8s.io/kubernetes`; comments explain why, not what; error messages are the specific ones in the contracts.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and empty packages everything else hangs off

- [ ] T001 Add the `ImageVerificationPolicy` feature gate (Alpha, default false, v1.38, per contracts/plugin-configuration.md "Feature gate" and R15) to `pkg/features/kube_features.go`
- [ ] T002 Add the gate's lifecycle entry to `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` (regenerate with the repository's feature-gate update script if one produces this file; verify with `make verify WHAT=featuregates`)
- [ ] T003 [P] Create package skeletons with boilerplate and a `doc.go` each: `plugin/pkg/admission/imageverification/` (package `imageverification`) and its subpackages `imageref/`, `registry/`, `verify/`, `trustroot/`, `cache/`, `metrics/`; add `plugin/pkg/admission/imageverification/OWNERS` modelled on `plugin/pkg/admission/eventratelimit/apis/eventratelimit/OWNERS`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The five API kinds with validation and storage, the plugin's configuration kind, and the shared primitives (typed outcomes, image references, cache, guarded transport) every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types, defaults, validation

- [ ] T004 Add versioned types `ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `ClusterImageVerificationPolicyBinding`, `ImageTrustBundle`, `ClusterImageTrustBundle` and their `List` kinds to `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, shaped exactly as contracts/api-types.md shows. Field definitions and constraints come from data-model.md: `ImageVerificationPolicy.spec.matchImages`, `ImageVerificationPolicy.spec.matchConstraints`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.keys.publicKeys`, `ImageVerificationPolicy.spec.trust.keyless.identities`, `ImageVerificationPolicy.spec.trust.keyless.trustRootRef`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.paramKind`, `ImageVerificationPolicy.spec.namespacedBindingParams`; `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources.objectSelector`, `ImageVerificationPolicyBinding.spec.paramRef`; `ClusterImageVerificationPolicyBinding.spec.policyName`, `ClusterImageVerificationPolicyBinding.spec.namespaces`, `ClusterImageVerificationPolicyBinding.spec.matchResources.objectSelector`, `ClusterImageVerificationPolicyBinding.spec.paramRef`; `ImageTrustBundle.spec.publicKeys`, `ImageTrustBundle.spec.trustRoot`, `ImageTrustBundle.spec.trustRoot.transparencyLogURL`, `ImageTrustBundle.spec.trustRoot.certificateAuthorityURL`, `ImageTrustBundle.spec.trustRoot.metadataMirror`, `ImageTrustBundle.spec.trustRoot.rootCertificates`, `ImageTrustBundle.spec.trustRoot.transparencyLogPublicKeys` (one shared spec type for both bundle kinds). Add `+genclient` (with `+genclient:nonNamespaced` on the three cluster-scoped kinds), deepcopy, prerelease-lifecycle (introduced 1.38) and protobuf tags as the neighbouring `MutatingAdmissionPolicy` types do; no status subresource. Field comments must carry the caveats that are part of the contract: label-based selection is only as tamper-resistant as the labels (R3), a namespaced bundle is untrusted input (data-model.md "ImageTrustBundle"), `failurePolicy` covers availability failures only (FR-042), and tag references are verified against the digest served at admission time (spec.md Assumption 1)
- [ ] T005 Register the ten new kinds in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go`
- [ ] T006 Add the internal versions of the same kinds to `pkg/apis/admissionregistration/types.go`, mirroring T004 field for field
- [ ] T007 Register the internal kinds in `pkg/apis/admissionregistration/register.go`
- [ ] T008 Add defaulting funcs to `pkg/apis/admissionregistration/v1alpha1/defaults.go` for the defaults stated in data-model.md `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.namespacedBindingParams`, `ImageVerificationPolicyBinding.spec.paramRef` and `ClusterImageVerificationPolicyBinding.spec.paramRef` (the `parameterNotFoundAction` part); cover them in `pkg/apis/admissionregistration/v1alpha1/defaults_test.go`
- [ ] T009 [P] Add fuzz funcs for the new kinds to `pkg/apis/admissionregistration/fuzzer/fuzzer.go` so round-trip tests honour the defaults and the `trust` / `namespaces` unions (exactly one member set)
- [ ] T010 Run `make update` to generate deepcopy, conversion, defaults, protobuf, swagger docs, clients, informers, listers and apply configurations for the new kinds (outputs listed as GENERATED in plan.md "Source Code"); confirm `go.mod` gained no `require` line and commit generated files unedited
- [ ] T011 Create `pkg/apis/admissionregistration/validation/imageverification.go` with create/update validation for `ImageVerificationPolicy`: every row of the "Validation (write time, FR-004)" table in contracts/api-types.md, with its path and message, enforcing data-model.md `ImageVerificationPolicy.spec.matchImages`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.keys.publicKeys`, `ImageVerificationPolicy.spec.trust.keyless.identities`, `ImageVerificationPolicy.spec.trust.keyless.trustRootRef`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.paramKind`, `ImageVerificationPolicy.spec.namespacedBindingParams`. Export from this file the CEL environment builder for attestation conditions (base versioned environment from `k8s.io/apiserver/pkg/cel/environment` plus variables `attestation`, `image`, `params` typed as in contracts/api-types.md "CEL variables", R14) so the plugin compiles with the identical environment; compile each `conditions[].expression` with it and require `bool`. Pattern syntax is checked by calling the parser from T029 (do T029 first, or stub and replace). Also return the write-time warnings for label selectors named in the contract
- [ ] T012 Add validation for `ImageVerificationPolicyBinding` and `ClusterImageVerificationPolicyBinding` to `pkg/apis/admissionregistration/validation/imageverification.go`: the rule tables under those headings in contracts/api-types.md, enforcing data-model.md `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.paramRef`, `ClusterImageVerificationPolicyBinding.spec.policyName`, `ClusterImageVerificationPolicyBinding.spec.namespaces`, `ClusterImageVerificationPolicyBinding.spec.paramRef`; return the `selector` write-time warning from the contract
- [ ] T013 Add validation for `ImageTrustBundle` and `ClusterImageTrustBundle` (one shared spec validator) to `pkg/apis/admissionregistration/validation/imageverification.go`: the rule table under "ImageTrustBundle / ClusterImageTrustBundle" in contracts/api-types.md, enforcing data-model.md `ImageTrustBundle.spec.publicKeys`, `ImageTrustBundle.spec.trustRoot`, `ImageTrustBundle.spec.trustRoot.transparencyLogURL`, `ImageTrustBundle.spec.trustRoot.certificateAuthorityURL`, `ImageTrustBundle.spec.trustRoot.metadataMirror`, `ImageTrustBundle.spec.trustRoot.rootCertificates`, `ImageTrustBundle.spec.trustRoot.transparencyLogPublicKeys` and the object size bound stated under that entity. Export the trust-root validator so T025 can reuse it for `defaultTrustRoot`. Key and certificate parsing must be the same functions the verifier uses, not a second parser: create the PEM public-key and CA-certificate parse functions for the algorithms in R6 "Key algorithms" in `plugin/pkg/admission/imageverification/verify/keys.go` with tests in `keys_test.go` as part of this task (T041 later adds the signature primitives to that file), and use them from T011 as well
- [ ] T014 Add `pkg/apis/admissionregistration/validation/imageverification_test.go`: table tests in which each contract rule from T011–T013 is rejected with its message at its path and a valid sample of each kind passes, including: both or neither trust members, issuer containing `*`, `http` endpoint, endpoint with user info, `paramRef.namespace` different from the binding's namespace, `Enforce`+`Warn`, pattern with `***` or a scheme, a non-bool CEL expression

### Storage and serving

- [ ] T015 [P] Add REST strategy and storage for `imageverificationpolicies` (cluster-scoped; generation bumped on spec change, which data-model.md uses as the policy version) in `pkg/registry/admissionregistration/imageverificationpolicy/strategy.go`, `strategy_test.go`, `storage/storage.go`, `storage/storage_test.go`, following `pkg/registry/admissionregistration/validatingadmissionpolicybinding/`; `WarningsOnCreate`/`WarningsOnUpdate` return the warnings from T011
- [ ] T016 [P] Add REST strategy and storage for `imageverificationpolicybindings` (namespaced) in `pkg/registry/admissionregistration/imageverificationpolicybinding/strategy.go`, `strategy_test.go`, `storage/storage.go`, `storage/storage_test.go`
- [ ] T017 [P] Add REST strategy and storage for `clusterimageverificationpolicybindings` (cluster-scoped) in `pkg/registry/admissionregistration/clusterimageverificationpolicybinding/strategy.go`, `strategy_test.go`, `storage/storage.go`, `storage/storage_test.go`; warnings from T012
- [ ] T018 [P] Add REST strategy and storage for `imagetrustbundles` (namespaced) in `pkg/registry/admissionregistration/imagetrustbundle/strategy.go`, `strategy_test.go`, `storage/storage.go`, `storage/storage_test.go`
- [ ] T019 [P] Add REST strategy and storage for `clusterimagetrustbundles` (cluster-scoped) in `pkg/registry/admissionregistration/clusterimagetrustbundle/strategy.go`, `strategy_test.go`, `storage/storage.go`, `storage/storage_test.go`
- [ ] T020 Install the five resources under `v1alpha1` in `pkg/registry/admissionregistration/rest/storage_apiserver.go` only when the `ImageVerificationPolicy` gate is on (FR-050); if the existing pattern requires it for alpha-only resources, add their storage version in `pkg/kubeapiserver/default_storage_factory_builder.go`
- [ ] T021 Add etcd storage paths and stub objects for the five resources to `test/integration/etcd/data.go` (gate-dependent entries as the file does for other gated resources)
- [ ] T022 [P] Add `kubectl get` table columns for the five kinds to `pkg/printers/internalversion/printers.go` (policy: actions, failure policy, age; bindings: policy, param; bundles: key count, age) with cases in `pkg/printers/internalversion/printers_test.go`
- [ ] T023 Run `make update` again for `api/openapi-spec/`, `api/discovery/`, `pkg/generated/openapi/` and `staging/src/k8s.io/api/testdata/HEAD/`, then `make verify WHAT="codegen openapi-spec featuregates api-groups"` and `make test WHAT=./pkg/apis/admissionregistration/... ` and `make test WHAT=./pkg/registry/admissionregistration/...`

### Plugin configuration kind

- [ ] T024 Add the internal `Configuration` type, scheme registration and install package in `plugin/pkg/admission/imageverification/apis/imageverification/{doc.go,register.go,types.go,install/install.go}` with the fields of data-model.md `PluginConfiguration` (`verificationTimeout`, `cacheTTL`, `cacheSize`, `defaultTrustRoot`, `allowedNamespacedTrustEndpoints`, `exemptNamespaces`, `registryCredentialsFile`, `caFile`), following `plugin/pkg/admission/eventratelimit/apis/eventratelimit/`
- [ ] T025 Add the versioned kind `imageverification.admission.k8s.io/v1alpha1` `Configuration` with defaults from the table in contracts/plugin-configuration.md in `plugin/pkg/admission/imageverification/apis/imageverification/v1alpha1/{doc.go,register.go,types.go,defaults.go}`; run `make update` for its generated deepcopy/conversion/defaults
- [ ] T026 Add configuration validation in `plugin/pkg/admission/imageverification/apis/imageverification/validation/validation.go` and `validation_test.go`: the "Validation" column of contracts/plugin-configuration.md for every data-model.md `PluginConfiguration` field; `defaultTrustRoot` through the exported validator from T013; `allowedNamespacedTrustEndpoints` entries must be bare `https` origins
- [ ] T027 Implement `LoadConfiguration` in `plugin/pkg/admission/imageverification/config.go` with strict decoding (unknown field or invalid value fails startup naming the field path), defaulting when no config is supplied, and a test in `plugin/pkg/admission/imageverification/config_test.go`

### Shared primitives

- [ ] T028 [P] Define the typed outcome in `plugin/pkg/admission/imageverification/verify/errors.go`: data-model.md `VerificationOutcome.result`, `VerificationOutcome.reason`, `VerificationOutcome.digest`, `VerificationOutcome.cached`, with `reason` as the closed set and class mapping from the "Reason categories" table in contracts/observability.md. No constructor may accept free text: remote content must be unable to reach an outcome (FR-032). Provide the single classifier that maps transport and HTTP errors to `Fail` or `Unavailable` exactly as R13 lists, defaulting to `Fail` for anything unrecognised; unit-test the classifier (401/403/404 → fail; 408/429/5xx, connection refused, deadline → unavailable; blocked destination → fail) in `plugin/pkg/admission/imageverification/verify/errors_test.go`
- [ ] T029 [P] Implement normalization and patterns in `plugin/pkg/admission/imageverification/imageref/imageref.go` and `imageref_test.go`: data-model.md `NormalizedImage` built with `github.com/distribution/reference` per R7; pattern parse/compile/match fully anchored with segment-bound `*` and cross-segment `**` (FR-008, FR-009). Tests are the `imageref` row of the quickstart.md unit-test table plus tag-glob, digest patterns, host with port, and unparsable references (→ `InvalidImageReference`)
- [ ] T030 [P] Implement the decision cache in `plugin/pkg/admission/imageverification/cache/cache.go` and `cache_test.go` per data-model.md `DecisionCacheEntry` and R11: LRU with per-entry TTL, sized and timed from configuration (`cacheTTL: 0` disables), `singleflight` collapse of concurrent misses. The key type has one constructor taking every component of `DecisionCacheEntry` as a required argument, so no caller can build a narrower key (FR-037). `Put` refuses `Unavailable` outcomes (FR-038). Tests: changing any single key component misses; `Unavailable` is never stored; expiry; eviction
- [ ] T031 [P] Define and register the five metrics from the "Metrics" table in contracts/observability.md in `plugin/pkg/admission/imageverification/metrics/metrics.go` (ALPHA stability, legacy registry, registered once and only when the gate is on); no label may carry image names, digests, namespaces or credentials
- [ ] T032 [P] Implement the guarded outbound transport in `plugin/pkg/admission/imageverification/registry/transport.go` and `transport_test.go` per R12 and contracts/plugin-configuration.md "Outbound behaviour": HTTPS only, TLS ≥ 1.2, system roots plus `caFile`, no proxy from environment, no client certificates; `net.Dialer.Control` refusing loopback, link-local, unspecified and multicast addresses after IPv4-in-IPv6 unmapping on every connection (FR-031) with a typed `BlockedDestination` error; `CheckRedirect` capped at 5 hops, HTTPS only, `Authorization` dropped when the host changes (FR-035). The address guard is replaceable only through an unexported hook set from tests in this module (R20), never from configuration. Tests are the `registry` row of the quickstart.md unit-test table, including DNS names resolving to refused addresses and a redirect to one
- [ ] T033 Create the plugin skeleton in `plugin/pkg/admission/imageverification/admission.go`: `PluginName = "ImageVerificationPolicy"`, `Register`, `admission.ValidationInterface` only (never `MutationInterface`, FR-025), initializers for the feature-gate inspector, external informer factory (the five new kinds, Namespaces, ServiceAccounts), loopback client and authorizer, `ValidateInitialization`, and a `Validate` that returns nil immediately when the gate is off without starting informers or creating a transport (R15); with the gate on, `WaitForReady` and a retryable error when informers are not synced
- [ ] T034 Register the plugin in `pkg/kubeapiserver/options/plugins.go`: import, `AllOrderedPlugins` entry after `PodResizeValidator`, `RegisterAllAdmissionPlugins`, and the default-on set (R4); update the expectations in `pkg/kubeapiserver/options/plugins_test.go` and any admission-order golden lists that `make test WHAT=./pkg/kubeapiserver/options` reports
- [ ] T035 Fail kube-apiserver startup when the gate is on but `admissionregistration.k8s.io/v1alpha1` is not served, with the message in contracts/plugin-configuration.md "Enabling", in `cmd/kube-apiserver/app/options/validation.go`; cover both branches in `cmd/kube-apiserver/app/options/validation_test.go`

**Checkpoint**: With the gate and `v1alpha1` on, the five resources can be created, validated, listed and printed; the plugin is registered and inert. User story work can begin

---

## Phase 3: User Story 1 - Enforce signed images cluster-wide (Priority: P1) 🎯 MVP

**Goal**: A key-based policy with `Enforce`, activated by a cluster binding (and additively by namespaced bindings), denies Pods whose in-scope images lack a valid signature over the resolved digest, on create, update and ephemeral-container paths

**Independent Test**: With one key-based policy activated for a namespace, submit a Pod with a correctly signed image (admitted), an unsigned image (denied), an image signed by a different key (denied), and an image outside the policy's image patterns (admitted, out of scope)

### Tests for User Story 1 ⚠️

> Write these first; they fail until the implementation tasks below are done

- [ ] T036 [P] [US1] Add `test/integration/apiserver/imageverification/main_test.go` and `fixtures_test.go` (R20): start an in-process API server with the gate, `admissionregistration.k8s.io/v1alpha1` and audit logging to a readable sink; an `httptest` TLS registry serving manifests, referrers and cosign tag-scheme artifacts with a per-path request counter and switchable failure modes (down, 5xx, 401, 404, slow, redirect); helpers that generate keys and produce cosign simple-signing signatures for a digest; installation of the test-only address-guard hook from T032 so the loopback registry is reachable
- [ ] T037 [US1] Add `test/integration/apiserver/imageverification/keyed_test.go` covering US1 acceptance scenarios 1–8 and the US1 expectations in the `keyed_test.go` row of quickstart.md section 3: signed → admitted with the decision annotation in the audit event; unsigned, wrong key and other-digest signature → 403 naming policy, binding and image; unsigned init container and unsigned ephemeral container → denied; out-of-scope image → admitted with no annotation; label-only Pod update of a now-non-compliant Pod → not denied; image-changing update → verified; a namespace-only principal deleting, editing and adding namespaced bindings does not lift the cluster binding; a Pod in `kube-system` is not evaluated; the admitted Pod is byte-identical to the submitted one (SC-009); gate off → resources 404 and no registry request

### Implementation for User Story 1

- [ ] T038 [P] [US1] Implement image extraction and update diff in `plugin/pkg/admission/imageverification/podimages.go` and `podimages_test.go`: all containers, init containers and ephemeral containers on create; on update only containers added or whose image string changed, compared by kind and name (FR-006, FR-010, R16); each as a data-model.md `NormalizedImage`
- [ ] T039 [P] [US1] Implement the OCI distribution client in `plugin/pkg/admission/imageverification/registry/client.go` and `client_test.go` behind a small `Client` interface (R5), on the transport from T032: tag → digest resolution by manifest HEAD (FR-015), manifest/index and blob GET with digest verification of every fetched body, bearer-token flow where the realm goes through the same guarded transport, the fixed limits in contracts/plugin-configuration.md "Fixed limits" enforced with size-capped readers and a per-request byte budget (→ `LimitExceeded`, FR-033), and all errors passed through the classifier from T028 (404 on the image → `ImageNotFound`, 401/403 → `RegistryUnauthorized`). Response bodies and header values are never placed in errors (FR-032)
- [ ] T040 [US1] Implement signature discovery in `plugin/pkg/admission/imageverification/registry/discovery.go` and `discovery_test.go` per R6 "Discovery": OCI 1.1 Referrers API for the resolved digest, referrers tag-schema fallback on 404, and the cosign `sha256-<hex>.sig` tag scheme; candidate count capped per the fixed limits; a definite "nothing found" is `NoSignature`, never `Unavailable` (FR-042)
- [ ] T041 [P] [US1] Add signature verification primitives to `plugin/pkg/admission/imageverification/verify/keys.go` and `keys_test.go` (parse functions exist from T013) for exactly the algorithms and hash choices in R6 "Key algorithms"; any other key type or an RSA key below 2048 bits is rejected, not downgraded
- [ ] T042 [US1] Implement cosign simple-signing verification in `plugin/pkg/admission/imageverification/verify/cosign.go` and `cosign_test.go`: signature from the layer annotation verified over the payload blob, and the payload's `critical.image.docker-manifest-digest` must equal the resolved digest (FR-017); negative tests for a valid signature made for another digest, a wrong key, and a tampered payload
- [ ] T043 [US1] Implement Sigstore bundle JSON parsing for the `messageSignature` form with a public-key verification material in `plugin/pkg/admission/imageverification/verify/bundle.go` and `bundle_test.go`, binding the message digest to the resolved image digest (FR-017); unknown media types or versions are "no acceptable signature" (R6)
- [ ] T044 [US1] Commit golden key-based artifacts produced by real `cosign sign` (tag-scheme signature and referrer bundle, with their public key) under `plugin/pkg/admission/imageverification/verify/testdata/` and add golden-vector tests to `plugin/pkg/admission/imageverification/verify/cosign_test.go` and `bundle_test.go`; record the exact cosign version and commands in a comment at the top of the test. If `cosign` cannot be run, leave this task open and say so; do not substitute vectors made by this code's own helpers and call them golden
- [ ] T045 [US1] Add the verification entry point in `plugin/pkg/admission/imageverification/verify/verify.go` and `verify_test.go`: a `Verifier` interface (R5) that takes a resolved image, discovered material and a resolved-trust value and returns a data-model.md `VerificationOutcome`; key mode passes iff at least one signature verifies under at least one trusted key (FR-018), and an empty key set can never pass. Until US4 and US5 land it must fail closed: keyless trust → `SignatureInvalid`, any required attestation → `AttestationMissing`
- [ ] T046 [US1] Add trust resolution for inline keys in `plugin/pkg/admission/imageverification/params.go`: a `ResolvedTrust` value holding trust mode, the trusted keys, parameter identity (`inline` here) and trust-root material digest, i.e. exactly the trust-dependent components of data-model.md `DecisionCacheEntry`. This one value is what the verifier consumes and what the cache key is later derived from; nothing may rebuild either from the policy separately. Until US3 lands, a binding that carries a `paramRef` resolves to `Fail` with `ParamsNotPermitted` rather than falling back to inline keys (data-model.md "Trust resolution for a pair": an unusable `paramRef` is never a silent fallback)
- [ ] T047 [P] [US1] Implement registry credential lookup in `plugin/pkg/admission/imageverification/credentials.go` and `credentials_test.go` (FR-034, FR-035, R12): keyrings in the order Pod `imagePullSecrets` → ServiceAccount `imagePullSecrets` (Secrets fetched by name with the loopback client, in the Pod's namespace only, as listed in contracts/authorization.md "Access the plugin itself uses") → `registryCredentialsFile` keyring → anonymous; `pkg/credentialprovider` matching decides which registry a credential may be sent to; report whether namespace-sourced credentials were used so the cache key's credential-scope component can be set. Test that a Secret name is never looked up in another namespace and that no credential value appears in any returned error
- [ ] T048 [P] [US1] Implement the decision record in `plugin/pkg/admission/imageverification/decision.go` and `decision_test.go`: data-model.md `DecisionRecord` with its request-level outcome derivation (`allow`, `deny`, `fail-open`; `exempt` arrives in US7), JSON encoding and size bound with the `truncated` marker per contracts/observability.md "Audit annotation", and the denial message for every reason in contracts/observability.md "Denial message" (first 5 images, then `and N more`). Messages are assembled only from policy, binding, normalized reference, digest and the reason enum (FR-032, FR-049); test that a registry-supplied string cannot appear in a message or annotation
- [ ] T049 [US1] Implement dispatch in `plugin/pkg/admission/imageverification/dispatch.go` and `dispatch_test.go` following data-model.md "Applicability of a (policy, binding) pair" and "Request outcome": skip namespaces in `exemptNamespaces` before any other work (FR-014); collect pairs from cluster bindings (`namespaces` matched on the Namespace's real name or labels, `excludedNames`, `objectSelector`) and from namespaced bindings in the Pod's own namespace only (FR-011); apply the policy's `matchConstraints`; select in-scope images by compiled `matchImages` patterns (compiled once per policy generation); evaluate every pair independently so no binding can relax another (FR-012); for each in-scope image resolve the digest, discover and verify under one `verificationTimeout` deadline for the whole request (FR-040); under `Enforce`, deny unless every image passed, with `Unavailable` admitted only when `failurePolicy` is `Ignore` and every `Fail` denied regardless of `failurePolicy` (FR-024, FR-041, FR-042). Unit tests with fakes for registry and verifier cover the pair-selection matrix, mixed-scope Pods, a dangling `policyName` (no effect), and each `Fail` reason staying a denial under `Ignore`
- [ ] T050 [US1] Wire Pod handling into `Validate` in `plugin/pkg/admission/imageverification/admission.go` and `admission_test.go`: handle `pods` CREATE/UPDATE and `pods/ephemeralcontainers` UPDATE, ignore every other subresource (R16), build the plugin's registry client, verifier and credentials from configuration at initialization, call dispatch, return the 403 from T048 on deny, and write the `image-verification.k8s.io/decision` audit annotation only when at least one policy applied (FR-046; no annotation for US1 scenario 6)
- [ ] T051 [US1] Add the admission warning on CREATE/UPDATE of either binding kind when `policyName` does not resolve (text in contracts/api-types.md "Admission warnings on write", R18) in `plugin/pkg/admission/imageverification/admission.go`, with a case in `admission_test.go`

**Checkpoint**: US1 is functional: key-based enforcement on every image-setting path, tamper-resistant operator activation, typed fail/unavailable handling, SSRF guard and credential scoping in place. T037 passes

---

## Phase 4: User Story 2 - Trial a policy before enforcing it (Priority: P2)

**Goal**: `Warn` and `Audit` actions admit non-compliant Pods while surfacing the would-be denial; decision counters show per-policy results by action

**Independent Test**: Activate a policy in warn mode, submit a Pod with an unsigned in-scope image, confirm it is admitted, the submitter sees a warning, and the audit record carries the would-be denial; switch to enforce and confirm the same Pod is now denied

### Tests for User Story 2 ⚠️

- [ ] T052 [US2] Extend `test/integration/apiserver/imageverification/keyed_test.go` with US2 acceptance scenarios 1–4: `Warn` → admitted with a warning header naming policy, image, digest and reason; `Audit` → admitted, no warning, annotation carries the failed result; `Enforce`+`Audit` → each takes effect; switching the same policy object from `Warn` to `Enforce` denies the same Pod on the next request; `apiserver_image_verification_decisions_total` moves by policy, action and result

### Implementation for User Story 2

- [ ] T053 [US2] Make action handling per policy in `plugin/pkg/admission/imageverification/dispatch.go` and `dispatch_test.go` honour data-model.md `ImageVerificationPolicy.spec.validationActions` (R17): only pairs whose policy lists `Enforce` can deny; every listed action takes effect; the decision record is written whatever the actions. The verification outcome must not depend on the action, so an image that failed under `Warn` is not remembered as allowed when the policy changes to `Enforce` (US2 scenario 3)
- [ ] T054 [US2] Emit warnings in `plugin/pkg/admission/imageverification/decision.go` and `decision_test.go` per contracts/observability.md "Warning (`Warn`)": same detail text as the denial with the stated prefix, sent through the apiserver warning recorder, at most one per (policy, image) per request, none under `Audit` (FR-047)
- [ ] T055 [US2] Record `apiserver_image_verification_decisions_total` once per (pair, image, action) in `plugin/pkg/admission/imageverification/dispatch.go`, using the helpers in `plugin/pkg/admission/imageverification/metrics/metrics.go` (FR-048)

**Checkpoint**: US1 and US2 work; a policy can be staged through `Audit` → `Warn` → `Enforce` without being recreated

---

## Phase 5: User Story 6 - Stay available when a registry is having a bad day (Priority: P2)

**Goal**: Availability failures follow `failurePolicy` and are always visible as fail-open; definite decisions are cached and reused only under identical inputs; total added latency is bounded

**Independent Test**: Make the registry unreachable; confirm a policy set to ignore failures admits the Pod with a fail-open audit record and counter increment, and a policy set to fail denies it. Separately, admit the same image twice under identical conditions and confirm the second decision does not repeat signature retrieval

**Ordering note**: US6 is placed before US3 (both P2) so that delegation lands on an existing cache and its isolation tests (US3 scenarios 3 and 7) exercise real cache behaviour

### Tests for User Story 6 ⚠️

- [ ] T056 [US6] Add `test/integration/apiserver/imageverification/availability_test.go` covering US6 acceptance scenarios 1–7 as listed in the `availability_test.go` row of quickstart.md section 3: registry down + `Ignore` → admitted, `"outcome":"fail-open"`, fail-open counter +1; registry down + `Fail` → 403 with the unavailable-class message; reachable registry answering 404 for signatures under `Ignore` → 403; 401 under `Ignore` → 403; after a fail-open admission and registry recovery the same image is verified fresh (registry request counter moves); a second identical digest-pinned request makes zero registry requests and a second identical tag request makes only the manifest HEAD (SC-006); a registry slower than the timeout returns within `verificationTimeout` + 1s (SC-007)

### Implementation for User Story 6

- [ ] T057 [US6] Wire the decision cache into `plugin/pkg/admission/imageverification/dispatch.go` and `dispatch_test.go` (FR-036..FR-039, R11): build the key with the constructor from T030 from the normalized repository, resolved digest, policy UID and generation, the `ResolvedTrust` value from T046, and the Pod's namespace when T047 reports namespace-sourced credentials; look up only after scope matching, binding selection and tag → digest resolution have run for this request (FR-039); store `Pass`/`Fail` only; collapse concurrent misses with the cache's `singleflight`, making sure a shared flight's `Unavailable` or cancelled result is returned to its waiters but not stored. Unit tests: fail-open is not cached; a `Fail` cached under one policy generation is not served after the policy changes; two namespaces using namespace-sourced credentials do not share an entry
- [ ] T058 [US6] Bound per-request work in `plugin/pkg/admission/imageverification/dispatch.go` (R13, contracts/plugin-configuration.md "Fixed limits"): verify images with parallelism 8 under the single request deadline, share the 64 MiB byte budget across them, and turn an expired deadline into `Unavailable` with reason `Timeout` for every unfinished image so `failurePolicy` decides (US6 scenario 7); test with a blocking fake that the call returns at the deadline
- [ ] T059 [US6] Make fail-open and cache behaviour observable in `plugin/pkg/admission/imageverification/dispatch.go` and `plugin/pkg/admission/imageverification/metrics/metrics.go` (FR-048, contracts/observability.md "Metrics" and "Logs"): `apiserver_image_verification_fail_open_total` per image admitted through `Ignore`, `apiserver_image_verification_cache_requests_total` per lookup, `apiserver_image_verification_duration_seconds` per image and pair with `cached` label, the `cached` flag in the decision record, and a V(2) structured log line for each deny and fail-open request

**Checkpoint**: US1, US2 and US6 work; an unreachable registry is survivable and visible, and repeat admissions are served from cache

---

## Phase 6: User Story 3 - Namespace owners bring their own keys (Priority: P2)

**Goal**: A policy that explicitly allows it can be bound by a namespace owner to a parameter object in their own namespace; trust is isolated per namespace and tenant bindings can only add requirements

**Independent Test**: Two namespaces each bind the same delegating policy with different keys. Verify each namespace's Pods pass only with that namespace's key, that neither namespace's setup changes outcomes in the other, and that neither can loosen an operator-activated policy

### Tests for User Story 3 ⚠️

- [ ] T060 [US3] Add `test/integration/apiserver/imageverification/delegation_test.go` covering US3 acceptance scenarios 1–8 as listed in the `delegation_test.go` row of quickstart.md section 3, with tenants acting through namespace-scoped RBAC only (Role from R19): A's key admits in A; B-only signature denied in A; a digest just admitted in B under B's key is denied in A (no cache reuse across parameters, SC-004); A's binding with any selector has no effect on Pods in B; operator cluster binding still denies when only the tenant key matches (SC-005); a policy with `namespacedBindingParams: Forbidden` bound with a tenant `paramRef` fails closed and the write returns the contract warning; rotating the key in the tenant's `ImageTrustBundle` and in a `ConfigMap` parameter denies the old-key image on the very next request; missing parameter with default not-found action and a parameter with no keys both deny; a namespaced binding cannot be created with `paramRef.namespace` naming another namespace

### Implementation for User Story 3

- [ ] T061 [US3] Implement parameter resolution rules in `plugin/pkg/admission/imageverification/params.go` and `params_test.go` per R10 and the "usable" definition under data-model.md "Trust resolution for a pair", driven by data-model.md `ImageVerificationPolicy.spec.paramKind`, `ImageVerificationPolicy.spec.namespacedBindingParams`, `ImageVerificationPolicyBinding.spec.paramRef` and `ClusterImageVerificationPolicyBinding.spec.paramRef`: a namespaced binding resolves a namespaced kind in its own namespace only, re-checked at evaluation and not just at write time (FR-027); a cluster binding with a namespaced `paramKind` requires an explicit `paramRef.namespace` and is never defaulted to the Pod's namespace; violations give `ParamsNotPermitted` or `ParamsInvalid`; a missing object follows `parameterNotFoundAction` (`Deny` → `ParamsNotFound`, `Allow` → the pair is skipped) (FR-028). This replaces the blanket `ParamsNotPermitted` from T046. Table-test every row and every violation
- [ ] T062 [US3] Load parameter objects and extract keys in `plugin/pkg/admission/imageverification/params.go` and `params_test.go`: `ImageTrustBundle`/`ClusterImageTrustBundle` through listers reading data-model.md `ImageTrustBundle.spec.publicKeys`; `ConfigMap` by a direct loopback GET of only the named object, reading the key defined in data-model.md "ConfigMap as parameter object" (`data.publicKeys`), where a missing key, no parsable key or any unparsable block is `ParamsInvalid` (contracts/api-types.md "ConfigMap as parameter"). When a parameter is usable the trusted key set is the parameter's keys only, never merged with the policy's inline keys, and an empty set fails (FR-018, US3 scenario 8). Put the object's GVK, namespace, name, UID and resourceVersion into `ResolvedTrust` so the cache key from T057 changes on rotation without any invalidation code (US3 scenario 7)
- [ ] T063 [US3] Add a unit test in `plugin/pkg/admission/imageverification/dispatch_test.go` proving cache isolation under delegation (FR-037): same repository, digest and policy with two different parameter objects never share an entry in either direction (pass or fail), and the same parameter object at a new resourceVersion misses
- [ ] T064 [US3] Add the admission warning on write of a namespaced binding whose `paramRef` the policy does not permit (text in contracts/api-types.md "Admission warnings on write", R18) in `plugin/pkg/admission/imageverification/admission.go` and `admission_test.go`

**Checkpoint**: US1, US2, US6 and US3 work; tenants manage their own keys and cannot affect other namespaces or operator activations

---

## Phase 7: User Story 4 - Keyless verification tied to a build identity (Priority: P3)

**Goal**: A keyless policy passes only signatures whose certificate chains to the resolved trust root, carries verified transparency-log evidence of signing time, and matches a configured `{issuer, subject}` entry

**Independent Test**: With a keyless policy listing one issuer/subject pair, submit images signed by a matching identity (admitted), by the right subject under a different issuer (denied), and by a different subject under the right issuer (denied)

### Tests for User Story 4 ⚠️

- [ ] T065 [US4] Extend `test/integration/apiserver/imageverification/fixtures_test.go` with a fake certificate authority issuing short-lived code-signing leaf certificates with chosen issuer extension and SAN, a fake transparency-log key producing signed entry timestamps, keyless signing helpers for both carriers in R6, and TLS trust endpoints serving the CA and log-key paths named in R8
- [ ] T066 [US4] Add `test/integration/apiserver/imageverification/keyless_test.go` covering US4 acceptance scenarios 1–6 as listed in the `keyless_test.go` row of quickstart.md section 3, plus: a namespaced `ImageTrustBundle` whose `trustRoot` endpoint is not in `allowedNamespacedTrustEndpoints` → denied with `TrustRootNotPermitted` even under `failurePolicy: Ignore`, with no request made to that endpoint (SC-010); the same bundle admitted once the origin is approved; a trust endpoint that resolves to a link-local address is never contacted

### Implementation for User Story 4

- [ ] T067 [US4] Implement certificate and identity checks in `plugin/pkg/admission/imageverification/verify/keyless.go` and `keyless_test.go` per R6 "Keyless": chain to the resolved roots/intermediates with the code-signing EKU, evaluated at the proven signing time; issuer from the Fulcio extensions (v2, falling back to v1); subject from the single SAN; identity match per data-model.md `ImageVerificationPolicy.spec.trust.keyless.identities` and FR-020, with issuer compared byte-for-byte and the subject pattern anchored to the whole value, both within the same entry. Outcomes: `CertificateUntrusted` or `IdentityMismatch`. Tests: US4 scenarios 2–4, issuer differing by one character or a trailing slash, subject prefix and suffix look-alikes, a certificate with several SANs
- [ ] T068 [US4] Implement transparency-log evidence checks in `plugin/pkg/admission/imageverification/verify/keyless.go` and `keyless_test.go` per R6: verify the signed entry timestamp with a trust-root log key selected by key ID, require the entry to bind this signature, this certificate and this payload hash, and require the integrated time to lie inside the certificate's validity (FR-019). Missing evidence, RFC 3161-only evidence and v2 tile-log entries are "no acceptable signature". Negative tests for an entry copied from another signature and for a time outside validity
- [ ] T069 [US4] Extend `plugin/pkg/admission/imageverification/verify/cosign.go` and `plugin/pkg/admission/imageverification/verify/bundle.go` (and their tests) to carry keyless material: certificate, chain and log bundle from cosign layer annotations, and certificate plus `tlogEntries` from Sigstore bundle JSON; add golden keyless artifacts produced by real `cosign` under `plugin/pkg/admission/imageverification/verify/testdata/` under the same rule as T044
- [ ] T070 [US4] Implement trust-root material resolution in `plugin/pkg/admission/imageverification/trustroot/trustroot.go` and `trustroot_test.go` behind a `Resolver` interface (R5, R8) producing data-model.md `ResolvedTrustRoot`: inline `rootCertificates` and `transparencyLogPublicKeys` first; otherwise fetch from `certificateAuthorityURL` and `transparencyLogURL` over the guarded transport from T032 with size caps; cache per bundle UID+resourceVersion or configuration hash, refresh hourly, keep the last good value on refresh failure, and return `TrustRootUnavailable` only when there is no previous value; unusable material → `TrustRootInvalid`; a refused address → `BlockedDestination`. Until T075 lands, a trust root that sets `metadataMirror` resolves to `TrustRootInvalid`; it must not be accepted with the field ignored (R8 risk b)
- [ ] T071 [US4] Implement trust-root selection in `plugin/pkg/admission/imageverification/params.go` and `params_test.go` in the order of FR-021 and R8: the binding's usable parameter object if it carries data-model.md `ImageTrustBundle.spec.trustRoot`; else the `ClusterImageTrustBundle` named by `ImageVerificationPolicy.spec.trust.keyless.trustRootRef` (missing → `TrustRootInvalid`); else `PluginConfiguration.defaultTrustRoot`. For a namespaced bundle, honour `trustRoot` only if it names at least one endpoint and every endpoint origin (transparency log, certificate authority, metadata mirror) is in `PluginConfiguration.allowedNamespacedTrustEndpoints`; otherwise `TrustRootNotPermitted`, decided before any connection is attempted (FR-029). Put the resolved material digest into `ResolvedTrust`
- [ ] T072 [US4] Replace the keyless fail-closed stub from T045 in `plugin/pkg/admission/imageverification/verify/verify.go` and `verify_test.go`: a keyless signature passes only if T067 and T068 both hold and the signature is over the resolved digest (FR-017, FR-019); wire the resolver from T070 into plugin initialization in `plugin/pkg/admission/imageverification/admission.go`
- [ ] T073 [US4] Add the admission warning on write of a namespaced `ImageTrustBundle` whose `trustRoot` is not fully within the approved endpoint set (text at the end of "ImageTrustBundle / ClusterImageTrustBundle" in contracts/api-types.md) in `plugin/pkg/admission/imageverification/admission.go` and `admission_test.go`
- [ ] T074 [US4] Add a cache-identity unit test in `plugin/pkg/admission/imageverification/dispatch_test.go`: the same digest and policy under two different resolved trust roots never share a cache entry, and a refreshed trust root with different material misses
- [ ] T075 [US4] Implement the metadata-mirror (TUF) client in `plugin/pkg/admission/imageverification/trustroot/tuf.go` and `tuf_test.go` per R8 for data-model.md `ImageTrustBundle.spec.trustRoot.metadataMirror`: root rotation chain from the supplied initial root, timestamp → snapshot → targets with threshold signatures, expiry and rollback checks, then read the Sigstore `trusted_root.json` target into `ResolvedTrustRoot`; remove the `TrustRootInvalid` stub from T070. This is the last, separable increment: if it is dropped from Alpha, change T013's validation to reject `metadataMirror` and update contracts/api-types.md to match, rather than leaving the stub

**Checkpoint**: Keyless policies work against the default, a cluster or (when approved) a namespaced trust root

---

## Phase 8: User Story 5 - Require attestations with conditions (Priority: P3)

**Goal**: A policy can require attestations by predicate type and evaluate CEL conditions over verified attestations only

**Independent Test**: With a policy requiring a provenance attestation and a condition on the builder identity, submit images with a matching attestation (admitted), no attestation (denied), an attestation with a different builder (denied), and an attestation not signed by a trusted identity (denied)

### Tests for User Story 5 ⚠️

- [ ] T076 [US5] Add `test/integration/apiserver/imageverification/attestation_test.go` (with DSSE attestation helpers added to `fixtures_test.go`) covering US5 acceptance scenarios 1–5 as listed in the `attestation_test.go` row of quickstart.md section 3: matching attestation passes; missing type, attestation signed by an untrusted key, attestation for another digest, false condition and erroring condition all deny, each also under `failurePolicy: Ignore`; a condition reading `params` sees the binding's parameter object; the denial for a false condition shows the policy author's `message` and nothing from the attestation; an attestation over 4 MiB denies with `LimitExceeded`

### Implementation for User Story 5

- [ ] T077 [P] [US5] Implement DSSE envelope and in-toto statement handling in `plugin/pkg/admission/imageverification/verify/dsse.go` and `dsse_test.go` per R6 "Attestations": payload type check, signature over the DSSE pre-authentication encoding verified with the same key or keyless path as signatures, and `subject[].digest` must contain the resolved digest (FR-022). Negative tests: signature computed over the raw payload instead of the PAE, wrong payload type, subject for another digest
- [ ] T078 [US5] Extend `plugin/pkg/admission/imageverification/registry/discovery.go` and `discovery_test.go` to discover attestations (cosign `sha256-<hex>.att` layers and referrer bundles with `dsseEnvelope`) under the attestation size and count limits in contracts/plugin-configuration.md "Fixed limits"; extend `plugin/pkg/admission/imageverification/verify/bundle.go` to parse the `dsseEnvelope` form
- [ ] T079 [P] [US5] Implement condition compilation and evaluation in `plugin/pkg/admission/imageverification/cel.go` and `cel_test.go` per R14, using the environment builder exported in T011: compile per policy generation, bind `attestation`, `image` and `params` as in contracts/api-types.md "CEL variables", apply the per-expression and per-request runtime cost budgets admission policies use, and return `ConditionFailed` (with the condition index and static `message`) or `ConditionError` for an evaluation error, cost overrun or non-bool result (FR-023). `ConditionError` is a `Fail`, never `Unavailable`
- [ ] T080 [US5] Replace the attestation fail-closed stub from T045 in `plugin/pkg/admission/imageverification/verify/verify.go` and `verify_test.go` per data-model.md `ImageVerificationPolicy.spec.attestations` and "Image passes a pair": only attestations accepted by T077 are ever handed to conditions, so unverified or mismatched ones are invisible (FR-022); a requirement is met when at least one accepted attestation of its `predicateType` satisfies all its conditions; none accepted → `AttestationMissing`. Thread compiled conditions and the resolved parameter object through `plugin/pkg/admission/imageverification/dispatch.go`

**Checkpoint**: Signature and attestation requirements are both enforced

---

## Phase 9: User Story 7 - Controlled exemption during onboarding and break-glass (Priority: P3)

**Goal**: A namespace carrying the exemption annotation is out of scope for all policies; only principals with the dedicated permission can change that annotation; every exempt admission is recorded and counted

**Independent Test**: Mark a namespace exempt as an authorized principal and confirm an unsigned in-scope image is admitted with the exemption recorded; attempt to set the marker with only namespace-level permissions and confirm it is refused

### Tests for User Story 7 ⚠️

- [ ] T081 [US7] Add `test/integration/apiserver/imageverification/exemption_test.go` covering US7 acceptance scenarios 1–4 as listed in the `exemption_test.go` row of quickstart.md section 3: a principal granted the ClusterRole in contracts/authorization.md sets the annotation → unsigned in-scope Pod admitted with `{"outcome":"exempt",...}` and the exempt counter +1; a principal with `*` on core `namespaces` but without the `exempt` grant is refused with the contract's 403 text when adding the annotation on Namespace create, on update, via patch and via server-side apply, and equally when changing or removing an existing one; a grant scoped by `resourceNames` to another namespace does not help; removing the annotation restores verification on the next Pod; values `"True"`, `"1"` and `"true "` give no exemption; Namespace updates that leave the annotation untouched need no extra permission; with the gate off the annotation check does not run

### Implementation for User Story 7

- [ ] T082 [P] [US7] Implement exemption evaluation and write authorization in `plugin/pkg/admission/imageverification/exemption.go` and `exemption_test.go` (R9, FR-043, FR-044): `isExempt` reads the Namespace from the informer and is true only for the exact value defined in data-model.md "Namespace (existing kind, one new reserved annotation)"; `authorizeAnnotationChange` compares old and new Namespace objects, treating absent as a distinct value, and on any difference issues the authorizer check with the attributes in the "Exemption permission" table of contracts/authorization.md, rejecting with that contract's message unless the decision is an explicit allow (authorizer error or no-opinion is a refusal)
- [ ] T083 [US7] Wire exemption into `plugin/pkg/admission/imageverification/admission.go`, `dispatch.go` and `decision.go` (with test cases in `admission_test.go` and `decision_test.go`): handle `namespaces` CREATE and UPDATE with T082's check when the gate is on; at Pod admission evaluate the exemption per request, after the `exemptNamespaces` skip and before any registry work and never from the decision cache (FR-039); write the exempt form of the audit annotation from contracts/observability.md and set the `exempt` outcome of data-model.md `DecisionRecord` (FR-045); increment `apiserver_image_verification_exempt_total` only when at least one active binding would otherwise have selected the Pod's namespace, so the counter and annotation mean "verification was skipped"

**Checkpoint**: All seven user stories are functional and independently testable

---

## Phase 10: Polish & Cross-Cutting Concerns

**Purpose**: Checks that span stories, and the repository's own gates

- [ ] T084 [P] Add a leak test in `plugin/pkg/admission/imageverification/admission_test.go` that drives a request through fakes returning marker strings in registry bodies, registry headers, token-realm responses, pull-secret passwords and attestation payloads, then asserts no marker appears in the admission error, warnings, audit annotation, metric labels or captured `klog` output at V(4) (FR-032, FR-035, contracts/observability.md "Logs")
- [ ] T085 [P] Add per-image V(4) step logging with host and HTTP status only, per contracts/observability.md "Logs", in `plugin/pkg/admission/imageverification/dispatch.go` and `plugin/pkg/admission/imageverification/registry/client.go`; T084 must still pass
- [ ] T086 Run `make update` until a second run leaves no diff, then `hack/verify-boilerplate.sh` and `make verify WHAT="codegen openapi-spec featuregates api-groups golangci-lint vendor"` (quickstart.md section 1); confirm `go.mod` has no new `require` line and no file under `staging/` imports `k8s.io/kubernetes`
- [ ] T087 Run the unit and integration suites from quickstart.md sections 2 and 3 (`make test WHAT=./pkg/apis/admissionregistration/...`, `./pkg/registry/admissionregistration/...`, `./plugin/pkg/admission/imageverification/...`, `./pkg/kubeapiserver/options`, `./cmd/kube-apiserver/app/options`; `make test-integration WHAT=./test/integration/apiserver/imageverification` and `WHAT=./test/integration/etcd`) and fix what fails
- [ ] T088 Run a full `make verify` and resolve findings; report any check that could not be run in the environment instead of marking it passed
- [ ] T089 Walk through quickstart.md section 4 (manual end-to-end check) on a local cluster if `kind`/`cosign` and a non-loopback HTTPS registry are available, and record the result against SC-002; if they are not available, state that the manual check was not performed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies
- **Foundational (Phase 2)**: Depends on Setup; blocks all user stories
- **US1 (Phase 3)**: Depends on Foundational. Every later story builds on its pipeline (`dispatch.go`, `verify.go`, `params.go`, `decision.go`)
- **US2 (Phase 4)**: Depends on US1
- **US6 (Phase 5)**: Depends on US1; independent of US2
- **US3 (Phase 6)**: Depends on US1 and, for its cache-isolation scenarios, US6
- **US4 (Phase 7)**: Depends on US1; its namespaced trust-root cases depend on US3; its cache test (T074) on US6
- **US5 (Phase 8)**: Depends on US1; keyless-signed attestations additionally need US4; `params` in conditions needs US3
- **US7 (Phase 9)**: Depends on US1 only
- **Polish (Phase 10)**: Depends on all stories being delivered

### Story completion order

```text
Setup → Foundational → US1 ─┬─▶ US2
                            ├─▶ US6 ──▶ US3 ──▶ US4 ──▶ US5
                            └─▶ US7
```

### Within Phase 2

- T004 → T005, T006 → T007 → T008 → T010; T009 any time after T006
- T029 (pattern parser) before T011; T013 creates the key and certificate parsers that T011's key rule also calls, so write T011's key rule once T013's parsers exist
- T011 → T012 → T013 → T014 (same file)
- T015–T019 after T010 and T011–T013; T020 after T015–T019; T021, T023 after T020
- T024 → T025 → T026 → T027; T026 needs T013
- T033 needs T010 (informers) and T027; T034 needs T033

### Within Each User Story

- The story's integration test is written first and fails until the story is implemented
- US1: T038, T039, T041, T047, T048 are independent; T040 after T039; T042 → T043 → T044 after T041; T045 after T042, T043; T046 after T041; T049 after T038, T040, T045, T046, T047, T048; T050 after T049; T051 after T050
- Tasks that touch `dispatch.go`, `admission.go`, `params.go`, `verify.go` or `decision.go` are sequential across the whole feature; these files are shared by every story

### Parallel Opportunities

- Phase 2: T015–T019 (five registry packages), T022; T028–T032 (five independent packages); the plugin-configuration chain T024–T027 can run alongside the API/registry chain
- US1: T036 alongside T038, T039, T041, T047, T048
- After US1: US2, US6 and US7 are logically independent but all edit `dispatch.go`; run them in parallel only with someone owning merges in that file
- US5: T077 and T079 in parallel

---

## Parallel Example: User Story 1

```bash
# After Phase 2, start together (different files, no mutual dependencies):
Task: "T036 Integration fixtures in test/integration/apiserver/imageverification/fixtures_test.go"
Task: "T038 Image extraction and update diff in plugin/pkg/admission/imageverification/podimages.go"
Task: "T039 OCI distribution client in plugin/pkg/admission/imageverification/registry/client.go"
Task: "T041 Key parsing and signature primitives in plugin/pkg/admission/imageverification/verify/keys.go"
Task: "T047 Credential lookup in plugin/pkg/admission/imageverification/credentials.go"
Task: "T048 Decision record and messages in plugin/pkg/admission/imageverification/decision.go"
```

## Parallel Example: Foundational

```bash
Task: "T015 imageverificationpolicy registry package"
Task: "T016 imageverificationpolicybinding registry package"
Task: "T017 clusterimageverificationpolicybinding registry package"
Task: "T018 imagetrustbundle registry package"
Task: "T019 clusterimagetrustbundle registry package"
Task: "T028 verify/errors.go"   Task: "T029 imageref/"   Task: "T030 cache/"   Task: "T031 metrics/"   Task: "T032 registry/transport.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 and Phase 2
2. Phase 3 (US1)
3. **Stop and validate**: T037 passes; quickstart.md section 4 rows for `ok`, `bad`, `other`, `kubectl label` and `ssrf` behave as stated
4. The MVP is already safe to turn on as an alpha: outbound guard, credential scoping, fixed limits, the fail/unavailable split and tamper-resistant activation are all in Phases 2–3, not deferred. What it lacks is caching (every admission verifies), warn/audit staging, delegation, keyless, attestations and the exemption; policies asking for keyless trust, attestations or parameters are denied, not ignored

### Incremental Delivery

Matches the separable commits plan.md lists in its Constitution Check:

1. API types + registry (T001–T023)
2. Plugin skeleton, configuration and key-based path (T024–T051) → MVP
3. Warn/Audit (US2) → staged rollout possible
4. Cache and availability (US6) → production latency
5. Delegation (US3)
6. Keyless (US4), with the TUF mirror client (T075) as its own final commit
7. Attestations (US5)
8. Exemption (US7)

### Parallel Team Strategy

1. One person owns the API/registry chain (T004–T023), one the plugin configuration and shared primitives (T024–T032)
2. For US1, split along package lines: `registry/`, `verify/`, and the dispatcher with `decision.go`/`credentials.go`
3. After US1: US7 and US2 are small and can be taken by one person while another does US6 → US3; US4 and US5 share `verify/` and go to whoever owned it in US1

---

## Notes

- Decisions made while generating this list, with nobody available to ask:
  - **Tests are included** (see the Tests line at the top).
  - **Phase order among equal priorities**: US2, then US6, then US3 (spec order is US2, US3, US6). Reason in the Phase 5 ordering note.
  - **All five kinds and all write-time validation are Foundational**, including the keyless and attestation fields that US4 and US5 implement. `types.go` and code generation are one unit, and half-validated alpha types would be worse. To keep each increment honest, the verifier fails closed for anything not yet implemented (T045, T046, T070).
  - **FR-034/FR-035 (registry credentials) are in US1**: the story's own example is a private registry, and the cache key's credential-scope component must exist before the cache is wired.
  - **`failurePolicy` semantics are in US1** (T049), because the field exists and defaults to `Ignore` from the first increment; US6 adds the cache, parallelism and fail-open observability.
  - **Files beyond plan.md's tree**: `verify/verify.go` (the `Verifier` entry point R5 calls for), `registry/{transport,client,discovery}.go`, `trustroot/{trustroot,tuf}.go`, `config_test.go`. plan.md names those directories without listing their files.
- T044, T069 and T089 depend on tools (`cosign`, `kind`) that may be missing where the work is done. Each says what to do then: leave it open and report it.
- `[P]` tasks touch different files and have no dependency on an unfinished task
- Commit after each task or logical group, following the increments above. Per `AGENTS.md`: no `@mentions`, no `fixes #...`, no `Co-authored-by:` in commit messages; squash review fixes into the commit they fix; disclose AI use in the pull request. The human author is responsible for everything submitted; see `CONTRIBUTING.md`
