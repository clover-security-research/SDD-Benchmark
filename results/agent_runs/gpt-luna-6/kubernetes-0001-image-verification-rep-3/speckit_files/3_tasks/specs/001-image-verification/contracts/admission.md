# Admission Contract

## Evaluation

- The built-in validating plugin evaluates Pod create and update requests, including the `ephemeralcontainers` subresource. It does not modify the submitted object.
- The plugin considers regular containers, init containers, and ephemeral containers. It evaluates only images matching both an active binding/workload scope and the policy's image patterns.
- A tag is resolved on every request before cache lookup. A digest reference uses that digest directly.
- Every applicable policy is evaluated. Any enforcing noncompliance or `Fail` availability failure rejects the request with an actionable message naming the policy and image. A non-matching image or inactive policy does not require verification.
- `Enforce` rejects noncompliance. `Warn` admits and returns a client warning. `Audit` admits without a warning. `Fail`/`Ignore` applies only to registry/trust-service unavailability or timeout; `Ignore` admits and records a fail-open decision.
- Warnings for controller-created Pods should be de-duplicated per owning workload so each replica does not repeat the same warning.
- Namespace metadata `image-verification.k8s.io/skip: "true"` exempts verification only when set by an authorized namespace administrator. The exemption is present in the audit decision.
- Invalid API configuration, malformed trust parameters, and unauthorized parameter references fail closed with an actionable error. A missing parameter follows the policy's explicit missing-parameter behavior (default `Fail`); an `Ignore` outcome is recorded as fail-open.

## Audit annotation

Every evaluated or explicitly exempted request adds the audit annotation `image-verification.k8s.io/decision`. Its value is a bounded JSON array of per-policy entries containing policy and binding names, matched image references, resolved digests when available, result/action, and a concise reason or fail-open/exemption marker. Do not include registry credentials, raw signatures, full attestations, or private key material. When an audit record would exceed the annotation size budget, retain policy/image identifiers and outcome codes and omit verbose reason detail.

## Metrics

Metric labels use finite action/result enums plus policy name because the spec requires per-policy counts. Series count scales with configured policies; do not label by image, digest, namespace, or arbitrary error text.

| Metric | Type | Labels |
|---|---|---|
| `apiserver_image_verification_decisions_total` | Counter | `policy`, `action`, `result` |
| `apiserver_image_verification_fail_open_total` | Counter | `policy` |
| `apiserver_image_verification_cache_total` | Counter | `result` (`hit` or `miss`) |
| `apiserver_image_verification_duration_seconds` | Histogram | `result` |

These names are proposed contract names and must follow the repository's metric stability and registration conventions at implementation time.

