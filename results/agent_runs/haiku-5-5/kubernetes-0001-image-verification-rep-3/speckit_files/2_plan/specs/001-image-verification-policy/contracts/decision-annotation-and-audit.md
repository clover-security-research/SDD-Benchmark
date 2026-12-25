# Contract: decision annotation, client warning, and audit annotations

**Feature**: [../spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md) | **Research**: D3, D4

## Pod annotation: `image-verification.k8s.io/decision`

Written by the plugin's mutating phase on Pod create (and on Pod update where the request is not a subresource). It is the only change verification makes to a Pod (research D4; spec change 1).

Value: a JSON object, compact, keys in this order:

```json
{
  "policies": ["team-signed"],
  "outcome": "deny",
  "images": [
    {
      "reference": "registry.helios.internal/app:1.4",
      "digest": "sha256:3f2c…",
      "policy": "team-signed",
      "outcome": "deny",
      "fromCache": false,
      "reason": "no signature from identity https://token.actions.githubusercontent.com issuer for subject https://github.com/acme/app"
    }
  ]
}
```

Rules:

- `outcome` at top level is the combined result: `deny` if any `Enforce` policy denied; otherwise `warn` if any `Warn` action fired; otherwise `audit` if any `Audit` action recorded; otherwise `allow`. `skipped` is used when no policy applies because of the skip annotation (FR-026).
- `images[].outcome` is one of `allow`, `deny`, `warn`, `audit`, `skipped`, `fail-open` (FR-029).
- `images[].digest` is always the resolved digest for the requester's own reference (FR-008, FR-016). It is empty when the reference could not be resolved and the outcome is `fail-open` or `deny` for that reason.
- `reason` is short and never includes registry contents beyond the decision (FR-016).
- Size: at most 16 KiB. When more images are in scope, the list is truncated, `truncated: true` is added at the top level, and the full record is in the audit log.
- Ephemeral-container updates (`pods/ephemeralcontainers`): the annotation is not persisted (research D4). The decision is in the warning and audit log only.

## Client warning (FR-031)

Under the `Warn` action, the admission response carries a warning. Warning text is the same content as the annotation, rendered as one line:

```text
image-verification: policy "team-signed" would deny registry.helios.internal/app:1.4 (digest sha256:3f2c…): no signature from identity …
```

Warnings are returned on every admission, including controller retries (spec Assumptions; no de-duplication in Alpha).

## Audit annotations (FR-029, FR-026)

Recorded with `audit.AddAuditAnnotation` on the request's audit event. Keys:

| Key | Value | When |
|---|---|---|
| `image-verification.k8s.io/decision` | Same JSON as the Pod annotation | Every decision that reaches the plugin |
| `image-verification.k8s.io/policy` | Comma-separated policy names | Every decision that applies a policy |
| `image-verification.k8s.io/fail-open` | Comma-separated `policy=reason` pairs | When `failureAction: Ignore` admitted a Pod after verification could not complete |
| `image-verification.k8s.io/skipped-by-annotation` | `"true"` | Namespace carries `image-verification.k8s.io/skip: "true"` (FR-026) |

Audit records are written for allow, deny, warn, audit, skipped and fail-open outcomes (SC-008).

## Metrics (FR-032)

Metric names use the `apiserver_admission_image_verification_` prefix and are Alpha stability:

| Metric | Labels | Type |
|---|---|---|
| `decisions_total` | `policy`, `outcome` | counter |
| `fail_open_total` | `policy` | counter |
| `cache_lookups_total` | `result` (`hit`, `miss`) | counter |
| `verification_duration_seconds` | `policy`, `result` (`ok`, `timeout`, `error`) | histogram |
