# Contract: Diagnostic recipe format

A recipe is a small JSON document produced by a publisher's signing tool and pasted or uploaded on
Support → Recipes.

## Envelope

```json
{
  "keyId": "9f2c4e1ab07d33e5",
  "payload": "<base64url, no padding, of the payload JSON bytes>",
  "signature": "<base64url, no padding, of the 64-byte Ed25519 signature>"
}
```

- `signature` is computed over the decoded `payload` bytes, exactly as transmitted.
- `keyId` is the first 16 hexadecimal characters of the SHA-256 of the raw 32-byte public key. It
  only narrows the search for the publisher. Trust comes from verifying the signature with the
  publisher's full key.
- Unknown envelope fields are refused. Envelope size ≤ 96 KiB; decoded payload ≤ 64 KiB.

## Payload

```json
{
  "version": 1,
  "id": "gl-418223-a",
  "title": "Loki ingestion debug",
  "expiresAt": "2027-01-08T00:00:00Z",
  "steps": [
    { "type": "logging", "logger": "tsdb.loki", "level": "debug", "durationMinutes": 240 },
    { "type": "endpoint", "url": "https://loki.internal.example.com/ready" },
    { "type": "collector", "uid": "plugins" },
    { "type": "bundle", "delayMinutes": 240, "collectors": ["connectivity"], "share": true }
  ]
}
```

| Field | Rule |
|-------|------|
| `version` | Must be `1` |
| `id` | 1–64 characters of `[A-Za-z0-9._-]` |
| `title` | 1–200 characters, shown as plain text |
| `expiresAt` | RFC 3339; the recipe is refused once this has passed |
| `steps` | 1–20 items |

### Steps

| `type` | Fields | Limits |
|--------|--------|--------|
| `logging` | `logger`, `level`, `durationMinutes` | `logger`: 1–128 of `[A-Za-z0-9._-]`. `level`: `debug`, `info`, `warn`, `error`. `durationMinutes`: 1–1,440 |
| `endpoint` | `url` | `http` or `https`, the rules of FR-018 to FR-021; counts against the extra-endpoint maximum |
| `collector` | `uid` | Must be a registered collector allowed for the scope the recipe is applied in |
| `bundle` | `delayMinutes`, `collectors`, `share` | `delayMinutes`: 0–1,440. `collectors`: same rule as `collector`. `share`: optional boolean |

Structural rules:

- Unknown `type`, unknown field, wrong JSON type or a value outside the limits refuses the whole
  recipe.
- At most one `bundle` step. `endpoint` and `collector` steps require a `bundle` step; they add to
  that bundle's request.
- An unknown logger name is accepted and has no effect. A level less verbose than the logger's
  configured level has no effect.

## Verification order

Run identically by `verify` and `apply`, on the envelope as submitted:

1. Decode the envelope strictly; check sizes.
2. Collect candidate publishers for `keyId` in the applying context: built-in and instance first,
   then (for an org) that org's entries. None → `recipe.unknownPublisher`.
3. Verify the signature with each candidate's full key, in that order; first success wins. None →
   `recipe.signature`.
4. Decode the payload strictly; check every field and limit.
5. Check `expiresAt` against the server clock.
6. Check what the publisher and the applier may do:
   - `logging` needs a built-in or instance publisher, and an applier who is a server admin, or an
     org admin where instance diagnostics for org admins is on.
   - Collectors must be allowed for the scope.
   - Endpoints must pass request validation.
7. (`apply` only) Refuse if the same `id` is active in this org or at instance level.

A failure at any step changes nothing.

## What a step may affect

| Publisher type | Applied in an org | Applied at instance level |
|----------------|-------------------|---------------------------|
| Built-in, instance | Endpoint, collector (org-scoped), bundle for that org; logging if the applier may | All step types; all collectors |
| Added by the org | Endpoint, collector (org-scoped), bundle for that org. Never logging | Not trusted |
