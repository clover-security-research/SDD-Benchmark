---
description: "Implementation checklist for image verification at Pod admission"
---

# Tasks: Image Signature & Attestation Verification Policy

Use [the plan](plan.md) and [specification](spec.md) with the [API](contracts/api.md) and [admission](contracts/admission.md) contracts. Paths are repository-relative. Each model field cited below uses the corresponding row and column wording in [data-model.md](data-model.md).

## Phase 1 — Setup

- [ ] T001 Pin compatible go-containerregistry, cosign and sigstore-go releases with `hack/pin-dependency.sh` and refresh vendoring with `hack/update-vendor.sh`. Verify the root module builds with the checkout's Go version.
- [ ] T002 Build the shared TestImageVerification harness in `test/integration/apiserver/imageverification/imageverification_test.go` with etcd, enabled/default API servers, discovery and sync waits, audit-ID correlation, warning capture, counted loopback TLS fixtures and cleanup. Register the named scenarios from quickstart.md as they land.

## Phase 2 — Foundational API and activation

- [ ] T003 [P] Declare the versioned default-off Alpha gate in `pkg/features/kube_features.go`. Use the checkout's feature version conventions for the planned Alpha behavior.
- [ ] T004 [P] Define public policy, binding and list types and register the distinct wire group in `staging/src/k8s.io/api/policyverification/v1alpha1/types.go`, `register.go` and `doc.go`. Follow contracts/api.md and data-model.md fields `Policy.Cluster name`, `Policy.UID`, `Policy.resourceVersion`, `Policy.image globs`, `Policy.Pod constraints`, `Policy.trust union`, `Policy.optional parameter kind`, `Policy.predicate requirements`, `Policy.actions`, `Policy.failure policy`, `Binding.Namespace`, `Binding.name`, `Binding.UID`, `Binding.resourceVersion`, `Binding.policy name`, `Binding.optional Pod constraints` and `Binding.named parameter reference`.
- [ ] T005 Add internal types and registration in `pkg/apis/policyverification/types.go` and `register.go`, conversion registration and defaults in `pkg/apis/policyverification/v1alpha1/register.go` and `defaults.go`, and scheme installation in `pkg/apis/policyverification/install/install.go`.
- [ ] T006 Implement field-specific create/update validation in `pkg/apis/policyverification/validation/validation.go`. Share whole-reference glob and bounded boolean predicate compilation with the plugin through `pkg/apis/policyverification/validation/compiler.go`. Cover selectors, trust alternatives, PEM, profiles, kinds, scoped refs, actions and defaults per contracts/api.md.
- [ ] T007 Implement cluster policy and namespaced binding strategies and REST stores under `pkg/registry/policyverification/imageverificationpolicy/strategy.go`, `imageverificationpolicybinding/strategy.go` and each resource's `storage/storage.go`. Authorize binding parameter reads on create/update using the admissionregistration pattern and validate against the referenced kind's scope.
- [ ] T008 Wire scheme and REST storage into `pkg/controlplane/import_known_versions.go` and `pkg/controlplane/instance.go`; require both gate and runtime version for serving. Register generator inputs including `hack/update-codegen.sh` as needed and run `make update` for conversions, clients, informers, protobuf, apply configurations, discovery-related metadata and OpenAPI.
- [ ] T009 Implement the three flags, defaults and startup validation from contracts/admission.md in `cmd/kube-apiserver/app/options/options.go` and `validation.go`. Load versioned operator profiles, allowed origins and instance registry credentials via admission configuration in `plugin/pkg/admission/imageverification/config.go`.
- [ ] T010 Register and initialize the validating plugin via `pkg/kubeapiserver/options/plugins.go`, `admission.go` and `plugin/pkg/admission/imageverification/admission.go`. Require usable policy storage when enabled, namespace-index bindings and gate readiness on informer sync. Keep ImagePolicyWebhook independently configurable.
- [ ] T011 Verify scope, CRUD/list/watch, discovery, defaults, round trips, Invalid field errors and gate-off compatibility in `test/integration/apiserver/imageverification/api_test.go`. Verify the gate-off server performs zero verification reads.

## Phase 3 — US1 Require signed builds and provenance (P1, MVP)

**Independent test.** Admit a controller-created Pod unchanged with trusted inline-key evidence. Deny a missing init-container predicate and unsigned ephemeral update. Observe zero evidence reads outside scope.

- [ ] T012 [P] [US1] Add GateAndScope, SignedBuild and PodUpdates scenarios in `test/integration/apiserver/imageverification/signedbuild_test.go` using signatures and DSSE statements for two predicate types, both discovery formats and the candidate variations in quickstart.md.
- [ ] T013 [P] [US1] Add RegistryCredentials scenarios in `test/integration/apiserver/imageverification/credentials_test.go` covering source priority, rotation, authorized origins, anonymous access and sanitized failures.
- [ ] T014 [US1] Implement request matching in `plugin/pkg/admission/imageverification/matching.go` for main Pod CREATE/UPDATE and ephemeralcontainers UPDATE including dry run. Apply exemption first, intersect binding namespace, old/new selectors and resource rules, handle inactive policies, and reuse compiled matchers by UID/version until superseded. Collect data-model.md fields `Image occurrence.Container class and name`, `Image occurrence.submitted reference`, `Image occurrence.canonical reference` and `Image occurrence.optional resolved digest` from all three lists using ParseImageName.
- [ ] T015 [US1] Resolve ordered registry credentials in `plugin/pkg/admission/imageverification/credentials.go` using existing keyring helpers and local object revisions. Implement data-model.md fields `Evidence access context.Namespace`, `Evidence access context.registry/repository`, `Evidence access context.ordered applicable credential source identities and revisions`, `Evidence access context.ServiceAccount and instance configuration generations` and `Evidence access context.endpoint restrictions`.
- [ ] T016 [US1] Implement context-aware registry reads in `plugin/pkg/admission/imageverification/registry.go` with per-submission tag resolution, direct submitted digests, paginated OCI referrers and legacy cosign fallback. Constrain challenge audiences, links and redirects before forwarding credentials. Distinguish authentication exhaustion or interrupted searches from completed empty results.
- [ ] T017 [US1] Verify inline PEM signatures and signed attestations via library adapters in `plugin/pkg/admission/imageverification/verifier.go`. Implement data-model.md fields `Evidence.Resolved manifest digest`, `Evidence.signature or signed statement`, `Evidence.signer material`, `Evidence.predicate type and predicate` and the selected mode's `Evidence.required chain/log proofs`. Evaluate bounded CEL on authenticated predicates, accept any qualifying candidate per requirement and classify incomplete searches per research.md.
- [ ] T018 [US1] Connect matching, trust, credentials and verification in `plugin/pkg/admission/imageverification/admission.go`. Enforce one earlier-of-request-or-configured deadline including queue time, bounded work, cancellation and request-local duplicate reuse. Preserve submitted fields, aggregate all bindings, apply Enforce and Fail/Ignore independently, and return actionable Forbidden details. Exercise the US1 checkpoint with inline trust.

## Phase 4 — US2 Stage and audit enforcement (P2)

**Independent test.** Submit one violation under Warn, Audit and Enforce on the same server. Check response, audit event and observed digest after each promotion.

- [ ] T019 [P] [US2] Add RolloutAndAudit and OutageAndRecovery in `test/integration/apiserver/imageverification/rollout_test.go`, including overlapping bindings, skip removal, repeated warnings, audit on hits, metric deltas, cancellation and recovery.
- [ ] T020 [P] [US2] Add CacheAndTags in `test/integration/apiserver/imageverification/cache_test.go` with counted transports and a fake clock for pinned allows/denials, tag movement, TTL zero/expiry, policy and input changes.
- [ ] T021 [US2] Implement bounded absolute-TTL LRU reuse in `plugin/pkg/admission/imageverification/cache.go` for data-model.md fields `Cached result.Digest`, `Cached result.normalized repository`, `Cached result.policy UID/revision`, `Cached result.binding and parameter identities/revisions`, `Cached result.effective trust and access fingerprints`, `Cached result.outcome`, `Cached result.reason and expiry`. Probe after resolution, check generations before publication and exclude incomplete or unresolved inputs.
- [ ] T022 [US2] Implement deterministic decision JSON, deduplicated warnings, sanitized denials and action aggregation in `plugin/pkg/admission/imageverification/decision.go` for data-model.md field `Request decision.Per-binding findings with submitted references, assessed digests, policy, outcome, disposition and sanitized reason`. Cover every contracts/admission.md disposition, including exemption and unmatched.
- [ ] T023 [US2] Register the five Alpha metric families in `plugin/pkg/admission/imageverification/metrics.go` and wire metrics, cache and decisions through `plugin/pkg/admission/imageverification/admission.go` on hits, misses, skips and failures. Validate counter dimensions, histogram observations and per-request audit output against the operations contract.

## Phase 5 — US3 Delegate team key rotation (P2)

**Independent test.** Rotate A's key as its namespace owner. Verify both signatures in A and B before and after convergence, with no administrator edits during rotation.

- [ ] T024 [P] [US3] Add TeamRotation in `test/integration/apiserver/imageverification/rotation_test.go` covering ConfigMaps, both bundle scopes, equal parameter names, delete/recreate, missing Allow/Deny, unauthorized reads and cross-namespace references.
- [ ] T025 [P] [US3] Publish installable structural CRDs in `test/integration/apiserver/imageverification/testdata/trustbundles.yaml` and `test/integration/apiserver/imageverification/testdata/clustertrustbundles.yaml` and installation instructions in `test/integration/apiserver/imageverification/testdata/README.md`. Implement contracts/api.md schemas for both alternatives and data-model.md fields `Parameter.API group/version/kind`, `Parameter.scope`, `Parameter.name`, `Parameter.UID`, `Parameter.resourceVersion` and `Parameter.validated public keys or identity/root selection`.
- [ ] T026 [US3] Resolve authorized local ConfigMap PEM or named dynamic bundle in `plugin/pkg/admission/imageverification/parameters.go`. Recheck scope on policy change, distinguish absent, wrong-mode and failed reads, and apply missing-input handling only to the affected binding.
- [ ] T027 [US3] Wire immutable delegated material and object generations into `plugin/pkg/admission/imageverification/admission.go` and the existing cache fingerprint. Verify current trust after namespace-local edits and cluster parameter replacement without external reads on equivalent pinned hits.

## Phase 6 — US4 Trust a build identity (P2)

**Independent test.** Use a private root and loopback services. Vary issuer, SAN, root and inclusion proof independently and check the contacted destinations.

- [ ] T028 [P] [US4] Add PrivateIdentity scenarios in `test/integration/apiserver/imageverification/identity_test.go` for signatures and attestations, split-entry mismatches, wildcard punctuation, private-only traffic, redirects and unauthorized delegated profiles.
- [ ] T029 [P] [US4] Implement explicit and delegated profile selection and snapshot construction in `plugin/pkg/admission/imageverification/trust.go` for data-model.md fields `Effective trust.Trust mode`, `Effective trust.authorized keys or issuer/SAN pairs`, `Effective trust.selected trusted root`, `Effective trust.transparency keys` and `Effective trust.allowed service profiles`. Include root/profile revisions in the cache identity.
- [ ] T030 [US4] Implement the keyless adapter in `plugin/pkg/admission/imageverification/keyless.go`. Use configured Fulcio/Rekor and optional authenticated TUF mirror transports, validate signing time, chain, checkpoint and inclusion proof with established libraries, and match exact issuer and whole SAN within one entry. Enforce authorized HTTPS origins on every hop and honor disconnected profiles.
- [ ] T031 [US4] Connect the adapter to both signature and attestation paths in `plugin/pkg/admission/imageverification/verifier.go`. Run PrivateIdentity with inline identities and authorized bundle-selected profiles.

## Phase 7 — Polish and cross-cutting validation

- [ ] T032 Run `make update` through the repository `Makefile`, review generated API and metrics changes, and run focused API, options and plugin unit tests including fake-clock, bounded-work and transport cases. Add missing regression cases in `plugin/pkg/admission/imageverification/verifier_test.go`.
- [ ] T033 Execute `specs/001-verify-container-images/quickstart.md` against etcd, confirm every named subtest ran and check SC-001 through SC-005, including audit correlation, same-replica metrics, the 10s cancellation budget and zero additional reads for warm pinned decisions.

## Dependencies and parallel execution

Setup → foundation → US1 → US2 → US3 → US4 → final validation is the incremental delivery order. US2 supplies the shared cache and observability used by the rotation checkpoint. US4's explicit-identity path can develop against US1 while delegated-profile integration waits for US3. Serialize edits to shared admission wiring.

| Story | Parallel example after its prerequisites |
|---|---|
| US1 | T012 and T013 exercise separate fixture scenarios. |
| US2 | T019 and T020 cover rollout and cache behavior in different files. |
| US3 | T024 can use the agreed bundle schemas while T025 supplies the manifests. |
| US4 | T028 can build private evidence fixtures while T029 implements profile selection. |

## Implementation strategy

Deliver phases 1–3 as the inline-key Enforce MVP. Validate each subsequent story with its independent scenario before integrating the next increment. Run the full quickstart after all four checkpoints. Use the repository boilerplate for new Go sources and regenerate derived files through the repository tooling.
