# Contract: Reader Token

**Used by**: the host site (produces tokens), the embed (forwards them), the forum (verifies them).
**Spec**: FR-001, FR-002, FR-004, FR-005, FR-019; Key Entities "Reader token".

The spec refers to a "Reader Token section" for the claims. No such section exists in `spec.md`, so the claim names below are pinned here. They follow the Key Entities description: host, reader identifier, verified email, optional name and avatar, issue and expiry times.

## Format

- Compact JWS (JWT), header `{"alg":"HS256","typ":"JWT"}`. No other algorithm is accepted.
- Signed with the host's current sign-in key, or its previous key within `previous_sign_in_key_expires_at`.
- Never stored by the forum (Key Entities). Verified on every request.

## Claims

| Claim | Type | Required | Rules |
|---|---|---|---|
| `host` | string | yes | Host name as in `embeddable_hosts.host`, lowercase, no scheme or path. Must equal the embeddable host the request is for (FR-002). |
| `sub` | string | yes | Host reader identifier. 1 to 255 characters. Stable for the reader on that host. The link key (FR-003). |
| `email` | string | yes | Reader's email as verified by the host. Used only for linking a new link to an existing account, and for creating an account (FR-003). Not returned in any response (FR-040). |
| `name` | string | no | Display name, up to 255 characters. Used when an account is created and for the name shown in the account's profile only if the account has no name. |
| `avatar` | string | no | Absolute `https` URL, up to 2048 characters. Fetched when it differs from the stored `last_avatar_url` (FR-005). |
| `iat` | NumericDate | yes | Issued-at time. |
| `exp` | NumericDate | yes | Expiry time. |

Unknown claims are ignored. Tokens with a missing required claim are refused as `token_invalid`.

## Verification (in order)

The `EmbedReaderToken` service runs these checks and stops at the first failure.

1. Header parses, `alg` is `HS256`. Otherwise `token_invalid`.
2. Signature verifies with `sign_in_key`; if not, with `previous_sign_in_key` when `previous_sign_in_key_expires_at > now`. If neither verifies, `token_invalid` (keys absent or expired: `token_key_unknown`).
3. Required claims present and well-typed. Otherwise `token_invalid`.
4. `exp > now`. Otherwise `token_expired`.
5. `exp - iat <= embed_conversations_reader_token_max_age_hours * 3600`. Otherwise `token_lifetime_exceeded` (FR-002).
6. `iat <= now + 60` seconds (clock skew allowance). Otherwise `token_invalid`.
7. `host` equals the request's embeddable host. Otherwise `token_host_mismatch` (FR-002, edge case).

## Key rotation

- Generate: a new key becomes `sign_in_key`. A previous key, if any, is discarded. (Generation on a host with no key has no previous key.)
- Rotate: `sign_in_key` moves to `previous_sign_in_key`, and `previous_sign_in_key_expires_at = now + 3600 seconds`. The new key is returned once (FR-019).
- After the one-hour window, tokens signed with the previous key fail with `token_key_unknown` (spec US4-3).
- Rotation does not end existing reader sessions. They run until their own `exp` (spec Assumptions).

## Error response

Reader endpoints return `401` with:

```json
{ "error": "token_expired", "message": "Sign in again on the host site to continue." }
```

`error` is one of `token_invalid`, `token_expired`, `token_key_unknown`, `token_lifetime_exceeded`, `token_host_mismatch`. `message` is a translated string. The embed shows it and keeps any text the reader typed (US1-5).

## Example (illustrative, not a fixture)

Header and payload before signing:

```json
{ "alg": "HS256", "typ": "JWT" }
{
  "host": "news.example.org",
  "sub": "subscriber-18342",
  "email": "reader@example.org",
  "name": "Ana Reader",
  "avatar": "https://news.example.org/avatars/18342.png",
  "iat": 1798000000,
  "exp": 1798086400
}
```

Lifetime here is 86,400 seconds (24 hours, the default maximum).

## Logging

The token, its signature and `email` are never logged or written to `UserHistory` or `embed_host_events` (FR-040, FR-033). Log lines may contain the error code and the host id.
