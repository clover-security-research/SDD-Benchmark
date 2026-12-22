# Contract: Federated Token Authentication Behaviour

What a client and an operator can rely on when a bearer token reaches kube-apiserver with the `WorkloadIdentityFederation` gate enabled. Implemented by `pkg/serviceaccount/federation`.

## Inputs

`Authorization: Bearer <JWT>` on any request, the websocket bearer protocol, or `TokenReview.spec.token`.

## Order of evaluation

1. Operator-configured token authenticators in their existing order: token file, ServiceAccount (legacy + bound), bootstrap, structured JWT / `--oidc-*`, webhook. The first success wins, and federations aren't consulted (FR-013).
2. Federation authenticator, wrapped with the audience-agnostic adapter for `--api-audiences`:
   1. The token isn't a compact JWS, or its unverified `iss` matches no federation → **no opinion** (`false, nil`). This produces no log noise and no metric other than `attempts_total{result="no_match"}`.
   2. For each issuer key among candidate federations: verify the signature against that issuer's key set. An unknown `kid` triggers at most one rate-limited refresh. When the rate limiter is empty the refresh is refused and the token fails for that issuer.
   3. Time checks: `exp` present; `now <= exp + 60s`; `nbf`, if present, `<= now + 60s`; `iat`, if present, `<= now + 60s`; `exp - max(iat, nbf) <= maxTokenLifetime`, falling back to `exp - now` when neither `iat` nor `nbf` is present.
   4. Per federation: audience, subject, validation rules, mappings, group policy, ServiceAccount existence and consent.
   5. Zero federations pass → error `invalid bearer token` (the union aggregates errors as today; details go to the log at V(4), never to the client).
   6. Several pass with different identities → error, `Ambiguous` observation recorded.
   7. Otherwise → success.

## Output identity (FR-016)

```yaml
username: system:serviceaccount:<saNamespace>:<saName>
uid: <current ServiceAccount UID>
groups:
- system:serviceaccounts
- system:serviceaccounts:<saNamespace>
- system:authenticated          # added by the existing authenticated-group adder
- <mapped groups, if permitted>
extra:
  authentication.k8s.io/federation: ["<fedNamespace>/<fedName>"]
  authentication.kubernetes.io/credential-id: ["JTI=<jti>"]   # only when jti present
  <mapped extra keys>
```

Bound-token-only extra keys (`authentication.kubernetes.io/pod-name`, `pod-uid`, `node-name`, `node-uid`) are **never** set. This lets authorizers and admission (for example NodeRestriction-style checks) tell federated callers apart from pod-bound tokens, and is consistent with FR-016 ("exactly what a bound token for the referenced ServiceAccount produces" for a token not bound to a pod).

`Response.Audiences`: the intersection of the token's `aud` with the federation's effective audiences, then narrowed by the audience-agnostic wrapper against the requested audiences.

## Guarantees

| Guarantee | Requirement |
|---|---|
| Never authenticates a token whose own signature and time window weren't checked in this request (or in the generic token cache entry for the byte-identical token) | FR-020, SC-005 |
| ServiceAccount token authenticator still rejects federated tokens; bound token behaviour unchanged | FR-017 |
| TokenReview, SelfSubjectReview and audit show the identity above | FR-018 |
| Federation, ServiceAccount, consent or namespace changes are effective ≤ 60 s after the write is committed | FR-019, SC-002 |
| Gate off: federation authenticator absent from the chain, informers not started, resource not served | FR-033, SC-007 |
| Fails closed when federation/ServiceAccount informers have been unsynced for > 30 s | R9 |

## Metrics

See research R18. Names are under `apiserver_authentication_workload_identity_federation_*`, stability ALPHA, and labels are bounded enums only.

## Audit

No new audit stage or event. The user info in every audit event carries the extra values above. Ambiguous rejections add audit annotation `authentication.k8s.io/workload-identity-federation-ambiguous: "<n>"`.
