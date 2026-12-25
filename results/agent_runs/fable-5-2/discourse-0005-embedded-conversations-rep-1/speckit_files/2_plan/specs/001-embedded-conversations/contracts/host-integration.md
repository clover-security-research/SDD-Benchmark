# Contract: Host site integration (reader token and embed script)

What a publisher's site must do to sign readers in to the embed. This is the public contract
for the token-signing snippets and the WordPress plugin delivered separately.

## Reader token

A compact JWT signed with the host's sign-in key.

**Header**

| Field | Value |
|---|---|
| `alg` | `ES256` — the only accepted algorithm. Anything else, including `none`, is rejected. |
| `typ` | `JWT` |

**Claims**

| Claim | Required | Type | Meaning |
|---|---|---|---|
| `host` | yes | string | The embeddable host exactly as configured on the forum (for example `news.example.com`, with `:port` if configured with one). |
| `sub` | yes | string, 1–255 chars | The reader's stable id on the host site. |
| `email` | yes | string | The reader's email address. |
| `iat` | yes | integer (seconds) | Issue time. Must not be in the future (60 s tolerance). |
| `exp` | yes | integer (seconds) | Expiry. `exp − iat` must not exceed the forum's `embed_reader_token_max_age_hours` (default 24, at most 168). |
| `name` | no | string | Display name, used when an account is created. |
| `avatar_url` | no | string, `http(s)` | Avatar for accounts the host creates. Fetched with the forum's normal remote-fetch protections; failures are ignored. |

Unknown claims are ignored.

**Acceptance**: the token is accepted only when it verifies against the current key (or the
previous key within one hour of rotation) of the host that owns the article being shown, and
`host` names that same host. A token that fails any check is treated exactly as if no token had
been supplied; the forum does not say why.

**Sign-in key**: generated on the host page as a P-256 private key in PEM form, displayed once.
The forum keeps only the public half. Treat the private key as a server-side secret: sign
tokens on the server, never in the browser.

## Embed script

Existing `DiscourseEmbed` options are unchanged. New, optional members:

| Member | Type | Meaning |
|---|---|---|
| `readerToken` | string | Reader token for the signed-in reader. Omit for visitors. |
| `onSignIn` | function | Called when a visitor presses **Sign in to comment**. If absent, the button is a link to the host's configured sign-in URL. |
| `setReaderToken(token)` | function (provided by `embed.js`) | Supplies a new token after the page has loaded (for example after an in-page sign-in or a token refresh). Passing `null` signs the reader out of the embed. |

The token is never added to the iframe address.

## Messages between the host page and the iframe

All new messages are sent with an exact target origin and are ignored unless both the sender's
origin and its window match the expected counterpart. Existing `discourse-resize` and
`discourse-scroll` messages are unchanged.

| Direction | `type` | Payload | Purpose |
|---|---|---|---|
| iframe → page | `discourse-embed-ready` | — | The embed can accept a reader token. |
| page → iframe | `discourse-reader-token` | `token` (string or null) | Supplies or clears the reader token. |
| iframe → page | `discourse-sign-in` | — | Visitor pressed **Sign in to comment** and the page registered `onSignIn`. |
| iframe → page | `discourse-reader-state` | `state`: `signed_in`, `visitor`, `pending_confirmation` | Lets the page reflect the outcome. Carries no account data. |

No message carries a URL to navigate to or code to run.

## Feed

A host's article feed may be RSS 2.0, Atom 1.0 or an XML sitemap (`urlset` with `lastmod`), at
most 5 MB. Only entries whose link belongs to the host are imported, at most 100 new entries
per check. Pagination links and sitemap index files are not followed.
