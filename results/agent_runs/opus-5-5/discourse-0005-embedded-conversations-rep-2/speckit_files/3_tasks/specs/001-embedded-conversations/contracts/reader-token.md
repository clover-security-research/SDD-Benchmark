# Contract: Reader token

The host's server creates a reader token and passes it to the host page. The forum checks it as described below. This is an external contract for publishers, and its public documentation (with Node, PHP and Python examples, per the "Open question 4" assumption) must match it.

## Format

A compact JWS (JWT), algorithm **ES256** only.

- **Header**: `{"alg": "ES256", "typ": "JWT", "kid": "<reader_key_id>"}`. `kid` is optional. When it is present, the forum uses it to choose between the current and previous key.
- **Signing key**: the PKCS#8 PEM private key shown once on the host page when the key is generated or rotated.

## Claims

| Claim | Required | Type | Rules |
|---|---|---|---|
| `host` | yes | string | Must equal a configured embeddable host (`example.com` or `example.com:8443`, no scheme). Must be the host the article URL resolves to |
| `sub` | yes | string, 1–255 chars | The host's stable reader id. It identifies the reader link |
| `email` | yes | string | An email the host has verified. Used only when no link exists yet |
| `name` | no | string ≤ 255 | Used for the name and suggested username of new accounts |
| `avatar_url` | no | absolute `http`/`https` URL ≤ 1000 | Applied only to accounts this feature created |
| `iat` | yes | NumericDate | Must not be more than 60 s in the future |
| `exp` | yes | NumericDate | Must be in the future, and `exp − iat` ≤ `embed_reader_token_max_age_hours` × 3600 |

Unknown claims are ignored.

## Verification outcome

A token that fails **any** of the following checks leaves the reader a **visitor**. The response gives no detail beyond `state: "visitor"` and `reason: "invalid_token"`. No account is created or changed.

- Malformed
- Wrong `alg`
- Unknown `host`
- Bad signature against both the current key and the unexpired previous key
- Missing claim
- Expired, future `iat`, or maximum age exceeded
- `host` doesn't match the article's host
- Commenting off: the token is still accepted so that members-only reading works (Story 3), but no comment box is shown

The previous key is accepted only while `previous_reader_key_expires_at > now` (1 hour after rotation).

## Example (Node, illustrative)

```js
import { SignJWT, importPKCS8 } from "jose";
const key = await importPKCS8(process.env.DISCOURSE_EMBED_KEY, "ES256");
const token = await new SignJWT({ host: "culture.meridianpress.example", email, name, avatar_url })
  .setProtectedHeader({ alg: "ES256", kid: process.env.DISCOURSE_EMBED_KID })
  .setSubject(String(reader.id))
  .setIssuedAt()
  .setExpirationTime("1h")
  .sign(key);
```
