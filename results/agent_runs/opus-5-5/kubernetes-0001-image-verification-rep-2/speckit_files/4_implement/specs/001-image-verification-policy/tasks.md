---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included. The spec's success criteria are defined in terms of a conformance suite (SC-001/002), a tenant-isolation suite (SC-005), cache-invalidation and fail-open correlation tests (SC-006/007) and a no-match benchmark (SC-004). `AGENTS.md` also requires relevant tests with every change. Within each story the test tasks come first and are expected to fail until the implementation tasks are done.

**Organization**: Tasks are grouped by user story so each story can be implemented and tested on its own.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1–US5)
- Every task names its exact file path(s)

## Conventions used in this file

- **Field citations**: `data-model.md` `Entity.field` points to the canonical definition (type, required/optional, default, limits, validation) in [data-model.md](./data-model.md). Constraints are not restated here; a task states a constraint only when it narrows the canonical rule for that task. `ImageTrustBundle.spec.*` refers to the §4 schema, which `ClusterImageTrustBundle` shares. `ImageVerificationConfiguration.*` refers to §10, whose field rules are in [contracts/admission-configuration.md](./contracts/admission-configuration.md).
- **Generated code**: never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, clients, listers, informers, applyconfigurations or OpenAPI. Run `make update` (or the narrower `hack/update-codegen.sh`).
- **Dependencies**: only via `hack/pin-dependency.sh` + `hack/update-vendor.sh`. Never run `go mod tidy`.
- **Boilerplate**: every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- **Shared parsers**: the I/O-free parsers live in `pkg/util/imageverification/{reference,identity,rules,keys}` and the plugin imports them directly. The plan's `internal/reference` and `internal/identity` are not created as separate wrapper packages; `internal/rules` exists only for runtime evaluation (decision recorded here since nobody was available to confirm).
- **Test files**: the plugin and integration tests are split into one file per concern or story so stories can be worked on in parallel without editing the same file. The integration tests share one package (`test/integration/apiserver/cel`) and one harness file.
- **Path roots**: `PLUGIN` = `plugin/pkg/admission/imageverification`, `API` = `staging/src/k8s.io/api/admissionregistration/v1alpha1`, `INTAPI` = `pkg/apis/admissionregistration`, `REG` = `pkg/registry/admissionregistration`, `ITEST` = `test/integration/apiserver/cel`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate, dependency promotion and empty packages

- [X] T001 Add the `ImageVerificationPolicy` feature gate (Alpha, default `false`, introduced version per research R18, set to the actual next release) to `pkg/features/kube_features.go`
- [X] T002 Regenerate `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` with `hack/update-featuregates.sh` and confirm `hack/verify-featuregates.sh` passes (depends on T001)
- [X] T003 [P] Promote `github.com/opencontainers/go-digest`, `github.com/opencontainers/image-spec`, `golang.org/x/mod` and `golang.org/x/sync` from indirect to direct requirements of `k8s.io/kubernetes` using `hack/pin-dependency.sh` + `hack/update-vendor.sh` (updates `go.mod`, `go.sum`, `vendor/modules.txt`). Add no new modules (research R5); confirm with `hack/verify-vendor.sh`
- [X] T004 [P] Create the package skeletons, each with a `doc.go` (boilerplate header plus a package comment): `plugin/pkg/admission/imageverification/`, `PLUGIN/internal/{egress,registry,credentials,trust,sigstore,verifycache,rules,testing}/`, `pkg/util/imageverification/{reference,identity,rules,keys}/`. Add `plugin/pkg/admission/imageverification/OWNERS`, copied from `plugin/pkg/admission/imagepolicy/OWNERS` and adjusted for sig-auth

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The API for all five kinds, write-time validation, storage, RBAC, plugin configuration, an inert plugin and the test harnesses. Covers FR-001, FR-002, FR-007, FR-008, FR-035, FR-036.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and defaulting

- [X] T005 Add the five kinds, their `*List` types and all value types to `API/types.go`, following the Go shape in contracts/api-types.md. Use `+genclient` (`+genclient:nonNamespaced` for cluster-scoped kinds), `+k8s:prerelease-lifecycle-gen:introduced=<release>`, protobuf tags, `+optional`/`+required`, `+listType`/`+listMapKey` and `+enum` markers so the schema encodes the canonical field types of data-model.md `ImageVerificationPolicy.spec.imagePatterns`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.rules`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy` (reuse the existing `FailurePolicyType`), `ImageVerificationPolicy.spec.matchConstraints.namespaceSelector`, `ImageVerificationPolicy.spec.matchConstraints.objectSelector`, `ImageVerificationPolicy.spec.excludedNamespaces`, `ImageVerificationPolicy.spec.tenantTrust`, `ImageVerificationPolicy.spec.honorNamespaceSkipAnnotation`, `ImageVerificationPolicy.status.observedGeneration`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources.namespaceSelector`, `ImageVerificationPolicyBinding.spec.matchResources.objectSelector`, `ImageVerificationPolicyBinding.spec.trustBundleRef`, `ImageVerificationPolicyBinding.spec.trustBundleRef.notFoundAction`, `LocalImageVerificationPolicyBinding.spec.policyName`, `LocalImageVerificationPolicyBinding.spec.matchResources.objectSelector` (the type must have no `namespaceSelector` field), `LocalImageVerificationPolicyBinding.spec.trustBundleRef.name` (no `kind`/`namespace` fields), `LocalImageVerificationPolicyBinding.spec.trustBundleRef.notFoundAction`, `ImageTrustBundle.spec.keys`, `ImageTrustBundle.spec.identities`, `ImageTrustBundle.spec.trustedRoot.inline`, `ImageTrustBundle.spec.trustedRoot.url`, `ImageTrust.keys`, `ImageTrust.keyless.identities`, `ImageTrust.keyless.trustedRootRef`, `ImageTrust.fromBundle`. Doc comments on each field describe its semantics
- [X] T006 Register the five kinds and their lists in `addKnownTypes` in `API/register.go` (depends on T005)
- [X] T007 Mirror the same types (internal, no versioned tags) in `INTAPI/types.go` and register them in `INTAPI/register.go` (depends on T005)
- [X] T008 Add defaulting functions to `INTAPI/v1alpha1/defaults.go` and cases to `INTAPI/v1alpha1/defaults_test.go` for data-model.md `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.tenantTrust`, `ImageVerificationPolicy.spec.honorNamespaceSkipAnnotation`, `ImageTrust.fromBundle`, `ImageVerificationPolicyBinding.spec.trustBundleRef.notFoundAction`, `LocalImageVerificationPolicyBinding.spec.trustBundleRef.notFoundAction` (depends on T007)
- [X] T009 Run `make update` to generate deep-copy, conversion, defaulters, protobuf, applyconfigurations, clientsets, listers, informers, OpenAPI and discovery fixtures for the new types. Commit only generated output (depends on T005–T008)

### Shared I/O-free parsers (used by validation and the plugin)

- [X] T010 [P] Write table tests in `pkg/util/imageverification/reference/reference_test.go`. Normalisation cases: every spelling from the spec's "Reference spelling evasion" edge case (`nginx`, `docker.io/library/nginx`, `index.docker.io/library/nginx:latest`, `registry-1.docker.io/...`, upper-case hosts, explicit `:443`, `repo:tag@sha256:…` with the tag dropped). Pattern cases: `*` stays within one segment, `**` spans segments, a leading `*.` host label, anchoring, and the rejected forms (bare `*`/`**`, tag or digest in the pattern, wildcard spanning `/` or `:` in the host)
- [X] T011 [P] Implement `Normalize` (returning `Canonical{Registry, Repository, Tag, Digest}` plus `String()` and `Pinned()`) in `pkg/util/imageverification/reference/reference.go`, and `ParsePattern`/`Pattern.Match` in `pkg/util/imageverification/reference/pattern.go`, per research R7. Pattern parsing enforces data-model.md `ImageVerificationPolicy.spec.imagePatterns` and normalises the pattern itself, so `nginx` means `docker.io/library/nginx`. Both are built on `github.com/distribution/reference`
- [X] T012 [P] Write table tests in `pkg/util/imageverification/identity/identity_test.go` for FR-017/R7. Must not match: `https://github.com/acme/*` vs `https://github.com/acme-evil/x`; `https://github.com/acme/**` vs `https://github.com/acme-evil/…` and `https://github.com/acme.evil.example/…`; `*@acme.com` vs `a@b.example@acme.com`. Must match: `https://github.com/acme/**` vs `https://github.com/acme/app/.github/workflows/build.yml@refs/heads/main`. Issuer matching is exact, so trailing-slash and case variants fail. Rejected subjects: `*`, `**`, `*@*`, and `**` that is not the last token
- [X] T013 [P] Implement `ParseSubject`, `Subject.Match` and `IssuerMatches` in `pkg/util/imageverification/identity/identity.go` per research R7. These enforce the subject/issuer grammar of data-model.md `ImageTrust.keyless.identities` and `ImageTrustBundle.spec.identities`
- [X] T014 [P] Implement `ParsePublicKeyPEM` and a stable `KeyID` (SHA-256 of the SubjectPublicKeyInfo) in `pkg/util/imageverification/keys/keys.go`, with tests in `pkg/util/imageverification/keys/keys_test.go`. Tests generate their keys at runtime; commit no private keys. Enforces the key rules of data-model.md `ImageTrust.keys` and `ImageTrustBundle.spec.keys`. Error text never echoes PEM content (it uses the `<redacted>` form from contracts/api-types.md)
- [X] T015 [P] Implement the CEL environment in `pkg/util/imageverification/rules/env.go`, with tests in `pkg/util/imageverification/rules/env_test.go`. Declare the variables `image`, `signatures`, `attestations`, `object`, `oldObject` and `namespaceObject` exactly as typed in contracts/cel-environment.md. Expose `Compile(expression, messageExpression, mode)`, with `NewExpressions` mode for writes and `StoredExpressions` mode for informer loads, built on `k8s.io/apiserver/pkg/cel/environment` with VAP's cost limits. Used to type-check data-model.md `ImageVerificationPolicy.spec.rules`

### Write-time validation (FR-008)

- [X] T016 Write validation tests in `INTAPI/validation/validation_test.go` covering every row of the "Validation error contract" table in contracts/api-types.md, valid examples from its example manifests, and update immutability/ratcheting cases (depends on T009)
- [X] T017 Implement `ValidateImageVerificationPolicy` and `ValidateImageVerificationPolicyUpdate` in `INTAPI/validation/validation.go`, using the T011/T013/T014/T015 parsers. Cover data-model.md `ImageVerificationPolicy.spec.imagePatterns`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.rules`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.matchConstraints.namespaceSelector`, `ImageVerificationPolicy.spec.matchConstraints.objectSelector`, `ImageVerificationPolicy.spec.excludedNamespaces`, `ImageVerificationPolicy.spec.tenantTrust`, `ImageTrust.keys`, `ImageTrust.keyless.identities`, `ImageTrust.keyless.trustedRootRef` and `ImageTrust.fromBundle`. Error paths and wording follow contracts/api-types.md (depends on T010–T016)
- [X] T018 Implement `ValidateImageVerificationPolicyBinding{,Update}` and `ValidateLocalImageVerificationPolicyBinding{,Update}` in `INTAPI/validation/validation.go`. Cover data-model.md `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources.namespaceSelector`, `ImageVerificationPolicyBinding.spec.matchResources.objectSelector`, `ImageVerificationPolicyBinding.spec.trustBundleRef`, `ImageVerificationPolicyBinding.spec.trustBundleRef.notFoundAction`, `LocalImageVerificationPolicyBinding.spec.policyName`, `LocalImageVerificationPolicyBinding.spec.matchResources.objectSelector`, `LocalImageVerificationPolicyBinding.spec.trustBundleRef.name` and `LocalImageVerificationPolicyBinding.spec.trustBundleRef.notFoundAction`. A dangling `policyName` is allowed at write time (depends on T017; same file)
- [X] T019 Implement `ValidateClusterImageTrustBundle{,Update}` and `ValidateImageTrustBundle{,Update}` in `INTAPI/validation/validation.go`. Cover data-model.md `ImageTrustBundle.spec.keys`, `ImageTrustBundle.spec.identities`, `ImageTrustBundle.spec.trustedRoot.inline` and `ImageTrustBundle.spec.trustedRoot.url`. Inline-root parsing needs only a minimal JSON structure check here (at least one CA and one tlog key); full TrustedRoot parsing is T082 (depends on T018; same file)
- [X] T020 [P] Extend `INTAPI/fuzzer/fuzzer.go` so round-trip fuzzing of the new types produces valid enum values and mutually exclusive `keys`/`keyless` and `inline`/`url`, then confirm the `pkg/api/testing` round-trip and serialization tests pass (depends on T009)

### Storage and serving

- [X] T021 [P] Add `REG/imageverificationpolicy/{doc.go,strategy.go,strategy_test.go}` and `REG/imageverificationpolicy/storage/{storage.go,storage_test.go}`. The kind is cluster-scoped and validates via T017. `PrepareForCreate` sets `metadata.generation=1` and `PrepareForUpdate` bumps it only on spec change (research R11 cache key). Status is ignored on spec updates, per data-model.md `ImageVerificationPolicy.status.observedGeneration` (reserved; no status subresource in Alpha)
- [X] T022 [P] Add `REG/imageverificationpolicybinding/{doc.go,strategy.go,strategy_test.go}` and `.../storage/{storage.go,storage_test.go}`: cluster-scoped, validates via T018, generation bump on spec change
- [X] T023 [P] Add `REG/localimageverificationpolicybinding/{doc.go,strategy.go,strategy_test.go}` and `.../storage/{storage.go,storage_test.go}`: namespaced, validates via T018, generation bump on spec change. The best-effort `tenantTrust` write check is added in US3 (T076)
- [X] T024 [P] Add `REG/clusterimagetrustbundle/{doc.go,strategy.go,strategy_test.go}` and `.../storage/{storage.go,storage_test.go}`: cluster-scoped, validates via T019, manages data-model.md `ImageTrustBundle.metadata.generation`
- [X] T025 [P] Add `REG/imagetrustbundle/{doc.go,strategy.go,strategy_test.go}` and `.../storage/{storage.go,storage_test.go}`: namespaced, validates via T019, manages data-model.md `ImageTrustBundle.metadata.generation`
- [X] T026 Register storage for the five resources under `v1alpha1` in `REG/rest/storage_apiserver.go`, only when the `ImageVerificationPolicy` feature gate is enabled (FR-035). Serving additionally requires `--runtime-config=admissionregistration.k8s.io/v1alpha1=true` (depends on T021–T025)
- [X] T027 [P] Add expected etcd storage entries for the five resources in `test/integration/etcd/data.go`, following the `v1alpha1` `mutatingadmissionpolicies` entries (depends on T026)
- [X] T028 [P] Add `kubectl get` column handlers to `pkg/printers/internalversion/printers.go`, with tests in `pkg/printers/internalversion/printers_test.go`. Columns: policy shows `ACTIONS`, `FAILURE-POLICY`, `AGE`; bindings show `POLICY`, `TRUST-BUNDLE`, `AGE`; bundles show `KEYS`, `IDENTITIES`, `AGE`
- [X] T029 [P] Grant `LocalImageVerificationPolicyBinding` and `ImageTrustBundle` read/write to the aggregated `admin` and `edit` roles and read-only to `view` in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`. Grant nothing new for cluster-scoped kinds. Regenerate `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/cluster-roles.yaml` with the bootstrap-policy test's update flag

### Plugin configuration (FR-036)

- [X] T030 [P] Add the `ImageVerificationConfiguration` API group `imageverification.admission.k8s.io` in `PLUGIN/apis/imageverification/{doc.go,types.go,register.go}`, `PLUGIN/apis/imageverification/v1alpha1/{doc.go,types.go,register.go,defaults.go,defaults_test.go}` and `PLUGIN/apis/imageverification/install/install.go`, following `plugin/pkg/admission/eventratelimit/apis/eventratelimit`. Defaults and types follow contracts/admission-configuration.md for data-model.md `ImageVerificationConfiguration.verificationTimeout`, `ImageVerificationConfiguration.cacheTTL`, `ImageVerificationConfiguration.cacheSize`, `ImageVerificationConfiguration.defaultTrustRoot`, `ImageVerificationConfiguration.egress`, `ImageVerificationConfiguration.registryCredentials`, `ImageVerificationConfiguration.limits` and `ImageVerificationConfiguration.concurrency`. Run `make update` for generated files
- [X] T031 Implement `ValidateConfiguration` in `PLUGIN/apis/imageverification/validation/validation.go`, with a table test in `PLUGIN/apis/imageverification/validation/validation_test.go`. Cover every row of the "Validation rules" table in contracts/admission-configuration.md for the T030 fields. Messages match the contract (depends on T030)

### Inert plugin skeleton

- [X] T032 Implement `PLUGIN/admission.go`:
  - `PluginName = "ImageVerificationPolicy"` and `Register(plugins)`, which decodes config via the T030 install scheme and validates it with T031, failing startup on errors.
  - `Handles(Create, Update)`, `InspectFeatureGates`, `SetExternalKubeInformerFactory` (typed informers for the five kinds plus Namespaces), `SetExternalKubeClientSet` and `ValidateInitialization`.
  - `Validate()` returns `nil` when the gate is off, when the resource is not `pods` or `pods/ephemeralcontainers`, and for mirror Pods (annotation `kubernetes.io/config.mirror`).

  Depends on T009, T031
- [X] T033 Register the plugin in `pkg/kubeapiserver/options/plugins.go` immediately after `ValidatingAdmissionPolicy` and before `ValidatingAdmissionWebhook`, include it in the default-on set (inert while the gate is off), and update `pkg/kubeapiserver/options/plugins_test.go` (depends on T032)

### Test harnesses (shared by all stories)

- [X] T034 [P] Implement a fake OCI registry on `httptest.NewTLSServer` in `PLUGIN/internal/testing/registry.go`. It serves manifest `HEAD`/`GET` with `Docker-Content-Digest`, blobs, the OCI 1.1 referrers API (switchable off), the referrers tag schema fallback, the cosign `.sig`/`.att` tag convention, and Bearer token auth with a configurable realm. Knobs inject latency, connection refusal, oversized bodies, N signatures, redirect chains (including to `169.254.169.254` and loopback) and HTTP error codes. A request log supports zero-outbound assertions
- [X] T035 [P] Implement a fixture signer in `PLUGIN/internal/testing/signer.go`. It generates ephemeral ECDSA P-256 keys and produces cosign simple-signing signatures (`critical.image.docker-manifest-digest`) and DSSE in-toto v0.1/v1 attestations with a configurable predicate type, predicate body and subject digest. It pushes them to the T034 registry via referrers or the tag convention
- [X] T036 Implement the integration harness in `ITEST/imageverificationpolicy_util_test.go`. It starts the in-process apiserver with `ImageVerificationPolicy=true`, `admissionregistration.k8s.io/v1alpha1=true` and an admission config file that sets `egress.allowedInternalCIDRs: ["127.0.0.0/8"]` and `registryCABundleFile` (the fake registry's CA), plus a file audit backend. Helpers create policies, bindings and bundles, create and update Pods, add ephemeral containers, read the `image-verification.k8s.io/decision` audit annotation, scrape `/metrics`, and impersonate a namespace-only user (depends on T033–T035)

**Checkpoint**: The five kinds are served behind the gate, validated and stored. The plugin loads its config and admits everything. User stories can now start.

---

## Phase 3: User Story 1 - Enforce signed images cluster-wide (Priority: P1) 🎯 MVP

**Goal**: A key-based `Enforce` policy with a cluster-scoped binding denies Pods whose in-scope images are unsigned, unattested or tag-only, and admits signed, attested, digest-pinned Pods. Covers FR-003–FR-006, FR-009–FR-015, FR-020–FR-022, FR-024–FR-029, FR-031, FR-032 (allow/deny/exempt records).

**Independent Test**: With one key-based policy and one cluster-scoped binding, Pods referencing (a) a signed and attested image by digest, (b) an unsigned image, (c) a signed but unattested image and (d) a signed image by tag only give: only (a) admitted. Out-of-scope Pods are admitted with zero registry requests (spec US1, quickstart §2.3).

### Tests for User Story 1 ⚠️

> Write these first; they must fail before implementation.

- [X] T037 [P] [US1] Write matching tests in `PLUGIN/matching_test.go`:
  - image extraction from containers, init containers and ephemeral containers;
  - the UPDATE diff (`images(new) \ images(old)` by canonical reference; no diff means no verification);
  - the `pods/ephemeralcontainers` subresource and the mirror Pod skip;
  - every T010 spelling variant matching the same pattern;
  - policy `matchConstraints` and cluster binding selectors;
  - `excludedNamespaces` and the honoured or ignored skip annotation (`exempt`);
  - a dangling `policyName` (pair skipped).
- [X] T038 [P] [US1] Write egress guard tests in `PLUGIN/internal/egress/transport_test.go`, using a fake resolver. Cover blocked loopback, link-local (`169.254.169.254`, `fd00:ec2::254`), RFC 1918, ULA, CGNAT and service CIDR; allow-listed CIDRs; a DNS answer that changes between lookups; a redirect hop to a blocked address; more than `maxRedirects` hops; plain-HTTP refusal; `Authorization` stripped on cross-host redirect; and body limit overflow mapped to `LimitExceeded:<name>`
- [X] T039 [P] [US1] Write registry client tests in `PLUGIN/internal/registry/client_test.go` against the T034 registry. Cover referrers API discovery, referrers-tag fallback, cosign tag-convention fallback, blob content-digest mismatch rejection, count limits (`maxReferrers`/`maxSignaturesPerImage`/`maxAttestationsPerImage`), and a token realm on a foreign host receiving no credentials
- [X] T040 [P] [US1] Write credential selection tests in `PLUGIN/internal/credentials/credentials_test.go`. Cover Pod `imagePullSecrets` and ServiceAccount pull secrets matched by host only; API-server `registryCredentials` used only for listed hosts (the `*.` label wildcard works, other hosts never get them); anonymous fallback; and no candidate ever used for a different host
- [X] T041 [P] [US1] Write key-based verifier tests in `PLUGIN/internal/sigstore/keybased_test.go`, using T035 fixtures. Cover: a valid simple-signing signature; a wrong key; a payload digest different from the image digest; an attestation with a matching subject digest that is exposed; an attestation for a different digest that is ignored (spec edge case); an unsigned or untrusted attestation that is ignored and never exposed; and a missing required predicate type that yields `MissingAttestation`
- [X] T042 [P] [US1] Write cache tests in `PLUGIN/internal/verifycache/cache_test.go`. Include a completeness test that mutates each field of the cache key one at a time and asserts a miss. Also cover TTL expiry, a capacity bound, singleflight de-duplicating concurrent misses, and an `Unavailable` entry never returned as `Verified`
- [X] T043 [P] [US1] Write rule evaluation tests in `PLUGIN/internal/rules/eval_test.go` against the contracts/cel-environment.md examples. Cover: the `attestations` map containing only verified, digest-bound predicates; a runtime error, budget exhaustion or non-bool result giving `RuleEvaluationError` (a definitive fail); and message precedence (`message` > `messageExpression` > default)
- [X] T044 [P] [US1] Write the plugin decision-matrix tests for spec US1 scenarios 1–6 in `PLUGIN/admission_test.go`, using T034/T035. Also assert that the submitted object is never mutated (FR-010) and that denial text and audit annotations match contracts/audit-and-metrics.md
- [X] T045 [P] [US1] Write the integration test `TestImageVerificationEnforce` in `ITEST/imageverificationpolicy_test.go`. It uses the T036 harness to cover cases (a)–(d), every spelling variant, the Pod-update and ephemeral-container paths, out-of-scope Pods with zero registry requests, and audit annotations with `"outcome":"allow"`/`"deny"` (SC-001, SC-002)

### Implementation for User Story 1

- [X] T046 [P] [US1] Implement the guarded transport in `PLUGIN/internal/egress/{transport.go,cidr.go,limits.go}` per research R9. A `net.Dialer.Control` hook checks every resolved IP. Connections are TLS 1.2+ with system roots plus `registryCABundleFile`. `CheckRedirect` is HTTPS-only and capped. Every body goes through a limit reader, and `HTTPS_PROXY` is honoured only on opt-in. Driven by data-model.md `ImageVerificationConfiguration.egress` and `ImageVerificationConfiguration.limits`
- [X] T047 [P] [US1] Implement host-scoped credential selection in `PLUGIN/internal/credentials/credentials.go` per research R10. Pull secrets and ServiceAccounts are read from the Pod's namespace through the loopback client, with a short TTL cache and no Secret informer. Keyring matching uses `pkg/credentialprovider`. API-server credentials come from data-model.md `ImageVerificationConfiguration.registryCredentials`, and `dockerConfigFile` is reloaded when it changes on disk
- [X] T048 [US1] Implement the OCI client in `PLUGIN/internal/registry/{client.go,auth.go,referrers.go,tagconvention.go}` per research R8: manifest fetch by digest, referrers API with tag-schema and cosign-tag fallbacks, blob fetch with digest verification, and Bearer token auth that sends credentials only to a realm on the same host or in the same credential entry's `hosts`. Count limits come from data-model.md `ImageVerificationConfiguration.limits`. A digest-pinned reference is never re-resolved (FR-009) (depends on T046, T047)
- [X] T049 [P] [US1] Implement the key-based verifier in `PLUGIN/internal/sigstore/{verifier.go,simplesigning.go,dsse.go}` per research R5. Define a `Verifier` interface (swappable for sigstore-go later) that returns `Verified|NotVerified` plus signer summaries and digest-bound predicates, enforcing FR-012(a)/(b). Required predicate types come from data-model.md `ImageVerificationPolicy.spec.attestations`. Keys come from data-model.md `ImageTrust.keys` and are parsed with T014
- [X] T050 [P] [US1] Implement the cache in `PLUGIN/internal/verifycache/cache.go` per research R11. It wraps `LRUExpireCache` with singleflight. Entries use data-model.md `VerificationResult.key` (every field explicit, with zero values for absent bundles), `VerificationResult.outcome`, `VerificationResult.reason`, `VerificationResult.signers`, `VerificationResult.attestations` and `VerificationResult.expiresAt`. Size and TTL come from data-model.md `ImageVerificationConfiguration.cacheSize` and `ImageVerificationConfiguration.cacheTTL`. Unavailable entries are stored but never treated as allows; negative-cache semantics and metrics are completed in US5
- [X] T051 [P] [US1] Implement rule evaluation in `PLUGIN/internal/rules/eval.go`. It compiles data-model.md `ImageVerificationPolicy.spec.rules` via T015 in `StoredExpressions` mode, caches compiled programs per policy UID and generation, binds `image`/`signatures`/`attestations`/`object`/`oldObject`/`namespaceObject`, and applies the error semantics in contracts/cel-environment.md
- [X] T052 [US1] Implement matching in `PLUGIN/matching.go`. It extracts and normalises images with the UPDATE diff (FR-004) and selects `ImageVerificationPolicyBinding`s via the policy's patterns and `k8s.io/apiserver/pkg/admission/plugin/policy/matching` for data-model.md `ImageVerificationPolicy.spec.matchConstraints.namespaceSelector`, `ImageVerificationPolicy.spec.matchConstraints.objectSelector`, `ImageVerificationPolicyBinding.spec.matchResources.namespaceSelector` and `ImageVerificationPolicyBinding.spec.matchResources.objectSelector`. It applies data-model.md `ImageVerificationPolicy.spec.excludedNamespaces` and `ImageVerificationPolicy.spec.honorNamespaceSkipAnnotation` (FR-024, recording `exempt`) and skips bindings whose data-model.md `ImageVerificationPolicyBinding.spec.policyName` is dangling (logged at V(2)). It returns no pairs, and does no allocation for network work, when nothing is in scope (FR-003) (depends on T011)
- [X] T053 [US1] Implement effective trust for inline signers in `PLUGIN/effectivetrust.go`. Inline data-model.md `ImageTrust.keys` make up the effective trust (data-model.md §6 EffectiveTrust, key mode). For data-model.md `ImageTrust.fromBundle`: `None` ignores bundles; until US3 lands, `Additional` also ignores bundles, which is fail-safe because it can only narrow the signer set; `Required` yields `BindingMisconfigured` (Fail). Until US4 lands, a `keyless` policy yields a definitive `NotVerified` (not `Unavailable`, so `failurePolicy: Ignore` cannot admit it) with an actionable "keyless verification not yet supported" reason
- [X] T054 [US1] Implement the dispatcher in `PLUGIN/dispatcher.go`, following the plan's request-flow diagram and data-model.md §7 state transitions:
  - one deadline per request, `min(request deadline, ImageVerificationConfiguration.verificationTimeout)` (data-model.md `ImageVerificationConfiguration.verificationTimeout`);
  - a per-request worker pool sized by data-model.md `ImageVerificationConfiguration.concurrency`;
  - a `NotPinned` denial with no network access when data-model.md `ImageVerificationPolicy.spec.validationActions` contains `Enforce` and the reference is tag-only (FR-011, R15);
  - cache/singleflight → fetch → verify → rules for each pair and image;
  - pair outcome = worst image outcome; overall outcome = most restrictive across pairs (FR-006).

  In this story `Unavailable` always maps to Fail, which is the default of data-model.md `ImageVerificationPolicy.spec.failurePolicy`; `Ignore` is added in US5 (depends on T048–T053)
- [X] T055 [US1] Implement the decision record in `PLUGIN/decision.go`. Build data-model.md `DecisionRecord` elements for each evaluated pair, and the aggregated 403 Enforce denial with the reason codes and texts from contracts/audit-and-metrics.md (`NotPinned`, `NoTrustedSignature`, `MissingAttestation`, `RuleFailed`, `RuleEvaluationError`, `Unavailable`, `BindingMisconfigured`). Write the `image-verification.k8s.io/decision` audit annotation (outcomes `allow`/`deny`/`exempt`) for every request with an in-scope pair. Never echo remote bodies, headers, IPs or credential identifiers (FR-029)
- [X] T056 [US1] Wire `Validate()` in `PLUGIN/admission.go`: match → dispatch → record → admit or 403. The shared transport, registry client, verifier and cache are built once at plugin initialisation (depends on T052–T055)
- [X] T057 [US1] Add `BenchmarkNoInScopeImages` and a feature-off baseline in `PLUGIN/benchmark_test.go` (SC-004). Assert no outbound requests and no transport or worker allocation on the no-match path (depends on T056)

**Checkpoint**: US1 is fully functional. T037–T045 pass, and quickstart §2.3 can be demoed. This is the MVP.

---

## Phase 4: User Story 2 - Staged rollout via Warn/Audit (Priority: P2)

**Goal**: `Warn` and `Audit` admit while reporting would-be denials through client warnings, audit annotations and metrics. Tag-only references are resolved and flagged "not pinned". Switching to `Enforce` takes effect immediately. Covers FR-011 (Warn/Audit half), FR-032–FR-034.

**Independent Test**: Under a Warn-mode policy, an unsigned in-scope Pod is admitted with a `[ImageVerificationPolicy]` warning, a failed audit record and an incremented decision metric. Under Audit there is no warning. After switching to Enforce the same Pod is denied (spec US2, quickstart §2.4).

### Tests for User Story 2 ⚠️

- [X] T058 [P] [US2] Write warning and audit tests in `PLUGIN/decision_test.go`. Cover the warning prefix and text; the not-pinned suffix with the resolved digest; the de-duplication key (owner UID + `pod-template-hash`/`controller-revision-hash`, policy, digest, reason) expiring after `cacheTTL`; owner-less Pods never de-duplicated; the `warn`/`audit-fail` outcomes; and the 8 KiB annotation cap with the `{"truncated":true}` marker
- [X] T059 [P] [US2] Write metrics tests in `PLUGIN/metrics_test.go`, using `component-base/metrics/testutil`. Assert the five metric names, the label sets and values in contracts/audit-and-metrics.md, and that no image, digest, namespace, binding or host label exists (FR-034)
- [X] T060 [P] [US2] Write tag-resolution tests in `PLUGIN/internal/registry/resolve_test.go`: `HEAD` with `Docker-Content-Digest`, fallback to hashing the `GET` body, and a missing tag
- [X] T061 [P] [US2] Write plugin tests for spec US2 scenarios 1–3 in `PLUGIN/admission_rollout_test.go`. Include a check that a policy generation change does not reuse earlier cache entries
- [X] T062 [P] [US2] Write the integration test `TestImageVerificationRollout` in `ITEST/imageverificationpolicy_rollout_test.go`: Warn → Audit → Enforce on the same Pod, with client warnings, audit outcomes and `decisions_total` by `enforcement_action`/`result`

### Implementation for User Story 2

- [X] T063 [P] [US2] Implement `ResolveTag` in `PLUGIN/internal/registry/resolve.go`. It returns the digest currently served for a tag, through the egress guard and within limits; used only when `Enforce` is absent (FR-011)
- [X] T064 [US2] Extend `PLUGIN/dispatcher.go` for data-model.md `ImageVerificationPolicy.spec.validationActions` `Warn`/`Audit`. Tag-only references are resolved via T063 and verified against that digest, with `pinned=false`. Pair outcomes map to `warn` (Warn) or `audit-fail` (Audit-only), and no `Warn`/`Audit` pair ever denies (depends on T063)
- [X] T065 [US2] Extend `PLUGIN/decision.go` with client warnings via `k8s.io/apiserver/pkg/warning.AddWarning`, plus the not-pinned suffix, the de-duplication LRU and annotation truncation, all per contracts/audit-and-metrics.md (FR-033). Every evaluated pair appears in the annotation regardless of action (FR-032)
- [X] T066 [US2] Implement `PLUGIN/metrics.go`: register the five metrics from contracts/audit-and-metrics.md with `StabilityLevel: ALPHA` under `apiserver_image_verification_policy_`. Instrument decisions in `PLUGIN/dispatcher.go`, cache results through a hook in `PLUGIN/internal/verifycache/cache.go`, verification duration, and outbound requests through a hook in `PLUGIN/internal/egress/transport.go` (code bucketed, with `blocked` for refused dials) (depends on T064)

**Checkpoint**: US1 and US2 both work independently. Quickstart §2.4 passes.

---

## Phase 5: User Story 3 - Namespace owners bring their own keys (Priority: P2)

**Goal**: A namespace owner applies a `tenantTrust: Allow` policy in their own namespace with their own `ImageTrustBundle` keys, and can rotate them. Nothing a tenant writes affects other namespaces, weakens operator bindings, or causes outbound calls to non-allow-listed trust-root URLs. Covers FR-002 (namespace-scoped binding), FR-006, FR-019, FR-030, SC-005, SC-006.

**Independent Test**: A namespace-only user creates a bundle and a local binding in namespace A. Pods in A are verified against the tenant key; Pods in B are unaffected; an operator binding covering A is still enforced; a binding against a `tenantTrust: Forbid` policy is rejected or inert (spec US3, quickstart §2.5).

### Tests for User Story 3 ⚠️

- [X] T067 [P] [US3] Write local binding matching tests in `PLUGIN/matching_local_test.go`. A local binding applies only to Pods in its own namespace; its `objectSelector` is honoured; and together with a cluster binding on the same namespace, both pairs are evaluated and both must pass (spec US3 scenarios 3, 4)
- [X] T068 [P] [US3] Write effective-trust tests in `PLUGIN/effectivetrust_test.go`, covering every row of data-model.md §9 "Misconfiguration states" plus:
  - `fromBundle` `Additional` (bundle keys widen only this pair) and `Required`;
  - `notFoundAction` `Deny`/`Allow`;
  - a cluster binding referencing `ClusterImageTrustBundle` or a namespaced `ImageTrustBundle`;
  - a namespaced bundle `trustedRoot.url` that is off the allow-list (`TrustRootURLNotAllowed`, with no outbound request and not overridable by `failurePolicy: Ignore`) or on it;
  - the trust-root pairing rule in data-model.md §6.
- [X] T069 [P] [US3] Write strategy tests for the best-effort write check in `REG/localimageverificationpolicybinding/strategy_test.go`. Rejected: policy `Forbid` with `trustBundleRef` set (contract message). Allowed: policy missing, policy `Allow`, or no `trustBundleRef`
- [X] T070 [P] [US3] Write cache-key population tests in `PLUGIN/cachekey_test.go`. Rotating a bundle key (generation bump), deleting and recreating a bundle (UID change), and the same digest under bindings in different namespaces all produce distinct keys (D2, SC-006)
- [X] T071 [P] [US3] Write the integration test `TestImageVerificationTenantIsolation` in `ITEST/imageverificationpolicy_tenant_test.go`, acting as a namespace-only `admin` user. It covers SC-005 (a)–(d) with 0 successful escapes; RBAC 403 when creating an `ImageVerificationPolicyBinding`; rotation taking effect on the next Pod (SC-006); a bundle `trustedRoot.url: https://169.254.169.254/` denied with no request reaching any endpoint; and spec US3 scenarios 1–7

### Implementation for User Story 3

- [X] T072 [US3] Extend `PLUGIN/matching.go` to select `LocalImageVerificationPolicyBinding`s only for Pods whose namespace equals the binding's namespace, using data-model.md `LocalImageVerificationPolicyBinding.spec.policyName` and `LocalImageVerificationPolicyBinding.spec.matchResources.objectSelector` (D5, R16)
- [X] T073 [US3] Extend `PLUGIN/effectivetrust.go` with bundle resolution. A cluster binding resolves data-model.md `ImageVerificationPolicyBinding.spec.trustBundleRef` (either kind, any namespace). A local binding resolves data-model.md `LocalImageVerificationPolicyBinding.spec.trustBundleRef.name` (an `ImageTrustBundle` in its own namespace only, structurally). The runtime check against data-model.md `ImageVerificationPolicy.spec.tenantTrust` is authoritative: a violation is `BindingMisconfigured`, a Fail in that namespace only. `notFoundAction` follows data-model.md `ImageVerificationPolicyBinding.spec.trustBundleRef.notFoundAction` and `LocalImageVerificationPolicyBinding.spec.trustBundleRef.notFoundAction`, where `Allow` means the pair contributes nothing and never overrides another pair. Data-model.md `ImageTrust.fromBundle` `Additional`/`Required` are applied with data-model.md `ImageTrustBundle.spec.keys` and `ImageTrustBundle.spec.identities`; bundle content of the other mode is ignored and noted in the annotation. A namespaced bundle's data-model.md `ImageTrustBundle.spec.trustedRoot.url` is checked against data-model.md `ImageVerificationConfiguration.egress` `allowedTrustRootURLPrefixes` (byte prefix; an empty list forbids every URL). A failure gives `TrustRootURLNotAllowed`, which is not an infra failure, so `failurePolicy` never applies. Fetching allowed URLs is added in US4 (T110); until then a namespaced URL that is allowed yields `NotVerified` with an actionable reason (depends on T072)
- [X] T074 [US3] Populate the binding kind, UID and generation and the bundle kind, UID and generation of data-model.md `VerificationResult.key` from the resolved pair in `PLUGIN/dispatcher.go`, so the cache key covers every input of the effective trust (depends on T073)
- [X] T075 [US3] Add the reason texts `TrustBundleNotFound`, `TrustRootURLNotAllowed` and both `BindingMisconfigured` variants from contracts/audit-and-metrics.md to `PLUGIN/decision.go`, and render `binding` as `LocalImageVerificationPolicyBinding/<ns>/<name>` in denial text and annotations
- [X] T076 [US3] Add the best-effort write check to `REG/localimageverificationpolicybinding/strategy.go`. It uses a policy getter injected from `REG/rest/storage_apiserver.go` and rejects a set data-model.md `LocalImageVerificationPolicyBinding.spec.trustBundleRef.name` when the referenced policy exists with data-model.md `ImageVerificationPolicy.spec.tenantTrust` `Forbid`, using the exact error from contracts/api-types.md (spec US3 scenario 6)

**Checkpoint**: US1–US3 work independently. Quickstart §2.5 passes and the tenant suite reports 0 escapes.

---

## Phase 6: User Story 4 - Keyless verification tied to a CI identity (Priority: P3)

**Goal**: Keyless policies accept only signatures whose Fulcio certificate chains to the trust root, whose signing time is proven by embedded tlog evidence within the certificate validity window, and whose identity matches an exact issuer plus an anchored subject pattern. Covers FR-016–FR-018.

**Independent Test**: For a keyless policy with issuer `https://token.actions.githubusercontent.com` and subject `https://github.com/acme/**`, images signed by (a) an acme workflow, (b) a prefix-sharing other org and (c) the right subject with a different issuer give: only (a) admitted (spec US4; research R7 explains why `/**` is used instead of the spec's `/*` example).

### Tests for User Story 4 ⚠️

- [X] T077 [P] [US4] Implement a fake Sigstore CA and transparency log in `PLUGIN/internal/testing/{ca.go,tlog.go}`, generated at test time. The CA issues Fulcio-style leaf certificates with SAN URI/email and the issuer OIDs `1.3.6.1.4.1.57264.1.8` and `…1.1`. The tlog has a signed checkpoint (`golang.org/x/mod/sumdb/note`), inclusion proofs and a SET. It emits legacy `dev.sigstore.cosign/bundle` annotations and Sigstore bundle v0.1–v0.3 JSON, and produces a matching TrustedRoot JSON. Extend `PLUGIN/internal/testing/signer.go` with keyless signing
- [X] T078 [P] [US4] Write TrustedRoot tests in `PLUGIN/internal/trust/trustedroot_test.go`. Cover parsing, validity windows, the embedded default loading, `defaultTrustRoot.file` reload on change, `trustRootID` equal to the SHA-256 of the bytes, and URL fetch going through the egress guard with size limits and caching for `cacheTTL`
- [X] T079 [P] [US4] Write keyless verifier tests in `PLUGIN/internal/sigstore/keyless_test.go`, using T077. Cover: chain validation at `integratedTime`; a certificate expired at `integratedTime`; a bad SET; a bad inclusion proof or checkpoint; each bundle version; the issuer OID fallback; and spec US4 scenarios 1–3, including `acme-evil`, `acme.evil.example` and an issuer with a trailing slash. A signature with no embedded tlog evidence gives `NotVerified` with an actionable reason
- [X] T080 [P] [US4] Write the integration test `TestImageVerificationKeyless` in `ITEST/imageverificationpolicy_keyless_test.go`. It covers keyless with a `ClusterImageTrustBundle` inline root, keyless using the API server default via `defaultTrustRoot.file`, and a tenant bundle identity verified against the bundle's root without changing the operator's root
- [X] T081 [P] [US4] Write the e2e test in `test/e2e/apimachinery/imageverificationpolicy.go`, tagged `[Feature:ImageVerificationPolicy] [FeatureGate:ImageVerificationPolicy] [Alpha]`. A keyless policy for `registry.k8s.io/**` with issuer `https://accounts.google.com` and subject `krel-trust@k8s-releng-prod.iam.gserviceaccount.com` admits a digest-pinned `registry.k8s.io/pause` image and denies it when the subject is changed to `…iam.gserviceaccount.com.evil` (quickstart §2.6)

### Implementation for User Story 4

- [X] T082 [P] [US4] Implement the trust package in `PLUGIN/internal/trust/{trustedroot.go,embedded.go,reload.go,fetch.go}` per research R6. It parses `application/vnd.dev.sigstore.trustedroot+json;version=0.1` and embeds the public-good snapshot as `PLUGIN/internal/trust/trustedroot.json` via `go:embed`; record the source and the commit it was copied from in `embedded.go`. `defaultTrustRoot.file` is reloaded with dynamic-certificates-style file watching, per data-model.md `ImageVerificationConfiguration.defaultTrustRoot`. Roots are loaded from data-model.md `ImageTrustBundle.spec.trustedRoot.inline` and fetched from `ImageTrustBundle.spec.trustedRoot.url` through the egress transport. `trustRootID` is the SHA-256 of the root's bytes
- [X] T083 [US4] Implement the keyless verification path in `PLUGIN/internal/sigstore/{fulcio.go,rekor.go,bundle.go}` and dispatch it from `PLUGIN/internal/sigstore/verifier.go` per research R5. It validates the Fulcio chain at the tlog `integratedTime`; checks Rekor SETs and RFC 6962 inclusion proofs plus checkpoints with `golang.org/x/mod/sumdb/{tlog,note}`; and parses legacy cosign bundles and Sigstore bundles v0.1–v0.3. Identities are extracted from SAN URI/email and the issuer OIDs and matched with T013 against data-model.md `ImageTrust.keyless.identities`. Attestation DSSE envelopes signed keylessly follow the same digest-binding rules as US1 (depends on T082)
- [X] T084 [US4] Extend `PLUGIN/effectivetrust.go` for keyless mode. Data-model.md `ImageTrust.keyless.trustedRootRef` resolves to a `ClusterImageTrustBundle` root, falling back to the API server default (FR-018). Each identity carries its own `trustRootID` per the data-model.md §6 pairing rule. Bundle identities from data-model.md `ImageTrustBundle.spec.identities` use the bundle's root when it is set. The T053 "keyless not supported" stub is removed (depends on T082, T083)
- [X] T085 [US4] Fill the `trustRootID` field of data-model.md `VerificationResult.key` from the effective trust in `PLUGIN/dispatcher.go`, and populate `signatures[].issuer`, `signatures[].subject` and `signatures[].integratedTime` for CEL in `PLUGIN/internal/rules/eval.go` (depends on T084)
- [X] T086 [US4] Replace the T073 stub in `PLUGIN/effectivetrust.go` so allow-listed namespaced and cluster bundle `trustedRoot.url` values are fetched through T082. A fetch failure gives `Unavailable` (governed by `failurePolicy`), per data-model.md §9 (depends on T084)

**Checkpoint**: US1–US4 work independently. Quickstart §2.6 passes against public-good Sigstore when internet egress is available.

---

## Phase 7: User Story 5 - Availability under registry trouble (Priority: P3)

**Goal**: Each policy chooses fail-closed (default) or audited fail-open. Every admission is bounded by the timeout. Failures are never cached as allows, slow registries cannot starve the API server, and unrelated Pods are unaffected. Covers FR-021, FR-023, FR-031 (limit → failure policy), SC-003, SC-007.

**Independent Test**: With the registry unreachable, a policy with `failurePolicy` unset denies with the endpoint named, and one with `Ignore` admits with `"outcome":"fail-open"` and `fail_open_total` incremented. Both stay within `verificationTimeout` (spec US5, quickstart §2.7).

### Tests for User Story 5 ⚠️

- [X] T087 [P] [US5] Write failure-handling tests in `PLUGIN/dispatcher_failure_test.go`, covering spec US5 scenarios 1–4 plus:
  - each `LimitExceeded:<name>` governed by failure policy;
  - `RuleEvaluationError`, `BindingMisconfigured` and `TrustRootURLNotAllowed` never failing open;
  - a negative cache entry served as `negative_hit` that never admits;
  - a slow registry with many images still completing within the deadline;
  - the global semaphore capping concurrent outbound verifications;
  - a Pod with no in-scope images that is not delayed while the semaphore is saturated.
- [X] T088 [P] [US5] Write the integration test `TestImageVerificationFailurePolicy` in `ITEST/imageverificationpolicy_failure_test.go`. It covers an unreachable and a slow registry under `Fail` and `Ignore`; admissions that never exceed `verificationTimeout` + 1 s (SC-003); a 100% match between `fail-open` audit annotations and `fail_open_total` (SC-007); and normal verification once the registry recovers

### Implementation for User Story 5

- [X] T089 [US5] Implement data-model.md `ImageVerificationPolicy.spec.failurePolicy` `Ignore` in `PLUGIN/dispatcher.go`: an `Unavailable` image result under `Ignore` gives a `fail-open` pair outcome, and definitive failures and misconfigurations are unaffected. In `PLUGIN/decision.go`, `fail_open_total{policy}` is incremented in the same function that writes `outcome: fail-open` (SC-007)
- [X] T090 [US5] Complete negative caching in `PLUGIN/internal/verifycache/cache.go`: `Unavailable` entries expire per data-model.md `VerificationResult.expiresAt`, and lookups are reported as `negative_hit` and served to the failure policy, never as an allow (FR-021)
- [X] T091 [US5] Add the global outbound semaphore (data-model.md `ImageVerificationConfiguration.concurrency`) to `PLUGIN/dispatcher.go`. Acquisition honours the request deadline, and context cancellation propagates into `PLUGIN/internal/registry/client.go` and `PLUGIN/internal/trust/fetch.go`. A deadline hit gives `Unavailable` with reason `timeout`
- [X] T092 [US5] Classify `Unavailable` reasons in `PLUGIN/decision.go` as `<endpoint host> timeout|connection refused|TLS error|HTTP <code>|blocked destination|limit <name> exceeded`, per contracts/audit-and-metrics.md. Error-type mapping lives in `PLUGIN/internal/egress/errors.go`, with no remote body or IP echo (FR-029)

**Checkpoint**: All five stories work independently. Quickstart §2.7 passes.

---

## Phase 8: Polish & Cross-Cutting Concerns

**Purpose**: Generated state, repo-wide verification, and end-to-end validation

- [X] T093 Run `make update` and commit only generated changes (codegen, OpenAPI, discovery fixtures, feature list, bootstrap-policy fixtures)
- [X] T094 Run `hack/verify-codegen.sh`, `hack/verify-featuregates.sh`, `hack/verify-boilerplate.sh`, `hack/verify-vendor.sh`, `hack/verify-golangci-lint.sh` and `hack/verify-imports.sh`, which checks that no `k8s.io/kubernetes` import is reachable from staging. Fix findings in the source files they report
- [X] T095 [P] Audit every client-visible error string under `plugin/pkg/admission/imageverification/` and `pkg/util/imageverification/` against FR-029 and contracts/audit-and-metrics.md: no response bodies, headers, IPs, PEM content or credential names. Add regression cases to `PLUGIN/decision_test.go` for any string that is fixed
- [X] T096 [P] Add a feature-gate-off integration case to `ITEST/imageverificationpolicy_test.go`. With the gate off, the five resources are absent from discovery, existing objects are ignored, and no verification or outbound request occurs (FR-035)
- [X] T097 Run every command in the quickstart.md §1 automated validation table and record the results in the PR description
- [X] T098 Run `make test-integration WHAT=./test/integration/etcd` and `make test WHAT=./pkg/api/testing` to confirm storage paths and round-trip serialization for the new kinds

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none.
- **Foundational (Phase 2)**: depends on Setup and blocks every user story. Internal order: T005 → T006/T007 → T008 → T009 → (T016–T020, T021–T025) → T026 → T027. The parsers T010–T015 can start right after Setup. T030 → T031 → T032 → T033, and T034/T035 → T036.
- **US1 (Phase 3)**: depends on Foundational.
- **US2 (Phase 4)**: depends on Foundational and uses the US1 verification engine (T046–T056). Its test tasks can be written in parallel with US1.
- **US3 (Phase 5)**: depends on Foundational and the US1 dispatcher and effective-trust files (T053, T054).
- **US4 (Phase 6)**: depends on Foundational and the US1 verifier interface (T049) and effective trust (T053). T086 completes the positive allow-listed URL path of US3 scenario 7 and therefore follows T073.
- **US5 (Phase 7)**: depends on Foundational and the US1 dispatcher and cache (T050, T054). T089's metric increment uses the US2 metrics (T066).
- **Polish (Phase 8)**: depends on every story in scope.

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 (P1, MVP) ─┬─▶ US2 (P2)
                                         ├─▶ US3 (P2) ─────┐
                                         ├─▶ US4 (P3) ◀────┘ (T086 after T073)
                                         └─▶ US5 (P3) ◀── US2 metrics (T066) for T089
```

- US2, US3, US4 and US5 each build on the US1 engine but are tested independently with their own plugin and integration test files.
- US3 and US4 both edit `PLUGIN/effectivetrust.go`, and US2, US3, US4 and US5 all edit `PLUGIN/dispatcher.go` and `PLUGIN/decision.go`. When staffed in parallel, merge those files in priority order: US2 → US3 → US4 → US5.

### Within Each User Story

- Tests first, failing.
- Internal packages (`internal/*`) before the plugin files that use them.
- `matching.go`/`effectivetrust.go` → `dispatcher.go` → `decision.go` → `admission.go` wiring.
- The story checkpoint passes before moving to the next priority.

### Parallel Opportunities

- Setup: T003 and T004 alongside T001/T002.
- Foundational: the parsers T010–T015 are mutually parallel; the registries T021–T025 are mutually parallel; T020, T027, T028, T029 and T030 are parallel; T034 and T035 are parallel.
- US1: all test tasks T037–T045 are parallel. T046, T047, T049, T050 and T051 are parallel (different packages). T048 waits for T046 and T047.
- US2: T058–T062 parallel; T063 parallel to the tests.
- US3: T067–T071 parallel.
- US4: T077–T081 parallel; T082 parallel to the tests.
- US5: T087 and T088 parallel.

---

## Parallel Example: User Story 1

```bash
# All US1 tests together:
Task: "Matching tests in plugin/pkg/admission/imageverification/matching_test.go"
Task: "Egress guard tests in plugin/pkg/admission/imageverification/internal/egress/transport_test.go"
Task: "Registry client tests in plugin/pkg/admission/imageverification/internal/registry/client_test.go"
Task: "Credential tests in plugin/pkg/admission/imageverification/internal/credentials/credentials_test.go"
Task: "Key-based verifier tests in plugin/pkg/admission/imageverification/internal/sigstore/keybased_test.go"
Task: "Cache tests in plugin/pkg/admission/imageverification/internal/verifycache/cache_test.go"
Task: "Rule eval tests in plugin/pkg/admission/imageverification/internal/rules/eval_test.go"

# Independent internal packages together:
Task: "Guarded transport in plugin/pkg/admission/imageverification/internal/egress/"
Task: "Credential selection in plugin/pkg/admission/imageverification/internal/credentials/credentials.go"
Task: "Key-based verifier in plugin/pkg/admission/imageverification/internal/sigstore/"
Task: "Verification cache in plugin/pkg/admission/imageverification/internal/verifycache/cache.go"
Task: "Rule evaluation in plugin/pkg/admission/imageverification/internal/rules/eval.go"
```

## Parallel Example: User Story 3

```bash
Task: "Local binding matching tests in plugin/pkg/admission/imageverification/matching_local_test.go"
Task: "Effective trust tests in plugin/pkg/admission/imageverification/effectivetrust_test.go"
Task: "Strategy check tests in pkg/registry/admissionregistration/localimageverificationpolicybinding/strategy_test.go"
Task: "Cache key tests in plugin/pkg/admission/imageverification/cachekey_test.go"
Task: "Tenant isolation integration test in test/integration/apiserver/cel/imageverificationpolicy_tenant_test.go"
```

## Parallel Example: User Story 4

```bash
Task: "Fake CA/tlog in plugin/pkg/admission/imageverification/internal/testing/{ca.go,tlog.go}"
Task: "TrustedRoot tests in plugin/pkg/admission/imageverification/internal/trust/trustedroot_test.go"
Task: "e2e test in test/e2e/apimachinery/imageverificationpolicy.go"
Task: "Trust package in plugin/pkg/admission/imageverification/internal/trust/"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup.
2. Phase 2 Foundational. This blocks everything else and is the largest reviewable unit: API, validation and storage.
3. Phase 3 US1.
4. **Stop and validate**: T044, T045 and T057 pass, and quickstart §2.3 works on a local cluster.
5. The MVP is a fail-closed, key-based Enforce policy with cluster-wide bindings.

### Incremental Delivery

1. Setup + Foundational → API served behind the gate (PR 1: API + registry; PR 2: plugin config + skeleton).
2. US1 → MVP (PR 3: internal packages; PR 4: plugin wiring + tests).
3. US2 → safe staged adoption.
4. US3 → tenant self-service.
5. US4 → keyless.
6. US5 → audited fail-open and hardened availability. Operators should not run Enforce in production before US5 lands, even though US1 is already fail-closed.
7. Polish → `make verify` clean, quickstart validated.

### Parallel Team Strategy

1. The team completes Setup + Foundational together, with the parsers, registries and harnesses split across people.
2. After that, Developer A takes US1 internal packages (egress, registry, credentials) and Developer B takes US1 sigstore, cache and rules. Then they converge on the dispatcher.
3. After US1: US2, US3, US4 and US5 run in parallel, merging shared plugin files in priority order.

---

## Notes

- [P] tasks touch different files and have no dependencies on incomplete tasks.
- The [Story] label maps each task to a spec user story for traceability.
- Squash fixes into the commits they fix; no `@mentions`, `fixes #…` or `Co-authored-by:` in commit messages (AGENTS.md). PR descriptions disclose AI use, and the human author is responsible for all submitted changes (see `CONTRIBUTING.md`).
- Flagged for `/speckit-analyze` (not a task here): spec US4 scenario 1's `https://github.com/acme/*` example conflicts with FR-017. Tasks follow research R7 and use `https://github.com/acme/**`.
- Alpha scope cuts from research (no SCT, TSA, online Rekor, exec credential providers, TUF refresh or status controller) intentionally have no tasks.
