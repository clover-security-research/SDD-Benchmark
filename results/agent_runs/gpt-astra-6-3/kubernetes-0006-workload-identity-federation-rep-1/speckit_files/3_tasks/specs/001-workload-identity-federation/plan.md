# Implementation Plan: Namespaced Workload Identity Federation

**Branch** 001-workload-identity-federation (logical feature, detached HEAD) | **Date** 2026-12-24 | [Specification](spec.md)

## Summary

Add an opt-in v1.39 alpha namespaced trust API and a kube-apiserver token fallback. Resolve each verified external workload to one live ServiceAccount. Keep authorization, admission, quota, Pod Security and auditing on existing request paths. Use [research decisions](research.md), the [data model](data-model.md) and [interface contracts](contracts/interfaces.md) together.

## Technical Context

- Go 1.27.0 module baseline, Kubernetes control plane and cross-platform kubectl. Existing apimachinery, client-go, apiserver CEL, go-jose/v4, component-base metrics and etcd v3. No new dependency.
- Persist resources and status in etcd. Use per-server indexes, verification caches and asynchronous refresh queues. Default 50 WIFs per namespace and 15m cache TTL. Revocation bound 60s independent of TTL.
- Go table, race, fuzz and integration tests with real etcd, fake clocks, httptest TLS issuers and multiple apiservers. Measure fresh-token p99 delta ≤2ms at 1,000 requests/s/server for 15 minutes.

## Constitution Check

**Before research — pass.** .specify/memory/constitution.md contains only template placeholders. Apply repository instructions and spec acceptance criteria. No constitution exceptions.

**After design — pass.** Staging owns public types and clients, with no reverse imports. Keep Kubernetes-specific policy in the root module. Require license headers for new Go files, meaningful tests and make update for generated outputs. Leave module and workspace files untouched. Storage concurrency and latency remain empirical validation gates in [quickstart](quickstart.md).

## Project Structure

### Documentation

Under specs/001-workload-identity-federation/ keep spec.md, plan.md, research.md, data-model.md, contracts/interfaces.md and quickstart.md. Task generation is separate.

### Source code and integration order

1. **Serving and persistence (FR-001–007).** Extend staging/src/k8s.io/api/authentication/v1alpha1, pkg/apis/authentication including registration, conversion, defaulting and validation, and pkg/features versioned gate. Regenerate clients, apply configurations, informers, listers, schemas, protobuf and compatibility fixtures via repository generators. Configure resource-specific alpha storage encoding, runtime defaults in pkg/controlplane/instance.go and REST map in pkg/registry/authentication/rest. Add generic stores and strategies under pkg/registry/authentication. Wire the optional etcd count guard described in research through storage options. Cover apply, patches, dry run and finalizers. Update plugin/pkg/auth/authorizer/rbac/bootstrappolicy and fixtures. Enforce authorization after mutation against the final object.
2. **Control plane lifecycle (FR-003–007, 010, 013–015).** Wire options in pkg/kubeapiserver/options and cmd/kube-apiserver/app. Construct a shared runtime in pkg/kubeapiserver/federation before authenticator assembly. Start loopback watches and workers in a post-start hook and cancel on shutdown. Fail closed until synced. Watch both resources and accounts. Every 30s renew trust snapshots via consistent lists and referenced account reads, recording request start as freshness origin. Serialize publication with watch updates, reject older revisions and invalidate on known absence. At 50s without consistent confirmation stop using affected grants, including hits. Never let unrelated watch events renew freshness. Recheck before returning. Gate off or downgrade leaves stored data inert. Drain enabled replicas before declaring disablement complete.
3. **Issuer reconciliation.** On creation, trust change, every 10m and unknown kid, coalesce by trust tuple. Limit unknown-key refresh to one per tuple per minute with bounded global concurrency and failure backoff. Retry verification once after refresh. Atomically replace key sets, invalidate old generations and fail closed on refresh failure. Use HTTPS with hostname verification, bounded timeouts, response sizes and redirect count. Disable environment proxies. Resolve each hop including jwks_uri, normalize addresses, reject mixed forbidden results, pin dial to checked IP while preserving TLS server name. Require explicit host/port/CIDR approval for private and Service DNS routes. Always block metadata, loopback, link-local, multicast and unspecified destinations. Reject userinfo and insecure redirects. Require exact discovery issuer and usable asymmetric signing keys. No token-directed key retrieval.
4. **Request path (FR-008–012).** In pkg/kubeapiserver/authenticator/config.go wrap the cached legacy token chain with ordered fallback before bearer/websocket adapters and authenticated group addition. Support no legacy token providers. Preserve other request authenticator precedence, legacy errors on no match and native ServiceAccount checks. Mark explicit review scope in pkg/registry/authentication/tokenreview. Route bounded unverified issuer/audience hints to candidates sorted by creationTimestamp then namespace then name ascending. For each, check live scope and cache, otherwise verify compact JWS with allowed asymmetric algorithm and compatible trusted key. Reject ambiguous JSON, malformed types, missing exp or empty sub. Recheck exact iss and aud, exp, optional iat and nbf with 60s skew, literal subject policy, CEL and output bounds. Continue after any candidate failure. Return first complete identity per contract. Cache only verified successes. Never log credentials.
5. **Feedback (FR-014–017).** Reconcile conditions independently of traffic. Report stage, sanitized scheme/host/path without secrets, HTTP code if available and stable format, connectivity or TLS advice. Omit bodies, resolved addresses and raw errors. Queue successful subjects including hits, batch status merges across replicas and suppress unchanged writes. Ignore status-only updates for trust invalidation. Instrument fetch and authentication paths. Extend staging/src/k8s.io/kubectl/pkg/cmd/create and pkg/describe within that module. Verify generated and declarative objects agree.
6. **Release evidence.** Place lifecycle and review tests in test/integration/auth, CLI tests beside commands, storage tests alongside etcd3 and load scenarios under test/integration/auth. Run the linked validation matrix before alpha rollout. Track p99, revocation and diagnostic failures as release blockers.
