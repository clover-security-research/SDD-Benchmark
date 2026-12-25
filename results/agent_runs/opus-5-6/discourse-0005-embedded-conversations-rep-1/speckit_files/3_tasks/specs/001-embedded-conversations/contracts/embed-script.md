# Contract: host page, token and embed script

Audience: host developers. Names marked † are provisional until checked against the PRD ([R16](../research.md#r16-names-the-prd-fixes)).

## Reader token

A JWT with header `{"alg":"HS256"}`, signed with the host's sign-in key exactly as shown, as a string. Maximum 4 KB.

| Claim † | Required | Rule |
|---|---|---|
| `host` | yes | The host entry's hostname, with port if it has one |
| `sub` | yes | The host's stable id for the reader, up to 255 characters. Must not be an email address. |
| `email` | yes | An address the host has verified |
| `iat`, `exp` | yes | `iat` at most 60 seconds ahead. `exp - iat` no longer than the forum's limit. 60 seconds of leeway on expiry. |
| `name` | no | Used only when an account is created |
| `avatar_url` | no | `http` or `https` |

Any other algorithm, including `none`, is refused. Unknown claims are ignored. The forum never reads groups or roles from a token.

## Page options

```html
<script>
  DiscourseEmbed = {
    discourseUrl: "https://forum.example.com/",
    discourseEmbedUrl: "https://news.example.com/article",
    readerToken: "<token from your server>",        // † omit for visitors
    onSignIn: function () { openSignInDialog(); }   // † optional
  };
</script>
```

- After a sign-in without a page load, call `DiscourseEmbed.setReaderToken(token)`. †
- If `onSignIn` is present it is used. Otherwise **Sign in to comment** opens the host's sign-in address in the top window.
- **A page that contains a token must not be stored in a shared cache or CDN.** Send `Cache-Control: private, no-store`, or fetch the token separately and call `setReaderToken`.
- The page must send its origin. `no-referrer` policies prevent sign-in.

Existing options and pages without `readerToken` work as before.

## Messages

| Direction | `type` | Data |
|---|---|---|
| frame → page | `discourse-embed-ready` | none |
| page → frame | `discourse-embed-reader` | `token`, `canSignIn` (whether `onSignIn` exists) |
| frame → page | `discourse-embed-sign-in` | none |
| frame → page | `discourse-embed-warning` | `code`, written to the page's console for developers |
| frame → page | `discourse-resize`, `discourse-scroll` | unchanged |

Rules:

1. The page replies only when `event.source` is its own iframe **and** `event.origin` equals the forum's origin exactly. The existing substring comparison must not be used for these messages.
2. The page posts the token with the forum's origin as target, never `*`.
3. The frame accepts a token only when `event.source` is `parent`, and sends `event.origin` to the server, which requires it to match the article's host. This also holds with `embed_any_origin`.
4. The frame never writes the token to storage, an address or an error message.
5. Comment text is kept in `sessionStorage` when available, so it survives signing in again.

## Warning codes

`token_malformed`, `token_expired`, `token_lifetime_too_long`, `token_not_yet_valid`, `token_signature_invalid`, `token_host_mismatch`, `token_claim_missing`, `reader_id_is_email`, `origin_mismatch`, `account_limit_reached`.

For the reader, each of these gives the ordinary visitor view.
