# Contract: admission behaviour, messages and audit records

## Requests the plugin acts on

| Resource | Operation | Subresource | Action |
|---|---|---|---|
| `pods` | CREATE, UPDATE | `""`, `ephemeralcontainers` | Verify images that are new relative to the old object. |
| `pods` | any | anything else | None. |
| `namespaces` | CREATE, UPDATE | any | Authorize changes to the skip annotation. |
| `imageverificationpolicybindings`, `clusterimageverificationpolicybindings` | CREATE, UPDATE | `""` | Cross-check `paramRef` against the policy's `paramKind`. |

The plugin is validating only. It never mutates any object.

## Outcome rules

1. A Pod is admitted iff no `(policy, binding)` evaluation with `Enforce` ends in a violation for any in-scope image.
2. Every applicable binding is evaluated independently; a pass under one never offsets a failure under another.
3. `failurePolicy: Ignore` turns *unavailability* into fail-open. It never applies to definitive failures.
4. No in-scope image → admitted, no credential read, no outbound request, no annotation.
5. Informers not yet synced → `503`-class retryable rejection for Pod create/update, not admission.

Unavailable: connection/DNS failure, HTTP 408/429/5xx, timeout, concurrency-queue timeout.
Definitive: everything else, including access denied, not found, bad signature, untrusted identity, missing transparency evidence, digest mismatch, tag reference under `Enforce`, unparseable reference, refused destination, TLS verification failure, exceeded bound, expression error, missing/malformed/empty parameters, inconsistent binding.

## Denial (HTTP 403, reason `Forbidden`)

```text
pods "web" is forbidden: ImageVerificationPolicy "helios-signed" (binding ClusterImageVerificationPolicyBinding/helios-signed-everywhere) denied image "registry.helios.internal/app@sha256:9f2c…": NoSignature: no signature for this digest was found in the repository
```

Multiple violations are joined, one clause per `(policy, binding, image)`, capped at 10 with "… and N more".

Selected fixed message fragments (stable for tests):

| Reason | Message contains |
|---|---|
| `DigestRequired` | `image must be referenced by digest (…@sha256:…); tag references are not verifiable under Enforce` |
| `RegistryUnavailable` / `Timeout` with `Fail` | `verification could not be completed: <cause>` |
| `ParamNotFound` | `parameter <Kind> "<ns>/<name>" referenced by binding "<binding>" was not found` |
| `ParamInvalid` | `parameter <Kind> "<ns>/<name>" is malformed: <field-level cause>` (never the content) |
| `NoTrustMaterial` | `no trusted keys or identities are in effect` |
| `DestinationRefused` | `registry address is not an allowed destination` |
| `ExpressionError` | `attestation "<name>": expression error: <CEL error>` |

Skip-annotation denial:

```text
namespaces "team-a" is forbidden: changing annotation "image-verification.k8s.io/skip" requires permission to "exempt" resource "imageverificationexemptions" in API group "policy.k8s.io"
```

## Warnings (HTTP `Warning: 299`)

Emitted for violations under `Warn`, for every fail-open, and for tag references seen under `Warn`/`Audit`. Same content as the denial clause. Identical texts are sent once per request.

```text
ImageVerificationPolicy "acme-ci-provenance": image "ghcr.io/acme/app:v1" (resolved to sha256:41aa…) failed verification: NoSignature: …; tag references are rejected under Enforce, pin the image by digest
ImageVerificationPolicy "helios-signed": image "registry.helios.internal/app@sha256:9f2c…" was admitted without verification (failurePolicy=Ignore): RegistryUnavailable: …
```

## Audit annotation

Key: `image-verification.k8s.io/decision`. Written once per request that evaluated at least one image or was exempted. Value is compact JSON:

```json
{
  "exempted": false,
  "decisions": [
    {
      "policy": "helios-signed",
      "binding": "ClusterImageVerificationPolicyBinding/helios-signed-everywhere",
      "param": "TrustBundle/team-a/team-a-keys",
      "images": [
        {
          "image": "registry.helios.internal/app@sha256:9f2c…",
          "digest": "sha256:9f2c…",
          "result": "deny",
          "reason": "NoSignature",
          "message": "no signature for this digest was found in the repository",
          "cached": false
        }
      ],
      "result": "deny",
      "enforced": true,
      "warned": false,
      "failOpen": false
    }
  ],
  "truncated": false
}
```

- `result`: `allow` \| `deny` \| `failopen`. `deny` with `enforced: false` is a Warn/Audit-only violation (the Pod was admitted).
- Exempt namespace: `{"exempted": true, "exemptionReason": "NamespaceAnnotation" | "SystemNamespace", "decisions": []}`.
- `param` carries kind/namespace/name only.
- At most 64 decision entries; beyond that `truncated: true` (denials are kept in preference to allows).
- Never contains credentials or parameter contents.

## Verified digests in client responses

Digests are always in the audit annotation. They are returned to the client only as part of warning or denial text.
