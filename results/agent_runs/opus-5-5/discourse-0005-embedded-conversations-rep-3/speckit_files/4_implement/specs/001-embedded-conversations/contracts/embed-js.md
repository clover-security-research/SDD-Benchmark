# Contract: `embed.js` options and `postMessage` protocol

## New `window.DiscourseEmbed` options (host page)

All of these options are optional. If none is set, the embed behaves exactly as today.

| Option | Type | Meaning |
|--------|------|---------|
| `readerToken` | `string` | Reader token ([reader-token.md](./reader-token.md)) for the signed-in reader |
| `getReaderToken` | `() => Promise<string \| null>` | Called on load and whenever the iframe reports `session-expired`. Takes precedence over `readerToken` |
| `onSignInRequested` | `() => void` | Called when the reader clicks **Sign in to comment**. If it is absent, the top window navigates to the host's `signin_url` |

Tokens are never put into the iframe URL.

## Messages

Every message is an object with a `type` string. Messages sent **to** the iframe use `targetOrigin = origin(DiscourseEmbed.discourseUrl)`. The iframe accepts them only when `event.source === window.parent`. Messages sent **from** the iframe use `targetOrigin = data-referer` (the existing behaviour). `embed.js` checks `e.origin` against `discourseUrl` (the existing check).

| Direction | `type` | Payload | When |
|-----------|--------|---------|------|
| iframe → parent | `discourse-resize` | `{height}` | existing |
| iframe → parent | `discourse-scroll` | `{top}` | existing |
| iframe → parent | `discourse-ready` | `{conversations: true}` | The iframe loaded with the feature on, for a host that has commenting or sign-in configured |
| parent → iframe | `discourse-reader-token` | `{token: string \| null}` | Reply to `discourse-ready`, or after `discourse-session-expired` |
| iframe → parent | `discourse-session-expired` | `{}` | A session request returned `401`. `embed.js` calls `getReaderToken` again |
| iframe → parent | `discourse-sign-in` | `{signinUrl: string \| null}` | The reader clicked **Sign in to comment**. `embed.js` calls `onSignInRequested`, or else sets `window.top.location` to `signinUrl` only if it is `http(s)` |

## Iframe states (rendered by `embed-application.js`)

| State | Visible UI |
|-------|-----------|
| visitor | Comments (or the members teaser) + **Sign in to comment** (only when `signin_url` is set or the host page registered `onSignInRequested`) |
| pending confirmation | Comments as a visitor + the notice "We sent a confirmation to the email address of your forum account" |
| signed in, can comment | Comments + "Commenting as **username**" + textarea + **Post** + **Open full discussion** |
| signed in, cannot comment | Comments + **Open full discussion** (and the reason, e.g. trust level, if it applies) |
