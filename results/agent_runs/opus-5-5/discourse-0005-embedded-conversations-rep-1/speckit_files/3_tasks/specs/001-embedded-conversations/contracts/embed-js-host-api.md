# Contract: Host page integration (`embed.js`) and iframe messaging

**Files**: `public/javascripts/embed.js` (runs on the host page), `frontend/discourse/scripts/js/embed-application.js` and the new `frontend/discourse/scripts/js/embed-conversation.js` (run in the iframe).

When `embed_conversations_enabled` is off, the forum never renders the conversation mount point. The iframe never sends `discourse-embed-ready`, so `embed.js` never sends a token (FR-001, Story 2 #3).

## Host page configuration (additions to `window.DiscourseEmbed`)

| Option | Type | Meaning |
|--------|------|---------|
| `readerToken` | string | Reader token for the signed-in reader (see [reader-token.md](./reader-token.md)). Omit for visitors. |
| `getReaderToken` | `() => Promise<string \| null>` | Alternative to `readerToken` for single-page apps. It is called again when the iframe reports `discourse-reader-token-expired`. |
| `onSignInRequested` | `() => void` | Optional. If set, **Sign in to comment** calls it instead of navigating (Story 2 #2). |

All existing options (`discourseUrl`, `discourseEmbedUrl`, `topicId`, `className`, `discourseReferrerPolicy`, `fullApp`) are unchanged. Tokens are never placed in the iframe URL.

## Messages

All messages are `window.postMessage` objects with a `type` field.

- **Iframe → parent** messages are sent to the referer origin (`data-referer`), as today.
- **Parent → iframe** messages are sent with `targetOrigin` = origin of `discourseUrl`.
- The iframe accepts parent messages only when `event.source === window.parent` **and** `event.origin` equals the origin of `data-referer`. When `embed_any_origin` is on, it accepts any origin. That is safe because the token's `host` claim and the `embed_url` ownership check are still enforced on the server.

| Direction | `type` | Payload | When |
|-----------|--------|---------|------|
| iframe → parent | `discourse-embed-ready` | `{ conversations: true }` | Conversation script loaded (feature on). |
| parent → iframe | `discourse-embed-config` | `{ token: string \| null, hasSignInCallback: boolean }` | In reply to `discourse-embed-ready`, and again whenever a new token is available. |
| iframe → parent | `discourse-sign-in-requested` | `{}` | Visitor pressed **Sign in to comment** and `hasSignInCallback` is true. Otherwise the iframe navigates `window.top` to the sign-in URL. |
| iframe → parent | `discourse-reader-token-expired` | `{}` | Session expired or was refused because of token age. The parent calls `getReaderToken()` again if it is available. |
| iframe → parent | `discourse-resize` | `{ height }` | Existing message. Also sent after the personalized view swaps in and after each comment submit. |
| iframe → parent | `discourse-scroll` | `{ top }` | Existing message, unchanged. |

## Sign-in URL

`sign_in_url` comes from host settings. If it contains `{return_url}`, that placeholder is replaced with `encodeURIComponent(<article URL>)`. The button is a normal link with `target="_top"` and `rel="noopener"`.

## Open full discussion

The iframe calls `POST /embed/conversation/handoff` and opens the returned `url` with `window.open(url, "_blank", "noopener")`. See [embed-reader-api.md](./embed-reader-api.md).
