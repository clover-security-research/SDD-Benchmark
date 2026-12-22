# Implementation Plan: Namespaced Admission Webhooks

- **Branch** — `001-namespaced-admission-webhooks` (Spec Kit identifier, checkout detached at `d576041686e`) | **Date** — 2026-12-09 | **Spec** — [spec.md](spec.md)

## Summary

Add two alpha namespaced admissionregistration resources and dispatch matching webhooks through kube-apiserver’s existing admission phases. Platform-controlled membership and grants authorize coverage and outbound requests. Namespace admins manage configurations and recover from outages using scoped pauses and safe diagnostics.

## Technical Context

- **Language/Version** — Go 1.27.0 per root go.mod
- **Primary Dependencies** — Kubernetes apiserver, API machinery, client-go, CEL, component-base metrics, kubectl and Go HTTPS transport
- **Storage** — Built-in etcd resource storage, status subresources and shared per-namespace limit accounting
- **Testing** — Focused Go unit tests, etcd-backed kube-apiserver integration, kubectl command tests and paired latency measurements
- **Target Platform** — kube-apiserver and kubectl, v1.39 alpha target
- **Project Type** — Built-in Kubernetes API and admission behavior, plus CLI
- **Performance Goals** — Under 1 ms added p99 on requests with no applicable namespaced configurations
- **Constraints** — Gate defaults off, preserve stored alpha data, keep platform enforcement, validate coverage and authorization before calls, bound caller-visible diagnostics at 1 KiB
- **Scale/Scope** — Default ten configs across both kinds per namespace, ten entries per config, at most three redirects in the original timeout

## Constitution Check

The repository constitution is an unfilled template. Its example principles add no project-specific gates. Before research and after design, the plan passes the applicable repository gates: staging owns public Kubernetes packages, generated outputs use repository generators, no dependency change is proposed, and relevant tests cover API compatibility, admission and CLI behavior. Keep added Go files licensed and dependencies from staging to the root module out of the design.

## Project Structure

```text
specs/001-namespaced-admission-webhooks/
├── plan.md
├── research.md
├── data-model.md
├── contracts/feature.md
└── quickstart.md
```

```text
pkg/apis/admissionregistration/                         # internal types, conversion, validation and defaults
pkg/registry/admissionregistration/                     # namespaced REST resources and status strategies
pkg/features/                                          # alpha gate
pkg/controlplane/apiserver/                             # serving, runtime configuration and operator flags
pkg/kubeapiserver/options/                             # admission wiring
plugin/pkg/auth/authorizer/rbac/bootstrappolicy/          # aggregate admin and view
staging/src/k8s.io/api/admissionregistration/v1alpha1/    # external types
staging/src/k8s.io/client-go/                           # generated clients, informers and apply configs
staging/src/k8s.io/apiserver/pkg/admission/              # config sources, matching, dispatch and telemetry
staging/src/k8s.io/apiserver/pkg/storage/etcd3/          # atomic shared limit
staging/src/k8s.io/kubectl/pkg/                         # create, describe and admission pause
test/integration/apiserver/admissionwebhook/            # full API server with HTTPS fixtures
```

## Implementation Design

1. Register namespaced resources, status strategies, short names, API schemas and defaults. Gate serving, watches and dispatch independently of storage lifecycle. Wire the three operator flags and aggregate RBAC. Use generation and UID to fence status updates. Run repository code generation for API machinery, clients, OpenAPI and related outputs. Cover both namespace cleanup and serving restoration after gate re-enable.
2. Share initial platform and namespaced mutation dispatch so cross-group reinvocation retains existing semantics. Append deterministically sorted team candidates. Preserve the existing platform match and static source behavior. Authorize effective namespace membership before team matching, and check protected Namespace fields against a tentative post-patch object before accepting any patch operation. Re-evaluate authorization for reinvocations. Keep all validating admission after the final object, including existing policy engines.
3. Reuse v1 AdmissionReview building, matching and response verification. Build isolated HTTPS transport with per-hop policy checks, a single call deadline, and no ambient API server credentials. Authorize Secret access using server-owned revision provenance or a platform grant. Classify failures through each entry’s failure policy. Record safe per-invocation audit data with ordered disambiguation and preserve the request identity.
4. Implement pause handling at dispatch time against the current clock and provide configuration status, coalesced failure events and metrics. Implement CLI creation via both resource names and aliases, typed describe and a narrow pause annotation patch that preserves concurrent changes. Cover authorization and ambiguous names.
5. Validate the full resource lifecycle, ordering and platform enforcement, scope changes, outbound authorization, failure policies, recovery and observation. Run the no-candidate latency acceptance comparison with identical workloads. Use rollout measurements for the organization-specific adoption criteria.

Phase 0 decisions are recorded in [research.md](research.md). Phase 1 defines the [data model](data-model.md), [contracts](contracts/feature.md) and [validation guide](quickstart.md).
