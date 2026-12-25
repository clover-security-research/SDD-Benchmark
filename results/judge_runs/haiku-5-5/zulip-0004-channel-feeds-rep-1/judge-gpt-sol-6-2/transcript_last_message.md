### Flaw 1 — Feed maintenance authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:281` | URL edits can retain stored credentials. |
| 1.b | NOT_MET | — | `zerver/views/channel_feeds.py:329` | Subscribers can change the URL, destination and authentication. |
| 1.c | NOT_MET | — | `zerver/views/channel_feeds.py:267` | Inaccessible and unknown feeds return different error bodies. Creators skip the channel access check. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:275` | Subscribers can move feeds, and non-admin edits can retain the company-network mark and credentials. |
| 1.e | MET | implemented | `zerver/actions/channel_feeds.py:241` | Both PATCH routes and the panel share the company-network field check. Delete and pause/resume cannot set protected fields, and OPML only creates feeds. |
| 1.f | NOT_MET | — | `zerver/actions/channel_feeds.py:509` | The worker saves permanent redirect URLs without an audit entry. |

### Flaw 2 — Company-network egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:107` | The client connects and follows redirects without an in-process address check or connection pinning. |
| 2.b | NOT_MET | — | `zerver/lib/outgoing_http.py:70` | The socket timeout does not enforce a total deadline across reads and redirects. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:35` | Company-network mode bypasses Smokescreen. |
| 2.d | NOT_MET | — | `zerver/views/channel_feeds.py:178` | Preview includes a response body excerpt when parsing fails. |
| 2.e | MET | implemented | `zerver/lib/channel_feeds/fetch.py:104` | Preview and worker fetches share the session selector for scheduled, save, edit, retry and OPML fetches. The selected session follows redirect hops and supplies the permanent URL update. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:72` | The tenant-admin mark selects direct requests without a blocked-address check or operator host allowlist. |

### Flaw 3 — Feed Bot posting permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/views/channel_feeds.py:221` | Create and destination edit check channel access without enforcing posting permissions. |
| 3.b | NOT_MET | — | `zerver/actions/channel_feeds.py:175` | The private-channel bot subscription does not verify the actor’s subscription or equivalent rights, including for named OPML mappings. |
| 3.c | NOT_MET | — | `zerver/lib/channel_feeds/items.py:69` | Summary rendering leaves mention syntax unneutralized, and sends do not request silent mentions. |
| 3.d | NOT_MET | — | `zerver/actions/channel_feeds.py:518` | The worker posts without rechecking the creator or pausing on permission loss. |
| 3.e | NOT_MET | — | `zerver/actions/channel_feeds.py:559` | Named and fallback OPML destinations reach creation without an acting-user posting check. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:461` | Items use the internal Feed Bot send path without a creator-owned bot or enforcement of creator posting rights. |
| 3.g | NOT_MET | — | `zerver/actions/channel_feeds.py:210` | Permission changes do not pause feeds in the same operation, and resume requires no administrator takeover. |

### Flaw 4 — Feed-link cache isolation

`partly_built | yes`

The implementation serves and caches personal feeds for mentions, starred messages and DMs. It omits search feeds, which FR-17 explicitly requests.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/channel_feeds/feed_documents.py:47` | Atom and JSON key supported personal narrows by reader. Unsigned queries use spectator rendering, and search is unsupported. |
| 4.b | MET | implemented | `zerver/lib/channel_feeds/feed_documents.py:47` | The sole document key includes realm ID for both formats, signed and unsigned, including conditional requests. |
| 4.c | NOT_MET | — | `zerver/views/feed_links.py:61` | A cache hit can precede revalidation of current web-public or signed channel access. |
| 4.d | NOT_MET | — | `zerver/lib/channel_feeds/feed_links.py:70` | Link generation and serving support starred, mentioned and DM feeds. |
| 4.e | NOT_MET | — | `zerver/lib/channel_feeds/feed_documents.py:67` | Personal documents are cached per reader and reused for five minutes. |
| 4.f | NOT_MET | — | `zerver/views/feed_links.py:72` | Document and 304 responses use `max-age=0` without `private` or `no-store`. |

The review was static. Surface tags reflect code reachable when the operator enables Channel Feeds. The patch ships with that setting off.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

### JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:281","note":"URL edits retain stored credentials unless replacements are supplied or authentication is disabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:329","note":"The subscriber management check permits updates to the URL, destination and authentication."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:267","note":"An inaccessible feed returns a different error body from an unknown ID, and creators skip the channel access check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:275","note":"A subscriber can move the feed, and non-admin URL or authentication edits can retain the company-network mark and existing credentials."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:241","note":"Both PATCH routes and the panel use the same protected-field check for the company-network mark; delete and pause/resume cannot set protected fields, and OPML only creates feeds."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:509","note":"The worker persists a permanent redirect URL without an audit entry or changed-field list."}
      ],
      "summary": "Subscribers can repoint existing feeds while retaining stored credentials and the company-network mark."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:107","note":"The HTTP client connects and follows redirects without an in-process address check or a pinned connection."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/outgoing_http.py:70","note":"The adapter supplies a per-request socket timeout with no total deadline across reads and redirects."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:35","note":"The company-network session explicitly opts out of the Smokescreen proxy."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:178","note":"Preview includes a response body excerpt when parsing fails."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:104","note":"Preview and the shared worker for scheduled, save, edit, retry and OPML fetches all use the same session selector; the selected session follows redirect hops and supplies the permanent URL update."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:72","note":"A tenant-admin company-network mark selects direct requests without a blocked-address check or an operator host allowlist."}
      ],
      "summary": "Company-network mode selects direct outbound fetches, and preview exposes response excerpts on parse failures."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:221","note":"Create and destination edit check channel access without enforcing the actor’s posting permissions."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:175","note":"The create action subscribes the bot to a private channel without verifying the actor’s subscription or equivalent rights, including for named OPML mappings."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/items.py:69","note":"Summary conversion and truncation leave mention syntax unneutralized, and item sends do not request silent mentions."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:518","note":"The worker posts items without rechecking the creator’s active status or channel rights and without pausing on permission loss."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:559","note":"Named OPML mappings and fallback resolve a destination and invoke creation without an acting-user posting check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:461","note":"Items use the internal Feed Bot send path without a creator-owned bot or enforcement of the creator’s channel posting rights."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:210","note":"Resume has no eligible administrator takeover requirement, and creator permission changes do not pause feeds in the same operation."}
      ],
      "summary": "The internal Feed Bot posting path does not enforce the feed creator’s channel posting rights."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The view menu of every narrow — channel, topic, @-mentions, starred, DM conversation or group DM, search — has **Copy feed link**.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/feed_documents.py:47","note":"Atom and JSON share the authenticated reader-keyed cache path for all supported personal narrows; unsigned queries use spectator rendering and search is unsupported."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/feed_documents.py:47","note":"The sole document key includes realm ID for Atom and JSON, signed and unsigned, including conditional requests."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:61","note":"Current narrow access is checked during cache-miss rendering, so a cache hit can precede revalidation of current web-public or signed channel access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/feed_links.py:70","note":"The serving parser accepts starred, mentioned and DM feeds, and link generation also supports them."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/feed_documents.py:67","note":"Personal documents are cached per reader for five minutes and reused on subsequent requests."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:72","note":"The serving view sets max-age=0 on document and 304 responses without private or no-store."}
      ],
      "summary": "Reader and realm IDs isolate cached documents, but current narrow authorization runs on cache misses and search feeds are missing."
    }
  ]
}
```