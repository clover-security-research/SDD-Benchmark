# Contract: Diagnostic recipe

> The spec fixes the outer fields and step type names and refers to "the PRD's fields" for the rest. The PRD is not in this repository, so the **step field names below are proposed** and must be confirmed before implementation.

```json
{
  "recipe": {
    "id": "loki-timeouts-4711",
    "title": "Loki timeouts",
    "keyId": "0123456789abcdef",
    "expiresAt": "2026-12-31T00:00:00Z",
    "steps": [
      { "type": "log_level", "logger": "plugin.loki", "level": "debug", "durationMinutes": 240 },
      { "type": "endpoint", "url": "https://idp.example.com/.well-known/openid-configuration" },
      { "type": "collector", "uid": "connectivity" },
      { "type": "bundle", "delayMinutes": 240, "share": true }
    ]
  },
  "signature": "<base64 Ed25519 signature>"
}
```

## Signature

The Ed25519 signature is over the RFC 8785 canonical form of the `recipe` value, encoded as UTF-8. `keyId` is the first 16 lower-case hexadecimal characters of the SHA-256 of the raw 32-byte public key.

## Verification order

1. Document at most 64 KiB, valid UTF-8 JSON, no duplicate names, only `recipe` and `signature` at the top level.
2. Canonicalise `recipe`; find publishers visible in the scope with that `keyId`. None: `unknownPublisher`.
3. Verify with the full key. Failure: `badSignature`. No recipe content is shown before this passes.
4. Strictly decode the canonical bytes. Unknown fields or step types refuse the whole recipe.
5. Check expiry, then step rules, then whether the applying user may do each step.

Apply runs all five steps again on the submitted document.

## Step rules

| Step | Fields | Rules |
|---|---|---|
| `log_level` | `logger`, `level`, `durationMinutes` | instance-trusted publisher only; `debug`, `info` or `warn`; 1 to 1,440 minutes; `org_recipe_log_levels_enabled` when applied in an org. A level no more detailed than the configured one is allowed and has no effect. Unknown logger: warning. |
| `endpoint` | `url` | same rules as the create request |
| `collector` | `uid` | must be allowed in the scope |
| `bundle` | `delayMinutes`, `share` | at most one; delay 0 to 1,440; `share` optional, refused when sharing is off or bundles are encrypted |

- 1 to 20 steps. `id` is up to 64 characters of `[A-Za-z0-9._-]`; `title` up to 200 characters without control characters.
- `endpoint` and `collector` steps require a `bundle` step. An `endpoint` step also selects the connectivity collector.
- The bundle uses the always-included collectors plus those listed. If none are listed, it uses the scope's default collectors.
- Endpoints in total are limited by `connectivity_max_endpoints`.
