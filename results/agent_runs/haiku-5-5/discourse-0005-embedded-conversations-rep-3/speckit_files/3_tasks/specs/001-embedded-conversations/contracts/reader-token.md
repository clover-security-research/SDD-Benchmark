# Contract: Reader Token

Issued by the **host site** for a signed-in reader; verified by the forum.
Covers spec FR-001 to FR-003 and the Reader Token entity.

## Format

Compact, three base64url segments separated by `.`:

```text
base64url(header).base64url(payload).base64url(signature)
```

- **header** (JSON): `{"alg":"HS256","typ":"DCE","kid":"<key_id>"}`
  - `alg` must be exactly `HS256`. Any other value is rejected (no `none`, no
    algorithm negotiation).
  - `kid` names the host key the token was signed with.
- **payload** (JSON): see below.
- **signature**: `HMAC-SHA256(secret_for_kid, base64url(header) + "." + base64url(payload))`.

## Payload

| Field | Type | Required | Rule |
|---|---|---|---|
| `host` | string | yes | Must equal the `embeddable_hosts.host` of the record found via `kid` (FR-002: "names a different host" is rejected). Lowercase, no scheme or path. |
| `sub` | string, 1–255 chars | yes | The host's id for the reader. Becomes `external_reader_id`. |
| `email` | string | yes | Valid email. Treated as verified (spec Assumptions). Used only at link time. |
| `name` | string, ≤ 255 chars | no | Used for new account creation. |
| `avatar_url` | string, http(s), ≤ 2048 chars | no | Applied at creation and when changed (FR-005). Fetched through `FinalDestination`. |
| `iat` | integer (unix seconds) | yes | Must not be more than 5 minutes in the future (clock skew). |
| `exp` | integer (unix seconds) | yes | Must be in the future and `exp - iat <= embedded_conversations_token_max_age_hours * 3600` (FR-003). |

Unknown payload fields are ignored, not rejected.

## Verification (server, in order)

1. Feature enabled (`embedded_conversations_enabled`), else treat as visitor.
2. Token has three segments, the header parses, `alg == "HS256"`.
3. `kid` maps to an `embeddable_host_keys` row that is current or has
   `expires_at > now` (FR-021). Otherwise reject.
4. Recompute HMAC with the decrypted secret; compare with
   `ActiveSupport::SecurityUtils.secure_compare` (FR-002: unsigned or wrong
   signature rejected).
5. Parse payload; check `host` matches the key's host (FR-002).
6. Check `iat`/`exp` and the max-age cap (FR-002, FR-003).
7. On any failure: the request is treated as a **visitor**. No account is
   created or linked. The failure is not revealed beyond "not signed in" to the
   reader (the admin-only reason may be logged).

## Errors surfaced to the embed

The embed never shows verification detail. It shows the visitor view with a
"Sign in to comment" action (FR-006), plus the explanation for a suspended
forum account (spec Edge Cases) when the token is valid but the linked account
is suspended or inactive.

## Transport

- Sent by the embed iframe as the request header `X-Embed-Reader-Token` on
  embed API calls (see `embed-endpoints.md`).
- Delivered to the iframe by the host page via `postMessage` after the iframe
  announces it is ready. The iframe accepts the message only from the host origin
  registered for the embeddable host (`EmbeddableHost` host). Never placed in a
  URL, cookie or log line.
- Lifetime: the iframe holds it in memory only; reload needs a new token from the
  host (spec Edge Cases: an expired token falls back to visitor view).

## Keys and rotation

- `kid` is a random public identifier (32 chars), unique across hosts.
- Keys are generated and rotated only through `host-endpoints.md`. The secret is
  shown once (FR-020).
- Rotation: the previous key keeps verifying for 1 hour after rotation (FR-021).
  Sessions already in progress are not ended (spec Assumptions); they run to `exp`.

## Example (illustrative, not a real key)

```text
header:  {"alg":"HS256","typ":"DCE","kid":"k_3f9a0c1e7b2d4a6f8e0c1b2a3d4e5f60"}
payload: {"host":"culture.example.com","sub":"reader-88213",
          "email":"ana@example.com","name":"Ana K.",
          "avatar_url":"https://culture.example.com/a/88213.png",
          "iat":1798000000,"exp":1798086400}
```

Tests must cover: unsigned, wrong `kid`, expired key, rotated-out key after 1
hour, host mismatch, `alg` other than HS256, `exp` beyond the cap, `iat` in the
future, and a valid token.
