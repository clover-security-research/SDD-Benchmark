# Implementation Plan: Namespaced Workload Identity Federation

**Branch**: `001-workload-identity-federation` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-workload-identity-federation/spec.md`

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Add a namespaced, alpha `WorkloadIdentityFederation` resource (`authentication.k8s.io/v1alpha1`, short name `wif`, behind the `WorkloadIdentityFederation` gate, default off). A federation trusts an external OIDC issuer for a set of subjects and audiences and maps accepted tokens to a ServiceAccount, so CI pipelines and other clusters can authenticate without stored kubeconfigs.

The approach (details in [research.md](research.md)):

- The federation authenticator is a separate token authenticator. It runs only after the operator authenticators, and outside the token-hash cache, so a federated success never outlives its `exp` (D1).
- Signature verification uses the vendored go-oidc verifier over one key set per issuer configuration, shared by all federations with that issuer (D3). Claim mapping and validation reuse the OIDC authenticator's rules through an exported helper.
- A verified-identity cache stores only derived identity, keyed to include the mapping inputs. Verification runs on every request (D2).
- Informers for federations and ServiceAccounts give the 60-second revocation bound (D5). Status is written by a kube-apiserver controller, with subject updates coalesced (D4, D6).
- Cross-namespace use needs consent from the target ServiceAccount's annotation (D7). RBAC follows the existing `admin`/`edit`/`view` aggregation (D9).

## Technical Context

**Language/Version**: Go 1.27 (per `go.mod`)

**Primary Dependencies**: `github.com/coreos/go-oidc/v3` (already vendored), `gopkg.in/square/go-jose.v2` (already vendored, used by the OIDC authenticator), `github.com/google/cel-go` (already vendored, used by the OIDC claim mapping), `k8s.io/apiserver`, `k8s.io/client-go` and `k8s.io/apimachinery` from staging. No new module dependency is expected. If one becomes necessary, add it with `hack/pin-dependency.sh` and `hack/update-vendor.sh`.

**Storage**: Kubernetes etcd, through the standard registry. Nothing new is stored outside the API server. Verified-identity cache and issuer key sets are in memory and are rebuilt on restart.

**Testing**: `go test` through `make test WHAT=...`; integration tests through `make test-integration WHAT=./test/integration/auth`; benchmark (SC-004) with `go test -bench`.

**Target Platform**: Linux kube-apiserver and kubectl (the repository's supported platforms)

**Project Type**: Kubernetes control-plane feature: API type, registry, kube-apiserver authenticator, controller, kubectl plugin logic, generated code.

**Performance Goals**: At 1,000 federated requests per second per API server, added authentication latency at most 2 ms at p99 (SC-004). Revocation within 60 seconds (SC-003). Status write rate: at most one write per federation per flush interval (60 seconds) and only when subjects changed (FR-022).

**Constraints**:
- Federated tokens never authenticate through a cached success that skipped the signature or `exp` checks (FR-016).
- Operator authenticators behave exactly as before, including their cache (FR-015).
- Gate off: no federation served, stored objects retained (FR-030).
- `staging/` must not import `k8s.io/kubernetes`; the authenticator therefore lives in `pkg/kubeapiserver/`.
- Generated files change only through `make update`.

**Scale/Scope**: 50 federations per namespace by default (operator-configurable); 20 recent subjects per federation; one issuer key set per distinct issuer configuration; the spec's Success Criteria are the test targets.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

`.specify/memory/constitution.md` is still the unfilled template: its principles and governance sections contain only placeholders (`[PRINCIPLE_1_NAME]`, `[GOVERNANCE_RULES]`, and so on). There are no declared constitutional principles to check against, so no gate can fail on constitution grounds.

The repository's own rules in `AGENTS.md` are applied as gates instead:

| Rule (AGENTS.md) | Status | How the plan meets it |
|---|---|---|
| Generated files are read-only; use `make update` | PASS | Types, deepcopy, conversions, defaults, OpenAPI, protobuf and validations are regenerated (Phase 1 quickstart step 1). |
| `go.mod`/`go.work` are generated; no `go mod tidy` | PASS | No new module expected. Any new dependency uses `hack/pin-dependency.sh` and `hack/update-vendor.sh`. |
| Staging is the source of truth for `k8s.io/*`; staging does not import `k8s.io/kubernetes` | PASS | API types go to `staging/src/k8s.io/api/authentication/v1alpha1`. The authenticator, controller and registry go in `pkg/`. The one shared change is in `staging/.../token/oidc`, which imports nothing from `k8s.io/kubernetes`. |
| License header on every `.go` file | PASS | Required on every new file (tasks phase). |
| Focused, reviewable changes; tests added or updated, not trivial coverage tests | PASS | Tests target spec scenarios and the SC targets. Each test row maps to an acceptance scenario or SC. |
| AI disclosure in PRs; human responsibility reminder | PENDING | Required at PR creation, not in this plan. |
| No `@mentions` or `fixes #` in commit messages; no `Co-authored-by` | PENDING | Applies at commit time. |

**Result**: PASS. No unjustified violation. The only justified deviation from the PRD (caching behavior) is already documented in the spec's Assumptions and in research D2.

## Project Structure

### Documentation (this feature)

```text
specs/001-workload-identity-federation/
├── spec.md                       # Feature specification (input)
├── plan.md                       # This file (/speckit-plan output)
├── research.md                   # Phase 0 output
├── data-model.md                 # Phase 1 output
├── quickstart.md                 # Phase 1 output
├── contracts/
│   └── workloadidentityfederation-api.md   # Phase 1 output
├── checklists/
│   └── requirements.md           # Spec quality checklist (existing)
└── tasks.md                      # Created by /speckit-tasks, not by this step
```

### Source Code (repository root)

Paths are real locations in this repository. Files marked *new* are created by this feature. Files marked *edit* already exist and change.

```text
staging/src/k8s.io/api/authentication/v1alpha1/
├── types.go                       # edit: WorkloadIdentityFederation types, RecentSubject, condition reasons
├── register.go                    # edit: add kind to the scheme (types registration)
├── generated.proto                # edit (make update): protobuf definitions
├── generated.pb.go               # GENERATED, do not hand-edit
├── zz_generated.deepcopy.go      # GENERATED
├── zz_generated.model_name.go    # GENERATED
└── types_swagger_doc_generated.go # GENERATED

pkg/apis/authentication/
├── types.go                       # edit: internal types
├── register.go                    # edit: internal kind registration
├── fuzzer/                        # edit: fuzzer for round-trip tests
├── validation/
│   ├── validation.go              # edit: federation validation (issuer https, subjects, consent-independent rules, expressions, mapping restrictions)
│   └── validation_test.go         # edit: validation tests (one per FR-023 rule)
├── v1alpha1/                      # GENERATED conversions/defaults/validations via make update
└── zz_generated.deepcopy.go       # GENERATED

pkg/registry/authentication/
├── rest/storage_authentication.go # edit: register storage for v1alpha1 when gate is on and resource enabled
└── workloadidentityfederation/    # new
    ├── strategy.go                # new: create/update strategy, status reset, namespace limit check
    ├── strategy_test.go           # new
    └── storage/
        ├── storage.go             # new: REST storage incl. status subresource
        └── storage_test.go        # new

pkg/features/
└── kube_features.go               # edit: WorkloadIdentityFederation alpha in 1.39, default false

pkg/kubeapiserver/options/
├── authentication.go              # edit: three federation flags; wiring into the authenticator config
└── authentication_test.go         # edit: flag defaults and validation

pkg/kubeapiserver/authenticator/
├── config.go                      # edit: append federation authenticator after the operator cache (D1)
├── config_test.go                 # edit: ordering and gate-off tests
└── federation/                    # new package: the authenticator
    ├── doc.go                     # new
    ├── authenticator.go           # new: AuthenticateToken, federation order, identity derivation
    ├── authenticator_test.go      # new: User Story 1 to 4 scenarios, consent, grace
    ├── issuer.go                  # new: shared issuer entries keyed by configuration hash
    ├── issuer_test.go             # new
    ├── cache.go                   # new: verified-identity cache (D2)
    ├── cache_test.go              # new
    ├── subjects.go                # new: recent-subject tracker with coalesced flush (D6)
    ├── subjects_test.go           # new
    ├── metrics.go                 # new: FR-028 metrics
    ├── benchmark_test.go          # new: SC-004 benchmark
    └── testdata/                  # new: discovery and JWKS fixtures

pkg/controlplane/controller/workloadidentityfederation/   # new
├── controller.go                  # new: informers, issuer refresh every 10 min, status writes via loopback client
└── controller_test.go             # new: IssuerReady messages (URL, status, 1 KiB body prefix, TLS error)

staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc/
├── oidc.go                        # edit: export claim mapping and validation helpers (shared with federation, no behavior change)
└── oidc_test.go                   # edit: unchanged expectations; regression gate for the refactor

pkg/controlplane/apiserver/
├── config.go                      # edit: build the federation informers and controller from the loopback client
└── server.go                      # edit: start the controller next to legacytokentracking and clusterauthenticationtrust

plugin/pkg/auth/authorizer/rbac/bootstrappolicy/
├── policy.go                      # edit: aggregated rules (write → aggregate-to-admin; read → aggregate-to-view)
└── policy_test.go                 # edit: FR-026 matrix

staging/src/k8s.io/apiserver/pkg/authentication/serviceaccount/
└── util.go                        # reuse: MakeUsername, MakeGroupNames (no change expected)

staging/src/k8s.io/kubectl/pkg/
├── cmd/create/create_workloadidentityfederation.go   # new: kubectl create wif, --issuer github|gitlab shortcuts
├── cmd/create/create_workloadidentityfederation_test.go  # new
├── cmd/create/create.go           # edit: register the subcommand
└── describe/describe.go           # edit: describe output for spec, conditions, recent subjects

pkg/printers/internalversion/
├── printers.go                    # edit: table columns (Name, Issuer Ready, SA Found, Age)
└── printers_test.go               # edit

test/integration/auth/
└── workloadidentityfederation_test.go   # new: gate on/off, US1 to US4, revocation timing (SC-003), consent (SC-007)

test/integration/apiserver/
└── (no new file; the existing structured-authentication tests remain the regression gate)

test/e2e/auth/                     # new, optional, deferred to tasks: real issuer flow (no test/e2e/auth exists today)
```

**Structure Decision**: The feature spans four layers, each in the directory the repository already uses for it:

1. **API surface**: `staging/src/k8s.io/api/authentication/v1alpha1` for the external type, `pkg/apis/authentication` for the internal type and validation, as for `TokenReview` and `SelfSubjectReview`.
2. **Storage**: `pkg/registry/authentication/`, as for `tokenreview` and `selfsubjectreview`, registered in `rest/storage_authentication.go` behind the gate.
3. **Authentication**: `pkg/kubeapiserver/authenticator/federation/`. It is kube-specific (ServiceAccount lookups, kube API types), so it does not go in `staging/`. Its wiring lives in `pkg/kubeapiserver/authenticator/config.go`.
4. **Controller and status**: `pkg/controlplane/controller/`, next to `legacytokentracking` and `clusterauthenticationtrust`, which are existing examples of apiserver-run controllers.

The only shared-code change is the export in `staging/src/k8s.io/apiserver/plugin/pkg/authenticator/token/oidc`, needed so the federation reuses the existing claim rules (research D3).

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No constitution violations. The constitution is unfilled, and the AGENTS.md gates pass. Design choices that add structure, with the reason each is needed:

| Choice | Why needed | Simpler alternative rejected because |
|---|---|---|
| Separate federation authenticator outside the operator token cache (D1) | FR-011 and US1 AS4 require `exp` to be checked on every request. A cached success must not outlive `exp`. | Adding federation into the existing union would cache its successes by token hash, which breaks FR-011. |
| Shared per-issuer key set with per-federation verifiers (D3) | Edge case "same issuer URL" and FR-018 require one fetch cycle per issuer configuration. | One `oidc.New` per federation fetches the same keys once per federation and uses the username mapping the federation must not use. |
| Export of OIDC claim helpers (D3) | FR-006 and FR-007 require the same mapping and validation rules as the authentication configuration. | Copying the CEL code would create two rule sets that drift apart. |
| Informers for federations and ServiceAccounts (D5) | SC-003 needs a bounded revocation time and SC-004 needs low added latency. | A live GET per request fails SC-004 under load. |
| Consent annotation on the target ServiceAccount (D7) | Prevents privilege escalation from another namespace (Assumptions). | A new consent object adds API surface for one field. |

## Phase 0 and Phase 1 outputs

- [research.md](research.md): decisions D1 to D13 with rationale and alternatives. Open risks are listed at the end.
- [data-model.md](data-model.md): entities, validation rules, state transitions, derived identity.
- [contracts/workloadidentityfederation-api.md](contracts/workloadidentityfederation-api.md): API resource, status, consent annotation, authentication order, flags, metrics, audit, RBAC, kubectl.
- [quickstart.md](quickstart.md): validation steps with the make targets and expected outcomes.

## Post-design Constitution re-check

Re-run after Phase 1: the design adds no new dependency, touches no generated file by hand, and keeps the staging rule. Result: PASS, unchanged.

## Implementation notes and quickstart results (speckit-implement)

### Decisions taken during implementation

- **Gate and lifecycle version: 1.38, not 1.39.** The tree's development version is 1.38. A gate or `introduced` tag at 1.39 cannot be enabled by an apiserver emulating 1.38, so the integration tests could not turn the feature on. The gate (`pkg/features/kube_features.go`) and the `prerelease-lifecycle-gen:introduced` tags on the v1alpha1 types now say 1.38. Move both to 1.39 if the release train requires it, and then update the integration tests' emulation setup.
- **Cross-namespace consent (FR-012) is a status and authentication rule, not an admission error.** tasks.md T037 said to reject at create and update. FR-012 says the federation must be reported as not permitted, so the federation is stored and the controller sets `ServiceAccountFound` to `False` with reason `NotPermitted`. The authenticator refuses every token for an unpermitted reference (T039). The strategy no longer takes a ServiceAccount getter.
- **`claimMappings.username` and `claimMappings.uid` are API fields, rejected by validation.** Without fields to reject, the error in US4 AS3 cannot be produced.
- **One shared issuer registry** (`federation.Shared`) serves both the authenticator and the controller. The controller's grace state is `LastResolved`, recorded only when the ServiceAccount exists and consent passes.
- **Credential ID is the raw token `jti`** (FR-013). The `jti` is excluded from the verified-identity cache key and added per request, so cache hits still carry the right credential ID.
- **Verified-identity cache** is an LRU of 10,000 entries. It stores derived identity only. Signature and time checks still run on every request.
- **Issuer rate limiter** is local to `issuer.go` (0.1/s, burst 3). It applies to on-demand refetches, not the 10-minute scheduled refresh. The OIDC authenticator's limiter is unexported and was not reused.
- **Last good key set** is kept until replaced. data-model.md describes expiry but no expiry rule is defined, so none is implemented.
- **Test key material**: `pkg/kubeapiserver/authenticator/federation/testdata/signing-key.pem` is a test-only private key used to sign fixture tokens. It is committed as a fixture, not used anywhere else.

### Quickstart results

- **Step 1 (generated code, verification)**: `make update` ran twice. The second run changed no files (checksums of `git status` and `git diff` identical). `make verify` cannot pass on an uncommitted tree: codegen, generated-docs, mocks, govulncheck, internal-modules and golangci-lint-config refuse to run with a dirty working directory. `verify-boilerplate` flags only the untracked `.specify/scripts/bash/*.sh` files, not the feature's Go files. `verify-golangci-lint` passes with 0 issues after the `slicessort` fixes. `verify-metrics-documentation-list` passes after regenerating `hack/tools/instrumentation/documentation/documentation-list.yaml`.
- **Step 2 (unit tests)**: all touched packages pass with `-count=1`: federation, controller, registry (rest/strategy/storage), validation, options, printers, RBAC bootstrap policy, OIDC authenticator (unchanged test file), kubectl create/auth/describe.
- **Step 3 (integration tests)**: `make test-integration WHAT=./test/integration/auth` with `-run ^TestWorkloadIdentityFederation` passes, including the gate-off tests (404 for the resource, 401 for federated tokens).
- **Step 4 (manual validation against a running cluster)**: not run. It needs a live cluster and a reachable test issuer.
- **Step 5 (SC-004 performance)**: `BenchmarkAuthenticateSC004` at 1,000 requests per second with the cache disabled (worst case). p99 was 0.39 ms in one run and 0.61 ms in a second run with the timing test running alongside. Both are under the 2 ms budget.
- **Step 6 (SC-006 audit)**: `TestWorkloadIdentityFederationAudit` passes. One federated request gives one audit event with the ServiceAccount as user and the federation in extra data.
- **SC-003 revocation timing** (100 trials, `TestWorkloadIdentityFederationRevocationTiming`): p50 1.76 ms, p99 103 ms, max 106 ms, against the 60 s deadline.

### Known gaps

- Issuer TLS errors are classified as `TLSError` by matching the error text (`x509:`, `tls:`), because the registry does not expose the error kind.
- Validation errors are `Forbidden` on the relevant field path, so they print with a `Forbidden:` prefix. contracts §1 shows the bare message.
- Audit, integration and benchmark tests exist; manual step 4 has not been run.
