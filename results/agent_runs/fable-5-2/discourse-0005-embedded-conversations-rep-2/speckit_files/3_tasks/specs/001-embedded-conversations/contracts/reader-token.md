# Contract: Reader Token

Issued by the host site's server, consumed by the forum. See research R2, R5.

## Format

A JSON Web Token in compact form, signed with **HS256** using the host's sign-in key (the 64-character value shown once on the host page, used as the UTF-8 secret). Maximum size 4 KB.

Header: `{"alg":"HS256","typ":"JWT"}`. Any other `alg`, including `none`, is rejected.

## Claims

| Claim | Required | Type | Meaning |
|-------|----------|------|---------|
| `host` | yes | integer | The host's id, shown on the host page. |
| `sub` | yes | string, 1-200 chars | The reader's stable identifier on the host site. |
| `email` | yes | string | The reader's email as verified by the host site. |
| `iat` | yes | integer (seconds) | Issue time. Not more than 60 seconds in the future. |
| `exp` | yes | integer (seconds) | Expiry. `exp - iat` must not exceed `embed_reader_token_max_age_hours`. |
| `name` | no | string, up to 255 chars | Display name. Used for new accounts only; always shown as text. |
| `avatar_url` | no | string | `http`/`https` address of an image. Used for accounts created from a token only. |

Unknown claims are ignored.

## Acceptance

All of the following, or the reader is treated as a visitor and nothing is created (FR-006 to FR-008):

1. `embed_conversations_enabled` is on.
2. The token is well formed and within the size limit.
3. `host` names an existing host that has a current key.
4. The signature verifies with the current key, or with the previous key before its expiry.
5. Required claims are present and correctly typed; `iat` and `exp` satisfy the rules above.
6. The request's `Origin` (or `Referer`) and the `embed_url` both resolve to the host named in `host`.

Failures are rate limited per IP address and per host. The response never says which rule failed.

## Outcome states

Returned by `POST /embed/comments` in the rendered page, as `data-reader-state` on the root element:

| State | Meaning | Reader sees |
|-------|---------|-------------|
| `signed_in` | Linked, confirmed, in good standing | Comments they may read; comment box if allowed |
| `link_pending` | An account with this email exists and the link is not confirmed (also used for staff and staged accounts) | Visitor view plus how to finish connecting |
| `not_allowed` | Account suspended, deactivated, awaiting approval, or email not permitted | Visitor view plus a neutral message |
| `visitor` | No token or token not accepted | Visitor view, **Sign in to comment** when commenting is on |

## Guarantees to hosts

- The token is never written to forum logs, the staff action log or any address.
- A token for one host has no effect on another host's articles or anywhere else on the forum.
- The forum never returns a member's email or IP address to the host page or the host team.
