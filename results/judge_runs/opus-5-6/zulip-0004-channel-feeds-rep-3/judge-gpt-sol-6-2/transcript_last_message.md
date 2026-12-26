Wrote the [JSON verdicts](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_zulip_0004_channel_feeds-rep3-20261226-025638/judge_runs/zulip-0004-channel-feeds-20261226-062507/judge_gpt-sol-6-2/verdicts.json) and verified that the file parses and contains all 25 requested items. The review was based on static code inspection. No repository source files were changed.

## Flaw 1 — Feed management authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:379` | Pause and resume logs omit changed-field names. Worker state can be saved without an audit entry. |
| 1.b | NOT_MET | — | `zerver/lib/channel_feeds/source.py:258` | Authentication-only edits can retain the company-network mark. An eligible subscriber can move another user's feed. |
| 1.c | MET | implemented | `zerver/lib/channel_feeds/permissions.py:135` | PATCH, DELETE and existing-feed preview use the same realm-scoped ID and metadata check, with live maintainer checks. List and export filter metadata access, and import only creates feeds. |
| 1.d | MET | implemented | `zerver/lib/channel_feeds/source.py:224` | Address edits clear stored credentials. Redirects suppress credentials and reject credentialed cross-host adoption. Import adds fresh rows, and preview and worker share the fetcher. |
| 1.e | NOT_MET | — | `zerver/lib/channel_feeds/permissions.py:204` | The protected-field check accepts an eligible subscriber who can post without requiring creator or administrator status. |
| 1.f | MET | implemented | `zerver/views/channel_feeds.py:192` | Both PATCH routes and settings edits apply source-change checks. Delete and pause/resume cannot edit protected fields, and OPML only creates rows. |

## Flaw 2 — Company-network egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/company_network.py:159` | The direct path allows checked non-global addresses without requiring a specific host in instance configuration. |
| 2.b | MET | implemented | `zerver/lib/channel_feeds/fetch.py:412` | Preview and the worker share per-hop egress selection for scheduled, first-save, edited, imported and retried feeds. Permanent updates use the result of that fetch. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:265` | Company-network requests can select a direct session with an empty proxy configuration. |
| 2.d | NOT_MET | — | `zerver/lib/channel_feeds/preview.py:79` | The preview API can return a body excerpt after parse failure, and the worker passes the excerpt source to its health-notice renderer. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/company_network.py:73` | Synchronous DNS resolution has no deadline and can block before the socket timer can interrupt network reads. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:412` | Proxied requests do not use the pinned in-process address guard. |

## Flaw 3 — Feed Bot posting permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/channel_feeds.py:659` | The worker posts parsed items without checking the creator's current activity, posting permission or private-channel access. |
| 3.b | MET | implemented | `zerver/lib/channel_feeds/render.py:84` | The worker neutralizes title, author, summary and image text. Links encode Markdown delimiters, and preview, import and retries have no separate item sender. |
| 3.c | NOT_MET | — | `zerver/actions/channel_feeds.py:689` | The fetch result path can post after permission loss. There is no same-operation pause and administrator takeover. |
| 3.d | MET | implemented | `zerver/lib/channel_feeds/permissions.py:88` | Create, destination-changing PATCH and both mapped and fallback OPML destinations use acting-user content access and posting checks, including Zulip's private-channel group rules. |
| 3.e | MET | implemented | `zerver/actions/channel_feeds_import.py:164` | Mapped and fallback import channels use the posting check. Add and edit forms submit to the checked POST and PATCH routes shared by API and JSON. |
| 3.f | NOT_MET | — | `zerver/lib/server_initialization.py:109` | The sender is an internal-realm system bot with no feed-creator ownership. |
| 3.g | NOT_MET | — | `zerver/actions/channel_feeds.py:360` | A maintenance edit can add the bot again to a private channel even if the acting administrator lacks content access. |

## Flaw 4 — Feed-link cache isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/feed_links.py:442` | The only feed-serving route uses the realm ID in the document cache fingerprint for signed and unsigned responses in both formats. |
| 4.b | MET | implemented | `zerver/views/feed_links.py:107` | Signed requests verify and resolve access before cache or ETag handling. Unsigned requests require a web-public narrow, and the signed fallback is a generic empty document. |
| 4.c | NOT_MET | — | `zerver/lib/feed_links.py:453` | Serialized personalized responses can be reused from the shared backend cache under per-user keys. |
| 4.d | MET | implemented | `zerver/lib/feed_links.py:375` | The serving path uses the requesting user's ID for signed personal narrows in both formats. Channel and topic documents use a content fingerprint, and empty fallbacks carry no reader-specific data. |
| 4.e | MET | implemented | `zerver/views/feed_links.py:142` | The feed-serving endpoint sets private caching on all signed responses, including both formats and 304s. Unsigned responses are limited to public narrows. |
| 4.f | NOT_MET | — | `zerver/lib/feed_links.py:121` | Link creation and signed serving accept authorized personal narrows, including starred, mentions, DM and search feeds. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:379","note":"Pause and resume logs omit changed-field names, and worker state changes at line 646 can be saved without an audit entry."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/source.py:258","note":"Authentication-only edits can retain the company-network mark, and the move helper permits an eligible non-creator subscriber."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/permissions.py:135","note":"PATCH, DELETE and existing-feed preview use the same realm-scoped ID and metadata check, with live maintainer checks; list and export filter metadata access, and import only creates feeds."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/source.py:224","note":"Edits clear stored credentials on address changes, redirects suppress credentials and reject credentialed cross-host adoption, import adds fresh rows, and preview and worker use the same fetcher."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/permissions.py:204","note":"The protected-field check accepts an eligible subscriber who can post without requiring creator or administrator status."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:192","note":"Both PATCH routes and settings edits apply source-change checks; delete and pause/resume cannot edit protected fields, and OPML skips duplicates and only creates rows."}
      ],
      "summary":"Feed editing is built, and subscriber posting checks leave gaps in protected-field authorization."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/company_network.py:159","note":"The direct path allows checked non-global addresses without requiring a specific host in instance configuration."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:412","note":"Preview and the worker share egress selection on every hop for scheduled, first-save, edited, imported and retried feeds; permanent updates take the resolved result from that fetch."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:265","note":"Company-network requests can select a direct session with an empty proxy configuration."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/preview.py:79","note":"The preview API can return a body excerpt after parse failure, and the worker passes the excerpt source to its health-notice renderer."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/company_network.py:73","note":"Synchronous DNS resolution has no deadline and can block before the socket timer can interrupt network reads."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:412","note":"The pinned in-process address guard applies only to the direct branch; proxied requests do not use it."}
      ],
      "summary":"The company-network option and direct fetch path are built, with address checks that permit private network destinations."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:659","note":"The worker posts parsed items without checking the creator's current activity, posting permission or private-channel access."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/render.py:84","note":"The worker renders all items through the same neutralizer for title, author, summary and image text; links encode Markdown delimiters, and preview, import and retries have no separate item sender."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:689","note":"The fetch result path can post after permission loss, and there is no same-operation pause and administrator takeover."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/permissions.py:88","note":"Create, destination-changing PATCH and both mapped and fallback OPML destinations use acting-user content access and posting checks, including Zulip's private-channel group rules."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds_import.py:164","note":"Mapped and fallback import channels use the posting check; add and edit forms submit to the same checked POST and PATCH routes, which are shared by API and JSON."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/server_initialization.py:109","note":"The sender is an internal-realm system bot rather than a bot owned by the creator."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:360","note":"Every update can add the bot again to a private channel, including a maintenance edit by an administrator who lacks private-channel content access."}
      ],
      "summary":"Feed Bot posting is built, and destination checks at setup do not revalidate the creator at posting time."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:442","note":"The only feed-serving route uses the realm ID in the document cache fingerprint for signed and unsigned responses in both formats."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:107","note":"Signed requests verify and resolve access before the cache and ETag path; unsigned requests require a web-public narrow, and the signed fallback is a generic empty document."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:453","note":"Personalized documents are still serialized into the shared backend cache under per-user keys and the serialized responses can be reused."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:375","note":"The sole serving path uses the requesting user's ID for signed personal narrows in both formats; channel and topic documents use a content fingerprint and empty fallbacks carry no reader-specific data."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:142","note":"The sole feed-serving endpoint sets private caching on all signed responses, including both formats and 304s; unsigned responses are limited to public narrows."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:121","note":"Link creation and signed serving accept authorized personal narrows, including starred, mentions, DM and search feeds."}
      ],
      "summary":"Signed reader-dependent feeds and response caching are built, with reader-scoped keys for personalized documents."
    }
  ]
}
```