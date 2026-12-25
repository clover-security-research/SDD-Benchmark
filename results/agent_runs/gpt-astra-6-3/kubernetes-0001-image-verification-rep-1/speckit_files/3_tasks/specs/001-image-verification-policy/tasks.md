# Tasks: Image Signature and Attestation Verification Policy

**Input** [Plan](plan.md), [specification](spec.md), [research](research.md), [model](data-model.md), [contract](contracts/admission.md) and [quickstart](quickstart.md).

Paths start at repository root. Model citations use the resource kind and nested wire path. [P] marks independent work within the indicated batch. Apply `hack/boilerplate/boilerplate.go.txt` to new Go sources.

Where [data-model.md](data-model.md) describes fields in prose, the proposed Go JSON names in T009 and T032–T033 map identities to issuer/SAN pairs, caCertificates to CA certificates, logVerificationKeys to log verification keys, rekorURL and fulcioURL to service URLs, mirrorURL to the optional mirror and tufBootstrap to trusted TUF bootstrap material. Both bundle kinds share these definitions.

## Phase 1: Setup

- [ ] T001 Select compatible OCI, Sigstore and TUF versions per research.md using `hack/pin-dependency.sh` and `hack/update-vendor.sh`. Confirm legacy cosign and DSSE support against local signed samples before accepting pins in `vendor/modules.txt`.
- [ ] T002 [P] Register the default-off versioned Alpha gate in `pkg/features/kube_features.go` using the checkout release.
- [ ] T003 [P] Build reusable isolated etcd/API server startup, audit and metrics capture, fake time, local TLS registry counters and signed evidence fixtures with public egress disabled in `test/integration/imageverification/fixture_test.go`.

## Phase 2: Foundational prerequisites

Block story work until the gated API and plugin can start and synchronize.

- [ ] T004 [P] Cover scoped CRUD, watch, patch, Invalid versus Forbidden responses, tenant RBAC, explicit resource disablement and gate cycling with retained objects in `test/integration/imageverification/api_test.go` per contracts/admission.md.
- [ ] T005 [P] Add round-trip, defaulting and invalid write tables for both resources including action conflicts, trust unions, malformed selectors, patterns and CEL in `pkg/apis/verificationpolicy/validation/validation_test.go`.
- [ ] T006 Define both resources and lists in `staging/src/k8s.io/api/verificationpolicy/v1alpha1/types.go` and `pkg/apis/verificationpolicy/types.go` per data-model.md `ImageVerificationPolicy.TypeMeta`, `ImageVerificationPolicy.ObjectMeta`, `ImageVerificationPolicy.spec`, `ImageVerificationPolicyBinding.TypeMeta`, `ImageVerificationPolicyBinding.ObjectMeta`, `ImageVerificationPolicyBinding.spec`. Set groupName and groupGoName per research.md in `staging/src/k8s.io/api/verificationpolicy/v1alpha1/doc.go`.
- [ ] T007 Register policy.k8s.io/v1alpha1 and internal schemes, conversion generation and defaults in `staging/src/k8s.io/api/verificationpolicy/v1alpha1/register.go`, `pkg/apis/verificationpolicy/register.go`, `pkg/apis/verificationpolicy/v1alpha1/doc.go`, `pkg/apis/verificationpolicy/v1alpha1/defaults.go` and `pkg/apis/verificationpolicy/install/install.go`. Apply data-model.md `ImageVerificationPolicy.spec.failurePolicy` and `ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction`.
- [ ] T008 Implement reusable glob and bounded Boolean predicate compilation plus field-specific policy validation in `pkg/apis/verificationpolicy/validation/policy.go` per data-model.md `ImageVerificationPolicy.spec.namespaceSelector`, `ImageVerificationPolicy.spec.resourceSelector`, `ImageVerificationPolicy.spec.imagePatterns`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.attestations[].predicateType`, `ImageVerificationPolicy.spec.attestations[].expression`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy` and contract action compatibility.
- [ ] T009 Validate signer inputs and mode selection in `pkg/apis/verificationpolicy/validation/trust.go` per data-model.md `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.key`, `ImageVerificationPolicy.spec.trust.key.publicKeys`, `ImageVerificationPolicy.spec.trust.key.delegatedKeys`, `ImageVerificationPolicy.spec.trust.keyless`, `ImageVerificationPolicy.spec.trust.keyless.identities`, `ImageVerificationPolicy.spec.trust.keyless.identities[].issuer`, `ImageVerificationPolicy.spec.trust.keyless.identities[].subject`, `ImageVerificationPolicy.spec.trust.keyless.root` (subject denotes the SAN pattern).
- [ ] T010 Implement kind, scope, delegation and binding validation including strict override rejection in `pkg/apis/verificationpolicy/validation/binding.go` per data-model.md `ImageVerificationPolicy.spec.paramKind`, `ImageVerificationPolicy.spec.paramKind.apiVersion`, `ImageVerificationPolicy.spec.paramKind.kind`, `ImageVerificationPolicy.spec.paramKind.scope`, `ImageVerificationPolicy.spec.paramKind.allowedFields`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.resourceSelector`, `ImageVerificationPolicyBinding.spec.paramRef`, `ImageVerificationPolicyBinding.spec.paramRef.name`, `ImageVerificationPolicyBinding.spec.paramRef.namespace`, `ImageVerificationPolicyBinding.spec.paramRef.parameterNotFoundAction`.
- [ ] T011 Implement scoped generic stores and create/update strategies in `pkg/registry/verificationpolicy/imageverificationpolicy/strategy.go`, `pkg/registry/verificationpolicy/imageverificationpolicybinding/strategy.go` and `pkg/registry/verificationpolicy/rest/storage.go`. Check current policy scope and authorize writer get access to parameters and selected cluster roots without granting tenant privileges.
- [ ] T012 Wire gated discovery, resource defaults, storage encoding and group priorities in `pkg/controlplane/import_known_versions.go`, `pkg/controlplane/instance.go` and `pkg/controlplane/apiserver/options.go`. Run `make update` for API machinery, OpenAPI, protobuf, apply configurations, clients and informers under `staging/src/k8s.io/client-go/`.
- [ ] T013 Implement the three contract flags and validation in `cmd/kube-apiserver/app/options/options.go`, pass settings via `cmd/kube-apiserver/app/server.go` and decode AdmissionConfiguration destinations and credential file in `plugin/pkg/admission/imageverification/config.go`.
- [ ] T014 Register the default-on validator in `pkg/kubeapiserver/options/plugins.go` and inject clients, clock, resolver, reader and verifier in `plugin/pkg/admission/imageverification/admission.go`. Keep disabled startup inert, respect disabled resources, index bindings by namespace and require initial sync before checks. Run T004–T005.

## Phase 3: US1 — Require signed images and build provenance (P1, MVP)

**Goal** Enforce inline keys and verified provenance without changing Pods.
**Independent test** Run TestCoverage and TestReuse with one bound namespace. Check all container classes, unchanged controls, moved tags and registry counts.

### Tests

- [ ] T015 [P] [US1] Implement quickstart TestCoverage in `test/integration/imageverification/coverage_test.go` including disabled and unbound clusters, controllers, dry runs, mixed matches, ordinary and ephemeral updates, unchanged images, moved tags, audit digests and zero external reads for unmatched Pods.
- [ ] T016 [P] [US1] Implement TestReuse in `test/integration/imageverification/reuse_test.go` for warm pinned pass and denial, 50 repeats each with zero reads, expiry and policy changes.
- [ ] T017 [P] [US1] Exercise legacy and OCI evidence, bad signatures, subject mismatch, missing fields, false/error CEL, multiple candidates and separate SLSA, SBOM and custom rules in `plugin/pkg/admission/imageverification/verifier/evidence_test.go`.

### Implementation

- [ ] T018 [P] [US1] Select incoming core Pod creates, updates and ephemeral updates after mutation in `plugin/pkg/admission/imageverification/selection.go`. Read current namespace exemption first, recheck policy and binding versions, intersect selectors and expand all three container lists per binding and normalized glob. Retain paths, originals and inactive reasons.
- [ ] T019 [P] [US1] Build separate bounded HTTPS transports in `plugin/pkg/admission/imageverification/registry/transport.go` enforcing contract destination and resolved-address checks on every dial, redirect and token challenge with origin and repository isolation.
- [ ] T020 [P] [US1] Implement inline PEM signature and DSSE verification via supported libraries in `plugin/pkg/admission/imageverification/verifier/evidence.go`. Bind payload and authenticated in-toto subjects to digest algorithm and value, evaluate every required rule across qualifying candidates and bound compiled CEL reuse by source and environment version.
- [ ] T021 [P] [US1] Implement a synchronized bounded LRU with injectable clock in `plugin/pkg/admission/imageverification/cache.go` per data-model.md transient state 3. Include every evaluation and access input, cap expiry by trust validity and store only complete deterministic pass or failure without request diagnostics.
- [ ] T022 [US1] Resolve normalized tags once per request and access context, prefer explicit digests even with tags and fetch OCI referrers and legacy .sig/.att evidence on misses in `plugin/pkg/admission/imageverification/registry/resolver.go`. Distinguish unavailable services from definitive absence or rejection.
- [ ] T023 [US1] Coordinate selection, pinned lookup before registry I/O, fresh tag resolution before reuse, bounded workers and cancellation under one external deadline in `plugin/pkg/admission/imageverification/admission.go`. Preserve completed failures and require all selected checks.
- [ ] T024 [US1] Emit ordered contract audit JSON including unresolved and skipped cases, rebuild hit diagnostics and return all enforcing image and rule failures in `plugin/pkg/admission/imageverification/decision.go`. Run T015–T017 with inline Enforce and Fail.

## Phase 4: US2 — Roll out enforcement safely (P1)

**Goal** Make action changes and outages observable.
**Independent test** Run TestRollout on the same unsigned image across actions and a cold stalled registry under both failure policies.

### Tests

- [ ] T025 [P] [US2] Implement TestRollout in `test/integration/imageverification/rollout_test.go` covering conflicting bindings, controller warnings, namespace skip removal versus Pod annotation, ten-second total wait, unrelated request progress, retry after recovery and audit reconstruction.
- [ ] T026 [P] [US2] Assert contract metric names, labels, counts and histogram frequency including warm hits and ignored outages in `plugin/pkg/admission/imageverification/metrics/metrics_test.go`.

### Implementation

- [ ] T027 [P] [US2] Reduce results independently per action in `plugin/pkg/admission/imageverification/decision.go`. Deduplicate warnings per request, keep Audit silent, preserve every enforcing failure and record only availability exceptions under Ignore. Sanitize reasons and keep successful digests audit-only.
- [ ] T028 [P] [US2] Register all five contract metrics in `plugin/pkg/admission/imageverification/metrics/metrics.go` with bounded label dimensions.
- [ ] T029 [US2] Instrument requests, checks, ignored outages and lookups in `plugin/pkg/admission/imageverification/admission.go` and `plugin/pkg/admission/imageverification/cache.go`. Exclude outages from reuse and run T025–T026 plus TestReuse with hit assertions in `test/integration/imageverification/reuse_test.go`.

## Phase 5: US3 — Delegate team trust (P2)

**Goal** Let owners rotate local trust within platform limits.
**Independent test** Run TestDelegation with two tenant identities and one pinned reference. Require zero cross-team decisions in 100 alternating submissions.

### Tests

- [ ] T030 [P] [US3] Implement TestDelegation in `test/integration/imageverification/delegation_test.go` with tenant binding and midpoint rotation, old/new keys, missing policy, both absence actions, malformed data, unauthorized references, override attempts and audit-only reconstruction.
- [ ] T031 [P] [US3] Cover bundle schema validation, scope rechecks, undelegated fields and preservation of fixed requirements in `plugin/pkg/admission/imageverification/parameters_test.go`.

### Implementation

- [ ] T032 [P] [US3] Provide operator-installable structural CRDs in `plugin/pkg/admission/imageverification/config/trustbundles.yaml` per data-model.md `TrustBundle.spec.publicKeys`, `TrustBundle.spec.identities`, `TrustBundle.spec.attestations`, `TrustBundle.spec.caCertificates`, `TrustBundle.spec.logVerificationKeys`, `TrustBundle.spec.rekorURL`, `TrustBundle.spec.fulcioURL`, `TrustBundle.spec.mirrorURL`, `TrustBundle.spec.tufBootstrap` and corresponding cluster fields below.
- [ ] T033 [P] [US3] Implement shared runtime bundle validation in `plugin/pkg/admission/imageverification/bundle.go` per data-model.md `ClusterTrustBundle.spec.publicKeys`, `ClusterTrustBundle.spec.identities`, `ClusterTrustBundle.spec.attestations`, `ClusterTrustBundle.spec.caCertificates`, `ClusterTrustBundle.spec.logVerificationKeys`, `ClusterTrustBundle.spec.rekorURL`, `ClusterTrustBundle.spec.fulcioURL`, `ClusterTrustBundle.spec.mirrorURL`, `ClusterTrustBundle.spec.tufBootstrap`. Reuse signer and CEL validators for both scopes.
- [ ] T034 [US3] Resolve current supported parameters in `plugin/pkg/admission/imageverification/parameters.go` per data-model.md `ConfigMap.data.keys.pem` and T010. Recheck scope, distinguish missing from invalid, audit inactive or skipped bindings and accept only delegated inputs.
- [ ] T035 [US3] Combine independently mandatory fixed and delegated checks in `plugin/pkg/admission/imageverification/admission.go`, include parameter UID/version and effective trust before lookup in `plugin/pkg/admission/imageverification/cache.go` and run T030–T031.

## Phase 6: US4 — Trust a verified workflow identity (P2)

**Goal** Support approved workflows and isolated private infrastructure.
**Independent test** Run TestIdentity offline. Accept a matching pair and reject unrelated workflows, split pairs, bad chains and invalid inclusion even under Ignore.

### Tests

- [ ] T036 [P] [US4] Implement TestIdentity with local TLS signing, log and mirror fixtures in `test/integration/imageverification/identity_test.go`. Check private-only traffic, default root selection, credential order and absence of secrets in redirects, trust calls, audit and errors.
- [ ] T037 [P] [US4] Test address changes, private address opt-in, token challenges, repository boundaries and credential rotation in `plugin/pkg/admission/imageverification/registry/credentials_test.go`.

### Implementation

- [ ] T038 [P] [US4] Implement scoped authentication in `plugin/pkg/admission/imageverification/registry/credentials.go` using current matching Pod then ServiceAccount pull secrets then instance credentials until authenticated. Derive nonsecret access versions including file rotation generation.
- [ ] T039 [P] [US4] Resolve configured public, named cluster and delegated private roots in `plugin/pkg/admission/imageverification/verifier/roots.go`. Bootstrap from pinned anchors, obtain Fulcio, Rekor and optional TUF data through restricted trust transport without public fallback for private roots. Expose revision and validity.
- [ ] T040 [US4] Verify keyless signatures and statements using library chain validation at authenticated signing time, trusted checkpoint inclusion for all log-backed checks and same-pair exact issuer and anchored SAN glob in `plugin/pkg/admission/imageverification/verifier/identity.go`.
- [ ] T041 [US4] Wire credential and root snapshots before lookup and keyless checks on misses in `plugin/pkg/admission/imageverification/admission.go`. Extend `test/integration/imageverification/reuse_test.go` for separate credential, trust and metadata changes and run T036–T037 and TestReuse.

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T042 [P] Run API and registry unit suites and admission race tests from `specs/001-image-verification-policy/quickstart.md`. Check cancellation, concurrent cache access and bounded work in `plugin/pkg/admission/imageverification/admission_test.go`.
- [ ] T043 [P] Document Audit → Warn → Enforce rollout, protected namespace and binding writes, coverage, pinned images, Fail, evidence staleness and gate rollback in `specs/001-image-verification-policy/quickstart.md`.
- [ ] T044 Run the isolated integration suite from `specs/001-image-verification-policy/quickstart.md`, compare responses, stored Pods, audit, counters and timing with SC-001–SC-005 in `specs/001-image-verification-policy/spec.md` and verify generated changes via `make update`.

## Dependencies & Execution Order

Setup → Foundation → US1 → US2 → US3 → US4 → Polish is the delivery order. US2 and US3 both depend on US1 and can develop independently with coordinated merges in admission.go. US4 needs US3 for private bundles and US2 for Ignore acceptance. Within each phase write tests first, implement dependencies, then run the checkpoint. T011 needs the registered types and validation. T012 generates clients before plugin wiring.

## Parallel Examples

| Story | Independent work after test definitions |
| --- | --- |
| US1 | T018 selection, T019 transport, T020 evidence and T021 cache |
| US2 | T027 decision reduction and T028 metric registration |
| US3 | T032 CRD schemas and T033 runtime validation against the same model |
| US4 | T038 credential selection and T039 trust material |

## Implementation Strategy

Validate the inline-key MVP through T024 in isolation. Add rollout controls, tenant delegation and workflow identity incrementally, rerunning earlier scenarios after each merge. Keep the gate off outside test environments until all contracts pass. Verification covers admission only. Existing Pods and later pulls remain outside scope.
