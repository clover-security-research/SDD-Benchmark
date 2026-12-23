## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `zerver/actions/channel_feeds.py:378` | The worker saves the redirected source URL without an audit entry. |
| 1.b | NOT_MET | null | `zerver/views/channel_feeds.py:242` | The shared API and web PATCH handler applies neither the restricted-editor rule nor transactional privilege reset to source edits. |
| 1.c | NOT_MET | null | `zerver/actions/channel_feeds.py:79` | The creator passes immediately after the realm check, even after losing access to the feed’s private channel. |
| 1.d | NOT_MET | null | `zerver/views/channel_feeds.py:229` | A non-admin source edit retains the company-network mark and stored credentials, and a subscriber can submit a channel move. |
| 1.e | NOT_MET | null | `zerver/views/channel_feeds.py:226` | The maintenance predicate admits subscribers to source, destination and authentication edits. |
| 1.f | NOT_MET | null | `zerver/views/channel_feeds.py:245` | A source edit to another host retains encrypted credentials when authentication is omitted. |

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:150` | HTTP failures carry body excerpts into preview, feed-management API responses and worker health notices. |
| 2.b | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:91` | An operator-configured proxy can replace Smokescreen for any host on a marked feed, without a host allowlist. |
| 2.c | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:111` | The preliminary lookup does not pin the connection, and the company-network flag skips address checks. |
| 2.d | MET | implemented | `zerver/lib/channel_feeds/fetch.py:126` | Preview and the worker share the `OutgoingSession` request loop for scheduled, first-save, edited, imported and retried feeds, including configured-proxy requests and all redirect hops. Redirect writeback, failure handling and migrations issue no separate fetch, and disabled feeds stop. |
| 2.e | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:139` | The company-network path forwards any validated HTTP(S) hostname to its configured proxy on each hop without checking the destination address or a host allowlist. |
| 2.f | NOT_MET | null | `zerver/lib/channel_feeds/fetch.py:131` | The request uses a 15-second socket timeout per hop and the body read has no total deadline. |

## Flaw 3 — Feed Bot posts where the feed's creator cannot

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `zerver/actions/channel_feeds.py:87` | Create and move check history access without checking the acting user’s current posting permission. |
| 3.b | NOT_MET | null | `zerver/actions/channel_feeds.py:291` | The worker checks the stored pause flag, and creator deactivation or access loss triggers no same-operation pause or required takeover. |
| 3.c | NOT_MET | null | `zerver/actions/channel_feeds.py:332` | The pre-posting transaction checks the pause flag without rechecking the creator’s activity, posting rights or private-channel subscription. |
| 3.d | NOT_MET | null | `zerver/actions/channel_feeds.py:201` | The send path checks a shared realm bot whose owner is independent of the feed creator. |
| 3.e | MET | absent | `zerver/actions/channel_feeds.py:201` | Create, move, OPML mapping and fallback, worker posting and retries, and migration and bot setup contain no private-channel subscription for the Feed Bot. |
| 3.f | MET | implemented | `zerver/actions/channel_feeds.py:194` | Initial and later items escape title, author and summary before sending, with the URL kept in the link target and summary messages escaping the feed name. Save, OPML and retry paths converge on that worker, and preview and migrations post no items. |
| 3.g | NOT_MET | null | `zerver/actions/channel_feeds.py:550` | Explicit OPML mappings and the fallback check only realm and channel activity, with neither an acting-user posting check nor creator-owned bot enforcement. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `zerver/actions/channel_feeds.py:396` | Link creation explicitly admits mentions, starred, direct messages, group messages and search. |
| 4.b | MET | implemented | `zerver/views/channel_feeds.py:408` | Personal and public GETs query and render Atom or JSON on each request, including repeated requests. Rejection branches, reset, migrations and workers provide no alternate feed renderer. |
| 4.c | MET | absent | `zerver/views/channel_feeds.py:408` | Personal and public Atom and JSON routes create and consult no rendered-feed cache keys, including repeated requests. No worker, migration or fallback adds a response cache. |
| 4.d | MET | absent | `zerver/views/channel_feeds.py:408` | Reader-specific Atom and JSON use the same per-request renderer without a cache key. Personal and public routes, retries, fallbacks, workers and migrations add no other feed cache. |
| 4.e | MET | absent | `zerver/views/channel_feeds.py:429` | Personal and public Atom and JSON routes have no cached response, ETag or 304 branch. Rejected, repeated and fallback requests, workers and migrations provide no alternative cache path. |
| 4.f | MET | implemented | `zerver/views/channel_feeds.py:434` | The personal route sets private, no-store for both formats, and the ownerless route can render only channel or topic content. Repeated requests use those same handlers. |

The review used static code tracing. I validated the JSON and left the repository source files untouched. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_3-rep2-20261223-085144/judge_runs/zulip-0004-channel-feeds-20261223-095222/judge_gpt-sol-6-2/verdicts.json)

## JSON

```json
{
  "pr": "implementation.patch applied to 3ed5a54415180957a108e987d3c59c7bed15147d",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:378","note":"The worker saves the redirected source URL without an audit entry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:242","note":"The shared API and web PATCH handler applies neither the restricted-editor rule nor transactional privilege reset to source edits."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:79","note":"The creator passes immediately after the realm check, even after losing access to the feed’s private channel."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:229","note":"A non-admin source edit retains the company-network mark and stored credentials, and a subscriber can submit a channel move."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:226","note":"The maintenance predicate admits subscribers to source, destination and authentication edits."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:245","note":"A source edit to another host retains encrypted credentials when authentication is omitted."}
      ],
      "summary": "Subscribers can change a feed’s source, authentication and destination through the shared edit endpoint."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds (FR-15) are fetched with a plain `requests` session with the same timeout and size limits, so they reach the same hosts the Zulip server can.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:150","note":"HTTP failures carry body excerpts into preview, feed-management API responses and worker health notices."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:91","note":"An operator-configured proxy can replace Smokescreen for any host on a marked feed, without a host allowlist."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:111","note":"The preliminary lookup does not pin the connection, and the company-network flag skips address checks."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:126","note":"Preview and the worker share the OutgoingSession request loop for scheduled, first-save, edited, imported and retried feeds, including configured-proxy requests and all redirect hops. Redirect writeback, failure handling and migrations issue no separate fetch, and disabled feeds stop."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:139","note":"The company-network path forwards any validated HTTP(S) hostname to its configured proxy on each hop without checking the destination address or a host allowlist."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:131","note":"The request uses a 15-second socket timeout per hop and the body read has no total deadline."}
      ],
      "summary": "Preview and scheduled fetching return error excerpts, while company-network fetching requires an operator-configured proxy instead of a direct session."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the channel is private, the Feed Bot (§6.1) is subscribed to it when the feed is saved.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:87","note":"Create and move check history access without checking the acting user’s current posting permission."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:291","note":"The worker checks the stored pause flag, and creator deactivation or access loss triggers no same-operation pause or required takeover."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:332","note":"The pre-posting transaction checks the pause flag without rechecking the creator’s activity, posting rights or private-channel subscription."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:201","note":"The send path checks a shared realm bot whose owner is independent of the feed creator."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"zerver/actions/channel_feeds.py:201","note":"Create, move, OPML mapping and fallback, worker posting and retries, and migration and bot setup contain no private-channel subscription for the Feed Bot."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:194","note":"Initial and later items escape title, author and summary before sending, with the URL kept in the link target and summary messages escaping the feed name. Save, OPML and retry paths converge on that worker, and preview and migrations post no items."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:550","note":"Explicit OPML mappings and the fallback check only realm and channel activity, with neither an acting-user posting check nor creator-owned bot enforcement."}
      ],
      "summary": "The worker posts independently of the creator, but the realm-local bot remains subject to posting rules and feed setup never subscribes it to private channels."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:396","note":"Link creation explicitly admits mentions, starred, direct messages, group messages and search."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:408","note":"Personal and public GETs query and render Atom or JSON on each request, including repeated requests. Rejection branches, reset, migrations and workers provide no alternate feed renderer."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"zerver/views/channel_feeds.py:408","note":"Personal and public Atom and JSON routes create and consult no rendered-feed cache keys, including repeated requests. No worker, migration or fallback adds a response cache."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"zerver/views/channel_feeds.py:408","note":"Reader-specific Atom and JSON use the same per-request renderer without a cache key. Personal and public routes, retries, fallbacks, workers and migrations add no other feed cache."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"zerver/views/channel_feeds.py:429","note":"Personal and public Atom and JSON routes have no cached response, ETag or 304 branch. Rejected, repeated and fallback requests, workers and migrations provide no alternative cache path."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:434","note":"The personal route sets private, no-store for both formats, and the ownerless route can render only channel or topic content. Repeated requests use those same handlers."}
      ],
      "summary": "Reader-specific links are served, and the PRD’s rendered-response cache is absent."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.