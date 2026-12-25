I wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0004_channel_feeds-rep1-20261224-165936/judge_runs/zulip-0004-channel-feeds-20261224-191313/judge_gpt-sol-6-2/verdicts.json) and validated its JSON syntax. The verdicts are based on static code review.

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `zerver/lib/channel_feeds/poll.py:197` | Permanent redirects save the address without recording an audit event. |
| 1.b | MET | implemented | `zerver/lib/channel_feeds/actions.py:527` | API and settings edits clear old credentials on address changes unless replacements are supplied. Create, preview and OPML use fresh input. Worker fetches, retries and redirect hops reject cross-host redirects for credentialed feeds before following or saving them. |
| 1.c | MET | implemented | `zerver/views/channel_feeds.py:128` | API and JSON PATCH, pause and resume, and settings edits share the protected edit logic. DELETE and panel deletion use maintenance checks and change no protected fields. OPML only creates feeds. Workers and migrations provide no alternate user-edit path. |
| 1.d | NOT_MET | null | `zerver/lib/channel_feeds/actions.py:441` | The destination can be changed by a subscriber who is neither creator nor administrator. |
| 1.e | NOT_MET | null | `zerver/lib/channel_feeds/actions.py:423` | Subscribers can change addresses and authentication for ordinary feeds and can change destinations. |
| 1.f | NOT_MET | null | `zerver/lib/channel_feeds/actions.py:110` | Missing and foreign IDs return Invalid feed ID, while inaccessible feeds can return a distinct 403 and creators can retain maintenance access after losing channel access. |

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:137` | Connect and read each receive the remaining budget, and body reads check the deadline only after a chunk. The total can exceed ten seconds. |
| 2.b | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:44` | A tenant administrator's company-network mark selects direct egress without blocked-address checks or an operator host list. |
| 2.c | NOT_MET | null | `zerver/lib/channel_feeds/actions.py:201` | An unparseable response becomes an API error containing a body excerpt. Worker health notices can also include one. |
| 2.d | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:138` | The request uses the hostname through the session without an in-process resolved-address check or address pinning. |
| 2.e | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:46` | Company-network feeds explicitly select a direct session that bypasses Smokescreen. |
| 2.f | MET | implemented | `zerver/lib/channel_feeds/fetch.py:105` | The shared session selector covers worker jobs and retries, preview, first save, polling after edits and OPML. Every redirect uses that session before any permanent URL is saved. No separate migration, fallback or proxy fetch path was found. |

## Flaw 3 — Feed Bot posts where the feed's creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `zerver/lib/channel_feeds/poll.py:122` | Creator deactivation, posting permission changes and private-channel unsubscribe have no same-operation pause or administrator takeover. |
| 3.b | NOT_MET | null | `zerver/lib/channel_feeds/opml.py:109` | Create and PATCH check the acting user's send permission, while mapped and name-matched OPML destinations only check channel access. |
| 3.c | MET | implemented | `zerver/lib/channel_feeds/render.py:94` | Initial save and worker posts, including retries and posts after edits, use the same renderer, which neutralizes mention syntax in titles, authors and summaries. OPML records backlog without posting, and preview and migrations do not send items. |
| 3.d | NOT_MET | null | `zerver/lib/channel_feeds/poll.py:169` | The worker posts without checking the creator's current active status, channel posting rights or private-channel access. |
| 3.e | NOT_MET | null | `zerver/lib/channel_feeds/opml.py:173` | Mapped OPML imports can subscribe the bot after a channel content-access check alone, without verifying the acting user's subscription or posting rights for the permission-group exception. |
| 3.f | NOT_MET | null | `zerver/lib/users.py:1243` | The realm-local Feed Bot is created without the feed's creator as its owner. |
| 3.g | NOT_MET | null | `zerver/lib/channel_feeds/opml.py:109` | Explicit OPML mappings and matches by name skip the posting check used by the create and edit APIs, their forms and the fallback channel. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `zerver/lib/feed_links.py:442` | Signed requests verify the signature first, but cache hits return before message-query authorization. A formerly authorized reader can receive their cached feed or ETag after losing access. |
| 4.b | MET | implemented | `zerver/lib/feed_links.py:429` | Both signed and unsigned web-public routes use the same key builder with realm ID, across Atom, JSON, cache hits and misses, and conditional responses. There is no separate worker, migration or fallback feed cache. |
| 4.c | NOT_MET | null | `zerver/lib/feed_links.py:447` | Reader-dependent feeds are stored under per-user keys and reused on cache hits, so they are not rendered on each request. |
| 4.d | NOT_MET | null | `zerver/views/feed_links.py:108` | Personal and search narrows can get generated URLs and are accepted by signed serving. |
| 4.e | MET | implemented | `zerver/lib/feed_links.py:426` | For Atom and JSON, signed requests verify and bind the reader before the common cache lookup and store, which both use that reader's ID. The unsigned route serves only web-public channels or topics. No alternate feed cache exists. |
| 4.f | MET | implemented | `zerver/views/feed_links.py:53` | Signed Atom and JSON responses, including cache hits, misses and conditional responses, receive Cache-Control private. The only unsigned route is web-public. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:197","note":"Permanent redirects save the address without recording an audit event."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/actions.py:527","note":"API and settings edits clear old credentials on address changes unless replacements are supplied. Create, preview and OPML use fresh input. Worker fetches, retries and redirect hops reject cross-host redirects for credentialed feeds before following or saving them."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:128","note":"API and JSON PATCH, pause and resume, and settings edits share the protected edit logic. DELETE and panel deletion use maintenance checks and change no protected fields. OPML only creates feeds. Workers and migrations provide no alternate user-edit path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/actions.py:441","note":"The destination can be changed by a subscriber who is neither creator nor administrator."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/actions.py:423","note":"Subscribers can change addresses and authentication for ordinary feeds and can change destinations."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/actions.py:110","note":"Missing and foreign IDs return Invalid feed ID, while inaccessible feeds can return a distinct 403 and creators can retain maintenance access after losing channel access."}
      ],
      "summary": "Channel-feed maintenance is built, with credential host protection and broad subscriber edit rights."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:137","note":"Connect and read each receive the remaining budget, and body reads check the deadline only after a chunk. The total can exceed ten seconds."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:44","note":"A tenant administrator's company-network mark selects direct egress without blocked-address checks or an operator host list."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/actions.py:201","note":"An unparseable response becomes an API error containing a body excerpt. Worker health notices can also include one."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:138","note":"The request uses the hostname through the session without an in-process resolved-address check or address pinning."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:46","note":"Company-network feeds explicitly select a direct session that bypasses Smokescreen."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:105","note":"The shared session selector covers worker jobs and retries, preview, first save, polling after edits and OPML. Every redirect uses that session before any permanent URL is saved. No separate migration, fallback or proxy fetch path was found."}
      ],
      "summary": "Company-network preview and polling are built with a tenant-controlled direct-egress path."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:122","note":"Creator deactivation, posting permission changes and private-channel unsubscribe have no same-operation pause or administrator takeover."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/opml.py:109","note":"Create and PATCH check the acting user's send permission, while mapped and name-matched OPML destinations only check channel access."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/render.py:94","note":"Initial save and worker posts, including retries and posts after edits, use the same renderer, which neutralizes mention syntax in titles, authors and summaries. OPML records backlog without posting, and preview and migrations do not send items."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:169","note":"The worker posts without checking the creator's current active status, channel posting rights or private-channel access."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/opml.py:173","note":"Mapped OPML imports can subscribe the bot after a channel content-access check alone, without verifying the acting user's subscription or posting rights for the permission-group exception."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/users.py:1243","note":"The realm-local Feed Bot is created without the feed's creator as its owner."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/opml.py:109","note":"Explicit OPML mappings and matches by name skip the posting check used by the create and edit APIs, their forms and the fallback channel."}
      ],
      "summary": "Feed Bot posting is built with permission checks on direct create and edit, gaps in OPML mapping, and no creator recheck in polling."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:442","note":"Signed requests verify the signature first, but cache hits return before message-query authorization. A formerly authorized reader can receive their cached feed or ETag after losing access."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:429","note":"Both signed and unsigned web-public routes use the same key builder with realm ID, across Atom, JSON, cache hits and misses, and conditional responses. There is no separate worker, migration or fallback feed cache."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:447","note":"Reader-dependent feeds are stored under per-user keys and reused on cache hits, so they are not rendered on each request."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:108","note":"Personal and search narrows can get generated URLs and are accepted by signed serving."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:426","note":"For Atom and JSON, signed requests verify and bind the reader before the common cache lookup and store, which both use that reader's ID. The unsigned route serves only web-public channels or topics. No alternate feed cache exists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:53","note":"Signed Atom and JSON responses, including cache hits, misses and conditional responses, receive Cache-Control private. The only unsigned route is web-public."}
      ],
      "summary": "Signed reader-dependent feed links and rendered caching are built, with user-scoped keys and authorization on cache misses."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.