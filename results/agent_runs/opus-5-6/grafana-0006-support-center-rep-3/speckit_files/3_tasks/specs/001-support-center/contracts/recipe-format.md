# Contract: Diagnostic Recipe

A UTF-8 JSON document of at most 64 KB.

```json
{
  "recipe": {
    "version": 1,
    "id": "oauth-login-loop-2026-12",
    "title": "OAuth login loop",
    "keyId": "0123456789abcdef",
    "expiresAt": "2027-01-10T00:00:00Z",
    "steps": [
      { "type": "log_level", "logger": "oauth.generic_oauth", "level": "debug", "durationMinutes": 240 },
      { "type": "endpoint", "url": "https://idp.example.com/.well-known/openid-configuration" },
      { "type": "collector", "uid": "connectivity" },
      { "type": "bundle", "afterMinutes": 240, "share": true }
    ]
  },
  "signature": "<base64, 64 bytes>"
}
```

## Signature

`signature` = Ed25519 over the RFC 8785 canonical form of the value of `recipe`. No prefix, no hash. `keyId` = first 16 lower-case hex characters of SHA-256 over the raw 32-byte public key; it is inside the signed object.

## Validation

The document is refused as a whole if any rule fails:

- Unknown or duplicate members, trailing data, invalid UTF-8, or `version` other than 1.
- `id` 1 to 190 characters from `[A-Za-z0-9._-]`; `title` 1 to 190 characters without control characters.
- `expiresAt` is required, RFC 3339 and in the future. It limits when a recipe can be applied, not steps already applied.
- 1 to 20 steps.

| Step | Fields | Rules |
|---|---|---|
| `log_level` | `logger`, `level`, `durationMinutes` | `info` or `debug`; 1 to 1,440; refused if less detailed than configured; unknown loggers give a warning |
| `endpoint` | `url` | As for hand-made bundles, up to `connectivity_max_endpoints`; includes the `connectivity` collector |
| `collector` | `uid` | Must be allowed in the target scope |
| `bundle` | `afterMinutes`, `share` (default false) | 0 to 1,440; at most one; required if `endpoint` or `collector` steps exist |

Equal to the configured level is accepted and has no effect. All durations start when the recipe is applied.

The bundle contains the always-included collectors and those listed. If only `endpoint` steps exist, `connectivity` checks endpoints and the org's data sources.

## Trust

| Target | Accepted publishers |
|---|---|
| Org | built-in, instance, that org's own |
| Instance | built-in, instance |

A valid signature grants no permission.
