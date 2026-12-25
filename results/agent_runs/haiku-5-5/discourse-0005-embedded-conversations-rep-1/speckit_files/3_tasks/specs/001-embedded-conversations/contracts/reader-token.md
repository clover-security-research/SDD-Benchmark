# Contract: Reader Token

Host-facing contract. WordPress snippets and other host integrations must follow it (spec Assumptions, WordPress plugin). Implements FR-001 to FR-005 and the Reader Token entity.

## Format

- JSON Web Token (RFC 7519), compact serialization.
- Header: `{"alg":"HS256","typ":"JWT"}`. Any other `alg` is refused, including `none`.
- Signature: HMAC-SHA256 over the header and payload, using the host's current sign-in key, or its previous key during the rotation window.

## Claims

| Claim | Required | Type | Rule |
|---|---|---|---|
| `host` | yes | string | Must equal the embedded host, e.g. `culture.meridianpress.example`. Compared case-insensitively, without scheme or path. |
| `sub` | yes | string, 1 to 255 chars | The reader's identifier on the host site. Stable for that reader. |
| `email` | yes | string | Verified by the host. Used only to link an existing account on first use. |
| `name` | no | string | Used for a newly created account and never used for matching. |
| `avatar_url` | no | string | `https` URL. Applied on account creation and when it changes (FR-005). |
| `iat` | yes | integer (Unix seconds) | Must not be later than the forum's current time. |
| `exp` | yes | integer (Unix seconds) | Must be later than now. `exp - iat` must not exceed `embed_reader_token_max_age_hours` (default 24, maximum 168). |

Unknown claims are ignored.

## Acceptance

The forum accepts a token only when every rule holds. Otherwise it returns `401` from `POST /embed/reader-session` with `{"error":"invalid_reader_token"}`, and no detail about which rule failed is returned to the client.

Rule order on the server:
1. Parse the header; refuse any `alg` other than HS256.
2. Verify the signature with the current key, then with the previous key if its expiry is in the future.
3. Check `host`, then `iat`, `exp` and the maximum lifetime.
4. Check `sub` and `email` are present.

## Key rotation

- A key is generated once on the host page. It is shown in full once and cannot be read again.
- Rotation issues a new key immediately. The previous key stays valid for 1 hour (FR-021).
- Sessions already in progress continue until their token expires (Assumptions).

## Clock

Hosts must keep their clocks within normal NTP tolerance. The forum allows no leeway on `iat`, so a host clock running ahead causes refusals.

## Example (illustrative, not a real key)

Payload:

```json
{
  "host": "culture.meridianpress.example",
  "sub": "reader-88213",
  "email": "reader@example.com",
  "name": "Ada Reader",
  "avatar_url": "https://meridianpress.example/avatars/88213.png",
  "iat": 1798000000,
  "exp": 1798003600
}
```
