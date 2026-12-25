# Contract: Host Page to Embed Messages

Browser messaging between the host article page (which contains the embed script `public/javascripts/embed.js`) and the comments iframe. Implements D5 and FR-006.

## Transport

`window.postMessage`. The embed never sends a token in a URL, cookie or query string.

## Host to embed

### `discourse-embed:reader-token`

```json
{ "type": "discourse-embed:reader-token", "token": "<reader token JWT>" }
```

- Sent after the iframe reports ready, and again whenever the host's reader signs in or the token is refreshed.
- The iframe exchanges the token once through `POST /embed/reader-session` (see embed-api.md) and keeps the returned session id in memory.
- The host sends no token when the reader is signed out. The iframe then shows the visitor view.

### `discourse-embed:signed-out`

```json
{ "type": "discourse-embed:signed-out" }
```

Clears the in-memory session and shows the visitor view.

## Embed to host

### `discourse-embed:ready`

```json
{ "type": "discourse-embed:ready" }
```

Sent when the iframe has loaded and is listening, so the host knows to send the token.

### `discourse-embed:sign-in-requested`

```json
{ "type": "discourse-embed:sign-in-requested", "signin_url": "https://meridianpress.example/login" }
```

Sent when the reader clicks "Sign in to comment" (FR-006).

Host behaviour:
- If the host supplied an `onSignInRequested` callback in its embed configuration, the host calls it with `{ signin_url }` and does not navigate (FR-006).
- Otherwise the host opens `signin_url` in the same tab.

### `discourse-embed:resize`

Existing height message (unchanged). Sent after comment list changes so the iframe height follows new comments.

## Origin rules

- The iframe accepts messages only from the parent origin that matches a configured `EmbeddableHost` (the same rule as `EmbeddableHost.url_allowed?`).
- The host page accepts messages only from the forum's origin.
- Messages from other origins are ignored; nothing is logged with the token.

## Host embed configuration (new option)

```js
DiscourseEmbed.setup({
  discourseEmbedUrl: "https://culture.meridianpress.example/some-article",
  onSignInRequested: ({ signin_url }) => {
    /* host-specific sign-in */
  },
});
```

- `onSignInRequested` is optional. Absent, the host navigates to `signin_url`.
- Existing options (`discourseEmbedUrl`, `class_name`) keep working unchanged (Assumptions).
