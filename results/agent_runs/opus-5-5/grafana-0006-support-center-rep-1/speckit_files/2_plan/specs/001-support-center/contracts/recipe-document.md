# Contract: Diagnostic recipe document

## Envelope

```json
{
  "recipe": {
    "id": "prom-timeouts-418223",
    "title": "Debug Prometheus query timeouts",
    "keyId": "3fa1c09e5b7d2a44",
    "expiresAt": "2026-12-20T00:00:00Z",
    "steps": [
      { "type": "logLevel", "logger": "tsdb.prometheus", "level": "debug", "durationMinutes": 240 },
      { "type": "logLevel", "logger": "data-proxy-log", "level": "debug", "durationMinutes": 240 },
      { "type": "endpoint", "url": "https://prometheus.corp.example/-/ready" },
      { "type": "collector", "collector": "plugins" },
      { "type": "bundle", "waitMinutes": 240, "collectors": ["connectivity"], "share": true, "shareLabel": "Ticket 418223" }
    ]
  },
  "signature": "base64(ed25519.Sign(priv, JCS(recipe)))"
}
```

- The submitted document must be ≤ 64 KiB of UTF-8 JSON. Unknown top-level fields → `recipe_malformed`.
- Unknown fields inside `recipe` or a step → `recipe_malformed` (strict decoding). Unknown fields would change what the
  signature covers without changing what is shown, so they are refused.
- Floats, duplicate keys, and nesting deeper than 4 levels → `recipe_malformed`.

## Signing

1. Take the `recipe` object.
2. Canonicalize it with RFC 8785 (JCS): object keys sorted by UTF-16 code units, no whitespace, integers in shortest
   form, strings with minimal JSON escaping (no `\u` escapes for non-ASCII or HTML characters).
3. `signature = base64std(Ed25519.Sign(privateKey, canonicalBytes))`.

Key encoding accepted by Grafana: PEM `-----BEGIN PUBLIC KEY-----` (PKIX, Ed25519) or base64std of the raw 32-byte key.
`keyId = lowercase(hex(sha256(raw32)))[0:16]`.

A test vector (key pair, recipe, canonical bytes, signature) is checked in as
`pkg/services/supportbundles/recipes/testdata/vector1.json`, together with a small Go helper
`pkg/services/supportbundles/recipes/recipesign` (test-only, not shipped as a CLI) used in tests and the quickstart.

## Step types

| type | fields | rules |
|---|---|---|
| `logLevel` | `logger` (string), `level` (`debug`\|`info`\|`warn`\|`error`), `durationMinutes` (int) | `1..1440`. The logger name matches `^[A-Za-z0-9._-]{1,100}$` and uses the same names as `[log] filters`. Only `builtin` and `instance` publishers. |
| `endpoint` | `url` | Same rules as bundle endpoints (FR-012, FR-013). Destination policy follows the scope where the recipe is applied. |
| `collector` | `collector` (UID) | Known. Org-scoped when applied on the org page. |
| `bundle` | `waitMinutes` (int `0..1440`), `collectors` ([]UID), `share` (bool, default false), `shareLabel` (string ≤ 190, optional) | At most one. The bundle gets `collectors ∪ collector-steps ∪ always-included`, with the endpoints from the endpoint steps. |

Anything else, including `profile`, → `recipe_step_unknown_type`.

## Verification result

`POST /api/support-bundles/recipes/verify?scope=org|instance` with body `{"document": "<pasted text>"}`.

Success `200`:

```json
{
  "valid": true,
  "recipe": { "id": "…", "title": "…", "expiresAt": "…" },
  "publisher": { "keyId": "3fa1c09e5b7d2a44", "displayName": "Grafana Labs Support", "type": "builtin" },
  "steps": [
    { "index": 0, "type": "logLevel", "summary": "Set logger tsdb.prometheus to debug on every Grafana server for 4 hours (affects all organizations)" },
    { "index": 4, "type": "bundle", "summary": "After 4 hours, create a support bundle with Connectivity check, Plugin information, Basic information and Server log excerpt, and create a share link labelled \"Ticket 418223\"" }
  ],
  "alreadyActiveRunUid": null
}
```

Failure `400`: `{"valid": false, "messageId": "<code>", "message": "<human text>", "details": {"step": 2}}`.

| code | meaning |
|---|---|
| `recipe_malformed` | JSON / schema problem |
| `recipe_unsigned` | `signature` missing or empty |
| `recipe_signature_invalid` | the signature does not verify, including content changed after signing |
| `recipe_untrusted_key` | key ID not found among built-in, instance and **current-org** publishers |
| `recipe_expired` | `expiresAt ≤ now` |
| `recipe_step_unknown_type` | |
| `recipe_log_level_duration` | > 1440 or < 1 |
| `recipe_log_level_invalid` | bad logger name or level |
| `recipe_log_level_org_publisher` | log level step from an org publisher (FR-033) |
| `recipe_collector_unknown` / `recipe_collector_instance_scope` | |
| `recipe_endpoint_*` | same suffixes as the bundle endpoint errors |
| `recipe_bundle_multiple` | more than one bundle step |

Signature verification happens **before** any step validation, so step errors are only reported for authentic
documents.
