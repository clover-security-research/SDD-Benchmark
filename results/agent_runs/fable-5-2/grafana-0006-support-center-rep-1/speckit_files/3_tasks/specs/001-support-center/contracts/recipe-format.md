# Contract: Diagnostic recipe format

**Feature**: [../spec.md](../spec.md) | **Research**: [../research.md](../research.md) (R12 to R15)

This is the document a publisher produces and an admin pastes or uploads. It is an external interface: Grafana Labs Support and operators' own teams build tooling against it.

## Envelope

```json
{
  "format": "grafana-support-recipe/v1",
  "keyId": "9f2c…64 hex characters…",
  "payload": "eyJpZCI6…",
  "signature": "mB0y…"
}
```

| Field | Meaning |
|-------|---------|
| `format` | Exactly `grafana-support-recipe/v1` |
| `keyId` | Lowercase hex SHA-256 of the publisher's 32-byte Ed25519 public key. A lookup hint; trust comes from the key it resolves to |
| `payload` | Base64url, no padding, of the payload bytes |
| `signature` | Standard base64 of the 64-byte Ed25519 signature |

**Signed message**: the ASCII bytes `grafana-support-recipe/v1` followed by one line feed (`0x0A`), followed by the decoded payload bytes exactly as they are. Nothing is re-serialised before verification.

The whole envelope is at most 64 KB. Unknown envelope fields are refused.

## Payload

```json
{
  "id": "0b8e7c1e-2f0a-4c57-9a43-0f3f1d0e6a11",
  "issuedAt": "2026-12-24T09:00:00Z",
  "expiresAt": "2026-12-31T09:00:00Z",
  "title": "Prometheus query timeouts",
  "description": "Raises data source logging for four hours, then collects a bundle.",
  "steps": [
    { "type": "log_level", "logger": "tsdb.prometheus", "level": "debug", "durationMinutes": 240 },
    { "type": "log_level", "logger": "plugin.client", "level": "debug", "durationMinutes": 240 },
    { "type": "endpoint", "url": "https://idp.example/.well-known/openid-configuration" },
    { "type": "collector", "collector": "connectivity" },
    { "type": "bundle", "delayMinutes": 240, "share": true }
  ]
}
```

| Field | Rule |
|-------|------|
| `id` | Required, 1 to 64 characters of `[A-Za-z0-9._-]` |
| `issuedAt` | Required, RFC 3339; not more than 5 minutes in the future |
| `expiresAt` | Required, RFC 3339; must be later than now when verified and when applied |
| `title` | Required, at most 120 characters; shown as plain text |
| `description` | Optional, at most 1,000 characters; shown as plain text |
| `steps` | 1 to 20 entries; at most one of type `bundle` |

Unknown payload or step fields are refused. Text fields containing control characters other than line feed are refused.

## Steps

| Type | Fields | Rules |
|------|--------|-------|
| `log_level` | `logger`, `level`, `durationMinutes` | `logger` matches `^[A-Za-z0-9._-]{1,128}$`; `level` is `debug`, `info`, `warn` or `error`; duration 1 to 1,440. Accepted only from a built-in or instance-configured publisher. On an org page also requires `org_log_level_steps_enabled` |
| `endpoint` | `url` | http or https, at most 2,048 characters. Added to the recipe's bundle. Counts toward `max_additional_endpoints`. Subject to the destination policy when the bundle is built. Requires a `bundle` step in the same recipe |
| `collector` | `collector` | A registered collector allowed on the surface where the recipe is submitted. Requires a `bundle` step |
| `bundle` | `delayMinutes`, `share` | Delay 0 to 1,440. `share` optional, default false. Creates a bundle on the surface where the recipe was applied, with always-included collectors, the recipe's `collector` steps and its `endpoint` steps |

A step type not in this table makes the whole recipe refused.

## Verification order

The server runs these in order and stops at the first failure. The same function runs for `verify` and for `apply`, on the document in that request.

1. Envelope size, strict decode, `format`.
2. Recipes enabled on this instance.
3. Publisher resolved for the surface from `keyId`: built in → instance configuration → (org surface only) publishers added by that org.
4. Signature valid under the resolved publisher's public key.
5. Payload strict decode, field rules, `issuedAt`, `expiresAt`.
6. Step count, step types, value ranges.
7. Trust rules for `log_level`.
8. Surface rules for `collector` and `endpoint` steps.

Refusal reasons are listed in [http-api.md](./http-api.md). Until step 4 has passed, no content of the payload is shown to the user or written to a log.

## What the admin is shown

For an accepted recipe the page lists, from the server's structured preview:

- the publisher's display name with **Verified · \<name\>** and its origin: "Built in", "Configured by this instance" or "Trusted by this organization";
- one sentence per step, composed by the frontend from the step's fields;
- a warning on every `log_level` step that it changes logging for the whole server, and whether the logger exists on this server;
- a warning on a `bundle` step with `share: true` that a public link can be created from the result;
- the recipe's expiry.

`title` and `description` are shown as plain text and marked as written by the publisher.

## Publisher keys

- Algorithm: Ed25519 only.
- Public key text form: standard base64 of the 32 raw bytes. This is what an operator puts in configuration and an org admin pastes on the Trusted publishers tab.
- Instance configuration:

  ```ini
  [support_bundles.publisher.kestrel-l2]
  display_name = Kestrel L2 Support
  public_key = 3Yk0…=
  ```

- Reference signing, for publisher tooling (pseudo-code):

  ```text
  payload   = bytes of the payload JSON
  message   = "grafana-support-recipe/v1\n" + payload
  signature = Ed25519.Sign(privateKey, message)
  keyId     = hex(SHA-256(publicKey))
  ```

## Compatibility

A future format is a new `format` string. A server refuses formats it does not know; `v1` recipes keep verifying as long as `v1` is supported. New step types require a new format version, because a `v1` server must refuse a recipe it cannot fully describe.
