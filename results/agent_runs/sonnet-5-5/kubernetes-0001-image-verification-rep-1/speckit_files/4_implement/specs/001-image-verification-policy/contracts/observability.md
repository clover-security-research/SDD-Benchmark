# Contract: audit, warnings, metrics

**Audit annotation** key `image-verification.k8s.io/decision` (one per request; JSON value):
`{"policy":"<name>","action":"Enforce|Warn|Audit","result":"allow|deny|deny-would-have-occurred","failOpen":false,"images":[{"image":"<as submitted>","digest":"sha256:...","pinned":true,"reason":"<code>"}]}`.
Multiple policies produce one annotation per policy, keyed with the policy name suffix if needed to stay
unique, as VAP audit annotations do. No credentials, headers or raw registry bodies (FR-021).

**Warnings** (`Warn`): same content as human text, via `warning.AddWarning`.

**Deny message**: `image verification policy "<name>" denied image "<image>": <reason code and fix>`; tag-only:
`...requires a digest-pinned reference (repo@sha256:...)`.

**Metrics** (`apiserver_image_verification_*`, alpha stability):

| Metric | Labels |
|--------|--------|
| `decisions_total` | `policy`, `action`, `result` |
| `fail_open_total` | `policy`, `reason` |
| `cache_requests_total` | `result` (`hit`/`miss`) |
| `verification_duration_seconds` (histogram) | `result` |
