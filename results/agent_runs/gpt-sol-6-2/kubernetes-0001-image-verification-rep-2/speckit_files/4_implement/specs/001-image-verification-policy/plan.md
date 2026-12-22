# Implementation Plan — Image Signature and Attestation Verification Policy

**Branch** `001-image-verification-policy` (Spec Kit identifier, detached HEAD at `d576041686e`)  
**Date** 2026-12-08  
**Input** [Feature specification](spec.md)

## Summary

Add an opt-in kube-apiserver validating admission plugin for Pod image signatures and attestations. Store policies and binding resources in the native policy API. Resolve applicable bindings, trust and registry authorization from current state, verify immutable digest-associated evidence, and report each evaluation in audit, warnings and metrics. Keep an apiserver-local cache of definitive decisions.

## Technical Context

| Area | Design |
| --- | --- |
| Language | Go 1.27.0, as declared by the checkout |
| Dependencies | Kubernetes admission, API machinery, CEL and client-go informers. Existing distribution reference parser and OCI digest libraries. Proposed maintained Sigstore/cosign Go verification and compatible registry libraries via Kubernetes pin/vendor tooling. |
| Storage | Native etcd-backed policies and bindings, CRD-backed TrustBundles, existing ConfigMaps and Secrets, bounded in-memory decisions per apiserver. |
| Testing | Go table tests, generated API verification, real apiserver/etcd integration with a local TLS registry and private Sigstore fixtures, and a focused release validation exercise. |
| Platform | kube-apiserver on standard Kubernetes control planes, including private registry and air-gapped deployments. |
| Performance | Default shared 10-second request budget. Default five-minute decision TTL. Zero external calls for unmatched requests and equivalent digest cache hits. |
| Constraints | Post-mutation validation, digest-pinned enforcement, scoped trust and egress, bounded network and CEL work, gate disabled by default. |
| Scope | Pod CREATE and UPDATE including ephemeral-container updates, all container classes, policy enrollment, evidence verification and observability. |

## Constitution Check

**Before research** — The checked-in constitution is an unfilled template. Apply the Kubernetes contributor and repository rules supplied for this checkout. Plan native API and staging boundaries, API generation, relevant tests, and dependency pinning through repository tooling.

**After design** — Pass. Public types are staged and the core-aware plugin stays in the main repository. Native REST resources follow existing generation and registration patterns. New Go files require the Kubernetes header. Dependency updates use `hack/pin-dependency.sh` and `hack/update-vendor.sh`; artifacts use `make update`. The additional cluster binding kind supplies an operator-only lifecycle using normal resource scope. Integration coverage exercises the admission chain and trust/authorization boundaries.

## Project Structure

```text
specs/001-image-verification-policy/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   ├── api.md
│   └── admission.md
└── quickstart.md
```

| Repository location | Planned change |
| --- | --- |
| `staging/src/k8s.io/api/policy/v1alpha1/`, `pkg/apis/policy/` | External types, internal types, scheme install, defaults, conversions and validation. Generate staged clients/informers and API artifacts. |
| `pkg/registry/policy/`, `pkg/controlplane/instance.go` | REST strategies and authorization, discovery and gate-controlled storage. |
| `pkg/features/`, `pkg/kubeapiserver/options/plugins.go`, `cmd/kube-apiserver/app/options/`, `pkg/controlplane/apiserver/` | Alpha gate and lifecycle, plugin ordering and initialization, server flags and configuration plumbing. |
| `plugin/pkg/admission/imageverification/` | Kubernetes-aware binding and parameter resolution, scoped credentials, verifier, bounded cache and metrics. Keep reusable machinery in its owning package and avoid staging dependencies on the main repo. |
| `test/integration/apiserver/imageverification/` | API server, TLS registry and trust fixture scenarios. Include the Alpha TrustBundle CRD manifests in the implementation's operator assets and exercise their installation here. |

## Design and sequencing

1. Register the API, feature gate, storage and generated machinery. Validate globs, trust modes, delegation, actions, CEL and reference ownership at write time. Gate both resource serving and admission behavior, following API runtime-config conventions for Alpha.
2. Wire the validating plugin with informers and initial readiness checks. Treat unavailable policy/binding snapshots as admission infrastructure errors until initial synchronization. Resolve policies and select bindings using immutable namespace names for mandatory scope. Evaluate regular, init and ephemeral images from the final Pod on matching requests. Run every applicable binding within one deadline. Record unevaluated matches on exhaustion and apply each binding's failure policy.
3. Implement reference normalization, scoped transport and credential lookup, OCI evidence discovery and Sigstore verification. Compile CEL per policy revision. Authenticate evidence before predicate evaluation. Enforce requires a digest even when other actions are configured. Distinguish evidence violations from transport and evaluation errors.
4. Add bounded TTL caching and deterministic audit, warnings and denial messages. Construct the cache key only after resolving the effective authorization and trust state. Enforce request cancellation, concurrency and evidence-size limits. Measure latency and cache behavior.
5. Validate the API, admission wiring and default-off behavior with the [quickstart](quickstart.md). Exercise SC-001 through SC-006, including owner isolation, rotation, private registry authorization, timeout and enabled/disabled discovery. Validate generated outputs using the repository commands.

Detailed design decisions are in [research](research.md), field and state definitions in [data model](data-model.md), and operator-facing boundaries in the [API](contracts/api.md) and [admission](contracts/admission.md) contracts.
