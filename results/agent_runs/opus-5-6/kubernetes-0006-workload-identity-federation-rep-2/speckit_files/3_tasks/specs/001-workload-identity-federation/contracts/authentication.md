# Contract: Token Authentication

## Request

`Authorization: Bearer <JWT>`, or the same token in a TokenReview.

The default audience to request from the external issuer is:

```text
<cluster federation audience>/federations/<federation namespace>/<federation name>
```

Tools that derive it from the server address, such as the CI action, need the operator to set the cluster audience to that external address, without a trailing slash.

## Evaluation order

1. Existing authenticators, including operator JWT and webhook. If one accepts, that is the result.
2. Refuse if issuer and audience both match an operator JWT authenticator, or the issuer is this cluster's own.
3. If the token has an audience under `<cluster audience>/federations/`, consider only the federation it names. Refuse if there are none or several.
4. Otherwise consider federations matching issuer, custom audience and subject, oldest first, then by namespace and name.

Every candidate must pass **all** of these before an identity exists:

| Check | Rule |
|---|---|
| Signature | Asymmetric algorithm, key from this federation's own issuer entry |
| `iss` | Equals `spec.issuer.url` |
| `exp` | Required, not passed, no leeway |
| `nbf`, `iat` | If present, at most 60 s in the future |
| `aud` | Contains an accepted audience |
| `sub` | Required, matches an entry in `spec.subjects`, case-sensitive |
| Claim rules | All pass; an evaluation error counts as failure |
| Mappings | Evaluate without error |
| Federation | Exists and is not being deleted |
| Consent | For another namespace, the ServiceAccount lists this federation |
| ServiceAccount | Exists and is not being deleted |

For step 4, a candidate that fails is skipped. A candidate that cannot be decided because its keys are not available yet ends the evaluation with a refusal.

## Response

- **Accepted**: the identity in [data-model.md](../data-model.md#resulting-identity). The same identity is returned by TokenReview, shown by `kubectl auth whoami` and recorded in the audit event's `user`.
- **Refused**: an ordinary `401`. In TokenReview, `authenticated: false` with nothing about federation in `error`. The response never says which check failed.

## Timing

| Event | Effect on every API server |
|---|---|
| Federation deleted or changed, ServiceAccount deleted, consent withdrawn | New requests refused within 60 s |
| ServiceAccount recreated | Accepted within 10 s |
| Issuer rotates its keys | Picked up on the first token signed by the new key, or within 10 minutes |

Requests already in progress, such as watches, are not interrupted. Components that cache TokenReview results, such as the kubelet, apply their own cache lifetime on top.
