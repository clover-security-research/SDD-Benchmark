# Contract: Recipe document

```json
{
  "recipe": {
    "id": "rcp-2026-12-0042",
    "title": "Loki connectivity debugging",
    "publisherKeyId": "9f2c1ab04d7e5513",
    "expiresAt": "2027-01-10T00:00:00Z",
    "steps": [
      {"type":"log-level","logger":"datasource.httpclient","level":"debug","durationMinutes":240},
      {"type":"log-level","logger":"tsdb.loki","level":"debug","durationMinutes":240},
      {"type":"endpoint","url":"https://loki.internal.example.com/ready"},
      {"type":"collector","collector":"connectivity"},
      {"type":"collector","collector":"plugins"},
      {"type":"bundle","afterMinutes":240,"share":true,"shareLabel":"Grafana Labs"}
    ]
  },
  "signature": "<base64 Ed25519 signature>"
}
```

- **Signature**: Ed25519 over the RFC 8785 canonical JSON bytes of the `recipe` object. The public key is found by `publisherKeyId`, which is the first 16 hex characters of SHA-256 of the raw public key.
- **Required**: `id`, `title`, `publisherKeyId`, `expiresAt` (future), at least one step.
- **log-level**: `logger` must exist, `level` in `debug|info|warn|error`, `durationMinutes` is 1 to 1440.
- **endpoint**: `http`/`https` URL, subject to the limits of bundles (10 total) and the SSRF guard.
- **collector**: Must name a registered collector that is valid for the scope where the recipe is applied.
- **bundle**: `afterMinutes` is 0 or more. It runs with the listed collectors, the endpoint and collector steps, and always-included collectors. `share` is optional.
- Any other `type`, or any unknown field inside a step, causes refusal (`unknown_step`).
- Max document size 64 KB.
