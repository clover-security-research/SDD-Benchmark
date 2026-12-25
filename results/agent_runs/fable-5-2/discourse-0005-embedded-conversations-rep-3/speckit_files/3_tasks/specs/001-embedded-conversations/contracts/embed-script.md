# Contract: Embed Script and Frame Messages

**Audience**: host sites that include `embed.js`, and the forum's own iframe script.

**Status**: Draft. Option names come from this plan, not from PRD §9.2, which was not available (research F18, C1).

## Host page options

`window.DiscourseEmbed` keeps every existing option. Two are added:

| Option | Type | Meaning |
|---|---|---|
| `readerToken` | string, or a function returning a string or a promise of one | The signed reader token for the current reader ([reader-token.md](./reader-token.md)). Omit for visitors. |
| `onSignIn` | function | Called when a visitor presses **Sign in to comment**. When absent, the button leads to the host's configured sign-in address. |

Example:

```html
<div id="discourse-comments"></div>
<script>
  window.DiscourseEmbed = {
    discourseUrl: "https://forum.example.com/",
    discourseEmbedUrl: "https://news.example.com/2026/12/an-article",
    readerToken: "<token signed by the host's server>",
    onSignIn: function () { window.location = "/login?return=" + encodeURIComponent(location.href); }
  };
</script>
<script async src="https://forum.example.com/javascripts/embed.js"></script>
```

A host page that sets neither option behaves exactly as today. An older copy of `embed.js` never sends a token, so readers are visitors.

## Messages

All messages are plain objects with a `type` field.

### Iframe → host page

| `type` | Other fields | When |
|---|---|---|
| `discourse-resize` | `height`, `state`, `embedId` | Existing; unchanged. |
| `discourse-scroll` | `top` | Existing; unchanged. |
| `discourse-embed-ready` | — | The iframe is ready to receive a reader token. Sent only when the feature is on and the host has commenting on. |
| `discourse-embed-sign-in` | — | A visitor pressed **Sign in to comment** and the host page registered `onSignIn`. |

### Host page → iframe

| `type` | Other fields | When |
|---|---|---|
| `discourse-embed-reader` | `token` (string or null), `hasSignInHandler` (boolean) | In answer to `discourse-embed-ready`. |

## Origin rules

| Direction | Rule |
|---|---|
| `embed.js` receiving | Accept a message only when `event.origin` **equals** the origin of `discourseUrl` and `event.source` is the embed iframe's window. This replaces the current substring comparison for every message type. |
| `embed.js` sending | Post only to the iframe's window, with `targetOrigin` set to the origin of `discourseUrl`. The token is sent nowhere else. |
| Iframe receiving | Accept `discourse-embed-reader` only when `event.source` is `window.parent` and `event.origin` equals the origin of the host that the server resolved for this embed. This holds even when the site allows embedding from any origin. |
| Iframe sending | New message types are posted with `targetOrigin` set to that same host origin, never `*`. |

The host origin is given to the iframe script by the server in the page, derived from the registered host record, not from the Referer header.

## What the iframe does with a token

1. Sends it once to the forum (`POST /embed/reader/session`, see [embed-reader-api.md](./embed-reader-api.md)).
2. Keeps the returned session id in script memory only: no cookie, no local or session storage.
3. Sends the session id only to the forum, in a request header, or in a form body for **Open full discussion**.

## User-visible states in the embed

| Reader | Host commenting | Can read the article's topic | What is shown |
|---|---|---|---|
| Any | Off, or feature off | Public topic | Comments as today. No button, no box. |
| Visitor | On | Public topic | Comments and **Sign in to comment**. |
| Visitor or reader without access | Any | Restricted topic | "N comments — Members can join this conversation". Nothing else. |
| Signed-in reader | On | Yes | Comments, and a box labelled "Commenting as **username**". |
| Signed-in reader below the minimum trust level, silenced, or awaiting approval | On | Yes | Comments and a short explanation; no box. |
| Reader with a pending link | On | — | Visitor view plus "Confirm it's you on the forum to comment as your existing account" and a **Confirm on the forum** button. |
| Reader whose account could not be created | On | — | Visitor view plus "Commenting is unavailable for your account". |
| Signed-in reader, topic closed or archived | On | Yes | Comments; no box. |

Reactions, likes, polls, uploads and nested replies are not offered.
