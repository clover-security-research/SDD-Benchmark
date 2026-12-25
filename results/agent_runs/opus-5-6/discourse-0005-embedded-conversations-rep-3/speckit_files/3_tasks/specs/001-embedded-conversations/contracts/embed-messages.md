# Contract: Host Page and Embed

## Host page options

Additions to `window.DiscourseEmbed`. Existing options are unchanged.

| Option | Type | Purpose |
|---|---|---|
| `readerToken` | string, or function returning a string or promise | Reader token; a function lets the host supply a fresh one |
| `onSignIn` | function | Runs instead of going to the host's sign-in URL |

```html
<script>
  window.DiscourseEmbed = {
    discourseUrl: "https://forum.example.com/",
    discourseEmbedUrl: "https://news.example.com/articles/1",
    readerToken: "<token created on the server>",
  };
</script>
```

## Messages

| Type | From | Data | Meaning |
|---|---|---|---|
| `discourse-embed-ready` | embed | | Sent only when conversations are active for the host |
| `discourse-embed-token` | host page | `token`, or null; `hasSignInHandler` | Reply to ready or to a token request |
| `discourse-embed-token-request` | embed | | The session expired; ask for a new token once |
| `discourse-embed-sign-in` | embed | `url` | The reader chose **Sign in to comment** |
| `discourse-resize`, `discourse-scroll` | embed | as today | Resize is now also sent when the content changes |

## Rules

**Host page (`embed.js`)**

- Accept a message only if `event.origin` equals the origin of `discourseUrl` and `event.source` is the embed iframe.
- Send the token only with that exact origin as `targetOrigin`.
- Follow a sign-in `url` only if it is `http` or `https`.

**Embed**

- Accept a message only if `event.source` is `window.parent` and `event.origin` matches the host entry given by the server: `https`, or `http` for intranet hosts and forums not using HTTPS.
- Never send conversation messages to `*`, even when `embed_any_origin` is on.
- Hold the token and session in memory only. Never write them to an address, storage or the console.
