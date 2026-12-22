---

description: "Task list for Image Signature & Attestation Verification Policy (ImageVerificationPolicy)"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec requires a dedicated negative test for each tenant-boundary property
(SC-002) and conformance-style pass/fail coverage (SC-001). quickstart.md §1 names the integration test
cases that sign-off depends on, and AGENTS.md requires relevant tests. Tests for a story are written
before or alongside its implementation, and each story ends with its integration test passing. Trivial
coverage-only unit tests are deliberately left out (AGENTS.md).

**Organization**: Tasks are grouped by user story so that each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: The user story the task belongs to (US1–US6)
- Paths are relative to the repository root

## Conventions for every task

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, clients, listers, informers,
  applyconfigurations, openapi, discovery or testdata fixtures. Regenerate them with `make update`, or
  with the narrower `hack/update-codegen.sh` while iterating.
- Never run `go mod tidy`. Dependencies change only through `hack/pin-dependency.sh` and `hack/update-vendor.sh`.
- Staging (`staging/src/k8s.io/...`) never imports `k8s.io/kubernetes`.
- Field constraints are defined in `data-model.md`. Tasks cite `data-model.md` and the field as
  `Entity.field` rather than restating the constraint. Message strings, metric names and config ranges
  are defined in the contracts/ files the tasks cite.
- Error messages, warnings, annotations and logs never contain PEM, tokens, `Authorization` headers,
  Secret data or response bodies (FR-033).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, new dependency, package skeleton

- [X] T001 Add the `ImageVerificationPolicy` feature gate (Alpha, default `false`, introduced in the current development release) to `pkg/features/kube_features.go`, then regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh`
- [X] T002 Pin `github.com/sigstore/sigstore-go` (research R1) with `hack/pin-dependency.sh github.com/sigstore/sigstore-go <version>`, then run `hack/update-vendor.sh`. If `hack/verify-vendor.sh` flags an entry in `hack/unwanted-dependencies.json`, record the justification from plan.md Complexity Tracking in that file. Updates `go.mod`, `go.sum`, `go.work.sum`, `vendor/`, `LICENSES/vendor/`
- [X] T003 [P] Create the plugin package skeleton: `plugin/pkg/admission/imageverification/doc.go`, an `OWNERS` file (copy approvers/reviewers from `plugin/pkg/admission/imagepolicy/OWNERS`), and a `doc.go` for each subpackage `imageref/`, `registry/`, `netguard/`, `credentials/`, `trust/`, `verifier/` and `cache/` under `plugin/pkg/admission/imageverification/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API, its storage, the plugin configuration and the plugin shell that every story builds on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and codegen

- [X] T004 Define the external types in `staging/src/k8s.io/api/policy/v1alpha1/doc.go`, `register.go` and `types.go`: `ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `ClusterImageTrustBundle` and `ImageTrustBundle` plus their `List` types and all nested types. Use the field names, types and optionality from `data-model.md` §1–§3. Add `+genclient`, `+genclient:nonNamespaced` (policy, cluster bundle), `+k8s:prerelease-lifecycle-gen:introduced` and `+listType`/`+optional` markers. Cover `data-model.md` `ImageVerificationPolicy.spec.*`, `ImageVerificationPolicy.status.observedGeneration`, `ImageVerificationPolicy.status.conditions`, `ImageVerificationPolicyBinding.spec.*` and `ClusterImageTrustBundle.spec.*`/`ImageTrustBundle.spec.*`. Reuse the `MatchResources`/`ParamKind`/`ParamRef` shapes from `staging/src/k8s.io/api/admissionregistration/v1` by value, as policy-local copies, so the policy group does not import admissionregistration
- [X] T005 Add matching internal types to `pkg/apis/policy/types.go` and register them in `pkg/apis/policy/register.go` (`addKnownTypes`)
- [X] T006 Create `pkg/apis/policy/v1alpha1/doc.go`, `register.go` and `defaults.go`. The defaulting functions implement `data-model.md` `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.matchConstraints` (default Pods CREATE/UPDATE plus `pods/ephemeralcontainers`), `ImageVerificationPolicy.spec.allowNamespacedParams` and `ImageVerificationPolicyBinding.spec.paramRef` (`parameterNotFoundAction` → `Deny`)
- [X] T007 Register `v1alpha1` in `pkg/apis/policy/install/install.go` with the lowest version priority, below `v1` and `v1beta1`
- [X] T008 Run `make update` to generate deepcopy, conversion, defaulters, protobuf, clientset, listers, informers, applyconfigurations, openapi (`api/openapi-spec/`, `pkg/generated/openapi`), `api/discovery/` and roundtrip fixtures under `staging/src/k8s.io/api/testdata/HEAD/policy.v1alpha1.*`. Fix any API-rule violations it reports in `staging/src/k8s.io/api/policy/v1alpha1/types.go`. Do not add them to `api/api-rules/violation_exceptions.list`
- [X] T009 [P] Add fuzz functions for the four kinds in `pkg/apis/policy/fuzzer/fuzzer.go` so the roundtrip tests produce valid enum values and non-nil required fields

### Static validation (shared entry points)

- [X] T010 Create `pkg/apis/policy/validation/imageverification.go` with `ValidateImageVerificationPolicy`/`...Update`, `ValidateImageVerificationPolicyStatusUpdate`, `ValidateImageVerificationPolicyBinding`/`...Update`, `ValidateClusterImageTrustBundle` and `ValidateImageTrustBundle`/`...Update`. Implement the rules that do not belong to one story: object meta, list maxima and uniqueness for `data-model.md` `ImageVerificationPolicy.spec.validationActions` (including the Enforce+Warn rejection), `ImageVerificationPolicy.spec.failurePolicy` (including the explicit-value requirement for `Ignore`), `ImageVerificationPolicy.spec.matchConstraints` (resource rules restricted to `pods` and `pods/ephemeralcontainers`), `ImageVerificationPolicy.spec.paramKind` (the two allowed kinds), `ImageVerificationPolicy.spec.mandatoryNamespaceSelector` (valid label selector), `ImageVerificationPolicy.spec.trust` (exactly one of keys/keyless, plus the `spec.trust: Required value` rule in contracts/api-policy-v1alpha1.md) and `ImageVerificationPolicyBinding.spec.policyName` (required, immutable). Leave stub hooks for pattern, key, keyless, attestation, paramRef and bundle rules. Later stories fill them in
- [X] T011 [P] Create the table-driven test scaffold for the T010 rules in `pkg/apis/policy/validation/imageverification_test.go`

### Registry storage and serving

- [X] T012 [P] Implement strategy and storage with a `status` subresource for `imageverificationpolicies` (cluster-scoped; spec updates bump `generation`, status updates don't) in `pkg/registry/policy/imageverificationpolicy/strategy.go` and `pkg/registry/policy/imageverificationpolicy/storage/storage.go`
- [X] T013 [P] Implement strategy and storage with a `status` subresource for `imageverificationpolicybindings` (namespaced) in `pkg/registry/policy/imageverificationpolicybinding/strategy.go` and `pkg/registry/policy/imageverificationpolicybinding/storage/storage.go`. The authz hook is added in US4 (T074)
- [X] T014 [P] Implement strategy and storage for `clusterimagetrustbundles` in `pkg/registry/policy/clusterimagetrustbundle/strategy.go` and `pkg/registry/policy/clusterimagetrustbundle/storage/storage.go`
- [X] T015 [P] Implement strategy and storage for `imagetrustbundles` in `pkg/registry/policy/imagetrustbundle/strategy.go` and `pkg/registry/policy/imagetrustbundle/storage/storage.go`
- [X] T016 Serve the four resources for `policy.k8s.io/v1alpha1` from `pkg/registry/policy/rest/storage_policy.go`, only when `utilfeature.DefaultFeatureGate.Enabled(features.ImageVerificationPolicy)` (depends on T012–T015)
- [X] T017 Add `policyapiv1alpha1.SchemeGroupVersion` to `alphaAPIGroupVersionsDisabledByDefault` in `pkg/controlplane/instance.go`
- [X] T018 [P] Add storage-path entries for the four resources to `test/integration/etcd/data.go`, gated the same way as existing alpha entries

### Plugin configuration API (FR-037)

- [X] T019 Create the `ImageVerificationConfiguration` API (`imageverification.admission.k8s.io/v1alpha1`) modeled on `plugin/pkg/admission/eventratelimit/apis/`, in `plugin/pkg/admission/imageverification/apis/imageverification/{doc.go,register.go,types.go}`, `.../apis/imageverification/v1alpha1/{doc.go,register.go,types.go,defaults.go}` and `.../apis/imageverification/install/install.go`. Fields and defaults: `data-model.md` §8 `ImageVerificationConfiguration.*` with the schema in contracts/admission-plugin-configuration.md. Then run `make update` for deepcopy/conversion/defaults
- [X] T020 Implement config validation in `plugin/pkg/admission/imageverification/apis/imageverification/validation/validation.go`, using the ranges in contracts/admission-plugin-configuration.md (`verificationTimeout`, `cache.ttl`, `cache.maxEntries`, `limits.*`, `defaultTrustRoot.type` with `clusterImageTrustBundleName` required only for `ClusterImageTrustBundle`, `trustEndpointAllowlist[].url` scheme, `instanceCredentials[].host` normalized). Errors use the format `ImageVerificationConfiguration: <field path>: <reason>`. Add table tests in `.../validation/validation_test.go`
- [X] T021 Implement config loading from `io.Reader` (nil reader = all defaults) in `plugin/pkg/admission/imageverification/config.go`, following `plugin/pkg/admission/eventratelimit/config.go`. When `insecureHTTPHosts` is non-empty, log one startup warning that names the hosts

### Plugin shell, image references, network guard and metrics

- [X] T022 Implement plugin registration in `plugin/pkg/admission/imageverification/admission.go`: `PluginName = "ImageVerification"`, `Register(plugins)`, `admission.ValidationInterface`, and `Handles()` that returns false when the feature gate is off and otherwise accepts CREATE/UPDATE on `pods` and UPDATE on `pods/ephemeralcontainers` (`status` and other subresources ignored, research R12). Wire `SetExternalKubeInformerFactory`/`SetExternalKubeClientSet` for policy and binding informers, Namespace lister and loopback client. `ValidateInitialization` checks only what is needed when the gate is on. `Validate()` returns nil without touching informers while no policy exists
- [X] T023 Register the plugin in `pkg/kubeapiserver/options/plugins.go`: import, add to `AllOrderedPlugins` directly after `validatingadmissionpolicy.PluginName` and before the validating webhook, add to `RegisterAllAdmissionPlugins`, and add it to the default-on set (research R3). Update any plugin-ordering expectations in `pkg/kubeapiserver/options/plugins_test.go` and `cmd/kube-apiserver/app/options/` tests if they enumerate plugins
- [X] T024 [P] Implement reference normalization in `plugin/pkg/admission/imageverification/imageref/normalize.go` per contracts/image-pattern-grammar.md §Normalization, producing `data-model.md` `ImageRef.registry`, `ImageRef.repository`, `ImageRef.tag`, `ImageRef.digest` and `ImageRef.pinned`. Use `github.com/distribution/reference.ParseNormalizedNamed`, lowercase the host, elide `:443` and map `index.docker.io` → `docker.io`. The package may import only stdlib, `distribution/reference` and `go-digest`, so `pkg/apis/policy/validation` can import it (see Notes)
- [X] T025 [P] Implement the anchored, segment-aware glob engine in `plugin/pkg/admission/imageverification/imageref/pattern.go`: `ParseImagePattern`, `ParseSubjectPattern`, `(*Pattern).Match(string) bool`, and an `IsAllWildcard` check, per contracts/image-pattern-grammar.md (host `*` excludes `.` and `:`, path `*` excludes `/`, `**` only as a whole segment after `/`, subject `*` excludes `/`, `@` and `:`). No regexp from user input
- [X] T026 [P] Write table tests covering every row of the normalization, pattern and subject tables in contracts/image-pattern-grammar.md, plus a Go fuzz target `FuzzMatch` that asserts `Match` never panics and a normalized reference always matches its own literal pattern, in `plugin/pkg/admission/imageverification/imageref/imageref_test.go`
- [X] T027 [P] Implement the outbound guard in `plugin/pkg/admission/imageverification/netguard/netguard.go` (research R7). It builds an `http.Client` whose `DialContext` resolves once, refuses loopback/link-local/unspecified/multicast and service/pod-CIDR addresses unless the host is allowlisted for internal addresses, and dials the vetted IP. `CheckRedirect` re-checks the target host against the same host predicate and strips `Authorization` when the host changes. It takes a `HostPolicy` interface, so registry-host matching (US1) and trust-endpoint allowlisting (US3/US5) plug in later. Use `utilnet.NewProxierWithNoProxyCIDR` and the egress-selector `cluster` dialer when configured. Errors use the infra-cause strings in contracts/decision-and-observability.md (`registry <host> resolves to internal address`, `endpoint <url> not in trustEndpointAllowlist`)
- [X] T028 [P] Write netguard tests with a fake resolver in `plugin/pkg/admission/imageverification/netguard/netguard_test.go`: 127.0.0.1, ::1, 169.254.169.254 and an in-service-CIDR IP are refused, a DNS-rebinding resolver (public then internal) is not re-resolved, a redirect to a non-allowed host is refused, and `Authorization` is stripped on a cross-host redirect
- [X] T029 [P] Define every metric in contracts/decision-and-observability.md §Metrics (namespace `apiserver`, subsystem `image_verification`, `metrics.ALPHA`) in `plugin/pkg/admission/imageverification/metrics.go`, registered once through `legacyregistry`, with small typed helper functions for recording each one
- [X] T030 Create the shared integration test harness in `test/integration/apiserver/imageverification/main_test.go` and `test/integration/apiserver/imageverification/harness_test.go`. The harness starts kube-apiserver through `test/integration/framework` with the gate on, `--runtime-config=policy.k8s.io/v1alpha1=true` and an admission config file built from an `ImageVerificationConfiguration`. It runs an in-process TLS OCI registry (`httptest`) that implements manifests by digest, referrers with `artifactType` filter and pagination, `.sig`/`.att` tag fallback and blobs, with an injectable delay, per-path request counter and response size. It provides an audit-log reader for `image-verification.k8s.io/decision` and a `/metrics` scraper
- [X] T031 [P] Create key-based signing helpers in `test/integration/apiserver/imageverification/signing_test.go`: generate ECDSA P-256 keys, push random image manifests and return digests, attach cosign signatures and DSSE/in-toto SLSA provenance attestations (sigstore-go bundle format via referrers, plus legacy `.sig`/`.att` tags) to the in-process registry

**Checkpoint**: The API is served behind the gate and the plugin is registered and inert. User stories can start.

---

## Phase 3: User Story 1 - Enforce key-based signatures cluster-wide (Priority: P1) 🎯 MVP

**Goal**: An operator-created policy with inline keys and `mandatoryNamespaceSelector` rejects Pods whose in-scope images lack a valid signature or the required attestation, and admits correctly signed, digest-pinned Pods. Failures are bounded and fail closed.

**Independent Test**: `make test-integration WHAT=./test/integration/apiserver/imageverification KUBE_TEST_ARGS="-run 'TestKeyBasedEnforce|TestEphemeralContainerAndImageUpdate|TestNoInScopeImagesNoNetwork|TestFailurePolicy|TestLimits|TestKeyRotationInvalidatesCache|TestFeatureGateOff'"`. Only the signed+attested digest is admitted, tag-only and alternate spellings are handled per SC-001, and out-of-scope Pods cause zero registry requests.

### Tests for User Story 1

- [X] T032 [P] [US1] Write `TestKeyBasedEnforce` in `test/integration/apiserver/imageverification/keybased_test.go`. It covers (a) signed+attested is admitted with an `allow` audit decision naming policy, image and digest, (b) unsigned, (c) wrong key, (d) missing attestation, (e) tag-only with the pin-by-digest message, (f) alternate spellings (`REGISTRY…`, `:443`) still in scope, (g) one failing init container fails the Pod, and (h) a Deployment's ReplicaSet records the rejection event. Messages match contracts/decision-and-observability.md
- [X] T033 [P] [US1] Write `TestEphemeralContainerAndImageUpdate` (unsigned image via `pods/ephemeralcontainers` and via container image update rejected, label-only update of a Pod with an unchanged tag-only image admitted) in `test/integration/apiserver/imageverification/update_test.go`
- [X] T034 [P] [US1] Write `TestNoInScopeImagesNoNetwork` (registry request counter stays 0, no audit annotation) and `TestFeatureGateOff` (resources return 404, Pods admitted, zero registry requests) in `test/integration/apiserver/imageverification/scope_test.go`
- [X] T035 [P] [US1] Write `TestFailurePolicy` in `test/integration/apiserver/imageverification/failure_test.go`. Stalled registry with `Fail` is denied within `verificationTimeout` + 1s. With `Ignore` the Pod is admitted, an audit `fail-open` entry is written and `fail_open_total` increments. An invalid signature with `Ignore` is still denied. A malformed CEL expression with `Fail` gives `policy misconfigured:`
- [X] T036 [P] [US1] Write `TestLimits` (1000 referrers → `referrer limit 64 exceeded`, a 50 MiB attestation → infra error, both under `Fail`) and `TestKeyRotationInvalidatesCache` (change `spec.trust.keys`, the previously allowed digest is re-verified and denied) in `test/integration/apiserver/imageverification/limits_test.go`

### Validation for User Story 1

- [X] T037 [US1] Implement pattern validation in `pkg/apis/policy/validation/imageverification.go` for `data-model.md` `ImageVerificationPolicy.spec.matchImages` using `imageref.ParseImagePattern`/`IsAllWildcard` (contracts/image-pattern-grammar.md rejections). Implement key validation for `data-model.md` `ImageVerificationPolicy.spec.trust.keys` (PEM parsed with `crypto/x509.ParsePKIXPublicKey`, supported algorithms only, PEM never echoed in the error). Add the cases to `pkg/apis/policy/validation/imageverification_test.go`
- [X] T038 [US1] Implement attestation validation for `data-model.md` `ImageVerificationPolicy.spec.attestations` (name uniqueness, `predicateType` URI, each `conditions[].expression` compiled to `bool` through the compiler from T042 using the stored-version environment; compile errors are rejected on create) in `pkg/apis/policy/validation/imageverification.go`, with cases in `pkg/apis/policy/validation/imageverification_test.go` (depends on T042)

### Implementation for User Story 1

- [X] T039 [P] [US1] Implement the bounded OCI distribution client in `plugin/pkg/admission/imageverification/registry/client.go` (research R6). It provides `Manifest(ctx, ref, digest)`, `Referrers(ctx, repo, digest, artifactType)` with pagination stopped at `limits.maxReferrers`, `.sig`/`.att` tag fallback, and `Blob(ctx, repo, digest)`. Every body is wrapped in a byte limiter that enforces `limits.maxAttestationBytes` per payload and a per-image `limits.maxTotalBytesPerImage` budget. Every fetched manifest and blob is digest-verified with `go-digest`. Bearer-challenge and basic auth take a `credentials.Provider`. The transport comes from netguard. Errors are typed (`ErrInfra` vs. not found)
- [X] T040 [P] [US1] Write registry client tests against an `httptest` server in `plugin/pkg/admission/imageverification/registry/client_test.go`: pagination limit, byte limits, digest mismatch rejected, token challenge flow, and no credential sent after a cross-host redirect
- [X] T041 [P] [US1] Implement host-scoped credentials in `plugin/pkg/admission/imageverification/credentials/credentials.go` (research R8). It reads the Pod's `imagePullSecrets` and its ServiceAccount's pull secrets with `GET` through the loopback client under the admission deadline, parses them with `pkg/credentialprovider`, and keeps only entries whose host **exactly** equals the normalized image host (`data-model.md` `ImageRef.registry`). `instanceCredentials` is used only for its exact `host`. Add tests in `.../credentials/credentials_test.go` covering exact-host match, no glob match, and instance credentials never used for other hosts
- [X] T042 [P] [US1] Implement CEL compilation of attestation conditions in `plugin/pkg/admission/imageverification/compile.go` (research R10). Build on `k8s.io/apiserver/pkg/cel/environment` at the compatibility version, with variables `image`, `predicateType`, `predicate` (dyn), `signer` and `params`. The result must be `bool`. Apply VAP per-call and runtime cost limits. Export a compile function that validation (T038) and the status controller (T088) reuse. Tests are in `.../compile_test.go`
- [X] T043 [US1] Implement key-based verification in `plugin/pkg/admission/imageverification/verifier/verifier.go` using sigstore-go (`verify.NewSignedEntityVerifier` with a public-key `TrustedMaterial`). It verifies image signatures (FR-013) and DSSE attestations bound to the verified digest with a matching `predicateType` (FR-016), ignoring unsigned, mis-bound or wrongly typed attestations. It returns the decoded predicate for CEL and the signer (key name) for audit. Definitive failures map to the reason strings in contracts/decision-and-observability.md (`no signature verifiable with the configured trust`, `required attestation "<name>" (<predicateType>) not found`) (depends on T039)
- [X] T044 [US1] Write verifier tests in `plugin/pkg/admission/imageverification/verifier/verifier_test.go`: valid key, wrong key, attestation with subject digest ≠ image digest ignored, attestation with wrong predicateType ignored, and an unsigned attestation ignored
- [X] T045 [US1] Implement inline-key trust resolution in `plugin/pkg/admission/imageverification/trust/resolve.go`, producing `data-model.md` `EffectiveTrust.verifierMaterial` for inline keys and `data-model.md` `EffectiveTrust.fingerprint` (hash of inline trust; the param/bundle components are added in US3/US4/US5). An unparseable key yields a `policy misconfigured:` error
- [X] T046 [P] [US1] Implement the verification cache in `plugin/pkg/admission/imageverification/cache/cache.go` (research R9). It wraps `k8s.io/utils/lru` with TTL and `singleflight`, keyed per `data-model.md` `VerificationResult.key` and `data-model.md` `VerificationResult.fingerprint`. Only definitive outcomes are stored (`data-model.md` `VerificationResult.outcome`). Expiry is `data-model.md` `VerificationResult.expiresAt`, and `cache.maxEntries` bounds the size (FR-024). `ttl: 0` disables caching. Fail-open and unpinned results are rejected at the API. Hit/miss counters are recorded via metrics.go
- [X] T047 [P] [US1] Write cache tests in `plugin/pkg/admission/imageverification/cache/cache_test.go`: distinct fingerprints never share an entry, generation change misses, expiry at min(TTL, NotAfter), LRU eviction at max, a fail-open store is refused, and concurrent misses collapse to one compute
- [X] T048 [US1] Implement Pod image extraction and update diffing in `plugin/pkg/admission/imageverification/dispatcher.go`. It walks `containers`, `initContainers` and `ephemeralContainers` with `containerPath`, and on UPDATE verifies only the multiset difference new − old by normalized reference (research R12)
- [X] T049 [US1] Implement applicable-policy resolution for mandatory application in `plugin/pkg/admission/imageverification/dispatcher.go`. A policy applies when `data-model.md` `ImageVerificationPolicy.spec.mandatoryNamespaceSelector` matches the Pod's Namespace labels, `data-model.md` `ImageVerificationPolicy.spec.matchConstraints` matches the request (through `k8s.io/apiserver/pkg/admission/plugin/policy/matching`), and at least one image matches `data-model.md` `ImageVerificationPolicy.spec.matchImages`. Mandatory application uses only the policy's own trust and never reads namespaced objects (FR-006). When no image matches, the dispatcher returns before any network call
- [X] T050 [P] [US1] Implement the FR-032 control-plane-namespace rule (`kube-system`, `kube-public`, `kube-node-lease` excluded unless the policy's selector names them explicitly by `kubernetes.io/metadata.name`) in `plugin/pkg/admission/imageverification/exemption.go`, with tests in `.../exemption_test.go`
- [X] T051 [US1] Implement per-image verification in `plugin/pkg/admission/imageverification/dispatcher.go`. A tag-only reference under an `Enforce` policy returns the FR-010 pin-by-digest reason without network access. Otherwise the dispatcher runs cache lookup → trust resolve → registry fetch → verify → CEL evaluation (CEL false and CEL error map to the attestation reason strings). A single `verificationTimeout` context (capped by the request deadline) covers all outbound calls for the request (FR-025). Infra errors and misconfiguration are classified separately from definitive failures (FR-026, FR-028, FR-029)
- [X] T052 [US1] Implement decision aggregation in `plugin/pkg/admission/imageverification/decision.go`. It produces one `data-model.md` `Decision` per (policy, trust source) with `data-model.md` `Decision.outcome` limited to `allow`/`deny`/`fail-open` here. Under `failurePolicy: Fail`, infra errors become `deny` with `verification could not complete:` or `policy misconfigured:`. Under `Ignore` they become `fail-open`, which increments `fail_open_total`. Definitive failures are always `deny`. The audit annotation `image-verification.k8s.io/decision` is written via `a.AddAnnotation` with the JSON shape in contracts/decision-and-observability.md, and only for in-scope Pods. The 403 message format joins entries with `; ` in container order, at most 5 then `(and N more)`. `decisions_total`, `duration_seconds` and `config_errors_total` are recorded
- [X] T053 [US1] Write decision tests in `plugin/pkg/admission/imageverification/decision_test.go`: message truncation, Enforce request rejected if any deny, fail-open counted, and no PEM/`Bearer`/Secret bytes in any message for inputs seeded with such values
- [X] T054 [US1] Wire the US1 path into `Validate()` in `plugin/pkg/admission/imageverification/admission.go`. It plugs the registry-host `HostPolicy` into netguard, allowing a host only when some current policy's `matchImages` host equals it and internal resolution only for `registryAllowInternal` hosts (FR-020), and runs dispatcher → decision. The Pod object is never mutated (FR-012)
- [X] T055 [P] [US1] Add `BenchmarkCachedAdmission` (warm cache, 3 containers, 2 policies) in `plugin/pkg/admission/imageverification/admission_bench_test.go` to track SC-003 (< 10 ms p99)
- [X] T056 [US1] Make T032–T036 pass. Run `make test WHAT=./plugin/pkg/admission/imageverification/...` and `make test WHAT=./pkg/apis/policy/validation`

**Checkpoint**: MVP. Key-based enforcement works end to end and fails closed.

---

## Phase 4: User Story 2 - Roll out a policy in Warn/Audit mode, then enforce (Priority: P1)

**Goal**: `Warn` returns client warnings, `Audit` records only, and switching to `Enforce` takes effect immediately without cached carry-over. Tag-only references under Warn/Audit-only policies are reported as unpinned.

**Independent Test**: `make test-integration WHAT=./test/integration/apiserver/imageverification KUBE_TEST_ARGS="-run TestWarnAuditThenEnforce"`.

### Tests for User Story 2

- [X] T057 [P] [US2] Write `TestWarnAuditThenEnforce` in `test/integration/apiserver/imageverification/warn_audit_test.go`. Under Warn the Pod is admitted with a `Warning` header prefixed `image verification (warn): policy "<p>":`, an audit `deny` entry with `actions:["Warn"]` and a `decisions_total{action="Warn",result="deny"}` delta. Under Audit the Pod is admitted with no warning and an audit entry. After patching to Enforce the same digest is rejected. Under Warn, a tag-only reference produces `outcome: unpinned` and `(unpinned — not enforceable)` in the warning, with `unpinned_total` incremented
- [X] T058 [P] [US2] Add decision unit cases for Warn, Audit, Warn+Audit, Enforce+Audit and unpinned to `plugin/pkg/admission/imageverification/decision_test.go`

### Implementation for User Story 2

- [X] T059 [US2] Extend `plugin/pkg/admission/imageverification/decision.go` to apply `data-model.md` `ImageVerificationPolicy.spec.validationActions`. `Warn` emits `warning.AddWarning` with the contract prefix and is never combined with Enforce. `Audit` writes the annotation only. A non-Enforce failure is reported as `data-model.md` `Decision.outcome` `warn` (Warn) or `deny` with `actions:["Audit"]` (Audit) per contracts/decision-and-observability.md, and the request is admitted
- [X] T060 [US2] Implement unpinned handling in `plugin/pkg/admission/imageverification/dispatcher.go` (FR-010). For policies without `Enforce`, a tag-only reference is resolved to its current digest through `registry.Manifest` (HEAD by tag) for reporting, verified, and labeled `data-model.md` `Decision.outcome` `unpinned`. Its result is never stored in the cache. `unpinned_total` is incremented
- [X] T061 [US2] Confirm the cache key from T046 uses `policy.Generation`, so a `validationActions` change cannot serve a prior decision, and cover it in T057. Change `plugin/pkg/admission/imageverification/cache/cache.go` only if the test fails

**Checkpoint**: US1 and US2 together support a safe dry-run → enforce rollout.

---

## Phase 5: User Story 3 - Keyless verification tied to a CI identity (Priority: P2)

**Goal**: Keyless policies accept only signatures whose Fulcio certificate chains to the resolved trust root, carry a verified transparency-log inclusion proof, were signed inside certificate validity, and match an exact issuer plus an anchored subject pattern.

**Independent Test**: `make test-integration WHAT=./test/integration/apiserver/imageverification KUBE_TEST_ARGS="-run TestKeylessIdentity"`. Only the `acme` workflow under the right issuer with a valid tlog proof is admitted. Tests use the subject pattern `https://github.com/acme/**` (research R15; the spec's `acme/*` example is a single segment under FR-015).

### Tests for User Story 3

- [X] T062 [P] [US3] Create keyless test fixtures in `test/integration/apiserver/imageverification/sigstore_test.go`: a test Fulcio CA, a Rekor log key and a TSA, assembled into a `trusted_root.json` with sigstore-go test utilities. Add a helper that issues a short-lived leaf certificate with a chosen issuer extension and SAN, signs a digest, and produces a bundle with or without an inclusion proof
- [X] T063 [P] [US3] Write `TestKeylessIdentity` in `test/integration/apiserver/imageverification/keyless_test.go`, using a `ClusterImageTrustBundle` with `trustedRoot` and `trustRootRef`. Cases: acme ✓, acme-evil ✗ and acmeX ✗ (identity-mismatch reason), wrong issuer ✗, no tlog proof ✗ (`no transparency-log inclusion proof…`), signing time outside validity ✗, and a certificate from an untrusted CA ✗

### Validation for User Story 3

- [X] T064 [US3] Implement keyless validation in `pkg/apis/policy/validation/imageverification.go` for `data-model.md` `ImageVerificationPolicy.spec.trust.keyless.identities` (count bounds, `issuer` an absolute URL, `subject` parsed with `imageref.ParseSubjectPattern`, all-wildcard rejected) and `data-model.md` `ImageVerificationPolicy.spec.trust.keyless.trustRootRef` (valid object name). Add cases to `pkg/apis/policy/validation/imageverification_test.go`
- [X] T065 [P] [US3] Implement `ValidateClusterImageTrustBundle`/`ValidateImageTrustBundle` in `pkg/apis/policy/validation/imageverification.go` for `data-model.md` `ClusterImageTrustBundle.spec.keys`, `ClusterImageTrustBundle.spec.trustedRoot` (size bound, parses as a Sigstore trusted root) and `ClusterImageTrustBundle.spec.tuf` (`mirror` scheme, mutual exclusion with `trustedRoot`, at-least-one rule). The same rules apply to `ImageTrustBundle.spec.keys`, `ImageTrustBundle.spec.trustedRoot` and `ImageTrustBundle.spec.tuf`. Add cases to the test file

### Implementation for User Story 3

- [X] T066 [US3] Extend `plugin/pkg/admission/imageverification/trust/resolve.go` to resolve `trustRootRef` to a `ClusterImageTrustBundle` (informer lister) and build `root.TrustedMaterial` from `spec.trustedRoot`. When `trustRootRef` is nil, apply `defaultTrustRoot` (`ClusterImageTrustBundle` by name, `None` → `policy misconfigured: no trust root`, `PublicGood` → the material from T067). Add the bundle's `(kind, name, UID, resourceVersion)` to `data-model.md` `EffectiveTrust.fingerprint` and compute `data-model.md` `EffectiveTrust.notAfter`. Identities always come from the policy (`data-model.md` `EffectiveTrust.identities`)
- [X] T067 [US3] Implement the background TUF refresher in `plugin/pkg/admission/imageverification/trust/tuf.go` (research R5). It uses sigstore-go's TUF client with an in-memory metadata store, refreshes at startup and every 24 h off the admission path, and keeps the last good root until it expires. Its HTTP client comes from netguard with a trust-endpoint `HostPolicy`. For `PublicGood` that policy implicitly allowlists only `https://tuf-repo-cdn.sigstore.dev` and uses the embedded public-good root. The TUF root version is exposed for the fingerprint
- [X] T068 [US3] Implement keyless verification in `plugin/pkg/admission/imageverification/verifier/keyless.go`. It uses sigstore-go with `verify.WithTransparencyLog(1)` and integrated or signed timestamps, plus a certificate identity policy checked against each `{issuer, subject}`: issuer by exact equality, subject by `imageref.ParseSubjectPattern(...).Match(SAN)`. Never use sigstore-go's regexp identity matching. Reasons follow contracts/decision-and-observability.md. Signer `{issuer, subject}` and the cert `NotAfter` are returned for the cache expiry and audit
- [X] T069 [P] [US3] Write keyless verifier unit tests in `plugin/pkg/admission/imageverification/verifier/keyless_test.go` covering every FR-014 condition (a)–(d) independently, plus `*@acme.com` against `alice@acme.com.evil.io` and `alice@sub.acme.com`
- [X] T070 [US3] Make T063 pass

**Checkpoint**: Keyless policies work with an explicit trust bundle and with the public-good default.

---

## Phase 6: User Story 4 - Namespace owners bring their own keys, where the cluster permits it (Priority: P2)

**Goal**: Namespace-scoped bindings activate a policy only in their own namespace, take parameters only from that namespace and only when the policy opts in (or the creator holds `parameterize`), and can only add verification on top of mandatory application.

**Independent Test**: `make test-integration WHAT=./test/integration/apiserver/imageverification KUBE_TEST_ARGS="-run TestTenantParams"` and `make test WHAT=./pkg/registry/policy/...`. Every SC-002 tenant-boundary property has its own negative subtest.

### Tests for User Story 4

- [X] T071 [P] [US4] Write binding authz unit tests in `pkg/registry/policy/imageverificationpolicybinding/authz_test.go`, modeled on `pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz_test.go`. Cases: no paramRef → allowed; paramRef without get/list on the paramKind → forbidden; paramRef on a policy with `allowNamespacedParams:false` without `parameterize` → forbidden; with `parameterize` → allowed; checks re-run when `policyName`/`paramRef` change on update
- [X] T072 [P] [US4] Write `TestTenantParams` in `test/integration/apiserver/imageverification/tenant_test.go` as a team-a admin with a namespace-scoped `admin` RoleBinding only. Subtests: team-a signed Pod admitted; team-b Pod unaffected by the team-a binding; cross-namespace `paramRef.namespace` rejected with the message in data-model.md §2; params on the non-opt-in policy rejected; a param-less binding to it accepted; a cluster admin granted `parameterize` succeeds; deleting the operator's namespaced binding doesn't remove mandatory enforcement; a digest allowed under team-a's key is re-verified (and denied) for team-b with a different key (cache isolation); missing param with default `parameterNotFoundAction` → deny; key rotation in the `ImageTrustBundle` takes effect on the next admission

### Implementation for User Story 4

- [X] T073 [US4] Implement binding validation in `pkg/apis/policy/validation/imageverification.go` for `data-model.md` `ImageVerificationPolicyBinding.spec.paramRef` (namespace empty or equal to the binding's namespace, exact error text in data-model.md §2; name xor selector; `parameterNotFoundAction` enum) and `data-model.md` `ImageVerificationPolicyBinding.spec.matchResources` (VAP MatchResources validation). Add cases to `pkg/apis/policy/validation/imageverification_test.go`
- [X] T074 [US4] Implement write-time authorization in `pkg/registry/policy/imageverificationpolicybinding/authz.go` following data-model.md §2 "Write-time checks" 1–3 and `data-model.md` `ImageVerificationPolicy.spec.allowNamespacedParams`. The checks are a paramKind `get`/`list` check in the binding's namespace and, when the referenced policy has `allowNamespacedParams:false`, a `parameterize` check on `policy.k8s.io/imageverificationpolicies/<policyName>`. Wire it into `strategy.go` `Validate`/`ValidateUpdate` and pass the authorizer and a policy getter from `storage/storage.go` and `pkg/registry/policy/rest/storage_policy.go`
- [X] T075 [US4] Extend applicable-policy resolution in `plugin/pkg/admission/imageverification/dispatcher.go` with bindings. It lists bindings only in the Pod's namespace via the lister. `data-model.md` `ImageVerificationPolicyBinding.spec.matchResources` `namespaceSelector` is ANDed with the binding's own namespace. Each matching binding is a separate (policy, `binding <ns>/<name>`) pair evaluated together with mandatory pairs, all of which must pass (research R11). A binding whose `data-model.md` `ImageVerificationPolicyBinding.spec.policyName` names a missing policy is inert
- [X] T076 [US4] Extend `plugin/pkg/admission/imageverification/trust/resolve.go` with param resolution for bindings. The `paramRef` is resolved in the binding's namespace only (`ImageTrustBundle` keys/trustedRoot, or `ConfigMap` `.pub` keys per data-model.md §3) and `parameterNotFoundAction` is applied. The param object's `(kind, ns, name, UID, resourceVersion)` is added to `data-model.md` `EffectiveTrust.fingerprint`. Keyless identities never come from params. Params expose `params` to CEL (T042)
- [X] T077 [P] [US4] Add aggregated bootstrap rules in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: `admin`/`edit` get read/write on `imageverificationpolicybindings` and `imagetrustbundles`, and `view` gets read, all gated on the feature. No default role gets `parameterize` or write access to cluster-scoped kinds. Regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` with `UPDATE_BOOTSTRAP_POLICY_FIXTURES=true make test WHAT=./plugin/pkg/auth/authorizer/rbac/bootstrappolicy`
- [X] T078 [US4] Make T071 and T072 pass

**Checkpoint**: Tenants can self-serve keys without being able to weaken or redirect operator enforcement.

---

## Phase 7: User Story 5 - Private Sigstore deployment for air-gapped clusters (Priority: P3)

**Goal**: Keyless verification against an operator-owned TUF mirror, CA and log, with the API server contacting only allowlisted endpoints and never public Sigstore.

**Independent Test**: `make test-integration WHAT=./test/integration/apiserver/imageverification KUBE_TEST_ARGS="-run TestPrivateTrustRootAllowlist"`.

### Tests for User Story 5

- [X] T079 [P] [US5] Write `TestPrivateTrustRootAllowlist` in `test/integration/apiserver/imageverification/private_trust_test.go` with an in-process TUF repository (`httptest`) serving the T062 trusted root. Cases: an allowlisted mirror with `allowInternalAddresses:true` verifies, and the dial log shows no `sigstore.dev` host; a non-allowlisted mirror gives `policy misconfigured: endpoint … not in trustEndpointAllowlist` with zero dials; a mirror at 127.0.0.1 or 169.254.169.254 without `allowInternalAddresses` is refused; a namespaced `ImageTrustBundle.spec.tuf` naming an unlisted endpoint is never contacted

### Implementation for User Story 5

- [X] T080 [US5] Extend `plugin/pkg/admission/imageverification/trust/tuf.go` to run one refresher per distinct `data-model.md` `ClusterImageTrustBundle.spec.tuf` / `ImageTrustBundle.spec.tuf` mirror. Mirrors are checked against `trustEndpointAllowlist` at use time, not write time. A non-allowlisted mirror yields a config error and is never dialed (`data-model.md` `EffectiveTrust.endpoints`). Refreshers are stopped when no bundle references the mirror any more
- [X] T081 [US5] Implement the trust-endpoint `HostPolicy` in `plugin/pkg/admission/imageverification/netguard/allowlist.go` with exact `scheme://host[:port]` prefix matching from `trustEndpointAllowlist`, per-entry `allowInternalAddresses`, and `https` only unless the host is in `insecureHTTPHosts`. When `defaultTrustRoot.type` is not `PublicGood`, the implicit public-good entry is removed. Add tests in `.../netguard/allowlist_test.go`
- [X] T082 [US5] Make T079 pass

**Checkpoint**: Air-gapped keyless works with no public egress.

---

## Phase 8: User Story 6 - Break-glass and staged onboarding (Priority: P3)

**Goal**: Operator-enabled, audited namespace exemptions that tenants cannot grant themselves and that never apply to non-exemptible namespaces.

**Independent Test**: `make test-integration WHAT=./test/integration/apiserver/imageverification KUBE_TEST_ARGS="-run TestNamespaceExemption"`.

### Tests for User Story 6

- [X] T083 [P] [US6] Write `TestNamespaceExemption` in `test/integration/apiserver/imageverification/exemption_test.go`. Cases: with exemptions disabled (default) the annotation is ignored and the Pod denied; with them enabled an unsigned Pod is admitted, the audit outcome is `skipped-by-exemption` and `exemption_skips_total` increments; a namespace in `nonExemptibleNamespaces` is still verified; a namespace `admin` (RoleBinding only) gets 403 when patching the Namespace annotation

### Implementation for User Story 6

- [X] T084 [US6] Extend `plugin/pkg/admission/imageverification/exemption.go` to honor `image-verification.k8s.io/skip: "true"` on the Namespace (lister) only when `namespaceExemptions.enabled` is true and the namespace is not in `nonExemptibleNamespaces` (FR-030). Extend `decision.go` to emit a `data-model.md` `Decision.outcome` `skipped-by-exemption` entry per applicable policy and increment `exemption_skips_total` (FR-031). Add cases to `plugin/pkg/admission/imageverification/exemption_test.go`
- [X] T085 [P] [US6] Document in the godoc of `ImageVerificationPolicySpec` in `staging/src/k8s.io/api/policy/v1alpha1/types.go` that the skip annotation is honored only when the operator enables it, and that update rights on Namespace objects grant the ability to exempt a namespace (FR-031). Run `make update` to propagate it to openapi
- [X] T086 [US6] Make T083 pass

**Checkpoint**: All user stories work on their own.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Status reporting (FR-028), e2e, hardening and verification across all stories

- [X] T087 [P] Write status controller tests in `pkg/controller/imageverificationpolicystatus/controller_test.go`: bad CEL gives `CELCompiled=False` with the expression path, a missing `trustRootRef` gives `TrustResolved=False`, a non-allowlisted mirror gives `TrustResolved=False`, a binding to a missing policy gives `ParamResolved=False reason=PolicyNotFound`, a missing param gives `reason=ParamNotFound`, and `observedGeneration` is tracked
- [X] T088 Implement the status controller in `pkg/controller/imageverificationpolicystatus/controller.go` (research R13), modeled on `pkg/controller/validatingadmissionpolicystatus/controller.go`. It writes `data-model.md` `ImageVerificationPolicy.status.conditions` (`Ready`, `CELCompiled`, `TrustResolved`) and `ImageVerificationPolicy.status.observedGeneration`, plus `data-model.md` `ImageVerificationPolicyBinding.status.conditions` (`Ready`, `ParamResolved`) and `ImageVerificationPolicyBinding.status.observedGeneration`, with the reasons in contracts/api-policy-v1alpha1.md §Status contract. It reuses the compile function (T042) and trust resolver (T045/T066/T076) and requeues on referenced bundle/param changes
- [X] T089 Start the status controller as a kube-apiserver post-start hook `start-image-verification-policy-status-controller`, only when the feature gate is on and `policy.k8s.io/v1alpha1` is enabled, in `pkg/controlplane/apiserver/server.go` (or next to the existing post-start hooks registered in `pkg/controlplane/instance.go`). Add the hook name to any health-check expectations in `test/integration/apiserver/health_handlers_test.go`
- [X] T090 [P] Add table-printer columns (policy: VALIDATIONACTIONS, FAILUREPOLICY, READY, AGE; binding: POLICY, PARAM, READY, AGE) in `pkg/printers/internalversion/printers.go` with cases in `pkg/printers/internalversion/printers_test.go`
- [X] T091 [P] Add the alpha e2e test (key-based path only, images pushed to an in-cluster registry, Warn → Enforce) tagged `[Feature:ImageVerificationPolicy]` `[FeatureGate:ImageVerificationPolicy]` `[Alpha]` in `test/e2e/apimachinery/image_verification.go`
- [X] T092 [P] Add a log-scrubbing assertion to the harness in `test/integration/apiserver/imageverification/harness_test.go`. After every test, the captured apiserver log, warnings and audit annotations contain no `BEGIN `, `Bearer ` or `Authorization:` and none of the pull-secret values used (quickstart §3)
- [X] T093 [P] Add an integration timing assertion for the uncached path against the in-process registry (< 2 s p95 over 20 distinct digests, SC-003) in `test/integration/apiserver/imageverification/latency_test.go`
- [X] T094 Run `make update` and then `make verify` (codegen, API lint, boilerplate, vendor, feature lists, import-boss, golangci-lint) and fix findings in the files that produced them
- [X] T095 Run the full `make test` set and `make test-integration WHAT=./test/integration/apiserver/imageverification` from quickstart.md §1, plus `make test-integration WHAT=./test/integration/etcd`, and walk through quickstart.md §2 on `hack/local-up-cluster.sh`, recording any deviation in specs/001-image-verification-policy/quickstart.md

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies. T002 (vendor) must finish before any task that imports sigstore-go (T043, T066–T068).
- **Foundational (Phase 2)**: Depends on Setup and blocks all user stories. Internal order: T004 → T005 → T006 → T007 → T008 → (T009, T010–T018 in parallel where marked) and T019 → T020 → T021 → T022 → T023. T024–T029 can run in parallel with the API tasks. T030 needs T008 and T022.
- **US1 (Phase 3)**: Depends on Foundational. It is the MVP.
- **US2 (Phase 4)**: Depends on US1 (it extends `decision.go`/`dispatcher.go` built in US1).
- **US3 (Phase 5)**: Depends on US1 (verifier, trust resolver, dispatcher). Independent of US2.
- **US4 (Phase 6)**: Depends on US1. It uses the bundle validation from T065 if `ImageTrustBundle.trustedRoot` params are exercised. Otherwise it is independent of US2/US3.
- **US5 (Phase 7)**: Depends on US3 (TUF refresher, keyless verifier).
- **US6 (Phase 8)**: Depends on US1 only.
- **Polish (Phase 9)**: T087–T089 depend on US1, US3 and US4 (they report on CEL, trust refs and params). The others depend on all stories they exercise.

### User Story Dependencies

```text
Setup → Foundational → US1 ─┬─▶ US2
                            ├─▶ US3 ──▶ US5
                            ├─▶ US4
                            └─▶ US6
                       (all) ──▶ Polish
```

### Within Each User Story

- Integration test tasks first. They fail until the story's implementation lands.
- Validation, then pure packages (registry/cache/verifier/trust), then dispatcher, then decision, then admission wiring.
- Tasks that edit the same file are sequential even across stories: `pkg/apis/policy/validation/imageverification.go`
  (T010, T037, T038, T064, T065, T073), `dispatcher.go` (T048, T049, T051, T060, T075), `decision.go` (T052, T059, T084),
  `trust/resolve.go` (T045, T066, T076).

### Parallel Opportunities

- Setup: T003 alongside T001/T002.
- Foundational: T009, T011, T012–T015, T018, T024–T029, T031.
- US1: T032–T036 (tests), T039/T040, T041, T042, T046/T047, T050 and T055 are independent files.
- After US1: US2, US3, US4 and US6 can proceed in parallel by different developers. The shared files above need coordination.
- Polish: T087, T090–T093.

---

## Parallel Example: User Story 1

```bash
# Integration tests (different files):
Task: "T032 TestKeyBasedEnforce in test/integration/apiserver/imageverification/keybased_test.go"
Task: "T033 TestEphemeralContainerAndImageUpdate in .../update_test.go"
Task: "T034 TestNoInScopeImagesNoNetwork + TestFeatureGateOff in .../scope_test.go"
Task: "T035 TestFailurePolicy in .../failure_test.go"
Task: "T036 TestLimits + TestKeyRotationInvalidatesCache in .../limits_test.go"

# Independent plugin packages:
Task: "T039 OCI client in plugin/pkg/admission/imageverification/registry/client.go"
Task: "T041 Host-scoped credentials in .../credentials/credentials.go"
Task: "T042 CEL compile in .../compile.go"
Task: "T046 Cache in .../cache/cache.go"
Task: "T050 Control-plane namespace rule in .../exemption.go"
```

## Parallel Example: User Story 4

```bash
Task: "T071 authz tests in pkg/registry/policy/imageverificationpolicybinding/authz_test.go"
Task: "T072 TestTenantParams in test/integration/apiserver/imageverification/tenant_test.go"
Task: "T077 bootstrap RBAC in plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup (gate, sigstore-go vendored, package skeleton).
2. Phase 2: Foundational (API served behind the gate, plugin registered and inert, imageref + netguard + metrics, test harness).
3. Phase 3: US1. Stop and validate with T056. This already fails closed and is safe to demo.

### Incremental Delivery

1. US1 → key-based enforcement (MVP).
2. US2 → Warn/Audit rollout path. Together with US1 this is what design partners need to adopt.
3. US3 → keyless (public-good default and explicit bundles).
4. US4 → tenant self-service keys with SC-002 negative tests.
5. US5 → private Sigstore / air-gapped.
6. US6 → break-glass exemptions.
7. Polish → status controller, printers, e2e, `make verify`.

Each increment is a separate reviewable PR series (AGENTS.md: focused changes). A sensible split is:
API + storage (Phase 2 API tasks); plugin core + US1; US2; US3; US4 (registry authz + RBAC); US5; US6;
status controller; e2e.

### Parallel Team Strategy

After US1: developer A takes US2 then US6, developer B takes US3 then US5, and developer C takes US4.
Coordinate edits to `validation/imageverification.go`, `dispatcher.go`, `decision.go` and `trust/resolve.go`.

---

## Notes

- **Decision (recorded here, no reviewer available)**: Test tasks are included because SC-001/SC-002
  require conformance and dedicated negative tests and quickstart.md names the required integration cases.
- **Decision**: `imageref` stays at `plugin/pkg/admission/imageverification/imageref` as plan.md specifies,
  and `pkg/apis/policy/validation` imports it so that write-time and admission-time pattern semantics
  cannot drift. T024 restricts the package to stdlib + `distribution/reference` + `go-digest` to keep the
  dependency direction harmless. If `make verify` (import-boss) or reviewers reject a `pkg/apis` →
  `plugin/` import, move the package unchanged to `pkg/util/imageref`.
- **Decision**: All four kinds are defined in Foundational (T004) because codegen runs once over the
  group version. Story-specific validation, authz and runtime behavior stay in their stories.
- **Decision**: The status controller (FR-028 status half) is in Polish, because its conditions span
  US1 (CEL), US3/US5 (trust roots) and US4 (params). The admission-time half of FR-028 (misconfiguration
  as an infra error under `failurePolicy`) is in US1 (T051/T052).
- **Decision**: The PublicGood TUF refresher is in US3 (it is the FR-019 default for keyless). US5 adds
  per-bundle mirrors and operator allowlisting.
- **Spec wording**: US3 uses `https://github.com/acme/*`. Per research R15, tests use `https://github.com/acme/**`.
  `/speckit-analyze` should flag the spec text.
- [P] tasks touch different files and depend on no incomplete task.
- Commit after each task or logical group. Squash review fixes into the commits they fix (AGENTS.md).

### Implementation decisions (recorded during /speckit-implement, no reviewer available)

- **Decision**: The existing internal API group is named `policy` (not `policy.k8s.io`), so the new kinds are served
  as `policy/v1alpha1`. Runtime config is `--runtime-config=policy/v1alpha1=true`, and the accepted `paramKind`
  values are `policy/v1alpha1 ImageTrustBundle` and `v1 ConfigMap`. The `parameterize` check targets
  `policy/imageverificationpolicies/<name>`.
- **Decision**: `github.com/sigstore/sigstore-go` is pinned at v1.3.0. v1.4.1 pulled newer `fsnotify` and
  `grpc-gateway` versions than the repository's `pinnedModules` allow (via `rekor-tiles`). Newly vendored modules
  that `hack/unwanted-dependencies.json` lists (govalidator, go-openapi analysis/spec/strfmt/validate, pkg/errors)
  were recorded in its `status` section as reported by the dependency verifier.
- **Decision**: CEL compilation (T042) lives in `plugin/pkg/admission/imageverification/conditions` and PEM key
  parsing in `.../keyutil`, instead of a root `compile.go`, so `pkg/apis/policy/validation` and the status
  controller can import them without pulling in Sigstore, the registry client or the plugin itself.
- **Decision**: Legacy cosign `.sig` (simple signing) and `.att` (DSSE) artifacts are verified with keys only.
  Keyless verification requires a Sigstore v0.3 bundle (certificate plus transparency-log entry), which the
  tag-based format cannot carry in a verifiable way.
- **Decision**: A policy whose trust comes only from `paramKind` has no trust material when applied through
  `mandatoryNamespaceSelector`. That case is reported as `policy misconfigured:` and handled under `failurePolicy`.
- **Decision**: A missing param under `parameterNotFoundAction: Deny` denies regardless of `failurePolicy`
  (matching ValidatingAdmissionPolicy), with a `policy misconfigured: param … not found …` reason.
- **Decision**: With a `paramRef.selector`, every matching object contributes keys, and CEL sees the first
  object by name as `params`.
- **Decision**: Registry token realms and blob redirects are subject to the same registry host policy as the
  registry itself (FR-020). A registry that redirects blobs to a CDN host must therefore have that host matched
  by some policy's `matchImages` host as well. This limitation is noted for the Beta review.
- **Decision**: The unit-level end-to-end suite in `plugin/pkg/admission/imageverification/admission_test.go`
  covers the US1–US4 and US6 scenarios against an in-process registry (`registry/registrytest`), alongside the
  integration tests.
- **Decision**: The keyless test fixtures use `sigstore-go/pkg/testing/ca` (wrapped by
  `plugin/pkg/admission/imageverification/verifier/sigtest`). Through rekor's test graph it pulls in
  `github.com/google/trillian`, whose go.mod requires published `k8s.io/{api,apimachinery,client-go} v0.35.3`.
  `hack/update-vendor.sh` (`go work sync`) therefore records those versions in the root go.mod. They still
  resolve to `./staging` through the replace directives. `hack/unwanted-dependencies.json` `status` was
  regenerated to match. Replacing the fixture with a hand-rolled CA/log would remove this; it is left for review.
- **Decision**: The `ImageVerification` plugin is in the kube-apiserver default-on set (inert while the gate is
  off) and is listed as intentionally off for the generic sample control plane, which serves no Pods.
- **Decision**: The status controller runs in kube-apiserver (post-start hook
  `start-image-verification-policy-status-controller`) and reads the plugin configuration from
  `--admission-control-config-file`, so it reports `TrustResolved` against the same allowlist and default
  trust root as admission.
- **Note**: The integration suite adapts four sub-cases. Malformed CEL is rejected at API validation, so the
  plugin's `policy misconfigured:` path for CEL is covered by unit tests. The `:443` spelling is not testable
  against an ephemeral port. "Namespace admin" is built from the aggregate-to-* roles, because no aggregation
  controller runs. The allowlisted-TUF-mirror success path is covered by unit tests with a stubbed fetcher.
