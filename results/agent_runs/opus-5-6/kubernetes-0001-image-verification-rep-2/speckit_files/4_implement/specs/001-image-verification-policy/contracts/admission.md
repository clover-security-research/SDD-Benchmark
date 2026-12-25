# Contract: Admission behaviour, audit and metrics

## Requests evaluated

| Request | References evaluated |
|---|---|
| Create `pods` | All containers, init containers, ephemeral containers, image volumes |
| Update `pods`, `pods/ephemeralcontainers`, `pods/dynamic` | Those added, or changed for the same container or volume name |
| Any other Pod request, and all deletes | None, and no outbound calls |
| Create or update `namespaces`, `namespaces/status`, `namespaces/finalize` | Exemption guard only |

Dry-run requests are evaluated normally. They have no persistent side effects.

## Responses

Denials are HTTP 403, reason `Forbidden`, with one `details.causes` entry per failing image and binding. The cause type is `ImageVerificationFailed` or `ImageVerificationUnavailable`.

```text
ImageVerificationPolicy "helios-signed" (binding "helios-everywhere") denied image "registry.helios.internal/app:v1" (spec.containers[0].image): image must be referenced by digest, for example registry.helios.internal/app@sha256:<digest>
ImageVerificationPolicy "helios-signed" (binding "helios-everywhere") denied image "registry.helios.internal/app@sha256:ab..." (spec.containers[0].image): no signature from a trusted key was found
ImageVerificationPolicy "helios-signed" (binding "helios-everywhere") could not verify image "registry.helios.internal/app@sha256:ab..." (spec.containers[0].image): the registry did not respond in time
namespaces "team-a" is forbidden: changing annotation "image-verification.k8s.io/skip" requires permission "manage" on imageverificationexemptions.policy.k8s.io at cluster scope
```

`Warn` returns the same text without "denied" as a `Warning` header. For Pods with a controller owner, an identical warning is sent once per namespace and controller UID per cache lifetime. Namespaced bindings appear as `"namespace/name"`. A denial describes at most 10 images in its message, and all of them in `details.causes`.

Messages never contain secret values, remote response bodies or connection errors. If the server's own credentials were used, they also omit resolved digests, identities and attestation contents. Text from expressions is limited to the policy's static `message`.

## Reasons

| Class | Values |
|---|---|
| Failed | `InvalidReference`, `NotDigestPinned`, `NoTrustedSignature`, `MissingAttestation`, `AttestationMismatch`, `ExpressionFailed`, `ExpressionError`, `NotFound`, `AccessDenied`, `DestinationBlocked`, `LimitExceeded`, `MalformedEvidence`, `TLSError`, `ParameterNotFound`, `ConfigurationError` |
| Unavailable | `RegistryUnavailable`, `TrustEndpointUnavailable`, `Timeout`, `CapacityExceeded` |

`AttestationMismatch` is accompanied in the audit record by the cause: untrusted signer, other digest, or expression.

## Audit annotation

Key `image-verification.k8s.io/decision`, at most 10 KiB of JSON:

```json
{
  "decision": "allowed",
  "exempt": false,
  "failOpen": true,
  "truncated": false,
  "results": [{
    "policy": "helios-signed", "binding": "helios-everywhere", "bindingNamespace": "",
    "field": "spec.containers[0].image", "image": "registry.helios.internal/app@sha256:ab...",
    "digest": "sha256:ab...", "outcome": "Unavailable", "reason": "Timeout",
    "actions": ["Enforce"], "cached": false, "failOpen": true, "notDigestPinned": false
  }]
}
```

- Written for every request with at least one result, and for every Pod request in an exempt namespace that introduces an image (`"exempt": true`, no results).
- `outcome` is `Passed`, `Failed` or `Unavailable`. Results can also have `parameter` (the parameter object) and `cause` (see `AttestationMismatch`). A tag that passes under `Warn` or `Audit` has reason `NotDigestPinned`.
- `omitted` has the number of dropped results by reason.
- When too large, passing results are dropped first, then warnings and audit-only failures. If denials and fail-open results still do not fit, long strings are shortened and per-reason counts are added.

## Metrics

All are Alpha. Labels never contain image names, namespaces or namespaced binding names.

| Name | Type | Labels |
|---|---|---|
| `apiserver_image_verification_decisions_total` | counter | `policy`, `action`, `outcome`, `reason` |
| `apiserver_image_verification_duration_seconds` | histogram | `outcome`, `cached` |
| `apiserver_image_verification_fail_open_total` | counter | `policy`, `reason` |
| `apiserver_image_verification_exempt_total` | counter | none |
| `apiserver_image_verification_cache_requests_total` | counter | `result` (`hit`, `miss`) |
| `apiserver_image_verification_inflight` | gauge | `state` (`waiting`, `running`) |
| `apiserver_image_verification_trust_root_info` | gauge | `hash`; value is load time in Unix seconds |

`policy` is safe as a label, because only cluster-level writers can create policies. Names must be checked against PRD §12 (see [research R16](../research.md#r16-flags-plugin-configuration-and-names)).
