# Contract: Audit, warnings and metrics

## Audit annotation

Key `image-verification.k8s.io/decision`. One JSON value per evaluated request:

```json
{
  "decision": "Allowed",
  "policies": [
    {
      "policy": "company-signed",
      "binding": "company-signed",
      "actions": ["Enforce"],
      "images": [
        {
          "image": "registry.helios.internal/web@sha256:...",
          "digest": "sha256:...",
          "outcome": "FailOpen",
          "reason": "RegistryUnavailable"
        }
      ]
    }
  ]
}
```

- `decision`: `Allowed`, `Denied`, `Limited`, or `Skipped`. `Skipped` has an empty `policies` list.
- `binding`: `name` for a cluster binding, `namespace/name` for a namespaced one.
- `outcome`: `Pass`, `Fail`, `Unavailable`, `FailOpen`, or `Limited`. `FailOpen` is `Unavailable` under an `Ignore` policy.
- `param` (optional): `namespace/name` or `name`.
- `tagOnly: true` when the reference had no digest.
- Requests with no new or changed images, and Pods to which no policy applies, get no annotation.

`reason` values: `Verified`, `DigestRequired`, `NoTrustedSignature`, `AttestationMissing`, `AttestationNotSatisfied`, `ImageNotFound`, `AccessDenied`, `AddressNotAllowed`, `TLSVerificationFailed`, `InvalidReference`, `InvalidContent`, `ContentLimitExceeded`, `InvalidPolicy`, `InvalidParameter`, `ParameterNotFound`, `InvalidTrustRoot`, `RequestBudgetExceeded`, `ConcurrencyLimitExceeded`, `RegistryUnavailable`, `TrustServiceUnavailable`.

## Warnings

Same text as denials, prefixed `would be` where `Enforce` would reject. Identical warnings appear once per request. For Pods with a controller owner, a repeated warning is suppressed for the cache lifetime, per namespace, owner and message.

## Metrics

All `ALPHA`, registered with `legacyregistry`.

| Metric | Type | Labels |
|---|---|---|
| `imageverification_decisions_total` | Counter | `policy`, `action`, `result` |
| `imageverification_failopen_total` | Counter | `policy` |
| `imageverification_cache_hits_total` | Counter | none |
| `imageverification_cache_misses_total` | Counter | none |
| `imageverification_verify_duration_seconds` | Histogram | none |

- `decisions_total` increments once per request, policy and action. `result` is the worst image outcome, in the order `fail`, `limited`, `failopen`, `unavailable`, `pass`. Exempt requests count as `policy=""`, `action=""`, `result="skipped"`.
- `failopen_total` increments once per request and policy when any image had outcome `FailOpen`, independently of `result`.
- `verify_duration_seconds` observes uncached image verification only. Buckets run from 5 ms to 30 s.

## Data that never appears

Credentials, token values, remote response bodies, full URLs, attestation contents and CEL error text do not appear in messages, logs, metrics or audit records.
