# Contract: federated token authentication

What a caller must present, what identity results, and when access ends. Internal design:
[research.md](../research.md) R3 to R8.

## Presenting a token

`Authorization: Bearer <JWT>` (or the WebSocket bearer subprotocol). The same token is accepted by
`TokenReview`; `SelfSubjectReview` shows the identity below.

## A token is considered only if

1. no earlier authenticator accepted it;
2. its `iss` is not a ServiceAccount issuer of this cluster and not an issuer in the cluster-wide
   authentication configuration, whether or not that authenticator accepted it;
3. some federation has `spec.issuer.url` equal to `iss` and accepts one of the token's `aud` values.

Otherwise the federation authenticator has no opinion and the request is unauthenticated as before.

## Checks, all on the presented token

| Check | Rule |
|---|---|
| Form | compact JWS, ≤ 16 KiB, ≤ 16 audiences |
| Algorithm | RS256/384/512, ES256/384/512, PS256/384/512; never `none` or HMAC |
| Signature | a key currently held for the federation's own `(url, discoveryURL, certificateAuthority)` |
| `exp` | present; now ≤ `exp` + 60 s |
| `nbf`, `iat` | when present, ≤ now + 60 s |
| `aud` | contains an audience in `status.acceptedAudiences` |
| `sub` | equals a `subjects` entry, or starts with an entry's text before its trailing `*` |
| Rules | every `claimValidationRules` entry passes |
| ServiceAccount | exists now; if in another namespace, its annotation names the federation's namespace |

Distributed claims (`_claim_names` / `_claim_sources`) are not resolved.

An unknown `kid` is a rejection; it also schedules a rate-limited key refresh, so a retry shortly
after a key rotation succeeds.

## Choosing among federations

Within one namespace the federation with the earliest creation time is used. A token that federations
in more than one namespace would accept is rejected. The ServiceAccount is checked for the chosen
federation only.

## Default audience

```text
<cluster-audience>/namespaces/<namespace>/workloadidentityfederations/<name>
```

`<cluster-audience>` is the operator's `--workload-identity-federation-audience`. Clients derive the
value from the server address they were configured with and the federation they target; nothing the
server returns is needed. Custom audiences may not start with `<cluster-audience>/namespaces/`.

## Resulting identity

```yaml
username: system:serviceaccount:<sa-namespace>:<sa-name>
uid: <ServiceAccount UID>
groups:
  - system:serviceaccounts
  - system:serviceaccounts:<sa-namespace>
  - system:authenticated
  - system:federated:<federation-namespace>:<mapped group>      # per mapped group
extra:
  authentication.k8s.io/federation: ["<federation-namespace>/<federation-name>"]
  authentication.kubernetes.io/credential-id: ["JTI=<jti>"]     # only if the token has a jti
  federation.authentication.k8s.io/<federation-namespace>/<key>: [...]   # per extra mapping
```

A mapping that yields more than 64 groups, more than 16 extra keys, or a value over 253 bytes rejects
the token. The same extras appear in the audit event's `user.extra` (FR-036).

## Result reuse

A verified result may be reused for the byte-identical token only, until the earliest of the token's
`exp` and `--workload-identity-federation-cache-ttl`, and only while everything in the next table
still holds. The `credential-id` always belongs to the token on the request.

## Revocation

| Event | Effect on each API server |
|---|---|
| Federation deleted, or its spec changed | on observing the change |
| ServiceAccount deleted (or recreated: new UID) | on observing the change; a recreated account works again with its new UID |
| Opt-in annotation removed or changed | on observing the change |
| Issuer becomes reserved | on configuration reload |
| Verifying key absent from a fetched key set | at that fetch (every 10 min, or sooner on an unknown `kid`) |
| Token `exp` passes | at `exp` for reused results, `exp` + 60 s otherwise |
| Feature gate off | at restart; nothing is accepted |

Observation is through the API server's watch, normally well inside the 60 s bound of FR-019.

## Failure responses

All failures are `401 Unauthorized` with the standard body. Reasons are logged at `-v=4` and counted
in metrics; they are not returned to the caller.
