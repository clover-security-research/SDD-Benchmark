# Contract: Diagnostic Recipe Document

**Feature**: `001-support-center` | Decisions: [../research.md](../research.md) R-13, R-14

## Document

```json
{
  "recipe": {
    "version": 1,
    "id": "loki-debug-418223",
    "title": "Loki debug logging for ticket 418223",
    "keyId": "3f9a0c1d2e4b5a69",
    "expiresAt": "2026-12-20T00:00:00Z",
    "steps": [
      { "type": "log_level", "logger": "datasource.httpclient", "level": "debug", "durationMinutes": 240 },
      { "type": "log_level", "logger": "tsdb.loki", "level": "debug", "durationMinutes": 240 },
      { "type": "endpoint", "url": "https://loki.internal.example.com/ready" },
      { "type": "collector", "collector": "plugins" },
      { "type": "bundle", "afterMinutes": 240, "collectors": ["connectivity"], "share": true }
    ]
  },
  "signature": "<base64 (std, padded) 64-byte Ed25519 signature>"
}
```

## Fields

| Field | Type | Rule |
|---|---|---|
| `recipe.version` | integer | must be `1` |
| `recipe.id` | string | 1–100 chars, `[A-Za-z0-9._-]` |
| `recipe.title` | string | 1–200 chars; shown as text |
| `recipe.keyId` | string | 16 lowercase hex chars; looked up in the trust set |
| `recipe.expiresAt` | string | RFC 3339 UTC; must be in the future at verify and apply |
| `recipe.steps` | array | 1–50 steps; at most one `bundle` step |
| `signature` | string | Ed25519 over canonical bytes of `recipe` |

Step types (unknown `type` or unknown fields → refused):

| `type` | Fields | Rule |
|---|---|---|
| `log_level` | `logger` string, `level` string, `durationMinutes` int | logger known to the server; level `debug|info|warn|error`, `trace` only in instance context; 1–1,440 |
| `endpoint` | `url` string | same validation and outbound protection as bundle endpoints; needs a `bundle` step |
| `collector` | `collector` string | registered; org-scope (or always-included) in org context; needs a `bundle` step |
| `bundle` | `afterMinutes` int, `collectors` string[], `share` bool | 0–1,440; collector rules as above |

## Canonicalisation and signing

1. Take the `recipe` member as parsed JSON.
2. Serialise with RFC 8785 (JSON Canonicalization Scheme): object members sorted by UTF-16 code units, no insignificant whitespace, RFC 8785 string escaping, integers in shortest decimal form. Floating-point numbers are not allowed in the schema.
3. `signature = Ed25519.Sign(privateKey, canonicalBytes)`, base64 standard encoding.
4. `keyId = lowercase hex(SHA-256(rawPublicKey32Bytes))[0:16]`.

Verification refuses: invalid JSON, duplicate keys, unknown fields, wrong types, signature that does not verify, key ID not in the trust set for the context, `expiresAt` in the past, any step rule violation. The response lists a machine-readable `reason` (see [http-api.md](./http-api.md) §3).

## Publisher keys

- Public key input: base64 (standard) of the raw 32-byte Ed25519 public key.
- `recipe_publisher_keys` (ini): comma-separated `<base64 key>:<display name>` entries.
- Built-in: "Grafana Labs Support", compiled into the binary.

A reference signing helper for tests lives in `pkg/services/supportbundles/recipes/recipestest` (test-only, generates key pairs and signs documents).
