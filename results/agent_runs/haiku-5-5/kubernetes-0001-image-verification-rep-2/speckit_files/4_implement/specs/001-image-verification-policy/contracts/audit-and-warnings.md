# Contract: Audit annotation, client warnings, and metrics

**Feature**: `001-image-verification-policy` | **Plan**: [../plan.md](../plan.md) | **Data model**: [../data-model.md](../data-model.md)

Operators parse these outputs, so their shape is a contract. Changing a field name or meaning needs a KEP update.

## Audit annotation: `image-verification.k8s.io/decision`

Written once per admission event through the admission attributes annotation API (metadata level). Value is a JSON array with one object per (policy, image) pair, ordered by policy name, then by image as written in the Pod.

```json
[
  {
    "policy": "require-signed-prod",
    "policyGeneration": 3,
    "image": "registry.helios.internal/api:1.4",
    "digest": "sha256:4f2c…",
    "result": "deny",
    "action": "Enforce",
    "reason": "no signature from a trusted key",
    "failOpen": false,
    "cacheHit": true
  },
  {
    "policy": "require-signed-prod",
    "policyGeneration": 3,
    "image": "docker.io/library/nginx:1.27",
    "digest": "",
    "result": "allow",
    "action": "Enforce",
    "reason": "not covered by any applicable image pattern",
    "failOpen": false,
    "cacheHit": false
  }
]
```

Rules:

- `digest` holds the digest verified at admission (FR-034, spec edge case). For a tag, it is the digest the registry served at admission time, even though Pods are not rewritten.
- `result` is one of `allow`, `deny`, `indeterminate`.
- `failOpen: true` appears only when `result` is `indeterminate` and `failurePolicy` is `Ignore` (FR-025, FR-036).
- A namespace skip writes a single record with `"skipped": "namespace-skip-annotation"` and `"result": "allow"`, and no per-image decisions are needed (FR-038).
- No field carries credential content, token text, or registry auth headers (FR-033, SC-008).
- Without any applicable policy, nothing is written (FR-006).

## Client warning (`Warn` action, deny result)

Sent through the warning mechanism with agent `image-verification`. Text carries the same content as the audit record (FR-035):

```text
image-verification: policy "require-signed-prod" would reject image "registry.helios.internal/api:1.4" (digest sha256:4f2c…): no signature from a trusted key
```

When several images or policies are denied, one warning per (policy, image) pair. Warnings are not de-duplicated in Alpha (spec Assumptions).

## Client error (`Enforce`, deny or fail-closed indeterminate)

Denial:

```text
pods "api-7d9" is forbidden: image verification failed: policy "require-signed-prod" denied image "registry.helios.internal/api:1.4": no signature from a trusted key
```

Fail-closed indeterminate:

```text
pods "api-7d9" is forbidden: image verification failed: policy "require-signed-prod" could not complete verification of image "registry.helios.internal/api:1.4": registry did not respond within 10s
```

Rules:

- Names the policy and the image, and the reason (FR-023, FR-025).
- Never includes credential material, auth headers, or full registry response bodies (FR-033).
- The reason is short and actionable. Example: "registry did not respond within 10s" tells the operator which knob to change.

## Metrics (component-base metrics, names proposed)

| Metric | Type | Labels | Requirement |
|---|---|---|---|
| `apiserver_image_verification_decisions_total` | counter | `policy`, `action`, `result` | FR-037 |
| `apiserver_image_verification_fail_open_total` | counter | `policy` | FR-036 |
| `apiserver_image_verification_cache_requests_total` | counter | `result` (`hit`, `miss`) | FR-037 |
| `apiserver_image_verification_duration_seconds` | histogram | `policy`, `result` | FR-037 |

Label cardinality: `policy` is bounded by the number of policies, which is an operator-controlled set. Image names and digests are not labels.

## Compatibility notes

- With the gate off, no audit annotation, warning, or metric from this feature is emitted (FR-041).
- Clients that ignore warnings see no change under `Audit`.
