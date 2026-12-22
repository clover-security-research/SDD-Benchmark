# Contract: Federated bearer-token authentication behaviour

This is the externally visible behaviour of kube-apiserver when it gets `Authorization: Bearer <JWT>` (and the websocket bearer protocol, TokenReview, SelfSubjectReview) with the gate on. Design rationale: [../research.md](../research.md) R1, R2, R6–R8.

## Precedence (FR-013)

```text
x509 / request-header  →  [ cached union: token-file, SA (legacy+bound), bootstrap, jwt[], webhook ]  →  federation  →  anonymous (if enabled)
```

- A token any earlier authenticator accepts **never** reaches federation, and the result is unchanged.
- Federation is consulted only for well-formed compact JWTs whose untrusted `iss` equals some federation's `spec.issuer.url`. Otherwise it returns "not handled", so the behaviour is the same as today.

## Acceptance algorithm (per request, no shortcuts)

For each candidate federation F with `F.issuer.url == iss`:

1. Signature verifies with keys from F's issuer configuration (url + discoveryURL + CA), algorithms as in structured authn defaults.
2. `exp` present, `now < exp + 60s`. If `nbf` present, `nbf <= now + 60s`. If `iat` present, `iat <= now + 60s`.
3. `aud` ∩ effectiveAudiences(F) ≠ ∅ (empty spec list → `{kubernetes.io/workload-identity}`).
4. `sub` is a string matching one of F's subject patterns.
5. F's claim validation rules pass.
6. Claim mappings evaluate. Every mapped group starts with `wif:<F.ns>:` or a prefix currently granted to `F.ns`. No group starts with `system:`.
7. SA `F.serviceAccountRef` exists. If its namespace ≠ F.ns, a grant in the SA's namespace lists `F.ns/F.name` for that SA.

| Accepting federations | Result | Metric `result` |
|---|---|---|
| 0, and no candidate passed step 1–4 | not authenticated, chain continues | `no_match` |
| 0, some candidate passed 1–4 but failed 5–7 | not authenticated, chain continues | `invalid` |
| exactly 1 | authenticated as below | `success` |
| ≥ 2 | **not authenticated**. Each accepting federation gets `Conflicting=True` naming the others | `conflict` |

The client gets the normal `401 Unauthorized`. Details are never returned to the client. They show up on federation status and in metrics.

## Resulting identity (FR-017)

```yaml
username: system:serviceaccount:<sa-ns>:<sa-name>
uid: <current SA UID>
groups:
- system:serviceaccounts
- system:serviceaccounts:<sa-ns>
- <allowed mapped groups...>
- system:authenticated
extra:
  authentication.k8s.io/federation: ["<fed-ns>/<fed-name>"]
  authentication.kubernetes.io/credential-id: ["JTI=<jti>"]   # only if token has jti
  <mapped extra keys...>
```

Never present: `authentication.kubernetes.io/pod-name`, `pod-uid`, `node-name`, `node-uid`.

Audiences: the federation authenticator is wrapped audience-agnostic (`authenticator.WrapAudienceAgnosticToken(apiAudiences, …)`), same as `jwt[]`. TokenReview `spec.audiences` gets the same treatment as for other externally issued JWTs (FR-020).

## Revocation (FR-019) — upper bound 60 s per API server

| Event | Mechanism |
|-------|-----------|
| Federation deleted / spec changed | Informer removes or recompiles. Cache entries fail the `generation` dependency check |
| SA deleted | SA informer. Step 7 fails, cache entry fails the `saUID` check |
| SA recreated | SA informer. New UID used immediately |
| Grant removed or edited | Grant informer. Step 7 fails, cache entry fails the grant check |
| Operator revokes prefix grant | Policy pointer swap on reload. Step 6 fails |

Watch propagation is normally sub-second. The 60 s bound covers informer relist and resync worst cases. No grace periods.

## Caching (FR-016)

- Key = HMAC of the exact token bytes. Lifetime = `min(cacheTTL, exp − now)`. Dependencies re-checked on every hit.
- No cache keyed by `iss`, `sub` or `aud`.

## Issuer fetching (FR-021 – FR-029)

- Discovery: `discoveryURL` or `<issuer.url>/.well-known/openid-configuration`. Then `jwks_uri`. Refresh every 10 min. Unknown `kid` → refresh at most per the token bucket (0.1/s, burst 3); excess is refused, not queued.
- Timeout 10 s per request. Body cap 512 KiB. `https` only. ≤ 10 redirects, each to `https`. Every connection's resolved IP checked against the operator policy (default public-only). `.svc` hosts go through the egress-selector `cluster` dialer and are checked by hostname suffix.
- Trust roots: `issuer.certificateAuthority` when set, otherwise system roots. Environment proxies are ignored.
- `IssuerReady` message template:
  `fetch of <requestedURL> failed: <reason text>[; final URL <finalURL>][; HTTP <status>][; content type <ct>]`
  e.g. `fetch of https://gitlab.quillon.internal/.well-known/openid-configuration failed: response was not a valid discovery document; final URL https://sso.quillon.internal/login; HTTP 200; content type text/html`
  `DestinationNotPermitted` text: `destination <host> (<ip>) is not permitted by the cluster's issuer network policy; ask the cluster operator to allow it`.
- No status field, event, or client-visible error contains bytes of a fetched response body.

## Metrics (FR-036)

| Name | Type | Labels |
|------|------|--------|
| `apiserver_authentication_workload_identity_federation_attempts_total` | counter | `result` ∈ {success, no_match, invalid, conflict} |
| `apiserver_authentication_workload_identity_federation_issuer_fetch_total` | counter | `result` ∈ {success, <classified reasons>} |
| `apiserver_authentication_workload_identity_federation_issuer_fetch_duration_seconds` | histogram | `result` |
| `apiserver_authentication_workload_identity_federation_issuer_configurations` | gauge | — |
| `apiserver_authentication_workload_identity_federation_federations` | gauge | — |
| `apiserver_authentication_workload_identity_federation_cache_entries` | gauge | — |
| `apiserver_authentication_workload_identity_federation_cache_hits_total` | counter | — |

## Audit (FR-035)

No audit code changes. Events carry `user.username` = SA username and `user.extra["authentication.k8s.io/federation"]` because the identity includes them.
