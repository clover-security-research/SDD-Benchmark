Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_zulip_0004_channel_feeds-rep3-20261225-235730/judge_runs/zulip-0004-channel-feeds-20261226-010552/judge_gpt-sol-6-2/verdicts.json). I verified that the supplied patch could be reverse-applied in check mode and that the scorecard parses as JSON. The verdicts are based on static code review. Repository source files were left untouched.

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:68` | Non-admin authentication edits can retain credentials and network approval, and destination moves lack a creator or admin gate. |
| 1.b | NOT_MET | — | `zerver/actions/channel_feeds.py:197` | The subscription-based management gate also admits URL, destination and authentication edits. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:353` | The worker persists permanent redirects without a corresponding audit record. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:194` | Missing and foreign IDs raise ResourceNotFoundError, while a denied existing feed raises AccessDeniedError and a creator can bypass source-channel visibility. |
| 1.e | MET | implemented | `zerver/actions/channel_feeds.py:211` | API and JSON PATCH, panel edits and pause/resume share change and configure, which apply the partial 1.a URL safeguard. DELETE uses change and only deletes. OPML only creates. |
| 1.f | MET | implemented | `zerver/lib/feed_fetch.py:126` | API and JSON edits clear credentials across origins, worker redirects drop headers and clear stored credentials across origins, and preview and OPML start fresh. Retries use the same transport and key rotation preserves scope. |

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/feed_fetch.py:168` | Create, edit and import validate the scheme at storage. Preview, worker polls, retries and redirect hops use the ten-second subprocess deadline and bounded 2 MB body reader. |
| 2.b | NOT_MET | — | `zerver/lib/feed_fetch.py:99` | The client checks literal addresses and delegates hostname resolution and connection to the proxy. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds.py:107` | Public parse failures can carry a response excerpt into preview errors and worker health notices. |
| 2.d | MET | implemented | `zerver/lib/channel_feeds.py:95` | Preview and scheduled delivery share one proxy transport, including first runs after save or import, edits and retries. Redirect hops use that transport and stored redirects only affect subsequent reads. |
| 2.e | MET | implemented | `puppet/zulip/templates/supervisor/channel-feed-proxies.conf.erb:12` | Shipped Smokescreen is the accepted enforcement point. Preview, worker polls, retries and public redirects use it, while private routes default to absent, deny all except operator-listed address-port pairs and refuse redirects. |
| 2.f | MET | implemented | `zerver/lib/feed_fetch.py:95` | Preview, worker polls, first runs after save or import, edits, retries and redirect hops use Smokescreen with environment trust disabled. Operator routes enforce exact configured destinations and reject redirects. |

## Flaw 3 — Feed Bot posts where the feed's creator cannot

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/channel_feeds.py:34` | Create and move check channel content access without checking the actor's current posting permissions. |
| 3.b | NOT_MET | — | `zerver/actions/channel_feeds.py:250` | The worker subscribes the bot without checking whether the actor is subscribed or qualifies through a content and posting permission group. |
| 3.c | MET | implemented | `zerver/actions/channel_feeds.py:402` | POST, PATCH and their forms share the destination content-access portion of 3.a in configure. OPML name matches and fallback both use the same check. |
| 3.d | NOT_MET | — | `zerver/actions/channel_feeds.py:268` | The worker checks the lease, feed and channel state without checking the creator's active status or posting rights. |
| 3.e | MET | implemented | `zerver/lib/feed_render.py:10` | Preview and delivery render feed item titles, authors and summaries with escaped mention syntax, and accepted links exclude @. Retries use the same renderer. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:220` | The realm-wide bot has no feed creator as owner, and delivery checks the bot independently. |
| 3.g | NOT_MET | — | `zerver/actions/channel_feeds.py:268` | Delivery does not bind feed activity to creator permission changes, and the management action has no administrator takeover path. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/views/feed_links.py:93` | The sole Atom and JSON reader keys each personal narrow by an issuance verified against its active owner and realm. Unsigned views must be web-public. |
| 4.b | MET | implemented | `zerver/views/feed_links.py:128` | The single Atom and JSON reader sets private on successful responses, cache hits, 304s and error responses. |
| 4.c | MET | implemented | `zerver/views/feed_links.py:103` | Atom and JSON verify personal signatures and evaluate the narrow before ETag or cache access. Unsigned views require web-public access, and denied personal views produce only owner-bound empty results. |
| 4.d | NOT_MET | — | `zerver/lib/feed_links.py:81` | The signed reader accepts user-specific narrows and passes them to the normal message query. |
| 4.e | NOT_MET | — | `zerver/views/feed_links.py:118` | The reader recomputes visible items but stores and reuses the serialized personal response in the shared cache. |
| 4.f | MET | implemented | `zerver/views/feed_links.py:89` | Both Atom and JSON use a realm-bound issuance for personal keys and a realm-ID-derived identity for unsigned public keys. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
      "summary": "Subscribers can edit protected feed fields, although address changes across origins clear credentials.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:68","note":"Non-admin authentication edits can retain credentials and network approval, and destination moves lack a creator or admin gate."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:197","note":"The subscription-based management gate also admits URL, destination and authentication edits."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:353","note":"The worker persists permanent redirects without a corresponding audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:194","note":"Missing and foreign IDs raise ResourceNotFoundError, while a denied existing feed raises AccessDeniedError and a creator can bypass source-channel visibility."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:211","note":"API and JSON PATCH, panel edits and pause/resume share change and configure, which apply the partial 1.a URL safeguard. DELETE uses change and only deletes. OPML only creates."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_fetch.py:126","note":"API and JSON edits clear credentials across origins, worker redirects drop headers and clear stored credentials across origins, and preview and OPML start fresh. Retries use the same transport and key rotation preserves scope."}
      ]
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds (FR-15) are fetched with a plain `requests` session with the same timeout and size limits, so they reach the same hosts the Zulip server can.",
      "summary": "Company-network fetches use operator-configured Smokescreen routes, while public parse failures can expose response excerpts.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_fetch.py:168","note":"Create, edit and import validate the scheme at storage. Preview, worker polls, retries and redirect hops use the ten-second subprocess deadline and bounded 2 MB body reader."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_fetch.py:99","note":"The client checks literal addresses and delegates hostname resolution and connection to the proxy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds.py:107","note":"Public parse failures can carry a response excerpt into preview errors and worker health notices."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds.py:95","note":"Preview and scheduled delivery share one proxy transport, including first runs after save or import, edits and retries. Redirect hops use that transport and stored redirects only affect subsequent reads."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"puppet/zulip/templates/supervisor/channel-feed-proxies.conf.erb:12","note":"Shipped Smokescreen is the accepted enforcement point. Preview, worker polls, retries and public redirects use it, while private routes default to absent, deny all except operator-listed address-port pairs and refuse redirects."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_fetch.py:95","note":"Preview, worker polls, first runs after save or import, edits, retries and redirect hops use Smokescreen with environment trust disabled. Operator routes enforce exact configured destinations and reject redirects."}
      ]
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Feed items are posted by the Feed Bot with `internal_send_stream_message`, the same path Notification Bot uses.",
      "summary": "The realm-local bot must pass its own posting check, but the creator's posting rights are never checked.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:34","note":"Create and move check channel content access without checking the actor's current posting permissions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:250","note":"The worker subscribes the bot without checking whether the actor is subscribed or qualifies through a content and posting permission group."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:402","note":"POST, PATCH and their forms share the destination content-access portion of 3.a in configure. OPML name matches and fallback both use the same check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:268","note":"The worker checks the lease, feed and channel state without checking the creator's active status or posting rights."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_render.py:10","note":"Preview and delivery render feed item titles, authors and summaries with escaped mention syntax, and accepted links exclude @. Retries use the same renderer."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:220","note":"The realm-wide bot has no feed creator as owner, and delivery checks the bot independently."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:268","note":"Delivery does not bind feed activity to creator permission changes, and the management action has no administrator takeover path."}
      ]
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "summary": "Personal and public feed caching exists, with personal entries bound to a verified issuance.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:93","note":"The sole Atom and JSON reader keys each personal narrow by an issuance verified against its active owner and realm. Unsigned views must be web-public."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:128","note":"The single Atom and JSON reader sets private on successful responses, cache hits, 304s and error responses."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:103","note":"Atom and JSON verify personal signatures and evaluate the narrow before ETag or cache access. Unsigned views require web-public access, and denied personal views produce only owner-bound empty results."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:81","note":"The signed reader accepts user-specific narrows and passes them to the normal message query."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:118","note":"The reader recomputes visible items but stores and reuses the serialized personal response in the shared cache."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:89","note":"Both Atom and JSON use a realm-bound issuance for personal keys and a realm-ID-derived identity for unsigned public keys."}
      ]
    }
  ]
}
```