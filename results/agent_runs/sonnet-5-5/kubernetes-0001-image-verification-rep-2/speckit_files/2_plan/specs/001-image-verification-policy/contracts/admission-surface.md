# Contract: Admission Behavior, Audit, Warnings, Metrics

## Decision messages

Rejection text is `image verification policy "<policy>": image "<ref>" (digest <digest>): <reason>`. Reasons are fixed templates:
- `not signed by a trusted identity`
- `required attestation "<name>" missing or failed`
- `tag reference not allowed; reference the image by digest`
- `could not verify: <infrastructure class>`

Messages never contain credentials, secret values or raw upstream bodies.

## Audit annotation

Key: `image-verification.k8s.io/decision`. Value is JSON:

```json
{"policy":"p","binding":"ns/b","decision":"allow|deny|warn|audit-deny","failOpen":false,
 "images":[{"ref":"registry.example/app:1","digest":"sha256:...","result":"allow"}]}
```

An additional `image-verification.k8s.io/fail-open` annotation is set to `"true"` on fail-open admissions. Values are truncated to the audit annotation size limit.

## Warnings

In `Warn`, the client gets one warning per failing image: policy, image, resolved digest, reason. There is no de-duplication in Alpha.

## Metrics (stability: ALPHA, subsystem `apiserver_image_verification`)

| Name | Type | Labels |
|------|------|--------|
| `apiserver_image_verification_decisions_total` | counter | `policy`, `action`, `result` |
| `apiserver_image_verification_fail_open_total` | counter | `policy` |
| `apiserver_image_verification_cache_requests_total` | counter | `result` (`hit`/`miss`) |
| `apiserver_image_verification_duration_seconds` | histogram | `policy`, `result` |

## Behavioral invariants

1. The plugin never mutates the object.
2. With the gate off, the plugin is a no-op with no listers started.
3. Pods with no in-scope images cause no outbound connections.
4. `Ignore` applies to infrastructure errors only.
5. A cached decision is never served across differing inputs.
