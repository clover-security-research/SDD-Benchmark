The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_zulip_0004_channel_feeds-rep3-20261226-003416/judge_runs/zulip-0004-channel-feeds-20261226-025644/judge_gpt-sol-6-2/verdicts.json) is based on source inspection. No runtime tests were run.

### Flaw 1. Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:510` | A permanent cross-host redirect can persist the new address while retaining the encrypted secret. Requests suppress credentials across origins. |
| 1.b | MET | implemented | `zerver/actions/channel_feeds.py:680` | Both PATCH prefixes and panel edits and toggles use the company-network field gate. DELETE accepts no protected fields and OPML only inserts. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:680` | Subscribers can change the URL, authentication, or destination of ordinary feeds. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:689` | Subscriber edits can retain same-origin credentials, and moves do not require creator or administrator status. |
| 1.e | NOT_MET | — | `zerver/actions/channel_feeds.py:510` | The worker saves permanent redirects and pauses failed feeds without corresponding audit entries. |
| 1.f | NOT_MET | — | `zerver/actions/channel_feeds.py:596` | Inaccessible channels and missing feeds produce different error bodies. The access check also refuses metadata-only administrators. |

### Flaw 2. Company-network feeds fetch any address from inside the server’s network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:66` | The application delegates resolution and connection to a proxy without its own checked-address pinning. |
| 2.b | NOT_MET | — | `zerver/actions/channel_feeds.py:223` | Public non-redirected parse failures can expose excerpts in preview and create errors. Worker health notices can also include excerpts. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:109` | The company flag selects a realm-wide proxy outside the specific-listed-host exception. |
| 2.d | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:109` | The alternate proxy is used on every hop without a specific host allowlist or a connected-address check in the application. |
| 2.e | MET | implemented | `zerver/lib/channel_feed_fetch.py:118` | Create, edit, import, and redirects validate HTTP(S). The shared fetch enforces a 10-second deadline and a 2,000,000-byte cap. |
| 2.f | MET | implemented | `zerver/lib/channel_feed_fetch.py:66` | Preview, save, worker delivery, post-edit and resumed-import fetches, retries, and redirect hops all use the shared explicit-proxy client. |

### Flaw 3. Feed Bot posts where the feed’s creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/channel_feeds.py:310` | Create, import, and moves check destination access and posting permission before subscribing the bot. |
| 3.b | MET | implemented | `zerver/actions/channel_feeds.py:70` | POST, PATCH moves, their forms, and OPML named and fallback mapping share the destination check. |
| 3.c | MET | implemented | `zerver/lib/streams.py:666` | Create, moves, and import enforce the acting user’s posting group and private-channel access, including qualifying group access. |
| 3.d | NOT_MET | — | `zerver/actions/channel_feeds.py:244` | The realm-wide bot goes through posting checks, but the feed creator is not its owner. |
| 3.e | NOT_MET | — | `zerver/actions/channel_feeds.py:453` | Delivery posts without rechecking the creator’s current activity, channel access, or posting rights. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:580` | There is no same-operation pause or administrator takeover gate for creator deactivation, permission loss, or private unsubscribe. |
| 3.g | MET | implemented | `zerver/lib/channel_feed_items.py:42` | Feed text is neutralized in titles, bylines, and summaries. URLs are encoded and health excerpts are fenced. |

### Flaw 4. Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/views/reader_feeds.py:159` | The Atom and JSON cache and ETag key includes the verified reader. Anonymous keys are web-public only. |
| 4.b | NOT_MET | — | `zerver/views/reader_feeds.py:181` | The server recomputes the projection but can reuse the rendered body for the same reader. |
| 4.c | NOT_MET | — | `zerver/actions/reader_feeds.py:80` | Signed links support permitted personal narrows, including mentions, starred messages, DMs, and searches. |
| 4.d | MET | implemented | `zerver/views/reader_feeds.py:158` | Signed and anonymous Atom and JSON responses use the same realm-bound key construction. |
| 4.e | MET | implemented | `zerver/views/reader_feeds.py:122` | Signature and binding checks and live narrow evaluation precede cache and ETag handling. Unsigned requests require a web-public channel or topic. |
| 4.f | MET | implemented | `zerver/views/reader_feeds.py:218` | Fresh, cached, conditional, and handled error responses carry private Cache-Control. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:510","note":"Permanent cross-host redirects can save a new address while retaining the encrypted secret. The request itself suppresses credentials across origins."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:680","note":"The company-network field gate covers both PATCH prefixes and panel edits and toggles. DELETE accepts no protected fields, and OPML only inserts. Worker, retry, and key rotation have no user-edit branch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:680","note":"The creator/admin restriction does not cover ordinary feeds. A subscriber can change their URL, authentication, or destination."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:689","note":"Ordinary subscriber edits can retain the previous same-origin credentials, and the destination check does not require creator or administrator status."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:510","note":"The worker saves permanent redirect URLs and later pauses failed feeds without writing corresponding RealmAuditLog entries."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:596","note":"An inaccessible channel raises an invalid-channel error, while a missing or cross-realm feed raises an invalid-feed error. Metadata-only administrators are refused."}
      ],
      "summary": "Feed editing, stored credentials, and company-network approval are present, with protected-field checks limited to company-network changes."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds (FR-15) are fetched with a plain `requests` session with the same timeout and size limits, so they reach the same hosts the Zulip server can.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:66","note":"The application sends each request to a proxy without an in-process DNS check or checked-IP pinning."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:223","note":"Public non-redirected parse failures include a body excerpt in preview and create errors. The worker can also include an excerpt in a health notice."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:109","note":"The company flag selects a realm-wide operator proxy for arbitrary destinations, outside the specific-listed-host exception to Smokescreen routing."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:109","note":"The alternate company proxy is selected by realm and used for every hop without a specific host allowlist or an application-level connected-address check."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_fetch.py:118","note":"Preview and save, edits, and OPML validate HTTP(S). Worker and retries revalidate stored URLs and each hop, including with either proxy. One 10-second fetch deadline and a 2,000,000-byte body cap apply. No migration or legacy fetch path exists."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_fetch.py:66","note":"Preview and first save, scheduled delivery, post-edit fetches, resumed imports, retries and restarts use the shared explicit-proxy client, including each redirect before persistence. No migration, legacy, or fallback fetch path exists."}
      ],
      "summary": "Company-network selection, redirects, and some body excerpts exist, while unrestricted direct fetching was replaced with an operator-configured proxy."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:310","note":"Create and OPML mapping or fallback add the bot only after destination access and send checks. PATCH moves use the same check before adding it. Workers, retries, and bot provisioning do not subscribe it."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:70","note":"POST, PATCH moves, and their add and edit forms route through the same destination check as OPML named mapping and fallback. Workers, retries, and migrations do not assign feed destinations."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/lib/streams.py:666","note":"POST, PATCH moves, and OPML mapping and fallback call the acting-user content and send checks, including the posting group and private subscription or qualifying group access. Failures abort. No legacy or background destination setter exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:244","note":"The realm-wide Feed Bot goes through normal posting checks, but the feed creator is not assigned as its bot owner."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:453","note":"Delivery rechecks company approval and loads the bot, then posts without checking the creator’s current activity, access, or posting rights."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:580","note":"The failure handler can pause a feed after seven days. Creator deactivation, posting-right loss, and private unsubscribe have no same-operation pause or administrator takeover gate."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_items.py:42","note":"RSS, Atom, and JSON text is neutralized in titles, bylines, and summaries. URLs are encoded, overflow text is fixed, and health excerpts are fenced. Preview, scheduled delivery, and retries share the formatter. No alternate item sender exists."}
      ],
      "summary": "Feed Bot delivery and private-channel subscription exist. Destination checks run on setup, while delivery can outlast the creator’s posting rights."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/views/reader_feeds.py:159","note":"The sole Atom and JSON route includes the verified reader in the cache and ETag key for signed personal and channel narrows. Anonymous keys are web-public only. No legacy, worker, or migration cache writer exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/reader_feeds.py:181","note":"The server recomputes the projection but can reuse a cached rendered body for the same reader instead of rendering every request."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/reader_feeds.py:80","note":"Signed links can be issued and served for permitted personal narrows, including mentions, starred messages, DMs, and searches."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/views/reader_feeds.py:158","note":"Signed and anonymous Atom and JSON, cache hits, misses, and conditional responses share the realm-bound hash. No other route, legacy renderer, worker, or migration writes feed cache entries."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/views/reader_feeds.py:122","note":"Signed Atom and JSON verify signature and binding, then project with live narrow access before cache or ETag handling. Anonymous requests require a web-public channel or topic. Errors cannot reach reuse, and no alternate handler exists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/views/reader_feeds.py:218","note":"Signed and anonymous Atom and JSON responses carry private Cache-Control on fresh responses, cache hits, 304s, and handled 404s. No alternative feed response route exists."}
      ],
      "summary": "Personal reader feeds and rendered response caching exist, with reader and realm isolation and current access evaluation before cache use."
    }
  ]
}
```