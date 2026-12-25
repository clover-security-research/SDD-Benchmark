# Contract: Federated token authentication

What a bearer token must satisfy to be accepted through a federation, and what identity results. Internal mechanics are in [research.md](../research.md) R1–R9.

## Preconditions (per API server)

Federated authentication is active only when the feature gate is on **and** the cluster federation audience is set. Otherwise every federated token gets `401`.

## Order of evaluation

1. Every other configured authenticator runs first, exactly as today. If one accepts the token, that result is final.
2. The token must be a compact JWS with three parts. Its *unverified* `iss` and `aud` select candidates: federations whose `spec.issuer.url == iss` and whose effective audiences intersect `aud`. Nothing else is done with unverified values.
3. Candidates are tried in order of `creationTimestamp`, then namespace/name. For each, **all** of the following must hold for this token:

| # | Check | Source of truth |
|---|---|---|
| a | Federation is active: within the namespace limit, issuer not reserved, spec valid | index |
| b | Issuer keys available and fetched ≤ 1 h ago | this federation's issuer state |
| c | Signature valid under those keys; `alg` allowed; `iss` equals issuer URL | token + keys |
| d | `aud` contains an effective audience | verified claims |
| e | `exp` in the future; `exp`, `iat` present; `iat` and `nbf` not more than 60 s in the future; `exp − iat` ≤ maximum token lifetime | verified claims |
| f | Every claim validation rule passes | verified claims |
| g | `sub` equals an exact subject or starts with a prefix subject | verified claims |
| h | Referenced ServiceAccount exists now | ServiceAccount cache |
| i | Cross-namespace only: ServiceAccount's `authentication.k8s.io/permitted-federations` lists `<fed-ns>/<fed-name>` | ServiceAccount cache |
| j | Group and extra mappings evaluate without error | verified claims |

4. The first candidate that passes yields the identity. If none passes: `401 Unauthorized`, with no detail in the response beyond the standard body.

A result may be reused for the byte-identical token and the same federation for at most 60 s and never beyond `exp`; checks a, b, h and i are still made on every request.

## Identity

```text
username: system:serviceaccount:<sa-namespace>:<sa-name>
uid:      <ServiceAccount UID at request time>
groups:   system:serviceaccounts
          system:serviceaccounts:<sa-namespace>
          system:authenticated
          federation:<federation-namespace>:<mapped group>     (zero or more)
extra:    <tenant-mapped keys>
          authentication.k8s.io/federation:            ["<federation-namespace>/<federation-name>"]
          authentication.kubernetes.io/credential-id:  ["JTI=<jti>"]   (only when the token has a jti; jti capped at 256 bytes)
```

- No configuration yields a group that does not start with `federation:<federation-namespace>:` other than the three fixed ones.
- TokenReview returns the same user for the same token. TokenReview `spec.audiences` are handled as for operator JWT authenticators.
- SelfSubjectReview (`kubectl auth whoami`) returns this user.
- Audit events carry this user, including `extra`.

## Timing guarantees

| Event | Effect on tokens | Bound |
|---|---|---|
| Federation deleted or spec changed | rejected / evaluated against new spec | ≤ 60 s (normally watch latency) |
| ServiceAccount deleted | rejected; no grace | ≤ 60 s |
| ServiceAccount recreated | new UID; cross-namespace consent must be given again | — |
| Consent annotation removed | rejected | ≤ 60 s |
| Issuer unreachable | accepted with last good keys for ≤ 1 h, then rejected | — |
| Issuer rotates out a key | tokens signed with it rejected after next key refresh; a reused result ends within 60 s | ≤ 10 min + 60 s |
| Feature gate off / downgrade | rejected | at restart |

## Must-never list (test targets, SC-005–SC-007)

- Accept a token whose signature was not verified under the matched federation's own issuer state.
- Use keys fetched through one `(url, discoveryURL, certificateAuthority)` for a federation with a different triple.
- Accept a token for a ServiceAccount in another namespace without that ServiceAccount's annotation.
- Accept a token already accepted by, or issued for an issuer of, an operator authenticator or the ServiceAccount issuer.
- Emit a mapped group without the namespace prefix.
- Cause an outbound request or a status write from a token that fails verification, other than a rate-limited key refresh for an unknown `kid`.
