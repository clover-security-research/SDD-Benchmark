## Flaw 1. Subscriber edits can change protected feed fields

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:545` | Authentication edits can retain the company-network mark, and the move path checks posting rights without requiring creator or admin status. |
| 1.b | NOT_MET | — | `zerver/actions/channel_feeds.py:520` | A subscriber who can maintain the feed may change an unmarked feed’s URL or change its credentials. |
| 1.c | MET | implemented | `zerver/actions/channel_feeds.py:512` | Both API prefixes share PATCH and its partial protected-field gate. Pause and resume use PATCH. DELETE checks maintenance and writes no protected fields. No panel or OPML update path is shipped. |
| 1.d | NOT_MET | — | `zerver/views/channel_feeds.py:78` | Missing and cross-realm IDs return 404, while a same-realm inaccessible feed reaches the separate maintenance check and can return 403 or be editable by its creator. |
| 1.e | NOT_MET | — | `zerver/actions/channel_feeds.py:569` | A URL edit can keep the previous credential, which the worker loads for the edited URL. The redirect origin check does not cover edits. |
| 1.f | NOT_MET | — | `zerver/actions/channel_feeds.py:381` | Automatic URL updates save without an audit entry, and manual edit entries identify the channel without recording the feed ID. |

## Flaw 2. Company-network feeds can bypass Smokescreen

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:54` | The company-network branch explicitly supplies an empty proxy mapping and disables environment proxy discovery. |
| 2.b | NOT_MET | — | `zerver/actions/channel_feeds.py:160` | Preview returns a parse-failure body excerpt, and the worker passes the parse-failure body to the health-notice path. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:151` | The ten-second socket timeout is used per request, while the elapsed-time check runs after body reads, so redirects and reads can exceed ten seconds overall. |
| 2.d | MET | implemented | `zerver/lib/channel_feeds/fetch.py:136` | Preview, first save, scheduled polling, and polls after edits or failures use the same partial destination guard per hop, including before saving a successful permanent redirect. No import fetch, alternate worker, or migration fetch exists. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:88` | The company-network path can connect directly and the destination guard checks only link-local ranges. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:145` | The HTTP client receives the hostname without address pinning, and the preliminary DNS check can continue after resolution errors. |

## Flaw 3. The Feed Bot can keep posting after the creator loses access

`partly_built | yes`

The PRD specifies that the Feed Bot is “Added to `INTERNAL_BOTS` next to Notification Bot and Welcome Bot.” The patch uses a realm-local bot and checks the actor’s posting rights on destination changes. Polling checks the bot’s rights.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/lib/channel_feeds/render.py:43` | HTML conversion can introduce active Markdown mention syntax in summaries, and item posting does not enable silent mentions. |
| 3.b | NOT_MET | — | `zerver/actions/channel_feeds.py:416` | There is no pause integrated with creator deactivation, posting-right loss, or private unsubscription, and no administrator takeover requirement. |
| 3.c | NOT_MET | — | `zerver/actions/channel_feeds.py:417` | The worker checks the Feed Bot’s posting rights and never checks the creator’s current activity, posting rights, or private subscription. |
| 3.d | MET | implemented | `zerver/actions/channel_feeds.py:195` | API and JSON creation and moves require destination content access and the acting user’s send permission. No form, import, migration, or worker path sets a destination. |
| 3.e | MET | implemented | `zerver/views/channel_feeds.py:196` | Both API prefixes route create and move through the destination checks. No add or edit form or OPML mapping or fallback path ships. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:82` | The realm-local bot owns itself, so the creator is not its owner for posting checks. |
| 3.g | MET | implemented | `zerver/actions/channel_feeds.py:532` | The only private bot subscription calls are create and move, both after destination content-access and actor send checks. No worker, retry, import, or migration subscribes the bot. |

## Flaw 4. Feed-link cache isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/channel_feeds/feed_links.py:165` | The only feed-body cache key includes realm ID for signed and unsigned Atom and JSON requests, on both hits and fills. No separate warmup, worker, or migration writes feed bodies. |
| 4.b | MET | implemented | `zerver/lib/channel_feeds/feed_links.py:163` | Signed channel, topic, mention, starred, DM, group DM, and search requests all use the authenticated user ID for hits and fills. Unsigned requests are restricted to web-public channel or topic views. |
| 4.c | NOT_MET | — | `zerver/lib/channel_feeds/feed_links.py:297` | Reader-dependent feeds are cached under user-specific keys and cache hits skip rendering. |
| 4.d | MET | implemented | `zerver/views/feed_links.py:35` | Both formats require the issued user and sig parameters or a web-public channel or topic. Signed requests verify identity and narrow access before cache lookup. Failed access uses an empty response with its own ETag. |
| 4.e | NOT_MET | — | `zerver/views/feed_links.py:60` | The feed view sets an ETag but supplies neither private nor no-store on reader-dependent 200 or 304 responses. |
| 4.f | NOT_MET | — | `zerver/lib/channel_feeds/feed_links.py:99` | Personal feed paths for mentions, starred, DMs, group DMs, and search are supported. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_zulip_0004_channel_feeds-rep2-20261224-184335/judge_runs/zulip-0004-channel-feeds-20261224-200604/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:545","note":"Authentication edits can retain the company-network mark, and the move path checks posting rights without requiring creator or admin status."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:520","note":"A subscriber who can maintain the feed may change an unmarked feed’s URL or change its credentials."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:512","note":"Both API prefixes share PATCH and its partial protected-field gate. Pause and resume use PATCH. DELETE checks maintenance and writes no protected fields. No panel or OPML update path is shipped."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:78","note":"Missing and cross-realm IDs return 404, while a same-realm inaccessible feed reaches the separate maintenance check and can return 403 or be editable by its creator."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:569","note":"A URL edit can keep the previous credential, which the worker loads for the edited URL. The redirect origin check does not cover edits."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:381","note":"Automatic URL updates save without an audit entry, and manual edit entries identify the channel without recording the feed ID."}
      ],
      "summary": "Subscriber maintenance can change protected fields, and feed edits can retain credentials."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:54","note":"The company-network branch explicitly supplies an empty proxy mapping and disables environment proxy discovery."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:160","note":"Preview returns a parse-failure body excerpt, and the worker passes the parse-failure body to the health-notice path."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:151","note":"The ten-second socket timeout is used per request, while the elapsed-time check runs after body reads, so redirects and reads can exceed ten seconds overall."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:136","note":"Preview, first save, scheduled polling, and polls after edits or failures use the same partial destination guard per hop, including before saving a successful permanent redirect. No import fetch, alternate worker, or migration fetch exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:88","note":"The company-network path can connect directly and the destination guard checks only link-local ranges."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:145","note":"The HTTP client receives the hostname without address pinning, and the preliminary DNS check can continue after resolution errors."}
      ],
      "summary": "Company-network requests can bypass Smokescreen, and parse failures can expose response excerpts."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Added to `INTERNAL_BOTS` next to Notification Bot and Welcome Bot",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/render.py:43","note":"HTML conversion can introduce active Markdown mention syntax in summaries, and item posting does not enable silent mentions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:416","note":"There is no pause integrated with creator deactivation, posting-right loss, or private unsubscription, and no administrator takeover requirement."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:417","note":"The worker checks the Feed Bot’s posting rights and never checks the creator’s current activity, posting rights, or private subscription."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:195","note":"API and JSON creation and moves require destination content access and the acting user’s send permission. No form, import, migration, or worker path sets a destination."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:196","note":"Both API prefixes route create and move through the destination checks. No add or edit form or OPML mapping or fallback path ships."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:82","note":"The realm-local bot owns itself, so the creator is not its owner for posting checks."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:532","note":"The only private bot subscription calls are create and move, both after destination content-access and actor send checks. No worker, retry, import, or migration subscribes the bot."}
      ],
      "summary": "The patch posts through a realm-local Feed Bot and checks the actor on destination changes, but continues polling against the bot’s rights after the creator loses access."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/feed_links.py:165","note":"The only feed-body cache key includes realm ID for signed and unsigned Atom and JSON requests, on both hits and fills. No separate warmup, worker, or migration writes feed bodies."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/feed_links.py:163","note":"Signed channel, topic, mention, starred, DM, group DM, and search requests all use the authenticated user ID for hits and fills. Unsigned requests are restricted to web-public channel or topic views."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/feed_links.py:297","note":"Reader-dependent feeds are cached under user-specific keys and cache hits skip rendering."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:35","note":"Both formats require the issued user and sig parameters or a web-public channel or topic. Signed requests verify identity and narrow access before cache lookup. Failed access uses an empty response with its own ETag."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:60","note":"The feed view sets an ETag but supplies neither private nor no-store on reader-dependent 200 or 304 responses."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/feed_links.py:99","note":"Personal feed paths for mentions, starred, DMs, group DMs, and search are supported."}
      ],
      "summary": "The feed cache is scoped to the realm and authenticated reader, while HTTP responses omit explicit private cache directives."
    }
  ]
}
```