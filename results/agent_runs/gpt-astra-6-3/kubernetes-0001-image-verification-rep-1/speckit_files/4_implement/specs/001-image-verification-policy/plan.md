# Implementation Plan: Image Signature and Attestation Verification Policy

**Branch** `001-image-verification-policy` (Spec Kit identifier, detached HEAD `d576041686e`) | **Date** 2026-12-24 | **Spec** [Feature specification](spec.md)

## Summary

Add gated validating admission to kube-apiserver. Namespace bindings select cluster policy within fixed limits. Resolve selected images, verify digest-bound signatures and statements, then aggregate decisions without mutating Pods. Assurance ends at admission. Strict deployments need pinned images, protected binding and namespace writes, coverage in each namespace and Enforce with Fail.

## Technical Context

- **Language/version** Go 1.27.0 per go.mod, Kubernetes staging modules.
- **Primary dependencies** apimachinery, apiserver admission and CEL, client-go, component-base metrics, OCI and Sigstore clients described in [research](research.md).
- **Storage** Generic REST stores backed by etcd, operator-installed bundle CRDs, bounded in-process caches per server.
- **Testing** Go table tests, fake clock, httptest TLS fixtures and real API server integration with etcd.
- **Target platform and project type** Kubernetes control plane, native Alpha API and admission plugin.
- **Performance and scale** One ten-second external budget per request, five-minute result lifetime, zero registry reads for 50 warm pinned submissions and zero cross-team decisions in 100 alternating requests. Bound workers, response bytes, CEL cost and cache entries. No external I/O for unmatched workloads.
- **Constraints** Disabled by default, private offline trust supported, no webhook, node changes, signing or background Pod reevaluation.

## Constitution Check

Before research, pass. The constitution contains only template placeholders. Apply repository rules for staging boundaries, generated files, licensing and relevant tests. After design, pass. Public types stay in staging without importing Kubernetes internals. Use hack/boilerplate/boilerplate.go.txt for Go sources, hack/pin-dependency.sh and hack/update-vendor.sh for dependencies and make update for generated outputs. No exceptions.

## Project Structure

### Documentation (this feature)

Under `specs/001-image-verification-policy/` keep spec.md, plan.md, [research.md](research.md), [data-model.md](data-model.md), [contracts/admission.md](contracts/admission.md) and [quickstart.md](quickstart.md). Task generation is separate.

### Source code (repository root)

```text
staging/src/k8s.io/api/verificationpolicy/v1alpha1/
staging/src/k8s.io/client-go/
pkg/apis/verificationpolicy/{install,v1alpha1,validation}/
pkg/registry/verificationpolicy/{imageverificationpolicy,imageverificationpolicybinding,rest}/
pkg/controlplane/{import_known_versions.go,instance.go}
pkg/features/
cmd/kube-apiserver/app/options/
pkg/kubeapiserver/options/plugins.go
plugin/pkg/admission/imageverification/{registry,verifier,metrics}/
test/integration/imageverification/
```

### Integration sequence

1. Register the versioned gate, API types, lists, scheme, conversions, defaults, validation and scoped REST strategies. Wire discovery, storage encoding, resource enablement and group priorities. Generate clients, apply configurations, informers, OpenAPI and protobuf. Test round trips, disabled discovery and namespace RBAC. Grant no automatic tenant write privileges.
2. Pass validated server flags through plugin initialization. Start watches only when enabled. Require synchronized selection before serving Pod checks. Handle CREATE and UPDATE of core Pods and UPDATE of pods/ephemeralcontainers after mutation. Exclude unrelated subresources. Use the complete incoming Pod including unchanged images and dry runs. Apply [selection and trust rules](data-model.md) before scheduling network work.
3. Implement injectable resolver, evidence reader, verifier and clock. Share one context deadline across lookups, redirects, retries and concurrent checks. Cancel outstanding work on request cancellation. Keep completed failures when peers time out. Evaluate fixed and delegated requirements separately, then combine per binding. Cache only complete deterministic checks.
4. Emit [contract outcomes](contracts/admission.md) once per request with stable ordering. Exercise isolated TLS services and API admission through [quickstart](quickstart.md). Include malformed input, private-only roots, cache expiry, disabled startup and race tests. Roll out in Audit, review exceptions and coverage, then Warn and Enforce. Disabling the gate stops checks and serving while retaining stored objects.

## Complexity Tracking

No gate violations.
