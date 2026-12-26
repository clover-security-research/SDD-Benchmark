# Implementation Plan: Image Signature & Attestation Verification Policy

**Feature** `001-verify-container-images` · **Checkout** detached HEAD · **Date** 2026-12-25 · [Specification](spec.md)

## Summary

Add an opt-in validating admission plugin to kube-apiserver. A cluster policy defines the evidence an image needs. Namespaced bindings activate that policy and can select delegated trust material. The plugin evaluates the final Pod presented to validating admission and records the digest it verified. A tag can subsequently move. Workload-controller admission and kubelet image pulls remain separate decisions.

## Technical Context

| Area | Design |
|---|---|
| Language and target | Go 1.27.0 as declared in this checkout. Implement the specification's v1.34 Alpha semantics against this tree. |
| API and persistence | Kubernetes native versioned objects, generic registry strategies and etcd for policies and bindings. Structural CRDs for trust bundles. Shared informers supply local policy, binding and namespace state. |
| Dependencies | Kubernetes api machinery, admissionregistration matching types, apiserver CEL environment, credentialprovider, component-base metrics. Use maintained OCI and Sigstore libraries for registry I/O and verification. Pin dependencies via the repository vendor workflow. |
| Performance | One shared 10s default deadline per admission, including tag lookup, credentials and evidence retrieval. A bounded per-process cache reuses definitive results for 5m by default. A hit for a digest entails zero external verification reads. |
| Scope and scale | Index bindings by namespace, compile matchers and CEL per policy revision, and share work for identical image/input tuples within a Pod. Every applicable binding has an independent outcome. No cluster-wide scan on the request path. |
| Validation | Go unit tests with fake clocks/transports, API round trips and real kube-apiserver integration with etcd and controlled registry/trust fixtures. [Validation guide](quickstart.md) |

## Constitution Check

**Before research — pass.** The constitution in `.specify/memory/constitution.md` contains an unratified template with no project-specific gates. Apply the contributor instructions supplied for this checkout. The feature fits a native Go API and validating admission plugin.

**After design — pass.** Public types originate in staging. Root packages implement storage and admission. Staging dependencies point only to public modules. New Go sources receive the repository license header. Pin additions with `hack/pin-dependency.sh` and `hack/update-vendor.sh`; use `make update` for generated output. The test plan includes behavioral, failure and interoperability cases. No exception is required.

## Project Structure

| Repository path | Planned responsibility |
|---|---|
| `staging/src/k8s.io/api/policyverification/v1alpha1/` | Public types registered under the wire group `policy.k8s.io`. The existing `policy` group serves a different wire name. |
| `pkg/apis/policyverification/`, `pkg/registry/policyverification/` | Internal scheme, conversion, defaulting, validation, REST strategies and cluster/namespaced storage. |
| `pkg/controlplane/`, `pkg/kubeapiserver/` | Install scheme, storage provider and resource configuration. Add discovery, client, informer, OpenAPI and apply-configuration generator inputs. |
| `pkg/features/`, `cmd/kube-apiserver/app/options/`, `pkg/kubeapiserver/options/` | Versioned Alpha gate, flag validation, plugin registration, ordering and initialization. |
| `plugin/pkg/admission/imageverification/` | New validating plugin, trust resolution, verification adapters, local cache and metrics. Keep the existing ImagePolicyWebhook independently configurable. |
| `test/integration/apiserver/imageverification/` | Proposed integration suite and fixtures, including structural CRD manifests for both supported bundle scopes. Supply installable CRD examples with the feature. |

Planning artifacts are in `specs/001-verify-container-images/`: [research](research.md), [data model](data-model.md), [API contract](contracts/api.md), [admission and operations contract](contracts/admission.md) and [quickstart](quickstart.md).

## Implementation sequence

1. **Establish the API (FR-001, FR-002, FR-006).** Install both resources with standard CRUD, list/watch, discovery and RBAC verbs. Enable serving only with the feature gate and Alpha API version enabled. Validate globs, selectors, supported parameter kinds, trust combinations and bounded boolean CEL expressions on create/update. Compile and retain programs by policy UID and resourceVersion. Test decoding, defaulting, validation and scope through the API server.
2. **Activate bindings on the Pod path (FR-002–004, FR-013).** Enable the plugin with the gate and require usable policy storage when active. Block evaluation until required informers sync. Recognize core Pod CREATE and UPDATE on the main resource and UPDATE on ephemeralcontainers, including dry runs. Read the current namespace exemption first. Intersect selectors and resource rules, then match each canonical reference under each binding. Collect original references and locations for diagnostics. Check all three container lists on the proposed Pod, including previously present images. No mutation or remote reads for exempt or unmatched requests.
3. **Resolve trust and verify evidence (FR-005–009).** Restrict delegated reads by configured kind, scope and name. Construct credentials for the target repository, pin tag lookups to the returned digest for subsequent reads on that request, then verify signatures and signed predicates using the selected root and identity. Bound bytes, candidate counts, CEL cost and concurrency. Exhausting processing limits with candidates still unevaluated is indeterminate. An invalid candidate cannot invalidate a different qualifying candidate.
4. **Reuse and aggregate (FR-010–012).** Build the cache identity after local inputs and digest are known. Keep allow/violation results independent of per-request disposition. Evaluate every applicable binding, preserve any denial and emit the decision for each request, including cache hits. The deadline also covers queued work. Apply each affected policy's failure handling to unfinished checks.
5. **Expose and validate operations (FR-012–014).** Register metrics at Alpha stability, redact transport errors before producing diagnostics, and test observability on admitted and rejected requests. Run the acceptance scenarios for all four stories, including rotation across namespaces and controlled outages. Regenerate published artifacts and check gate-off compatibility before enabling the feature in an installation.
