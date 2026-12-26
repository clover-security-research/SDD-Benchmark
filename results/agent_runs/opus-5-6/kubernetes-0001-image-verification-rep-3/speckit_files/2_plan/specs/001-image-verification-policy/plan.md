# Implementation Plan: Image Signature & Attestation Verification Policy

**Branch**: `001-image-verification-policy` | **Date**: 2026-12-25 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-image-verification-policy/spec.md`

## Summary

Add an Alpha, off-by-default feature to kube-apiserver that verifies cosign/Sigstore signatures and in-toto attestations before a Pod is admitted.

- **API**: five built-in types in a new group `policy.k8s.io/v1alpha1` (policy, namespaced and cluster bindings, namespaced and cluster trust bundles).
- **Enforcement**: one validating admission plugin, `ImageVerificationPolicy`, that matches Pod images to policies and also guards the namespace skip annotation.
- **Engine**: `pkg/imageverification`, holding reference matching, a hardened read-only registry client, offline signature verification, CEL evaluation and the verdict cache.
- **Dependencies**: none added. The Sigstore Go libraries pull in modules this repository bans ([R4](./research.md#r4-no-new-dependencies-narrow-in-tree-verifier)).

## Technical Context

**Language/Version**: Go 1.27 (`go.mod`), target release Kubernetes v1.38

**Primary Dependencies**: Existing only: `k8s.io/apiserver` (admission, CEL, audit, warning), `cel.dev/cel-go`, `github.com/distribution/reference`, `pkg/credentialprovider`, Go standard library crypto and HTTP

**Storage**: etcd through the generic registry for the five types. Verdicts in memory only

**Testing**: `make test`, `make test-integration`, declarative validation tests, Go fuzz targets; in-process TLS registry and signer

**Target Platform**: kube-apiserver on its supported Linux platforms

**Project Type**: Control-plane component plus Kubernetes API

**Performance Goals**: Repeat verification adds <50 ms p99; first verification <3 s p95; no measurable delay for out-of-scope Pods

**Constraints**: 10 s default total deadline; at most 32 requests verifying and 512 MiB evidence in flight; no external call without an in-scope image; no object mutation

**Scale/Scope**: Designed for hundreds of policies and bindings and thousands of namespaces; 32 in-scope images per request

No NEEDS CLARIFICATION items remain. Open judgment calls are marked **Review** in [research.md](./research.md).

## Constitution Check

The constitution is an unfilled template and sets no gates. The rules in `AGENTS.md` are used instead.

| Gate | Before research | After design |
|---|---|---|
| Generated files only through `make update` | Pass | Pass: generated output is listed, never hand-edited |
| No manual `go.mod`/`vendor` changes | Pass | Pass: no module changes at all |
| Staging is the source of truth and never imports `k8s.io/kubernetes` | Pass | Pass: only API types and generated clients are in staging |
| Boilerplate on every Go file; package names lower-case, single word, matching the directory | Pass | Pass |
| Focused, reviewable changes | At risk: large feature | Pass with the delivery order below |
| Relevant tests, no coverage padding | Pass | Pass: vectors in [contracts/evidence.md](./contracts/evidence.md#required-test-vectors) |
| Actionable error messages | Pass | Pass: closed reason set, each with a remedy or cause |

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── api.md           # Kinds, patterns, expressions, RBAC
│   ├── admission.md     # Outcomes, messages, audit, metrics, flags, limits
│   └── evidence.md      # Registry calls, verification steps, test vectors
└── tasks.md             # Created by /speckit-tasks
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/imageverification/v1alpha1/   # NEW doc.go, register.go, types.go
staging/src/k8s.io/api/roundtrip_test.go             # register group
staging/src/k8s.io/client-go/                        # generated clients, informers, listers, apply configs

pkg/apis/imageverification/                          # NEW internal types, install/, fuzzer/, v1alpha1/, validation/
pkg/registry/imageverification/                      # NEW
├── rest/                                            #   storage provider, gated
└── <one package per resource>/{strategy.go,storage/}#   bindings also authz.go for paramRef

pkg/imageverification/                               # NEW engine, no admission types
├── reference/      # normalization, pattern compile and match, literal hosts
├── registry/       # GET-only client, address policy, credentials order, error classes
├── signature/      # DSSE, simple signing, keys, bundle parsing, Rekor SET, certificate identity
├── expression/     # CEL environment, compile, evaluate
├── verifier/       # orchestration, reasons, verdict cache, limits
└── testing/        # in-process registry, CA, log and evidence builders

plugin/pkg/admission/imageverification/              # NEW
├── admission.go    # plugin, readiness, Pod path
├── match.go        # image slots, policy and binding selection
├── exemption.go    # skip annotation and its guard
├── decision.go     # combine, messages, warnings, audit annotation
├── limiter.go
├── metrics/
└── README.md       # operator documentation (FR-048), source for the website page

cmd/kube-apiserver/app/options/                      # flags, validation, gate/runtime-config check
cmd/kube-apiserver/app/server.go                     # plugin initializer
cmd/kube-apiserver/app/aggregator.go                 # group priority
pkg/controlplane/{instance.go,import_known_versions.go}
pkg/kubeapiserver/options/plugins.go                 # register, order, default-on
pkg/features/kube_features.go                        # ImageVerificationPolicy, Alpha 1.38
pkg/printers/internalversion/printers.go
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/policy.go   # gated rules + test data
pkg/api/testing/                                     # install, fuzzer, defaulting, conversion lists
hack/lib/{init.sh,util.sh}                           # group list, package path special case

test/declarative_validation/imageverification/       # NEW
test/integration/imageverification/                  # NEW
test/integration/etcd/data.go
test/compatibility_lifecycle/reference/              # generated feature list
api/                                                 # generated OpenAPI and discovery
```

**Structure Decision**: The most recent built-in group, `lifecycle.k8s.io`, is the template for API, registry and wiring. The engine is separate from the plugin so that crypto and network code can be reviewed, fuzzed and tested without admission machinery.

## Design

### Request path

Full order and outcomes are in [contracts/admission.md](./contracts/admission.md). The essentials:

1. The plugin handles creates and updates of `pods` (all subresources) and `namespaces`.
2. It diffs images per slot, selects active policy/binding pairs, and matches normalized references. Pods with nothing in scope leave here, before any lock, slot or external call.
3. A single context deadline, the earlier of the flag and the request's own, covers everything after.
4. Each evaluation resolves versioned trust inputs, checks the cache, and only then takes a slot and contacts the registry.
5. The verifier returns `Pass`, `Fail(reason)` or `Outage`. The plugin alone applies actions and failure policy, so no lower layer can fail open.

### Security invariants

Each needs a dedicated test.

- `Outage` can be produced only by the registry client, and only for a literal host. Every other error, including unknown ones and panics, is `Fail`.
- The expression evaluator accepts only `AcceptedAttestation` values, constructed only by the signature package.
- A key, trust root or parameter that cannot be resolved denies; an empty key set never reaches verification.
- The connected address is checked on each dial, including redirects and token requests.
- Secrets are read only from the Pod's namespace; API-server credentials require a literal host.
- Verdict keys contain the identity and version of every input; failing keys contain the namespace.
- Tenant-writable objects can add requirements but not remove any.

### Rollout

- Gate off: storage, informers, plugin logic, RBAC rules and exemption guard are all inactive. Stored objects stay in etcd.
- Gate on requires the API to be served; start-up fails otherwise ([R18](./research.md#r18-flags)).
- Before first enabling, operators audit existing skip annotations, because the guard does not act while the gate is off. In an HA control plane, enforcement and the guard are complete only once every API server runs with the gate.
- Rollback: disable the gate. Unverified Pods are admitted again; nothing needs cleaning up.
- Beta criteria: Rekor v2 and RFC 3161 support, decision on Sigstore library reuse, external security review, validated limits and latency targets.

## Requirement Coverage

| Requirements | Where |
|---|---|
| FR-001–003, 005, 011 | API types, validation, strategies |
| FR-004, 006, 007, 009, 012 | `match.go` |
| FR-008 | `reference/`, policy strategy warning |
| FR-010 | Plugin implements only `ValidationInterface` |
| FR-013 | `verifier/`, `registry/` tag resolution |
| FR-014–016 | `registry/`, `signature/`, `verifier/` |
| FR-017, 018 | `expression/`, `verifier/` limits |
| FR-019–025 | Validation, `signature/`, trust resolution in `verifier/` |
| FR-026 | Validation, binding `authz.go`, re-checked at evaluation |
| FR-027–030 | Verdict cache |
| FR-031, 034 | Plugin deadline, `limiter.go` |
| FR-032, 033 | Strategy warning, registry error classes, `decision.go` |
| FR-035–038 | `registry/` |
| FR-039, 043, 044 | `decision.go` |
| FR-040, 041 | `exemption.go` |
| FR-042 | Bootstrap RBAC |
| FR-045 | `metrics/` |
| FR-046, 047 | Feature gate, REST storage provider, server options |
| FR-048 | Plugin `README.md`; kubernetes/website change follows separately |

## Delivery Order

Each step is reviewable alone and leaves the tree passing. Hand-written and generated changes go in separate commits.

1. Feature gate, API types, validation, registry, wiring, RBAC, etcd and round-trip tests.
2. `reference/`, `expression/`.
3. `registry/` with address, credential and error-class tests.
4. `signature/` key-based verification, vectors and fuzz targets.
5. `verifier/` and the plugin: Enforce, cluster bindings, deadline, limits, audit, metrics (**Story 1**). The exemption annotation has no effect yet.
6. Warn and Audit, tag resolution (**Story 2**).
7. Namespaced bindings and delegated keys (**Story 3**).
8. Keyless trust and trust roots (**Story 4**). Until then, creating a keyless policy is accepted and denies.
9. Verdict cache, `Ignore`, concurrency limits (**Story 5**). Until then an outage denies.
10. Exemption guard, then the exemption itself, in one change (**Story 6**).
11. Operator documentation, benchmarks, test-configuration sweep for `AllAlpha`.

Intermediate states are stricter than the final one, never looser. The pull requests need a KEP (the PRD's v1.34 milestone must be corrected), AI-use disclosure, and a human author who has read `CONTRIBUTING.md`.

## Complexity Tracking

No constitution violations. Deliberate complexity:

| Choice | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| In-tree signature verification and registry client | Banned modules in the Sigstore dependency graph; strict network and error rules | Vendoring `sigstore-go` fails the dependency policy and greatly enlarges kube-apiserver |
| Separate from the existing policy framework | Outage-only `Ignore`, same-namespace parameters, external calls | Reuse would weaken FR-026 and FR-033, or change the behavior of existing policies |
| Five kinds instead of the PRD's three | Cluster-wide coverage that tenants cannot remove; tenant bundles without trust roots | Fewer kinds cannot separate the permissions |
| Two flags beyond the spec | Private registry CAs and API-server credentials need a source | Ambient files and environment are implicit and may send the wrong credentials |
