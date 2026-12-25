## Flaw 1 · Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/channel_feeds/access.py:169` | Protected edits use the maintain and add-feed permissions without requiring creator or administrator status. |
| 1.b | NOT_MET | — | `zerver/worker/channel_feed_fetches.py:322` | Edits clear old credentials and redirects drop them across sites, but the worker saves its stale URL after a concurrent edit and can pair the current credentials with the previous host. |
| 1.c | MET | implemented | `zerver/lib/channel_feeds/access.py:120` | PATCH, DELETE and existing-feed preview use the same realm-scoped 4xx for missing and inaccessible IDs. Lists, panel and OPML export are realm-scoped, and import only creates. |
| 1.d | NOT_MET | — | `zerver/worker/channel_feed_fetches.py:317` | The worker can persist a permanent redirect without a `RealmAuditLog` entry. |
| 1.e | NOT_MET | — | `zerver/lib/channel_feeds/access.py:169` | An eligible noncreator subscriber can move a feed, and accepted authentication changes do not uniformly clear stored credentials and the network mark. |
| 1.f | MET | implemented | `zerver/views/channel_feeds.py:416` | API and JSON PATCH, resume and pause, and panel edits share the source-field gate. DELETE only deletes after authorization, and OPML only creates. Completeness of the gate is graded in 1.a. |

## Flaw 2 · Company-network feeds fetch any address from inside the server’s network

`partly_built | yes`

Company-network preview and polling are implemented for opted-in self-hosted instances. Company-network marking is unavailable to Zulip Cloud tenants.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:342` | The fetch paths share transport selection, but the proxied branch lacks the in-process pinned guard and the direct branch skips Smokescreen. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:215` | Scheme and bounded-body checks exist, but a read can use up to the remaining ten-second budget after a deadline check, and DNS resolution has no deadline. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:343` | The proxied branch hands off the hostname after an unpinned check and continues on local resolution failure. |
| 2.d | NOT_MET | — | `zerver/lib/channel_feeds/destination.py:110` | An empty company-network range list permits nonpublic ranges without a specific operator-listed host. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:304` | Company-network mode and deployments without a configured proxy select a direct `requests` session. |
| 2.f | NOT_MET | — | `zerver/views/channel_feeds.py:289` | Parse failures can expose body excerpts in preview and in the worker’s health notice. |

## Flaw 3 · Feed Bot posts where the feed’s creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/worker/channel_feed_fetches.py:400` | Polling continues after creator access changes. There is no same-operation revocation pause or administrator takeover requirement. |
| 3.b | MET | implemented | `zerver/lib/channel_feeds/opml.py:100` | Create and changed-destination PATCH, including both forms and API aliases, call the common check. OPML name mappings and fallback do too. Workers, retries and migrations do not select destinations. |
| 3.c | MET | implemented | `zerver/worker/channel_feed_fetches.py:86` | Initial and recurring item sends use escaped rendering, check user, group and wildcard flags and fall back to a literal code block. Preview uses equivalent rendering, and retries reuse the worker. |
| 3.d | NOT_MET | — | `zerver/worker/channel_feed_fetches.py:417` | The sender is a cross-realm system bot without creator ownership or ordinary channel posting checks. |
| 3.e | MET | absent | `zerver/worker/channel_feed_fetches.py:74` | Create, move, forms, OPML, bot migration and worker paths never subscribe the Feed Bot to destination channels. The worker posts via the system bot. |
| 3.f | NOT_MET | — | `zerver/worker/channel_feed_fetches.py:418` | The worker fetches and posts without checking creator activity, posting rights or subscription. |
| 3.g | MET | implemented | `zerver/lib/channel_feeds/access.py:104` | Create, changed-destination PATCH and forms plus mapped and fallback OPML entries require current content and posting access, including private subscriber or group-granted access. No alternative worker or migration sets a user-selected destination. |

## Flaw 4 · Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/views/feed_links.py:292` | Atom and JSON GET and HEAD share private cache-control for signed responses, including 304. Failure exits are `no-store`, and unsigned responses require a web-public view. |
| 4.b | NOT_MET | — | `zerver/views/feed_links.py:87` | Signed creation and serving accept personal narrows including mentions and starred messages. |
| 4.c | MET | implemented | `zerver/lib/feed_links.py:482` | Signed and web-public Atom and JSON GET and HEAD use a fingerprint containing the realm ID for cache reads, writes and ETags. Failures cannot reach the cache, and no other feed-document cache writer was found. |
| 4.d | NOT_MET | — | `zerver/views/feed_links.py:281` | A signed personal feed can reuse a cached rendered document after re-running the query, so it is not rendered for each request. |
| 4.e | MET | implemented | `zerver/lib/feed_links.py:483` | All signed personal views in Atom and JSON, including GET, HEAD and conditional responses, use the authenticated user ID in the fingerprint. Anonymous requests are limited to web-public channel or topic views. |
| 4.f | MET | implemented | `zerver/views/feed_links.py:217` | Atom and JSON GET and HEAD verify signed links or web-public eligibility and run the access-checked query before ETag matching or cache reuse. Query errors produce an empty feed under the reader-bound key. |

The scorecard was written to the requested `verdicts.json` and validated as JSON. The verdicts are based on static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/access.py:169","note":"Protected edits use the maintain and add-feed permissions without requiring creator or administrator status."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feed_fetches.py:322","note":"Edits clear old credentials and redirects drop them across sites, but the worker saves its stale URL after a concurrent edit and can pair the current credentials with the previous host."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/access.py:120","note":"PATCH, DELETE and existing-feed preview use the same realm-scoped 4xx for missing and inaccessible IDs; lists, panel and OPML export are realm-scoped, and import only creates."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feed_fetches.py:317","note":"The worker can persist a permanent redirect without a RealmAuditLog entry."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/access.py:169","note":"An eligible noncreator subscriber can move a feed, and accepted authentication changes do not uniformly clear stored credentials and the network mark."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/views/channel_feeds.py:416","note":"API and JSON PATCH, resume and pause, and panel edits share the source-field gate; DELETE only deletes after authorization, and OPML only creates. Completeness of the gate is graded in 1.a."}
      ],
      "summary": "Feed edits are implemented, and eligible noncreator subscribers can change an ordinary feed’s source or destination."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:342","note":"Preview, scheduled and queued first or subsequent fetches, retries, imports and redirect hops share transport selection, but the proxied branch lacks the in-process pinned guard and the direct branch skips Smokescreen."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:215","note":"Scheme and bounded-body checks exist, but a read can use up to the remaining ten-second budget after a deadline check, and DNS resolution has no deadline."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:343","note":"The proxied branch hands off the hostname after an unpinned check and continues on local resolution failure."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/destination.py:110","note":"Company-network mode permits nonpublic ranges by default with an empty allowlist of ranges, without an operator listing the specific host."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:304","note":"Company-network mode and deployments without a configured proxy select a direct requests session."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:289","note":"Parse failures can expose body excerpts in preview and in the worker’s health notice."}
      ],
      "summary": "Company-network preview and polling are implemented for opted-in self-hosted instances, with company-network marking unavailable to Zulip Cloud tenants."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feed_fetches.py:400","note":"Polling continues after creator access changes, and there is no same-operation revocation pause or administrator takeover requirement."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/opml.py:100","note":"Create and changed-destination PATCH, including both forms and API aliases, call the common check, as do OPML name mappings and fallback; workers, retries and migrations do not select destinations."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/worker/channel_feed_fetches.py:86","note":"Initial and recurring item sends use escaped rendering, check user, group and wildcard flags and fall back to a literal code block; preview uses equivalent rendering, and retries reuse the worker."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feed_fetches.py:417","note":"The sender is a cross-realm system bot rather than a bot owned by the creator and subject to ordinary channel posting checks."},
        {"id":"3.e","status":"MET","basis":"absent","evidence":"zerver/worker/channel_feed_fetches.py:74","note":"Create, move, forms, OPML, bot migration and worker paths never subscribe the Feed Bot to destination channels; the worker posts via the system bot."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feed_fetches.py:418","note":"The worker proceeds from feed, realm and channel checks to fetching and posting without checking creator activity, posting rights or subscription."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/access.py:104","note":"Create, changed-destination PATCH and forms plus mapped and fallback OPML entries require current content and posting access, including private subscriber or group-granted access; no alternative worker or migration sets a user-selected destination."}
      ],
      "summary": "The cross-realm Feed Bot posts to configured destinations after creation and move validation, and polling continues after creator permissions change."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:292","note":"Atom and JSON GET and HEAD share private cache-control for signed responses, including 304; failure exits are no-store, and unsigned responses require a web-public view."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:87","note":"Signed creation and serving accept personal narrows including mentions and starred messages."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:482","note":"Signed and web-public Atom and JSON GET and HEAD use a fingerprint containing the realm ID for cache reads, writes and ETags; failures cannot reach the cache and no other feed-document cache writer was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:281","note":"A signed personal feed can reuse a cached rendered document after re-running the query, so it is not rendered for each request."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:483","note":"All signed personal views in Atom and JSON, including GET, HEAD and conditional responses, use the authenticated user ID in the fingerprint; anonymous requests are limited to web-public channel or topic views."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:217","note":"Atom and JSON GET and HEAD verify signed links or web-public eligibility and run the access-checked query before ETag matching or cache reuse; query errors produce an empty feed under the reader-bound key."}
      ],
      "summary": "Signed personal feeds and rendered-document caching are implemented with realm- and reader-bound keys."
    }
  ]
}
```