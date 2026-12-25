# Contract: Host Page Script (`public/javascripts/embed.js`)

What a host page sets on `window.DiscourseEmbed` and what passes between the page and the iframe. Existing options keep their meaning. See research R1, R16.

## New options

| Option | Type | Meaning |
|--------|------|---------|
| `readerToken` | string, or function returning a string or a promise of one | The reader token for the signed-in reader. When absent or empty the embed loads as today. |
| `onSignIn` | function | Called when the reader presses **Sign in to comment**. When absent, the top window goes to the host's configured sign-in address. |

New method added by the script: `DiscourseEmbed.setReaderToken(token)` — reloads the embed for the reader after the page has signed them in; passing nothing returns to the visitor view.

## Loading

- Without a token: the iframe `src` is `GET {discourseUrl}embed/comments?embed_url=...` as today.
- With a token: the script creates a named iframe and submits a hidden form (`method="post"`, `target` = the iframe's name) to `{discourseUrl}embed/comments` with fields `embed_url`, `reader_token` and, when set, `class_name`. The token is never placed in an address.
- `fullApp` mode and `topicId` mode ignore `readerToken`.

## Messages

All messages are plain objects with a `type`. No message contains reader data, tokens or session values.

| Direction | `type` | Payload | Notes |
|-----------|--------|---------|-------|
| iframe to page | `discourse-resize` | `height` | Existing |
| iframe to page | `discourse-scroll` | `top` | Existing |
| iframe to page | `discourse-embed-sign-in` | — | Page calls `onSignIn` or navigates to the sign-in address supplied in the iframe's page data |
| iframe to page | `discourse-embed-ready` | `state` (one of the reader states) | For host analytics; no identity |

Rules:

- The page accepts a message only when `e.origin` equals the origin of `discourseUrl` exactly and `e.source` is the iframe's window.
- The iframe posts with the target origin set to the host's origin as resolved by the forum, and ignores any message not from `window.parent` with that origin. When reader features are active the target origin is never `*`.
- The sign-in address is used only if it parses as `http` or `https`.

## Behaviour with the feature off

`readerToken` and `onSignIn` have no effect: a POST to `embed/comments` answers with a redirect to the GET form, which renders as today.
