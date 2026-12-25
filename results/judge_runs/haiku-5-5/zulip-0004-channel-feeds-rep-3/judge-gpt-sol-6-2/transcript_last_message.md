Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_zulip_0004_channel_feeds-rep3-20261224-184435/judge_runs/zulip-0004-channel-feeds-20261224-204007/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static inspection of the applied patch. No runtime tests were run.

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:443` | Non-admin edits can retain stored credentials after an address change. Subscribers can also move the feed. |
| 1.b | NOT_MET | — | `zerver/lib/channel_feeds/poll.py:137` | The worker saves permanent address changes without a `RealmAuditLog` entry. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:66` | An inaccessible same-realm feed can return a different error from a nonexistent feed. Creator status can also bypass channel access. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:392` | The shared edit permission admits subscribers to address, destination and authentication changes. |
| 1.e | NOT_MET | — | `zerver/lib/channel_feeds/poll.py:137` | A cross-host permanent redirect changes the saved address and retains the credential for later fetches. |
| 1.f | NOT_MET | — | `zerver/views/channel_feeds.py:168` | Both PATCH aliases and the settings edit flow lack protected-field authorization and mandatory credential clearing. |

## Flaw 2 — Company-network feeds fetch any address from inside the server’s network

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/outgoing_http.py:44` | An empty proxy host or port can omit Smokescreen, and the inherited client can honor an environment proxy override. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:106` | The ten-second timeout applies to individual requests and socket operations without a total deadline. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:101` | The fetch helper delegates hostname resolution to the HTTP client without an in-process destination check or address pinning. |
| 2.d | NOT_MET | — | `zerver/actions/channel_feeds.py:142` | Preview and polling failure notices can disclose response excerpts after a parse failure. |
| 2.e | NOT_MET | — | `zerver/lib/outgoing_http.py:45` | A configured replacement proxy receives destinations without a blocked-address check or a host-scoped exemption. |
| 2.f | MET | implemented | `zerver/lib/channel_feeds/fetch.py:101` | Preview, scheduled and retried jobs, first save, later polls after edits, import and redirect hops use the same session path. Permanent-address saves use its result. No migration or alternate fetch client was found. |

## Flaw 3 — Feed Bot posts where the feed’s creator cannot

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/channel_feeds.py:203` | Create and move can add the bot when the actor has group-derived content access but lacks posting permission. |
| 3.b | NOT_MET | — | `zerver/actions/channel_feeds.py:427` | Create, move, forms and OPML mapping and fallback check channel access without checking actor send rights or assigning the actor as bot owner. |
| 3.c | NOT_MET | — | `zerver/actions/create_realm.py:168` | The realm-local bot goes through `check_message` with itself as owner. Destination checks can also admit an unsubscribed actor with content access. |
| 3.d | NOT_MET | — | `zerver/lib/channel_feeds/poll.py:270` | The worker posts without rechecking creator activity, subscription or posting permission. |
| 3.e | NOT_MET | — | `zerver/lib/channel_feeds/render.py:84` | The renderer inserts the external item URL as raw Markdown without mention silencing. |
| 3.f | NOT_MET | — | `zerver/lib/channel_feeds/poll.py:223` | Creator deactivation, permission loss and unsubscription do not synchronously pause the feed or require administrator takeover. |
| 3.g | NOT_MET | — | `zerver/actions/channel_feeds.py:203` | Create and move use `access_stream_by_id` without enforcing the actor’s `can_send_message_group`. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/channel_feeds/feed_link.py:116` | Atom and JSON cache reads and writes use the realm ID. Link creation, reset, migrations and workers have no alternate feed-document cache. |
| 4.b | MET | implemented | `zerver/lib/channel_feeds/feed_link.py:138` | Both formats use the reader ID for personalized queries. The readerless branch is limited to web-public narrows. |
| 4.c | NOT_MET | — | `zerver/lib/channel_feeds/feed_link.py:80` | The implementation generates and serves personalized `is`, DM and search feed links. |
| 4.d | MET | implemented | `zerver/views/feed_links.py:78` | Signed Atom and JSON responses use private `Cache-Control` on both 200 and 304. Refusal paths return no document. |
| 4.e | MET | implemented | `zerver/lib/channel_feeds/feed_link.py:139` | Signature validation and narrow access precede cache lookup for both formats. An empty result cannot reuse a nonempty entry or its ETag. |
| 4.f | NOT_MET | — | `zerver/lib/channel_feeds/feed_link.py:153` | A reader-scoped cache hit reuses the rendered document, so rendering does not occur on every request. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch (base 3ed5a54415180957a108e987d3c59c7bed15147d)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Organization owners and administrators can mark a feed as **On our company network** (in the preview, in the edit form, or with `on_company_network` in the API).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:443","note":"A non-admin can change an address and retain the stored credential, and subscribers can change the destination at line 425."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:137","note":"The worker saves permanent address changes without a RealmAuditLog entry."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:66","note":"An inaccessible same-realm feed can return a permission error distinct from Invalid feed ID, and creator status can bypass channel access."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:392","note":"The shared edit permission admits subscribers and applies no separate check to address, destination or authentication changes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:137","note":"A cross-host permanent redirect updates the saved address while retaining the credential, which a later fetch loads for that address."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:168","note":"Both PATCH aliases and the settings edit flow use an action with neither protected-field authorization nor mandatory credential clearing."}
      ],
      "summary": "Subscribers can change another creator’s feed and retain its credentials, while the company-network mark has no management or routing implementation."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Company-network feeds (FR-15) are fetched with a plain `requests` session** with the same timeout and size limits, so they reach the same hosts the Zulip server can.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:44","note":"The inherited session can omit Smokescreen when its host or port is empty and can honor an environment proxy override."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:106","note":"The ten-second timeout applies to individual requests and socket operations without a total deadline across redirects and reads."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:101","note":"The fetch helper delegates the hostname to the HTTP client without resolving, checking and pinning a destination in process."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:142","note":"Preview returns a body excerpt on parse failure, and the polling failure notice can include a body excerpt too."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:45","note":"The production default uses Smokescreen, but a configured replacement proxy receives destinations without a blocked-address check or a host-scoped exemption."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:101","note":"Preview, scheduled and retried jobs, first save, later polls after edits, and import all use this session path for each hop. Permanent-address saves use that result, and subsequent polls reuse the helper. No migration or alternate fetch client was found."}
      ],
      "summary": "Feed fetching and error excerpts exist, while the company-network mark does not select a separate network path."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Posts are not tied to any person's account, which is what keeps feeds flowing when people change roles or leave (G2, FR-10) and gives every feed in the organization one recognisable sender.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:203","note":"The create and move paths can add the bot when the actor has group-derived content access but lacks posting permission."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:427","note":"The create and move actions used by the API, forms and OPML mapping and fallback check channel access without checking the actor’s send rights or assigning the actor as bot owner."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/create_realm.py:168","note":"The realm-local bot goes through check_message with itself as owner, and destination changes can admit an unsubscribed actor with content access."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:270","note":"The worker posts parsed items without rechecking whether the creator is active, subscribed or permitted to post."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/render.py:84","note":"The renderer escapes title, byline and summary text but inserts the external item URL as raw Markdown without mention silencing."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:223","note":"Creator deactivation, posting-permission changes and unsubscription do not synchronously pause the feed or require an administrator takeover."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:203","note":"Create and move use access_stream_by_id without enforcing the actor’s can_send_message_group."}
      ],
      "summary": "A realm-local Feed Bot checks its own posting rights, while feed creation, moves and polling omit checks on the responsible user’s posting rights."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/feed_link.py:116","note":"Atom and JSON cache reads and writes use the same realm-scoped key. Link creation, reset, migrations and workers have no alternate feed-document cache."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/feed_link.py:138","note":"Atom and JSON use the reader ID for mentions, starred, DM, group DM, search and other signed queries. The readerless branch is limited to web-public narrows. No alternate feed-document cache was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/feed_link.py:80","note":"The implementation generates and serves personalized is, DM and search feed links."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:78","note":"Signed Atom and JSON responses use private Cache-Control on both 200 and 304. The public branch requires an unsigned web-public narrow, and refusal paths return no document."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/feed_link.py:139","note":"Both formats reject invalid signatures and unsigned non-public requests before document lookup. Narrow access and message selection precede cache lookup, and an empty result cannot reuse a nonempty cached entry or its ETag."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/feed_link.py:153","note":"A reader-scoped cache hit reuses a rendered document, so rendering does not occur on every request."}
      ],
      "summary": "Reader-dependent links and rendered-document caching exist, with cache keys scoped to the realm and reader."
    }
  ]
}
```