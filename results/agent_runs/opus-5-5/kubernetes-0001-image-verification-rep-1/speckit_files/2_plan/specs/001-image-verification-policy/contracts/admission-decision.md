# Contract: Admission decisions — denials, warnings, audit annotation, metrics

Covers FR-028, FR-029, FR-030, FR-022. Tests assert on these shapes.

## Denial (HTTP 403, `metav1.Status`)

- `reason: Forbidden`, `details.causes[]` one per failing (policy, binding, image).
- `message` = first cause. Format:

```text
pods "web-1" is forbidden: image verification policy "helios-signed" (binding "all-namespaces"): image "registry.helios.internal/app@sha256:ab…" (spec.containers[0]): <reason>
```

| Situation | `<reason>` |
|-----------|-----------|
| no signature verifies | `no signature verifiable with the configured keys` |
| keyless identity mismatch | `no signature from an identity matching issuer "https://token.actions.githubusercontent.com" and subject pattern "https://github.com/acme/*"` |
| keyless chain / tlog | `signing certificate does not chain to trust root "sigstore-public"` / `no valid transparency log inclusion for signature` |
| tag only (Enforce) | `images in scope of an enforcing policy must be referenced by digest; tag "v1" currently resolves to sha256:…` (digest omitted if resolution failed, with `(tag could not be resolved: <class> unavailable)`) |
| attestation missing | `required attestation "provenance" (predicateType "https://slsa.dev/provenance/v1") not found` |
| attestation untrusted / wrong subject | `attestation "provenance": not signed by a trusted identity` / `attestation "provenance": subject digest does not match image` |
| CEL false / error / cost | `attestation "provenance": condition evaluated to false` / `…: condition error: <err>` / `…: condition exceeded cost budget` |
| unavailable under Fail | `verification unavailable: registry "registry.helios.internal" unreachable (timeout after 10s); policy failurePolicy is Fail` (class ∈ registry, transparency log, certificate authority, TUF) |
| limits | `signature manifest exceeds 4MiB limit` / `more than 64 in-scope images` |
| unparseable | `image reference could not be parsed: <err>` |
| missing param (Deny) | `binding "team-a-keys": param ImageVerificationKeySet "team-a/keys" not found and parameterNotFoundAction is Deny` |
| namespace keys not permitted | `binding "x": policy "p" does not allow namespace-supplied keys` |

Messages never include credentials, `Authorization` headers, URLs with userinfo, or secret names' contents.

## Warning (HTTP `Warning` header, Warn action)

```text
image verification policy "helios-signed" (binding "all-namespaces"): image "…" (spec.containers[0]): <reason>
```
Tag references under Warn/Audit additionally: `… would be denied under Enforce: not digest-pinned (resolves to sha256:…)`.

## Audit annotation

Key `image-verification.k8s.io/decision`; value: compact JSON array (one element per evaluated pair), always written
for requests with ≥1 in-scope image, for every action including `Enforce` success (FR-028).

```json
[{"policy":"helios-signed","binding":"all-namespaces","bindingNamespace":"","actions":["Enforce"],
  "result":"allow","failOpen":false,
  "images":[{"image":"registry.helios.internal/app@sha256:ab…","container":"spec.containers[0]",
             "digest":"sha256:ab…","result":"allow","reason":"verified","cached":true}]}]
```
- `result` ∈ `allow` | `deny` | `warn` | `audit` | `failOpen`; `failOpen: true` plus `failOpenClass` when admitted via
  `failurePolicy: Ignore` (distinguishable, FR-028).
- Annotation value capped at 10 KiB; when truncated, `"truncated":true` is appended to the last element.

## Metrics (`plugin/pkg/admission/imageverification/metrics`)

All `ALPHA` stability, subsystem `image_verification`, namespace `apiserver`.

| Metric | Type | Labels | Meaning |
|--------|------|--------|---------|
| `apiserver_image_verification_decisions_total` | Counter | `policy`, `action` (`Enforce`/`Warn`/`Audit`), `result` (`allow`/`deny`/`failOpen`/`error`) | One per evaluated pair |
| `apiserver_image_verification_fail_open_total` | Counter | `policy`, `endpoint_class` | Admissions via Ignore |
| `apiserver_image_verification_cache_requests_total` | Counter | `result` (`hit`/`miss`) | Result cache lookups |
| `apiserver_image_verification_duration_seconds` | Histogram | `policy`, `result` | Wall time per pair evaluation; buckets 0.001…30 s |
| `apiserver_image_verification_outbound_requests_total` | Counter | `endpoint_class`, `code` (HTTP class `2xx`/`4xx`/`5xx`/`error`) | Outbound calls |
| `apiserver_image_verification_trust_root_refresh_failures_total` | Counter | `trust_root` | TUF refresh failures |

No label carries image names, digests, registries or namespace names (FR-030). `policy` and `trust_root` values are
cluster-admin-controlled object names.
