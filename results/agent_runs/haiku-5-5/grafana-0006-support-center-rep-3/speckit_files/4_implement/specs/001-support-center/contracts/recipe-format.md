# Contract: Signed Diagnostic Recipe

**Feature**: [../spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) | **Research**: [../research.md](../research.md) R-07, R-08

This is the wire format that support teams and publishers produce and that Grafana verifies. Publishers can use it outside this repository, so the grammar and the canonical form below are normative.

## 1. Document

```json
{
  "body": {
    "id": "support-2026-1234",
    "title": "Debug logging for the query path",
    "publisher": "3f9a1c0b7d2e4a10",
    "expiresAt": "2027-01-10T12:00:00Z",
    "steps": [
      { "type": "log_level", "logger": "tsdb.prometheus", "level": "debug", "minutes": 240 },
      { "type": "endpoint", "url": "https://proxy.example.internal/health" },
      { "type": "collector", "uid": "connectivity" },
      { "type": "bundle", "afterMinutes": 30, "share": true }
    ]
  },
  "signature": {
    "alg": "Ed25519",
    "keyId": "3f9a1c0b7d2e4a10",
    "value": "<base64 of the 64-byte Ed25519 signature>"
  }
}
```

### Body fields

| Field | Type | Rule |
|---|---|---|
| `id` | string | 1 to 120 characters, `[A-Za-z0-9._-]`. Unique per organization when applied (FR-034). |
| `title` | string | 1 to 200 characters, shown to the administrator. Plain text. |
| `publisher` | string | Must equal the signature `keyId` and the identifier computed from the key (FR-027). |
| `expiresAt` | string | RFC 3339 UTC. Past values are refused (FR-025). |
| `steps` | array | 1 to 20 steps. Order is preserved and shown in the UI. |

### Step types

| `type` | Fields | Limits and rules |
|---|---|---|
| `log_level` | `logger` (string), `level` (`debug`, `info`, `warn`, `error`), `minutes` (integer) | `logger` must be a known name from the `[log] filters` set or the known logger list. `minutes` is 1 to 1440 (FR-028, US5 scenario 6). Unknown logger or level refuses the recipe. |
| `endpoint` | `url` (string) | `http` or `https` only. Same timeout (15 s) and redirect limit (10) as extra endpoints (FR-029, FR-045). Fetched by the server, which is why only trusted publishers are accepted (spec edge case). |
| `collector` | `uid` (string) | Must be a collector UID registered for the scope where the recipe is applied (FR-030). |
| `bundle` | `afterMinutes` (integer, 0 to 1440), `share` (boolean) | Creates one bundle in the applying scope after `afterMinutes`, with the listed collectors plus always-included ones. `share: true` creates a link shown on the status card (FR-031). At most one `bundle` step per recipe. |

**Unknown fields**: refused. A verifier must not silently ignore a field it does not understand, because that would change what the administrator is told they are approving.

**Numbers**: integers only. Floats in the body are refused. This keeps the canonical form in section 3 exact.

## 2. Verification

Verification runs in this order. The first failure refuses the whole recipe, and nothing from it is applied (FR-025, SC-007).

1. Parse the document. Reject unknown top-level keys and any missing `body` or `signature`.
2. Read `signature.keyId`. Find the publisher with this identifier, in this order: organization publishers of the applying org, instance publishers, the built-in key. No match: **refused, unknown publisher**.
3. Check that `body.publisher` equals `signature.keyId`.
4. Check `body.expiresAt` is in the future: **refused, expired** otherwise (FR-025).
5. Compute the canonical bytes of `body` (section 3).
6. Verify the Ed25519 signature over those bytes with the publisher's stored public key (FR-044). Failure: **refused, signature does not verify**.
7. Validate each step against its limits (section 1). Failure: **refused**, naming the step index and the logger or URL.
8. Only then apply, in step order.

The reason strings are fixed (`unknown_publisher`, `expired`, `bad_signature`, `invalid_step`) so the UI and the logs can report them consistently.

## 3. Canonical form of the body

The signature covers the UTF-8 bytes produced by this procedure on `body`:

- Object keys sorted by Unicode code point, at every depth.
- No insignificant whitespace.
- Strings encoded as JSON strings with only the required escapes (`"`, `\`, control characters); no HTML escaping (`<`, `>`, `&` are literal).
- Integers in decimal with no leading zeros and no sign except `-`. Floats refused.
- Arrays keep their order.
- `true`, `false`, `null` as literals. `null` is refused in the body.

Example: the body above canonicalises to a single line with `"expiresAt"` before `"id"`, `"publisher"` before `"steps"`, and each step's keys sorted (`afterMinutes`, `share`, `type` for `bundle`).

The `signature` object is excluded from the signed bytes.

Publishers that sign outside Grafana must produce exactly these bytes. A test vector is provided in the backend test suite (`recipe` package), and it must be regenerated if the rule changes.

## 4. Publisher keys

- Public key: 32 raw bytes, base64 encoded (standard alphabet, padded). Stored as-is.
- Identifier: the first 16 lowercase hexadecimal characters of `SHA-256(raw public key bytes)` (FR-027).
- Instance configuration: `[support_bundles] recipe_publisher_keys` lists keys separated by whitespace (contracts/configuration.md). Keys that are not 32 bytes fail startup.
- Organization configuration: `POST /api/support-bundles/publishers` (contracts/support-bundles-api.md).
- Built-in key: supplied by Grafana Labs (research R-08, currently not available, so no built-in publisher verifies yet).

## 5. Labels shown to the administrator

- Verified recipe: `Verified · <publisher display name>`. The display name comes from the stored publisher, never from the document.
- Each step is shown in plain language, for example "Set `tsdb.prometheus` logging to debug for 240 minutes" and "Create a bundle with the connectivity collector 30 minutes after applying, and share it".
- A recipe that fails verification shows the reason and no steps are applied.

## 6. Example signing (for publishers)

A publisher signs the canonical bytes of `body` with its Ed25519 private key and places the 64-byte signature in `signature.value`. The verifier never trusts `signature.keyId` alone: it trusts the stored public key that matches the identifier.
