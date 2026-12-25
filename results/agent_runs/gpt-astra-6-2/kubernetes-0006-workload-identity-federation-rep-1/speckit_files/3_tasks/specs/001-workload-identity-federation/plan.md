# Implementation Plan: Namespaced Workload Identity Federation

**Feature** 001-workload-identity-federation · **Checkout** detached at d576041686e · **Date** 2026-12-24 · [Specification](spec.md)

## Summary

Add a gated kube-apiserver bearer authenticator backed by namespace-owned trust policies and destination grants. Successful authentication supplies an existing local ServiceAccount identity to the ordinary Kubernetes request pipeline. The v1.39 alpha ships disabled. The external CI action is a separate deliverable.

## Technical Context

Use Go 1.27.0, the staged API, apimachinery, apiserver and client-go modules, existing JOSE/OIDC and CEL libraries, generic registry/etcd storage, component-base metrics and kubectl/Cobra. Target replicated kube-apiserver and the existing cross-platform CLI. Store policies, grants and status in etcd. Keep keys, decisions and pending observations bounded in API-server memory. At 1,000 requests/s per replica the added p99 budget is 2 ms against native account auth. Withdrawal and status publication each have a 60-second bound.

## Constitution Check

Before research, the constitution contained only unratified template fields. The applicable repository gates are staging dependency direction, generated-file ownership, boilerplate, relevant tests and focused changes. After design, public types reside in staging, core wiring remains downstream, and API/client outputs are regenerated with make update. No new module or handwritten generated output is planned. Both design checks pass. Performance and revocation are implementation acceptance gates.

## Project Structure

| Repository location | Planned change |
|---|---|
| staging/src/k8s.io/api/authentication/v1alpha1 and pkg/apis/authentication | External and internal objects, registration, conversion, defaulting, validation and round-trip coverage |
| pkg/registry/authentication, pkg/controlplane, cmd/kube-apiserver/app | REST strategies and storage, version priorities, gate-aware installation, startup wiring and post-start workers |
| pkg/features, pkg/kubeapiserver/options, pkg/kubeapiserver/authenticator | Versioned gate, flags, configuration and ordered token chain |
| staging/src/k8s.io/apiserver/pkg/apis/apiserver and pkg/authentication under that staging module | Operator policy and versioned config conversion/validation; reusable CEL, audience and bearer handling |
| staging/src/k8s.io/apiserver/pkg/storage/etcd3 | Optional atomic prefix-scoped create limit with real storage tests |
| plugin/pkg/auth/authorizer/rbac/bootstrappolicy, staging/src/k8s.io/client-go, staging/src/k8s.io/kubectl | Bootstrap roles, generated clients/informers, create and describe |
| test/integration/apiserver/oidc and test/integration/auth | Issuer, HA lifecycle, CLI identity and authorization acceptance fixtures |

## Implementation sequence

1. **API and storage (FR-001–005, 013).** Implement both kinds, discovery, status isolation, defaulting, validation, RBAC and transactional namespace capacity. Ensure duplicate detection, concurrent create retries, finalization, dry-run and disabling/downgrade use ordinary API semantics. Tie operator policy and gate to the versioned server config. Generate clients, schema, protobuf, deep copies and fixtures using repository tooling.
2. **Issuer lifecycle (FR-009–010).** Key shared state by issuer URL, effective discovery URL and CA bytes. Reconcile on add/change and every ten minutes with cancellation, timeouts, bounded response sizes and singleflight. Validate the returned issuer and advertised HTTPS jwks_uri. Apply destination rules on every dial, address-family resolution, redirect and JWKS request; connect to the checked address with original TLS server name. Use system roots or configured roots as specified. On unknown kid allow one coalesced refresh per tuple per 30 seconds and retry verification once. Never accept an unknown key from stale state. Retain previously trusted keys only until their last successful refresh is ten minutes old; then fail closed until recovery. Key changes invalidate credential decisions.
3. **Request path (FR-003–008).** Compile immutable policy snapshots. Verify each distinct credential, then check candidate order, claim rules, approvals and destination resolution per the interface contract. Cache successful results using a process-keyed digest of the complete bearer string and request audience context. Bind entries to candidate-set epoch (including earlier candidates becoming available), selected grant and account UID, operator and key epochs. Recheck freshness, validity and epochs even on hits. Bound cache by size and the earlier of TTL or token expiry; do not store raw credentials. Watch all relevant changes, including deletionTimestamp. Stale reads, incomplete startup and unsynchronized replicas must decline authentication. Publish snapshots monotonically across reads and watches. Recheck on decision commit to fence concurrent changes.
4. **Status and tooling (FR-010–014).** Compute conditions independently. Publish fetch stage, sanitized scheme/host/port/path with sensitive segments redacted, status or categorized dial/TLS errors. Prefer static recognized error text, suppress arbitrary response bytes, userinfo, queries and fragments; cap excerpts at 1 KiB. Each replica flushes successful subjects including hits at most once per ten-second batch per active object. Merge by UID, generation and resourceVersion, retry conflicts with jitter within the publication budget, and discard observations from deleted objects. Probe conditions from current reconciliation state and avoid stale writes. Expose CLI, RBAC and low-cardinality metrics as specified.
5. **Acceptance.** Run the [validation guide](quickstart.md), including temporal boundary and grant/SA replacement cases with a fake clock, real etcd concurrency, multi-server withdrawal during watch loss, key rotation and benchmark comparisons. Measure status contention and freshness read costs with distinct subjects, credentials and active namespaces. Require measured SC-001–005 outcomes before alpha sign-off.

## Design artifacts

[Research decisions](research.md) · [Data model](data-model.md) · [API and operator contracts](contracts/interfaces.md) · [Quickstart and acceptance tests](quickstart.md)
