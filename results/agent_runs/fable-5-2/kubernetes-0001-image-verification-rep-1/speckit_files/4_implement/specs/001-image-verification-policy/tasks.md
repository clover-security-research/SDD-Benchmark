---

description: "Task list for implementing ImageVerificationPolicy (image signature & attestation verification at admission)"
---

# Tasks: Image Signature & Attestation Verification Policy (`ImageVerificationPolicy`)

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/, quickstart.md

**Tests**: Included. The spec gives every story an independent test and acceptance scenarios, plan.md/research.md R19 define the test strategy, quickstart.md names the integration test groups, and `AGENTS.md` requires relevant tests. Integration tests are written first in each story and must fail before the story's implementation lands. Unit tests are written with the package they cover (same task), and only where they map to an acceptance scenario or a bypass class (R19, "no trivial tests").

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

Kubernetes monorepo; all paths are relative to the repository root and follow the tree in plan.md ("Source Code"). Short names used below:

- `PLUGIN` = `plugin/pkg/admission/imageverification`
- `UTIL` = `pkg/util/imageverification`
- `ITEST` = `test/integration/apiserver/imageverification`
- `R<n>` = decision in `specs/001-image-verification-policy/research.md`
- `data-model.md` = `specs/001-image-verification-policy/data-model.md`; fields are cited as `Entity.field` and their rules are defined there, not restated here
- `contracts/…` = files under `specs/001-image-verification-policy/contracts/`

## Rules that apply to every task (from `AGENTS.md` and plan.md)

- Every new `.go` file starts with the license header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto`, `types_swagger_doc_generated.go`, generated clients/informers/listers/applyconfigurations, or anything under `api/openapi-spec`, `api/discovery`, `api/api-rules`. They change only through `make update` (T011, T023, T083).
- No new module dependencies (R7). Never run `go mod tidy`. If R7 is reversed, use `hack/pin-dependency.sh` + `hack/update-vendor.sh` only.
- Nothing under `staging/` imports `k8s.io/kubernetes`. `pkg/apis` never imports `plugin/`.
- Packages are lowercase, single word, matching their directory. Comments explain why, not what. Error messages are specific and actionable.
- The plugin never mutates any object (FR-014) and never puts credentials or parameter-object contents into messages, annotations, logs or metrics (FR-030).

## Decisions taken while generating tasks (nobody was available to ask)

- **Tests are included** (see above), integration-first per story.
- **Plugin configuration file moved from US6 to Foundational** (plan.md's suggested order puts it in step 7). The integration suite's registry listens on loopback, which the destination guard refuses unless `allowedDestinations` is configured, so every story's tests need the configuration API. Consumers of each configuration field are still wired in the story that needs them.
- **Leaf helpers (`UTIL/imageref`, `UTIL/trustmaterial`, `UTIL/expr`) are Foundational**, not US1/US3/US4, because write-time validation (FR-005) needs all three before any story starts.
- **Until US6 lands, an `unavailable` decision is always a violation**, even under `failurePolicy: Ignore`. This is the fail-closed interim; US6 adds the fail-open path.
- **Request scoping (new-image diff on update, subresources, mirror Pods) lands in US1** because it is one function with the create path; its outage-specific test is in US6 where the scenario lives.
- **`.specify/memory/constitution.md` is the unfilled template**; `AGENTS.md` rules are used as gates, as in plan.md.
- R4, R7, R8, R16 remain marked CONFIRM in research.md. Tasks implement them as decided there.

## Decisions taken while implementing (nobody was available to ask)

- **API group is `policy`, not `policy.k8s.io`** (T002, T003, T005–T017, every later task that names the group). The existing Kubernetes policy group is named `policy`; research.md's "repository fact" was wrong. A second group name inside `staging/src/k8s.io/api/policy/` also crashes informer-gen. The five kinds are therefore served as `policy/v1alpha1`: runtime-config is `policy/v1alpha1=true`, RBAC rules use `apiGroups: ["policy"]`, the exemption check is verb `exempt` on `imageverificationexemptions` in group `policy`, and the skip-annotation denial names API group `"policy"`. spec.md, plan.md and contracts/ still say `policy.k8s.io`; they were left for the steps that own them. Needs API review either way.
- **`+k8s:validation-gen=false` on `pkg/apis/policy/v1alpha1`** (T003, T008): validation is hand-written in `pkg/apis/policy/validation/`, as the tasks describe.
- **No direct import of `github.com/opencontainers/*`** (T022, T035): the modules are indirect dependencies only, so the registry client declares the few manifest/index fields it reads. `go.mod` and `vendor/` are unchanged by this feature.
- **Credential scope in the cache key** (T037, T066): the Pod's namespace when the Pod or its ServiceAccount references any pull secret, otherwise the shared scope. Decided from references alone, before any secret is read; a conservative superset of "a namespaced credential was used".
- **Gate on but `policy/v1alpha1` not served → plugin inert** (T020, T031): detected through discovery and re-checked periodically. The plugin runs a private informer factory for the five kinds so nothing is watched while the API is off.
- **Not-ready is 503 with `Retry-After: 1`**, not an admit (T020). Namespace exemption is decided only after the informers have synced, except for system namespaces, which need none.
- **Binding consistency at write time** (T060): a `paramRef` that the referenced policy cannot accept is a 422 (`spec.paramRef` Forbidden) from the admission plugin; a binding whose policy does not exist yet is admitted with a warning.
- **T051: Alpha accepts the Rekor v1 signed entry timestamp only.** Rekor v2 checkpoints and RFC 3161 timestamps are reported as `NoTransparencyEvidence`. Recorded in research.md "R7 addendum"; flagged for dependency review.
- **Test vectors** (T033, T046): the key-signed vectors under `verify/testdata/` were produced by cosign v3.1.7 and one bundle comes from the public-good instance; keyless paths are otherwise exercised with the in-tree test CA and test log from `testing/`.
- **`edit` gets read access through aggregation from `view`** (T016); no rule was added to `edit` itself.
- **Audit `warned`** mirrors the `Warn` validation action on a violation. A fail-open admission is identified by `failOpen: true` and always carries a warning; `warned` stays false there.
- **T083**: `hack/update-codegen.sh`, `hack/update-featuregates.sh` and `hack/update-openapi-spec.sh` were run rather than all of `make update`. Nothing was committed (the implement step leaves changes in the working tree).
- **T084**: ran `hack/verify-featuregates.sh`, gofmt, boilerplate, import-boss, import-aliases, api-groups and `hack/verify-golangci-lint.sh -r HEAD`. The only boilerplate findings are Spec Kit's own scripts under `.specify/`, which are not part of the change. Full `make verify` was not run and is still owed before review.
- **T085**: quickstart section 4 (manual, needs `cosign` and a reachable registry) was not run. State this in the PR description.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: The feature gate and the empty API-version packages everything else hangs off

- [X] T001 Add feature gate `ImageVerificationPolicy` (Alpha, default false, version 1.38) with its versioned spec in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`, then run `hack/update-featuregates.sh` so `test/compatibility_lifecycle/reference/versioned_feature_list.yaml` is regenerated (R17, contracts/apiserver-configuration.md "Feature gate")
- [X] T002 [P] Create the external API package `staging/src/k8s.io/api/policy/v1alpha1/` with `doc.go` (codegen tags modelled on `staging/src/k8s.io/api/policy/v1beta1/doc.go`, group `policy.k8s.io`) and `register.go` (SchemeGroupVersion `policy.k8s.io/v1alpha1`, `AddToScheme`; known types are added in T005)
- [X] T003 [P] Create the internal-version package `pkg/apis/policy/v1alpha1/` with `doc.go` (conversion-gen/defaulter-gen tags modelled on `pkg/apis/policy/v1beta1/doc.go`) and `register.go`; add the `policyv1alpha1` alias to `hack/.import-aliases` and `policy.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, write-time validation, storage, serving, plugin configuration, an inert plugin, and the test harness. Nothing in any user story can be built or tested without these.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### Leaf helpers shared by validation and the plugin

- [X] T004 [P] Implement image reference normalisation and repository patterns in `pkg/util/imageverification/imageref/imageref.go` with table tests in `imageref_test.go`: canonical form and pattern grammar per R9 and FR-009; the pattern rules are those of data-model.md `ImageVerificationPolicy.spec.matchImages`; expose `Parse` (returns data-model.md "Image under evaluation" fields `canonical reference`, `registry host`, `repository`, `tag?`, `digest?`), `ParsePattern` and `Pattern.Matches`. Tests must cover the spec's "equivalent spellings" edge case and anchoring (no substring match)
- [X] T005 [P] Implement trust-material parsing and matching in `pkg/util/imageverification/trustmaterial/` (`keys.go`, `identities.go`, `certificates.go`, tests beside each): PEM public keys per data-model.md `ImageVerificationPolicy.spec.trust.keys.publicKeys`; `{issuer, subject}` validation and compiled matchers per data-model.md `ImageVerificationPolicy.spec.trust.keyless.identities` (FR-017: issuer exact, subject anchored and case-sensitive, matched as a pair); CA chains per data-model.md `ClusterImageTrustBundle.spec.trustRoot.certificateAuthorities`; log keys per data-model.md `ClusterImageTrustBundle.spec.trustRoot.transparencyLogs`; `https` URL check (no userinfo) reused by all URL fields
- [X] T006 [P] Implement the attestation expression environment in `pkg/util/imageverification/expr/expr.go` with tests in `expr_test.go`: CEL environment from `k8s.io/apiserver/pkg/cel/environment` with the variables and return type of data-model.md `ImageVerificationPolicy.spec.attestations` (R13); `Compile(expression)` returning a reusable program plus a field-level error suitable for write-time rejection (FR-005); strict cost estimation for new expressions

### API types, defaults, validation

- [X] T007 Define the five external kinds and their list types in `staging/src/k8s.io/api/policy/v1alpha1/types.go` exactly as shown in contracts/api-resources.md, with field docs, JSON/protobuf tags, `+genclient` (and `+genclient:nonNamespaced` on cluster-scoped kinds), `+k8s:prerelease-lifecycle-gen:introduced=1.38`, and register them in `staging/src/k8s.io/api/policy/v1alpha1/register.go`. Fields per data-model.md: `ImageVerificationPolicy.spec.matchImages`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.keys.publicKeys`, `ImageVerificationPolicy.spec.trust.keyless.identities`, `ImageVerificationPolicy.spec.trust.keyless.trustRootRef`, `ImageVerificationPolicy.spec.trust.keyless.allowParamIdentities`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.matchConstraints`, `ImageVerificationPolicy.spec.paramKind`; `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources` (this type has no namespace selector field), `ImageVerificationPolicyBinding.spec.paramRef`; `ClusterImageVerificationPolicyBinding.spec.policyName`, `ClusterImageVerificationPolicyBinding.spec.matchResources`, `ClusterImageVerificationPolicyBinding.spec.paramRef`; `TrustBundle.spec.publicKeys`, `TrustBundle.spec.identities` (this type has no endpoint or certificate fields, R4); `ClusterImageTrustBundle.spec.publicKeys`, `ClusterImageTrustBundle.spec.identities`, `ClusterImageTrustBundle.spec.trustRoot`, `ClusterImageTrustBundle.spec.trustRoot.certificateAuthorities`, `ClusterImageTrustBundle.spec.trustRoot.transparencyLogs`, `ClusterImageTrustBundle.spec.trustRoot.metadataMirrorURL`. No status on any kind
- [X] T008 Mirror the five kinds as internal types in `pkg/apis/policy/types.go` and add them to `pkg/apis/policy/register.go` (depends on T007)
- [X] T009 Add defaulting in `pkg/apis/policy/v1alpha1/defaults.go` for the defaults stated in data-model.md `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicyBinding.spec.paramRef` and `ClusterImageVerificationPolicyBinding.spec.paramRef` (`parameterNotFoundAction`); register the version in `pkg/apis/policy/install/install.go` (v1alpha1 after v1 and v1beta1 in the priority order); add fuzzer funcs that keep unions and enums valid in `pkg/apis/policy/fuzzer/fuzzer.go`
- [X] T010 Add `policy.k8s.io/v1alpha1` to the kubectl scheme in `staging/src/k8s.io/kubectl/pkg/scheme/install.go` and to any API round-trip/defaulting coverage lists that enumerate group-versions under `pkg/api/testing/` (find them by grepping for `policy/v1beta1`)
- [X] T011 Run `make update` to generate deepcopy, conversion, defaults, protobuf, swagger docs, OpenAPI, applyconfigurations, typed clients, informers and listers for `policy.k8s.io/v1alpha1`; fix type/tag problems in T007–T009 (never in generated output) until a second run produces no diff and `make test WHAT=./pkg/api/testing` passes
- [X] T012 [P] Implement `ValidateImageVerificationPolicy` / `...Update` in `pkg/apis/policy/validation/imageverificationpolicy.go` with table tests in `imageverificationpolicy_test.go`, using `UTIL/imageref`, `UTIL/trustmaterial` and `UTIL/expr`. Enforce the rules of data-model.md `ImageVerificationPolicy.spec.matchImages`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.keys.publicKeys`, `ImageVerificationPolicy.spec.trust.keyless.identities`, `ImageVerificationPolicy.spec.trust.keyless.trustRootRef`, `ImageVerificationPolicy.spec.trust.keyless.allowParamIdentities`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.matchConstraints`, `ImageVerificationPolicy.spec.paramKind`. Every FR-005 rejection returns a field path and a specific message; tests cover each FR-005 case and US3-4, US4-4
- [X] T013 [P] Implement validation for both binding kinds in `pkg/apis/policy/validation/imageverificationbinding.go` with table tests in `imageverificationbinding_test.go`: data-model.md `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources`, `ImageVerificationPolicyBinding.spec.paramRef` (FR-025, US5-4: the own-namespace rule is a write-time rejection naming both namespaces), `ClusterImageVerificationPolicyBinding.spec.policyName`, `ClusterImageVerificationPolicyBinding.spec.matchResources`, `ClusterImageVerificationPolicyBinding.spec.paramRef`. Task-specific narrowing: for the cluster binding the "namespace must be empty for a cluster-scoped paramKind" rule cannot be checked here (needs the policy) and is left to T064
- [X] T014 [P] Implement validation for both bundle kinds in `pkg/apis/policy/validation/imagetrustbundle.go` with table tests in `imagetrustbundle_test.go`: data-model.md `TrustBundle.spec.publicKeys`, `TrustBundle.spec.identities` and the kind's "at least one list non-empty" rule; `ClusterImageTrustBundle.spec.publicKeys`, `ClusterImageTrustBundle.spec.identities`, `ClusterImageTrustBundle.spec.trustRoot`, `ClusterImageTrustBundle.spec.trustRoot.certificateAuthorities`, `ClusterImageTrustBundle.spec.trustRoot.transparencyLogs`, `ClusterImageTrustBundle.spec.trustRoot.metadataMirrorURL` and the kind's "at least one of" rule

### Storage and serving

- [X] T015 [P] Add registry strategy and storage for `ImageVerificationPolicy` in `pkg/registry/policy/imageverificationpolicy/strategy.go` and `pkg/registry/policy/imageverificationpolicy/storage/storage.go` (cluster-scoped, generation bumped on spec change, short name `ivp`, no status), with `storage/storage_test.go` using the generic registry tester
- [X] T016 [P] Add registry strategy and storage for `ImageVerificationPolicyBinding` in `pkg/registry/policy/imageverificationpolicybinding/strategy.go` and `pkg/registry/policy/imageverificationpolicybinding/storage/storage.go` (namespaced, generation bumped on spec change, short name `ivpb`), with `storage/storage_test.go`
- [X] T017 [P] Add registry strategy and storage for `ClusterImageVerificationPolicyBinding` in `pkg/registry/policy/clusterimageverificationpolicybinding/strategy.go` and `pkg/registry/policy/clusterimageverificationpolicybinding/storage/storage.go` (cluster-scoped, generation bumped on spec change, short name `civpb`), with `storage/storage_test.go`
- [X] T018 [P] Add registry strategy and storage for `TrustBundle` in `pkg/registry/policy/trustbundle/strategy.go` and `pkg/registry/policy/trustbundle/storage/storage.go` (namespaced), with `storage/storage_test.go`
- [X] T019 [P] Add registry strategy and storage for `ClusterImageTrustBundle` in `pkg/registry/policy/clusterimagetrustbundle/strategy.go` and `pkg/registry/policy/clusterimagetrustbundle/storage/storage.go` (cluster-scoped), with `storage/storage_test.go`
- [X] T020 Install v1alpha1 storage for the five resources in `pkg/registry/policy/rest/storage_policy.go`, only when the feature gate is on and the group-version is enabled (FR-049, R17); enable `policy/v1alpha1` as an off-by-default alpha version in `pkg/controlplane/instance.go`; add its group-version priority in `cmd/kube-apiserver/app/aggregator.go`
- [X] T021 [P] Add storage-path fixtures for the five resources (gated on `ImageVerificationPolicy`) to `test/integration/etcd/data.go`
- [X] T022 [P] Add table columns for the five kinds in `pkg/printers/internalversion/printers.go` (policy: actions, failure policy, age; bindings: policy name, param, age; bundles: key count, has trust root, age) with cases in `pkg/printers/internalversion/printers_test.go`

### Plugin configuration, skeleton, metrics

- [X] T023 Create the plugin configuration API `ImageVerificationConfiguration` (`imageverification.admission.k8s.io/v1alpha1`) following the `plugin/pkg/admission/eventratelimit/apis/eventratelimit` layout: `plugin/pkg/admission/imageverification/apis/imageverification/{doc.go,register.go,types.go}`, `.../apis/imageverification/v1alpha1/{doc.go,register.go,types.go,defaults.go}`, `.../apis/imageverification/install/install.go`, `.../apis/imageverification/validation/{validation.go,validation_test.go}`. Fields, defaults and ranges exactly as in contracts/apiserver-configuration.md "Plugin configuration file" and the R10 limits table; CIDR-only `allowedDestinations`; then run `make update` for its generated files
- [X] T024 Create the plugin skeleton in `plugin/pkg/admission/imageverification/admission.go` and `plugin/pkg/admission/imageverification/config.go`: `PluginName = "ImageVerificationPolicy"`, `Register`, `RegisterFlags` for exactly `--image-verification-timeout`, `--image-verification-cache-ttl`, `--image-verification-default-trust-root` with the defaults and validation in contracts/apiserver-configuration.md "Flags" (R16); strict decoding of the configuration file with startup failure naming the offending field; initializers for the external client/informer factory, authorizer and feature gates; `ValidateInitialization`; a `Validate` that returns immediately when the gate is off (single gate check, SC-010) and otherwise dispatches by resource per contracts/admission-decisions.md "Requests the plugin acts on" to handlers that are no-ops for now; readiness rule from data-model.md "Readiness" (retryable rejection for Pod create/update until informers sync). Unit tests in `admission_test.go` for gate-off pass-through, flag validation and config decoding errors
- [X] T025 Register the plugin in `pkg/kubeapiserver/options/plugins.go`: add to `AllOrderedPlugins` directly after `ValidatingAdmissionPolicy`, call `Register` in `RegisterAllAdmissionPlugins`, call `RegisterFlags` from `registerAllAdmissionPluginFlags`, add to the default-on set in `DefaultOffAdmissionPlugins`; update the expected plugin lists in `pkg/kubeapiserver/options/plugins_test.go` and `pkg/kubeapiserver/options/admission_test.go`, and any golden flag/plugin lists the unit tests under `cmd/kube-apiserver/app/options/` compare against
- [X] T026 [P] Define the metrics of contracts/apiserver-configuration.md "Metrics" (FR-048, R18) in `plugin/pkg/admission/imageverification/metrics/metrics.go`: exact names, types and labels, stability ALPHA, registered once in `legacyregistry`, with typed recorder functions so callers cannot pass free-form label values

### Test harness

- [X] T027 [P] Create the test-only helper package `plugin/pkg/admission/imageverification/testing/` (`registry.go`, `signer.go`, `ca.go`): an in-process TLS OCI registry on `httptest` (manifests, blobs, tags, referrers API with a switch to disable it, optional bearer-token auth, request log, fault injection: unreachable/5xx/slow/redirect/oversized); helpers that push an image and sign it cosign-style with a generated key (`sha256-<hex>.sig`), sign keylessly with a throwaway CA and fake transparency-log key (bundle via referrers), and attach DSSE/in-toto attestations (R19). No network access
- [X] T028 Create the integration suite scaffold in `test/integration/apiserver/imageverification/main_test.go` and `test/integration/apiserver/imageverification/helpers_test.go`: start a real `kube-apiserver` with `--feature-gates=ImageVerificationPolicy=true`, `--runtime-config=policy.k8s.io/v1alpha1=true`, RBAC authorization and an `--admission-control-config-file` whose `ImageVerificationConfiguration` allow-lists loopback and trusts the test registry CA; helpers to create policies/bindings/bundles, impersonate a namespace-admin user, capture response warnings, read the `image-verification.k8s.io/decision` audit annotation from an audit log file, and scrape `imageverification_*` metrics (depends on T020, T024, T025, T027)

**Checkpoint**: The five resources are served and validated with the gate on, absent with it off; the plugin is registered and inert; the harness can start an API server and a signed-image registry.

---

## Phase 3: User Story 1 - Operator enforces signed images cluster-wide (Priority: P1) 🎯 MVP

**Goal**: A key-based `Enforce` policy bound by a `ClusterImageVerificationPolicyBinding` admits Pods whose in-scope images are signed by a trusted key over the exact digest and denies everything else, with a specific message and an audit annotation. Namespace owners cannot weaken it.

**Independent Test**: With one key-based policy and one operator binding, submit Pods with a correctly signed, an unsigned and a wrongly-signed image and observe admit / deny / deny (`TestEnforceKeyed`, `TestOperatorBindingIsTenantProof`, `TestGateOff`, `TestOutboundGuard`).

### Tests for User Story 1 ⚠️

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T029 [P] [US1] Write `TestEnforceKeyed` in `test/integration/apiserver/imageverification/enforce_test.go` covering US1 scenarios 1–5: signed by K → admitted with audit annotation `allow`; unsigned / other key / K over a different digest → denied naming policy, image, reason; one failing container among init + regular + ephemeral (via the `ephemeralcontainers` subresource) denies; tag-only reference → denied with the `DigestRequired` fragment from contracts/admission-decisions.md; Pod with no in-scope image → admitted and the registry request log stays empty
- [X] T030 [P] [US1] Write `TestOperatorBindingIsTenantProof` in `test/integration/apiserver/imageverification/operator_binding_test.go` covering US1-6, FR-003, FR-007: a namespace-admin user cannot get/update/delete the cluster binding, and a namespaced binding they create (including one whose policy would pass) does not change the denial produced by the operator binding
- [X] T031 [P] [US1] Write `TestGateOff` in `test/integration/apiserver/imageverification/gate_test.go` covering US1-7, SC-010: with the gate off (and separately with the gate on but `policy.k8s.io/v1alpha1` not in runtime-config) discovery lists none of the five resources, and Pod create succeeds with no registry request
- [X] T032 [P] [US1] Write `TestOutboundGuard` in `test/integration/apiserver/imageverification/outbound_test.go` covering FR-031, SC-003 with an API server started *without* the loopback allow-list: image hosts on loopback, link-local `169.254.169.254` and a service-CIDR address are denied with `DestinationRefused` and receive no connection; with an allow-listed registry that redirects to a refused address, the redirect is refused

### Implementation for User Story 1

- [X] T033 [P] [US1] Implement the policy source in `plugin/pkg/admission/imageverification/policy/snapshot.go` (tests in `snapshot_test.go`): generated typed informers for the five kinds feeding an immutable value as described in data-model.md "Policy snapshot" (compiled patterns, parsed keys, selectors; parse errors retained per object), swapped atomically on every event; one pointer read per request; `HasSynced` for readiness. Policy identity for caching per data-model.md "ImageVerificationPolicy" (`UID` + `metadata.generation`)
- [X] T034 [US1] Implement binding selection in `plugin/pkg/admission/imageverification/policy/match.go` (tests in `match_test.go`): for a Pod and its Namespace labels return the `(policy, binding)` pairs where the policy's data-model.md `ImageVerificationPolicy.spec.matchConstraints` allow it and either a cluster binding's data-model.md `ClusterImageVerificationPolicyBinding.spec.matchResources` select it or a namespaced binding **in the Pod's own namespace** selects it via data-model.md `ImageVerificationPolicyBinding.spec.matchResources` (FR-002: bindings from other namespaces are never consulted, by construction of the index lookup, not by a filter). Bindings naming a missing policy yield nothing and are logged at a low verbosity. Tests cover US5-3 style cross-namespace non-effect (depends on T033)
- [X] T035 [P] [US1] Implement request scoping in `plugin/pkg/admission/imageverification/images.go` (tests in `images_test.go`) per R14 and contracts/admission-decisions.md "Requests the plugin acts on": Pod CREATE/UPDATE on subresources `""` and `ephemeralcontainers` only; images from containers, init containers and ephemeral containers; on update only image strings absent from the old object; de-duplication into data-model.md "Image under evaluation" values (keeping container names for messages); mirror Pods skipped only for node identities; an unparseable reference is kept and marked `InvalidReference`
- [X] T036 [P] [US1] Define the verification result types in `plugin/pkg/admission/imageverification/verify/decision.go`: data-model.md "Verification decision" fields `result`, `reason`, `message`, `digest`, `cacheable` with the reason codes listed there as typed constants; constructors that make `cacheable` derive from `result` (never set independently); message sanitising helper for FR-030 (strip URL userinfo, never echo registry bodies)
- [X] T037 [P] [US1] Implement the guarded transport in `plugin/pkg/admission/imageverification/registry/transport.go` (tests in `transport_test.go`) per R10 and contracts/apiserver-configuration.md "Outbound network behaviour": dialer `Control` hook that checks the IP actually connected to against the default-refused ranges plus the API server's service CIDRs minus configured `allowedDestinations.cidrs`; `Proxy: nil`; HTTPS only, TLS ≥ 1.2, system roots plus `additionalTrustedCAFile`; redirect policy (≤ 5 hops, `https` only, `Authorization` dropped on host change). Unit tests dial each refused class and a DNS name resolving to a refused IP
- [X] T038 [P] [US1] Implement error classification in `plugin/pkg/admission/imageverification/registry/classify.go` (tests in `classify_test.go`) exactly per R12: explicit `Unavailable` list, everything else — including unrecognised errors, TLS verification failure and guard refusal — `Definitive`; map each class to data-model.md "Verification decision" `reason` codes
- [X] T039 [US1] Implement the OCI distribution client in `plugin/pkg/admission/imageverification/registry/client.go` and `plugin/pkg/admission/imageverification/registry/limits.go` (tests in `client_test.go` against `PLUGIN/testing`): manifest GET/HEAD by digest and tag, blob GET, referrers API with the referrers-tag fallback (FR-020), anonymous `Www-Authenticate` bearer token flow with the realm-host rule of R10, every response read through a size limiter and every list through a count limiter from the configured `limits` (FR-033; exceeding → `LimitExceeded`, definitive), recomputation of the digest of everything fetched (R7 "Binding to the digest"), all errors passed through T038 (depends on T037, T038)
- [X] T040 [US1] Define the `Verifier` interface in `plugin/pkg/admission/imageverification/verify/verifier.go` and implement key-based verification in `plugin/pkg/admission/imageverification/verify/keyed.go` (tests in `keyed_test.go`, cosign-CLI-produced vectors under `plugin/pkg/admission/imageverification/verify/testdata/`): discover cosign simple-signing signatures via `sha256-<hex>.sig` and referrers, strict JSON decoding, require `critical.image.docker-manifest-digest` to equal the digest being verified (FR-018 → `DigestMismatch`), pass if any signature verifies against any effective key (FR-015), empty effective key set → `NoTrustMaterial`, none found → `NoSignature`, none trusted → `UntrustedSignature` (depends on T036, T039)
- [X] T041 [US1] Implement evaluation and aggregation in `plugin/pkg/admission/imageverification/evaluate.go` (tests in `evaluate_test.go` with a fake `Verifier`): build data-model.md "Evaluation unit" values for every `(policy, binding, image)` where the image matches the policy's `matchImages`; return before any I/O when there are none (FR-010); apply the digest-required rule under `Enforce` (FR-012 → `DigestRequired`) and fail unparseable references; run each unit independently under the per-image timeout and the per-request deadline of R10 (FR-034); turn decisions into outcomes per data-model.md "Request outcome" for `Enforce` (interim rule: `unavailable` is a violation regardless of `failurePolicy`); a pass under one unit never offsets a failure under another (FR-007, FR-011) (depends on T034, T035, T040)
- [X] T042 [P] [US1] Implement denial text in `plugin/pkg/admission/imageverification/message.go` (tests in `message_test.go`): the `Forbidden` format, joining rule, 10-clause cap and fixed fragments of contracts/admission-decisions.md "Denial"
- [X] T043 [P] [US1] Implement the audit annotation in `plugin/pkg/admission/imageverification/audit.go` (tests in `audit_test.go`): key and JSON schema of contracts/admission-decisions.md "Audit annotation", one `AddAnnotation` per request, 64-entry cap with `truncated` and denials kept in preference to allows, `param` as kind/namespace/name only (FR-046, FR-030)
- [X] T044 [US1] Wire the Pod path in `plugin/pkg/admission/imageverification/admission.go`: readiness → scoping (T035) → snapshot and binding selection (T034) → evaluation (T041) → audit annotation (T043), `imageverification_decisions_total` and `imageverification_verify_duration_seconds` (T026) → admit or `admission.NewForbidden` with the message from T042; construct the shared transport and client once at initialization from the configuration; confirm T029–T032 pass via `make test-integration WHAT=./test/integration/apiserver/imageverification`

**Checkpoint**: MVP. Key-based `Enforce` works end to end for cluster bindings with anonymous registry access; namespaced bindings without params add requirements in their own namespace only; destination guard, size/count limits, digest binding and fail-closed classification are in place.

---

## Phase 4: User Story 2 - Staged rollout with Warn and Audit (Priority: P2)

**Goal**: `Warn`/`Audit` policies admit non-compliant Pods while reporting what `Enforce` would reject; tags are resolved for reporting; decisions are cached with a key that makes a `Warn`→`Enforce` switch take effect immediately; metrics show decisions per policy.

**Independent Test**: Create a `Warn`+`Audit` policy, submit a non-compliant Pod, confirm it is admitted with a client warning and an audit annotation; switch to `Enforce` and confirm the same Pod is denied (`TestWarnAudit`).

### Tests for User Story 2 ⚠️

- [X] T045 [P] [US2] Write `TestWarnAudit` in `test/integration/apiserver/imageverification/warn_audit_test.go` covering US2 scenarios 1–4: `[Warn, Audit]` + unsigned image → admitted, `Warning` header with the text shape of contracts/admission-decisions.md "Warnings", annotation `result: deny, enforced: false`; tag reference under `Warn` → resolved digest verified and warning carries the "rejected under Enforce" notice; edit policy to `[Enforce]` and resubmit → denied immediately; `imageverification_decisions_total{policy,action,result}` increments per action; also SC-005's functional half: a repeat submission of a verified digest makes no registry request and counts a cache hit

### Implementation for User Story 2

- [X] T046 [US2] Extend `plugin/pkg/admission/imageverification/evaluate.go` to handle every combination allowed by data-model.md `ImageVerificationPolicy.spec.validationActions` per data-model.md "Request outcome" (violation + `Warn` → warning, violation + `Audit` → annotation only, `Enforce` with `Warn` → both), and to resolve tag references for units whose policy does not enforce: one manifest `HEAD` per request per reference, verify the resolved digest, flag the unit as tag-resolved, never keep the tag→digest mapping beyond the request (FR-013, R9)
- [X] T047 [P] [US2] Implement client warnings in `plugin/pkg/admission/imageverification/warnings.go` (tests in `warnings_test.go`): texts per contracts/admission-decisions.md "Warnings" (violation, tag notice), emitted through `k8s.io/apiserver/pkg/warning`, identical texts collapsed within a request (FR-047)
- [X] T048 [P] [US2] Implement the decision cache in `plugin/pkg/admission/imageverification/cache/cache.go` and `plugin/pkg/admission/imageverification/cache/key.go` (tests in `cache_test.go`, `key_test.go`): key composed of every component of data-model.md "Verification-result cache entry" (R11) through a struct with no optional-by-omission fields — components a later story supplies (param identity, trust-root hash, credential scope) are explicit parameters now, passed as the documented "none"/empty values; expiring LRU sized by `limits.cacheSize`, lifetime from `--image-verification-cache-ttl` (0 disables); `singleflight` around misses; store refuses any decision whose data-model.md "Verification decision" `cacheable` is false (FR-038). Key tests prove that changing any single component changes the key (FR-036)
- [X] T049 [US2] Use the cache in `plugin/pkg/admission/imageverification/evaluate.go` and `plugin/pkg/admission/imageverification/admission.go`: lookup before any credential read or fetch, store after verification, set `cached` in the audit annotation, record `imageverification_cache_hits_total` / `imageverification_cache_misses_total`, record `imageverification_decisions_total` once per `(policy, action, result)`; confirm T045 passes (depends on T046, T047, T048)

**Checkpoint**: US1 and US2 both work. An operator can observe under `Warn`/`Audit`, then enforce, with no stale cached decision crossing the switch.

---

## Phase 5: User Story 3 - Keyless verification tied to a build identity (Priority: P2)

**Goal**: Keyless policies pass only images signed with a certificate that chains to the resolved cluster-level trust root, has transparency-log evidence, and matches a configured `{issuer, subject}` pair. Private signing infrastructure is supported through `ClusterImageTrustBundle`.

**Independent Test**: With a keyless policy listing one `{issuer, subject}` entry, submit images signed by a matching identity, by a non-matching subject under the right issuer, and by the right subject under a different issuer; observe admit / deny / deny (`TestKeyless`).

### Tests for User Story 3 ⚠️

- [X] T050 [P] [US3] Write `TestKeyless` in `test/integration/apiserver/imageverification/keyless_test.go` covering US3 scenarios 1–6: matching identity passes; look-alike subject prefix (`acme-evil`) and wrong issuer fail with `IdentityMismatch`; cross-paired `{I1, S2}` fails; write-time rejection of no identities / wildcard-only subject / empty issuer with specific messages; policy with `trustRootRef` to a `ClusterImageTrustBundle` accepts signatures from the test CA and rejects ones chaining to a different root; a certificate that chains but has no valid transparency-log evidence fails with `NoTransparencyEvidence`; editing the bundle's `trustRoot` invalidates cached decisions

### Implementation for User Story 3

- [X] T051 [US3] Before writing keyless code, resolve R7's "known gap": determine the transparency-log evidence format the public-good instance currently issues (signed entry timestamp vs checkpoint + inclusion proof + RFC 3161) and record the finding and the resulting Alpha scope as a dated addendum under R7 in `specs/001-image-verification-policy/research.md`. If RFC 3161/CMS is required, stop and flag it for dependency review rather than adding a module (plan.md "Risks")
- [X] T052 [P] [US3] Implement trust-root resolution in `plugin/pkg/admission/imageverification/verify/trustroot.go` (tests in `trustroot_test.go`): the data-model.md "Trust root (resolved)" value including `contentHash`; resolution order of R8 and contracts/apiserver-configuration.md "Flags" — policy's data-model.md `ImageVerificationPolicy.spec.trust.keyless.trustRootRef`, else `--image-verification-default-trust-root` (named root from configuration `trustRoots` → built-in `sigstore-public` → `ClusterImageTrustBundle` of that name); a referenced bundle that is missing or has no data-model.md `ClusterImageTrustBundle.spec.trustRoot` is a definitive failure; sources are cluster-level only (FR-019) — the resolver has no code path that reads a namespaced object
- [X] T053 [P] [US3] Add the compiled-in `sigstore-public` trust root as embedded data in `plugin/pkg/admission/imageverification/verify/trustroot_builtin.go` with its source files under `plugin/pkg/admission/imageverification/verify/builtin/`, overridable by a configuration root of the same name, snapshot date logged once at startup (R8)
- [X] T054 [US3] Extend `plugin/pkg/admission/imageverification/policy/snapshot.go` to hold `ClusterImageTrustBundle` trust roots (parsed per data-model.md `ClusterImageTrustBundle.spec.trustRoot.certificateAuthorities` and `ClusterImageTrustBundle.spec.trustRoot.transparencyLogs`, parse errors retained as "malformed") and compiled identity matchers for each policy's data-model.md `ImageVerificationPolicy.spec.trust.keyless.identities` (depends on T052)
- [X] T055 [US3] Implement keyless verification in `plugin/pkg/admission/imageverification/verify/keyless.go` and Sigstore-bundle parsing in `plugin/pkg/admission/imageverification/verify/bundle.go` (tests in `keyless_test.go`, `bundle_test.go`, cosign-produced vectors in `verify/testdata/`) per R7 and FR-016: discover bundles via referrers and certificate-carrying `.sig` layers; chain the leaf (code-signing EKU) to the trust root's CAs at the time established by the log entry; verify the entry's evidence offline against the trust root's log key and that the entry body binds the same signature and certificate; read issuer from the Fulcio extensions and subject from the SAN; require one identity entry to match both (FR-017); bind to the digest (FR-018); no request to any trust endpoint (R8) (depends on T051, T052)
- [X] T056 [US3] Wire keyless into `plugin/pkg/admission/imageverification/evaluate.go` and `plugin/pkg/admission/imageverification/admission.go`: choose keyed or keyless by data-model.md `ImageVerificationPolicy.spec.trust`, pass the resolved trust root's `contentHash` into the cache key (T048), resolve and validate `--image-verification-default-trust-root` at startup per contracts/apiserver-configuration.md; confirm T050 passes (depends on T054, T055)

**Checkpoint**: Keyed and keyless policies both enforce; a private root is selectable per policy or as the cluster default.

---

## Phase 6: User Story 4 - Required attestations evaluated with expressions (Priority: P2)

**Goal**: A policy can require attestations of given predicate types whose content satisfies CEL expressions; only attestations that verified under the policy's trust source and name the exact digest are ever visible to expressions.

**Independent Test**: With a policy requiring one predicate type and one expression, submit images with a satisfying attestation, with no attestation, with an attestation that fails the expression, and with a satisfying but untrusted attestation; observe admit / deny / deny / deny (`TestAttestations`).

### Tests for User Story 4 ⚠️

- [X] T057 [P] [US4] Write `TestAttestations` in `test/integration/apiserver/imageverification/attestation_test.go` covering US4 scenarios 1–5 under both a keyed and a keyless policy: satisfying trusted attestation passes; none of type P → `AttestationMissing`; unsigned / untrusted signer / subject naming another digest → ignored, image fails; invalid expression rejected at write time with the CEL error; runtime error (missing field) → `ExpressionError` with the fragment from contracts/admission-decisions.md, and denied even with `failurePolicy: Ignore` (FR-023)

### Implementation for User Story 4

- [X] T058 [P] [US4] Implement DSSE envelope and in-toto v1 statement handling in `plugin/pkg/admission/imageverification/verify/dsse.go` (tests in `dsse_test.go`, cosign-produced vectors in `verify/testdata/`): strict decoding, PAE construction, envelope signature verification through the same key and keyless code paths as image signatures (T040, T055), statement `subject[].digest` must contain the digest being verified (FR-018)
- [X] T059 [US4] Implement attestation evaluation in `plugin/pkg/admission/imageverification/verify/attestation.go` (tests in `attestation_test.go`): fetch attestations via the `.att` tag and referrers within `maxAttestationBytes` / `maxAttestationsPerImage`; drop everything that fails T058 before any expression runs (FR-022); for each entry of data-model.md `ImageVerificationPolicy.spec.attestations` evaluate its compiled program against each verified statement of that `predicateType` with the variables and any-of semantics of R13 and a per-request runtime cost budget; error or budget exhaustion → `ExpressionError` (definitive, FR-023); use the entry's optional `message` in the failure text (depends on T058)
- [X] T060 [US4] Compile each policy's attestation expressions once per generation in `plugin/pkg/admission/imageverification/policy/snapshot.go` using `UTIL/expr` (a policy whose stored expression no longer compiles is retained as invalid and fails closed for the images it selects), and run attestation evaluation after signature verification inside the same evaluation unit in `plugin/pkg/admission/imageverification/evaluate.go` so the cached decision covers both; confirm T057 passes (depends on T059)

**Checkpoint**: Signatures and attestations are enforced together for keyed and keyless policies.

---

## Phase 7: User Story 5 - Namespace owners bring their own trusted keys (Priority: P3)

**Goal**: Where a policy declares a namespaced `paramKind`, a namespace owner binds it in their own namespace to a `TrustBundle` or ConfigMap holding their keys and rotates it themselves, without affecting other namespaces or weakening any operator binding.

**Independent Test**: As a user with rights only in namespace `team-a`, create a param object and a binding in `team-a` for a policy that permits namespace-supplied keys; verify Pods in `team-a` are checked against that key, and Pods in `team-b` are unaffected (`TestNamespaceParams`).

### Tests for User Story 5 ⚠️

- [X] T061 [P] [US5] Write `TestNamespaceParams` in `test/integration/apiserver/imageverification/params_test.go` covering US5 scenarios 1–9, run as a namespace-admin user using only the default aggregated `admin` role: own-namespace `TrustBundle` key enforced; rotation K→K2 takes effect on the next Pod with no stale cache hit (also assert SC-004's "next submission" half); binding in `team-a` has no effect on `team-b` whatever its selectors; cross-namespace `paramRef` rejected at write time; image admitted under KA in `team-a` is denied in `team-b` trusting KB (no cross-namespace cache reuse); operator key KO ∧ tenant key KA both required; ConfigMap param with any extra key (e.g. an endpoint or root) → `ParamInvalid`, and the registry/request log shows no contact with any address from the object; missing / malformed / no-usable-key param → denied naming binding and problem, never echoing content; `paramRef` on a policy without a namespaced `paramKind` rejected at write time with the reason; `parameterNotFoundAction: Skip` covers missing only

### Implementation for User Story 5

- [X] T062 [US5] Implement parameter resolution in `plugin/pkg/admission/imageverification/policy/params.go` (tests in `params_test.go`) per R5 and FR-024–FR-027: allow-list from data-model.md `ImageVerificationPolicy.spec.paramKind`; for a namespaced binding ignore the `namespace` field of data-model.md `ImageVerificationPolicyBinding.spec.paramRef` and always read from the binding's own namespace; for a cluster binding apply the namespace rules of data-model.md `ClusterImageVerificationPolicyBinding.spec.paramRef`; `TrustBundle` and `ClusterImageTrustBundle` from the snapshot (data-model.md `TrustBundle.spec.publicKeys`, `TrustBundle.spec.identities`, `ClusterImageTrustBundle.spec.publicKeys`, `ClusterImageTrustBundle.spec.identities`), ConfigMap by live namespaced GET in the strict format of data-model.md "Parameter object"; from a parameter object take keys, and identities only when data-model.md `ImageVerificationPolicy.spec.trust.keyless.allowParamIdentities` is set — never endpoints, roots, actions, failure policy or patterns (FR-026; a `ClusterImageTrustBundle` used as a parameter contributes no trust root); results `ParamNotFound` / `ParamInvalid` / `NoTrustMaterial` with `parameterNotFoundAction` applied to "not found" only; return the parameter identity of data-model.md "Parameter object" (kind + `UID` + `resourceVersion`) for the cache key
- [X] T063 [US5] Use resolved parameters in `plugin/pkg/admission/imageverification/evaluate.go`: effective trust material = inline ∪ parameters (R5), empty set fails (FR-015); parameter failures become definitive decisions with the fragments of contracts/admission-decisions.md (`ParamNotFound`, `ParamInvalid`, `NoTrustMaterial`); parameter identity passed into the cache key (T048); `param` set in the audit annotation as kind/namespace/name (depends on T062)
- [X] T064 [US5] Implement binding write-time cross-checks in `plugin/pkg/admission/imageverification/policy/bindingcheck.go` (tests in `bindingcheck_test.go`) and dispatch to them from `plugin/pkg/admission/imageverification/admission.go` for CREATE/UPDATE of both binding resources (R6, contracts/admission-decisions.md): namespaced binding with `paramRef` rejected unless the policy's `paramKind` is namespaced (US5-9, FR-024); cluster binding with a non-empty `paramRef.namespace` rejected when the policy's `paramKind` is cluster-scoped; `paramRef` on a policy with no `paramKind` rejected; policy not found → accepted with a client warning
- [X] T065 [US5] Re-run the same consistency checks at Pod admission in `plugin/pkg/admission/imageverification/evaluate.go`: a binding inconsistent with its current policy yields `BindingInvalid` (definitive) for every image it selects instead of being skipped (R6 "fails closed") (depends on T064)
- [X] T066 [P] [US5] Add default RBAC per contracts/api-resources.md "Default RBAC" in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go`: with the gate on, write rules for `imageverificationpolicybindings` and `trustbundles` in the aggregated `admin` role and read rules in `view`; nothing in `edit`, nothing cluster-scoped, no `exempt` verb (R17); regenerate fixtures under `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/testdata/` with the package's fixture-update mechanism rather than by hand
- [X] T067 [US5] Confirm T061 passes and that `TestOperatorBindingIsTenantProof` (T030) still passes with the new `admin` rules in place, via `make test-integration WHAT=./test/integration/apiserver/imageverification`

**Checkpoint**: Tenants self-serve keys in their own namespace; every listed tenant action is confined and additive.

---

## Phase 8: User Story 6 - Predictable behaviour when verification cannot complete, and audited exemptions (Priority: P3)

**Goal**: `failurePolicy` governs unavailability only and every fail-open is visible; private registries work through Pod, ServiceAccount and operator credentials without cross-namespace leakage; namespace exemption is a privileged, audited action; control-plane namespaces are out of scope by default.

**Independent Test**: Make the registry unreachable and submit Pods under a `Fail` policy and an `Ignore` policy; observe deny and admit-with-annotation. Attempt to set the exemption annotation as a namespace owner and as an authorised operator (`TestFailurePolicy`, `TestSkipAnnotation`, `TestImageNeutralUpdate`, `TestRegistryCredentials`).

### Tests for User Story 6 ⚠️

- [X] T068 [P] [US6] Write `TestFailurePolicy` in `test/integration/apiserver/imageverification/failure_policy_test.go` covering US6 scenarios 1–5 using the harness fault injection: unreachable and slow registry with default `failurePolicy` → denied with the "could not be completed" fragment within the configured timeout; `Ignore` → admitted with fail-open warning, annotation `result: failopen`, `imageverification_failopen_total` incremented; under `Ignore`, 404 for signatures / 403 / malformed payload / invalid signature / oversized response → denied; a digest verified before the outage is admitted from cache with no registry request; after a fail-open, restoring the registry makes the next Pod verify normally (fail-open not cached)
- [X] T069 [P] [US6] Write `TestSkipAnnotation` in `test/integration/apiserver/imageverification/skip_annotation_test.go` covering US6 scenarios 6–7 and FR-045: a user with namespace-create and namespace-admin rights is denied adding, changing and removing `image-verification.k8s.io/skip` via create, update, patch, server-side apply and the `status` and `finalize` subresources, with the message from contracts/admission-decisions.md; a user granted `exempt` on `imageverificationexemptions` (cluster-wide, and narrowed by `resourceNames`) succeeds; Pods in an exempted namespace are admitted with annotation `exempted: true` and `imageverification_exempted_total` incremented; `kube-system` is exempt by default with `exemptionReason: SystemNamespace` and evaluated when listed in `evaluatedSystemNamespaces`
- [X] T070 [P] [US6] Write `TestImageNeutralUpdate` in `test/integration/apiserver/imageverification/neutral_update_test.go` covering US6-8, SC-006: with the registry down, label, finalizer and status updates of an admitted Pod succeed with zero registry requests, as does creating a Pod with no in-scope image
- [X] T071 [P] [US6] Write `TestRegistryCredentials` in `test/integration/apiserver/imageverification/credentials_test.go` and extend `test/integration/apiserver/imageverification/outbound_test.go` covering FR-028, FR-029, FR-037: an auth-required registry is readable with a Pod `imagePullSecret`, with a ServiceAccount pull secret, and with `registryCredentialsFile`, in that order of preference; a decision obtained with `team-a`'s secret is not served to `team-b` (which has no credential and gets `AccessDenied`); on a redirect to another host and on a foreign token realm the request log shows no `Authorization` header; no credential appears in any message, warning or annotation

### Implementation for User Story 6

- [X] T072 [US6] Replace the interim rule in `plugin/pkg/admission/imageverification/evaluate.go` with the full data-model.md "Request outcome" table driven by data-model.md `ImageVerificationPolicy.spec.failurePolicy`: `unavailable` + `Ignore` → fail-open (admit), `unavailable` + `Fail` → violation with the "could not be completed" fragment, definitive failures unaffected by `Ignore` (FR-039, FR-040); a fail-open outcome is never offered to the cache
- [X] T073 [US6] Make every fail-open visible (FR-041) in `plugin/pkg/admission/imageverification/warnings.go`, `plugin/pkg/admission/imageverification/audit.go` and `plugin/pkg/admission/imageverification/admission.go`: the fail-open warning text of contracts/admission-decisions.md, `result: failopen` / `failOpen: true` in the annotation, `imageverification_failopen_total{policy}` and `imageverification_decisions_total{result="failopen"}` (depends on T072)
- [X] T074 [P] [US6] Implement concurrency and deadline limits in `plugin/pkg/admission/imageverification/limiter.go` (tests in `limiter_test.go`) per R10: global `maxConcurrentVerifications` and per-request `maxConcurrentVerificationsPerRequest` semaphores, queue wait counted against the deadline and classified `Unavailable` on expiry, request deadline `min(limits.requestDeadline, time left on the request context − 1s)`; use it from `plugin/pkg/admission/imageverification/evaluate.go`
- [X] T075 [P] [US6] Implement credential resolution in `plugin/pkg/admission/imageverification/registry/credentials.go` (tests in `credentials_test.go`) per R10 and FR-028: Pod `imagePullSecrets` by live GET in the Pod's namespace (dockerconfigjson/dockercfg types only), then the Pod's ServiceAccount `imagePullSecrets`, then `registryCredentialsFile`; host matching with the `pkg/credentialprovider` keyring; no ambient or credential-provider-plugin credentials; return the credential scope (the Pod's namespace when a namespace-owned secret matched, otherwise empty) alongside the credentials; never log secret contents
- [X] T076 [US6] Use credentials in `plugin/pkg/admission/imageverification/registry/client.go` and `plugin/pkg/admission/imageverification/evaluate.go`: basic and bearer flows send a credential only to the registry host it is scoped to and to a realm host equal to it or paired in configuration `tokenRealms` (plus the built-in Docker Hub pair), never across a redirect (FR-029); credentials are read only after all cheap exits and after a cache miss — the credential scope needed for the cache key is derived from secret *references and host match*, so a cache hit performs no secret read beyond that; pass the scope into the cache key (T048, FR-037) (depends on T075)
- [X] T077 [P] [US6] Implement exemption lookup in `plugin/pkg/admission/imageverification/exemption/exemption.go` (tests in `exemption_test.go`): data-model.md "Namespace exemption" via the namespace informer (only the exact value counts), `kube-system` / `kube-public` / `kube-node-lease` exempt unless listed in configuration `evaluatedSystemNamespaces` (FR-042, FR-045), returning the `exemptionReason`
- [X] T078 [P] [US6] Implement skip-annotation authorization in `plugin/pkg/admission/imageverification/exemption/authorize.go` (tests in `authorize_test.go`) per R15 and FR-043: on Namespace CREATE/UPDATE for any subresource, if the annotation's value differs between old and new (add, change, remove), check verb `exempt`, group `policy.k8s.io`, resource `imageverificationexemptions`, name = namespace name with the plugin's authorizer; deny with the exact message of contracts/admission-decisions.md "Skip-annotation denial"; an authorizer error denies
- [X] T079 [US6] Wire exemptions into `plugin/pkg/admission/imageverification/admission.go`: Namespace requests go to T078; on the Pod path the exemption check sits after request scoping and before snapshot/binding lookup per data-model.md "Evaluation of one Pod request", writes the `exempted` audit annotation and increments `imageverification_exempted_total` for each exempted admission (FR-044); confirm T068–T071 pass (depends on T073, T074, T076, T077, T078)

**Checkpoint**: All six user stories are functional and independently testable.

---

## Phase 9: Polish & Cross-Cutting Concerns

**Purpose**: Whole-feature guarantees, generated artifacts, and repository checks

- [X] T080 [P] Write the SC-003 negative matrix as `TestTenantCannotBypass` in `test/integration/apiserver/imageverification/negative_test.go`: one sub-test per action available to a namespace-only principal (create/edit/delete own bindings; own `TrustBundle`/ConfigMap params including ones carrying endpoint-like data; annotate or create namespaces with the skip annotation; mirror-Pod annotation from a non-node identity; image reference spellings — short name, explicit `:443`, mixed-case host, tag+digest, unparseable; image hosts resolving to refused addresses; moving an existing image between containers on update), each asserting no admitted violation of the operator binding, no effect in another namespace, and no connection to an unauthorised destination
- [X] T081 [P] Write `TestMessagesCarryNoSecrets` in `test/integration/apiserver/imageverification/redaction_test.go` (FR-030): seed distinctive marker strings in a pull-secret password, a registry error body and a parameter object's key material, drive deny, warn, fail-open and `ParamInvalid` paths, and assert the markers appear in no response body, `Warning` header, audit annotation or `imageverification_*` metric label
- [X] T082 [P] Add a consistency test `TestConcurrentPolicyChange` in `test/integration/apiserver/imageverification/consistency_test.go` for the spec edge cases "changed while a request is in flight" and "several policies or bindings match one image": concurrent Pod creates during policy/binding/param edits never produce an outcome that matches neither the old nor the new version, and warnings/annotations list every failing policy
- [X] T083 Run `make update` and commit only generator output for anything changed since T011 (OpenAPI under `api/openapi-spec/`, `api/discovery/`, `api/api-rules/`, clients, applyconfigurations, plugin configuration deepcopy/conversion); re-run to confirm no diff
- [X] T084 Run `hack/verify-featuregates.sh` and `make verify WHAT="gofmt golangci-lint boilerplate import-boss"` (then full `make verify` before review) and fix findings in source, including import-restriction rules for the new packages under `pkg/util/imageverification/` and `plugin/pkg/admission/imageverification/` (staging must not import `k8s.io/kubernetes`; `pkg/apis` must not import `plugin/`)
- [X] T085 Run the validation in `specs/001-image-verification-policy/quickstart.md` sections 1–3 (`make test` for the four package sets, `make test-integration WHAT=./test/integration/apiserver/imageverification` and `WHAT=./test/integration/etcd`) and fix failures; section 4 (manual, needs `cosign` and a reachable registry) is optional and its omission must be stated in the PR description
- [X] T086 Review every new exported identifier, flag help string, API field doc and error message against `AGENTS.md` style (comments say why; errors are actionable and specific) and confirm the alpha limitations recorded in plan.md "Risks" (no proxy support, private-address registries refused by default, offline-only keyless, compiled-in root staleness, `Ignore` + concurrency saturation) are stated in the API field docs or flag help where an operator will meet them, in `staging/src/k8s.io/api/policy/v1alpha1/types.go` and `plugin/pkg/admission/imageverification/apis/imageverification/v1alpha1/types.go` (then re-run T083)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
- **Polish (Phase 9)**: Depends on all user stories being complete (T080–T082 exercise US1, US5 and US6 together)

### User Story Dependencies

This feature is one admission plugin, so later stories extend the pipeline US1 builds. They are independently *testable*, not independently *buildable*.

```text
Setup ─► Foundational ─► US1 (P1, MVP)
                          ├─► US2 (P2)  Warn/Audit, tag resolution, cache
                          ├─► US3 (P2)  keyless            ─┐
                          ├─► US4 (P2)  attestations  (keyless half of T057/T058 needs US3)
                          ├─► US5 (P3)  namespace params   (cache-key assertions need US2)
                          └─► US6 (P3)  failurePolicy, credentials, exemptions (cache assertions need US2)
```

- **US1 (P1)**: Foundational only.
- **US2 (P2)**: US1.
- **US3 (P2)**: US1. Cache-key wiring in T056 uses T048 (US2); if US3 is built before US2, T056's cache step is deferred to T049.
- **US4 (P2)**: US1; the keyless attestation path needs US3. Keyed attestations can be delivered without US3.
- **US5 (P3)**: US1 and US2 (rotation and cross-namespace cache scenarios).
- **US6 (P3)**: US1 and US2 (cached-during-outage and fail-open-not-cached scenarios). Independent of US3–US5.

### Within Each User Story

- Integration tests are written first and fail before implementation.
- Leaf packages (`registry/`, `verify/`, `policy/`, `cache/`, `exemption/`) before `evaluate.go`; `evaluate.go` before `admission.go` wiring.
- The last task of each story confirms the story's tests pass.
- `evaluate.go` and `admission.go` are touched by every story: tasks on those files are never `[P]` and stories that touch them should be merged in priority order.

### Key task-level dependencies

- T007 → T008 → T009 → T011 → T012–T022 (validation, registries, wiring need generated code)
- T004, T005, T006 → T012–T014
- T023 → T024 → T025; T020 + T024 + T025 + T027 → T028
- US1: T033 → T034; T037 + T038 → T039 → T040; T034 + T035 + T040 → T041 → T044
- US2: T046 + T047 + T048 → T049
- US3: T051 → T055; T052 → T054; T054 + T055 → T056
- US4: T058 → T059 → T060
- US5: T062 → T063; T064 → T065; all → T067
- US6: T072 → T073; T075 → T076; T073 + T074 + T076 + T077 + T078 → T079

### Parallel Opportunities

- Setup: T002, T003 alongside T001.
- Foundational: T004–T006 together; after T011, T012–T014 together and T015–T019 together; T021, T022, T026, T027 at any point after T011.
- US1: the four tests T029–T032 together; T033, T035, T036, T037, T038 together; T042, T043 together.
- US2: T047, T048 together (T046 is on `evaluate.go`).
- US3: T052, T053 together while T051 is investigated.
- US6: the four tests T068–T071 together; T074, T075, T077, T078 together.
- Polish: T080–T082 together.
- Across stories, after US1 and US2: US3, US5 and US6 leaf-package work can proceed in parallel; serialise their edits to `evaluate.go` / `admission.go`.

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Write TestEnforceKeyed in test/integration/apiserver/imageverification/enforce_test.go"
Task: "Write TestOperatorBindingIsTenantProof in test/integration/apiserver/imageverification/operator_binding_test.go"
Task: "Write TestGateOff in test/integration/apiserver/imageverification/gate_test.go"
Task: "Write TestOutboundGuard in test/integration/apiserver/imageverification/outbound_test.go"

# Launch the independent leaf packages together:
Task: "Implement the policy source in plugin/pkg/admission/imageverification/policy/snapshot.go"
Task: "Implement request scoping in plugin/pkg/admission/imageverification/images.go"
Task: "Define the verification result types in plugin/pkg/admission/imageverification/verify/decision.go"
Task: "Implement the guarded transport in plugin/pkg/admission/imageverification/registry/transport.go"
Task: "Implement error classification in plugin/pkg/admission/imageverification/registry/classify.go"
```

## Parallel Example: User Story 6

```bash
Task: "Implement concurrency and deadline limits in plugin/pkg/admission/imageverification/limiter.go"
Task: "Implement credential resolution in plugin/pkg/admission/imageverification/registry/credentials.go"
Task: "Implement exemption lookup in plugin/pkg/admission/imageverification/exemption/exemption.go"
Task: "Implement skip-annotation authorization in plugin/pkg/admission/imageverification/exemption/authorize.go"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: `make test-integration WHAT=./test/integration/apiserver/imageverification` — `TestEnforceKeyed`, `TestOperatorBindingIsTenantProof`, `TestGateOff`, `TestOutboundGuard`
5. The MVP is usable for public or anonymously readable registries with key-based policies. It is already fail-closed (`Ignore` behaves as `Fail`), digest-only and destination-guarded.

### Incremental Delivery

1. Setup + Foundational → API served, plugin inert (reviewable on its own as the API change)
2. US1 → keyed `Enforce` (MVP)
3. US2 → safe rollout path and caching
4. US3 → keyless; US4 → attestations
5. US5 → tenant keys
6. US6 → fail-open semantics, private-registry credentials, exemptions
7. Polish → negative matrix, redaction, generated artifacts, verify

Each step keeps earlier stories' tests green. Security properties are delivered with the story that first needs them, never deferred to Polish (plan.md "Suggested implementation order").

### Parallel Team Strategy

1. One group does T007–T011 (types → `make update`) while another does T004–T006 and T027.
2. After Foundational, one owner for `evaluate.go` / `admission.go` integrates leaf packages built in parallel by others.
3. After US2: keyless (US3 → US4), tenant params (US5) and failure/credentials/exemptions (US6) can be staffed separately.

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Field rules live in data-model.md; tasks cite `Entity.field` instead of repeating them. If a rule changes, change data-model.md
- Open confirmations carried from research.md (R4 kind naming, R7 in-tree verification and log format, R8 offline-only and compiled-in root, R16 flags) and the seven spec departures from the PRD are unconfirmed; T051 is the only one that can change scope mid-implementation
- Commit after each task or logical group; no `@mentions`, `fixes #…` or `Co-authored-by:` in commit messages; squash review fixes into the commit they fix (`AGENTS.md`)
- A PR built from these tasks must disclose AI use, and its human author is responsible for the change (see `CONTRIBUTING.md`)
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
