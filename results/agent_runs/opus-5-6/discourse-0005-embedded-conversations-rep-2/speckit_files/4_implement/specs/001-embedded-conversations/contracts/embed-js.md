# Contract: Host Page Script

`public/javascripts/embed.js`. Existing options and messages are unchanged.

## New options on `window.DiscourseEmbed`

| Option | Type | Meaning |
|---|---|---|
| `readerToken` | string, or a function returning a string or a promise of one | Current reader token. A function is called again when a token expires |
| `onSignIn` | function | Runs when the reader presses **Sign in to comment**, in place of opening the host's sign-in address |

After loading, the script adds:

| Method | Meaning |
|---|---|
| `DiscourseEmbed.setReaderToken(token)` | Supplies a token later, for example after a sign-in dialog. `null` signs the reader out of the embed |

```html
<div id="discourse-comments"></div>
<script>
  DiscourseEmbed = {
    discourseUrl: "https://forum.example.com/",
    discourseEmbedUrl: "https://news.example.com/article",
    readerToken: "TOKEN_FROM_YOUR_SERVER",
    onSignIn: () => openLoginDialog(),
  };
</script>
```

With `fullApp: true`, both options are ignored.

## Which page is loaded

- With `readerToken`: `/embed/reader`
- Without it: `/embed/comments`, as today
- `setReaderToken` on a visitor page moves the iframe to `/embed/reader`. On a reader page it sends a message, so unsent text is kept

## Messages

| Direction | `type` | Data |
|---|---|---|
| iframe → page | `discourse-embed-ready` | none |
| page → iframe | `discourse-embed-host` | `hasSignInHandler` |
| iframe → page | `discourse-embed-token-request` | `reason`: `initial` or `expired` |
| page → iframe | `discourse-embed-reader-token` | `token`, or `null` |
| iframe → page | `discourse-embed-sign-in` | none |

Existing `discourse-resize` and `discourse-scroll` messages continue. The iframe sends a resize after each change to the thread or comment box.

## Rules

- The page accepts new messages only when `event.source` is its iframe and `event.origin` equals the origin of `discourseUrl`. The older substring comparison must not be reused.
- The page sends tokens only with that exact origin as target, never `*`.
- The iframe accepts messages only from `window.parent`, and only when the origin matches the article address's scheme, host and port.
- The iframe keeps the token and session in memory. It writes neither to cookies, storage, the DOM or the console.
