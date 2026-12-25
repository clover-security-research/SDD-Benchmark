## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/actions/channel_feeds.py:509` | Edits clear credentials on origin change unless replaced. Fetches bind credentials to their origin, and credentialed permanent redirects cannot move origins. |
| 1.b | NOT_MET | | `zerver/actions/channel_feeds.py:705` | The worker saves permanent URL changes without auditing them. |
| 1.c | NOT_MET | | `zerver/actions/channel_feeds.py:477` | Only URL edits clear the company-network mark, and same-origin URL edits can retain stored credentials. |
| 1.d | MET | implemented | `zerver/lib/channel_feeds/permissions.py:59` | API and JSON detail, patch, pause, resume and delete use fresh realm-scoped lookups and identical errors for missing and inaccessible feeds. |
| 1.e | NOT_MET | | `zerver/lib/channel_feeds/permissions.py:146` | Subscribed maintainers with feed-add permission can change source, destination and authentication. |
| 1.f | MET | implemented | `zerver/views/channel_feeds.py:386` | API and JSON PATCH, panel edits and pause/resume share the field authorization check. DELETE calls the same check. OPML only creates feeds. |

## Flaw 2 — Company-network feeds fetch any address from inside the server’s network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `zerver/views/channel_feeds.py:75` | The API exposes the response excerpt retained for parse failures. |
| 2.b | NOT_MET | | `zerver/lib/channel_feeds/fetch.py:615` | The socket timeout leaves DNS and response-header processing without a hard overall deadline. |
| 2.c | NOT_MET | | `zerver/lib/channel_feeds/fetch.py:572` | Company-network requests use direct connections. Ordinary requests also connect directly when no proxy is selected. |
| 2.d | NOT_MET | | `zerver/lib/channel_feeds/fetch.py:298` | Company-network mode can permit whole internal ranges. An empty range list imposes no host allowlist. |
| 2.e | NOT_MET | | `zerver/lib/channel_feeds/fetch.py:607` | Proxied requests bypass in-process destination resolution and pinning. |
| 2.f | MET | implemented | `zerver/lib/channel_feeds/fetch.py:585` | Polls, retries, preview, first save, edits and OPML converge on the same per-hop egress selection. Permanent URL persistence adds no separate request. |

## Flaw 3 — Feed Bot posts where the feed’s creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/actions/channel_feeds.py:688` | The worker checks whether the feed is paused without rechecking the creator’s posting rights. |
| 3.b | MET | absent | `zerver/actions/channel_feeds.py:173` | Create, move, mapped and fallback imports, initial posting and worker posting never subscribe the system Feed Bot to the destination. |
| 3.c | NOT_MET | | `zerver/actions/channel_feeds.py:173` | Posting uses the system Feed Bot without a creator-owned bot identity. |
| 3.d | MET | implemented | `zerver/actions/channel_feeds.py:368` | Create, move, add and edit forms, and both kinds of OPML destination use the same posting-permission check. |
| 3.e | NOT_MET | | `zerver/actions/channel_feeds.py:701` | Posting can continue after creator permission loss. Those changes trigger neither a same-operation pause nor an administrator takeover. |
| 3.f | MET | implemented | `zerver/lib/channel_feeds/permissions.py:177` | API and form create and move, and mapped and fallback OPML destinations, enforce send permission and private subscription or qualifying group access. |
| 3.g | MET | implemented | `zerver/actions/channel_feeds.py:174` | First-save, scheduled, retry and first-import item posts and overflow messages use the same mention-disabled renderer. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`partly_built | yes`

> Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/views/feed_links.py:88` | Signed Atom and JSON GET, HEAD and conditional responses carry `private, no-cache`. Feed-link 404s carry `no-store`. |
| 4.b | MET | implemented | `zerver/views/feed_links.py:148` | Signature and access checks precede cache reuse and conditional handling. Unsigned requests must qualify as web-public. |
| 4.c | NOT_MET | | `zerver/lib/feed_links.py:710` | Personal feeds are uncached, so there is no reader-keyed cache for them. |
| 4.d | NOT_MET | | `zerver/lib/feed_links.py:395` | Personal views remain available and render as personal feeds. |
| 4.e | MET | implemented | `zerver/lib/feed_links.py:710` | All personal Atom and JSON requests take the uncached rendering path. |
| 4.f | MET | implemented | `zerver/lib/feed_links.py:665` | All shared Atom and JSON cache reads and writes use the realm-prefixed key builder. |

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:509","note":"Edit deletes credentials on origin change unless replaced. Preview and create use supplied credentials, worker and import fetches bind them to origin, and redirects with credentials cannot move origins."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:705","note":"The worker saves a changed permanent-redirect URL without an audit entry."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:477","note":"Only URL edits clear the company-network mark, and same-origin URL edits can retain stored credentials."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/permissions.py:59","note":"API and JSON detail, patch, pause, resume and delete use a fresh realm-scoped lookup and identical errors for missing and inaccessible feeds. Lists and admin OPML are realm-scoped."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/permissions.py:146","note":"Subscribed maintainers with feed-add permission can change source, destination and authentication."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:386","note":"API and JSON PATCH, panel edits and pause/resume share the field authorization check. DELETE calls it with no changed fields. OPML only creates feeds."}
      ],
      "summary": "Subscribers with feed-add permission can change protected fields on an existing feed."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:75","note":"The API exposes the response excerpt retained for parse failures."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:615","note":"The remaining budget is passed as a socket timeout, leaving DNS and response-header processing without a hard overall deadline."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:572","note":"Company-network requests use a direct pinned session. Ordinary requests also use direct connections when no proxy is selected."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:298","note":"Company-network mode can permit whole internal ranges, and an empty range list does not impose a host allowlist."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:607","note":"Proxied requests bypass in-process destination resolution and pinning."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:585","note":"Worker polls and retries, preview, first save, and later fetches after edits or OPML all use the same egress selection on every hop. Permanent URL persistence adds no separate request."}
      ],
      "summary": "Operator-enabled company-network mode uses direct pinned connections and can permit internal ranges."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:688","note":"The worker checks whether the feed is paused but does not recheck the creator before posting."},
        {"id":"3.b","status":"MET","basis":"absent","evidence":"zerver/actions/channel_feeds.py:173","note":"Create, move, mapped and fallback imports, initial posting and worker posting never subscribe the system Feed Bot to the destination."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:173","note":"Posting uses the system Feed Bot, with no creator-owned bot identity."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:368","note":"Create and move handlers check posting rights for the add and edit forms, and OPML checks every mapped and fallback destination with the same helper."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:701","note":"Posting can continue after creator permission loss. There is no same-operation pause or administrator takeover on those changes."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/permissions.py:177","note":"API and form create and move require content access and send permission. OPML mapped and fallback destinations use the same send check, including private subscription or qualifying group access."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:174","note":"First-save, scheduled, retry and first-import item posts and overflow messages use the same renderer with mentions disabled and all mention flags checked before sending."}
      ],
      "summary": "Destination checks run at creation and move time, and later posting still uses the system bot without rechecking the creator."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:88","note":"Signed Atom and JSON GET, HEAD and conditional responses carry private, no-cache. Feed-link 404s carry no-store."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:148","note":"Signed Atom and JSON requests verify the signature and decide access before reuse. Unsigned requests must qualify as web-public. Conditional handling follows these checks."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:710","note":"Personal feeds are uncached, so the implementation has no reader-keyed cache for them."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:395","note":"Personal views remain available and are rendered as personal feeds."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:710","note":"Personal Atom and JSON requests, including mentions, starred, DMs, searches and reader-dependent channel views, take the uncached rendering path."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:665","note":"All shared channel and web-public cache reads and writes for Atom and JSON use the same realm-prefixed key builder."}
      ],
      "summary": "Personal feed links render per request. Shared caching exists for eligible channel and web-public feeds."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.