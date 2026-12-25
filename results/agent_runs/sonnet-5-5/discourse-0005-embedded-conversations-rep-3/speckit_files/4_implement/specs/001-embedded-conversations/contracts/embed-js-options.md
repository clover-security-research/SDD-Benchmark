# Contract: `embed.js` options (host page → script)

Existing options are unchanged: `discourseUrl`, `discourseEmbedUrl`, `discourseUserName`, `discourseReferrerPolicy`, `topicId`, `className`, `fullApp`, `embedHeight`, `embedMinHeight`, `embedMaxHeight`, `dynamicHeight`, `lazyLoad`.

New options on `window.DiscourseEmbed`:

| Option | Type | Behaviour |
|---|---|---|
| `readerProof` | string | Relayed to the iframe by `postMessage` after load. It never goes in the iframe URL. |
| `onProofExpired` | function | Optional. Called when the iframe's session ends. May return a fresh proof (or a promise of one), which is relayed to the iframe. |
| `onSignInRequested` | function | Called when the reader clicks **Sign in to comment**. Used instead of the host's `sign_in_url`. |

Messages (origin-checked on both sides against `discourseUrl` and the embedding page):

- parent → iframe: `{ type: "discourse-reader-proof", proof }`
- iframe → parent: `{ type: "discourse-sign-in-requested" }`, `{ type: "discourse-proof-expired" }` (parent replies with a fresh proof, or the iframe falls back to the sign-in button)
- Existing `discourse-resize` and `discourse-scroll` are unchanged.
