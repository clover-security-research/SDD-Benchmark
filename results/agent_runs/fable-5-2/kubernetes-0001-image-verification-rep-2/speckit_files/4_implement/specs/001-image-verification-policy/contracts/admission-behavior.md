# Contract: admission behaviour, messages, audit and metrics

What API clients and operators observe from the `ImageVerificationPolicy` admission plugin. Reasons and decision fields are defined in [../data-model.md](../data-model.md).

## Requests evaluated

| Resource / subresource | Operation | Evaluated |
|---|---|---|
| `pods` | CREATE | all image references |
| `pods` | UPDATE | only if the set of image references changed; only the new references |
| `pods/ephemeralcontainers` | UPDATE | same rule |
| anything else, incl. `pods` DELETE, `pods/status`, `pods/resize`, `pods/binding`, `pods/eviction` | any | never; no lookups, no outbound access |

Dry-run requests are evaluated like real ones (the plugin has no side effects on cluster state).

The plugin never changes the object.

## Denial

HTTP 403, `reason: Forbidden`, one line per failing (policy, image), sorted, at most 10 lines plus a count of the rest:

```text
pods "web" is forbidden: image verification failed:
  policy "internal-images-signed": image "registry.example/app@sha256:1b2c…": SignatureNotFound: no signature by a trusted key was found
  policy "internal-images-signed": image "registry.example/tools:1.4": TagNotAllowed: reference the image by digest (registry.example/tools@sha256:…)
```

Message text per reason (plugin-authored; nothing from registry responses, FR-034):

| Reason | Text |
|---|---|
| `TagNotAllowed` | `reference the image by digest (<repo>@sha256:…)` |
| `InvalidReference` | `image reference cannot be parsed` |
| `ImageNotFound` | `registry <host> reports the image does not exist` |
| `AccessDenied` | `registry <host> refused access; check imagePullSecrets` |
| `SignatureNotFound` | `no signature by a trusted key was found` / `no signature by a trusted identity was found` |
| `SignatureInvalid` | `a signature was found but does not verify for this image digest` |
| `IdentityMismatch` | `signatures were found, but none from an identity this policy trusts` |
| `AttestationMissing` | `no trusted attestation of type <predicateType> (requirement "<name>")` |
| `AttestationRuleFailed` | `attestation requirement "<name>" not satisfied` + policy `message` if set |
| `AttestationRuleError` | `attestation requirement "<name>" could not be evaluated: <CEL error class>` |
| `LimitExceeded` | `verification limit exceeded: <which limit>` |
| `DestinationNotAllowed` | `registry <host> resolves to an address the API server will not contact` |
| `TrustUnavailable` | `no usable trust material: <parameter object missing \| contains no valid public keys \| trust root not configured>` |
| `BindingNotPermitted` | `binding "<name>" supplies trust the policy does not permit` |
| `Timeout` | `verification did not complete within <d>` |
| `RegistryUnavailable` | `registry <host> could not be reached` |

A resolved digest is included only in denial and warning text (FR-050).

## Warnings

`Warning: 299` headers, one per unique (policy, image, reason) in the request:

- Warn-mode failure: same line format as a denial, prefixed `image verification (warn): `.
- Admission by tag under `ResolveAtAdmission`: `policy "p": image "<ref>" was verified by tag as <digest>; this holds only at admission time`.
- Ineffective namespaced binding: `binding "team-a/b" has no effect: <why>`.

Audit-only failures and successes produce no warning.

## Audit annotation

Key: `image-verification.k8s.io/decision`. Present on every evaluated request that had at least one applicable pair or exemption. Value is JSON:

```json
{
  "outcome": "Denied",
  "evaluations": [
    {
      "policy": "internal-images-signed",
      "binding": "internal-images-signed-everywhere",
      "actions": ["Enforce"],
      "images": [
        {"image": "registry.example/app@sha256:1b2c…", "digest": "sha256:1b2c…", "byTag": false,
         "result": "Failed", "reason": "SignatureNotFound"},
        {"image": "registry.example/base:3", "digest": "sha256:77aa…", "byTag": true,
         "result": "Verified"}
      ]
    }
  ],
  "exemptions": [
    {"policy": "internal-images-signed", "binding": "…", "cause": "NamespaceNotSelected"}
  ]
}
```

- `outcome`: `Admitted` | `Denied` | `AdmittedWithWarnings` | `AdmittedFailOpen`.
- An image admitted because of `failurePolicy: Ignore` has `"result": "Unavailable", "failOpen": true`.
- Namespaced bindings appear as `"<namespace>/<name>"`.
- `exemptions[].cause`: `NamespaceNotSelected` | `ControlPlaneNamespace` | `ParameterNotFound` (missing parameter under `paramNotFoundAction: Skip`) | `BindingNotEffective` (namespaced binding the policy does not permit).
- Never contains credentials, secret names' contents, or registry response bodies.
- Capped at 16 KiB; when truncated, `"truncated": true` and the failing entries are kept first.

## Metrics (stability: ALPHA)

| Name | Type | Labels |
|---|---|---|
| `apiserver_image_verification_decisions_total` | counter | `policy`, `action` (`enforce`\|`warn`\|`audit`), `result` (`verified`\|`failed`\|`unavailable`) |
| `apiserver_image_verification_fail_open_total` | counter | `policy` |
| `apiserver_image_verification_cache_requests_total` | counter | `result` (`hit`\|`miss`) |
| `apiserver_image_verification_duration_seconds` | histogram | `result` |

One decision is counted per (pair, image). Duration covers one uncached image verification.

## Guarantees

1. Outcome depends only on the stored objects, instance configuration and registry content — not on which API server answers or on cache state.
2. A pair is never removed, relaxed or re-parameterised by any object in another namespace or by any namespaced object the policy has not opted in to.
3. Time added to one request ≤ `verificationTimeout`; requests with no in-scope new image add no network I/O.
4. `failurePolicy: Ignore` applies to `Timeout` and `RegistryUnavailable` only.
5. With the feature gate off: no evaluation, no outbound connections, no annotation.
