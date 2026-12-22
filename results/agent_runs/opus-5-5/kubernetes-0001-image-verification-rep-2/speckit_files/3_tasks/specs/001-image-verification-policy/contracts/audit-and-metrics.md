# Contract: Admission Responses, Audit Annotation, Warnings, Metrics

**Feature**: `001-image-verification-policy` | Covers FR-029, FR-032, FR-033, FR-034 | Design: [../research.md](../research.md) R17

## Denial (Enforce)

HTTP 403, `metav1.Status{Reason: Forbidden}`, aggregated across failing pairs, one line per failing (policy, image). Format:

```text
pods "web-7c9" is forbidden: ImageVerificationPolicy "<policy>" (binding <kind>/<[ns/]name>) denied image "<canonical ref>": <reason text>
```

| Reason code | Reason text (contract) |
|---|---|
| `NotPinned` | `image must be referenced by digest to satisfy this policy, e.g. "<ref>@sha256:<digest>"` |
| `NoTrustedSignature` | `no signature from a trusted identity (checked N signature(s); expected key "<name>" / issuer "<issuer>" subject "<pattern>")` |
| `MissingAttestation` | `missing required attestation "<predicateType>" signed by a trusted identity for digest <digest>` |
| `RuleFailed` | `<rule message>` |
| `RuleEvaluationError` | `rule "<name>" could not be evaluated: <CEL error class>` |
| `Unavailable` | `verification could not complete: <endpoint host> <timeout\|connection refused\|TLS error\|HTTP <code>\|blocked destination\|limit <name> exceeded>` |
| `TrustRootURLNotAllowed` | `trust bundle "<ns>/<name>" trustedRoot.url is not on the API server's allowed trust-root URL list; ask a cluster administrator to allow it` |
| `TrustBundleNotFound` | `trust bundle <kind> "<[ns/]name>" referenced by binding not found` |
| `BindingMisconfigured` | `binding "<ns>/<name>" supplies trust material but policy "<p>" has spec.tenantTrust=Forbid` (or `… requires a trust bundle (spec.trust.fromBundle=Required) but none is set`) |

Messages never include remote response bodies, headers, resolved IP addresses, or credential identifiers (FR-029).

## Warnings (Warn)

Same text as denial, prefixed `[ImageVerificationPolicy]`, delivered via `k8s.io/apiserver/pkg/warning.AddWarning`. Tag-only references under Warn/Audit append ` (image not pinned by digest; verified digest <d> may differ from what the node pulls)`. De-duplication key: `(ownerReference.uid, pod-template-hash | controller-revision-hash label, policy, digest, reason)`, kept for `cacheTTL`; Pods without an owner are never de-duplicated.

## Audit annotation (all modes)

Key: `image-verification.k8s.io/decision`. Added for every request with at least one in-scope pair. Value: JSON array, ≤ 8 KiB (excess elements dropped and `{"truncated":true}` appended).

```json
[{"policy":"helios-build-signed",
  "binding":{"kind":"ImageVerificationPolicyBinding","name":"helios-build-signed-all"},
  "actions":["Enforce"],
  "outcome":"deny",
  "reason":"MissingAttestation",
  "images":[{"reference":"registry.helios.internal/pay/api@sha256:ab…",
             "digest":"sha256:ab…","pinned":true,
             "result":"fail","reason":"MissingAttestation"}]}]
```

`outcome ∈ {allow, deny, warn, audit-fail, fail-open, exempt}`. `exempt` is used when the skip annotation is honoured (FR-024) or the namespace is in `excludedNamespaces`. `fail-open` iff `failurePolicy: Ignore` admitted an `Unavailable` result (SC-007).

## Metrics (`component-base/metrics`, `StabilityLevel: ALPHA`)

| Name | Type | Labels |
|---|---|---|
| `apiserver_image_verification_policy_decisions_total` | Counter | `policy`, `enforcement_action` (`enforce\|warn\|audit`), `result` (`allow\|deny\|fail_open\|exempt\|error`) |
| `apiserver_image_verification_policy_fail_open_total` | Counter | `policy` |
| `apiserver_image_verification_policy_cache_requests_total` | Counter | `result` (`hit\|miss\|negative_hit`) |
| `apiserver_image_verification_policy_verification_duration_seconds` | Histogram (buckets 0.005…30) | `result` (`verified\|not_verified\|unavailable`) |
| `apiserver_image_verification_policy_outbound_requests_total` | Counter | `kind` (`registry\|token\|trust_root`), `code` (`2xx\|3xx\|4xx\|5xx\|error\|blocked`) |

No image, digest, namespace, binding, or host labels (FR-034). `fail_open_total` is incremented in the same code path that writes `outcome: fail-open`, which is what the SC-007 correlation test asserts.
