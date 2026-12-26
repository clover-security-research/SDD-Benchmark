# Contract: Decisions, Messages, Audit and Metrics

## Reason categories (closed set)

Only these strings, plus fixed facts (policy, binding, image reference, digest), reach users. Content returned by registries or trust endpoints is never included (FR-032).

| Reason | Class | When |
|---|---|---|
| `Verified` | pass | Signature and all required attestations accepted |
| `NoSignature` | fail | Registry answered; no signature material for the digest |
| `SignatureInvalid` | fail | Signatures exist; none verifies under the trusted keys/identities, or none is over this digest |
| `IdentityMismatch` | fail | Keyless signature chains to the root but no `{issuer, subject}` entry matches |
| `CertificateUntrusted` | fail | Certificate does not chain to the trust root, or signing time not proven inside its validity |
| `AttestationMissing` | fail | No accepted attestation of a required predicate type |
| `ConditionFailed` | fail | An attestation condition evaluated to false |
| `ConditionError` | fail | An attestation condition errored or was not boolean |
| `ImageNotFound` | fail | Registry answered that the image or tag does not exist |
| `RegistryUnauthorized` | fail | Registry refused the available credentials (401/403) |
| `BlockedDestination` | fail | Registry or trust endpoint resolved to a refused address, or used a non-HTTPS redirect |
| `LimitExceeded` | fail | A fixed limit was exceeded |
| `ParamsNotFound` | fail | Parameter object missing and `parameterNotFoundAction: Deny` |
| `ParamsNotPermitted` | fail | Binding's `paramRef` is not allowed by the policy |
| `ParamsInvalid` | fail | Parameter object has no usable keys or is malformed |
| `TrustRootNotPermitted` | fail | Namespaced trust root names an unapproved endpoint |
| `TrustRootInvalid` | fail | Trust root could not be built from the material supplied |
| `InvalidImageReference` | fail | Image string cannot be normalized |
| `RegistryUnavailable` | unavailable | Connection failure, 408/429/5xx from the registry |
| `TrustRootUnavailable` | unavailable | Same, from a trust endpoint, with no cached material |
| `Timeout` | unavailable | Verification deadline exceeded |

`failurePolicy` applies to the `unavailable` class only (FR-042).

## Denial message (`Enforce`)

HTTP 403, `reason: Forbidden`. One line per failing image, first 5 images, then `and N more`.

```text
pods "<pod>" is forbidden: ImageVerificationPolicy "<policy>" (binding "<[namespace/]binding>") denied the request: <detail>
```

`<detail>` by reason (image shown as `<normalized-ref>@<digest>` when the digest is known):

| Reason | Detail |
|---|---|
| `NoSignature` | `no signature found for <image> trusted by policy "<policy>"; sign the image or use one that is signed` |
| `SignatureInvalid` | `no signature on <image> verifies against the keys or identities trusted by policy "<policy>"` |
| `IdentityMismatch` | `<image> is signed, but not by an identity listed in policy "<policy>"` |
| `CertificateUntrusted` | `the signing certificate for <image> is not trusted by the policy's trust root, or the signature has no proof it was made while the certificate was valid` |
| `AttestationMissing` | `<image> has no trusted attestation of type "<predicateType>" required by policy "<policy>"` |
| `ConditionFailed` | `attestation "<predicateType>" for <image> does not satisfy the policy: <condition message or "condition #<n>">` |
| `ConditionError` | `condition #<n> on attestation "<predicateType>" could not be evaluated for <image>; the attestation may lack a field the policy reads` |
| `ImageNotFound` | `<image> was not found in its registry` |
| `RegistryUnauthorized` | `the registry refused access to <repository> with the pull credentials available to this Pod; add an imagePullSecret that can read it` |
| `BlockedDestination` | `<host> resolves to an address the API server will not contact (loopback, link-local or unspecified)` |
| `LimitExceeded` | `verification material for <image> exceeds the supported limits` |
| `ParamsNotFound` | `parameter <kind> "<[namespace/]name>" referenced by the binding does not exist` |
| `ParamsNotPermitted` | `policy "<policy>" does not accept parameters from this binding` |
| `ParamsInvalid` | `parameter <kind> "<[namespace/]name>" contains no usable public keys` |
| `TrustRootNotPermitted` | `trust root in <kind> "<namespace/name>" names an endpoint that is not approved for namespace-scoped trust bundles` |
| `TrustRootInvalid` | `trust root "<name>" has no usable certificates or log keys` |
| `InvalidImageReference` | `image "<original>" is not a valid image reference` |
| unavailable class, `failurePolicy: Fail` | `verification of <image> could not be completed (<RegistryUnavailable\|TrustRootUnavailable\|Timeout>) and policy "<policy>" has failurePolicy Fail; retry when the registry is reachable` |

`<condition message>` is the policy author's static `message` string, never data from the attestation.

## Warning (`Warn`)

Same text, prefixed `Warning: ImageVerificationPolicy "<policy>": `, delivered as an API warning header. At most one per (policy, image) per request (FR-047). Not sent under `Audit`.

## Audit annotation

Key: `image-verification.k8s.io/decision`. Written once per request for which at least one policy applied or the exemption applied. Value: compact JSON, at most 8 KiB.

```json
{
  "outcome": "deny",
  "policies": [
    {
      "policy": "helios-signed",
      "binding": "helios-signed-everywhere",
      "bindingNamespace": "",
      "actions": ["Enforce"],
      "images": [
        {"image": "registry.helios.internal/app:v1",
         "digest": "sha256:…",
         "result": "fail",
         "reason": "NoSignature",
         "cached": false}
      ]
    }
  ],
  "truncated": false
}
```

| Field | Values |
|---|---|
| `outcome` | `allow`, `deny`, `fail-open`, `exempt` |
| `policies[].images[].result` | `pass`, `fail`, `unavailable` |
| `policies[].images[].reason` | a reason category |
| `truncated` | `true` when entries were dropped to fit; `outcome` is always present |

Exempt requests: `{"outcome":"exempt","exemptNamespace":"<ns>"}`.

Requests where no policy applies get no annotation (US1 scenario 6).

## Metrics

All `ALPHA` stability, registered in kube-apiserver's legacy registry only when the gate is on.

| Name | Type | Labels | Meaning |
|---|---|---|---|
| `apiserver_image_verification_decisions_total` | counter | `policy`, `action` (`enforce`/`warn`/`audit`), `result` (`pass`/`fail`/`unavailable`) | One per (policy/binding pair, image, action) |
| `apiserver_image_verification_fail_open_total` | counter | `policy` | Images admitted through `failurePolicy: Ignore` |
| `apiserver_image_verification_exempt_total` | counter | none | Pod requests admitted under the namespace exemption |
| `apiserver_image_verification_cache_requests_total` | counter | `result` (`hit`/`miss`) | Decision cache lookups |
| `apiserver_image_verification_duration_seconds` | histogram | `result` (`pass`/`fail`/`unavailable`), `cached` (`true`/`false`) | Time to decide one image under one policy |

No label carries image names, digests, namespaces or credentials.

## Logs

Structured, via `klog`. V(2): per-request summary for deny and fail-open. V(4): per-image steps with HTTP status codes and hosts. Response bodies, `Authorization` headers and secret contents are never logged.
