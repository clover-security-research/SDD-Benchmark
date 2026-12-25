# Implementation Plan: Namespaced Admission Webhooks

**Branch** `001-namespaced-admission-webhooks` (Spec Kit identifier, detached HEAD) | **Date** 2026-12-24 | **Spec** [spec.md](spec.md)

## Summary

Add two gated native alpha resources and two admission plugins. Separate selection by verified ownership from rule matching and destination authorization. Keep configuration recovery available during endpoint failures and preserve platform enforcement for every caller.

## Technical Context

- **Language and dependencies** — Go 1.27.0, Kubernetes API machinery, client-go, admission webhook and CEL helpers, component-base metrics, net/http, existing JSON Patch support.
- **Storage and platform** — kube-apiserver replicas with shared etcd v3, kubectl and existing Kubernetes build tooling. No new module dependencies.
- **Testing** — Go unit, race, conversion, registry and real API server integration tests with TLS fixtures, fake clocks and matched-load benchmarks.
- **Scale and constraints** — 40 team namespaces, ten configurations per home by default, ten entries each. Default Fail and 10 seconds per entry within 1–30. Added unmatched p99 below 1 ms. Never cache credentials beyond five minutes.

## Constitution Check

Before research, pass. The constitution is an unratified placeholder with no operative gates. Apply AGENTS.md and the specification. After design, pass. Staging dependencies point outward only to permitted modules, generated outputs use make update, new Go files require repository boilerplate and validation covers isolation and compatibility. No dependency file edits or exceptions planned.

## Project Structure

### Documentation (this feature)

Under specs/001-namespaced-admission-webhooks/ use [research.md](research.md), [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md).

### Source Code (repository root)

| Area | Locations |
|---|---|
| Types, conversion, defaults, validation | staging/src/k8s.io/api/admissionregistration/v1alpha1, pkg/apis/admissionregistration |
| Registry and storage | pkg/registry/admissionregistration, staging/src/k8s.io/apiserver/pkg/storage |
| Gate, flags, resource enablement and order | pkg/features, cmd/kube-apiserver/app/options, pkg/controlplane/apiserver, pkg/kubeapiserver/options |
| Shared plugins and config | staging/src/k8s.io/apiserver/pkg/admission/plugin/webhook, staging/src/k8s.io/apiserver/pkg/apis/apiserver |
| Permissions and tooling | plugin/pkg/auth/authorizer/rbac/bootstrappolicy, staging/src/k8s.io/kubectl/pkg/{cmd,describe}, staging/src/k8s.io/client-go |
| Verification | adjacent Go tests and test/integration/apiserver/admissionwebhook |

## Implementation sequence

1. **Serving and management (FR-001–004)**. Register internal and external types, lists, schemes, defaults and validation. Generate deepcopy, conversions, protobuf, OpenAPI, clients, apply configurations, listers and informers via make update. Register namespace-scoped strategies, short names and status stores. Gate discovery and REST installation independently of runtime-config so disabling always wins. Wire bootstrap rules and CLI per contract.
2. **Capacity**. Add optional transaction support through storage wrappers to etcd3. Compare ledger revision and object absence on create, or object revision on physical delete. Commit transformed object and private ledger update atomically, retry conflicts with fresh reads and preserve normal watch events. Cover generated names, finalizers and collection deletes. Dry-run checks without writes. Reject split storage at startup. Lowering the cap leaves existing entries editable.
3. **Selection (FR-005–006)**. Start shared informers only when enabled. Index local homes and Team entries by verified value, prefilter by rule and operation including equivalent resources. Synchronize before readiness. Skip excluded origins and targets first. For possible Team matches use consistent Namespace reads for target and homes, including fallback on missing or stale membership indexes. Use proposed Namespace labels only for verified CREATE/UPDATE, skip subresources and other cluster requests. Recheck configuration UID, pause and generation before calling. Rebuild candidates on changed generation. Use v1 matcher, selectors and CEL after coverage, deduplicate by UID and entry per round, sort by name, namespace and declaration index.
4. **Dispatch (FR-007–010)**. Insert mutation after MutatingAdmissionPolicy and cluster mutation. Compare private patched copies after decoding and defaulting. Permit only platform-approved business label keys on Namespaces (initially cost-center and data-classification), and workload container additions and resource requests on Pods and Pod templates. Require explicit platform field approval for further resource paths. Reject changes outside allowed diffs including ownership, security policy, identity, credentials and privileged container settings. Validate added containers against platform-approved templates and restrict mounts and service account access. Reject unsafe diffs independently of failurePolicy. Preserve original request attributes. Track last output and invoked IfNeeded entries under a distinct reinvocation context key, signal actual changes and use the chain's second pass. Run sorted team validation after cluster validation before quota. Exercise Pod Security and validating policies on final objects.
5. **Transport**. Resolve Service through server plumbing, verify Service DNS name or URL hostname against caBundle or system roots. Validate destinations and resolved addresses against platform grants, pin checked addresses while dialing through configured egress, reject unapproved internal addresses and disable ambient proxy, auth, cookies and automatic redirects. Fetch only the approved Secret key via internal client per hop. Enforce a single context deadline and bounded response reads. Use the contract's safe error mapping before logging.
6. **Recovery and reporting (FR-011–014)**. Exempt only the affected configuration from its own deletion or annotation-only pause change after comparing old and new objects. Keep independent checks. Use a privileged internal status writer with a narrow recursion guard for controller status updates and generated events. Recompute pause gauges on timer and watch changes. Aggregate audit outcomes in request context and flush at request completion. Test redaction across status, events, logs, audit and returned errors.
7. **Rollout**. Validate with [quickstart](quickstart.md). Enable consistently after upgrading all replicas and provisioning trust. Disable across replicas to roll back, retain storage and restore with the same gate. Measure index misses separately from live ownership checks. If unrelated requests exceed the latency target, optimize consistent Namespace reads through watch-cache freshness barriers and repeat before release.

## Complexity Tracking

No constitution exceptions. The shared storage transaction and independent delivery path address concurrency and credential isolation as documented in research.
