---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. plan.md (Testing, research R15) and quickstart.md define a unit, fuzz and integration suite mapped to the acceptance scenarios, and `AGENTS.md` requires relevant tests with each change. Test tasks sit inside the story they prove. No coverage-padding tests.

**Organization**: Tasks are grouped by user story. Stories are in spec.md priority order (US1 → US6).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: Which user story this task belongs to (US1 … US6)
- Every task names the file(s) it touches

## Path Conventions

Paths are relative to the repository root. Abbreviations used below:

- `PLUGIN` = `plugin/pkg/admission/imageverification`
- `ITEST` = `test/integration/imageverification`
- `DM` = `specs/001-image-verification-policy/data-model.md`; a citation `DM Entity.field` means "implement exactly the rule that data-model.md gives for that field"
- `contracts/…` = `specs/001-image-verification-policy/contracts/…`; `Rn` = section `Rn` of `specs/001-image-verification-policy/research.md`

Rules that apply to every task (from `AGENTS.md`):

- Every new `.go` file starts with the header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, `api/openapi-spec/`, `api/discovery/`, `api/api-rules/`, `staging/src/k8s.io/client-go/{kubernetes/typed,informers,listers,applyconfigurations}/`, `go.mod`, `go.work` or `vendor/`. They change only through `make update` (T011, T087).
- No new Go module may be added (research R3, R9). If a task seems to need one, stop and report it instead of vendoring.
- Code under `staging/` never imports `k8s.io/kubernetes`.
- Comments explain why, not what. Error messages name the field or object and the fix.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The feature switch and the empty package tree everything else lands in

- [ ] T001 Add feature gate `ImageVerificationPolicy` (Alpha, introduced `1.38`, default off) to `pkg/features/kube_features.go`: constant with owner/description comment in alphabetical position, an entry in the versioned specs map, and an entry in the dependencies map (no dependencies), following the neighbouring `PodTopologyLabelsAdmission` entries (research R14)
- [ ] T002 [P] Add `policy/v1alpha1` to the available group-versions list in `hack/lib/init.sh` (next to `policy/v1beta1`) and the alias `"k8s.io/api/policy/v1alpha1": "policyv1alpha1"` to `hack/.import-aliases`
- [ ] T003 [P] Create package skeletons, each a `doc.go` with boilerplate and a one-paragraph package comment: `PLUGIN/doc.go` (package `imageverification`), `PLUGIN/reference/doc.go`, `PLUGIN/trust/doc.go`, `PLUGIN/verify/doc.go`, `PLUGIN/registry/doc.go`, `PLUGIN/rules/doc.go`, `PLUGIN/metrics/doc.go`, `ITEST/doc.go`. Package names per plan.md Constitution Check (lowercase, single word, match directory)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: plan.md slices 1 and 2 — the five API kinds served behind the gate with no behaviour change, and an admission plugin skeleton that selects (policy, binding) pairs and fails closed because nothing can verify yet

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and generated code

- [ ] T004 Define the external types in `staging/src/k8s.io/api/policy/v1alpha1/` (`doc.go`, `register.go`, `types.go`): `ImageVerificationPolicy`, `ClusterImageVerificationPolicyBinding`, `ImageVerificationPolicyBinding`, `ClusterImageTrustBundle`, `TrustBundle`, their `*List` kinds and nested types (`Trust`, `PublicKey`, `Keyless`, `Identity`, `TrustRootRef`, `AttestationRequirement`, `ParamRef` for the cluster binding, a separate `NamespacedParamRef` with no namespace field, `KeylessTrustRoot` and its entries). Field set, JSON names and scopes exactly as the DM sections "ImageVerificationPolicy", "ClusterImageVerificationPolicyBinding", "ImageVerificationPolicyBinding", "ClusterImageTrustBundle", "TrustBundle"; no `status`. Keep the structural guarantees from plan.md Summary: bindings carry no `validationActions` / `failurePolicy` / `tagPolicy`, `TrustBundle.spec` has `publicKeys` only, no endpoint URL field anywhere (R4). Tags: `+genclient`, `+genclient:nonNamespaced` on the three cluster-scoped kinds, `+k8s:deepcopy-gen:interfaces`, `+k8s:prerelease-lifecycle-gen:introduced=1.38`, protobuf tags, `+featureGate=ImageVerificationPolicy`, list-type/map-key markers. Model `doc.go`/`register.go` on `staging/src/k8s.io/api/policy/v1beta1/`. The godoc of `spec.namespaceTrust` must carry the FR-031 statement: with namespace-supplied trust the assurance is "signed by a key the namespace owner chose"; it constrains workload authors in that namespace, not the namespace owner. The godoc of `spec.tagPolicy` must state the point-in-time limitation of `ResolveAtAdmission`
- [ ] T005 Add the matching internal types to `pkg/apis/policy/types.go` and register them in `pkg/apis/policy/register.go` (depends on T004 for the shape)
- [ ] T006 Create `pkg/apis/policy/v1alpha1/` (`doc.go` with conversion/defaulter generator tags pointing at `k8s.io/api/policy/v1alpha1`, `register.go`, `defaults.go`) modelled on `pkg/apis/policy/v1beta1/`. `defaults.go` sets the defaults that DM gives for `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.tagPolicy`, `ImageVerificationPolicy.spec.namespaceTrust`, `ClusterImageVerificationPolicyBinding.spec.paramNotFoundAction` and `ImageVerificationPolicyBinding.spec.paramNotFoundAction`; task-specific narrowing: `paramNotFoundAction` is defaulted only when `paramRef` is set, and `spec.includeControlPlaneNamespaces`, `spec.namespaceSelector` and `spec.paramRef.namespace` are left at their zero values (their "defaults" in DM are evaluation-time meanings, not stored values)
- [ ] T007 Wire the new version into the scheme: add `v1alpha1` to `pkg/apis/policy/install/install.go` (keep `v1` first in the priority order); add fuzz funcs to `pkg/apis/policy/fuzzer/fuzzer.go` that produce defaults-stable objects (exactly one `Trust` member, valid enum values); add `policyv1alpha1` to the group list in `staging/src/k8s.io/api/roundtrip_test.go`
- [ ] T008 [P] Make the version servable but off by default: add `policyapiv1alpha1.SchemeGroupVersion` to `alphaAPIGroupVersionsDisabledByDefault` in `pkg/controlplane/instance.go`; add `{Group: "policy", Version: "v1alpha1"}` with group priority 17100 and a version priority below `v1beta1` to `cmd/kube-apiserver/app/aggregator.go`; add the five resources with `.WithVersion("v1alpha1")` to the `resources` override list in `pkg/kubeapiserver/default_storage_factory_builder.go` (the `policy` group otherwise encodes to `v1`, which does not have these kinds)
- [ ] T009 [P] Implement image reference normalisation in `PLUGIN/reference/reference.go` per DM "Image reference" (`Image reference.original`, `.host`, `.repository`, `.tag`, `.digest`, `.source`) and R7: parse with `github.com/distribution/reference`, then canonicalise; export `Parse(original, source string) (Reference, error)` and `Canonical()`. Unparseable input returns an error the caller maps to `InvalidReference`. Table tests in `PLUGIN/reference/reference_test.go` covering every spelling in spec.md Edge Cases "Equivalent spellings of one image", plus `FuzzParse` (parse must not panic; canonical form must re-parse to itself). The package imports no `k8s.io/kubernetes/pkg/apis/...` and no admission types
- [ ] T010 [P] Implement the image pattern compiler and matcher in `PLUGIN/reference/pattern.go` per DM "Image pattern (compiled)" and R7 (segment matchers, no regular expressions): `CompilePattern(string) (Pattern, error)` with errors worded as in `contracts/api-resources.md` "Write-time validation errors", and `Pattern.Matches(Reference) bool`. Table tests in `PLUGIN/reference/pattern_test.go` including spec.md Edge Cases "Look-alike registries" and the two invalid patterns in the contract table, plus `FuzzPattern`
- [ ] T011 Run `make update` to produce generated code for T004–T008 (deepcopy, conversion, defaults, protobuf, prerelease-lifecycle, model names, OpenAPI, API rules, discovery, client-go typed clients / informers / listers / apply configurations, `staging/src/k8s.io/api/testdata/`, `test/compatibility_lifecycle/reference/versioned_feature_list.yaml`). Do not edit any generated output by hand; fix the source and rerun. Confirm `make test WHAT="./pkg/apis/policy/... ./pkg/api/testing/... ./staging/src/k8s.io/api/..."` passes

### Validation

- [ ] T012 [P] Implement public-key parsing in `PLUGIN/trust/keys.go`: `ParsePublicKey(pem string)` enforcing DM `PublicKey.pem`, `ParsePublicKeys(pemBundle string)` for one-or-more blocks (used for ConfigMap parameters later), a `KeySet` type that is sorted and de-duplicated, and `KeySet.Digest()` (SHA-256 over the sorted DER encodings) for the cache key. Error text for an under-sized RSA key as in `contracts/api-resources.md`. Tests in `PLUGIN/trust/keys_test.go` for each accepted algorithm and each rejection. The package must not import `pkg/apis/policy`
- [ ] T013 Implement `ValidateImageVerificationPolicy` and `ValidateImageVerificationPolicyUpdate` in new file `pkg/apis/policy/validation/imageverification.go`, enforcing DM `ImageVerificationPolicy.spec.images` (each entry through `reference.CompilePattern` from T010), `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.publicKeys`, `ImageVerificationPolicy.spec.trust.keysFromParams`, `ImageVerificationPolicy.spec.trust.keyless`, `ImageVerificationPolicy.spec.trust.keyless.identities`, `ImageVerificationPolicy.spec.trust.keyless.trustRootRef.name`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.tagPolicy`, `ImageVerificationPolicy.spec.namespaceTrust`, `ImageVerificationPolicy.spec.namespaceSelector`, `ImageVerificationPolicy.spec.includeControlPlaneNamespaces`, `PublicKey.name`, `PublicKey.pem` (through `trust.ParsePublicKey` from T012), `AttestationRequirement.name`, `AttestationRequirement.predicateType`, `AttestationRequirement.message`. Task-specific narrowing, each completed by a later task: for `AttestationRequirement.rule` this task enforces only required and the size limit (compilation is T057); for `Identity.issuer` and `Identity.subject` this task enforces only required/non-empty (URL and pattern grammar are T065). Error messages as in `contracts/api-resources.md` "Write-time validation errors"
- [ ] T014 Add `ValidateClusterImageVerificationPolicyBinding`, `ValidateImageVerificationPolicyBinding` and their `…Update` functions to `pkg/apis/policy/validation/imageverification.go`, enforcing DM `ClusterImageVerificationPolicyBinding.spec.policyName`, `ClusterImageVerificationPolicyBinding.spec.namespaceSelector`, `ClusterImageVerificationPolicyBinding.spec.paramRef.kind`, `ClusterImageVerificationPolicyBinding.spec.paramRef.name`, `ClusterImageVerificationPolicyBinding.spec.paramRef.namespace`, `ClusterImageVerificationPolicyBinding.spec.paramNotFoundAction`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.podSelector`, `ImageVerificationPolicyBinding.spec.paramRef.kind`, `ImageVerificationPolicyBinding.spec.paramRef.name`, `ImageVerificationPolicyBinding.spec.paramNotFoundAction`. Only single-object rules here; the rules in DM "Cross-object validation" are T075–T077
- [ ] T015 Add `ValidateClusterImageTrustBundle`, `ValidateTrustBundle` and their `…Update` functions to `pkg/apis/policy/validation/imageverification.go`, enforcing DM `ClusterImageTrustBundle.spec.publicKeys`, `ClusterImageTrustBundle.spec.keylessTrustRoot.certificateAuthorities[]`, `ClusterImageTrustBundle.spec.keylessTrustRoot.transparencyLogs[]`, `ClusterImageTrustBundle.spec.keylessTrustRoot.ctLogs[]`, the "at least one of" rule stated under that DM table, and `TrustBundle.spec.publicKeys`. Task-specific addition: PEM in `certificateChain` must parse as X.509 certificates and `publicKey` entries must pass `trust.ParsePublicKey`; `validUntil`, when set, must be after `validFrom`
- [ ] T016 Table tests in `pkg/apis/policy/validation/imageverification_test.go` for T013–T015: one valid object per kind, and one case per rejection, asserting the field path and the message shape from `contracts/api-resources.md` (every row of "Write-time validation errors" that is single-object and not deferred to T057/T065/T075)

### REST storage, discovery, RBAC

- [ ] T017 [P] Create `pkg/registry/policy/imageverificationpolicy/` (`doc.go`, `strategy.go`, `storage/storage.go`): cluster-scoped strategy calling T013 validation, generation bumped on spec change (DM: generation is part of the cache key), no status. `WarningsOnCreate`/`WarningsOnUpdate` return the two policy warnings in `contracts/api-resources.md` "Write-time warnings" (`failurePolicy: Ignore` with `Enforce`; `tagPolicy: ResolveAtAdmission`). Model on `pkg/registry/policy/poddisruptionbudget/`. Strategy test in `strategy_test.go` for the warnings and generation bump
- [ ] T018 [P] Create `pkg/registry/policy/clusterimageverificationpolicybinding/` (`doc.go`, `strategy.go`, `storage/storage.go`): cluster-scoped strategy calling T014 validation; the storage constructor already accepts an authorizer and a policy getter (unused until T075) so that T022 does not change later
- [ ] T019 [P] Create `pkg/registry/policy/imageverificationpolicybinding/` (`doc.go`, `strategy.go`, `storage/storage.go`): namespaced strategy calling T014 validation; same constructor shape as T018
- [ ] T020 [P] Create `pkg/registry/policy/clusterimagetrustbundle/` (`doc.go`, `strategy.go`, `storage/storage.go`): cluster-scoped strategy calling T015 validation
- [ ] T021 [P] Create `pkg/registry/policy/trustbundle/` (`doc.go`, `strategy.go`, `storage/storage.go`): namespaced strategy calling T015 validation
- [ ] T022 Install `v1alpha1` storage for the five resources in `pkg/registry/policy/rest/storage_policy.go`, only when feature gate `ImageVerificationPolicy` is on and each resource is enabled by `--runtime-config`, following `pkg/registry/certificates/rest/storage_certificates.go` (R14). Resource names and verbs per `contracts/api-resources.md` "Resources". Pass the authorizer and a policy getter into the two binding storages; if `RESTStorageProvider` has no authorizer today, add the field and set it where `policyrest.RESTStorageProvider{}` is built in `pkg/controlplane/instance.go`
- [ ] T023 [P] Add table printers for the five kinds and their lists to `pkg/printers/internalversion/printers.go` (policy: name, actions, failure policy, age; bindings: name, policy, param kind/name, age; trust kinds: name, key count, age) with cases in `pkg/printers/internalversion/printers_test.go`
- [ ] T024 [P] Add bootstrap RBAC in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per R14 and `contracts/api-resources.md` "Authorization": write on `imageverificationpolicybindings` and `trustbundles` aggregated to `admin` only, read aggregated to `view`, nothing for the cluster-scoped kinds, and no write in the `edit` aggregate. Regenerate fixtures in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` by running the package tests with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true`
- [ ] T025 [P] Add etcd storage fixtures for the five resources to `test/integration/etcd/data.go` (stub objects that pass T013–T015 validation, expected storage version `policy.k8s.io/v1alpha1`), and enable the gate and runtime-config for them where that file's harness lists alpha features

### Plugin skeleton (fails closed)

- [ ] T026 [P] Create the plugin configuration API under `PLUGIN/apis/imageverification/` laid out like `plugin/pkg/admission/eventratelimit/apis/eventratelimit/` (`doc.go`, `register.go`, `types.go`, `install/install.go`, `v1alpha1/{doc.go,register.go,types.go,defaults.go}`, `validation/validation.go`, `validation/validation_test.go`): group `imageverification.admission.k8s.io`, version `v1alpha1`, kind `Configuration`, with every field, default and validation rule in `contracts/admission-configuration.md`. Run `make update` for its generated files
- [ ] T027 Implement `LoadConfiguration(io.Reader)` in `PLUGIN/config.go` with strict decoding (unknown field ⇒ error), defaulting when the reader is nil, and validation errors that carry the field path (`contracts/admission-configuration.md`, last two paragraphs). Test in `PLUGIN/config_test.go`
- [ ] T028 [P] Define the four metrics in `PLUGIN/metrics/metrics.go` exactly as `contracts/admission-behavior.md` "Metrics" (names, types, labels, ALPHA stability) with a `Register()` guarded by `sync.Once` on `legacyregistry`, and typed helper funcs (`RecordDecision`, `RecordFailOpen`, `RecordCache`, `ObserveDuration`). Nothing calls the helpers yet
- [ ] T029 [P] Define the verifier seam in `PLUGIN/verify/verifier.go`: reason constants and their definitive/unavailable classification per DM "Reasons"; `Result` (`Verified` | `Failed` | `Unavailable`); `Request` (canonical reference, digest, effective trust, attestation requirements, credentials handle); `Outcome` (result, reason, detail); `type Verifier interface { Verify(ctx, Request) Outcome }`; and `FailClosed`, an implementation that returns `Failed` / `TrustUnavailable` for every request. `detail` is plugin-authored text only (DM `Verification decision.detail`)
- [ ] T030 Implement decision reporting in `PLUGIN/decision.go`: the `Decision` struct with DM `Verification decision.policy`, `.binding`, `.image`, `.digest`, `.byTag`, `.result`, `.reason`, `.failOpen`, `.cached`, `.detail`; the per-reason message catalogue, denial text (sorted, 10 lines plus a count) and warning line formats from `contracts/admission-behavior.md` "Denial" and "Warnings"; the audit annotation JSON under key `image-verification.k8s.io/decision` with `outcome`, `evaluations`, `exemptions`, the 16 KiB cap and truncation rule from "Audit annotation"; and a per-request warning emitter that de-duplicates on (policy, image, reason). Resolved digests appear only in denial and warning text (FR-050). Tests in `PLUGIN/decision_test.go` for message text per reason, sorting/capping, truncation keeping failures first, and de-duplication
- [ ] T031 Implement the plugin shell in `PLUGIN/admission.go` (R1, R6): `PluginName = "ImageVerificationPolicy"`, `Register`, a struct implementing `admission.ValidationInterface` only (no `MutationInterface`), `InspectFeatureGates` so the plugin returns immediately when the gate is off, initializers for the external informer factory (listers for the five `policy/v1alpha1` kinds and namespaces) and the loopback client, `ValidateInitialization`, and the request filter from `contracts/admission-behavior.md` "Requests evaluated": collect image references from regular, init and ephemeral containers (`pkg/api/pod.VisitContainers` with all container types) and `spec.volumes[*].image.reference`, recording DM `Image reference.source`; on UPDATE compare against the old object and keep only references that are new; return nil before any lister access when nothing is new or the request is not in the table
- [ ] T032 Implement pair selection and request outcome in `PLUGIN/admission.go` (DM "Relationships", "Decision flow for one (pair, image)", "Request outcome"; R5, R6): for each `ClusterImageVerificationPolicyBinding` whose policy exists, apply `ImageVerificationPolicy.spec.namespaceSelector` ∩ binding `spec.namespaceSelector`, the control-plane namespace constant list gated by `spec.includeControlPlaneNamespaces` (FR-013), and pattern match against the new references using patterns compiled once per policy UID+generation; record exemptions (`NamespaceNotSelected`, `ControlPlaneNamespace`) when a pattern matches but scope excludes the Pod (FR-012); an unparseable reference is `InvalidReference` under every pair bound to the Pod; run every (pair, image) through the `verify.Verifier` under one `context.WithTimeout(verificationTimeout)` for the whole `Validate` call; AND the pairs; deny with HTTP 403 when a failing pair's policy has `Enforce`; always write the audit annotation. Pairs are independent: no code path lets one pair remove or replace another. In this phase the verifier is `verify.FailClosed`, and the action mapping covers `Enforce` only (Warn/Audit handling is T061)
- [ ] T033 Register the plugin in `pkg/kubeapiserver/options/plugins.go`: import, `Register(plugins)`, position in `AllOrderedPlugins` after `PodResizeValidator` and before the policy/webhook block, and membership in the default-on set with a comment that it is inert without the feature gate (R1). Update the expected lists in `pkg/kubeapiserver/options/plugins_test.go` if that test enumerates them
- [ ] T034 Unit tests in `PLUGIN/admission_test.go` with fake listers and a fake `Verifier`: request filter (every row of "Requests evaluated", including image-neutral UPDATE and DELETE making zero lister calls), reference collection from all four sources, new-reference diffing on UPDATE and on `pods/ephemeralcontainers`, namespace scope and control-plane exemption, exemptions in the annotation, AND across two pairs, and that the object passed to `Validate` is unchanged

### Test harness

- [ ] T035 [P] Build the fake registry in `PLUGIN/registry/registrytest/registrytest.go` (package `registrytest`): an `httptest` TLS server speaking the minimum OCI distribution API (manifest GET/HEAD by tag and digest, blob GET, referrers), with helpers to push an image, attach a cosign `.sig`/`.att` tag artifact or a referrer bundle, require basic or bearer-token auth, inject status codes, delays and redirects, and count requests per path. Include an in-process signer that produces cosign simple-signing signatures, Sigstore bundles and DSSE envelopes from a test key so tests do not need the `cosign` binary
- [ ] T036 Build the integration harness in `ITEST/main_test.go` and `ITEST/util_test.go`: `TestMain` via `test/integration/framework`; a `setup(t, opts)` helper that starts `kube-apiserver` with `--feature-gates=ImageVerificationPolicy=true`, `--runtime-config=policy.k8s.io/v1alpha1=true` and an admission config file whose `registryCABundleFile` and `allowedHostLocalDestinations` point at a `registrytest` server; helpers to create policies/bindings and wait until the plugin's informers have seen them; a helper to read the audit annotation for a request (audit policy + log backend to a temp file)
- [ ] T037 Integration test `TestAPIServed` in `ITEST/api_test.go`: with gate and runtime-config on, each of the five resources supports create/get/update/delete with defaults applied and one representative validation rejection per kind; with the gate off, the resources are absent from discovery; with a Pod created under an enforcing policy + cluster binding, the request is denied with `TrustUnavailable` (skeleton fails closed)

**Checkpoint**: `make verify WHAT="codegen openapi-spec featuregates boilerplate"` and `make test WHAT="./pkg/apis/policy/... ./pkg/registry/policy/... ./plugin/pkg/admission/imageverification/..."` pass. Objects can be stored; nothing can be verified. User stories can start

---

## Phase 3: User Story 1 - Operator enforces signed images cluster-wide (Priority: P1) 🎯 MVP

**Goal**: An enforcing key-based policy bound cluster-wide admits Pods whose in-scope images are signed by a trusted key and rejects the rest with a specific message (spec.md US1; FR-007–019, FR-025, FR-032–037, FR-045, FR-047)

**Independent Test**: `make test-integration WHAT=./test/integration/imageverification GOFLAGS="-v -run TestEnforceKeyed|TestOutboundGuard|TestPodUnmodified"` — a correctly signed digest-pinned image is admitted; unsigned, wrong-key, copied-signature and tag-referenced images are rejected naming policy, image and reason

### Tests for User Story 1

- [ ] T038 [P] [US1] Integration test `TestEnforceKeyed` in `ITEST/enforce_keyed_test.go` covering spec.md US1 acceptance scenarios 1–7 and the Edge Cases "Tag references" (both `tagPolicy` values), "Images outside every policy", "Policy with no binding" and "Multi-platform images": assert admit/deny, the denial text from `contracts/admission-behavior.md`, the audit annotation content, and for scenario 5 that a namespace `admin` creating/deleting every namespaced object they can still gets the operator's pair evaluated
- [ ] T039 [P] [US1] Integration test `TestOutboundGuard` in `ITEST/outbound_test.go` for FR-032–036: zero registry requests for out-of-scope images; a reference resolving to loopback/link-local is denied `DestinationNotAllowed` unless allow-listed; a redirect to another host arrives without `Authorization`; instance credentials are sent only to hosts in `registryCredentials[].registries`; Pod `imagePullSecrets` are used before ServiceAccount and instance credentials; denial text contains nothing from the registry response body
- [ ] T040 [P] [US1] Integration test `TestPodUnmodified` in `ITEST/unmodified_test.go` for SC-010: for admitted Pods across signed, out-of-scope and tag-resolved cases, the stored Pod spec and metadata (minus server-set fields) equal the submitted ones

### Implementation for User Story 1

- [ ] T041 [P] [US1] Implement error classification in `PLUGIN/registry/errors.go`: a typed error carrying a `verify` reason and the destination host only; mapping from HTTP status and error type per R10 (401/403 ⇒ `AccessDenied`, 404 ⇒ `ImageNotFound` or not-found for artifacts, 429/5xx/connect/TLS ⇒ `RegistryUnavailable`, deadline ⇒ `Timeout`, bound exceeded ⇒ `LimitExceeded`, guard refusal ⇒ `DestinationNotAllowed`). Response bodies never enter an error string (FR-034). Tests in `PLUGIN/registry/errors_test.go`
- [ ] T042 [P] [US1] Implement the dial-time address guard in `PLUGIN/registry/guard.go` per R9: a `net.Dialer.Control` hook that refuses loopback, link-local, unspecified, multicast and IPv4-mapped forms of those plus `additionalDeniedCIDRs`, with the exact `host:port` override from `allowedHostLocalDestinations`. Tests in `PLUGIN/registry/guard_test.go` including a resolver that returns a public address first and a loopback address on the dial (rebinding)
- [ ] T043 [P] [US1] Implement credential handling in `PLUGIN/registry/credentials.go` per DM "Pull credential" (`Pull credential.registryHost`, `.source` and the secret material) and R9: candidates in the order Pod `imagePullSecrets` → ServiceAccount `imagePullSecrets` → instance credentials; exact canonical-host match only (parse with `pkg/credentialprovider`, do not use its glob matching); Secrets fetched by direct GET through the loopback client, lazily, so a cache hit reads none; instance `dockerConfigJSONFile` loaded at start, re-read on change, entries for hosts not in `registries` ignored with a startup warning; a `Scope()` that returns `anonymous` | `instance` | `ns/<namespace>` from names alone. Credentials have no `String()`/log form. Tests in `PLUGIN/registry/credentials_test.go`
- [ ] T044 [US1] Implement the HTTPS registry client in `PLUGIN/registry/client.go` per R9: transport with TLS ≥ 1.2, system roots plus `registryCABundleFile`, the T042 dialer, `Proxy: nil`, no insecure option; redirect policy (max 3, HTTPS only, strip `Authorization` on host change); `ResolveTag` (HEAD), `GetManifest` (≤ 4 MiB), `GetBlob` (≤ 1 MiB, `io.LimitReader`), `Referrers` (≤ 50 considered); digest check on every fetched object; a global outbound concurrency semaphore; all errors through T041. Tests in `PLUGIN/registry/client_test.go` against `registrytest`
- [ ] T045 [US1] Implement registry authentication in `PLUGIN/registry/auth.go` per R9 "Token auth": basic and bearer challenge handling; credentials are sent to a token realm only when its host equals the registry host or the pair is in `tokenServices` (built-in `docker.io → auth.docker.io`), otherwise the token request is anonymous; the realm host passes the T042 guard. Tests in `PLUGIN/registry/auth_test.go` including a hostile realm
- [ ] T046 [US1] Implement signature discovery in `PLUGIN/registry/discovery.go`: `Signatures(ctx, ref, digest)` returning raw candidates from OCI referrers (Sigstore bundle media type) and from the `sha256-<hex>.sig` tag layout, capped at 20, `LimitExceeded` beyond the cap, "none found" distinguished from unavailability (R3, R9). Tests in `PLUGIN/registry/discovery_test.go`
- [ ] T047 [P] [US1] Implement raw signature verification in `PLUGIN/verify/keys.go` for the algorithms in R3 (ECDSA P-256/384/521, Ed25519, RSA PKCS#1 v1.5 and PSS, SHA-2) over `crypto.PublicKey` values from `trust.KeySet`. Tests in `PLUGIN/verify/keys_test.go` with a positive and a tampered case per algorithm
- [ ] T048 [P] [US1] Implement cosign simple-signing parsing in `PLUGIN/verify/simplesigning.go`: size-bounded strict JSON decode of the payload and extraction of `critical.image.docker-manifest-digest`; a signature counts only if that digest equals the digest being verified (FR-018, US1-6). Tests in `PLUGIN/verify/simplesigning_test.go`, plus `FuzzParseSimpleSigning`
- [ ] T049 [P] [US1] Implement Sigstore bundle parsing in `PLUGIN/verify/bundle.go` for media type `application/vnd.dev.sigstore.bundle.v0.3+json`: size-bounded strict decode into message-signature or DSSE content, verification material (public-key hint or certificate) and transparency-log entries; this task verifies the message-signature form against keys only. Tests in `PLUGIN/verify/bundle_test.go`, plus `FuzzParseBundle` (the target quickstart.md runs)
- [ ] T050 [US1] Implement the key-based verifier in `PLUGIN/verify/keyed.go` and the composing `New(...) Verifier` in `PLUGIN/verify/verifier.go`: fetch candidates (T046), pass when at least one verifies under one key of the effective trust and is bound to the digest (FR-018); reasons `SignatureNotFound` (none found), `SignatureInvalid` (found, none verifies for this digest); requests whose trust is keyless or that carry attestation requirements return `Failed` / `TrustUnavailable` with detail "not supported by this build" until T059 / T071 replace that branch — never `Verified`. Tests in `PLUGIN/verify/keyed_test.go` including a signature for image A attached to image B
- [ ] T051 [US1] Implement effective trust for inline keys in `PLUGIN/trust/trust.go` per DM "Effective trust": `Resolve(policy, binding, namespace)` returning a `KeySet` and its content digest for `spec.trust.publicKeys`; `keysFromParams` and `keyless` return an empty trust with reason `TrustUnavailable` until T067 / T074; empty trust is always a failure, never "nothing to check" (FR-019). Tests in `PLUGIN/trust/trust_test.go`
- [ ] T052 [US1] Complete the decision flow in `PLUGIN/admission.go` per DM "Decision flow for one (pair, image)": replace `verify.FailClosed` with the real verifier built from configuration; implement DM `ImageVerificationPolicy.spec.tagPolicy` at evaluation (`Reject` ⇒ `TagNotAllowed`; `ResolveAtAdmission` ⇒ resolve once per request per reference, set `byTag`, emit the by-tag warning from `contracts/admission-behavior.md`); resolve effective trust (T051); verify in-scope images concurrently under the single request deadline (R10); the verified digest is the one reported (FR-017); `Unavailable` outcomes deny under `Enforce` (fail-open is T081). Extend `PLUGIN/admission_test.go` for tag handling and the deadline with a slow fake verifier

**Checkpoint**: US1 works end to end: quickstart.md §2 steps 1–3 behave as tabulated. This is the MVP

---

## Phase 4: User Story 2 - Operator requires attestations with content rules (Priority: P2)

**Goal**: A policy can require attestations of a given type, signed by a trusted identity, bound to the image, and satisfying a CEL rule (spec.md US2; FR-023, FR-024, FR-026)

**Independent Test**: `make test-integration WHAT=./test/integration/imageverification GOFLAGS="-v -run TestAttestations"` — only the image with a trusted, image-bound, rule-satisfying attestation is admitted; a malformed rule is rejected at write time

### Tests for User Story 2

- [ ] T053 [P] [US2] Integration test `TestAttestations` in `ITEST/attestations_test.go` covering spec.md US2 acceptance scenarios 1–5 with key-based trust: matching trusted attestation admitted; none ⇒ `AttestationMissing` naming the predicate type; untrusted signer with matching content ⇒ `AttestationMissing`; trusted attestation for another image ⇒ `AttestationMissing`; rule false ⇒ `AttestationRuleFailed` with the policy `message`; rule referencing an absent field ⇒ `AttestationRuleError`; malformed rule rejected on create with a position in the message

### Implementation for User Story 2

- [ ] T054 [P] [US2] Implement DSSE envelope and in-toto Statement v1 parsing in `PLUGIN/verify/dsse.go`: size-bounded strict decode, PAE construction, payload type `application/vnd.in-toto+json`, statement `_type`, `subject[].digest`, `predicateType`, `predicate` kept as raw JSON until trust and binding checks pass (R3). Tests in `PLUGIN/verify/dsse_test.go`, plus `FuzzParseDSSE`
- [ ] T055 [P] [US2] Add attestation discovery in new file `PLUGIN/registry/attestations.go`: `Attestations(ctx, ref, digest)` from OCI referrers (bundle with DSSE content) and the `sha256-<hex>.att` tag layout, capped at 20, same error rules as T046. Tests in `PLUGIN/registry/attestations_test.go`
- [ ] T056 [P] [US2] Implement CEL rules in `PLUGIN/rules/rules.go` per R11: `Compile(expr, envMode)` using `k8s.io/apiserver/pkg/cel/environment` (`NewExpressions` for write-time, `StoredExpressions` for runtime) with variables `attestation` (`predicateType`, `predicate` as dynamic data) and `image` (`reference`, `repository`, `digest`), requiring a `bool` result and returning position-bearing errors; `Evaluate(ctx, program, input, budget)` with `celconfig.PerCallLimit` and a caller-supplied shared budget; an evaluation error is returned as an error class (never as true). The package must not import `pkg/apis/policy`. Tests in `PLUGIN/rules/rules_test.go`
- [ ] T057 [US2] Complete DM `AttestationRequirement.rule` in `pkg/apis/policy/validation/imageverification.go`: compile each rule with `rules.Compile` (write-time environment) and report failures on `spec.attestations[i].rule` in the message shape from `contracts/api-resources.md`; on update, compile unchanged rules with the stored-expression environment so existing objects stay writable. Add cases to `pkg/apis/policy/validation/imageverification_test.go`
- [ ] T058 [US2] Implement attestation verification in `PLUGIN/verify/attestation.go`: for each candidate, verify the DSSE signature under the same effective trust as signatures and require the verified image digest among the statement subjects; candidates failing either check are dropped before their predicate is decoded (FR-023). Tests in `PLUGIN/verify/attestation_test.go` for untrusted-signer and wrong-subject cases
- [ ] T059 [US2] Wire attestation requirements into the verifier in `PLUGIN/verify/verifier.go` (replacing the T050 "not supported" branch for attestations): after signature verification passes, for each `AttestationRequirement` in order, select qualifying attestations by `predicateType`, evaluate the compiled rule with one shared CEL budget per (policy, image), pass if any satisfies it; reasons `AttestationMissing`, `AttestationRuleFailed`, `AttestationRuleError`, with `detail` naming the requirement and, for rule failures, the policy `message` (DM `AttestationRequirement.message`); budget exhaustion is `LimitExceeded`. Compiled programs are cached per policy UID+generation in `PLUGIN/admission.go`. Tests in `PLUGIN/verify/verifier_test.go`

**Checkpoint**: US1 and US2 both pass their integration tests

---

## Phase 5: User Story 3 - Security engineer stages a policy from warn to enforce (Priority: P3)

**Goal**: `Warn` and `Audit` actions admit while reporting, switching to `Enforce` takes effect on the next request, and decisions are countable (spec.md US3; FR-045, FR-046, FR-049)

**Independent Test**: `make test-integration WHAT=./test/integration/imageverification GOFLAGS="-v -run TestWarnAuditModes"` — a failing Pod is admitted with a warning under `Warn`, silently with an annotation under `Audit`, and denied immediately after the policy is switched to `Enforce`

### Tests for User Story 3

- [ ] T060 [P] [US3] Integration test `TestWarnAuditModes` in `ITEST/modes_test.go` covering spec.md US3 acceptance scenarios 1–4: warning header text and per-request de-duplication (two containers, same image); `Audit` produces the annotation and no warning; `[Warn, Audit]` and `[Enforce, Audit]`; policy update Warn → Enforce denies the very next request; two policies with different actions on one Pod (most restrictive wins); `/metrics` exposes `apiserver_image_verification_decisions_total` with the `policy`, `action`, `result` labels and `apiserver_image_verification_duration_seconds`

### Implementation for User Story 3

- [ ] T061 [US3] Complete the action mapping in `PLUGIN/admission.go` per DM "Request outcome" and `ImageVerificationPolicy.spec.validationActions`: failing pair under `Warn` ⇒ admit and emit one warning per unique (policy, image, reason) with the `image verification (warn): ` prefix; under `Audit` only ⇒ admit with annotation only; annotation `outcome` values `Admitted` / `Denied` / `AdmittedWithWarnings`; `actions` recorded per evaluation; when several pairs fail, deny if any failing pair enforces. Extend `PLUGIN/admission_test.go`
- [ ] T062 [US3] Record metrics from `PLUGIN/admission.go` using the T028 helpers: one `decisions_total` increment per (pair, image) with the lower-case action and result labels from `contracts/admission-behavior.md`, and `duration_seconds` around each uncached verification; call `metrics.Register()` from `Register`. Assert with `component-base/metrics/testutil` in `PLUGIN/admission_test.go`

**Checkpoint**: Policies can be staged safely; US1–US3 pass

---

## Phase 6: User Story 4 - Operator verifies keyless signatures by build identity (Priority: P4)

**Goal**: Keyless policies pass only signatures whose certificate chains to the resolved trust root, is in the transparency log, and matches one identity entry's issuer and subject together (spec.md US4; FR-020–022)

**Independent Test**: `make test-integration WHAT=./test/integration/imageverification GOFLAGS="-v -run TestKeyless"` — only the image signed by the expected {issuer, subject} is admitted

### Tests for User Story 4

- [ ] T063 [P] [US4] Add a test certificate authority and transparency log to `PLUGIN/registry/registrytest/keyless.go`: issue short-lived leaf certificates with the Fulcio issuer extension and a URI/e-mail SAN, produce Rekor v1 entries with a signed entry timestamp and with an inclusion proof + signed checkpoint, optional SCTs, and export the matching trust root both as a `ClusterImageTrustBundle` spec and as a `trusted_root.json` file
- [ ] T064 [P] [US4] Integration test `TestKeyless` in `ITEST/keyless_test.go` covering spec.md US4 acceptance scenarios 1–5: expected identity admitted; issuer I1 with subject matching only S2 ⇒ `IdentityMismatch`; the two look-alike subjects from scenario 3 ⇒ `IdentityMismatch`; policy without `trustRootRef` uses `defaultTrustRootFile`; no trust root configured ⇒ `TrustUnavailable` even with `failurePolicy: Ignore`; certificate not in the log, or integrated time outside certificate validity ⇒ `SignatureInvalid`; policy with missing issuer or match-all subject rejected on create

### Implementation for User Story 4

- [ ] T065 [P] [US4] Implement identity matching in `PLUGIN/trust/identity.go` per DM `Identity.issuer` and `Identity.subject`: `ValidateIssuer`, `CompileSubject` (rejecting the match-all forms) and `Matches(issuer, subject)` that tests both against the same entry; then complete those two fields in `pkg/apis/policy/validation/imageverification.go` by calling them, with the messages from `contracts/api-resources.md`. Tests in `PLUGIN/trust/identity_test.go` (including spec.md US4 scenario 3 inputs) and new cases in `pkg/apis/policy/validation/imageverification_test.go`
- [ ] T066 [P] [US4] Implement trust roots in `PLUGIN/trust/root.go` per R4: a `Root` (CAs, transparency-log keys, CT-log keys, each with a validity window; log ID derived from the key) with a content digest; `RootFromBundle` reading DM `ClusterImageTrustBundle.spec.keylessTrustRoot.certificateAuthorities[]`, `.transparencyLogs[]`, `.ctLogs[]`; `RootFromFile` parsing a Sigstore `trusted_root.json`, re-read on change, keeping the last good content and logging when a new version fails to parse (`contracts/admission-configuration.md` `defaultTrustRootFile`). Nothing is embedded in the binary and nothing is fetched. Tests in `PLUGIN/trust/root_test.go`
- [ ] T067 [US4] Resolve keyless effective trust in `PLUGIN/trust/trust.go` (replacing the T051 placeholder): identity entries plus the root named by DM `ImageVerificationPolicy.spec.trust.keyless.trustRootRef.name`, or the instance default when unset; a missing target, a target without `keylessTrustRoot`, or no default ⇒ `TrustUnavailable` (DM "Cross-object validation"); the trust digest covers identities and root content. Extend `PLUGIN/trust/trust_test.go`
- [ ] T068 [P] [US4] Implement certificate checks in `PLUGIN/verify/keyless.go` per R3: chain to a CA of the root that was valid at signing time, code-signing usage, Fulcio issuer extension `1.3.6.1.4.1.57264.1.8` with fallback to `.1.1`, subject from the URI or e-mail SAN, and identity matching through `trust.Matches`. Tests in `PLUGIN/verify/keyless_test.go`
- [ ] T069 [P] [US4] Implement offline Rekor v1 evidence verification in `PLUGIN/verify/tlog.go` per R3: signed entry timestamp, or inclusion proof against a signed checkpoint, under a log key of the root valid at the integrated time; the entry body must bind this signature, this certificate and this payload hash; integrated time inside the certificate's validity. Tests in `PLUGIN/verify/tlog_test.go` with a negative case per binding, plus `FuzzParseTlogEntry`
- [ ] T070 [P] [US4] Implement embedded SCT verification in `PLUGIN/verify/sct.go`: when the root lists CT log keys, at least one embedded SCT must verify under one of them; when it lists none, SCTs are not required. Tests in `PLUGIN/verify/sct_test.go`
- [ ] T071 [US4] Wire keyless into the verifier in `PLUGIN/verify/verifier.go` (replacing the T050 "not supported" branch for keyless trust): for bundle and `.sig` candidates carrying a certificate, apply T068–T070 and the digest binding; reasons `SignatureNotFound` (no candidates), `SignatureInvalid` (none cryptographically valid and logged), `IdentityMismatch` (valid signatures, none from a trusted identity); when attestation support (T058) is present, DSSE attestations are verified under keyless trust by the same path. Tests in `PLUGIN/verify/keyless_verifier_test.go`

**Checkpoint**: Key-based and keyless policies both work; US1–US4 pass

---

## Phase 7: User Story 5 - Namespace owner brings their own trusted keys (Priority: P5)

**Goal**: Where a policy permits it, a namespace owner binds the policy in their namespace to their own keys and rotates them, without being able to weaken operator-mandated pairs or affect other namespaces (spec.md US5; FR-027–030, SC-002, SC-004)

**Independent Test**: `make test-integration WHAT=./test/integration/imageverification GOFLAGS="-v -run TestNamespaceTrust"` — Pods in namespace A verify against A's keys, namespace B is unaffected, and no namespace-level action relaxes an operator pair

### Tests for User Story 5

- [ ] T072 [P] [US5] Integration test `TestNamespaceTrust` in `ITEST/namespace_trust_test.go` covering spec.md US5 acceptance scenarios 1–8 and SC-002, acting as RBAC-limited users: namespace `admin` creates binding + `TrustBundle` and gets verification against their keys; `edit` cannot write `trustbundles` or bindings; namespace B unaffected; operator pair P1 and owner pair P2 both required; binding with `paramRef` to a `namespaceTrust: Forbidden` policy rejected on write, and (created while the policy was absent) skipped with a warning at evaluation; a namespaced binding cannot express another namespace's parameter (no field) and the author must hold `get` on the referenced object; key rotation rejects an old-key image on the next request; `TrustBundle` with keyless fields rejected by the API schema; ConfigMap parameter works, draws the write warning, and an unparsable entry fails verification; missing parameter follows `paramNotFoundAction` (both values); cluster binding with a namespaced `paramRef` and no namespace resolves in the Pod's namespace; binding to a missing policy is accepted with a warning and has no effect

### Implementation for User Story 5

- [ ] T073 [P] [US5] Implement ConfigMap parameter parsing in `PLUGIN/trust/configmap.go` per DM "ConfigMap as parameter": every `data` value through `trust.ParsePublicKeys`; no entries, any `binaryData`, or any value that fails to parse ⇒ no usable trust. Tests in `PLUGIN/trust/configmap_test.go`
- [ ] T074 [US5] Resolve parameter-supplied trust in `PLUGIN/trust/trust.go` (replacing the T051 placeholder for `keysFromParams`): read the object named by DM `ClusterImageVerificationPolicyBinding.spec.paramRef.kind` / `.name` / `.namespace` (namespaced kinds: named namespace, else the Pod's namespace) or `ImageVerificationPolicyBinding.spec.paramRef.kind` / `.name` (namespaced kinds: the binding's namespace only); keys from `ClusterImageTrustBundle.spec.publicKeys`, `TrustBundle.spec.publicKeys` or the ConfigMap (T073); missing object ⇒ apply `spec.paramNotFoundAction` of the binding kind in use; enforce the first two rows of DM "Cross-object validation" at every evaluation (`BindingNotPermitted` for a cluster binding; skip-with-warning for a namespaced binding; `keysFromParams` with no `paramRef` ⇒ `TrustUnavailable`); the trust digest is over key content, not `resourceVersion` (R8). Add a ConfigMap lister through the plugin's informer factory in `PLUGIN/admission.go`. Extend `PLUGIN/trust/trust_test.go`
- [ ] T075 [US5] Implement write-time cross-object checks for the cluster binding in `pkg/registry/policy/clusterimageverificationpolicybinding/authz.go` and call them from its `strategy.go`, following `pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz.go`: rows 1–4 and 7 of DM "Cross-object validation" (namespaced param kind needs `namespaceTrust: Allowed`; `paramRef` ⇔ `keysFromParams`; requesting user must be authorized to `get` the referenced object — when `spec.paramRef.namespace` is unset for a namespaced kind, check across namespaces; missing policy ⇒ accept with warning; ConfigMap ⇒ warning), with messages from `contracts/api-resources.md`. Tests in `pkg/registry/policy/clusterimageverificationpolicybinding/authz_test.go`
- [ ] T076 [P] [US5] Implement the same checks for the namespaced binding in `pkg/registry/policy/imageverificationpolicybinding/authz.go` and its `strategy.go`: the `get` check is always in the binding's own namespace for namespaced kinds and cluster-scoped for `ClusterImageTrustBundle` (FR-029). Tests in `pkg/registry/policy/imageverificationpolicybinding/authz_test.go`
- [ ] T077 [US5] Add namespaced-binding pair selection to `PLUGIN/admission.go` per DM "Relationships": `ImageVerificationPolicyBinding` objects in the Pod's namespace whose DM `ImageVerificationPolicyBinding.spec.podSelector` matches, still bounded by the policy's namespace scope and control-plane rule; binding recorded as `<namespace>/<name>`; a skipped ineffective binding emits the `binding "ns/name" has no effect: <why>` warning and is listed in the annotation; namespaced pairs are added to, never substituted for, cluster pairs (FR-011, FR-030a). Extend `PLUGIN/admission_test.go` with a case proving an owner pair that passes cannot rescue a failing operator pair

**Checkpoint**: Self-service works and the SC-002 abuse cases fail; US1–US5 pass

---

## Phase 8: User Story 6 - Cluster stays responsive when a registry misbehaves (Priority: P6)

**Goal**: Repeat verifications are served from a correctly-keyed cache, every request is answered within the time limit, and fail-open is explicit, narrow, audited and counted (spec.md US6; FR-038–044, FR-048)

**Independent Test**: `make test-integration WHAT=./test/integration/imageverification GOFLAGS="-v -run TestAvailability"` — the second admission of an image makes no signature request; with the registry down, decisions return within the limit and follow `failurePolicy`

### Tests for User Story 6

- [ ] T078 [P] [US6] Integration test `TestAvailability` in `ITEST/availability_test.go` covering spec.md US6 acceptance scenarios 1–5 using `registrytest` request counters and fault injection: cache hit makes zero registry requests; policy spec change and inline key change each bypass the cache on the next request; outage under `Fail` ⇒ denied with `RegistryUnavailable` or `Timeout`; outage under `Ignore` ⇒ admitted, annotation `AdmittedFailOpen` with `failOpen: true`, `apiserver_image_verification_fail_open_total` incremented, nothing cached (next request contacts the registry again); 401 and 404 under `Ignore` ⇒ denied; during the outage, out-of-scope Pods, label-only updates and deletes succeed promptly; a hanging registry with many images and two policies answers within `verificationTimeout` + 1s (SC-006); a private image verified with namespace A's pull secret is not served from cache to namespace B (FR-040)

### Implementation for User Story 6

- [ ] T079 [US6] Implement the result cache in `PLUGIN/cache.go` per DM "Cache entry" and R8: `LRUExpireCache` with a bounded entry count; key = SHA-256 over the DM `Cache entry` key components (policy UID, generation, effective-trust digest, canonical `host/repository`, image digest, credential scope); positive and negative TTLs as DM states; only `Verified` and definitive `Failed` stored; `cacheTTL: 0` disables; `singleflight` coalescing on the same key, with the shared verification running on a context detached from the first caller and bounded by `verificationTimeout`. Tests in `PLUGIN/cache_test.go`: one test per key component showing a change misses, unavailable results not stored, negative TTL bound, coalescing, and first-caller cancellation not failing the others
- [ ] T080 [US6] Use the cache from `PLUGIN/admission.go`: lookup after trust resolution and before any registry or Secret access; credential scope from `registry` `Scope()` (T043); tag → digest resolution is never cached; set DM `Verification decision.cached`; record `cache_requests_total{hit|miss}` via T028. Extend `PLUGIN/admission_test.go` to assert a hit calls neither the verifier nor the Secret getter
- [ ] T081 [US6] Implement DM `ImageVerificationPolicy.spec.failurePolicy` at evaluation in `PLUGIN/admission.go`: only `Timeout` and `RegistryUnavailable` consult it; under `Ignore` the image is admitted with DM `Verification decision.failOpen` true, annotation outcome `AdmittedFailOpen`, `fail_open_total{policy}` incremented, and no cache write; every definitive reason remains a failure under either value (FR-043). Images still in flight when the request deadline fires get `Timeout`. Extend `PLUGIN/admission_test.go` with one case per reason class

**Checkpoint**: All six user stories pass independently

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature checks and the documentation the spec requires

- [ ] T082 [P] Integration test `TestFeatureGateOff` in `ITEST/featuregate_test.go` for FR-051: with objects stored while the gate was on, restart with the gate off against the same etcd; the five resources are not served, a Pod with an unsigned in-scope image is created, `registrytest` sees zero requests, and no `image-verification.k8s.io/decision` annotation is written
- [ ] T083 [P] Write the Alpha limitations into the package comment of `PLUGIN/doc.go`: Pods only; API-server-side only (static Pods and running Pods not covered); Rekor v1 evidence and in-toto Statement v1 only; no proxy or egress-selector support; no zero-configuration public-good trust root; private address ranges are not blocked unless listed in `additionalDeniedCIDRs`; ConfigMap parameters are writable by `edit`; per-API-server cache. Source: plan.md "Open Items for Review" and R16
- [ ] T084 [P] Add interoperability vectors under `PLUGIN/verify/testdata/` with `PLUGIN/verify/testdata/README.md` recording the exact `cosign` commands and version that produced them (key-signed `.sig`, key-signed bundle, DSSE attestation, keyless bundle with Rekor v1 evidence), and a test `TestCosignVectors` in `PLUGIN/verify/vectors_test.go` that verifies each and a tampered copy of each. If `cosign` is not available where this task runs, do not hand-craft files that claim to come from it: leave the task unchecked and report that the vectors are still owed
- [ ] T085 [P] Secret-hygiene test in `PLUGIN/registry/hygiene_test.go` for FR-034/FR-035: drive a verification with a distinctive password, token and registry response body through success, denial, warning and fail-open paths, capture klog output, the audit annotation, warnings, error strings and metric label values, and assert none contains the password, token or body text
- [ ] T086 [P] Benchmark `BenchmarkCachedDecision` in `PLUGIN/admission_bench_test.go` for SC-005: one Pod, three in-scope images, two pairs, all cache hits; report ns/op and assert zero verifier calls
- [ ] T087 Run `make update`, then `make verify WHAT="codegen openapi-spec vendor featuregates boilerplate import-aliases golangci-lint"`; fix sources (never generated output) until clean. Confirm `git status` shows no change to `go.mod`, `go.sum`, `go.work` or `vendor/modules.txt` beyond what `hack/update-vendor.sh` writes for the new `k8s.io/api/policy/v1alpha1` package, and that no new module appears
- [ ] T088 Run the full automated validation in quickstart.md §1 (`make test` for the three package trees, the `FuzzParseBundle` smoke run, `make test-integration WHAT=./test/integration/imageverification`) and `make test-integration WHAT=./test/integration/etcd`; report the actual results, including any failure, in the implementation summary
- [ ] T089 Walk quickstart.md §2 on `hack/local-up-cluster.sh` if `cosign` and a pushable HTTPS registry are available, and record which rows of the step 3 table were observed; if they are not available, say so rather than marking the walk-through done

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks every user story
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1 (needs the registry client, signature verification and the composed verifier)
- **US3 (Phase 5)**: depends on Foundational for the code; its integration test needs US1 to produce real failures
- **US4 (Phase 6)**: depends on US1 (registry client, bundle parsing, verifier). Independent of US2; T071 covers attestations only if US2 is present
- **US5 (Phase 7)**: depends on US1. Independent of US2–US4
- **US6 (Phase 8)**: depends on US1. Independent of US2–US5; parameter-change cache invalidation (spec.md US5 scenarios 3 and 7) is asserted in T072 and needs US6 to be meaningful
- **Polish (Phase 9)**: T082, T083, T085 after US1; T086 after US6; T084 after US2 and US4; T087–T089 last

### User Story Dependencies

```text
Setup ─▶ Foundational ─▶ US1 ─┬─▶ US2 ─┐
                              ├─▶ US3 ─┤
                              ├─▶ US4 ─┼─▶ Polish
                              ├─▶ US5 ─┤
                              └─▶ US6 ─┘
```

US1 is the base slice because every other story verifies something and only US1 builds the path to a registry. After US1, US2–US6 do not depend on one another; where two of them touch the same file (`PLUGIN/admission.go`, `PLUGIN/verify/verifier.go`, `PLUGIN/trust/trust.go`, `pkg/apis/policy/validation/imageverification.go`) the edits are in separate functions or branches but must be merged in sequence.

### Task-level dependencies worth knowing

- T004 → T005 → T006 → T007 → T011; T008 before T011
- T010, T012 → T013; T013 → T014 → T015 → T016 (same file)
- T011, T013–T015 → T017–T021 → T022 → T025, T037
- T029, T030 → T031 → T032 → T033 → T034
- T035 → T036 → every integration test
- T041, T042 → T044 → T045 → T046 → T050 → T052; T043 → T052; T047–T049 → T050; T051 → T052
- T054, T055, T056 → T058 → T059; T056 → T057
- T065, T066 → T067; T068–T070 → T071; T063 → T064
- T073 → T074 → T077; T075 and T076 need T022's authorizer wiring
- T079 → T080 → T081

### Within Each User Story

- Integration tests can be written first; they fail until the story's last implementation task lands
- Leaf packages (`reference`, `trust`, `verify`, `registry`, `rules`) before `admission.go` wiring
- Unit tests live in the same task as the code they cover

### Parallel Opportunities

- Phase 1: T002, T003 alongside T001
- Phase 2: T009, T010, T012 while types are being written; T017–T021 together; T023–T026, T028, T029, T035 together
- US1: T038–T040 together; T041–T043 together; T047–T049 together
- US2: T054–T056 together
- US4: T063–T066 together; T068–T070 together
- US5: T073 with T076
- After US1, one developer each on US2, US3, US4, US5, US6, coordinating the shared files listed above

---

## Parallel Example: User Story 1

```bash
# Integration tests for User Story 1:
Task: "Integration test TestEnforceKeyed in test/integration/imageverification/enforce_keyed_test.go"
Task: "Integration test TestOutboundGuard in test/integration/imageverification/outbound_test.go"
Task: "Integration test TestPodUnmodified in test/integration/imageverification/unmodified_test.go"

# Independent leaf packages for User Story 1:
Task: "Error classification in plugin/pkg/admission/imageverification/registry/errors.go"
Task: "Dial-time address guard in plugin/pkg/admission/imageverification/registry/guard.go"
Task: "Credential handling in plugin/pkg/admission/imageverification/registry/credentials.go"
Task: "Raw signature verification in plugin/pkg/admission/imageverification/verify/keys.go"
Task: "Simple-signing parsing in plugin/pkg/admission/imageverification/verify/simplesigning.go"
Task: "Sigstore bundle parsing in plugin/pkg/admission/imageverification/verify/bundle.go"
```

## Parallel Example: User Story 4

```bash
Task: "Identity matching in plugin/pkg/admission/imageverification/trust/identity.go"
Task: "Trust roots in plugin/pkg/admission/imageverification/trust/root.go"
Task: "Certificate checks in plugin/pkg/admission/imageverification/verify/keyless.go"
Task: "Rekor v1 evidence in plugin/pkg/admission/imageverification/verify/tlog.go"
Task: "Embedded SCT verification in plugin/pkg/admission/imageverification/verify/sct.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1: Setup
2. Phase 2: Foundational — API served, plugin fails closed
3. Phase 3: User Story 1
4. **STOP and VALIDATE**: `TestEnforceKeyed`, `TestOutboundGuard`, `TestPodUnmodified`; quickstart.md §2 steps 1–3
5. The MVP already includes the outbound guard, credential rules and bounds: they are not deferrable hardening, because US1 is the first slice that makes the API server dial hosts named in Pod specs

### Incremental Delivery

Each line is a reviewable slice matching plan.md "Reviewable slices":

1. Setup + Foundational API tasks (T001–T025, T037) → slice 1, no behaviour change
2. Foundational plugin tasks (T026–T036) → slice 2, fails closed
3. US1 → slice 3 (MVP); then US3 and US6, which plan.md groups with it
4. US2 → slice 4
5. US4 → slice 5
6. US5 → slice 6
7. Polish → slice 7

Before US6 lands, every verification contacts the registry and every unavailable outcome denies. Before US3 lands, `Warn`/`Audit` policies admit without client warnings. Both are safe directions.

### Parallel Team Strategy

1. Everyone on Setup + Foundational (API and plugin skeleton can be split between two people after T011)
2. US1 by two people: one on `registry/`, one on `verify/` + `trust/`, meeting at T050/T052
3. Then one person per story for US2–US6

---

## Notes

- [P] = different files, no dependency on an incomplete task
- Commit per task or logical group, one slice per pull request. `AGENTS.md`: no at-mentions, no issue-closing keywords and no `Co-authored-by:` in commit messages; disclose AI use in the pull request; review fixes are squashed into the commit they fix
- Stop at any checkpoint to validate a story on its own

### Decisions taken while generating tasks (nobody was available to ask)

1. **Tests are included.** The task template makes them optional; plan.md, research R15 and quickstart.md specify them, so they are tasks here.
2. **US1 is a prerequisite of US2–US6**, not a peer. The template prefers independent stories, but each later story needs the registry and verification path that US1 builds. Duplicating that path per story would be worse.
3. **Write-time validation imports three plugin leaf packages** (`reference`, `trust`, `rules`) from `pkg/apis/policy/validation`, so pattern, key, identity and CEL grammar each have one implementation shared by validation and enforcement. plan.md places compilation in those packages and validation in `pkg/apis/policy/validation` without saying how they meet. `pkg/apis/*` importing `plugin/pkg/*` has no precedent in this repository (only `pkg/registry` does it); if reviewers object, move the three leaf packages under `pkg/apis/policy/` unchanged. The leaf packages must not import `pkg/apis/policy`, which keeps the dependency one-way.
4. **Validation of `AttestationRequirement.rule` and `Identity.*` is completed in US2 and US4** (T057, T065) rather than in Foundational, so each story owns its write-time acceptance scenario. Until then the verifier refuses such policies at evaluation (T050), so an accepted-but-unchecked rule can never admit a Pod.
5. **File names beyond those in plan.md** (`verify/keyed.go`, `verify/dsse.go`, `verify/tlog.go`, `trust/identity.go`, `registry/registrytest/`, the per-story integration test files, and others) were chosen here to give every task a concrete path. They stay inside the packages plan.md defines.
6. **`pkg/kubeapiserver/default_storage_factory_builder.go` and `pkg/controlplane/instance.go` are touched** (T008) although plan.md's tree does not list them: the `policy` group's preferred storage version is `v1`, which lacks the new kinds, and alpha versions must be listed as disabled by default.
7. **Tests use an in-process signer** (T035) so the suite does not depend on the `cosign` binary; real `cosign` vectors are a separate task (T084) that must be reported as owed if the tool is unavailable.
8. **FR-031 documentation** is delivered as API field godoc (T004), which flows into the published OpenAPI and reference docs; the user-facing website lives in another repository and is out of scope here.
9. **`.specify/memory/constitution.md` is an unfilled template**, so `AGENTS.md` was used as the governing rule set, as plan.md did.
10. The open items in plan.md "Open Items for Review" and the nine PRD departures in spec.md remain unconfirmed; these tasks implement them as written.
