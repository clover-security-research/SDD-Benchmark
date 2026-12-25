# Tasks: Image signature and attestation verification

**Inputs** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/admission.md) and [validation guide](quickstart.md).

## Format and paths

IDs follow execution order. [P] marks independent work within a batch. Paths start at repository root. Use hack/boilerplate/boilerplate.go.txt for new Go files. Write the specified acceptance tests before implementation and confirm they detect missing behavior.

## Phase 1: Setup

- [X] T001 Check Go 1.27, make and etcd availability per specs/001-image-verification-policy/quickstart.md and provision missing test etcd with hack/install-etcd.sh.
- [X] T002 Review licenses, transitive dependencies, offline DSSE and legacy compatibility and injectable transports for sigstore-go, go-tuf/v2 and go-containerregistry per specs/001-image-verification-policy/research.md. Pin compatible releases via hack/pin-dependency.sh and refresh via hack/update-vendor.sh.

## Phase 2: Foundational prerequisites

- [X] T003 [P] Register the default-off ImageVerificationPolicy Alpha gate at the checkout's next available version in pkg/features/kube_features.go.
- [X] T004 [P] Define typed specs, lists, metadata and generation markers in staging/src/k8s.io/api/imageverification/v1alpha1/types.go and doc.go alongside it. Follow data-model.md for ImageVerificationPolicy.matchImages, ImageVerificationPolicy.matchConstraints, ImageVerificationPolicy.trust, ImageVerificationPolicy.paramKind, ImageVerificationPolicy.paramKind.apiVersion, ImageVerificationPolicy.paramKind.kind, ImageVerificationPolicy.attestations, ImageVerificationPolicy.validationActions, ImageVerificationPolicy.failurePolicy, ImageVerificationPolicyBinding.policyName, ImageVerificationPolicyBinding.matchResources, ImageVerificationPolicyBinding.paramRef, ImageVerificationPolicyBinding.paramRef.name, ImageVerificationPolicyBinding.paramRef.namespace and ImageVerificationPolicyBinding.paramRef.parameterNotFoundAction.
- [X] T005 Mirror types in pkg/apis/imageverification/types.go and register policy.k8s.io schemes, scope markers, conversions and defaults via staging/src/k8s.io/api/imageverification/v1alpha1/register.go, pkg/apis/imageverification/register.go, pkg/apis/imageverification/v1alpha1/defaults.go and pkg/apis/imageverification/install/install.go. Use distinct client names from policy/v1.
- [X] T006 Run make update from Makefile and inspect generated conversions, OpenAPI, protobuf, API fixtures, gate lists and staging/src/k8s.io/client-go/kubernetes/clientset.go plus listers and informers for collisions. Correct generator inputs only.
- [X] T007 Define injectable registry, evidence, root, parameter, clock and access interfaces and request-local outcomes in plugin/pkg/admission/imageverification/types.go per data-model.md for Decision.policy, Decision.binding, Decision.image, Decision.fieldPaths, Decision.repository, Decision.digest, Decision.rule, Decision.outcome, Decision.reason, Decision.action and Decision.failOpen.
- [X] T008 Build disposable gated API server and etcd helpers with audit and warning capture, fake time, generated keys and counted local TLS services in test/integration/imageverification/fixtures_test.go.

## Phase 3: User Story 1 – Require trusted builds (P1, MVP)

**Goal** Verify inline-key signatures and provenance without mutating Pods. **Independent test** Run TestEvidenceMatrix with Enforce and Fail. Compliant Pods pass unchanged, invalid updates preserve stored state and controls make no external calls.

### Tests

- [X] T009 [P] [US1] Cover activation combinations, discovery alongside disruption budgets, scoped CRUD/list/watch/patch/deletecollection, strict decoding, RBAC and field errors in test/integration/imageverification/api_test.go.
- [X] T010 [P] [US1] Implement TestEvidenceMatrix in test/integration/imageverification/evidence_test.go for SC-001 across all container kinds, main creates and updates, ephemeral updates, excluded operations, unmatched sidecars, duplicate locations, moved tags, tag plus digest, both layouts, malformed or absent evidence, wrong builder and unrelated digests.
- [X] T011 [P] [US1] Exercise glob grammar, conflicting trust, actions, failure modes, invalid CEL names, syntax, types and cost in pkg/apis/imageverification/validation/validation_test.go.
- [X] T012 [P] [US1] Test credential precedence, repository isolation, redirects, DNS and token challenges, redaction and anonymous reads in plugin/pkg/admission/imageverification/transport_test.go.

### Implementation

- [X] T013 [US1] Implement shared anchored pattern validation and field-specific policy and binding checks in pkg/apis/imageverification/validation/validation.go per contracts/admission.md and data-model.md for Effective trust.publicKeys, Effective trust.identities, Effective trust.delegatedFields, Effective trust.rootName, Effective trust.requireLog, Effective trust.identities.issuer and Effective trust.identities.subject.
- [X] T014 [US1] Compile bounded Kubernetes CEL programs at policy write in pkg/apis/imageverification/validation/cel.go using data-model.md for Attestation rule.name, Attestation rule.predicateType, Attestation rule.expression and Effective trust.predicateValues. Expose only the specified evaluation variables.
- [X] T015 [US1] Implement scoped create/update strategies and standard stores in pkg/registry/imageverification/policy/strategy.go, pkg/registry/imageverification/binding/strategy.go and pkg/registry/imageverification/rest/storage.go. Install gated storage and discovery in pkg/controlplane/instance.go without granting tenant writes.
- [X] T016 [US1] Wire all three contract flags and defaults through cmd/kube-apiserver/app/options/options.go and cmd/kube-apiserver/app/server.go to plugin/pkg/admission/imageverification/config.go. Parse operator AdmissionConfiguration, validate durations and reject inconsistent gate, plugin or explicit runtime API settings.
- [X] T017 [US1] Register beside ValidatingAdmissionPolicy before ResourceQuota in pkg/kubeapiserver/options/plugins.go. In plugin/pkg/admission/imageverification/admission.go start enabled-only policy and namespace-indexed binding informers, require sync and filter unsupported operations before reads.
- [X] T018 [US1] Intersect staged policy and binding selectors, rules and exclusions with hard Pod scope in plugin/pkg/admission/imageverification/match.go. Require explicit control-plane bindings, check current Namespace skip first, normalize references, match segment-aware globs and group repeated images with original paths before parameter or network work.
- [X] T019 [P] [US1] Implement HTTPS host, repository, port and dial-address allowlists for every hop and challenge in plugin/pkg/admission/imageverification/transport.go. Separate trust traffic, strip cross-origin authentication and sanitize failures.
- [X] T020 [P] [US1] Resolve scoped Pod, ServiceAccount and instance credentials in order in plugin/pkg/admission/imageverification/credentials.go. Stop at first authentication and permit anonymous access only when none apply.
- [X] T021 [US1] Resolve each selected tag once per request and access scope with explicit digest precedence in plugin/pkg/admission/imageverification/registry.go. Bound bytes and candidate counts for OCI referrers and legacy .sig and .att reads including unsupported discovery fallback.
- [X] T022 [US1] Verify cosign payloads and DSSE in-toto subjects against the selected digest and inline PEM trust in plugin/pkg/admission/imageverification/verify.go. Require a signature and a qualifying verified candidate per SLSA, SBOM or custom rule using version-cached CEL. Distinguish invalid candidates and complete absence from incomplete retrieval.
- [X] T023 [US1] Connect selection and verification in plugin/pkg/admission/imageverification/admission.go under one cancellable timeout covering bounded queues, workers, retries and refresh. Preserve definitive failures across bindings, return actionable Forbidden and record matched digests without mutation. Reject unsupported trust inputs until their evaluators are installed.

## Phase 4: User Story 2 – Roll out enforcement safely (P2)

**Goal** Distinguish violations from outages during rollout. **Independent test** Run TestRollout and TestOutageAndCache. Reconstruct violations and ignored errors from audit alone and confirm independent control requests during stalls.

### Tests

- [X] T024 [P] [US2] Implement TestRollout in test/integration/imageverification/rollout_test.go covering all legal action combinations, repeated images, warning details, mixed denials and ignored failures, exemption removal, control-plane opt-in and metric deltas.
- [X] T025 [P] [US2] Implement TestOutageAndCache in test/integration/imageverification/outage_test.go for one retrieval and 19 hits per pinned allow and deny series within five minutes, fake-clock expiry, 10s cancellation, Ignore and Fail under each action, unaffected controls, recovery and secret redaction.
- [X] T026 [P] [US2] Exercise eviction, concurrent probes, trust and access expiry, version changes and uncertain scope bypass in plugin/pkg/admission/imageverification/cache_test.go.

### Implementation

- [X] T027 [P] [US2] Implement bounded replica-local LRU in plugin/pkg/admission/imageverification/cache.go using every identity input and completion-based expiry in data-model.md § State and cache identity. Store definitive evidence verdicts only and keep I/O outside locks.
- [X] T028 [P] [US2] Aggregate decisions in plugin/pkg/admission/imageverification/report.go per contracts/admission.md. Apply denial precedence, Ignore fail-open and Fail, emit one nullable JSON audit array including exemptions and skips, and deduplicate detailed warnings per request while retaining every location.
- [X] T029 [P] [US2] Register the five contract metrics with bounded results, exact labels and per-action, ignored-error, probe and miss accounting in plugin/pkg/admission/imageverification/metrics.go.
- [X] T030 [US2] Integrate probes after current tag, trust and access resolution in plugin/pkg/admission/imageverification/admission.go. Rebuild request decisions on hits and route every outcome through reporting and metrics including cancellation and exemption paths.

## Phase 5: User Story 3 – Rotate team keys independently (P2)

**Goal** Isolate delegated trust. **Independent test** Run TestTeamRotation and require zero incorrect decisions across 100 alternating creates with owner rotation halfway through.

### Tests

- [X] T031 [P] [US3] Implement TestTeamRotation in test/integration/imageverification/rotation_test.go for both bundle scopes and ConfigMaps, old and new keys, missing actions, a second binding, foreign references, unauthorized reads, cluster writes and action overrides.
- [X] T032 [P] [US3] Test policy changes, invalid observed material, unauthorized delegation, transient reads and parameter fingerprint changes in plugin/pkg/admission/imageverification/parameters_test.go.

### Implementation

- [X] T033 [US3] Define structural schemas in test/integration/imageverification/testdata/trustbundle.yaml and test/integration/imageverification/testdata/clustertrustbundle.yaml per data-model.md for TrustBundle.publicKeys, TrustBundle.identities, TrustBundle.rootName, TrustBundle.predicateValues, ClusterTrustBundle.publicKeys, ClusterTrustBundle.identities, ClusterTrustBundle.rootName, ClusterTrustBundle.predicateValues, ClusterTrustBundle.fulcioRoots, ClusterTrustBundle.rekorPublicKeys, ClusterTrustBundle.rekorURL, ClusterTrustBundle.fulcioURL and ClusterTrustBundle.tufMirrorURL including pinned initial metadata.
- [X] T034 [US3] Validate declared kinds, named reference presence, scope and caller read authority on binding writes in plugin/pkg/admission/imageverification/binding.go. Wire this before Pod-only filtering in plugin/pkg/admission/imageverification/admission.go and retain cluster write restrictions.
- [X] T035 [US3] Resolve current named bundle or ConfigMap trust.json in plugin/pkg/admission/imageverification/parameters.go. Recheck kind, scope and delegation on use, merge only authorized values, restrict roots to approved sources and distinguish binding-only skips, violations and transient errors.
- [X] T036 [US3] Feed observed parameter versions, fingerprints and effective trust into plugin/pkg/admission/imageverification/admission.go before reuse and supply delegated keys and predicate data to plugin/pkg/admission/imageverification/verify.go.

## Phase 6: User Story 4 – Trust a workflow identity (P2)

**Goal** Validate public and private workflow identities. **Independent test** Run TestEvidenceMatrix against private fixtures offline. Only a trusted chain with matching issuer and SAN and verified inclusion qualifies.

### Tests

- [X] T037 [P] [US4] Extend TestEvidenceMatrix in test/integration/imageverification/evidence_test.go for private-only traffic, default and explicit roots, wrong issuer, mixed identity pairs, untrusted chains, bad proofs and log-backed keys across signatures and attestations.
- [X] T038 [P] [US4] Cover pinned bootstrap, stale or rolled-back metadata, root rotation, refresh timeout and cache invalidation in plugin/pkg/admission/imageverification/roots_test.go.

### Implementation

- [X] T039 [US4] Load packaged public trust or approved private cluster material in plugin/pkg/admission/imageverification/roots.go. Validate matching HTTPS sources, refresh Fulcio and Rekor material and optional pinned TUF mirrors with maintained libraries under the shared deadline. Snapshot generation and expiry before cache lookup in plugin/pkg/admission/imageverification/admission.go.
- [X] T040 [US4] Implement authenticated signing-time chain verification, selected Rekor inclusion and signed checkpoint checks in plugin/pkg/admission/imageverification/identity.go. Match exact issuer and whole SAN wildcard within one entry and support key-mode log requirements.
- [X] T041 [US4] Apply the selected verifier to both payload families in plugin/pkg/admission/imageverification/verify.go including delegated identities. Preserve definitive failures and classify unavailable trust services separately.

## Phase 7: Polish and cross-cutting concerns

- [X] T042 Run make update from Makefile and review generated diffs, staging import boundaries, licenses and unrelated changes against specs/001-image-verification-policy/plan.md.
- [X] T043 Run all unit and integration commands in specs/001-image-verification-policy/quickstart.md plus affected server option and registration tests. Verify SC-001 through SC-005 offline and repeat concurrent cache tests under the race detector.
- [X] T044 Exercise Audit/Ignore to Enforce/Fail rollout and operator-controlled binding removal, joint gate/API shutdown and reactivation in test/integration/imageverification/rollout_test.go. Verify stored policies survive and rerun TestRollout. Check strict deployment assumptions in specs/001-image-verification-policy/spec.md.

## Dependencies and execution order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish. US2 extends US1 orchestration. US3 uses US2 cache isolation and reporting. US4 consumes US3 cluster roots. Independent fixture work may begin once T008 lands. Serialize changes to shared files. Within each phase complete tests first, then implementation, then the independent check.

## Parallel examples

| Story | Independent batches |
|---|---|
| US1 | T009–T012 together, then T019 and T020 together after selection |
| US2 | T024–T026 together, then T027–T029 together |
| US3 | T031 and T032 together |
| US4 | T037 and T038 together |

## Implementation strategy

Use phases 1–3 as the inline-key MVP in an isolated test cluster. Keep the gate off by default. Validate each subsequent story separately and rerun earlier scenarios before advancing. Reserve operational rollout for the complete feature. Require separate digest pinning and protected bindings and Namespace writes for strict deployments.
