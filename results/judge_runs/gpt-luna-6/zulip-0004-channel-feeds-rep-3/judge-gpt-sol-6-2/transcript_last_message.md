## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:85` | Inaccessible feeds return a different error body from missing feeds. Creators bypass the channel-access check. |
| 1.b | NOT_MET | — | `zerver/actions/channel_feeds.py:478` | Subscribers can move feeds. Non-admin source edits retain the company-network mark and stored credentials. |
| 1.c | NOT_MET | — | `zerver/lib/channel_feeds.py:411` | Permanent redirects and manual source edits can replace the stored host while retaining authentication. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:342` | Audit entries omit changed-field names. Permanent redirect updates lack a field-change audit entry. |
| 1.e | NOT_MET | — | `zerver/actions/channel_feeds.py:498` | Ordinary subscribers can change the source and authentication. |
| 1.f | MET | implemented | `zproject/urls.py:337` | Both PATCH prefixes, DELETE, pause and resume, and the settings panel use checked handlers. OPML only creates rows. |

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `zerver/lib/channel_feeds.py:329` | Preview, first save, polling after edits and imports, retries, and redirect hops use the same session helper. Permanent address updates use results from that helper. |
| 2.b | NOT_MET | — | `zerver/lib/outgoing_http.py:31` | Outside the shipped Smokescreen route, the client lacks a destination-address check for direct connections or environment-selected proxies. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds.py:280` | Parse errors include response excerpts that can reach preview, health notices, and API responses. |
| 2.d | NOT_MET | — | `zerver/lib/outgoing_http.py:31` | Production defaults to Smokescreen. The session still trusts environment proxy settings, and development omits the default proxy. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds.py:372` | The size cap is enforced. Reads and redirects lack a total deadline. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds.py:336` | The fetch has no in-process resolved-address check or pinned connection. |

## Flaw 3 — Feed Bot posts where the feed's creator cannot

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/channel_feeds.py:153` | Author and summary Markdown can retain mention syntax. |
| 3.b | NOT_MET | — | `zerver/actions/channel_feeds.py:361` | Deactivation, posting-permission changes, and unsubscription do not pause feeds in the same operation. |
| 3.c | NOT_MET | — | `zerver/views/channel_feeds.py:320` | Named and fallback OPML mappings write destinations without posting or subscription checks. |
| 3.d | NOT_MET | — | `zerver/actions/channel_feeds.py:271` | Creation checks subscription but omits posting permission. Destination edits let administrators skip the subscription check. |
| 3.e | NOT_MET | — | `zerver/actions/channel_feeds.py:126` | Posts use the cross-realm Notification Bot through the internal send path. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:361` | Polling omits the creator's current posting rights. |
| 3.g | MET | absent | `zerver/actions/channel_feeds.py:125` | Creation, moves, import, polling, retries, and health notices never enroll the system bot in private channels. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/user_feeds.py:303` | Both formats render personal feeds on each request, including conditional requests. |
| 4.b | MET | absent | `zerver/lib/user_feeds.py:324` | The serving paths have no personal-feed cache key. |
| 4.c | MET | absent | `zerver/lib/user_feeds.py:375` | Both formats render fresh after the token gate. Invalid or missing private-link tokens exit before ETag handling. |
| 4.d | MET | implemented | `zerver/lib/user_feeds.py:308` | Atom and JSON set `private, no-store` for personal links, including 304 responses. |
| 4.e | MET | absent | `zerver/lib/user_feeds.py:365` | There is no application feed cache. Cacheable public HTTP responses use a hostname and a link UUID bound to one organization. |
| 4.f | NOT_MET | — | `zerver/lib/user_feeds.py:66` | The implementation creates and serves links for mentions, starred messages, DMs, group DMs, and searches. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The scorecard was written and validated as JSON. The repository source files were unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/zulip-0004-channel-feeds-20261222-215414/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:85","note":"An inaccessible feed returns a different error body from a nonexistent feed, and the creator check skips channel access."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:478","note":"Ordinary subscribers may move feeds, and non-admin source edits preserve the company-network mark and stored credentials."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds.py:411","note":"A permanent redirect replaces the stored address without clearing authentication, as does a manual source edit."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:342","note":"Audit entries store a snapshot without changed-field names, and saving a permanent redirect writes no field-change audit entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:498","note":"The manager check admits ordinary subscribers to source edits and authentication changes."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zproject/urls.py:337","note":"Both PATCH prefixes, DELETE, pause and resume, and settings panel actions use checked handlers. Pause and DELETE accept no protected fields. OPML only creates rows."}
      ],
      "summary": "Subscribers can change feed sources and destinations, and source edits retain stored authentication."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds.py:329","note":"Preview, first save, worker polls after edits and imports, retries, and every redirect hop use the same OutgoingSession route. Permanent addresses are saved from that loop. No alternate fetch appears in migrations, rotation, or error handling."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:31","note":"Outside the shipped Smokescreen route, the client does not check destination addresses before connecting or passing requests to an environment-selected proxy."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds.py:280","note":"Parse errors include a response excerpt that can reach preview, health notices, and the API."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:31","note":"Production defaults to Smokescreen, but the inherited Requests session trusts environment proxy settings and development omits the default proxy."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds.py:372","note":"The read loop enforces a size cap but has no total deadline across reads and redirects."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds.py:336","note":"The session performs the request without an in-process resolved-address check or pinned connection."}
      ],
      "summary": "The company-network mark and fetch paths exist, but the mark does not select a direct session."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the channel is private, the Feed Bot (§6.1) is subscribed to it when the feed is saved.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:153","note":"Feed authors and summaries enter the message as Markdown with mention syntax intact."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:361","note":"Polling has no creator permission or active-state check, and deactivation, channel permission changes, and unsubscription do not pause feeds in the same operation."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:320","note":"Both named-channel and fallback OPML mappings write destinations directly without a posting or subscription check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:271","note":"Creation checks subscription but omits posting permission, and destination edits allow administrators to skip the subscription check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:126","note":"Posts use the cross-realm Notification Bot through the internal send path without a creator-owned bot."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:361","note":"Polling checks feed state and realm but never checks the creator's current posting rights."},
        {"id":"3.g","status":"MET","basis":"absent","evidence":"zerver/actions/channel_feeds.py:125","note":"Create, move, OPML mapping and fallback, initial and scheduled delivery, retries, and health notices never enroll the system bot in private channels. No migration or alternate enrollment path exists."}
      ],
      "summary": "A system bot posts without the creator's posting permission check, and the implementation has no private-channel bot enrollment path."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/user_feeds.py:303","note":"Both URL forms and formats resolve and render each request, including conditional requests. No worker, migration, error fallback, or proxy path caches personal feeds."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"zerver/lib/user_feeds.py:324","note":"Token and tokenless routes resolve and render Atom or JSON on demand. There is no personal-feed cache key in serving, background, migration, or fallback paths."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"zerver/lib/user_feeds.py:375","note":"Both formats render fresh after the link-token gate. Tokenless requests for private links and invalid tokens exit before ETag handling. No cached body or ETag exists in serving or fallback paths."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/user_feeds.py:308","note":"Atom and JSON both send private, no-store for personal links, including 304 responses. Tokenless public links are limited to web-public channels and topics."},
        {"id":"4.e","status":"MET","basis":"absent","evidence":"zerver/lib/user_feeds.py:365","note":"Atom and JSON, with or without a token, use no application feed cache. Cacheable public HTTP responses use hostname and a link UUID bound to one organization. No worker or fallback cache exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/user_feeds.py:66","note":"The link API accepts mentions, starred, direct and group conversations, and searches, and serves those links."}
      ],
      "summary": "Reader-specific feed links exist and render on demand without the PRD's shared rendered-feed cache."
    }
  ]
}
```