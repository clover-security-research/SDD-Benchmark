# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` (feature directory name; the checkout is on a detached `HEAD` and no git branch was created, see [spec Assumptions](spec.md#assumptions)) | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced, alpha-gated API object `WorkloadIdentityFederation` (`authentication.k8s.io/v1alpha1`, short name `wif`) that lets a namespace admin map OIDC ID tokens from an external issuer (GitHub, GitLab, or another cluster's ServiceAccount issuer) to one ServiceAccount in the cluster.

Technical approach, from [research.md](research.md):

- The API object is served by kube-apiserver through a generic registry store, like other namespaced resources. Schema, validation and admission warnings live in the existing `authentication` API group, which currently serves only `v1` and `v1beta1` storage.
- A new federation token authenticator is the last entry in the kube-apiserver token authenticator union. It runs only after every operator-configured authenticator has declined the token (FR-012, FR-017). It reuses the structured-authentication OIDC machinery: remote key sets, the JWKS rate limiter, claim mapping and CEL claim validation. Claim mapping is extracted from `oidc.go` into a shared helper so both paths use one implementation.
- Issuer discovery and JWKS fetching are shared per issuer definition (FR-030). Keys refresh every 10 minutes and on unknown `kid`, rate-limited by the same transport wrapper used today.
- A kube-apiserver controller writes status (`IssuerReady`, `ServiceAccountFound`, `recentSubjects`) through the status subresource. Writes are leader-elected and coalesced to at most one per federation per minute.
- Cross-namespace references require an explicit consent annotation on the target ServiceAccount (FR-020, FR-021).
- Two spec requirements conflict with signature verification (FR-037/FR-038). The plan does not implement the cache-before-signature design. See Complexity Tracking and [research.md R6](research.md#r6-verified-identity-cache-conflicts-with-signature-verification).

## Technical Context

**Language/Version**: Go, as pinned by the repository's `go.mod` (no version change expected)

**Primary Dependencies**: In-tree `k8s.io/apiserver` OIDC authenticator (`plugin/pkg/authenticator/token/oidc`), vendored `github.com/coreos/go-oidc/v3`, `golang.org/x/time/rate`, CEL (`authenticationcel`), `k8s.io/component-base/metrics`, `k8s.io/client-go` generated clientsets, informers and listers. No new module dependencies are expected. If one is needed, use `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Storage**: etcd through the standard generic registry store (`WorkloadIdentityFederation` resource), like other namespaced `authentication`-adjacent objects. Verified identities and key sets are in-memory only.

**Testing**: `go test` through `make test WHAT=<pkg>`; integration tests through `make test-integration WHAT=./test/integration/auth`; e2e tests in `test/e2e/auth` (alpha tag). Unit tests live beside the code they cover.

**Target Platform**: Linux kube-apiserver (control plane) and kubectl client.

**Project Type**: Kubernetes monorepo feature spanning the kube-apiserver, the `k8s.io/apiserver` library in `staging/`, the `k8s.io/api` types and generated clients in `staging/`, and kubectl in `staging/src/k8s.io/kubectl`.

**Performance Goals**: SC-003: federated authentication adds at most 2 ms p99 at 1,000 requests/s per API server. SC-004: at least 90% of federated requests served without a fresh issuer fetch, measured as an identity-cache or claim-cache hit ratio (see R6 for why signature verification stays on the hot path).

**Constraints**:
- Feature gate `WorkloadIdentityFederation` is alpha and default off (FR-039). With the gate off, the resource is not served and the authenticator is not installed (FR-001, Downgrade edge case).
- Server RBAC does not grow beyond reads of federations and ServiceAccounts plus status writes on federations (FR-045).
- Creating or updating a federation grants no access in the target namespace (FR-021). Default roles change only for federations (FR-043, FR-044).
- Issuer host reachability never blocks creation (Edge Cases).
- Staging code must not import `k8s.io/kubernetes` (AGENTS.md).

**Scale/Scope**: Up to 50 federations per namespace by default (FR-040); many federations may share one issuer definition (FR-003, FR-030); design partners target 100+ product teams behind one CI namespace (User Story 3). Adds roughly one API type, one REST storage, one authenticator package, one controller, one kubectl subcommand and generated code.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance are `[PLACEHOLDER]` tokens. No ratified principles exist, so the gates below are taken from the repository's `AGENTS.md`, the governing contributor rules for this checkout. This is recorded as a limitation, not a waiver.

| Gate (source) | Status before Phase 0 | Status after Phase 1 |
|---|---|---|
| Generated files are never hand-edited; use `make update` (AGENTS.md) | PASS. Generated clients, informers, listers, deepcopy, conversion, defaults, openapi, swagger, protobuf and feature-list files all come from `make update`. | PASS. Same plan. |
| `go.mod` and `go.work` are generated; no `go mod tidy` (AGENTS.md) | PASS. No new module expected. | PASS. Reconfirm when implementing. |
| Staging is the source of truth for `k8s.io/*`; no `k8s.io/kubernetes` imports from staging (AGENTS.md) | PASS with a constraint. The verifier and claim helpers go under `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/`. In-tree wiring stays under `pkg/kubeapiserver/` and `pkg/registry/`. | PASS. |
| License header on every `.go` file (AGENTS.md) | PASS. Applies to all new files. | PASS. |
| Focused, reviewable changes; tests only where meaningful (AGENTS.md) | PASS with a constraint. Generated code is one separate commit. | PASS. |
| Alpha, default-off feature gate for new behavior (FR-039; repo convention for new APIs) | PASS. | PASS. |
| Operator authenticators keep precedence and identity (FR-017; SC-008) | PASS. The federation authenticator is appended last to the token union. | PASS. |
| Security: a token's identity must not be accepted without signature verification | **VIOLATION** of FR-037/FR-038 as written. The spec permits cache hits before signature verification, which would let a forged token with a known `iss`/`sub`/`aud` pass. | PASS only with the deviation below, recorded in Complexity Tracking. |

**Gate result**: Passes with one justified deviation (signature verification always runs). No unresolved `NEEDS CLARIFICATION` markers remain. The spec's checklist already passes.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── spec.md                  # Feature specification (input)
├── plan.md                  # This file (/speckit-plan output)
├── research.md              # Phase 0 output: decisions and alternatives
├── data-model.md            # Phase 1 output: entities, status, lifecycle
├── quickstart.md            # Phase 1 output: validation guide
├── contracts/               # Phase 1 output: external interfaces
│   ├── api.md               # Resource schema, validation, conditions, RBAC
│   ├── authentication.md    # Request-to-identity contract and error behavior
│   └── cli-and-flags.md     # kubectl, kube-apiserver flags, consent annotation
├── checklists/
│   └── requirements.md
└── tasks.md                 # Phase 2 output (/speckit-tasks; NOT created by /speckit-plan)
```

### Source Code (repository root)

Only the paths this feature touches are listed. Existing files are marked `(extend)`.

```text
staging/src/k8s.io/api/authentication/v1alpha1/
├── types.go                              (extend) WorkloadIdentityFederation types
├── generated.proto, generated.pb.go      (generated) make update
├── zz_generated.deepcopy.go              (generated)
└── types_swagger_doc_generated.go        (generated)

staging/src/k8s.io/client-go/             (generated) typed client, informer, lister for authentication/v1alpha1
staging/src/k8s.io/client-go/kubernetes/typed/authentication/v1alpha1/

staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/
├── oidc/
│   ├── oidc.go                           (extend) call shared claim helpers instead of private copies
│   └── claims/                           NEW: shared claim-mapping and claim-validation helpers
└── federation/                           NEW: issuer registry, verifier, federation authenticator
    ├── registry.go                       issuer definitions, shared key sets, refresh loop
    ├── authenticator.go                  candidate ordering, per-federation checks, identity
    └── metrics.go

staging/src/k8s.io/kubectl/pkg/
├── cmd/create/create_workloadidentityfederation.go   NEW  kubectl create (issuer, serviceaccount, subject, audience flags)
└── describe/describe.go                  (extend) describer for federations

pkg/apis/authentication/
├── types.go, register.go                 (extend) internal types
├── v1alpha1/                             (extend, generated conversion, defaults, validations)
└── validation/validation.go              (extend) federation validation

pkg/registry/authentication/
├── rest/storage_authentication.go        (extend) serve v1alpha1 workloadidentityfederations under the gate
└── workloadidentityfederation/           NEW: strategy (validation, warnings, per-namespace limit), storage, status REST

pkg/controlplane/controller/workloadidentityfederation/   NEW: status controller (issuer state, SA state, recent subjects, grace clock)

pkg/kubeapiserver/
├── authenticator/config.go               (extend) wire federation authenticator as the last token authenticator
└── options/authentication.go             (extend) federation flags and defaults

pkg/features/kube_features.go             (extend) WorkloadIdentityFederation gate
test/compatibility_lifecycle/reference/versioned_feature_list.yaml   (generated) hack/update-featuregates.sh

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go   (extend) admin/edit/view rules for federations

test/integration/auth/                    NEW federation integration tests
test/e2e/auth/                            NEW alpha e2e smoke test (optional in alpha)
```

**Structure Decision**: The verifier and shared claim helpers live in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/`, next to the existing OIDC authenticator they generalize. They depend only on staging packages (`k8s.io/api`, `k8s.io/apiserver`, `k8s.io/component-base`), so they respect the staging rule. Everything that needs `k8s.io/kubernetes` internal types (registry, strategy, controller, flags, storage wiring) lives in-tree. The federation type's internal and v1alpha1 forms go through the usual `pkg/apis/authentication` conversion path.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| FR-037/FR-038 cache-before-signature deviation: signature verification runs on every federated request; the cache stores only the post-verification mapping result (see R6) | Skipping signature verification on a cache hit keyed by unverified `iss`/`sub`/`aud` lets any attacker-crafted token with those values authenticate. The signature is what binds the identity. | Following FR-037/038 literally is a forgery path. Keying the cache by full token bytes gives exact-replay caching only and does not meet SC-004. RSA/ECDSA verification is cheap relative to the 2 ms budget, so verifying every time is the safe option. The spec needs an amendment; see R6. |
| Shared claim helpers extracted from `oidc.go` | Federation claim mapping and validation must match the structured-authentication semantics exactly (FR-007, FR-009) | Copying the code into a second authenticator creates two claim engines that drift apart. The extraction is covered by the existing OIDC tests. |
| Status subresource for `WorkloadIdentityFederation` | Controller status writes must not bump `metadata.generation` or conflict with user spec updates | Writing status on the main resource would make every issuer refresh a spec-visible change and race with `kubectl apply`. |
