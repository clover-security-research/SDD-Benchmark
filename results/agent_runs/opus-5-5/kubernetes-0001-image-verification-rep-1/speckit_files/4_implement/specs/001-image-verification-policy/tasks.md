---

description: "Task list for Image Signature & Attestation Verification Policy (ImageVerificationPolicy)"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (`policy.k8s.io-v1alpha1.md`, `admission-configuration.md`, `admission-decision.md`, `examples/`), quickstart.md

**Tests**: Included. The spec does not demand TDD, but quickstart.md defines the integration suite (`TestKeyBasedEnforce` … `TestFeatureGateOff`) as the acceptance gate and AGENTS.md requires relevant tests. Decision (nobody to ask): each story phase starts with its integration test plus unit tests for security-relevant logic (normalization, patterns, egress, credential scope, cache key, failure classification). No trivial coverage tests.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested as its own reviewable PR slice (plan gate G5: API types → registry → plugin core → keyless → attestations → BYOK → observability).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US6)
- Paths are relative to the repository root. `IV/` below is shorthand for `plugin/pkg/admission/imageverification/`; every task still names the full path at least once.

## Decisions recorded during task generation

- **D-1 (layering)**: `pkg/apis/policy/validation` must not import `plugin/...` (no existing precedent). Validation takes injected hooks (`PolicyValidationOptions{CompileImagePattern, CompileSubjectPattern, CompileCondition}`); the registry strategies in `pkg/registry/policy/...` supply the implementations from `IV/pattern` and `IV/attestationcel` (registry → plugin imports already exist, e.g. `pkg/registry/core/serviceaccount`). Satisfies research R-11 "compilation happens in the registry strategy".
- **D-2 (type placement)**: All five API kinds are defined in Phase 2 in one `types.go` + one `make update` pass to avoid repeated codegen churn. Storage for the two namespaced kinds is wired in US5, the story that needs them.
- **D-3 (cache placement)**: The result cache is delivered in US6 (its story). US1–US5 verify on every request; US6 adds the cache and re-runs the US3/US5 isolation tests against it.
- **D-4 (generated files)**: Any task that changes types, defaults, feature gates or RBAC fixtures ends with `make update`; generated files (`zz_generated.*`, `generated.pb.go`, `generated.proto`, openapi, clients, applyconfigs, testdata) are never hand-edited.

## Decisions recorded during implementation

- **I-1 (feature gate version, T001)**: The gate is `{Version: 1.38, Default: false, PreRelease: Alpha}` and the types carry `+k8s:prerelease-lifecycle-gen:introduced=1.38`, because the tree's `DefaultKubeBinaryVersion` is 1.38; a 1.39 gate would be rejected by the feature-gate and prerelease-lifecycle verifiers.
- **I-2 (no sigstore-go, T002/T042/T052/T063/T065)**: Pinning `github.com/sigstore/sigstore-go` pulls modules listed in hack/unwanted-dependencies.json (go-openapi/strfmt, go-openapi/analysis, asaskevich/govalidator, pkg/errors), so the pin was reverted and go.mod/go.sum/vendor are unchanged. Verification is implemented in-tree in `IV/verifier` (stdlib crypto + vendored `golang.org/x/crypto/cryptobyte`): cosign simple-signing, DSSE/in-toto, Fulcio chain + SCT, Rekor SET and inclusion proof, Sigstore trusted_root.json; `IV/trustroot` contains a minimal TUF client. `IV/verifier/sigstoretest` replaces sigstore-go's VirtualSigstore for tests. Key verification lives in `IV/verifier/keys.go`.
- **I-3 (API group, T003 and everywhere)**: The kinds are served from the existing `policy` group (`policy/v1alpha1`, enabled with `--runtime-config=policy/v1alpha1=true`). Kubernetes registers one internal API group per name and `policy` already exists; the spec's "policy.k8s.io/v1alpha1" is read as this group. The contract examples and quickstart commands were updated accordingly (T091).
- **I-4 (OCI types, T029)**: `go-digest` and `image-spec` are only indirect dependencies; promoting them would need a vendor change for a handful of structs, so `IV/registryclient` defines the minimal manifest/index/descriptor structs and checks `sha256:` digests itself.
- **I-5 (validation-gen, T007)**: `pkg/apis/policy/v1alpha1/doc.go` sets `+k8s:validation-gen=false`; validation is handwritten (T016) because it needs injected compile hooks (D-1).
- **I-6 (credential fallthrough, T031/T043)**: `verifier.FailedError` carries `AccessDenied`; a 401/403 moves to the next candidate credential and finally anonymous. Access-denied denials are never cached because they depend on the requester's credentials.
- **I-7 (request deadline, T036/T083)**: A request-wide `verificationTimeout` expiry is classified as `Unavailable(registry)` (or `TUF` while resolving a trust root) with detail `timeout after <d>`, so it follows `failurePolicy` like any other unavailability.
- **I-8 (partial enablement, T033)**: With the gate on but `policy/v1alpha1` not served the informers cannot sync; the plugin then admits instead of failing every Pod, since no policy can exist.
- **I-9 (plugin order, T034)**: `ImageVerificationPolicy` runs immediately after `ValidatingAdmissionPolicy` (before `AuthorizationConditionsEnforcer`, `ValidatingAdmissionWebhook` and `ResourceQuota`) and is in the default-on set; it is inert while the gate is off.
- **I-10 (RBAC fixtures, T078)**: The admin rules are gated on the feature, so only testdata/cluster-roles-featuregates.yaml changes. The integration test binds `system:aggregate-to-admin` next to `admin` because the clusterrole aggregation controller runs in kube-controller-manager, not in the test apiserver.
- **I-11 (e2e scope, T089)**: The e2e test cannot assume a TLS registry reachable from the apiserver, so it exercises the Enforce (tag reference, unverifiable digest, out-of-scope) and Warn paths against an `.invalid` registry host; signature verification against a real registry is covered by the integration suite.
- **I-12 (T092 environment)**: `hack/update-openapi-spec.sh` regenerated api/openapi-spec and api/discovery. `verify-boilerplate` reports only the pre-existing `.specify/scripts/bash/*.sh` Spec Kit helpers, which are not part of this change.
- **I-13 (T094)**: Nothing is committed or pushed (implementation instructions). The PR split per plan G5 and the AI-assistance disclosure are left to the human author, who is responsible for the submitted changes (see CONTRIBUTING.md).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, dependency, API group enablement, package skeletons

- [X] T001 Add the `ImageVerificationPolicy` feature gate (`{Version: 1.39, Default: false, PreRelease: Alpha}`, research R-16, FR-031) in pkg/features/kube_features.go, then run `hack/update-featuregates.sh` to regenerate test/compatibility_lifecycle/reference/versioned_feature_list.yaml
- [X] T002 Pin `github.com/sigstore/sigstore-go` with `hack/pin-dependency.sh` and vendor with `hack/update-vendor.sh` (never `go mod tidy`); update hack/unwanted-dependencies.json only if `hack/verify-vendor.sh` flags transitive deps; resulting changes land in go.mod, go.sum and vendor/ (research R-4, plan G2/G10)
- [X] T003 [P] Add `policy.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in hack/lib/init.sh and to `alphaAPIGroupVersionsDisabledByDefault` in pkg/controlplane/instance.go (research R-16, plan G9)
- [X] T004 [P] Create package skeletons (`doc.go` with boilerplate from hack/boilerplate/boilerplate.go.txt, single-word lowercase package names) for plugin/pkg/admission/imageverification/{imageref,pattern,registryclient,egress,credentials,trustroot,verifier,attestationcel,resultcache,decision,metrics}/doc.go plus plugin/pkg/admission/imageverification/OWNERS (plan Project Structure, G4, G7)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, storage for the cluster-scoped kinds, admission-config API, and the plugin core (normalization, matching, egress, registry client, credentials, dispatcher skeleton) that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and codegen

- [X] T005 Define external types for all five kinds (`ImageVerificationPolicy`, `ClusterImageVerificationPolicyBinding`, `ImageVerificationPolicyBinding`, `ClusterImageVerificationTrust`, `ImageVerificationKeySet` + `List` types and sub-types `ImageTrust`, `KeyTrust`, `KeylessTrust`, `KeylessIdentity`, `PublicKey`, `AttestationRequirement`, `SigstoreTrustRoot`, `TUFSource`, enums `ImageValidationAction`, `TransparencyLogMode`) in staging/src/k8s.io/api/policy/v1alpha1/{doc.go,register.go,types.go}, following the wire shape in contracts/policy.k8s.io-v1alpha1.md "Go type sketch"; field doc comments state the constraints of data-model.md §1–§5 (every field in the tables for `ImageVerificationPolicy`, `ClusterImageVerificationPolicyBinding`, `ImageVerificationPolicyBinding`, `ClusterImageVerificationTrust`, `ImageVerificationKeySet`, plus sub-types `PublicKey`, `KeylessIdentity`, `AttestationRequirement`); no status subresource (data-model.md `ImageVerificationPolicy.status.conditions` reserved, not written); add `+k8s:prerelease-lifecycle-gen:introduced=1.39` tags
- [X] T006 Add matching internal types to pkg/apis/policy/types.go and register them in pkg/apis/policy/register.go
- [X] T007 Create pkg/apis/policy/v1alpha1/{doc.go,register.go,defaults.go} with defaults per contracts/policy.k8s.io-v1alpha1.md "Defaults": data-model.md `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.allowRegistryWideScope`, `ImageVerificationPolicy.spec.allowNamespaceKeys`, `ImageVerificationPolicy.spec.trust.keys.transparencyLog`, `ImageVerificationPolicy.spec.matchConstraints`, `ClusterImageVerificationPolicyBinding.spec.paramRef` (`parameterNotFoundAction`, applied to both binding kinds); narrowing: data-model.md `ImageVerificationPolicy.spec.trust.keyless.trustRootRef` is deliberately *not* defaulted in storage (resolved at runtime from admission config)
- [X] T008 Register `policy.k8s.io/v1alpha1` in pkg/apis/policy/install/install.go (version priority after v1, v1beta1)
- [X] T009 Run `make update` to generate deepcopy/conversion/defaults/protobuf/openapi, client-go clientsets/informers/listers/applyconfigurations under staging/src/k8s.io/client-go/.../policy/v1alpha1, and round-trip fixtures staging/src/k8s.io/api/testdata/HEAD/policy.v1alpha1.* (D-4); fix any API-rule violations in types rather than adding to api/api-rules/violation_exceptions.list
- [X] T010 [P] Extend pkg/apis/policy/fuzzer/fuzzer.go so fuzzed objects carry valid enum values for data-model.md `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.trust.keys.transparencyLog` and survive defaulting; confirm `make test WHAT=./pkg/api/testing` round-trip passes
- [X] T011 [P] Defaulting tests (nil matchConstraints → pods CREATE/UPDATE + pods/ephemeralcontainers UPDATE; failurePolicy Fail; parameterNotFoundAction Deny; keyless trustRootRef stays empty) in pkg/apis/policy/v1alpha1/defaults_test.go

### Pattern and reference primitives (used by validation and runtime)

- [X] T012 [P] Implement `matchImages` segment matcher (not regex) in plugin/pkg/admission/imageverification/pattern/image.go: `*` = within one segment, never host; `**` = ≥1 whole segments; literal lowercase host with optional port ≠ 443 unless acknowledged — data-model.md `ImageVerificationPolicy.spec.matchImages`, `ImageVerificationPolicy.spec.allowRegistryWideScope`; `Compile` returns errors with the contract messages (`matches every registry; set spec.allowRegistryWideScope=true to acknowledge`, `"**" must be a whole path segment`); no imports beyond stdlib (D-1)
- [X] T013 [P] Table tests for the image matcher (segment boundaries, host wildcards, `a**`, `**` vs bare `**`, port 443 vs 5443) in plugin/pkg/admission/imageverification/pattern/image_test.go
- [X] T014 [P] Implement image reference normalization in plugin/pkg/admission/imageverification/imageref/imageref.go using `github.com/distribution/reference.ParseNormalizedNamed`: data-model.md `NormalizedImage.registry` (lowercase, no `:443`, Docker Hub aliases collapsed to `docker.io`), `NormalizedImage.digest` (tag+digest → digest), `NormalizedImage.containerPath`; parse failure → typed error carrying reason `image reference could not be parsed: <err>` (research R-6)
- [X] T015 [P] Table tests for normalization (implicit `docker.io/library/`, `Docker.IO`, `registry-1.docker.io`, `:443`, tag+digest, garbage) in plugin/pkg/admission/imageverification/imageref/imageref_test.go

### Validation and storage for cluster-scoped kinds

- [X] T016 Implement structural validation in pkg/apis/policy/validation/imageverification.go with injected `PolicyValidationOptions` hooks (D-1), covering the contract table rows for: data-model.md `ImageVerificationPolicy.spec.matchImages` (1..32, via `CompileImagePattern`), `ImageVerificationPolicy.spec.trust` (exactly one of keys/keyless), `ImageVerificationPolicy.spec.trust.keys.publicKeys`, `PublicKey.name`, `PublicKey.pem`, `ImageVerificationPolicy.spec.trust.keys.transparencyLog`, `ImageVerificationPolicy.spec.trust.keys.trustRootRef`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.matchConstraints`, `ImageVerificationPolicy.spec.paramKind`, `ImageVerificationPolicy.spec.allowNamespaceKeys`; `ClusterImageVerificationPolicyBinding.spec.policyName`, `ClusterImageVerificationPolicyBinding.spec.paramRef`, `ClusterImageVerificationPolicyBinding.spec.matchResources`; `ClusterImageVerificationTrust.spec.publicKeys`, `ClusterImageVerificationTrust.spec.sigstore` (exactly one of the two sub-fields; deep content checks in T062). Messages must match contracts/policy.k8s.io-v1alpha1.md "Validation contract"; update validation ratchets unchanged fields via `ValidationOptions`. Keyless, attestation and namespaced-kind rules are added in US4, US2, US5
- [X] T017 [P] Validation table tests asserting path, type and message substring for every row implemented in T016 in pkg/apis/policy/validation/imageverification_test.go
- [X] T018 [P] Registry strategy + storage for `ImageVerificationPolicy` in pkg/registry/policy/imageverificationpolicy/{strategy.go,storage/storage.go}: cluster-scoped, no status, generation bump on spec change, validation with hooks wired to `IV/pattern` (D-1), table convertor
- [X] T019 [P] Registry strategy + storage for `ClusterImageVerificationPolicyBinding` in pkg/registry/policy/clusterimageverificationpolicybinding/{strategy.go,authz.go,storage/storage.go}; authz.go mirrors pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz.go (`get`/`list` on the param resource, `Forbidden` naming verb/resource/namespace — research R-15)
- [X] T020 [P] Registry strategy + storage for `ClusterImageVerificationTrust` in pkg/registry/policy/clusterimageverificationtrust/{strategy.go,storage/storage.go}, rejecting data-model.md `ClusterImageVerificationTrust.metadata.name` = `sigstore-public` (reserved, research R-3)
- [X] T021 [P] Strategy tests (validation invoked on create/update, binding param authz allow/deny) in pkg/registry/policy/{imageverificationpolicy,clusterimageverificationpolicybinding,clusterimageverificationtrust}/strategy_test.go
- [X] T022 Serve the three cluster-scoped v1alpha1 resources from pkg/registry/policy/rest/storage_policy.go only when the `ImageVerificationPolicy` gate is on and `policy.k8s.io/v1alpha1` is enabled; add short names `ivp`, `civpb`, `civt`
- [X] T023 [P] Add storage fixtures for the new resources in test/integration/etcd/data.go and update discovery/API coverage expectations touched by the new group-version (e.g. pkg/controlplane/instance_test.go)

### Admission configuration API (FR-032)

- [X] T024 Create the admission config API `imageverification.admission.k8s.io/v1alpha1, Kind=ImageVerificationConfiguration` in plugin/pkg/admission/imageverification/apis/imageverification/{doc.go,register.go,types.go,install/install.go,v1alpha1/{doc.go,register.go,types.go,defaults.go},validation/validation.go} (pattern: plugin/pkg/admission/eventratelimit/apis/eventratelimit), with every field, default and range of data-model.md `ImageVerificationConfiguration` (canonical constraints in contracts/admission-configuration.md: `verificationTimeout`, `cacheTTL`, `cacheMaxEntries`, `defaultTrustRoot`, `maxInScopeImagesPerPod`, `maxConcurrentVerifications`, `limits.*`, `egress.*`, `registries[]`, `registryCredentials[]`, `trustRootCacheDir`, `tufRefreshInterval`); then `make update` for its deepcopy/conversion/defaults
- [X] T025 [P] Config validation and defaulting tests (contract error strings: `must be between 1s and 30s`, `link-local metadata ranges cannot be allowed`, `credentials must be scoped to at least one registry host`; missing config = all defaults) in plugin/pkg/admission/imageverification/apis/imageverification/validation/validation_test.go

### Outbound access (FR-020) and credentials (FR-021, FR-022)

- [X] T026 [P] Implement the SSRF-guarded client in plugin/pkg/admission/imageverification/egress/egress.go per research R-9: HTTPS only, dial-time check of every resolved IP (loopback, link-local incl. 169.254.169.254 and fd00:ec2::254, unspecified, multicast, `deniedCIDRs`) unless in `allowedPrivateCIDRs` (metadata ranges never allowable), same-host redirects ≤ 3, cross-host redirects refused unless target in `allowedRedirectHosts` and then re-issued without `Authorization`, per-registry CA bundle; constraints from data-model.md `ImageVerificationConfiguration` (`egress.*`, `registries[].caBundleFile`)
- [X] T027 [P] Egress tests (DNS-rebinding style resolver returning loopback, metadata IP, allowlisted private CIDR, cross-host redirect with/without allowlist strips credentials, plain HTTP refused) in plugin/pkg/admission/imageverification/egress/egress_test.go
- [X] T028 [P] Define the failure taxonomy in plugin/pkg/admission/imageverification/verifier/errors.go: data-model.md `EvaluationOutcome` (`Unavailable(class)` with class ∈ registry | transparency log | certificate authority | TUF vs `VerificationFailed(reason)`), classification rules from research R-12 (dial errors, timeouts, 5xx/429 → Unavailable; 401/403 after all credentials, 404, size limits, parse/crypto/identity/CEL/config errors → VerificationFailed); `Error()` strings must never include headers, userinfo or credential bytes (FR-022)
- [X] T029 Implement the OCI distribution client in plugin/pkg/admission/imageverification/registryclient/client.go using only `net/http` from `IV/egress`, `go-digest`, `image-spec`: manifest HEAD/GET with returned-digest check, tag→digest resolution (never cached, FR-024), referrers API plus cosign `sha256-<hex>.sig`/`.att` tag fallback merged (FR-017), bearer/basic auth with token realm host == registry host or in `registries[].tokenRealmHosts` (docker.io → auth.docker.io default), hard limits from data-model.md `ImageVerificationConfiguration.limits` (exceeding = VerificationFailed per T028); errors classified via T028
- [X] T030 [P] Registry client tests against an `httptest` TLS OCI server (referrers vs tag fallback, digest mismatch, oversized manifest/index/artifact, >32 signatures, realm on foreign host refused) in plugin/pkg/admission/imageverification/registryclient/client_test.go
- [X] T031 [P] Implement host-scoped credential resolution in plugin/pkg/admission/imageverification/credentials/credentials.go per research R-7 using pkg/credentialprovider and pkg/credentialprovider/secrets: order Pod `imagePullSecrets` → ServiceAccount `imagePullSecrets` (same namespace, from two type-filtered Secret informers) → API-server credentials from data-model.md `ImageVerificationConfiguration.registryCredentials` (only for listed `hosts`); a credential is only presented to the exact host it is keyed for; report the winning class as data-model.md `CacheKey.credentialScope` (`anonymous` | `apiserver` | `ns/<namespace>`); fsnotify reload of config files; contents never logged
- [X] T032 [P] Credential tests (ordering, host scoping, apiserver creds refused for unlisted host, no credential bytes in any returned error/string) in plugin/pkg/admission/imageverification/credentials/credentials_test.go

### Plugin core

- [X] T033 Implement plugin construction in plugin/pkg/admission/imageverification/admission.go: `Register()` under name `ImageVerificationPolicy`, config loading via T024, initializers (informer factory, client, feature gates, authorizer), `Handles(Create, Update)`; inert (no informers/handlers, `Admit`/`Validate` returns nil) when the gate is off (research R-1, R-16)
- [X] T034 Register the plugin in pkg/kubeapiserver/options/plugins.go: add to `AllOrderedPlugins` immediately after `ValidatingAdmissionPolicy` and before `ResourceQuota`, add to `RegisterAllAdmissionPlugins` and the default-on set (research R-1); update pkg/kubeapiserver/options/plugins_test.go ordering expectations
- [X] T035 Implement the policy source in plugin/pkg/admission/imageverification/source.go over `generic.NewPolicySource` for `ClusterImageVerificationPolicyBinding` (namespaced binding source added in US5), with policy/binding accessors and an evaluator compiled per policy UID+resourceVersion (research R-2); any change needed in staging/src/k8s.io/apiserver/pkg/admission/plugin/policy/generic must be generic, VAP-behaviour-preserving and import nothing from k8s.io/kubernetes
- [X] T036 Implement the dispatcher skeleton in plugin/pkg/admission/imageverification/dispatcher.go: match pairs with `generic.NewPolicyMatcher`, collect params with `generic.CollectParams`, build data-model.md `PolicyInvocation` per matching triple, extract images from containers/initContainers/ephemeralContainers with `containerPath`, filter by `IV/pattern` (out-of-scope → no I/O, FR-008), cap in-scope images at data-model.md `ImageVerificationConfiguration.maxInScopeImagesPerPod` (excess = VerificationFailed `more than 64 in-scope images`), one `context.WithTimeout(verificationTimeout)` per request and bounded concurrency `maxConcurrentVerifications` (FR-025), evaluate *every* pair and aggregate strictest action (FR-005); configuration errors (missing param with `Deny`, bad binding) are VerificationFailed, never routed through `failurePolicy` (FR-026, research R-2)
- [X] T037 [P] Dispatcher unit tests with a fake verifier (out-of-scope pod makes zero verifier calls; two pairs both must pass; config error under failurePolicy Ignore still denies; >64 images denies; deadline shared across images) in plugin/pkg/admission/imageverification/dispatcher_test.go
- [X] T038 Build the integration harness in test/integration/apiserver/imageverification/{main_test.go,harness_test.go}: kube-apiserver with gate + `--runtime-config=policy.k8s.io/v1alpha1=true` + admission config pointing at an in-process TLS OCI registry (`httptest.NewTLSServer`) with request counters and fault injection (timeouts, 5xx, redirects); helpers to push images and attach cosign-format key signatures (`.sig` tag and referrers) using ECDSA P-256 keys; egress `allowedPrivateCIDRs` covers the loopback test registry
- [X] T039 [P] Integration test `TestFeatureGateOff` in test/integration/apiserver/imageverification/featuregate_test.go: gate off → resources not served, plugin inert, previously stored objects untouched (spec Edge Case "Feature gate disabled")

**Checkpoint**: API objects can be created and validated; the plugin loads, matches policies and images, and has egress/registry/credential plumbing. User story implementation can begin.

---

## Phase 3: User Story 1 - Enforce signed images cluster-wide with a key (Priority: P1) 🎯 MVP

**Goal**: An enforcing key-based policy bound cluster-wide admits correctly signed digest-pinned images and denies unsigned, wrongly signed and tag-only in-scope images, across init/ephemeral containers and Pod updates.

**Independent Test**: `TestKeyBasedEnforce` — signed digest-pinned → admit; unsigned → deny; other key → deny; tag-only → deny with resolved digest; out-of-scope → admit with zero registry requests; init/ephemeral/update cases and `Docker.IO` / `:443` spellings behave identically (quickstart Scenario A).

### Tests for User Story 1 ⚠️

> Write these first and confirm they fail before implementation.

- [X] T040 [P] [US1] Integration test `TestKeyBasedEnforce` covering US1 acceptance scenarios 1–6 and SC-001 (including audit annotation `image-verification.k8s.io/decision` with `result: allow` on success) in test/integration/apiserver/imageverification/keybased_test.go
- [X] T041 [P] [US1] Verifier unit tests for key-based signatures (valid P-256/P-384/Ed25519/RSA-2048 keys, wrong key, tampered payload, simple-signing payload naming a different digest, malformed signature) in plugin/pkg/admission/imageverification/verifier/key_test.go

### Implementation for User Story 1

- [X] T042 [P] [US1] Implement key-based verification in plugin/pkg/admission/imageverification/verifier/key.go via sigstore-go behind a `Verifier` interface: convert cosign `.sig` artifacts (simple-signing payload, `dev.cosignproject.cosign/signature` annotation) into verifier input, require the payload's `critical.image.docker-manifest-digest` to equal the image digest, accept keys from data-model.md `ImageVerificationPolicy.spec.trust.keys.publicKeys` (`PublicKey.pem`) and from a cluster-scoped `ClusterImageVerificationTrust` param (`ClusterImageVerificationTrust.spec.publicKeys`) per FR-014; `transparencyLog: Skip` path only (Required handled in US4)
- [X] T043 [US1] Implement per-image evaluation in plugin/pkg/admission/imageverification/evaluate.go: normalize (T014) → digest or tag → fetch signatures with credentials in order (T029, T031) → verify (T042) → data-model.md `VerificationResult.outcome`; under `Enforce`, tag-only references produce `NotDigestPinned(resolvedDigest)` → Denied with resolved digest when resolvable (FR-012, spec decision 1); `Unavailable` under the default `failurePolicy: Fail` → Denied with endpoint class (Ignore path is US6)
- [X] T044 [US1] Compute images to verify for updates in plugin/pkg/admission/imageverification/dispatcher.go: Pod UPDATE and `pods/ephemeralcontainers` UPDATE verify only `(containerType, name, image)` tuples in new minus old; unchanged-image updates make no outbound calls; mirror Pods skipped only when `kubernetes.io/config.mirror` is set and the requester is `system:node:*` (research R-13, FR-007)
- [X] T045 [P] [US1] Implement deny messages and the audit annotation in plugin/pkg/admission/imageverification/decision/decision.go: data-model.md `DecisionRecord` serialized as the compact JSON array of contracts/admission-decision.md (one element per pair, written for every in-scope request incl. Enforce success, 10 KiB cap with `"truncated":true`); `metav1.Status` 403 with one `details.causes[]` per failing (policy, binding, image) and message format `image verification policy "<p>" (binding "<b>"): image "<ref>" (<containerPath>): <reason>` using the reason strings of the contract table rows for: no signature, tag only, unavailable under Fail, limits, unparseable, missing param
- [X] T046 [P] [US1] Decision tests (message format, causes, annotation JSON shape, truncation, no credential bytes in any output) in plugin/pkg/admission/imageverification/decision/decision_test.go
- [X] T047 [US1] Wire evaluation and decisions into `Validate` in plugin/pkg/admission/imageverification/admission.go (no mutation of the object — FR-013; plugin implements only `ValidationInterface`)

**Checkpoint**: User Story 1 is functional and independently testable (MVP).

---

## Phase 4: User Story 2 - Required attestations (SLSA provenance) (Priority: P1)

**Goal**: Policies can require signed attestations of a given predicate type, bound to the image digest, satisfying a CEL condition over the parsed predicate.

**Independent Test**: `TestAttestations` — matching signed attestation → admit; missing, untrusted signer, different builder, wrong subject digest → deny naming the failing requirement (quickstart Scenario C).

### Tests for User Story 2 ⚠️

- [X] T048 [P] [US2] Integration test `TestAttestations` for US2 acceptance scenarios 1–2 in test/integration/apiserver/imageverification/attestation_test.go; extend test/integration/apiserver/imageverification/harness_test.go with DSSE in-toto attestation push (`.att` tag + referrers)
- [X] T049 [P] [US2] CEL unit tests (bool result, non-bool rejected, compile error, static cost over budget rejected, runtime cost exceeded → failure, `predicate.builder.id` on dyn JSON) in plugin/pkg/admission/imageverification/attestationcel/cel_test.go

### Implementation for User Story 2

- [X] T050 [P] [US2] Implement attestation CEL in plugin/pkg/admission/imageverification/attestationcel/cel.go per research R-11: base `k8s.io/apiserver/pkg/cel/environment` (same versioned library set as VAP), variables `predicate` (dyn), `predicateType`, `subject`, `image`; static cost checked at compile with VAP `PerCallLimit`, runtime cost limit enforced; data-model.md `AttestationRequirement.condition` (optional — absent means presence only); no imports from other `IV/` packages (D-1)
- [X] T051 [US2] Add attestation validation to pkg/apis/policy/validation/imageverification.go via the injected `CompileCondition` hook for data-model.md `ImageVerificationPolicy.spec.attestations` (≤ 8), `AttestationRequirement.name` (DNS label, unique), `AttestationRequirement.predicateType` (non-empty URI), `AttestationRequirement.condition` (compiles, bool, cost — contract messages `compilation failed`, `must evaluate to bool`, `estimated cost exceeds budget`); wire the hook in pkg/registry/policy/imageverificationpolicy/strategy.go; add rows to pkg/apis/policy/validation/imageverification_test.go
- [X] T052 [US2] Implement DSSE attestation verification in plugin/pkg/admission/imageverification/verifier/attestation.go: accept only envelopes signed by trust accepted under FR-014 (and FR-015 once US4 lands, via the same `Verifier` interface), predicate type equal to data-model.md `AttestationRequirement.predicateType`, in-toto subject digest equal to the image digest (FR-018), payload/count limits from data-model.md `ImageVerificationConfiguration.limits` (`maxArtifactBytes`, `maxAttestationsPerDigest`); returns parsed predicate for CEL
- [X] T053 [P] [US2] Attestation verifier tests (unsigned, untrusted signer, wrong subject, wrong predicate type, oversized payload) in plugin/pkg/admission/imageverification/verifier/attestation_test.go
- [X] T054 [US2] Evaluate attestation requirements after signature verification in plugin/pkg/admission/imageverification/evaluate.go and compile conditions into the per-policy evaluator in plugin/pkg/admission/imageverification/source.go; add the attestation reason strings (`required attestation … not found`, `not signed by a trusted identity`, `subject digest does not match image`, `condition evaluated to false` / `condition error` / `condition exceeded cost budget`) to plugin/pkg/admission/imageverification/decision/decision.go

**Checkpoint**: US1 and US2 both work independently.

---

## Phase 5: User Story 3 - Warn/Audit-first rollout (Priority: P2)

**Goal**: `Warn` and `Audit` actions admit non-compliant Pods while surfacing warnings, audit annotations and metrics; switching to `Enforce` takes effect on the next request.

**Independent Test**: `TestWarnAuditRollout` — Warn: admitted + `Warning` header + annotation + counter; Audit: admitted, no warning, annotation + counter; edit to Enforce → denied, evaluator recompiled (quickstart Scenario B).

### Tests for User Story 3 ⚠️

- [X] T055 [P] [US3] Integration test `TestWarnAuditRollout` for US3 acceptance scenarios 1–3, SC-006 and SC-008 (incl. scraping `/metrics` and asserting no image/namespace labels) in test/integration/apiserver/imageverification/rollout_test.go

### Implementation for User Story 3

- [X] T056 [P] [US3] Implement metrics in plugin/pkg/admission/imageverification/metrics/metrics.go per contracts/admission-decision.md: `apiserver_image_verification_decisions_total{policy,action,result}`, `apiserver_image_verification_duration_seconds{policy,result}` (buckets 0.001…30 s), `apiserver_image_verification_outbound_requests_total{endpoint_class,code}`; ALPHA stability, registered via `legacyregistry`; no image, digest, registry or namespace labels (FR-030). Fail-open, cache and trust-root counters are added in US6/US4
- [X] T057 [US3] Implement Warn/Audit handling in plugin/pkg/admission/imageverification/decision/decision.go and dispatcher.go: data-model.md `ImageVerificationPolicy.spec.validationActions` drives the outcome — `Warn` → `warning.AddWarning` with the contract warning format, `Audit` → annotation only, `DecisionRecord.result` ∈ `allow|deny|warn|audit`; tag-only references under Warn/Audit resolve and verify for reporting with `would be denied under Enforce: not digest-pinned (resolves to sha256:…)` (FR-012)
- [X] T058 [US3] Record decision/duration/outbound metrics from plugin/pkg/admission/imageverification/dispatcher.go and plugin/pkg/admission/imageverification/registryclient/client.go; confirm policy edits produce a new evaluator keyed on resourceVersion in plugin/pkg/admission/imageverification/source.go (US3 scenario 3)

**Checkpoint**: US1–US3 work independently.

---

## Phase 6: User Story 4 - Keyless verification tied to a CI identity (Priority: P2)

**Goal**: Keyless policies accept only signatures whose Fulcio certificate chains to a cluster-scoped trust root, has valid transparency-log evidence, an exact issuer and a subject matching an anchored pattern.

**Independent Test**: `TestKeylessIdentity` with VirtualSigstore — matching identity → pass; wrong issuer, `acme-evil`, `acme/../other`, untrusted root, missing tlog → reject.

### Tests for User Story 4 ⚠️

- [X] T059 [P] [US4] Integration test `TestKeylessIdentity` for US4 acceptance scenarios 1–2 in test/integration/apiserver/imageverification/keyless_test.go; extend test/integration/apiserver/imageverification/harness_test.go with a `sigstore-go/pkg/testing/ca` VirtualSigstore exposed as a `ClusterImageVerificationTrust` via `trustedRootJSON`
- [X] T060 [P] [US4] Subject-pattern unit tests (anchored full match, `*` not crossing `/ @ :`, `https://github.com/acme-evil/x`, `/./`, `/../`, `//`, `%2F`, `%2E` rejected) in plugin/pkg/admission/imageverification/pattern/subject_test.go

### Implementation for User Story 4

- [X] T061 [P] [US4] Implement keyless subject matching in plugin/pkg/admission/imageverification/pattern/subject.go for data-model.md `KeylessIdentity.subjectPattern` (anchored; `*` excludes `/`, `@`, `:`; path-traversal and percent-encoded forms rejected before matching — research R-6) and exact comparison for `KeylessIdentity.issuer`
- [X] T062 [US4] Add keyless and trust validation to pkg/apis/policy/validation/imageverification.go: data-model.md `ImageVerificationPolicy.spec.trust.keyless.identities` (1..16), `KeylessIdentity.issuer`, `KeylessIdentity.subjectPattern` (via injected `CompileSubjectPattern`), `ImageVerificationPolicy.spec.trust.keyless.trustRootRef`, `ImageVerificationPolicy.spec.allowNamespaceKeys` (rejected with keyless); deep checks for `ClusterImageVerificationTrust.spec.sigstore.trustedRootJSON` (parses, ≤ 256 KiB, https URLs), `ClusterImageVerificationTrust.spec.sigstore.tuf.mirror`, `ClusterImageVerificationTrust.spec.sigstore.tuf.rootJSON`; wire the hook in pkg/registry/policy/imageverificationpolicy/strategy.go and pkg/registry/policy/clusterimageverificationtrust/strategy.go; add rows to pkg/apis/policy/validation/imageverification_test.go
- [X] T063 [US4] Implement trust-root resolution in plugin/pkg/admission/imageverification/trustroot/trustroot.go per research R-8: `sigstore-public` via sigstore-go TUF client (embedded root, `trustRootCacheDir`, `tufRefreshInterval`, keep last-good on refresh failure, fail closed if none ever obtained) and `ClusterImageVerificationTrust` objects from an informer; empty `trustRootRef` → data-model.md `ImageVerificationConfiguration.defaultTrustRoot`; expose data-model.md `CacheKey.trustRootID` (`sigstore-public@<sha256>` | `<UID>@<RV>[#<tufhash>]` | `-`); TUF/CA/log fetches go through `IV/egress` and classify failures as `Unavailable(TUF|certificate authority|transparency log)` (FR-016)
- [X] T064 [P] [US4] Trust-root tests (inline trusted root, TUF refresh failure keeps last-good, no root ever → fail closed, reserved name) in plugin/pkg/admission/imageverification/trustroot/trustroot_test.go
- [X] T065 [US4] Implement keyless verification in plugin/pkg/admission/imageverification/verifier/keyless.go: sigstore-go chain + SCT + Rekor inclusion proof/SET verification against the resolved root, cert chain length ≤ data-model.md `ImageVerificationConfiguration.limits` `maxCertificateChainLength`, then issuer/SAN comparison with `IV/pattern` *after* crypto verification (not sigstore-go regex matcher); legacy cosign `dev.sigstore.cosign/certificate`, `/chain`, `/bundle` annotations and Sigstore bundles v0.1–v0.3 supported; also implement data-model.md `ImageVerificationPolicy.spec.trust.keys.transparencyLog` = `Required` for key-based trust using `ImageVerificationPolicy.spec.trust.keys.trustRootRef`
- [X] T066 [P] [US4] Keyless verifier tests with VirtualSigstore (good, wrong issuer, subject outside pattern, foreign CA, missing/invalid tlog entry, chain too long) in plugin/pkg/admission/imageverification/verifier/keyless_test.go
- [X] T067 [US4] Add keyless reason strings (identity mismatch, chain, tlog) to plugin/pkg/admission/imageverification/decision/decision.go and the `apiserver_image_verification_trust_root_refresh_failures_total{trust_root}` counter to plugin/pkg/admission/imageverification/metrics/metrics.go

**Checkpoint**: US1–US4 work independently.

---

## Phase 7: User Story 5 - Team brings its own signing key (Priority: P3)

**Goal**: Namespace owners bind opted-in policies in their own namespace with an `ImageVerificationKeySet` param; namespace bindings are additive and can never affect other namespaces, weaken cluster bindings or touch trust roots.

**Independent Test**: `TestNamespaceKeys` — A's image admitted in A, denied in B; cross-namespace `paramRef` rejected; cluster binding survives tenant create/update/delete; non-opted-in policy rejects namespace keys; namespaced objects cannot carry trust roots (quickstart Scenario D, SC-002).

### Tests for User Story 5 ⚠️

- [X] T068 [P] [US5] Integration test `TestNamespaceKeys` for US5 acceptance scenarios 1–6 and SC-002, run as a namespace `admin` user (not cluster-admin), in test/integration/apiserver/imageverification/namespacekeys_test.go

### Implementation for User Story 5

- [X] T069 [US5] Add namespaced-kind validation to pkg/apis/policy/validation/imageverification.go: data-model.md `ImageVerificationPolicyBinding.spec.paramRef.namespace` (empty or own namespace; message `namespaced bindings may only reference params in their own namespace "<ns>"`), `ImageVerificationPolicyBinding.spec.matchResources.namespaceSelector` (must be empty), `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.paramRef`, `ImageVerificationPolicyBinding.spec.matchResources` (same rules as the cluster binding), `ImageVerificationKeySet.spec.publicKeys` (1..16, `PublicKey.name`, `PublicKey.pem`); add rows to pkg/apis/policy/validation/imageverification_test.go
- [X] T070 [P] [US5] Registry strategy + storage for `ImageVerificationPolicyBinding` in pkg/registry/policy/imageverificationpolicybinding/{strategy.go,authz.go,storage/storage.go}: namespaced; param authz as T019; when the referenced policy exists at write time, reject a `paramRef` if it has no data-model.md `ImageVerificationPolicy.spec.paramKind` (`policy "<p>" does not declare spec.paramKind`, research R-15)
- [X] T071 [P] [US5] Registry strategy + storage for `ImageVerificationKeySet` in pkg/registry/policy/imageverificationkeyset/{strategy.go,storage/storage.go}
- [X] T072 [P] [US5] Strategy tests (cross-namespace paramRef, namespaceSelector set, paramRef against policy without paramKind, param authz) in pkg/registry/policy/{imageverificationpolicybinding,imageverificationkeyset}/strategy_test.go
- [X] T073 [US5] Serve `imageverificationpolicybindings` (`ivpb`) and `imageverificationkeysets` (`ivks`) from pkg/registry/policy/rest/storage_policy.go; add their fixtures to test/integration/etcd/data.go
- [X] T074 [US5] Add the namespaced binding source to plugin/pkg/admission/imageverification/source.go (second `generic.NewPolicySource`, shared compiler, hooks merged per policy; binding accessor returns empty policy namespace — research R-2)
- [X] T075 [US5] Enforce namespace confinement at runtime in plugin/pkg/admission/imageverification/dispatcher.go: a namespaced binding matches only when `attr.GetNamespace() == binding.Namespace`; param namespace re-checked; namespace bindings only add pairs (cluster pairs always evaluated, FR-005); `ImageVerificationKeySet` keys accepted only when data-model.md `ImageVerificationPolicy.spec.allowNamespaceKeys` is true, otherwise VerificationFailed `binding "x": policy "p" does not allow namespace-supplied keys` (US5 scenario 5); add that reason to plugin/pkg/admission/imageverification/decision/decision.go
- [X] T076 [US5] Extend key resolution in plugin/pkg/admission/imageverification/verifier/key.go to include same-namespace `ImageVerificationKeySet.spec.publicKeys` (data-model.md) when permitted (FR-014); keys from namespaced params are never used as trust roots or endpoints (FR-016)
- [X] T077 [P] [US5] Dispatcher tests for confinement (binding in A never matches a Pod in B, deleting a namespace binding leaves cluster pair active, KeySet under non-opted-in policy denies) in plugin/pkg/admission/imageverification/dispatcher_test.go
- [X] T078 [US5] Aggregate `imageverificationpolicybindings` and `imageverificationkeysets` (all verbs) into the `admin` ClusterRole only in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go (gated on the feature), then `make update` to refresh plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml (research R-17)

**Checkpoint**: US1–US5 work independently.

---

## Phase 8: User Story 6 - Availability under registry trouble (Priority: P3)

**Goal**: Verification is cached with a full version-tuple key, bounded by one per-request timeout, and `failurePolicy: Ignore` fails open only on unavailability — audited, counted and never cached.

**Independent Test**: `TestAvailability` — Fail vs Ignore under registry timeouts; negative results never fail open; completion within timeout + 1 s; cache hit makes zero registry calls (quickstart Scenario E, SC-003–SC-005).

### Tests for User Story 6 ⚠️

- [X] T079 [P] [US6] Integration test `TestAvailability` for US6 acceptance scenarios 1–4, SC-003 and SC-005 (fault-injected registry: timeout, 5xx, refused; present-but-invalid / oversized material under Ignore+Enforce denied) in test/integration/apiserver/imageverification/availability_test.go
- [X] T080 [P] [US6] Cache unit tests (every key component changes the key; `ns/a` entry never served to namespace b; `apiserver` scope only for listed hosts; Unavailable/FailOpen never stored; TTL expiry; singleflight collapses N concurrent misses to one fetch) in plugin/pkg/admission/imageverification/resultcache/cache_test.go

### Implementation for User Story 6

- [X] T081 [P] [US6] Implement the result cache in plugin/pkg/admission/imageverification/resultcache/cache.go: `k8s.io/apimachinery/pkg/util/cache.LRUExpireCache` + `golang.org/x/sync/singleflight`, key = data-model.md `CacheKey` (all fields incl. `CacheKey.trustRootID`, `CacheKey.credentialScope`), value = data-model.md `VerificationResult` (positive and negative; `VerificationResult.expiresAt` from TTL), sized/TTL'd from data-model.md `ImageVerificationConfiguration.cacheMaxEntries` and `ImageVerificationConfiguration.cacheTTL` (0 disables); lookup checks `anonymous`, then `ns/<own namespace>`, then `apiserver` (research R-10, FR-023, FR-024)
- [X] T082 [US6] Use the cache in plugin/pkg/admission/imageverification/evaluate.go (lookup before fetch, store only completed Allowed/Denied results, tag→digest resolutions never cached) and record `cached: true` in the audit image entry in plugin/pkg/admission/imageverification/decision/decision.go
- [X] T083 [US6] Implement the fail-open path in plugin/pkg/admission/imageverification/evaluate.go and dispatcher.go: only `Unavailable(class)` consults data-model.md `ImageVerificationPolicy.spec.failurePolicy`; `Ignore` → data-model.md `EvaluationOutcome` `FailOpen(class)`, admitted with `DecisionRecord` `result: failOpen`, `failOpen: true`, `failOpenClass`; `Fail` → Denied `verification unavailable: <class> "<host>" unreachable (timeout after <d>); policy failurePolicy is Fail` (FR-026, FR-027)
- [X] T084 [P] [US6] Add `apiserver_image_verification_fail_open_total{policy,endpoint_class}` and `apiserver_image_verification_cache_requests_total{result}` in plugin/pkg/admission/imageverification/metrics/metrics.go and record them from evaluate.go
- [X] T085 [US6] Add `BenchmarkCachedVerification` (SC-004: cached path well under 10 ms/op; fake registry counter stays 0 after warm-up) in plugin/pkg/admission/imageverification/benchmark_test.go
- [X] T086 [US6] Re-run and, where needed, extend `TestNamespaceKeys` (US5 scenario 2: no cross-namespace cache reuse) and `TestWarnAuditRollout` (US3 scenario 3: no cache reuse after policy edit) now that the cache exists, in test/integration/apiserver/imageverification/{namespacekeys_test.go,rollout_test.go}

**Checkpoint**: All user stories are independently functional.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Hardening, UX, e2e and verification across all stories

- [X] T087 [P] Integration test `TestEgressGuard` (loopback/metadata refused without allowlist, cross-host redirect refused, pull-secret credentials never sent to another host, apiserver credentials only to listed hosts) in test/integration/apiserver/imageverification/egress_test.go
- [X] T088 [P] Add `kubectl get` printer columns for the five kinds (policy: actions, failurePolicy, age; bindings: policy, param; trust: keys, sigstore) in pkg/printers/internalversion/printers.go with tests in pkg/printers/internalversion/printers_test.go
- [X] T089 [P] Add Alpha e2e `[Feature:ImageVerificationPolicy] [FeatureGate:ImageVerificationPolicy] [Alpha]` key-based enforce/warn path against a test registry in test/e2e/apimachinery/imageverificationpolicy.go
- [X] T090 [P] Secret-leak test that feeds known credential bytes through every error/warning/annotation/log path and asserts none appear (FR-022, research R-18) in plugin/pkg/admission/imageverification/leak_test.go
- [X] T091 Validate contracts/examples/*.yaml in specs/001-image-verification-policy/contracts/examples/ against the final types (server-side dry-run in an integration test helper in test/integration/apiserver/imageverification/examples_test.go) and fix any drift in the examples
- [X] T092 Run `make update` then `make verify` (codegen, boilerplate, vendor, import-boss/import restrictions, golangci-lint, API rules, feature-gate list, RBAC fixtures) and fix findings at the source, not in generated files
- [X] T093 Run quickstart.md §1 automated validation (`make test` for pkg/apis/policy, pkg/registry/policy, plugin/pkg/admission/imageverification, bootstrappolicy; `make test-integration WHAT=./test/integration/apiserver/imageverification`; the benchmark) and record results in specs/001-image-verification-policy/quickstart.md only if commands or expected names changed
- [X] T094 Split the branch into reviewable PR slices per plan G5 (Phase 1–2 API/registry → plugin core + US1 → US2 → US3 → US4 → US5 → US6 → polish), each building and passing its own tests; PR descriptions disclose AI assistance per AGENTS.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none. T002 (vendor) must land before any sigstore-go import (T042, T052, T063, T065).
- **Foundational (Phase 2)**: depends on Setup. T005→T006→T007→T008→T009 are sequential (codegen). T016 needs T009 and T012. T018–T020 need T016. T022 needs T018–T020. T029 needs T026 and T028. T033→T034; T035/T036 need T009, T012, T014, T033. T038 needs T022, T034, T036.
- **User stories (Phase 3+)**: all depend on Phase 2.
- **Polish (Phase 9)**: after the desired stories.

### User Story Dependencies

- **US1 (P1)**: Phase 2 only. Delivers `verifier/key.go`, `evaluate.go`, `decision/` used by later stories.
- **US2 (P1)**: needs US1's `evaluate.go` and `Verifier` interface (T042, T043). Otherwise independent.
- **US3 (P2)**: needs US1 (decision/evaluation). Independent of US2/US4.
- **US4 (P2)**: needs US1's `Verifier` interface and `evaluate.go`. Independent of US2/US3; if US2 is done, keyless-signed attestations work automatically via the shared interface.
- **US5 (P3)**: needs US1 (key verifier). Independent of US2–US4.
- **US6 (P3)**: needs US1. T086 re-runs US3/US5 tests, so it runs after those stories if they are included.

### Within Each User Story

- Integration/unit tests first; they must fail before implementation.
- Pattern/CEL primitives → validation → verifier → evaluate/dispatcher → decision/metrics.
- Files touched by several tasks in a story (`evaluate.go`, `dispatcher.go`, `decision/decision.go`, `pkg/apis/policy/validation/imageverification.go`) are edited sequentially.

### Parallel Opportunities

- Phase 1: T003, T004 in parallel after T001.
- Phase 2: T012–T015 (pattern, imageref) in parallel with the codegen chain; T026–T028, T031–T032 in parallel; T018–T020 in parallel after T016; T024/T025 independent of API codegen.
- After Phase 2: US2, US3, US4, US5 can proceed in parallel once US1's T042/T043 exist; US6's cache (T080, T081) can start right after Phase 2.

---

## Parallel Example: User Story 1

```bash
# Tests first:
Task: "T040 Integration test TestKeyBasedEnforce in test/integration/apiserver/imageverification/keybased_test.go"
Task: "T041 Key verifier unit tests in plugin/pkg/admission/imageverification/verifier/key_test.go"

# Then independent implementation files:
Task: "T042 Key-based verification in plugin/pkg/admission/imageverification/verifier/key.go"
Task: "T045 Deny messages + audit annotation in plugin/pkg/admission/imageverification/decision/decision.go"
Task: "T046 Decision tests in plugin/pkg/admission/imageverification/decision/decision_test.go"
```

## Parallel Example: User Story 4

```bash
Task: "T059 Integration test TestKeylessIdentity in test/integration/apiserver/imageverification/keyless_test.go"
Task: "T060 Subject-pattern tests in plugin/pkg/admission/imageverification/pattern/subject_test.go"
Task: "T061 Subject matcher in plugin/pkg/admission/imageverification/pattern/subject.go"
Task: "T064 Trust-root tests in plugin/pkg/admission/imageverification/trustroot/trustroot_test.go"
```

## Parallel Example: User Story 5

```bash
Task: "T070 ImageVerificationPolicyBinding storage in pkg/registry/policy/imageverificationpolicybinding/"
Task: "T071 ImageVerificationKeySet storage in pkg/registry/policy/imageverificationkeyset/"
Task: "T072 Strategy tests for both namespaced kinds"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup.
2. Phase 2: Foundational (API, cluster-scoped storage, plugin core, egress, registry client, credentials).
3. Phase 3: US1.
4. **Stop and validate**: `TestKeyBasedEnforce` and quickstart Scenario A.

### Incremental Delivery

1. Setup + Foundational → API objects served, plugin inert-safe.
2. US1 → key-based enforce (MVP, its own PR).
3. US2 → attestations. US3 → Warn/Audit rollout and metrics.
4. US4 → keyless (largest dependency surface; isolated in `trustroot/` and `verifier/keyless.go`).
5. US5 → BYOK and namespaced kinds. US6 → cache and fail-open.
6. Polish → egress integration test, printers, e2e, `make verify`.

### Parallel Team Strategy

1. Team completes Setup + Foundational together.
2. One developer on US1; another starts US6's cache (T080–T081) and US4's pattern/trust-root work (T060–T061, T063–T064).
3. After US1's verifier lands: US2, US3, US5 in parallel.

---

## Notes

- [P] = different files, no dependency on incomplete tasks.
- Every new `.go` file carries the boilerplate header; packages are lowercase single words matching the directory.
- Never hand-edit generated files; never `go mod tidy`; staging never imports `k8s.io/kubernetes`.
- Error strings follow the contracts exactly; tests assert substrings from contracts/policy.k8s.io-v1alpha1.md and contracts/admission-decision.md.
- Open item carried from research R-9: the `allowedRedirectHosts` reading of FR-020 should be confirmed in `/speckit-clarify`; T026 implements it with default-deny.
