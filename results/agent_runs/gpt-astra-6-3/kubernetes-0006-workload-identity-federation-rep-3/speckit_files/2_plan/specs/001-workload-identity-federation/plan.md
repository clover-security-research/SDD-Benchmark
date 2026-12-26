# Implementation Plan: Namespaced Workload Identity Federation

**Branch** `001-workload-identity-federation` (Spec Kit identifier, detached checkout) | **Date** 2026-12-26 | **Spec** [feature](spec.md)

## Summary

Add opt-in v1.39 alpha namespaced grants to kube-apiserver. Verify external JWTs only after existing credentials decline. Resolve a live ServiceAccount and pass its identity through ordinary authorization and admission. Separate destination consent and operator-controlled mapping permissions constrain delegated trust.

## Technical Context

| Dimension | Design |
|---|---|
| Language and platform | Go 1.27.0, Kubernetes HA control plane and cross-platform kubectl |
| Dependencies | Existing apimachinery, client-go informers and workqueues, component-base, CEL, go-jose/v4, net/http, Cobra |
| Storage | Native etcd registry, per-server indexes and bounded memory caches |
| Testing | Go table, race and fuzz tests, real etcd integration, kubectl command tests, HA and load trials |
| Performance | 1,000 fresh tokens/s/server for 15 minutes, p99 increase ≤2 ms over matched native load |
| Constraints | Default off, no credential persistence, fail closed within 60 seconds of revocation |
| Scale | 50 grants per namespace by default, raised for 100 teams, portability across 140 clusters |

## Constitution Check

Before research — pass. The constitution contains unfilled template examples and no ratified gates. Apply repository staging boundaries, licensing, generated-file rules and relevant testing.

After design — pass. No staging imports from Kubernetes root, new modules or manually edited generated artifacts. Use repository boilerplate for new Go files and `make update` for generated code and fixtures. No exceptions.

## Project Structure

### Documentation (this feature)

- [research.md](research.md) records Phase 0 decisions and alternatives.
- [data-model.md](data-model.md), [contracts/interfaces.md](contracts/interfaces.md) and [quickstart.md](quickstart.md) define Phase 1 state, interfaces and validation.

### Source Code (repository root)

| Area | Existing or proposed paths |
|---|---|
| API and clients | staging/src/k8s.io/api/authentication/v1alpha1, pkg/apis/authentication, staging/src/k8s.io/client-go |
| Registry and limits | pkg/registry/authentication/{rest,workloadidentityfederation,workloadidentityfederationapproval,tokenreview}, staging/src/k8s.io/apiserver/pkg/storage/etcd3 |
| Configuration and lifecycle | pkg/features, pkg/kubeapiserver/options, pkg/controlplane, cmd/kube-apiserver/app |
| Authentication | pkg/kubeapiserver/authenticator/federation, staging/src/k8s.io/apiserver/pkg/authentication/cel |
| Access and CLI | plugin/pkg/auth/authorizer/rbac/bootstrappolicy, staging/src/k8s.io/kubectl/pkg/{cmd/create,describe} |
| Validation | Adjacent Go tests, test/integration/auth, test/cmd |

Keep orchestration in kube-apiserver and reusable validation and storage primitives in staging. Use generated clients for loopback watches and status publication.

## Phase 0 findings

[Research](research.md) resolves consent, atomic limits, audience handling, trust freshness, key retention and status ownership. Operator policy and destination approval are proposed alpha interfaces. No outstanding clarification.

## Phase 1 design

### Serving and rollout (FR-001–007)

Register versioned gate, schemes, conversions, defaulting, validation, OpenAPI and protobuf, storage encoding and APIService priority. Wire both registry strategies and bootstrap roles per [contract](contracts/interfaces.md). Apply the atomic prefix check from research only on grant insertion. Test concurrent POST and server-side apply across writers. Allow updates above a lowered limit.

Use one effective enablement decision for storage, authentication, workers and discovery. Start shared watches in a post-start hook, cancel on shutdown. Enable only after every server supports the API. Disable on all instances before downgrade, retain stored data and review it before re-enabling. Test unrelated authentication versions throughout.

### Request lifecycle (FR-008–012)

1. Use the fallback boundary in research. Parse bounded compact JWT input for routing only. Ignore token-supplied key locations. Sort the deduplicated candidate set by creation time, namespace and name ascending.
2. For each candidate require current grant, live target and applicable consent. Verify signature using compatible published asymmetric signing keys and an explicit algorithm allowlist aligned with OIDC. Reject malformed types, unsigned tokens and ambiguous claims. Recheck exact issuer, audience, subject and time on verified data. Require exp later than now minus 60 seconds and optional nbf and iat at most now plus 60 seconds.
3. Evaluate compiled rules and mappings against current claims, rejecting errors and unauthorized outputs per candidate. Continue on failure. Recheck dependency versions and freshness before returning the first successful account. Preserve native bound-token validation and avoid local token minting. Record only successes in history.
4. Invalidate indexes on watch events. For active dependency sets coalesce consistent background reads at 30 seconds, measuring age from read start. Refuse evidence at 50 seconds or earlier TTL expiry, even on stalled watches. Refresh cold entries on demand. Guard publication against intervening events and stale reads. Zero TTL bypasses candidate cache and requires fresh dependency reads. Never extend deadlines on hits. Exercise partitions, account recreation, approval withdrawal and GitOps churn.

### Discovery and diagnostics (FR-013–016, FR-018)

Enqueue new and changed issuers immediately, refresh every ten minutes and coalesce unknown-kid refreshes to one per configuration per 30 seconds. Bound waits, response sizes, retries and concurrent work. Require exact discovery issuer and usable JWKS before atomic publication. Never carry keys across trust changes.

For discovery, jwks_uri and each redirect require HTTPS without userinfo, cap redirects at five, disable ambient proxies and validate normalized host, port and every resolved IP before contact. Default to public destinations, deny special-use ranges and metadata endpoints, permit internal routes only by explicit policy. Pin checked addresses at dial while retaining original TLS hostname. Use cluster egress for .svc and .svc.cluster.local and server networking otherwise. Fail closed if a route cannot enforce address policy. Test DNS changes and prohibited redirects with instrumented dialers.

Fan out condition changes to all referencing grants, including failed refresh with usable old keys. Sanitize URLs, strip query and credentials, report HTTP status or safe transport category. Inspect at most the first 1 KiB for allowlisted plain diagnostic phrases, strip markup and controls and suppress uncertain text. Never log tokens or raw bodies. Batch history writes every five seconds with conflict merge per [model](data-model.md). Instrument fallback, cache and fetch paths per contract.

### Client and verification (FR-017, SC-001–005)

Register create command and alias, typed describer and completion. Compare dry-run objects with manifest defaults. Exercise CEL, JWT boundaries, URL handling, limit races, review parity, telemetry and disabled behavior in package and real-server tests. Use the [validation guide](quickstart.md) for acceptance and scale evidence.

## Complexity Tracking

No constitution violations.
