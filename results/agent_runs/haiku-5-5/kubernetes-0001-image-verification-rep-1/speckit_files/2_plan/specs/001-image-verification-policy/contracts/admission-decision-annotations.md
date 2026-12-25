# Contract: Admission Decision Annotations, Warnings, and Metrics

**Feature**: `001-image-verification-policy`

This contract covers what operators and dashboards observe from each admission decision. It is the interface for audit log consumers and alerting.

## Audit annotation

- **Key**: `image-verification.k8s.io/decision` (FR-033)
- **Written**: on every admission decision for a Pod that has at least one in-scope image, and on namespace-skipped Pods (FR-030).
- **Value**: JSON object, shape below. Keys are stable within Alpha.

```json
{
  "policy": "helios-signed",
  "outcome": "deny",
  "namespaceSkipped": false,
  "namespaceKeyIgnored": false,
  "images": [
    {
      "ref": "registry.helios.internal/app:1.4",
      "digest": "sha256:<64 hex>",
      "outcome": "deny",
      "reason": "no trusted signature found"
    }
  ]
}
```

Rules:

- `outcome` at the top level is `allow` or `deny` for the Pod. `failOpen` appears only on the image entry, and it is also reported under the separate fail-open annotation in the next section.
- `digest` is the digest the verifier resolved at admission (FR-008). For a digest reference, it is the referenced digest.
- `reason` names the cause without credential material (FR-037).
- The Pod is never modified (FR-009). The audit annotation is the only write.

## Fail-open event

- Written on the same request as the decision, using the key `image-verification.k8s.io/decision` with `"outcome": "failOpen"` on each affected image, and counted separately in metrics (FR-034).
- Fail-open results are never cached (FR-027).

## Client warning

- Sent only for the `Warn` validation action (FR-028, FR-029).
- Text format: `image-verification: policy "<name>" warn for <image>: <reason>`.
- Warnings never include credentials (FR-037).

## Rejection message

- Sent for `Enforce` denials and for `Fail`-policy verification errors (FR-021).
- Names the image and the reason. The failing image only, when the Pod has several (spec Edge Cases).
- Verification errors state that verification could not complete and why, for example `image-verification: could not verify registry.helios.internal/app:1.4 under policy "helios-signed": registry unreachable (timeout 10s)`.

## Metrics

Registered on the kube-apiserver metrics endpoint (FR-035). Names use the `apiserver_image_verification_` prefix.

| Metric | Type | Labels | Covers |
|---|---|---|---|
| `apiserver_image_verification_decisions_total` | counter | `policy`, `action`, `result` | Decisions by policy, validation action, and result (FR-035) |
| `apiserver_image_verification_fail_open_total` | counter | `policy` | Fail-open events by policy (FR-034) |
| `apiserver_image_verification_cache_requests_total` | counter | `result` (`hit`, `miss`) | Cache hits and misses (FR-035) |
| `apiserver_image_verification_duration_seconds` | histogram | `policy`, `result` | Verification duration (FR-035) |

Label values are bounded: `policy` is the policy name, `result` and `action` are from fixed enums. Image references and digests are never metric labels, to avoid unbounded cardinality.
