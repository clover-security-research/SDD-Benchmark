---

description: "Task list for Image Signature & Attestation Verification Policy"
---

# Tasks: Image Signature & Attestation Verification Policy

**Input**: Design documents from `/specs/001-image-verification-policy/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/ (api-types.md, admission-surface.md, operator-config.md), quickstart.md

**Tests**: Included. plan.md ("Testing") requires unit, integration, API-machinery and security-matrix tests (tenant isolation, cache poisoning, SSRF). Tests target security invariants only, with no coverage padding.

**Organization**: Tasks are grouped by user story so each can be implemented and tested independently.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies on incomplete tasks)
- **[Story]**: User story label (US1..US5); omitted in Setup, Foundational and Polish
- All paths are relative to the repository root.

## Conventions

- Every new `.go` file needs the license header from `hack/boilerplate/boilerplate.go.txt`.
- Never hand-edit `zz_generated.*` or `generated.pb.go`; regenerate with `hack/update-codegen.sh` / `make update`.
- Never touch `go.mod`/`go.work`. No new third-party dependency is allowed (research D1).
- Staging code must not import `k8s.io/kubernetes`.
- Constraint citations use the form `data-model.md` + `Entity.field`. Constraints are not restated here except where a task narrows or adds to them.

## Path Conventions

Kubernetes core layout from plan.md "Source Code":

- API: `staging/src/k8s.io/api/admissionregistration/v1alpha1/`, `pkg/apis/admissionregistration/`
- Registry: `pkg/registry/admissionregistration/`
- Plugin: `plugin/pkg/admission/imageverification/`
- Integration tests: `test/integration/apiserver/imageverification/`

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Feature gate and package scaffolding

- [X] T001 Add the `ImageVerificationPolicy` Alpha feature gate (default false, with `+featureGate` doc marker) in `staging/src/k8s.io/apiserver/pkg/features/kube_features.go`
- [X] T002 Add the versioned gate spec for `ImageVerificationPolicy` (Alpha, default false, current dev version per research D16) in `pkg/features/kube_features.go`
- [X] T003 [P] Create plugin package skeleton with `doc.go` in `plugin/pkg/admission/imageverification/` and its subpackages `registry/`, `verify/`, `cel/`, `cache/`, `metrics/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: API types, storage, plugin shell, flags, and the safe outbound client that every story relies on

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

### API types and machinery

- [X] T004 Add the five v1alpha1 types (`ImageVerificationPolicy`, `ImageVerificationPolicyBinding`, `ClusterImageVerificationPolicyBinding`, `ImageTrustBundle`, `ClusterImageTrustBundle`) and their List types, per `contracts/api-types.md`, in `staging/src/k8s.io/api/admissionregistration/v1alpha1/types.go`, reusing `MatchResources`, `ParamKind`, `ParamRef`, `ValidationAction`. Field shapes follow `data-model.md` `ImageVerificationPolicy.spec.matchConstraints`, `ImageVerificationPolicy.spec.imagePatterns`, `ImageVerificationPolicy.spec.trust`, `ImageVerificationPolicy.spec.trust.key`, `ImageVerificationPolicy.spec.trust.keyless`, `ImageVerificationPolicy.spec.attestations`, `ImageVerificationPolicy.spec.paramKind`, `ImageVerificationPolicy.spec.validationActions`, `ImageVerificationPolicy.spec.failurePolicy`, `ImageVerificationPolicy.status.conditions`, `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources`, `ImageVerificationPolicyBinding.spec.paramRef`, `ClusterImageVerificationPolicyBinding.spec.matchResources`, `ClusterImageVerificationPolicyBinding.spec.paramRef`, `ImageTrustBundle.spec.keys`, `ImageTrustBundle.spec.identities`, `ClusterImageTrustBundle.spec.trustRoot`. The namespaced `ImageTrustBundle` schema MUST NOT contain endpoint, certificate or mirror fields (FR-016); bindings MUST NOT carry action or failure fields (FR-008)
- [X] T005 [P] Add the matching internal types in `pkg/apis/admissionregistration/types.go`
- [X] T006 Register the new kinds in `staging/src/k8s.io/api/admissionregistration/v1alpha1/register.go` and `pkg/apis/admissionregistration/register.go`; wire gate-guarded installation in `pkg/apis/admissionregistration/install/install.go` (depends on T004, T005)
- [X] T007 Add v1alpha1 defaulting in `pkg/apis/admissionregistration/v1alpha1/defaults.go`: `ImageVerificationPolicy.spec.failurePolicy` is `Fail` when `Enforce` is in `ImageVerificationPolicy.spec.validationActions`, else `Ignore` (FR-024, research D15); `ImageVerificationPolicy.spec.trust` `allowNamespaceSuppliedTrust` defaults to false (depends on T006)
- [X] T008 Run `hack/update-codegen.sh` to regenerate deepcopy, conversion, defaults, protobuf, client-go, applyconfigurations and informers/listers for the new types (depends on T007)
- [X] T009 [P] Add roundtrip and fuzz coverage for the new kinds in `pkg/api/testing/serialization_test.go` and `pkg/apis/admissionregistration/v1alpha1/defaults_test.go` (depends on T008)

### Validation

- [X] T010 Implement `ImageVerificationPolicy` validation in `pkg/apis/admissionregistration/validation/imageverification.go`:
  - `ImageVerificationPolicy.spec.matchConstraints` limited to `pods` and `pods/ephemeralcontainers`
  - `ImageVerificationPolicy.spec.imagePatterns` glob syntax and presence
  - `ImageVerificationPolicy.spec.trust` exactly-one-of key/keyless, PEM parsing of `ImageVerificationPolicy.spec.trust.key`
  - `ImageVerificationPolicy.spec.attestations` CEL compile with cost budget (reuse `k8s.io/apiserver/pkg/cel`)
  - `ImageVerificationPolicy.spec.paramKind` allowed kinds
  - `ImageVerificationPolicy.spec.validationActions` unknown-action rejection

  Error messages are field-scoped and actionable per `contracts/api-types.md` (FR-015)
- [X] T011 [P] Implement `ImageVerificationPolicyBinding` and `ClusterImageVerificationPolicyBinding` validation in `pkg/apis/admissionregistration/validation/imageverificationbinding.go`, covering `ImageVerificationPolicyBinding.spec.policyName`, `ImageVerificationPolicyBinding.spec.matchResources` (task-specific addition: reject a `namespaceSelector` with the message from the canonical rule), `ImageVerificationPolicyBinding.spec.paramRef` and `ClusterImageVerificationPolicyBinding.spec.paramRef`
- [X] T012 [P] Implement `ImageTrustBundle` and `ClusterImageTrustBundle` validation in `pkg/apis/admissionregistration/validation/imagetrustbundle.go`, covering `ImageTrustBundle.spec.keys` (PEM parse), `ImageTrustBundle.spec.identities` and `ClusterImageTrustBundle.spec.trustRoot` (PEM and URL parse)
- [X] T013 [P] Add validation table tests for T010–T012 in `pkg/apis/admissionregistration/validation/imageverification_test.go` (every FR-015 rejection class has a case, with exact error text)

### Registry storage

- [X] T014 [P] Implement strategy and storage for `imageverificationpolicies` (plus `status` subresource) in `pkg/registry/admissionregistration/imageverificationpolicy/`
- [X] T015 [P] Implement strategy and storage for `imageverificationpolicybindings` in `pkg/registry/admissionregistration/imageverificationpolicybinding/`
- [X] T016 [P] Implement strategy and storage for `clusterimageverificationpolicybindings` in `pkg/registry/admissionregistration/clusterimageverificationpolicybinding/`
- [X] T017 [P] Implement strategy and storage for `imagetrustbundles` in `pkg/registry/admissionregistration/imagetrustbundle/`
- [X] T018 [P] Implement strategy and storage for `clusterimagetrustbundles` in `pkg/registry/admissionregistration/clusterimagetrustbundle/`
- [X] T019 Register the five storages, only when the gate is on, in `pkg/registry/admissionregistration/rest/storage_apiserver.go` (depends on T014–T018)

### Plugin shell, flags, metrics

- [X] T020 Implement the plugin shell in `plugin/pkg/admission/imageverification/plugin.go`: `Register`, `admission.ValidationInterface`, `Handles` for CREATE/UPDATE, and a no-op that starts no listers and makes no outbound calls when the gate is off (contract invariants 1 and 2; FR-029, FR-009)
- [X] T021 Register the plugin as `ImageVerification` in `AllOrderedPlugins`, after mutating plugins and before `ValidatingAdmissionWebhook` (research D6), in `pkg/kubeapiserver/options/plugins.go`; leave it out of the default-enabled set (depends on T020)
- [X] T022 [P] Add the flags `--image-verification-timeout`, `--image-verification-cache-ttl`, `--image-verification-cache-size`, `--image-verification-max-concurrency`, `--image-verification-trust-root-file`, `--image-verification-config` with defaults from `contracts/operator-config.md` in `pkg/kubeapiserver/options/admission.go` and `cmd/kube-apiserver/app/options/`; plumb the values into plugin initialization (FR-030)
- [X] T023 [P] Define the `ImageVerificationConfiguration` (`allowedDestinations`, `plainHTTPHosts`, `credentialHosts`) types, loader and strict validation in `plugin/pkg/admission/imageverification/config.go`; config errors fail startup naming the offending key (`contracts/operator-config.md`)
- [X] T024 [P] Register the four ALPHA metrics from `contracts/admission-surface.md` under subsystem `apiserver_image_verification` in `plugin/pkg/admission/imageverification/metrics/metrics.go`

### Scope and safe outbound client

- [X] T025 [P] Implement image extraction (containers, initContainers, ephemeralContainers), `distribution/reference` normalization, anchored glob matching against `ImageVerificationPolicy.spec.imagePatterns`, and the UPDATE old/new image diff that skips status writes and deletions, in `plugin/pkg/admission/imageverification/scope.go` (FR-004, research D7)
- [X] T026 [P] Table tests for T025 (including ephemeralcontainers subresource, kubelet status write, label-only update, `ubuntu` normalization) in `plugin/pkg/admission/imageverification/scope_test.go`
- [X] T027 Implement the SSRF-safe transport in `plugin/pkg/admission/imageverification/registry/transport.go`: `net.Dialer.Control` refusing loopback, link-local, metadata and cluster-internal ranges after DNS resolution unless covered by `allowedDestinations`; same-host-only `CheckRedirect` with the dial check on every hop; HTTPS-only except `plainHTTPHosts`; `io.LimitReader` size caps of 1 MiB (manifest, signature) and 4 MiB (attestation) (FR-017, FR-019, research D11)
- [X] T028 Implement the minimal OCI distribution client in `plugin/pkg/admission/imageverification/registry/client.go` (manifest HEAD/GET, referrers API, cosign tag convention, blob fetch) on T027, using stdlib plus vendored `opencontainers/*` only; contacts a host only if the caller proved it is covered by an in-scope operator-authored pattern (FR-013, FR-017) (depends on T027)
- [X] T029 Implement credential resolution in `plugin/pkg/admission/imageverification/registry/credentials.go`: build a `pkg/credentialprovider` keyring from the Pod's `imagePullSecrets` plus its ServiceAccount's via Secret/ServiceAccount listers in the Pod's namespace; present credentials only to the registry they are scoped to; API-server credentials only for `credentialHosts`; fixed-template errors that never include credentials (FR-018, research D12) (depends on T023)
- [X] T030 [P] Create the in-process fake OCI registry (`httptest`) with signing helpers and local key generation for unit and integration tests in `plugin/pkg/admission/imageverification/internal/testregistry/registry.go` — Deviation: placed in `plugin/pkg/admission/imageverification/testregistry/` so integration tests can import it
- [X] T031 [P] Add SSRF, redirect, oversize-response and credential-scoping tests in `plugin/pkg/admission/imageverification/registry/registry_test.go`, using T030 (depends on T028, T029, T030)

**Checkpoint**: Types are served behind the gate, storage works, the plugin loads as a no-op, and the safe client exists. User stories can begin.

---

## Phase 3: User Story 1 - Cluster operator enforces signed images (Priority: P1) 🎯 MVP

**Goal**: A policy plus a cluster-wide activation rejects unsigned, wrongly signed, tag-only or attestation-failing Pods under `Enforce`, and leaves out-of-scope Pods alone.

**Independent Test**: One key-based policy and one `ClusterImageVerificationPolicyBinding`. Signed image and unrelated registry are admitted. Unsigned, wrong-key, tag-only and bad-attestation images are rejected (SC-001, SC-002).

### Tests for User Story 1

- [X] T032 [P] [US1] Key-based verification unit tests (ECDSA, RSA, Ed25519; wrong key; malformed signature material; signature for a different digest) in `plugin/pkg/admission/imageverification/verify/key_test.go`
- [X] T033 [P] [US1] Attestation tests (DSSE in-toto parsing, unsigned attestation, untrusted signer, attestation about a different digest not exposed to CEL; builder-id mismatch rejected) in `plugin/pkg/admission/imageverification/verify/attestation_test.go`
- [X] T034 [P] [US1] Plugin matrix test for acceptance scenarios 1–6 (admit signed, reject unsigned, out-of-scope with zero outbound calls, bad attestation, tag-only rejected before any I/O, multi-container/init/ephemeral failure rejects the Pod) in `plugin/pkg/admission/imageverification/plugin_test.go`
- [X] T035 [P] [US1] Integration test for the same scenarios against an in-process kube-apiserver and T030 registry in `test/integration/apiserver/imageverification/enforce_test.go`

### Implementation for User Story 1

- [X] T036 [P] [US1] Implement key-based signature verification (stdlib crypto, simple-signing payload bound to the resolved digest) in `plugin/pkg/admission/imageverification/verify/key.go`; trust material comes from inline keys, see `data-model.md` `ImageVerificationPolicy.spec.trust.key`
- [X] T037 [P] [US1] Implement DSSE in-toto attestation verification and parsing into CEL-ready objects in `plugin/pkg/admission/imageverification/verify/attestation.go`; only attestations signed by a trusted identity and referring to the verified digest are returned (FR-013)
- [X] T038 [P] [US1] Implement the CEL environment with `attestation` and `image` variables, reusing `k8s.io/apiserver/pkg/cel` compile helpers and cost limits, in `plugin/pkg/admission/imageverification/cel/env.go`, evaluating `ImageVerificationPolicy.spec.attestations`
- [X] T039 [US1] Implement policy and binding resolution in `plugin/pkg/admission/imageverification/policysource.go`: informers for policies and both binding kinds, `policy/matching` for resource/namespace selection, and conjunction across all applicable (policy, binding) pairs so a binding can only add requirements (FR-003, FR-004, FR-005). Operator-owned `ClusterImageVerificationPolicyBinding` only in this story (depends on T020, T025)
- [X] T040 [US1] Implement the bespoke dispatcher in `plugin/pkg/admission/imageverification/dispatch.go`: per in-scope image, reject tag-only references under `Enforce` before any I/O (FR-006), resolve the digest, call the verifier, and evaluate attestation rules; admit only if every enforcing (policy, binding) pair passes (FR-007) (depends on T028, T036, T037, T038, T039)
- [X] T041 [US1] Implement decision messages using the fixed templates and the `image-verification.k8s.io/decision` audit annotation per `contracts/admission-surface.md` (no credentials, secrets or raw upstream bodies), in `plugin/pkg/admission/imageverification/decision.go`; record decisions in `apiserver_image_verification_decisions_total` (FR-027, FR-028) (depends on T024)
- [X] T042 [US1] Wire the dispatcher and decision output into `Validate` in `plugin/pkg/admission/imageverification/plugin.go`; confirm the plugin never mutates the object (FR-009) (depends on T040, T041)

**Checkpoint**: US1 works end to end and is the MVP. Run `make test WHAT=./plugin/pkg/admission/imageverification/...` and the T035 integration test.

---

## Phase 4: User Story 2 - Staged adoption with Warn and Audit (Priority: P1)

**Goal**: `Warn` and `Audit` admit everything but surface every would-be denial; switching to `Enforce` changes outcomes immediately.

**Independent Test**: Failing Pod under `[Warn]` is admitted with a warning and annotation; under `[Audit]` with an annotation only; after editing to `[Enforce]` it is rejected.

### Tests for User Story 2

- [X] T043 [P] [US2] Plugin tests for acceptance scenarios 1–4 (warning content with policy, image and digest; audit-only without warning; action change from `Warn` to `Enforce` applied over a prior result; tag reference resolved and verified under `Warn`/`Audit`) in `plugin/pkg/admission/imageverification/actions_test.go`
- [X] T044 [P] [US2] Integration test for `Warn` → `Enforce` flip in `test/integration/apiserver/imageverification/actions_test.go`

### Implementation for User Story 2

- [X] T045 [US2] Apply `ImageVerificationPolicy.spec.validationActions` per decision in `plugin/pkg/admission/imageverification/dispatch.go`: `Enforce` denies, `Warn` adds one warning per failing image via `warning.AddWarning`, `Audit` writes only the annotation. Actions are read from the policy only (FR-008) and applied after any result reuse so a changed action never reuses a prior outcome
- [X] T046 [US2] Under `Warn`/`Audit`, resolve tag-only references via manifest HEAD and verify the resolved digest, reporting it on success and failure; when `Enforce` is also present, the stricter rule wins (research D8) in `plugin/pkg/admission/imageverification/dispatch.go` (depends on T045)
- [X] T047 [US2] Extend the decision annotation values for `warn` and `audit-deny` with truncation to the audit annotation size limit in `plugin/pkg/admission/imageverification/decision.go`; record the action label in the decisions metric (FR-027, FR-028, SC-007)

**Checkpoint**: US1 and US2 both work; a rollout path exists.

---

## Phase 5: User Story 3 - Namespace owner brings their own keys (Priority: P2)

**Goal**: A tenant with only namespaced rights activates a policy that opts in to namespace-supplied trust, using keys from their own namespace, without being able to loosen operator policy or affect other namespaces.

**Independent Test**: Tenant in A creates binding and keys in A. Pods in A verify against A's keys, nothing changes in B, and operator-enforced requirements in A still apply (SC-005, SC-006). Scenario 7 (cache independence) is closed by T065 in US5.

### Tests for User Story 3

- [X] T048 [P] [US3] Validation tests for tenant binding rejection (cross-namespace `paramRef`, trust-bearing param kind against a policy without opt-in, `namespaceSelector` present) in `pkg/apis/admissionregistration/validation/imageverificationbinding_test.go`
- [X] T049 [P] [US3] Plugin tests: tenant binding scoped to its namespace; operator conjunction unchanged by tenant additions; binding to a policy without opt-in ignored with a `BindingIgnored` annotation; tenant `ImageTrustBundle` endpoint-like data never honored in `plugin/pkg/admission/imageverification/tenant_test.go`
- [X] T050 [P] [US3] Integration tenant-isolation matrix (two namespaces, different keys, RBAC-limited tenant client attempting exemption, endpoint redirection, and cross-namespace effects) in `test/integration/apiserver/imageverification/tenant_test.go`

### Implementation for User Story 3

- [X] T051 [US3] Add the opt-in rule to validation: a namespaced binding whose `ImageVerificationPolicyBinding.spec.paramRef` targets a trust-bearing kind is rejected unless the policy sets `ImageVerificationPolicy.spec.trust` `allowNamespaceSuppliedTrust`; force and validate the namespace of `ImageVerificationPolicyBinding.spec.paramRef` in `pkg/apis/admissionregistration/validation/imageverificationbinding.go` and the binding strategy files from T015 (depends on T011)
- [X] T052 [US3] Implement namespaced `ImageVerificationPolicyBinding` handling in `plugin/pkg/admission/imageverification/policysource.go`: a binding only ever affects Pods in its own namespace, narrowing selectors may only narrow, and each binding is evaluated with its own params as a separate conjunct (never merged key sets) (FR-002, FR-005, research D5)
- [X] T053 [US3] Implement parameter resolution in `plugin/pkg/admission/imageverification/params.go`: `ConfigMap` (documented data key), `ImageTrustBundle` and `ClusterImageTrustBundle` by `ImageVerificationPolicy.spec.paramKind`; namespaced objects contribute only keys and identities, only for policies that opt in; `parameterNotFoundAction` defaults to deny under `Enforce` (FR-010, FR-016)
- [X] T054 [US3] At admission, ignore stale tenant bindings whose policy no longer opts in, emit the `BindingIgnored` audit annotation, and never consult tenant keys in that case, in `plugin/pkg/admission/imageverification/policysource.go`
- [X] T055 [US3] Add a status writer that sets policy conditions for accepted/ignored tenant bindings on `ImageVerificationPolicy.status.conditions` in `plugin/pkg/admission/imageverification/status.go` (depends on T014)

**Checkpoint**: Tenant self-service is safe and independent of US4 and US5.

---

## Phase 6: User Story 4 - Keyless verification tied to a build identity (Priority: P2)

**Goal**: Images signed with short-lived certificates are admitted only when the chain, transparency-log evidence, exact issuer and anchored subject all match.

**Independent Test**: Three keylessly signed images (matching, same-issuer other-org, other-issuer same-subject); only the first is admitted. A private trust root from a `ClusterImageTrustBundle` is honored.

### Tests for User Story 4

- [X] T056 [P] [US4] Keyless verification tests with a fake Fulcio and Rekor: matching identity; issuer mismatch; `https://github.com/acme/*` vs `acme-evil`; broken chain; missing or invalid log evidence; certificate validity at log integration time in `plugin/pkg/admission/imageverification/verify/keyless_test.go`
- [X] T057 [P] [US4] Validation tests for over-broad subject patterns (only wildcards, wildcard in URL host, empty issuer) with the exact messages from `contracts/api-types.md` in `pkg/apis/admissionregistration/validation/imageverification_test.go`
- [X] T058 [P] [US4] Integration test with a private trust root via `ClusterImageTrustBundle` in `test/integration/apiserver/imageverification/keyless_test.go`

### Implementation for User Story 4

- [X] T059 [P] [US4] Implement anchored subject matching and exact issuer matching in `plugin/pkg/admission/imageverification/verify/identity.go` (FR-014, research D9); `*` never crosses the scheme/host boundary of a URL subject
- [X] T060 [US4] Implement keyless verification in `plugin/pkg/admission/imageverification/verify/keyless.go`: Fulcio chain via `crypto/x509`, Rekor signed-entry-timestamp and inclusion evidence, identity match against `ImageVerificationPolicy.spec.trust.keyless` (FR-011) (depends on T059)
- [X] T061 [US4] Add the pinned public-Sigstore `trusted_root.json` snapshot, its loader, and `--image-verification-trust-root-file` override in `plugin/pkg/admission/imageverification/verify/trustroot.go`; a `ClusterImageTrustBundle` referenced by `ImageVerificationPolicy.spec.trust.keyless` replaces it per policy, and when set, only that bundle's `ClusterImageTrustBundle.spec.trustRoot` endpoints and roots are used (FR-012, research D10)
- [X] T062 [US4] Harden validation in `pkg/apis/admissionregistration/validation/imageverification.go` for the keyless rules of `ImageVerificationPolicy.spec.trust.keyless` (all-wildcard patterns, wildcard in URL host, empty issuer with exact-subject entry); this adds no constraint beyond the canonical rule (depends on T010)

**Checkpoint**: Key-based and keyless both work.

---

## Phase 7: User Story 5 - Registry trouble does not take down the cluster (Priority: P2)

**Goal**: Registry or trust-endpoint trouble affects only in-scope Pods, within one bounded budget, with an explicit and observable outcome; repeats hit a safe cache.

**Independent Test**: Blocked registry with `Fail` and `Ignore`; definitive failure still denied under `Ignore`; redeploy of a verified image makes no registry call within the TTL; many-image Pod stays within one budget.

### Tests for User Story 5

- [X] T063 [P] [US5] Cache tests: key differs on any input change (digest, policy UID/generation/spec hash, binding, param content, trust root, attestation rules, namespace); `Indeterminate` and fail-open never stored; TTL and LRU cap; informer delete/update purges in `plugin/pkg/admission/imageverification/cache/cache_test.go`
- [X] T064 [P] [US5] Plugin tests: `Fail` vs `Ignore` on infrastructure error with "could not verify" wording; `Ignore` never admits a definitive failure; fail-open annotation and metric; shared 10 s budget across many images; concurrency cap; singleflight coalescing in `plugin/pkg/admission/imageverification/availability_test.go`
- [X] T065 [P] [US5] Integration tests for cache poisoning across tenants (completes US3 scenario 7 and SC-005), key removal rejected on next admission (SC-008), blocked-registry latency bound (SC-004), and GateOff behavior (SC-010) in `test/integration/apiserver/imageverification/cache_test.go` and `test/integration/apiserver/imageverification/gateoff_test.go`

### Implementation for User Story 5

- [X] T066 [US5] Implement the cache key (SHA-256 over canonical encoding per research D13, covering the `VerificationInput` runtime entity in `data-model.md`), the TTL+LRU store honoring `--image-verification-cache-ttl` and `--image-verification-cache-size`, and eager purge on informer events in `plugin/pkg/admission/imageverification/cache/cache.go`; only `Allowed` and `Denied` of the `VerificationDecision` runtime entity in `data-model.md` are stored (FR-020–FR-022)
- [X] T067 [US5] Add `singleflight` coalescing keyed on the T066 key in `plugin/pkg/admission/imageverification/cache/cache.go` (FR-023) (depends on T066)
- [X] T068 [US5] Integrate the cache into `dispatch.go`: lookup before any I/O, with actions applied after the lookup; count `apiserver_image_verification_cache_requests_total` hits and misses (depends on T067)
- [X] T069 [US5] Enforce one shared per-request `context.WithTimeout` (default 10 s) across all images, and a global worker semaphore (default 16), in `plugin/pkg/admission/imageverification/dispatch.go` (FR-019)
- [X] T070 [US5] Implement the infrastructure-error classification and `failurePolicy` handling in `plugin/pkg/admission/imageverification/dispatch.go`: `Indeterminate` flows to `ImageVerificationPolicy.spec.failurePolicy`; `Ignore` admits only for infrastructure errors; the denial text uses the `could not verify: <class>` template (FR-024, FR-025)
- [X] T071 [US5] Write the `image-verification.k8s.io/fail-open` annotation and increment `apiserver_image_verification_fail_open_total` on fail-open admissions in `plugin/pkg/admission/imageverification/decision.go` (FR-026, SC-009)

**Checkpoint**: All five stories work independently.

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T072 Regenerate OpenAPI and discovery with `make update`, leaving `api/openapi-spec/` and `api/discovery/` to the generators
- [X] T073 [P] Add the `ImageVerificationConfiguration` config types to `staging/src/k8s.io/apiserver/pkg/apis/apiserver/v1alpha1` only if T023 required a staging-visible API; otherwise note in the PR that the config is plugin-private — Done: config is plugin-private, no staging types needed
- [X] T074 [P] Add the flag and config documentation into the generated flag help text in `cmd/kube-apiserver/app/options/options.go` and a plugin README comment block in `plugin/pkg/admission/imageverification/doc.go`
- [ ] T075 [P] Add an Alpha-tagged smoke test in `test/e2e/apimachinery/` only if a hermetic registry is available (research D14); otherwise record the gap in the PR description — NOT DONE: no hermetic registry available; record the gap in the PR description
- [X] T076 Verify the gate-off invariants (types absent from discovery, no listers, no outbound traffic) via `make test-integration WHAT=./test/integration/apiserver/imageverification GOFLAGS="-run GateOff"`
- [X] T077 Run `hack/verify-boilerplate.sh`, `make update`, and `make verify`, then fix findings
- [X] T078 Run through `specs/001-image-verification-policy/quickstart.md` sections 1–5 and confirm each expected result

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: no dependencies
- **Foundational (Phase 2)**: depends on Setup; blocks all stories
- **US1 (Phase 3)**: depends on Foundational
- **US2 (Phase 4)**: depends on US1's dispatcher (`dispatch.go`, `decision.go`)
- **US3 (Phase 5)**: depends on US1's `policysource.go`; independent of US2
- **US4 (Phase 6)**: depends on US1's verifier interfaces; independent of US2 and US3
- **US5 (Phase 7)**: depends on US1's dispatcher; T065's tenant scenario also needs US3
- **Polish (Phase 8)**: depends on the stories being delivered

### Within Foundational

- T004 → T006 → T007 → T008 → T009
- T010 before T013; T011 and T012 are parallel with it
- T014–T018 are parallel after T008; T019 follows them
- T020 → T021; T027 → T028; T023 → T029

### Within Each Story

- Tests are written first and must fail before implementation
- Verifiers and CEL before the dispatcher; the dispatcher before plugin wiring
- `dispatch.go` and `policysource.go` are edited by several stories, so those tasks are sequential across stories

## Parallel Opportunities

- Foundational: T005 with T004's follow-ups; T011/T012/T013; T014–T018; T022/T023/T024/T025/T030
- US1 tests T032–T035 together; T036/T037/T038 together
- US3, US4 and US5 can proceed in parallel after US1 if staffed, with the shared-file caveat above

## Parallel Example: User Story 1

```text
Task: "Key-based verification unit tests in plugin/pkg/admission/imageverification/verify/key_test.go"
Task: "Attestation tests in plugin/pkg/admission/imageverification/verify/attestation_test.go"
Task: "Key-based signature verification in plugin/pkg/admission/imageverification/verify/key.go"
Task: "DSSE attestation verification in plugin/pkg/admission/imageverification/verify/attestation.go"
Task: "CEL environment in plugin/pkg/admission/imageverification/cel/env.go"
```

## Implementation Strategy

### MVP First (User Story 1 only)

1. Phase 1 and Phase 2
2. Phase 3 (US1)
3. Stop and validate with T034/T035 and quickstart sections 1–3 (enforce path)

### Incremental Delivery

1. Setup + Foundational
2. US1 (MVP) → US2 (rollout path; ship together, both P1)
3. US5 (availability hardening; strongly advised before any real use of `Enforce`)
4. US3 (tenants) and US4 (keyless)
5. Polish

## Notes

- `plugin/pkg/admission/imageverification` cannot move to staging (needs `pkg/credentialprovider`).
- `[P]` tasks touch different files. Several stories edit `dispatch.go`, `policysource.go` and `decision.go`, so those are intentionally not `[P]`.
- Commit after each task or logical group; squash fixups into the commit they fix. Remember the PR AI-disclosure rule from `AGENTS.md`.
