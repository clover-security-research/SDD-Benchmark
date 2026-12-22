# Contract: Decisions, messages, audit annotations and metrics

Implements FR-033–FR-035, FR-027, FR-031, SC-007.

## Denial message (Enforce)

HTTP 403 `Forbidden`, `reason: Forbidden`, message:

```text
pods "web-7d9" is forbidden: image verification failed: policy "helios-internal": container "app" image "registry.helios.internal/app@sha256:1f2e…": <reason>
```

With multiple failures, entries are joined with `; ` in container order. The message lists at most 5
entries, then `(and N more)`.

## Reason vocabulary (stable strings, Alpha)

| Reason | When |
|--------|------|
| `no signature verifiable with the configured trust` | no signature verifies against keys/roots |
| `signer identity does not match any configured identity (issuer=<iss>, subject=<san>)` | keyless identity mismatch |
| `no transparency-log inclusion proof verifies against the trust root` | FR-014(b) |
| `signing time outside certificate validity` | FR-014(c) |
| `required attestation "<name>" (<predicateType>) not found` | FR-016 |
| `attestation "<name>" condition failed: <message or expression>` | CEL false |
| `attestation "<name>" condition error: <cel error>` | CEL error / non-bool (FR-018) |
| `image must be referenced by digest (repo@sha256:…) under an enforcing policy` | FR-010 |
| `verification could not complete: <infra cause>` | infra error under `failurePolicy: Fail` |
| `policy misconfigured: <cause>` | FR-028 under `failurePolicy: Fail` |

`<infra cause>` examples: `registry registry.x.io timed out after 10s`, `referrer limit 64 exceeded`,
`endpoint https://… not in trustEndpointAllowlist`, `registry registry.x.io resolves to internal address`.
These strings never include credentials, key PEM, token values or response bodies.

## Warning (Warn)

The same text as the denial reason, prefixed `image verification (warn): policy "<p>": …`, sent as an
HTTP `Warning` header. Unpinned references under Warn-only policies add `(unpinned — not enforceable)`.

## Audit annotation

Key `image-verification.k8s.io/decision`. The value is a JSON array, one element per applicable
(policy, trust source):

```json
[{"policy":"helios-internal","binding":"mandatory","actions":["Enforce"],
  "outcome":"deny","reason":"no signature verifiable with the configured trust",
  "images":[{"container":"app","image":"registry.helios.internal/app@sha256:1f2e…","digest":"sha256:1f2e…"}]}]
```

`outcome` ∈ `allow | deny | warn | fail-open | skipped-by-exemption | unpinned`. Under `Audit`, a failing
image yields `outcome: deny` with `actions: ["Audit"]` and the Pod is admitted. The annotation is emitted
only for in-scope Pods (FR-009). A Pod with no in-scope images gets no annotation.

## Metrics (component-base/metrics, stability ALPHA)

| Name | Type | Labels |
|------|------|--------|
| `apiserver_image_verification_decisions_total` | counter | `policy`, `action` (`Enforce`/`Warn`/`Audit`), `result` (`allow`/`deny`/`error`) |
| `apiserver_image_verification_fail_open_total` | counter | `policy` |
| `apiserver_image_verification_exemption_skips_total` | counter | — |
| `apiserver_image_verification_unpinned_total` | counter | `policy` |
| `apiserver_image_verification_cache_requests_total` | counter | `result` (`hit`/`miss`) |
| `apiserver_image_verification_duration_seconds` | histogram (0.005…10 s) | `policy`, `result` |
| `apiserver_image_verification_config_errors_total` | counter | `policy` |

No metric carries image, digest, namespace, binding or user labels (FR-035).
