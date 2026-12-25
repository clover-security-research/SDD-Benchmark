# Implementation Plan: Image signature and attestation verification

**Branch** `001-image-verification-policy` (Spec Kit identifier, detached HEAD at `d576041686e`) | **Date** 2026-12-24 | **Spec** [Feature requirements](spec.md)

## Summary

Add a gated kube-apiserver validator that resolves selected Pod images, verifies signed evidence against binding-specific trust and aggregates decisions without changing the submitted object. See [research](research.md) for release and dependency decisions.

## Technical Context

- **Language and platform** — Go 1.27.0, Kubernetes control plane, built-in API and admission plugin.
- **Dependencies** — apimachinery, client-go, admission policy matching, cel.dev/cel-go, component-base metrics, OCI and Sigstore libraries described in research.
- **Storage** — Standard API storage in etcd, optional bundle CRDs, informer indexes and bounded memory caches per replica.
- **Testing** — Go table tests, fake clocks, local TLS fixtures, real API server and etcd integration tests.
- **Performance and scale** — Index by namespace, coalesce duplicate work within a request, bound worker queues and external calls to one 10s budget. Target 19 warm hits after one cold pinned lookup and zero cross-team errors in 100 alternating requests.
- **Constraints** — Alpha off by default. No mutation, node enforcement, controller template checks, scanning or signing. A tag can move after admission. Strict installations require separate digest pinning, Enforce, Fail and protected bindings and Namespace writes.

## Constitution Check

**Before research — pass.** The constitution contains unfilled template placeholders and no ratified gates. Apply repository rules for staging ownership, dependency management, generated outputs, licensing and substantive tests.

**After design — pass.** Staged code has no reverse Kubernetes imports. Add Go boilerplate from hack/boilerplate/boilerplate.go.txt. Pin new modules with hack/pin-dependency.sh and refresh with hack/update-vendor.sh. Run make update for generated outputs including clients, conversions, API fixtures and feature lists. Review generated diffs and run the [validation guide](quickstart.md). No exceptions required.

## Project Structure

### Documentation (this feature)

```text
specs/001-image-verification-policy/
├── spec.md
├── plan.md
├── research.md
├── data-model.md
├── contracts/
│   └── admission.md
└── quickstart.md
```

### Source Code (repository root)

```text
staging/src/k8s.io/api/imageverification/v1alpha1/   external types
staging/src/k8s.io/client-go/                        generated clients and informers
pkg/apis/imageverification/                          internal types, install, defaults, validation
pkg/registry/imageverification/                      strategies and REST storage
pkg/features/                                        versioned gate
pkg/controlplane/                                    API registration and resource config
pkg/kubeapiserver/options/                           admission order and registration
cmd/kube-apiserver/app/                             flags and configuration injection
plugin/pkg/admission/imageverification/              validator, matching, verification, cache, metrics
test/integration/imageverification/                  API and evidence fixtures, bundle CRD manifests
```

**Structure decision** — Keep orchestration in the Kubernetes plugin and use staged APIs from there. Keep network adapters replaceable for deterministic tests.

## Implementation sequence

1. **API and activation (FR-001–003, 009–010)**. Register schemes, lists, strategies, discovery, OpenAPI and storage. Gate both serving and validation. Require explicit alpha runtime configuration when enabling the gate and reject inconsistent active configurations. Register beside ValidatingAdmissionPolicy before ResourceQuota. Start informers only when enabled and wait for sync before serving protected requests. Grant no automatic tenant writes. Validate references on binding admission and recheck on evaluation after policy changes.
2. **Selection (FR-004–005, 015)**. Filter operations before reads. Apply exemptions, intersect policy and binding matchers, then glob normalized references before parameter or network work. Group repeated locations. Resolve each selected tag once per request in its access scope. Preserve original fields for reporting.
3. **Verification (FR-006–013)**. Build the [effective inputs](data-model.md), enforce transport restrictions, consult cache and evaluate evidence on misses. Include queue time, retries and trust refresh in the shared deadline. Cap response bytes, evidence counts, CEL cost and concurrent work. Cancel on disconnect. Never hold cache locks across I/O. Keep completed violations even when another check times out.
4. **Reporting and rollout (FR-014–017)**. Apply the [contract](contracts/admission.md) across all results, test each action and expose metrics. Start with Audit and Ignore, inspect violations and outages, then tighten actions. To roll back, remove activation bindings under operator control before disabling gate and API serving together. Preserve stored objects for reactivation.

## Complexity Tracking

No gate violations.
