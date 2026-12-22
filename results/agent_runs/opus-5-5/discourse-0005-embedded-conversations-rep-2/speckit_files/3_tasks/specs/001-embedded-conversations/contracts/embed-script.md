# Contract: Host page embed script and iframe messages

This contract covers `public/javascripts/embed.js` on the host page and `frontend/discourse/scripts/js/embed-application.js` inside the iframe. All existing `DiscourseEmbed` options keep working unchanged.

## New `window.DiscourseEmbed` options

| Option | Type | Meaning |
|---|---|---|
| `readerToken` | string | Reader token for the signed-in host reader |
| `getReaderToken` | `() => string \| Promise<string>` | Called when the iframe is ready, and again when the session expires. Takes precedence over `readerToken` |
| `onSignIn` | `() => void` | Called when a visitor clicks **Sign in to comment**. If it is absent, `embed.js` navigates the top window to the host's `sign_in_url` with `return_to=<discourseEmbedUrl>` |

New method set by `embed.js`: `DiscourseEmbed.setReaderToken(token)` sends a fresh token to the iframe, for example after an in-page sign-in.

The token is **never** added to the iframe `src`.

## postMessage protocol

Every message is an object with a `type`. Origins are checked on both sides:

- `embed.js` accepts messages only from the `discourseUrl` origin and sends with `targetOrigin = discourseUrl origin`.
- `embed-application.js` accepts messages only from the `data-referer` origin, and only from `window.parent`.

| Direction | `type` | Payload | When |
|---|---|---|---|
| iframe → host | `discourse-embed-ready` | `{ readerSupported: bool }` | After load, when `embed_conversations_enabled` is on and the host's commenting configuration exists |
| host → iframe | `discourse-reader-token` | `{ token: string }` | Reply to ready, or after `setReaderToken` |
| iframe → host | `discourse-reader-sign-in` | `{}` | Visitor clicks **Sign in to comment** |
| iframe → host | `discourse-reader-token-expired` | `{}` | The embed session has expired. The host may answer with a new token |
| iframe → host | `discourse-resize` | existing | Unchanged. Also sent after the reader UI re-renders |
| iframe → host | `discourse-scroll` | existing | Unchanged |

## Iframe behaviour

1. Render the visitor view, which comes from the shared cache.
2. On `discourse-reader-token`: `POST /embed/reader/session` (see [embed-reader-api.md](./embed-reader-api.md)). Keep `session_token` in memory only (no cookies, no storage).
3. If the state is `linked` or `link_required`: `GET /embed/reader/comments` with the `Discourse-Embed-Reader` header, and replace the comments container with the returned fragment.
4. Comment, edit, delete, connect and **Open full discussion** actions call the reader API and replace the fragment from the response.
5. Every new display string comes from server-rendered markup or `data-*` attributes (translated server-side).
