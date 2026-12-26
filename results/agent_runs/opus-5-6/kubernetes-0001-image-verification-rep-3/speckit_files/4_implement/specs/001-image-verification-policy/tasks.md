---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md) (R1–R19), [data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [contracts/admission.md](./contracts/admission.md), [contracts/evidence.md](./contracts/evidence.md), [quickstart.md](./quickstart.md)

**Tests**: Included. The spec's success criteria require test suites, plan.md requires a dedicated test per security invariant, and evidence.md lists required vectors. Unit tests belong to the task that adds the code; integration tests are separate tasks.

**Organization**: Grouped by user story. Stories 2–6 extend the engine and plugin built in story 1.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: User story from spec.md (US1–US6)
- Paths are relative to the repository root

## Rules for every task

- Never hand-edit `zz_generated.*`, `generated.pb.go`, `generated.proto` or anything else a generator owns. Run the generator, and commit its output separately from hand-written changes.
- `go.mod` and `vendor/` must not change ([R4](./research.md#r4-no-new-dependencies-narrow-in-tree-verifier)).
- New `.go` files carry the header from `hack/boilerplate/boilerplate.go.txt`.
- `pkg/imageverification/...` must not import `k8s.io/apiserver/pkg/admission`.
- Field rules live in data-model.md. Tasks cite them as `Entity.field` and do not repeat them.

## Decisions made while generating tasks

No one was available to confirm these. Items marked **Review** settle a gap or conflict in the design documents.

1. **Parsers come before validation.** API validation needs the pattern, key, subject, trust-root and CEL parsers, so they are foundational. plan.md lists validation one step earlier.
2. **`AllAlpha` test sweep moves next to the start-up check** (T048). plan.md puts it last, but registering the plugin (T045) and the check (T047) each break those tests as soon as they land, and every step must leave the tree passing.
3. **Literal hosts for redirects and token services (Review).** api.md uses the patterns that matched the image; R7 tells operators to add the token host as another pattern, which would never match the image. Resolution: the registry host must be literal in a *matching* pattern. A redirect or token host may use a private address if it is literal in *any* pattern of the same policy. API-server credentials and `Outage` always follow the matching pattern only.
4. **Binding warnings (Review).** admission.md says the plugin ignores everything except Pods and Namespaces, while api.md has it warn on bindings. Resolution: it also handles creates and updates of the two binding kinds, only to warn, never to deny.
5. **Interim behavior.** Before their story lands: `Warn` and `Audit` deny like `Enforce`; delegated keys, `paramRef` and keyless trust deny; an outage denies regardless of `failurePolicy`. **Exception (Review)**: namespaced bindings have no effect until T059, which is looser than the final state and contradicts plan.md's "never looser". Do not release between stories 1 and 3.

## Notes from implementation

Deviations from the text of a task, and decisions made where it left something open. Items marked **Review** deserve a second opinion.

1. **Operation IDs (Review).** `policy.k8s.io` and the existing group `policy` both yielded the OpenAPI operation ID `getPolicyAPIGroup`. With the feature on, `/openapi/v2` then returned 503 for *all* built-in APIs. `staging/src/k8s.io/apiserver/pkg/endpoints/openapi/openapi.go` now keeps the suffix for this one group (`getPolicyK8sIoAPIGroup`). Clients generated from the spec get a separate `policyK8sIo` tag. `TestEnforceClusterWide/OpenAPI` covers it.
2. **Optional strings are pointers.** `failurePolicy`, `delegation`, `clusterTrustBundleName`, `trustRootName`, `url` and `paramRef.namespace` are pointers in Go, as kube-api-linter requires of new APIs. An explicit empty string is rejected instead of meaning "unset". The serialized form is unchanged. Three unions, which the linter cannot understand, have exceptions in `hack/kube-api-linter/exceptions.yaml`.
3. **T022**: the tests are in `test/declarative_validation/policy/`, because the framework derives the directory from the API group.
4. **T016**: both binding registries share `pkg/registry/imageverification/paramref` for the authorization of `paramRef`.
5. **T047**: the check for the runtime config is in `cmd/kube-apiserver/app/config.go`, before the API server connects to etcd.
6. **T043**: the plugin waits for its informers only if a Pod has new or changed images.
7. **T048**: `cluster/gce` and `hack/local-up-cluster.sh` enable the API along with `AllAlpha=true`. CI jobs defined outside this repository that set `AllAlpha=true` without `api/all`, `api/alpha` or `policy.k8s.io/v1alpha1` must do so too, or set `ImageVerificationPolicy=false`. Otherwise kube-apiserver does not start **(Review)**.
8. **Evidence fixtures**: key-based signatures and attestations were checked with real cosign 2.6.6 and 3.1.7. No real keyless attestation by cosign 3 and no real `intoto` log entry was found, so these formats have synthetic tests only.
9. **T085**: about 33 µs for an image with a cached verdict, 132 µs for an out-of-scope Pod with 100 policies. **T086**: about 0.55 s for three new images with 100 ms per registry call. **T088**: six fuzz targets for 10 minutes each, no finding.
10. **T090**: done with etcd, kube-apiserver, kubectl, `registry:2` with TLS and both cosign versions, not with `hack/local-up-cluster.sh`, which needs root and containerd.

---

## Phase 1: Setup

**Purpose**: Feature gate and group registration in the build scripts

- [X] T001 [P] Add the `ImageVerificationPolicy` gate (Alpha, default off, 1.38) to `pkg/features/kube_features.go`, including its versioned spec and dependency entry
- [X] T002 [P] Add `policy.k8s.io/v1alpha1` to `KUBE_AVAILABLE_GROUP_VERSIONS` in `hack/lib/init.sh`, and map it to `staging/src/k8s.io/api/imageverification/v1alpha1` in `kube::util::group-version-to-pkg-path` in `hack/lib/util.sh`, next to the `internal.apiserver.k8s.io` case (R1)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The five API types, fully validated and served behind the gate. No enforcement yet.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete. Use `lifecycle.k8s.io` as the template for wiring.

### Types

- [X] T003 Create `doc.go`, `register.go` and `types.go` in `staging/src/k8s.io/api/imageverification/v1alpha1/` for the five kinds and their lists in contracts/api.md, with `+groupName=policy.k8s.io`, `+groupGoName=ImageVerification` and `+k8s:` tags for the simple rules. Shape and defaults come from data-model.md "Persisted objects", including the defaults of `ImageVerificationPolicy.spec.failurePolicy` and `ImageVerificationPolicy.spec.trust.keys.delegation`. Document in Go comments that `ParamRef.namespace` and `ImageTrustBundle.spec.trustRoot` exist only to be rejected (R11)
- [X] T004 Create the internal API in `pkg/apis/imageverification/`: `doc.go`, `register.go`, `types.go`, `install/install.go`, `v1alpha1/{doc.go,register.go,defaults.go}` and `fuzzer/fuzzer.go` (depends on T003)
- [X] T005 Run `hack/update-codegen.sh` to generate deepcopy, conversion, defaults, declarative validation, protobuf and client-go code for the new group under `staging/src/k8s.io/` and `pkg/apis/imageverification/`; confirm the clientset accessor is `ImageVerificationV1alpha1` and does not collide with `Policy` (depends on T002, T004)

### Parsers shared by validation and the engine

- [X] T006 [P] Implement `pkg/imageverification/reference/`: parsing and normalization to `ImageReference` as defined in data-model.md (R9), and pattern compile, match and host literalness per contracts/api.md "Image patterns". Test short names, host case, `:443`, tag plus digest, non-sha256 digests, every row of the pattern table, and look-alike hosts
- [X] T007 [P] Implement PEM public key parsing in `pkg/imageverification/signature/keys.go` with tests, accepting exactly the key types of `ImageVerificationPolicy.spec.trust.keys.publicKeys` in data-model.md and one PEM block per entry. Also parse a multi-key PEM document for ConfigMaps, where any unparseable block is an error
- [X] T008 [P] Implement subject pattern compile and match in `pkg/imageverification/signature/subject.go` per contracts/api.md "Subject patterns" and FR-021. Test every accepted and rejected row, case sensitivity, and email patterns against URI identities
- [X] T009 [P] Implement trust root parsing in `pkg/imageverification/signature/trustroot.go` with tests: CA chains, log keys with derived log ID, and validity windows, per `ClusterImageTrustBundle.spec.trustRoot.certificateAuthorities` and `ClusterImageTrustBundle.spec.trustRoot.transparencyLogs` in data-model.md
- [X] T010 [P] Define `AcceptedSignature` and `AcceptedAttestation` in `pkg/imageverification/signature/accepted.go` with unexported fields and read-only accessors, so only this package can create a non-zero value (data-model.md "Evidence")
- [X] T011 Implement `pkg/imageverification/expression/`: a CEL environment with only `predicate` and `params`, compilation in `NewExpressions` and `StoredExpressions` modes, and evaluation that takes `AcceptedAttestation` values (R13). Apply the CEL limits in contracts/admission.md "Limits". Test non-bool output types, runtime errors, cost overrun, any-attestation-satisfies semantics, undeclared `object`/`request`, and rejection of a zero `AcceptedAttestation` (depends on T010)

### Validation

- [X] T012 Implement policy validation with table tests in `pkg/apis/imageverification/validation/policy.go`, reporting field paths (FR-011). Rules, all in data-model.md: `ImageVerificationPolicy.spec.images`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.keys.publicKeys`, `ImageVerificationPolicy.spec.trust.keys.clusterTrustBundleName`, `ImageVerificationPolicy.spec.trust.keys.delegation`, `ImageVerificationPolicy.spec.trust.keyless.identities`, `ImageVerificationPolicy.spec.trust.keyless.trustRootName`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.spec.matchConstraints.namespaceSelector`. On update, compile unchanged expressions in stored mode (depends on T005, T006, T007, T008, T011)
- [X] T013 [P] Implement validation of both binding kinds with table tests in `pkg/apis/imageverification/validation/binding.go`. Rules, all in data-model.md: `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.podSelector`, `ImageVerificationPolicyBinding.spec.paramRef`, `ClusterImageVerificationPolicyBinding.spec.policyName`, `ClusterImageVerificationPolicyBinding.spec.namespaces`, `ClusterImageVerificationPolicyBinding.spec.namespaceSelector`, `ClusterImageVerificationPolicyBinding.spec.paramRef`, `ParamRef.kind`, `ParamRef.name`, `ParamRef.namespace`. The error for a foreign namespace must not depend on whether the object exists (depends on T005)
- [X] T014 [P] Implement validation of both trust bundle kinds with table tests in `pkg/apis/imageverification/validation/trustbundle.go`. Rules, all in data-model.md: `ImageTrustBundle.spec.publicKeys`, `ImageTrustBundle.spec.trustRoot`, `ClusterImageTrustBundle.spec.publicKeys`, `ClusterImageTrustBundle.spec.trustRoot`, `ClusterImageTrustBundle.spec.trustRoot.certificateAuthorities`, `ClusterImageTrustBundle.spec.trustRoot.transparencyLogs`, including the `url`, `validFrom` and `validUntil` members of the last two (depends on T005, T007, T009)

### Storage and wiring

- [X] T015 [P] Create `pkg/registry/imageverification/imageverificationpolicy/{doc.go,strategy.go,storage/storage.go}` with tests: generation bump on spec change, and warnings for a pattern ending in `/*` and for `Enforce` with `Ignore`, on create and update (contracts/api.md "Creation-time warnings"; depends on T012)
- [X] T016 [P] Create `doc.go`, `strategy.go` and `storage/storage.go` with tests in `pkg/registry/imageverification/imageverificationpolicybinding/` and `pkg/registry/imageverification/clusterimageverificationpolicybinding/`: generation bump, plus warnings for a cluster binding using `namespaceSelector` and a namespaced binding in a system namespace (depends on T013)
- [X] T017 [P] Create `doc.go`, `strategy.go` and `storage/storage.go` with tests in `pkg/registry/imageverification/imagetrustbundle/` and `pkg/registry/imageverification/clusterimagetrustbundle/`, with generation bump (depends on T014)
- [X] T018 [P] Add table printers for the five kinds in `pkg/printers/internalversion/printers.go` with cases in `printers_test.go`, and the install import in `pkg/printers/internalversion/import_known_versions.go` (depends on T005)
- [X] T019 Create the gated REST storage provider in `pkg/registry/imageverification/rest/storage_imageverification.go` and wire the group into `pkg/controlplane/{instance.go,instance_test.go,import_known_versions.go}`, `pkg/kubeapiserver/default_storage_factory_builder.go`, `cmd/kube-apiserver/app/aggregator.go` and `pkg/kubectl/cmd/convert/import_known_versions.go`. With the gate off nothing is served (depends on T001, T015, T016, T017, T018)
- [X] T020 [P] Add gated rules to the `admin` and `view` aggregation roles in `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go` per contracts/api.md "Permissions" (FR-042); give `edit` no write rule. Test this in `policy_test.go`, and regenerate `testdata/` with `UPDATE_BOOTSTRAP_POLICY_FIXTURE_DATA=true` (depends on T001)

### API tests and generated files

- [X] T021 [P] Register the group in `staging/src/k8s.io/api/roundtrip_test.go`, `pkg/api/testing/{install.go,fuzzer.go,defaulting_test.go}`, and generate `staging/src/k8s.io/api/testdata/HEAD/policy.k8s.io.*` with `UPDATE_COMPATIBILITY_FIXTURE_DATA=true` (depends on T005)
- [X] T022 [P] Add declarative validation tests in `test/declarative_validation/policy/<resource>/declarative_validation_test.go` for the five resources, following `test/declarative_validation/lifecycle/` (depends on T015, T016, T017)
- [X] T023 [P] Add the five resources to `test/integration/etcd/data.go` (depends on T019)
- [X] T024 Run `make update` to refresh `api/`, `pkg/generated/openapi/` and `test/compatibility_lifecycle/reference/`, then `make verify` and `make test-integration WHAT=./test/integration/etcd` (depends on T019, T020, T021, T022, T023)

**Checkpoint**: The API can be created, validated and read with the gate and runtime config on. Pod admission is unchanged.

---

## Phase 3: User Story 1 - Require signed, attested images cluster-wide (Priority: P1) 🎯 MVP

**Goal**: An enforcing key-based policy with a cluster binding denies unsigned, unattested or unpinned images in every image location and request path.

**Independent Test**: `TestEnforceClusterWide` against an in-process registry holding one good image and several defective ones.

### Test support

- [X] T025 [P] [US1] Create the in-process TLS registry in `pkg/imageverification/testing/registry.go`: manifests, blobs, referrers API with an on/off switch, `sha256-<hex>` fallback tag, `.sig`/`.att` tags, bearer-token challenge, redirects, request log, and injectable latency, status codes and hangs (R19)
- [X] T026 [P] [US1] Create key-based evidence builders in `pkg/imageverification/testing/signer.go`: simple-signing layers, DSSE envelopes and Sigstore bundles v0.3, each able to produce the negative key-based variants in contracts/evidence.md
- [X] T027 [P] [US1] Add key-based fixtures from real cosign 2 and cosign 3 releases in `pkg/imageverification/signature/testdata/cosign/`, with a script recording exact versions and commands. Use them to settle the annotation prefixes (R5) and the cosign sign predicate type (research "Sources"). If cosign cannot be run, leave this task open and say so; never substitute hand-made data

### Registry client

- [X] T028 [P] [US1] Implement the connected-address policy in `pkg/imageverification/registry/address.go` (R7): always-blocked and literal-only ranges, and unwrapping of IPv4-mapped, NAT64 and 6to4 addresses. Test boundaries of every range
- [X] T029 [US1] Implement the GET-only client in `pkg/imageverification/registry/client.go` (R7; contracts/evidence.md "Registry calls"): no proxy, TLS 1.2+, address check in `ControlContext` on every dial, one transport per permission class, extra CA roots, manual redirects with `Authorization` handling, and size limits. Apply decision 3 above to redirect and token hosts. Test DNS rebinding, redirect to a blocked address, https-to-http redirect, and that proxy variables are ignored (depends on T028, T025)
- [X] T030 [US1] Implement error classification in `pkg/imageverification/registry/errors.go` with one test per row of the R8 table. `Outage` must be constructible only here and only for a literal host; unknown errors are failures (depends on T029)
- [X] T031 [US1] Implement credential selection and token exchange in `pkg/imageverification/registry/credentials.go` (R16, FR-037, FR-038): separate Pod, ServiceAccount and API-server keyrings tried in that order, next credential on 401/403 only, anonymous only if none matches, `https` realms only. Report whether API-server credentials were used. Test that they are withheld from non-literal hosts and that no credential follows a cross-host redirect (depends on T029)
- [X] T032 [US1] Implement evidence discovery in `pkg/imageverification/registry/evidence.go` (contracts/evidence.md "Registry calls" 2–4): referrers with same-origin pagination, fallback tag, `.sig`/`.att`, digest and size check on every body, and skipping of attestations whose advertised type is not required. Enforce the evidence limits in contracts/admission.md (depends on T030, T031)

### Signature verification

- [X] T033 [P] [US1] Implement DSSE decoding, in-toto statement v0.1/v1 parsing and simple-signing payload parsing in `pkg/imageverification/signature/{dsse.go,statement.go,simplesigning.go}`, with a fuzz target for each
- [X] T034 [P] [US1] Implement Sigstore bundle v0.3 parsing in `pkg/imageverification/signature/bundle.go` with a fuzz target; message-signature content and other versions yield `UnsupportedEvidence` (R5)
- [X] T035 [US1] Implement key-based verification in `pkg/imageverification/signature/verify.go`: steps 1, 2 (*Keys*), 3 and 4 of contracts/evidence.md "Verification", returning only accepted types. Cover the positive and negative key-based vectors and the T027 fixtures (depends on T010, T026, T033, T034)

### Verifier

- [X] T036 [P] [US1] Define `Result` (`Pass`, `Fail`, `Outage`) and the closed reason set in `pkg/imageverification/verifier/result.go` per data-model.md "Result states" (`Verdict.reason`); the zero value must be a failure
- [X] T037 [US1] Implement trust resolution in `pkg/imageverification/verifier/trust.go` for inline keys and `ImageVerificationPolicy.spec.trust.keys.clusterTrustBundleName` (data-model.md), returning keys with UID and generation. A missing, empty or wrong-type bundle fails; an empty key set never reaches verification. Delegation and keyless fail for now (decision 5; depends on T036, T007)
- [X] T038 [US1] Implement orchestration in `pkg/imageverification/verifier/verifier.go`: up to 4 images in parallel, per-call budget from R8, evidence sources consulted until satisfied, expressions evaluated per FR-016, request limits from contracts/admission.md, and panics recovered as `InternalError`. Test the invariant that every non-registry error, panic and exhausted deadline is `Fail`, and that evidence already sufficient outweighs an outage elsewhere (depends on T032, T035, T037, T011)

### Admission plugin

- [X] T039 [P] [US1] Implement image slot extraction and diffing in `plugin/pkg/admission/imageverification/match.go` (R10, FR-006, FR-007) with tests for containers, init containers, ephemeral containers, image volumes, slot reuse of an already-present image, and updates that change no image
- [X] T040 [US1] Implement policy and cluster-binding selection in `plugin/pkg/admission/imageverification/match.go` (R12): `ClusterImageVerificationPolicyBinding.spec.namespaces`, `ClusterImageVerificationPolicyBinding.spec.namespaceSelector` and `ImageVerificationPolicy.spec.matchConstraints.namespaceSelector` as defined in data-model.md, and the FR-012 system namespace rule. An unparseable image under any active binding is `InvalidReference` (depends on T039, T005, T006)
- [X] T041 [P] [US1] Create `plugin/pkg/admission/imageverification/metrics/metrics.go` with `imageverification_decisions_total` and `imageverification_verify_duration_seconds` per contracts/admission.md "Metrics", with tests
- [X] T042 [US1] Implement combination, denial messages and the audit annotation in `plugin/pkg/admission/imageverification/decision.go` per contracts/admission.md "Outcomes", "Messages" and "Audit annotation" (the `DecisionRecord` in data-model.md). Test first-denial ordering, `details.causes`, 429 for `BudgetExceeded`, FR-039 redaction, and truncation that keeps denials and fail-open events within 128 KiB (depends on T036)
- [X] T043 [US1] Implement the plugin in `plugin/pkg/admission/imageverification/admission.go`, following the evaluation order in contracts/admission.md: validating only, all Pod subresources, informers registered only when the gate is on, readiness wait, early exit for out-of-scope Pods, one deadline, and pull Secrets read live from the Pod's namespace. Deny unpinned references as `UnpinnedReference`. Test that out-of-scope Pods make no external call, unsynced informers refuse, dry-run is identical, objects are unmodified, and a mirror Pod gets no exemption (depends on T038, T040, T041, T042)
- [X] T044 [US1] Add warning-only handling of binding creates and updates in `plugin/pkg/admission/imageverification/bindings.go`: warn when the named policy does not exist (decision 4), with tests (depends on T043)
- [X] T045 [US1] Register the plugin in `pkg/kubeapiserver/options/plugins.go` after `podresize` and before the "webhook, resourcequota" marker, on by default, and update `pkg/kubeapiserver/options/plugins_test.go` (R3; depends on T043)

### Server options

- [X] T046 [US1] Add `ImageVerificationOptions` in `cmd/kube-apiserver/app/options/imageverification.go` with `--image-verification-timeout`, `--image-verification-registry-config` and `--image-verification-registry-ca-file` per contracts/admission.md "Flags", wired into `options.go` and `validation.go` with tests. Pass them to the plugin through an initializer appended to `kubeInitializers` in `cmd/kube-apiserver/app/server.go` (R18; depends on T043)
- [X] T047 [US1] Fail start-up in `cmd/kube-apiserver/app/options/validation.go` or `cmd/kube-apiserver/app/server.go` when the gate is on and any of the five resources is not served, with an error naming `--runtime-config=policy.k8s.io/v1alpha1=true` (R18; depends on T046, T045)
- [X] T048 [US1] In the same pull request as T045 and T047, fix every configuration that sets `AllAlpha=true` on an API server without serving the group: check all hits of `git grep AllAlpha` in `test/integration/`, `cluster/gce/{config-default.sh,config-test.sh}`, `hack/local-up-cluster.sh` and `hack/update-openapi-spec.sh`. Add the runtime config, or `ImageVerificationPolicy=false` where alpha APIs are deliberately off. List external CI job configurations that need the same change in the pull request description

### Integration tests

- [X] T049 [US1] Create the harness in `test/integration/imageverification/{main_test.go,util_test.go}`: API server with gate, runtime config and CA flag, registry bound to the host's non-loopback address, audit log reader, and tenant clients (R19; depends on T045, T047)
- [X] T050 [US1] Add `TestEnforceClusterWide` in `test/integration/imageverification/enforce_test.go` for the eight acceptance scenarios of story 1, plus the `ephemeralcontainers` subresource, Pod image updates, controllers' Pods, system namespaces with and without explicit naming, two policies matching one image, and tenant attempts to weaken the requirement (depends on T049)
- [X] T051 [P] [US1] Add `TestGateDisabled` in `test/integration/imageverification/gate_test.go`: unchanged admission with the gate off, and stored objects surviving disable and re-enable (FR-046; depends on T049)
- [X] T052 [P] [US1] Add `TestStartupValidation` in `test/integration/imageverification/startup_test.go` for each invalid flag value and the missing runtime config (FR-047; depends on T049)

**Checkpoint**: Story 1 works end to end with inline or cluster-bundle keys. This is the MVP.

---

## Phase 4: User Story 2 - Trial a policy before enforcing it (Priority: P2)

**Goal**: `Warn` and `Audit` report what `Enforce` would deny, without denying.

**Independent Test**: `TestWarnAndAudit` submits the same failing Pods under each action and compares outcome, warnings, audit records and counters.

- [X] T053 [P] [US2] Add tag resolution in `pkg/imageverification/registry/tag.go`, computing the digest from the manifest body and never from a header, with tests including a mismatching header and a moved tag
- [X] T054 [US2] Resolve unpinned references in `pkg/imageverification/verifier/verifier.go` when no matching policy action is `Enforce`, marking the result unpinned (FR-013). Test one image matched by both an enforcing and a warning policy (depends on T053)
- [X] T055 [US2] Apply `ImageVerificationPolicy.spec.validationActions` (data-model.md) in `plugin/pkg/admission/imageverification/decision.go` per the outcomes table in contracts/admission.md: client warnings with the resolved digest, the "Enforce would reject" suffix, de-duplication within a request, FR-039 limits, and correct `action` labels in metrics and audit. Replaces the interim deny; test every table cell for pass and fail (depends on T054)
- [X] T056 [US2] Add `TestWarnAndAudit` in `test/integration/imageverification/warn_audit_test.go` for the four acceptance scenarios of story 2 (depends on T055)

**Checkpoint**: Stories 1 and 2 work independently.

---

## Phase 5: User Story 3 - Teams bring their own signing keys (Priority: P2)

**Goal**: A policy can delegate keys to namespaces, and a namespace owner manages and rotates them without affecting anyone else.

**Independent Test**: `TestDelegatedKeys` deploys one image in two namespaces with different keys and gets a different result in each.

- [X] T057 [P] [US3] Implement parameter resolution in `pkg/imageverification/verifier/params.go` (R11): live ConfigMap reads and informer-backed `ImageTrustBundle` reads, always from the Pod's namespace, returning UID and resourceVersion. Re-check `ParamRef.kind` and `ParamRef.namespace` as defined in data-model.md at evaluation time (FR-026). A missing object is `ParameterNotFound`; an API error is a failure, not an `Outage`
- [X] T058 [US3] Honor `ImageVerificationPolicy.spec.trust.keys.delegation` (data-model.md) in `pkg/imageverification/verifier/trust.go`, taking keys from `ImageTrustBundle.spec.publicKeys` or the ConfigMap key `keys.pem`, both defined in data-model.md. Bind `params` for expressions. Test missing, empty and unparseable keys, and that a non-delegating policy never trusts parameter keys (depends on T057)
- [X] T059 [P] [US3] Select namespaced bindings in `plugin/pkg/admission/imageverification/match.go`, applying `ImageVerificationPolicyBinding.spec.podSelector` (data-model.md) to the submitted Pod; bindings in system namespaces are inert (R12). Test that no namespaced object removes an evaluation (FR-004)
- [X] T060 [P] [US3] Add `authz.go` with tests in `pkg/registry/imageverification/imageverificationpolicybinding/` and `pkg/registry/imageverification/clusterimageverificationpolicybinding/`, requiring `get` on the `paramRef` object in the binding's namespace, or in all namespaces for a cluster binding, on create and on change (R11). Follow `pkg/registry/admissionregistration/validatingadmissionpolicybinding/authz.go`, pass the authorizer through `pkg/registry/imageverification/rest/storage_imageverification.go`, and never reveal whether the object exists
- [X] T061 [P] [US3] Extend `plugin/pkg/admission/imageverification/bindings.go` with warnings for `paramRef` on a non-delegating policy and for a delegating policy bound without `paramRef`, with tests
- [X] T062 [US3] Add `TestDelegatedKeys` in `test/integration/imageverification/delegated_test.go` for the six acceptance scenarios of story 3, a cluster binding of a delegating policy resolved in each Pod's namespace, and key rotation effective within 30 seconds (SC-007; depends on T058, T059, T060, T061)

**Checkpoint**: Self-service keys work; tenants stay isolated from each other.

---

## Phase 6: User Story 4 - Trust pipeline identities instead of keys (Priority: P2)

**Goal**: Images signed by a named workflow identity are accepted, using public or private Sigstore trust roots, with no Sigstore service contacted during admission.

**Independent Test**: `TestKeyless` signs with a private CA and log under matching, near-miss and unrelated identities.

- [X] T063 [P] [US4] Add a Fulcio-style CA, a Rekor v1 log signer and keyless evidence builders in `pkg/imageverification/testing/keyless.go`, able to produce every keyless negative vector in contracts/evidence.md
- [X] T064 [P] [US4] Add keyless fixtures from real cosign 2 and 3 releases in `pkg/imageverification/signature/testdata/keyless/`, with the matching trust root and a provenance script, under the same no-substitution rule as T027
- [X] T065 [US4] Implement Rekor v1 SET verification and entry-body matching in `pkg/imageverification/signature/rekor.go` for `hashedrekord` 0.0.1, `dsse` 0.0.1 and `intoto` 0.0.1/0.0.2 (R6), with a fuzz target. Rekor v2, RFC 3161 and missing log entries yield `UnsupportedEvidence` with distinct details (depends on T063)
- [X] T066 [US4] Implement certificate checks in `pkg/imageverification/signature/certificate.go`: chain at the integrated time, code-signing usage, evidence intermediates never used as roots, exactly one SAN, agreeing issuer extensions, and issuer plus subject matched within one entry (contracts/evidence.md *Keyless* 3–4), with a fuzz target (depends on T063)
- [X] T067 [US4] Add the keyless path to `pkg/imageverification/signature/verify.go` and cover all keyless vectors and the T064 fixtures (depends on T065, T066, T064)
- [X] T068 [US4] Resolve `ImageVerificationPolicy.spec.trust.keyless.trustRootName` (data-model.md), or the operator default when empty, in `pkg/imageverification/verifier/trust.go`. A missing root or a bundle without one is `TrustRootNotFound`, never a fallback (FR-023). Hosts of the `url` members of `ClusterImageTrustBundle.spec.trustRoot` (data-model.md) may use private addresses but gain neither credentials nor `Outage` treatment (depends on T067)
- [X] T069 [P] [US4] Add `--image-verification-default-trust-root` to `cmd/kube-apiserver/app/options/imageverification.go` with validation tests, pass it through the plugin initializer, and add its invalid case to `test/integration/imageverification/startup_test.go`
- [X] T070 [US4] Add `TestKeyless` in `test/integration/imageverification/keyless_test.go` for the six acceptance scenarios of story 4, asserting from the dial log that only the registry is contacted (depends on T068, T069)

**Checkpoint**: Both trust sources work, including against private roots.

---

## Phase 7: User Story 5 - Stay available when a registry does not (Priority: P2)

**Goal**: Cached verdicts, a genuine-outage-only `Ignore`, and bounded concurrency keep a bad registry from becoming a bad cluster.

**Independent Test**: `TestRegistryOutage` hangs the registry and submits in-scope and out-of-scope Pods under both failure policies.

- [X] T071 [P] [US5] Implement the passing and failing verdict caches in `pkg/imageverification/verifier/cache.go` (R14), with every key field and `Verdict.usedAPIServerCredentials`, `Verdict.expiry` and the cacheable-reason list as defined in data-model.md "Verdict" and "Result states". Test that changing each key field alone misses, that failing verdicts are not shared between namespaces, that uncacheable results are never stored, and that size stays bounded
- [X] T072 [US5] Use the cache in `pkg/imageverification/verifier/verifier.go` after trust and parameter resolution, so rotation misses immediately, and keep messages restricted on hits (FR-039; depends on T071)
- [X] T073 [P] [US5] Add `--image-verification-cache-ttl` to `cmd/kube-apiserver/app/options/imageverification.go` (0 disables) with validation tests, pass it through the plugin initializer, and add its invalid case to `test/integration/imageverification/startup_test.go`
- [X] T074 [P] [US5] Add `imageverification_failopen_total`, `imageverification_cache_hits_total` and `imageverification_cache_misses_total` to `plugin/pkg/admission/imageverification/metrics/metrics.go` with tests
- [X] T075 [P] [US5] Implement `plugin/pkg/admission/imageverification/limiter.go` (R15): 32 slots overall, 4 per namespace, 1 s wait within the deadline. Test starvation by one namespace and release on panic
- [X] T076 [US5] Take a slot only on a cache miss that needs external work, and return a retryable 429 for `Overloaded` under `Enforce`, in `plugin/pkg/admission/imageverification/{admission.go,decision.go}` (depends on T072, T075)
- [X] T077 [US5] Apply `ImageVerificationPolicy.spec.failurePolicy` (data-model.md) in `plugin/pkg/admission/imageverification/decision.go`: only `Outage` consults it, any `Fail` in the Pod still denies, and fail-open events are audited, and counted for `Enforce` only. Test every outage cell of the outcomes table and a Pod mixing `Fail` and `Outage` (FR-033; depends on T074, T076)
- [X] T078 [US5] Add `TestRegistryOutage` in `test/integration/imageverification/outage_test.go` for the five acceptance scenarios of story 5, including each tenant-caused failure, the deadline (SC-005) and out-of-scope latency (SC-004) (depends on T077, T073)
- [X] T079 [US5] Add cross-tenant cache cases to `test/integration/imageverification/delegated_test.go`: an image just admitted in A is denied in B, and key rotation takes effect despite a warm cache (requires story 3; depends on T072, T062)

**Checkpoint**: A registry outage affects only uncached, in-scope images.

---

## Phase 8: User Story 6 - Bootstrap a namespace without signing (Priority: P3)

**Goal**: An authorized person can exempt a namespace, visibly; nobody else can.

**Independent Test**: `TestExemption` sets the annotation as an operator and as a namespace owner, then submits unsigned Pods.

**⚠️** T080 and T082 must merge in one pull request. An exemption without its guard is an open door with a sign on it.

- [X] T080 [US6] Implement the annotation guard in `plugin/pkg/admission/imageverification/exemption.go` per contracts/admission.md "Exemption guard" and R17: Namespace creates and updates on any subresource, any change to the annotation, and a cluster-scoped `manage` check on `imageverificationexemptions.policy.k8s.io`. Test create, `generateName`, update, `/status`, `/finalize`, removal, and that a wildcard RoleBinding does not grant it
- [X] T081 [P] [US6] Add `imageverification_exempted_total` to `plugin/pkg/admission/imageverification/metrics/metrics.go` with tests
- [X] T082 [US6] Honor the exemption in `plugin/pkg/admission/imageverification/{exemption.go,admission.go,decision.go}` for the exact annotation value in data-model.md "Existing objects used", confirmed by a live Namespace read; a failed read means no exemption. Record the skipped evaluations as `NamespaceExempt` and count them (depends on T080, T081)
- [X] T083 [US6] Add `TestExemption` in `test/integration/imageverification/exemption_test.go` for the four acceptance scenarios of story 6, with both guard paths through `/status` and `/finalize` (depends on T082)

**Checkpoint**: All stories are complete.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T084 [P] Write operator documentation in `plugin/pkg/admission/imageverification/README.md` covering every FR-048 item, flags, limits, metrics, the exemption permission, HA rollout and rollback, proxy and egress limits (R7), registry aliases (R9), the tenant-induced 5xx risk (R8), how to install `sigstore-public`, and a trial-policy walkthrough (SC-009)
- [X] T085 [P] Add benchmarks for a cache hit and for an out-of-scope Pod with 100 policies in `plugin/pkg/admission/imageverification/admission_benchmark_test.go`, and record the results against SC-004 and SC-006 in the pull request
- [X] T086 [P] Add a first-verification latency test with 100 ms injected per registry call and a 3 s target in `test/integration/imageverification/latency_test.go` (SC-006)
- [X] T087 Check that each bullet in plan.md "Security invariants" has a dedicated named test in `pkg/imageverification/` or `plugin/pkg/admission/imageverification/`; add any that is missing
- [X] T088 [P] Run each fuzz target in `pkg/imageverification/signature/` for at least 10 minutes and commit any crashers as seeds under `pkg/imageverification/signature/testdata/fuzz/`
- [X] T089 Run `make update && make verify`, the unit and integration commands in `specs/001-image-verification-policy/quickstart.md`, and confirm `go.mod` and `vendor/` are unchanged (depends on all tasks above)
- [X] T090 Run the manual walkthrough in `specs/001-image-verification-policy/quickstart.md` with a real registry and cosign, and correct the document where it differs from reality (depends on T089)

---

## Dependencies & Execution Order

### Phase dependencies

```text
Setup ─► Foundational ─► US1 ─┬─► US2
                              ├─► US3 ─► T079 (US5)
                              ├─► US4
                              ├─► US5
                              └─► US6
                                   all ─► Polish
```

- **Foundational** blocks everything.
- **US1** blocks US2–US6: they extend its verifier and plugin.
- **US2, US3, US4, US5 and US6** can otherwise land in any order. The only cross-story task is T079, which needs US3 and US5.
- **Default order** is US2, US3, US4, US5, US6, as in plan.md.

### Files shared between stories

These will conflict if stories are worked on at the same time; agree on a merge order first.

| File | Stories |
|---|---|
| `pkg/imageverification/verifier/verifier.go` | US1, US2, US5 |
| `pkg/imageverification/verifier/trust.go` | US1, US3, US4 |
| `plugin/pkg/admission/imageverification/decision.go` | US1, US2, US5, US6 |
| `plugin/pkg/admission/imageverification/admission.go` | US1, US5, US6 |
| `plugin/pkg/admission/imageverification/metrics/metrics.go` | US1, US5, US6 |
| `cmd/kube-apiserver/app/options/imageverification.go` | US1, US4, US5 |

### Within each story

Test support, then engine, then plugin, then integration tests. Unit tests land with their code.

## Parallel Opportunities

- **Setup**: T001, T002
- **Foundational**: T006, T007, T008, T009, T010 need no generated code and can start immediately, alongside T003. Then T013, T014; then T015, T016, T017, T018

### User Story 1

```text
Track A (registry):  T025 + T028 → T029 → T030, T031 → T032
Track B (signature): T026 + T027 + T033 + T034 → T035
Track C (plugin):    T039 → T040;  T036 → T042;  T041
Join:                T038 → T043
```

### User Stories 2–6

```text
US2: T053 alone, the rest in sequence
US3: T057, T059, T060, T061 together
US4: T063, T064, T069 together; then T065, T066
US5: T071, T073, T074, T075 together
US6: T080, T081 together
```

## Implementation Strategy

### MVP first

Phases 1–3 give cluster-wide enforcement with keys. Stop there and run `TestEnforceClusterWide`, `TestGateDisabled` and `TestStartupValidation`. The MVP is a review and demo milestone, not a release: an outage denies, there is no cache, and namespaced bindings do nothing (decision 5).

### Incremental delivery

1. Foundational: the API, reviewable by API reviewers alone.
2. US1: suggested pull requests are the registry client, signature verification, then verifier with plugin and options.
3. US2 through US6: one pull request each, or a few.
4. Polish.

### Pull requests

- Hand-written and generated changes go in separate commits. Squash review fixes into the commits they fix.
- Disclose AI use and how. Commit messages carry no `@mentions`, `fixes #...` or `Co-authored-by:`.
- The human author is responsible for every submitted change; see `CONTRIBUTING.md`. A KEP is required, and SIG Auth must review T028–T035 and the keyless tasks.
