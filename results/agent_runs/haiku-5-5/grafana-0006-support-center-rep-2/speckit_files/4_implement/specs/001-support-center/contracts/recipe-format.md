# Contract: Signed recipe envelope

**Feature**: `001-support-center` | **Research**: [../research.md](../research.md) (R8, R9) | **Data model**: [../data-model.md](../data-model.md) (sections 3–5)

Recipes are JSON. They are pasted into or uploaded on the Recipes page. Support engineers produce them with a tool outside this repository, so the format below is the interface that matters.

## Envelope

```json
{
  "keyId": "3f9a0c1d2b4e5f60",
  "signature": "<base64 Ed25519 signature, 64 bytes>",
  "payload": {
    "id": "support-debug-brightwater-01",
    "title": "Debug logging for the datasource proxy",
    "expiresAt": "2027-01-31T00:00:00Z",
    "steps": [
      { "type": "log_level", "logger": "data-proxy-logger", "level": "debug", "durationMinutes": 240 },
      { "type": "extra_endpoint", "url": "https://idp.example.com/.well-known/openid-configuration" },
      { "type": "collector", "uid": "settings" },
      { "type": "bundle", "delayMinutes": 30, "share": true }
    ]
  }
}
```

## Signed bytes (canonical form, R8)

The signature covers the **canonical encoding of `payload`**:

- object keys sorted lexicographically at every level;
- no insignificant whitespace;
- HTML escaping disabled (`<`, `>`, `&` are written literally);
- numbers are integers only; floats, `NaN`, and `Infinity` are refused at parse time;
- allowed value types are object, array, string, integer, boolean, and null, nothing else.

`signature = Ed25519-Sign(privateKey, canonical(payload))`.

## Verification order (FR-034)

1. Parse the envelope; refuse unknown top-level fields and unknown step types.
2. Find a trusted publisher whose `keyId` matches `envelope.keyId` in the allowed scopes (research R9 and data-model section 3).
3. Check `keyId == hex(SHA-256(publicKey))[:16]` for that publisher. A mismatch is refused.
4. Verify the Ed25519 signature over `canonical(payload)`. A failure is refused with "signature does not verify"; nothing is applied.
5. Check `payload.expiresAt` against the server's current time. A past date is refused as expired (US6 scenario 4).
6. Validate each step against its limits (data-model section 5). Any violation refuses the whole recipe (US6 scenario 7).

Refusal messages are specific. Each refusal path has its own message so the admin can act on it:

| Failure | Message intent |
|---|---|
| Unknown `keyId` in scope | Publisher is not trusted in this scope |
| Signature mismatch | Recipe was altered or signed with a different key |
| Expired | Recipe expired on <date> |
| Step out of range | Step N: duration must be between 1 and 1440 minutes |
| Non-http(s) endpoint | Step N: endpoint must be an http or https URL |

## Badge

On success the page shows `Verified · <publisher display name>` (US6 scenario 1). For the built-in publisher the display name is the built-in name. Each step is shown in plain language, for example "Set logger data-proxy-logger to debug for 240 minutes".

## Publisher keys (FR-035, FR-037)

A publisher is an Ed25519 public key (32 bytes). `keyId` is the first 16 hex characters of `SHA-256(publicKey)`. Malformed keys (wrong length, not decodable) are refused when added (US7 scenario 4).
