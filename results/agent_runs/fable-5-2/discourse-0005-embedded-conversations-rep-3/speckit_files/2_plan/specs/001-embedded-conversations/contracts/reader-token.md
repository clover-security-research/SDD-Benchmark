# Contract: Reader Token

**Audience**: host sites that sign their readers in to the embed.

**Status**: Draft. The spec takes the token format from PRD §9.1, which was not available during planning (research F18, C1). Claim names below are this plan's reading of the spec and must be reconciled with the PRD before publication.

## Format

A JSON Web Token in compact form, signed with **HS256** using the host's sign-in key. No other signing method is accepted.

Header:

```json
{ "alg": "HS256", "typ": "JWT" }
```

Payload:

| Claim | Required | Type | Meaning |
|---|---|---|---|
| `host` | yes | string | The host's address exactly as registered on the forum (for example `news.example.com`). |
| `sub` | yes | string, 1–255 characters | The reader's id on the host site. Must be stable for that reader. |
| `email` | yes | string | The reader's email address on the host site. |
| `iat` | yes | integer, seconds since epoch | Issue time. |
| `exp` | yes | integer, seconds since epoch | Expiry. |
| `name` | no | string | Display name. |
| `avatar_url` | no | string, http or https URL | The reader's avatar. |

Example payload:

```json
{
  "host": "news.example.com",
  "sub": "reader-48213",
  "email": "ana@example.org",
  "name": "Ana K",
  "avatar_url": "https://news.example.com/avatars/48213.png",
  "iat": 1798020000,
  "exp": 1798023600
}
```

## Acceptance rules

A token is accepted only when all of these hold. Otherwise the reader is treated as a visitor and nothing is created, linked or changed.

1. The embed is showing an article of a registered host, and that host has commenting set up with at least one usable key.
2. The signature verifies with HS256 against that host's current key, or against its previous key within one hour of a rotation.
3. `host`, `sub`, `email`, `iat` and `exp` are all present and of the right type.
4. `host` equals the address of the host whose article is being shown.
5. `iat` is not in the future (60 seconds of clock difference is tolerated).
6. `exp` is in the future.
7. `exp - iat` is no longer than the site's maximum reader token lifetime (24 hours by default, at most 168).
8. The token is at most 4,096 bytes.

The forum never selects a key, a host or an account from an unverified token.

## What an accepted token does

- It signs the reader in to **this host's embeds only**, until `exp`.
- First visit, email not known to the forum: an account is created from `name` and `email` and linked to (`host`, `sub`).
- First visit, email belongs to an existing account: nothing is granted until the owner of that account confirms the link once on the forum.
- Later visits: the reader is recognised by (`host`, `sub`). A different `email` is ignored and never changes the account.
- `name` and `avatar_url` are applied only to accounts created by reader sign-in.

## What a token never does

- It does not sign the browser in to the forum.
- It grants nothing on another host's articles, ordinary topics or messages.
- It cannot act as an existing account whose owner has not confirmed the link.

## Refusals

The embed does not say why a token was refused; the reader simply sees the visitor view. Repeated invalid tokens from one address or for one host are rate limited.

## Guidance for host sites

- Sign tokens on the server. The key must never reach the browser.
- Keep lifetimes short and issue a fresh token on each page load.
- After rotating the key, tokens signed with the old key are accepted for one more hour. After revoking, none are.
