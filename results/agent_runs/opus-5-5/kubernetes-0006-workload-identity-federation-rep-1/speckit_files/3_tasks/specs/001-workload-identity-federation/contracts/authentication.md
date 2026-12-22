# Contract: Federated bearer-token authentication

Implemented by `pkg/kubeapiserver/authenticator/federation`. Applies to every bearer-token path: HTTP `Authorization: Bearer`, websocket protocol tokens, `TokenReview`, and therefore `SelfSubjectReview`.

## Chain position

```text
bearer token
  └─ union(
       tokencache( union(tokenfile, SA legacy, SA bound, bootstrap, structured-authn JWT, webhook) ),
       federation   ◄── evaluated only if every preceding authenticator declined
     )
```

The federation authenticator is never inside the token success/failure cache.

## Algorithm (per request)

1. Parse unverified `iss` (compact JWS only). If no federation index entry for `iss` → decline (`no_match`), **no outbound request**.
2. Candidates = evaluators for `iss`, ordered by `(creationTimestamp, namespace, name)`.
3. For each candidate (all are evaluated — no early accept):
   1. Verify via the federation's `oidc` authenticator using the shared issuer KeySet: signature against current keys (unknown `kid` → rate-limited refresh), `iss`, `exp`/`nbf`/`iat` with 60 s skew, `aud` ∩ resolved audiences ≠ ∅, `claimValidationRules`, then claim mappings.
   2. Verified `sub` must match `spec.subjects` (exact or prefix).
   3. Resolve target SA from lister; if cross-namespace, require matching consent. Missing → candidate result `target_unavailable`.
   4. Passing candidate → record `(federation, SA namespace/name/UID, mapped groups/extra)`.
4. Outcome:
   - 0 passing: decline; result `target_unavailable` if any candidate verified but failed step 3, else `invalid`.
   - ≥ 1 passing, all same SA `(ns, name, UID)`: authenticate; report oldest passing federation.
   - Passing candidates with ≥ 2 distinct SAs: decline, result `ambiguous`; each passing federation gets `Ambiguous=True` via the status reporter.
5. Push `(federation, sub, now)` to the recent-subject buffer (non-blocking; dropped if full).

No cache can make any step in 3.1–3.3 be skipped for a presented token.

## Identity produced

| Field | Value |
|-------|-------|
| `username` | `system:serviceaccount:<sa-ns>:<sa-name>` |
| `uid` | current ServiceAccount `metadata.uid` |
| `groups` | `system:serviceaccounts`, `system:serviceaccounts:<sa-ns>`, then `system:federation:<fed-ns>:<g>` for each mapped group; `system:authenticated` added by the chain |
| `extra["authentication.k8s.io/federation"]` | `["<fed-ns>/<fed-name>"]` |
| `extra["authentication.kubernetes.io/credential-id"]` | `["JTI=<jti>"]` only if `jti` present |
| other `extra` | mapped extra values |
| never present | `authentication.kubernetes.io/pod-name`, `pod-uid`, `node-name`, `node-uid` |

Response audiences: audience-agnostic wrapper, as for other JWT authenticators.

## Failure behavior

- Caller always receives the standard `401 Unauthorized` body; no federation identity, check name or reason is disclosed.
- Reasons are recorded only in metrics (`attempts_total{result}`) and, where safe, the owning federation's status (`ServiceAccountFound`, `Ambiguous`, `IssuerReady`). Per-token failures (bad signature, expired, wrong audience/subject) are **not** written to status (they would let any caller write into another team's status).
- klog at V(4) records `iss`-independent outcome categories; tokens and claims are never logged.

## Timing guarantees

| Event | Effect deadline |
|-------|-----------------|
| federation delete / spec update | informer delivery (target < 60 s; typically < 1 s) |
| SA delete | next request after SA informer delivery |
| consent delete | next request after consent informer delivery |
| key removed at issuer | next periodic refresh (≤ 10 min) — key rotation, not revocation |
| informers not yet synced | decline (fail closed) |
