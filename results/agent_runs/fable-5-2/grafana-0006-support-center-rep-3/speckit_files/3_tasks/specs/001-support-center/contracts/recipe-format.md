# Contract: Diagnostic recipe format

**Feature**: `001-support-center` | **Date**: 2026-12-26

The specification fixes what a recipe contains and how its publisher is identified; the encoding below is defined by this plan (research R16) and must be confirmed with Support Engineering before the built-in key is issued.

## Envelope

What an admin pastes or uploads. JSON, at most 128 KB.

```json
{
  "recipe": "eyJ2ZXJzaW9uIjoxLCJpZCI6Imxva2ktZGVidWctNDgyMTMiLC4uLn0=",
  "keyId": "3fa9c1d2e4b5a697",
  "signature": "pZ0…Base64 of 64 bytes…=="
}
```

| Field | Meaning |
|-------|---------|
| `recipe` | standard Base64 of the recipe document's exact bytes (UTF-8 JSON, at most 64 KB decoded) |
| `keyId` | first 16 hexadecimal characters (lower case) of the SHA-256 of the publisher's raw 32-byte public key |
| `signature` | standard Base64 of the Ed25519 signature over the bytes `grafana-support-recipe-v1\n` followed by the decoded `recipe` bytes |

No other fields are accepted.

## Recipe document

```json
{
  "version": 1,
  "id": "loki-debug-48213",
  "title": "Loki debug logs for ticket 48213",
  "expiresAt": "2027-01-05T00:00:00Z",
  "steps": [
    { "type": "log_level", "logger": "tsdb.loki", "level": "debug", "durationMinutes": 240 },
    { "type": "log_level", "logger": "datasources", "level": "debug", "durationMinutes": 240 },
    { "type": "endpoint", "url": "https://loki-gateway.internal.example/ready" },
    { "type": "collector", "collector": "plugins" },
    { "type": "bundle", "afterMinutes": 240, "collectors": ["connectivity"], "share": true }
  ]
}
```

Field rules are in [data-model.md](../data-model.md#diagnostic-recipe-not-stored-on-its-own). The document is decoded strictly: an unknown field, an unknown step type (for example `profile`), a value out of range or a duplicate `bundle` step makes the whole recipe invalid.

## Verification procedure

Performed in full by `verify` and again by `apply`. Any failure refuses the recipe and nothing is changed.

1. Parse the envelope; decode `recipe` and `signature`; check sizes.
2. Find the publisher by `keyId`: instance publishers (built-in, then `recipe_publisher_keys`); if none and the recipe is submitted in an org, that org's publishers. None → unknown publisher.
3. Verify the signature with that publisher's full public key. The identifier is only a lookup hint.
4. Decode the recipe document strictly and validate every step.
5. `expiresAt` must be later than now.
6. If the publisher's origin is `org` and any step is `log_level` → refused.
7. Validate against the place of submission: collectors are classified as allowed or skipped; endpoints are validated as additional endpoints.

## Public keys

- Algorithm: Ed25519. Public key: 32 bytes, written as standard Base64 (44 characters).
- In settings: `recipe_publisher_keys = Platform team:MCowBQ…=, Kestrel L2:9hY3…=` — entries separated by commas, each `<display name>:<Base64 key>`, split at the last colon.
- In the UI: display name and Base64 key in separate fields.
- Built-in: display name `Grafana Labs Support`. The key is compiled in once Support Engineering supplies it; until then there is no built-in publisher.

## Signing (for publishers)

```text
payload   = bytes of the recipe JSON, exactly as they will be Base64-encoded
signature = Ed25519-Sign(privateKey, "grafana-support-recipe-v1\n" || payload)
keyId     = hex(SHA-256(publicKey))[0:16]
```

A recipe is not bound to an instance or org: it can be applied wherever its publisher is trusted, until `expiresAt`.
