# Recipe Format Contract

```json
{
  "id": "rcp-2026-0412",
  "title": "Collect Loki connection debug logs",
  "keyId": "3f9a1c07b2d4e8aa",
  "expiresAt": "2027-01-15T00:00:00Z",
  "steps": [
    {"type": "log_level", "logger": "tsdb.loki", "level": "debug", "minutes": 30},
    {"type": "endpoint", "url": "https://idp.example.com/.well-known/openid-configuration"},
    {"type": "collector", "uid": "plugins"},
    {"type": "bundle", "afterMinutes": 30, "share": true}
  ],
  "signature": "<base64 Ed25519>"
}
```

- **Canonical form**: JSON of the object without `signature`, object keys sorted lexicographically, no insignificant whitespace, UTF-8, numbers as integers. Signature = Ed25519 over those bytes.
- **Key ID**: first 16 hex chars of SHA-256 of the raw 32-byte public key.
- **Limits**: ≤20 steps; strings ≤256 chars; `minutes` 1–1440; `afterMinutes` 0–1440; `level` ∈ {debug, info, warn, error}; `logger` must be a registered logger name; `collector.uid` must be a registered org-scoped collector (org apply) or any collector (server apply); endpoint URLs http/https, counted against `connectivity_max_endpoints`.
- **Strictness**: unknown fields or step types rejected (decoder with `DisallowUnknownFields`).
- **Verification order**: size/shape → canonical hash → publisher lookup (org, instance, built-in) → signature → expiry → step validation → permission rule (`log_level` ⇒ Grafana Admin, or org admin when publisher kind is builtin/instance and `org_log_level_recipes_enabled`; org-publisher recipes with `log_level` refused).
- **Plain-language rendering** is generated from validated steps server-side (e.g. "Set logger tsdb.loki to debug for 30 minutes, then restore").
