# Tasks: Image Signature and Attestation Verification Policy

**Input** [Specification](spec.md), [plan](plan.md), [research](research.md), [model](data-model.md), [interfaces](contracts/interfaces.md) and [quickstart](quickstart.md).

Paths start at repository root. Use hack/boilerplate/boilerplate.go.txt for new Go files. Model citations use the wire names delegated to contracts/interfaces.md. For unnamed internal records the adjacent model section defines the inputs.

## Phase 1: Setup

- [ ] T001 Check sigstore-go compatibility with Go 1.27, offline proof fixtures and injected roots, clock and transport per specs/001-image-verification-policy/research.md. Pin the compatible release via hack/pin-dependency.sh and refresh with hack/update-vendor.sh.
- [ ] T002 Prepare isolated etcd, server cleanup, fake time, audit and warning capture, team clients and counted local TLS endpoints in test/integration/apiserver/imageverification/harness_test.go.

## Phase 2: Foundational prerequisites

- [ ] T003 [P] Cover scheme round trips, defaults, invalid globs, trust combinations, actions, selectors and CEL cost/type errors on create and update in pkg/apis/imagepolicyconfig/validation/validation_test.go and pkg/apis/imagepolicyconfig/v1alpha1/roundtrip_test.go.
- [ ] T004 [P] Cover gate/runtime combinations, startup rejection, discovery, scoped CRUD/list/watch/patch, RBAC and persistence across disablement in test/integration/apiserver/imageverification/api_test.go.
- [ ] T005 [P] Test plugin ordering, flag defaults, invalid options and disabled startup in pkg/kubeapiserver/options/admission_test.go.
- [ ] T006 Define both resources and lists in staging/src/k8s.io/api/imagepolicyconfig/v1alpha1/types.go and pkg/apis/imagepolicyconfig/types.go. Set groupName and groupGoName per research in staging/src/k8s.io/api/imagepolicyconfig/v1alpha1/doc.go. Implement [data-model.md](data-model.md#configuration-graph) ImageVerificationPolicy.spec and ImageVerificationPolicyBinding.spec per the wire schema.
- [ ] T007 Register kinds, conversion and defaulting hooks in staging/src/k8s.io/api/imagepolicyconfig/v1alpha1/register.go, pkg/apis/imagepolicyconfig/register.go, pkg/apis/imagepolicyconfig/v1alpha1/register.go, pkg/apis/imagepolicyconfig/v1alpha1/defaults.go and pkg/apis/imagepolicyconfig/install/install.go per data-model.md ImageVerificationPolicy.spec.failurePolicy and ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction.
- [ ] T008 Add the default-off v1.34 Alpha gate in pkg/features/kube_features.go. Run make update for API machinery, client-go, schemas, fixtures and gate inventories. Check generated client naming and staging independence.
- [ ] T009 [P] Implement shared bounded boolean CEL compilation and runtime environments in pkg/apis/imagepolicyconfig/cel/compile.go per data-model.md ImageVerificationPolicy.spec.signatureCondition, ImageVerificationPolicy.spec.attestations[].condition, signature.digest, signature.keyID, signature.issuer, signature.subject, attestation.predicateType, attestation.subject and attestation.predicate.
- [ ] T010 [P] Implement anchored image and identity pattern compilation in pkg/apis/imagepolicyconfig/match/pattern.go per data-model.md ImageVerificationPolicy.spec.images and ImageVerificationPolicy.spec.trust.keyless.identities[].subject.
- [ ] T011 Validate policy and binding writes using T009–T010 in pkg/apis/imagepolicyconfig/validation/validation.go per data-model.md ImageVerificationPolicy.spec.matchConstraints, ImageVerificationPolicy.spec.trust.key, ImageVerificationPolicy.spec.trust.key.publicKeys, ImageVerificationPolicy.spec.trust.key.delegated, ImageVerificationPolicy.spec.trust.keyless, ImageVerificationPolicy.spec.trust.keyless.identities[].issuer, ImageVerificationPolicy.spec.paramKind, ImageVerificationPolicy.spec.attestations[].predicateType, ImageVerificationPolicy.spec.validationActions, ImageVerificationPolicy.spec.failurePolicy, ImageVerificationPolicyBinding.spec.policyName and ImageVerificationPolicyBinding.spec.matchResources. Apply contract namespaceSelector, objectSelector and operations rules to both blocks.
- [ ] T012 Implement scope, metadata and validation strategies and generic stores in pkg/registry/imagepolicyconfig/imageverificationpolicy/strategy.go, pkg/registry/imagepolicyconfig/imageverificationpolicy/storage/storage.go, pkg/registry/imagepolicyconfig/imageverificationpolicybinding/strategy.go and pkg/registry/imagepolicyconfig/imageverificationpolicybinding/storage/storage.go. Check existing-policy delegation and authorize parameter get on binding writes per data-model.md ImageVerificationPolicyBinding.spec.paramRef.name, ImageVerificationPolicyBinding.spec.paramRef.namespace and ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction.
- [ ] T013 Wire REST provider, storage encoding, gated alpha resource enablement and discovery priority in pkg/registry/imagepolicyconfig/rest/storage.go, pkg/controlplane/instance.go and cmd/kube-apiserver/app/aggregator.go. Preserve existing policy APIs and permissions.
- [ ] T014 Register the validator before final policy/webhooks in pkg/kubeapiserver/options/plugins.go. Validate and inject timeout, TTL, default root and AdmissionConfiguration settings via pkg/kubeapiserver/options/admission.go and plugin/pkg/admission/imageverification/config.go. Reject enabled startup without served APIs.
- [ ] T015 Gate all initialization in plugin/pkg/admission/imageverification/admission.go. Inject per-server clients, clock and bounded workers, index bindings by namespace, wait for policies, bindings and namespaces with retryable readiness errors, and invalidate compiled state on replacement or deletion. Seed no bindings.

**Checkpoint** Run T003–T005 before building the evaluation path.

## Phase 3: User Story 1 – Require signed builds (P1, MVP)

**Independent test** Bind inline keys in two namespaces. Admit compliant controller Pods unchanged, reject unsigned or wrong-builder images in every container category and observe zero calls outside coverage.

### Tests

- [ ] T016 [P] [US1] Exercise SC-001, mixed matches, policy deletion/recreation, Pod updates including ephemeralcontainers, non-Pod subresources and multiple blocking causes in test/integration/apiserver/imageverification/builds_test.go.
- [ ] T017 [P] [US1] Test destination checks, token scope, credential order and refusal, moved tags, digest precedence, pagination, fallback and corrupt blobs in plugin/pkg/admission/imageverification/verify/registry_test.go.
- [ ] T018 [P] [US1] Test independent signature and DSSE candidates, wrong subjects, bad extra evidence, multiple predicate types and false/error CEL in plugin/pkg/admission/imageverification/verify/evidence_test.go.
- [ ] T019 [P] [US1] Exercise SC-004 for positive and negative decisions, TTL zero, expiry, eviction, changed inputs and incomplete work in plugin/pkg/admission/imageverification/cache_test.go and test/integration/apiserver/imageverification/reuse_test.go.

### Implementation

- [ ] T020 [US1] Select eligible internal Pod requests, check literal namespace skip first, intersect operation and label constraints and match submitted strings before normalization in plugin/pkg/admission/imageverification/match.go per data-model.md Pod.spec.containers[].image, Pod.spec.initContainers[].image and Pod.spec.ephemeralContainers[].image. Preserve field paths and immutable policy/binding versions.
- [ ] T021 [P] [US1] Implement shared HTTPS transport in plugin/pkg/admission/imageverification/verify/transport.go per contracts/interfaces.md including exact destinations, checked IP dialing, TLS name, redirect and challenge checks, proxy and userinfo restrictions and cross-origin credential stripping.
- [ ] T022 [P] [US1] Resolve matching local Pod, ServiceAccount and configured provider credentials in order with live named reads in plugin/pkg/admission/imageverification/credentials.go per [data-model.md](data-model.md#decision-reuse) Pod.spec.imagePullSecrets, Pod.spec.serviceAccountName, ServiceAccount.imagePullSecrets, ServiceAccount.metadata.uid, ServiceAccount.metadata.resourceVersion, Secret.metadata.uid and Secret.metadata.resourceVersion.
- [ ] T023 [US1] Implement scoped pull token exchange, anonymous public reads, authentication fallback until success, refusal classification and request-local digest resolution in plugin/pkg/admission/imageverification/verify/registry.go using distribution/reference and go-digest. Handle latest and explicit digests.
- [ ] T024 [US1] Fetch paginated OCI referrers and supplement incomplete discovery with .sig and .att tags in plugin/pkg/admission/imageverification/verify/oci.go. Bound reads, verify manifest/blob digests and distinguish incomplete searches from absence.
- [ ] T025 [US1] Verify inline PEM signatures, payload claims and DSSE in plugin/pkg/admission/imageverification/verify/evidence.go. Bind authenticated statements to the resolved digest and evaluate CEL existentially per signature and each required predicate per [data-model.md](data-model.md#request-and-evidence-lifecycle) attestation.subject and attestation.predicateType.
- [ ] T026 [US1] Implement synchronized bounded LRU and keyed credential fingerprints in plugin/pkg/admission/imageverification/cache.go following every [data-model.md decision reuse](data-model.md#decision-reuse) input including ImageVerificationPolicy.metadata.uid, ImageVerificationPolicy.metadata.resourceVersion, ImageVerificationPolicyBinding.metadata.uid and ImageVerificationPolicyBinding.metadata.resourceVersion. Enforce earliest expiry, bypass uncertain equivalence and retain only complete sanitized verdicts.
- [ ] T027 [US1] Connect selection, inline trust, access, resolution, cache lookup before evidence and verification in plugin/pkg/admission/imageverification/evaluate.go and plugin/pkg/admission/imageverification/admission.go. Start one deadline at entry, preserve all enforcing causes with policy/image/reason and leave Pods untouched. Keep unfinished trust modes from qualifying evidence.

## Phase 4: User Story 2 – Stage enforcement and handle outages (P1)

**Independent test** Cycle an unsigned image through all actions, toggle skip and stall cold requests. Check audit, warning, denial and metric deltas including recovery.

### Tests

- [ ] T028 [P] [US2] Exercise SC-003 and SC-005 rollout, repeated references across requests, exemption removal, unbound kube-system, cache hits and conflicting actions against the observable contract in test/integration/apiserver/imageverification/rollout_test.go.
- [ ] T029 [P] [US2] Simulate queue saturation, partial outages, both failure policies, cancellation, late writes and immediate recovery in plugin/pkg/admission/imageverification/evaluate_test.go.

### Implementation

- [ ] T030 [US2] Propagate remaining time through bounded queues and all reads in plugin/pkg/admission/imageverification/evaluate.go. Cancel pending work, mark unfinished requirements unavailable, preserve known violations and prevent post-cancellation cache writes.
- [ ] T031 [P] [US2] Aggregate ordered results and independent action/failure decisions in plugin/pkg/admission/imageverification/decision.go. Retain every denial, deduplicate warnings per request and serialize one sanitized audit array per data-model.md decision.policy, decision.binding, decision.image, decision.digest, decision.action, decision.result and decision.reason including skips, exemptions, no-match and fail-open.
- [ ] T032 [P] [US2] Register all five component-base metric families with contract labels and units in plugin/pkg/admission/imageverification/metrics.go.
- [ ] T033 [US2] Emit audit, warnings, forbidden responses and per-evaluation, lookup and request metrics on every applicable path including reconstructed hits in plugin/pkg/admission/imageverification/admission.go and plugin/pkg/admission/imageverification/evaluate.go. Exclude secrets, evidence and raw service errors.

## Phase 5: User Story 3 – Rotate team keys independently (P2)

**Independent test** Alternate 100 pinned submissions in both starting orders. Rotate one team's key within TTL and verify immediate isolation and denial of unauthorized changes.

### Tests

- [ ] T034 [P] [US3] Cover SC-002 and owner rotation in SC-005, parameter get authorization, cross-namespace and cluster writes, missing parameter actions and policy changes in test/integration/apiserver/imageverification/rotation_test.go.
- [ ] T035 [P] [US3] Test both CRD scopes, absent CRDs, incompatible kinds, malformed PEM and delegated URL precedence in plugin/pkg/admission/imageverification/parameters_test.go.

### Implementation

- [ ] T036 [P] [US3] Define optional structural CRDs in plugin/pkg/admission/imageverification/manifests/trustbundles.yaml and plugin/pkg/admission/imageverification/manifests/clustertrustbundles.yaml per data-model.md TrustBundle.spec.publicKeys, TrustBundle.spec.certificateAuthorities, TrustBundle.spec.logPublicKeys, TrustBundle.spec.rekorURL, TrustBundle.spec.fulcioURL, TrustBundle.spec.tufMirrorURL, ClusterTrustBundle.spec.publicKeys, ClusterTrustBundle.spec.certificateAuthorities, ClusterTrustBundle.spec.logPublicKeys, ClusterTrustBundle.spec.rekorURL, ClusterTrustBundle.spec.fulcioURL and ClusterTrustBundle.spec.tufMirrorURL.
- [ ] T037 [P] [US3] Implement live scoped ConfigMap and dynamic bundle reads, repeat delegation validation, parse effective material and apply missing actions only to actual absence in plugin/pkg/admission/imageverification/parameters.go per data-model.md ConfigMap.data.publicKeys, ImageVerificationPolicyBinding.spec.rekorURL, ImageVerificationPolicyBinding.spec.fulcioURL and ImageVerificationPolicyBinding.spec.tufMirrorURL. Share override checks with pkg/apis/imagepolicyconfig/validation/validation.go.
- [ ] T038 [US3] Resolve parameters before reuse in plugin/pkg/admission/imageverification/evaluate.go and extend plugin/pkg/admission/imageverification/cache.go with scoped identity and effective trust per data-model.md ConfigMap.metadata.uid, ConfigMap.metadata.resourceVersion, TrustBundle.metadata.uid, TrustBundle.metadata.resourceVersion, ClusterTrustBundle.metadata.uid and ClusterTrustBundle.metadata.resourceVersion. Report parameter skips per binding.

## Phase 6: User Story 4 – Trust a workflow identity (P2)

**Independent test** Use local public and private fixtures. Accept a proven matching pair and reject split identities, bad proofs or untrusted chains under Enforce with Ignore.

### Tests

- [ ] T039 [P] [US4] Test pinned bootstrap, mirror tampering, root rotation, checkpoint authentication, trusted signing time and anchored SAN matching in plugin/pkg/admission/imageverification/verify/keyless_test.go.
- [ ] T040 [P] [US4] Exercise default, fixed and delegated roots, key-backed log requirements, invalid evidence versus outage and credential confinement in test/integration/apiserver/imageverification/identity_test.go.

### Implementation

- [ ] T041 [P] [US4] Resolve operator and policy roots, authenticated TUF updates and private bundle locations through restricted transport in plugin/pkg/admission/imageverification/verify/roots.go. Reject broken private trust without fallback per data-model.md ImageVerificationPolicy.spec.trust.keyless.root, ImageVerificationPolicy.spec.trust.keyless.rekorURL, ImageVerificationPolicy.spec.trust.keyless.fulcioURL and ImageVerificationPolicy.spec.trust.keyless.tufMirrorURL and data-model.md ImageVerificationPolicy.spec.trust.key.root, ImageVerificationPolicy.spec.trust.key.rekorURL, ImageVerificationPolicy.spec.trust.key.fulcioURL and ImageVerificationPolicy.spec.trust.key.tufMirrorURL.
- [ ] T042 [P] [US4] Adapt offline sigstore-go verification with injected time and roots in plugin/pkg/admission/imageverification/verify/keyless.go. Authenticate checkpoints and inclusion, validate chains at trusted signing time and match issuer and SAN together per data-model.md ImageVerificationPolicy.spec.trust.keyless.identities and ImageVerificationPolicy.spec.trust.key.requireTransparencyLog.
- [ ] T043 [US4] Fetch missing proofs without registry credentials, apply trust checks to signatures and statements before CEL and incorporate root/endpoint generations and expiry before reuse in plugin/pkg/admission/imageverification/verify/evidence.go and plugin/pkg/admission/imageverification/evaluate.go.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T044 Run make update and review generated API compatibility, feature inventories and staging imports for staging/src/k8s.io/api/imagepolicyconfig/v1alpha1/types.go and pkg/features/kube_features.go. Resolve drift at source only.
- [ ] T045 Run all unit, race and isolated integration commands in specs/001-image-verification-policy/quickstart.md. Check SC-001 through SC-005, disabled behavior, webhook independence, cleanup and captured diagnostics for leaks.
- [ ] T046 Verify rollout and rollback instructions in specs/001-image-verification-policy/quickstart.md against observed behavior. Document protected bindings and annotations, digest pinning, separate Audit and Ignore controls and retained storage on disablement.

## Dependencies & Execution Order

Setup → foundation → US1 → US2 → US3 → US4 → polish is the delivery order. US2 and US3 both use US1. US3 needs US2 for audited skips. US4 uses US3 bundle resolution and US2 outage handling. Each story runs with its own fixtures. Write its tests first, confirm the expected failures and rerun them at the checkpoint. Serialize shared file edits and generator runs.

## Parallel examples

| Story | Independent work after story prerequisites |
|---|---|
| US1 | T016–T019 together, then T021 and T022 after selection |
| US2 | T028 and T029 together, then T031 and T032 |
| US3 | T034 and T035 together, then T036 and T037 |
| US4 | T039 and T040 together, then T041 and T042 against agreed adapter inputs |

## Implementation Strategy

Demonstrate US1 with pinned inline-key fixtures first. Treat this as an internal MVP. Complete both P1 stories before staging a rollout. Add team rotation and workflow identity incrementally, then validate the full matrix before enabling the Alpha feature.
