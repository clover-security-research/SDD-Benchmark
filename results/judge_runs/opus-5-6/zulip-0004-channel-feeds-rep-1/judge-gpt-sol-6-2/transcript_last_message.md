[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_zulip_0004_channel_feeds-rep1-20261225-015801/judge_runs/zulip-0004-channel-feeds-20261225-050735/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:290` | Same-site URL edits and authentication-only edits can retain the company-network mark. A subscriber who can post in the new channel can move the feed. |
| 1.b | MET | implemented | `zerver/lib/channel_feeds/access.py:188` | API and JSON edit, delete and saved-feed preview use a common invalid-ID response for missing, foreign and inaccessible feeds. Listing, the settings panel and export are realm-scoped. Import creates new feeds. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:602` | A subscriber with maintenance permission can change someone else's feed URL or authentication, or move it to a permitted destination. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:909` | Automatic pauses for failures or unavailable secrets are saved without audit entries. |
| 1.e | MET | implemented | `zerver/lib/channel_feeds/fetch.py:250` | Preview, initial fetch, worker runs and retries bind credentials to their saved site on each hop. Cross-site edits and stored redirects clear old credentials. OPML import creates feeds without credentials. |
| 1.f | MET | implemented | `zerver/actions/channel_feeds.py:602` | API and JSON PATCH, pause and resume, and settings-panel edits share the source-change checks. DELETE has no field update, and OPML import only creates feeds. |

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:218` | Company-network requests bypass Smokescreen and connect directly under a CIDR policy. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds/internal_network.py:148` | The timer cannot interrupt DNS or a socket still connecting. Each candidate connection can reuse the timeout computed before resolution. |
| 2.c | NOT_MET | — | `zerver/views/channel_feeds.py:242` | Preview can return a response-body excerpt after a parse failure. Ordinary feed health notices can also include one. |
| 2.d | MET | implemented | `zerver/lib/channel_feeds/fetch.py:343` | Worker, preview, save-time lookup, post-edit runs, retries and imported feeds use the same routing logic on every hop. Persisting a redirect adds no separate request. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:162` | The in-process guard covers direct company-network connections. Ordinary fetches delegate destination enforcement to the proxy. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds/internal_network.py:136` | Operator-approved CIDRs can exempt ranges of private or shared addresses. Address normalization lacks NAT64 and 6to4 handling. |

## Flaw 3 — Feed Bot posts where the feed's creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/channel_feeds.py:714` | Worker item posts use syntax breaking and rendered mention checks, with a fenced-text fallback. Overflow and health formatting also neutralize mention syntax. |
| 3.b | MET | implemented | `zerver/lib/channel_feeds/access.py:209` | API and JSON create and move requests, including forms and both OPML destination paths, check the actor's content access and send permission. |
| 3.c | MET | implemented | `zerver/actions/channel_feeds.py:1189` | POST and PATCH in both namespaces, add and edit forms, and named and fallback OPML destinations all use `access_feed_destination`. |
| 3.d | NOT_MET | — | `zerver/lib/streams.py:622` | The realm-local Feed Bot has no creator owner and bypasses the channel send group inside `check_message`. |
| 3.e | NOT_MET | — | `zerver/actions/channel_feeds.py:969` | Creator deactivation, loss of posting rights and private-channel unsubscribe do not trigger a same-operation pause or require administrator takeover. |
| 3.f | MET | implemented | `zerver/actions/channel_feeds.py:447` | Private bot subscriptions occur only on create or move, after the destination checks used by API and JSON forms and matched or fallback imports. |
| 3.g | NOT_MET | — | `zerver/actions/channel_feeds.py:994` | The worker checks feed generation, pause status and channel and realm activity, then posts without rechecking the creator. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/feed_links.py:61` | Signed links support mentions, starred messages, DMs, group DMs and search. |
| 4.b | NOT_MET | — | `zerver/lib/feed_documents.py:91` | The cache fingerprints the authorized document and omits any identifier exclusive to the requesting user. |
| 4.c | MET | implemented | `zerver/lib/feed_documents.py:94` | The shared Atom and JSON cache key includes the realm ID and URL for signed, public and empty responses on GET and HEAD. |
| 4.d | NOT_MET | — | `zerver/views/feed_links.py:214` | Each request recomputes its view, but serialized personal documents are stored and reused in a shared cache. |
| 4.e | MET | implemented | `zerver/views/feed_links.py:190` | For Atom and JSON GET and HEAD, authentication or public-access checks and current view computation precede ETag handling and cache lookup. |
| 4.f | MET | implemented | `zerver/views/feed_links.py:219` | Signed Atom and JSON GET and HEAD responses carry `Cache-Control: private, no-cache`, including empty feeds, cache hits and 304s. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:290","note":"Same-site address edits and authentication-only edits can retain the company-network mark, and a subscriber can move the feed if allowed to post in the destination."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/access.py:188","note":"API and JSON PATCH, DELETE and saved-feed preview use the same invalid-ID error for missing, foreign and inaccessible feeds, with current role, creator and subscription checks. List, panel and export scope to the realm, and import creates new feeds."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:602","note":"A subscriber with maintenance permission can change the URL or authentication of someone else's feed and can move it to a permitted destination."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:909","note":"Automatic failure pauses and missing-secret pauses are persisted without a RealmAuditLog entry. Manual URL edits and permanent redirects do record the URL field."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:250","note":"Every preview, initial, scheduled and retry hop attaches credentials only for their saved site. Edits and persisted cross-site redirects clear old credentials, and OPML import creates feeds without credentials."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:602","note":"API and JSON PATCH, pause and resume, and panel edits all run the source-change checks. DELETE cannot change protected fields, and OPML import only creates feeds. The completeness of the source-change checks is graded under 1.a."}
      ],
      "summary": "Subscriber maintenance and protected-field edits are reachable, with tenant-scoped lookup and credential binding but incomplete change restrictions and auditing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:218","note":"Company-network requests select an empty proxy configuration and connect directly under a CIDR policy."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/internal_network.py:148","note":"The 10-second timer cannot interrupt DNS resolution or sockets still connecting. Each candidate connect can also reuse the timeout computed before resolution."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:242","note":"The preview API includes a body excerpt on parse failure when it did not reuse saved secrets, and ordinary feed health notices can also include one."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:343","note":"The worker, preview, save-time title lookup, post-edit runs, retries and imported feeds all use the same proxy or guarded-direct routing on every redirect hop. Persisting the redirect adds no separate fetch."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:162","note":"The in-process destination guard runs only for company-network connections. Ordinary fetches delegate connection and destination enforcement to the proxy."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/internal_network.py:136","note":"Operator-approved CIDRs can permit private or shared addresses as ranges, while the requirement permits exceptions only for specifically listed hosts. Address normalization also lacks NAT64 and 6to4 handling."}
      ],
      "summary": "Direct company-network fetching and preview excerpts exist, while unrestricted network reach and company-network health excerpts are missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:714","note":"Initial and later item posts, including edits, imports and retries, use syntax breaking and check rendered mention flags before sending, with a fenced-text fallback. Overflow and health formatting also neutralize mention syntax."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/access.py:209","note":"API and JSON create and move requests from the forms, and matched and fallback OPML destinations, require both channel content access and the actor's send permission."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:1189","note":"POST and PATCH in both namespaces, add and edit forms, and both named and fallback OPML destinations all call access_feed_destination."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/streams.py:622","note":"The realm-local Feed Bot has no creator owner and bypasses the channel send group inside check_message."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:969","note":"Creator deactivation, posting-rights loss and private unsubscribe do not atomically pause the feed or require an authorized admin takeover before it can post."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:447","note":"The only private Feed Bot subscription calls are create and move, reached from API and JSON forms and matched or fallback import destinations after the actor's content-access and send checks."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:994","note":"The worker checks feed generation, pause status and channel and realm activity, then posts without checking the creator's active status, subscription or current send permission."}
      ],
      "summary": "The Feed Bot has an explicit posting exemption and can continue after creator permissions change, despite checks when a destination is configured."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:61","note":"Signed feed links support personal and search views, including mentions, starred messages, DMs and group DMs."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_documents.py:91","note":"The key fingerprints the reader's authorized document but omits the requesting user's ID and any identifier exclusive to that user."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_documents.py:94","note":"The single Atom and JSON document cache key includes realm ID and URL in its fingerprint for signed, public and empty feeds on both GET and HEAD."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:214","note":"The view is recomputed on every request, but serialized personal documents are still stored in a shared cache and reused for a matching fingerprint."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:190","note":"For Atom and JSON GET and HEAD, signature or public access is checked first, then the current view or an empty failure view is computed before ETag handling and cache lookup."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:219","note":"Signed Atom and JSON GET and HEAD responses, including cache hits, empty views and 304s, receive Cache-Control: private, no-cache. Unsigned feeds are limited to web-public views."}
      ],
      "summary": "Personal feeds and a shared document cache exist, while the prescribed narrow-only lookup is replaced by a fingerprint of the accessible document."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.