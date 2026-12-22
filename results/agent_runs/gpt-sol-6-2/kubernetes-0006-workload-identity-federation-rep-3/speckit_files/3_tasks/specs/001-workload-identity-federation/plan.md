# Implementation Plan — Namespaced Workload Identity Federation

**Feature** `001-workload-identity-federation` | **Date** 2026-12-09 | [Specification](spec.md)

## Summary

Add a default-off v1.39 alpha authentication API that lets namespace administrators accept external workload tokens as existing ServiceAccounts. Integrate verification after operator authenticators and derive the resulting principal from the live target. Keep issuer I/O and status writes off the request path.

## Technical Context

| Area | Design |
|---|---|
| Language | Go 1.27.0, as pinned by the checkout |
| Dependencies | Existing Kubernetes generic registry, etcd, client-go, component-base metrics, structured authentication CEL and vendored go-oidc primitives |
| Storage | Namespaced built-in API in etcd with a status subresource and transactional indexes. Per-server snapshots, verifier state and bounded positive verification cache |
| Testing | Go unit and benchmark tests, kube-apiserver integration with an HTTPS test issuer and shared etcd, and kubectl command tests |
| Platform | kube-apiserver and kubectl on existing supported platforms |
| Project type | Kubernetes API, control plane and CLI |
| Performance | At 1,000 requests/s per API server, measure p99 delta at or below 2 ms, including fresh credentials |
| Constraints | 60-second distributed revocation, 60-second token skew, 10-minute issuer refresh, 20 subjects per status |
| Scope | One target per grant, default 50 grants per namespace and 15-minute maximum credential reuse |

## Constitution Check

**Before research.** The constitution file is an unfilled template. Apply the repository contributor rules for staged API ownership, generated files, boilerplate and relevant tests. The feature can be designed within those rules.

**After design.** Maintain public types and clients in staging and server wiring in the root module. Generate derived API, client and OpenAPI files through `make update`. Reuse existing dependencies and review interfaces. The transactional index extends federation storage to satisfy concurrent admission and audience invariants. Validate its restore, deletion and gate lifecycle in integration tests.

## Project Structure

| Path | Planned change |
|---|---|
| `staging/src/k8s.io/api/authentication/v1alpha1/`, `pkg/apis/authentication/` | Public and internal types, defaults, conversions and validation |
| `pkg/registry/authentication/` | Gate storage registration, CRUD, status strategy and transactional admission invariants |
| `pkg/features/`, `pkg/kubeapiserver/options/`, `pkg/controlplane/apiserver/` | Alpha gate, validated flags, lifecycle and startup plumbing |
| `pkg/kubeapiserver/authenticator/` | Federated fallback, snapshot lifecycle, issuer verification, status publishing and metrics |
| `staging/src/k8s.io/apiserver/pkg/apis/apiserver/` | Operator policy in structured authentication configuration |
| `plugin/pkg/auth/authorizer/rbac/bootstrappolicy/` | Conditional aggregated namespace rules |
| `staging/src/k8s.io/kubectl/pkg/cmd/create/`, `staging/src/k8s.io/kubectl/pkg/describe/` | Create and describe integration |
| `test/integration/auth/` | API and end-to-end authentication verification |

## Implementation design

1. Register the API and status only when enabled. Apply defaulting, structural and CEL validation, ignored client status on main-resource writes, and ordinary Kubernetes metadata and resource-version handling. Validate namespace cap and destination audience invariants for dry-run and enforce on writes at commit time. Cover feature disable and downgrade with persisted grants.
2. Feed per-server immutable grant, ServiceAccount and policy views with bounded freshness. Index candidates by issuer and audience, ordered by creation time, namespace and name. Evaluate generations on the request path and fail closed on uncertain state. Cancel obsolete verifier workers and invalidate affected state on policy change.
3. Preserve operator authenticator precedence, audience context and error semantics in both request and TokenReview paths. A valid operator result short-circuits federation. When no operator accepts, verify federated JWTs, apply selectors and CEL, validate target and consent, then compose ServiceAccount user info. Keep final federated identity out of any outer token cache that can bypass current eligibility checks.
4. Wire status updates, audit attribution and bounded-label metrics. Serve the existing review representations. Add CLI aliases, flags and output using existing Cobra, REST mapping and describe patterns. Generate API artifacts using the repository workflow.
5. Prove CRUD, concurrency, review and authorization behavior with integration tests. Use multiple API servers to test revocation during ordinary operation and stalled watches. Benchmark fresh and reused tokens separately against an equivalent operator-authenticated baseline. Validate rotation, diagnostics, consent, precedence, cache bounds and role aggregation using the [quickstart](quickstart.md).

[Research decisions](research.md) · [Data model](data-model.md) · [Interface contracts](contracts/interfaces.md)
