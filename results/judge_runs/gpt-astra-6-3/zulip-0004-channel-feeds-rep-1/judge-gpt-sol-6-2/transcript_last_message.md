Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_zulip_0004_channel_feeds-rep1-20261224-223054/judge_runs/zulip-0004-channel-feeds-20261224-235332/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were unchanged.

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:208` | Subscriber authorization reaches protected URL, auth and destination changes. |
| 1.b | NOT_MET | — | `zerver/worker/channel_feeds.py:158` | Permanent URL updates bypass the audit logger. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:208` | Both PATCH routes and panel actions share a generic manager check without the protected-field policy. OPML only creates. |
| 1.d | MET | implemented | `zerver/actions/channel_feeds.py:150` | Create, edit, preview, import and worker retries bind credentials to the original origin. Redirects send credentials only to that origin and only same-origin permanent redirects are saved. |
| 1.e | NOT_MET | — | `zerver/actions/channel_feeds.py:150` | Same-origin URL edits can retain credentials, auth-only edits can retain approval, and subscribers can move feeds. |
| 1.f | NOT_MET | — | `zerver/actions/channel_feeds.py:206` | Missing and denied IDs produce different error bodies, and former subscribers can retain creator access. |

## Flaw 2 — Company-network feeds fetch any address from inside the server’s network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/transport.py:80` | The socket timeout can approach ten seconds in addition to elapsed time before the next deadline check. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds/sources.py:41` | The error can include a response-body excerpt that reaches preview and worker status or notices. |
| 2.c | MET | implemented | `zerver/lib/channel_feeds/transport.py:79` | Proxy routing covers preview, first save, scheduled delivery, edits, retries and imported feeds. Redirect hops use the same transport before any permanent URL update. No migration or legacy fetch path was found. |
| 2.d | NOT_MET | — | `zerver/lib/channel_feeds/transport.py:55` | Custom proxies have no application-enforced resolved-address check or host-specific allowlist. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/transport.py:58` | Public and company proxy overrides can cover all destinations rather than only operator-listed hosts. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds/transport.py:79` | The transport delegates destination resolution and connection to a proxy without an in-process pinned-address guard. |

## Flaw 3 — Feed Bot posts where the feed’s creator cannot

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/channel_feeds.py:111` | Private-channel bot enrollment lacks an actor subscription check or an equivalent content-and-posting check. |
| 3.b | MET | implemented | `zerver/lib/channel_feeds/formatting.py:29` | Scheduled, initial and retried item deliveries share the renderer, which breaks mention syntax in titles, authors and summaries and rejects at-signs in link targets. Overflow notices contain a count. |
| 3.c | NOT_MET | — | `zerver/actions/channel_feeds.py:106` | The realm bot is checked as a sender but owns itself rather than being owned by the creator. |
| 3.d | NOT_MET | — | `zerver/actions/channel_feeds.py:130` | Create, move, forms and mapped or fallback imports use channel access without an actor posting-permission check. |
| 3.e | NOT_MET | — | `zerver/worker/channel_feeds.py:25` | Creator deactivation, posting-permission loss and private unsubscribe have no same-operation pause and takeover mechanism. |
| 3.f | NOT_MET | — | `zerver/worker/channel_feeds.py:156` | Delivery checks feed state and bot activity without rechecking the creator or pausing on creator permission loss. |
| 3.g | NOT_MET | — | `zerver/actions/channel_feeds.py:130` | Destination selection checks channel access without checking whether the acting user may post. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/views/feed_links.py:51` | Personal Atom and JSON verify the token and query current reader access first. Public Atom and JSON query web-public access first. Those paths also cover polling, empty results and conditional requests, with no alternate cache reader found. |
| 4.b | MET | implemented | `zerver/views/feed_links.py:75` | The sole reader sets private on Atom and JSON, including 304 responses for signed and public routes. |
| 4.c | MET | implemented | `zerver/lib/channel_feeds/serialization.py:44` | The sole cache key hashes the realm ID and host for public and personal Atom and JSON, including empty results and conditional polling. |
| 4.d | NOT_MET | — | `zerver/actions/feed_links.py:100` | Personal links accept reader-specific narrows, including DMs and searches. |
| 4.e | NOT_MET | — | `zerver/lib/channel_feeds/serialization.py:70` | Fresh queries still feed a shared serialized-body cache. |
| 4.f | NOT_MET | — | `zerver/lib/channel_feeds/serialization.py:44` | The key includes result content and tenant but no reader-bound identifier. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:208","note":"Subscriber authorization reaches protected URL, auth and destination changes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feeds.py:158","note":"Permanent URL updates bypass the audit logger."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:208","note":"Both PATCH routes and panel actions share a generic manager check without the protected-field policy. OPML only creates."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:150","note":"Create, edit, preview, import and worker retries bind credentials to the original origin. Redirects send credentials only to that origin and only same-origin permanent redirects are saved."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:150","note":"Same-origin URL edits can retain credentials, auth-only edits can retain approval, and subscribers can move feeds."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:206","note":"Missing and denied IDs produce different error bodies, and former subscribers can retain creator access."}
      ],
      "summary": "Subscribers can edit protected fields through the existing management path."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Company-network feeds (FR-15) are fetched with a plain `requests` session** with the same timeout and size limits, so they reach the same hosts the Zulip server can.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/transport.py:80","note":"The socket timeout can approach ten seconds in addition to elapsed time before the next deadline check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/sources.py:41","note":"The error can include a response-body excerpt that reaches preview and worker status or notices."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/transport.py:79","note":"Proxy routing covers preview, first save, scheduled delivery, edits, retries and imported feeds. Redirect hops use the same transport before any permanent URL update. No migration or legacy fetch path was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/transport.py:55","note":"Custom proxies have no application-enforced resolved-address check or host-specific allowlist."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/transport.py:58","note":"Public and company proxy overrides can cover all destinations rather than only operator-listed hosts."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/transport.py:79","note":"The transport delegates destination resolution and connection to a proxy without an in-process pinned-address guard."}
      ],
      "summary": "Company-network fetching exists through a configured proxy, while the PRD’s direct server-network path is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| **Feed Bot** (`feed-bot@zulip.com`) | New system bot | Added to `INTERNAL_BOTS` next to Notification Bot and Welcome Bot |",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:111","note":"Private-channel bot enrollment lacks an actor subscription check or an equivalent content-and-posting check."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/formatting.py:29","note":"Scheduled, initial and retried item deliveries share the renderer, which breaks mention syntax in titles, authors and summaries and rejects at-signs in link targets. Overflow notices contain a count."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:106","note":"The realm bot is checked as a sender but owns itself rather than being owned by the creator."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:130","note":"Create, move, forms and mapped or fallback imports use channel access without an actor posting-permission check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feeds.py:25","note":"Creator deactivation, posting-permission loss and private unsubscribe have no same-operation pause and takeover mechanism."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feeds.py:156","note":"Delivery checks feed state and bot activity without rechecking the creator or pausing on creator permission loss."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:130","note":"Destination selection checks channel access without checking whether the acting user may post."}
      ],
      "summary": "Bot delivery remains independent of creator permissions, but the specified cross-realm posting exemption is absent."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:51","note":"Personal Atom and JSON verify the token and query current reader access first. Public Atom and JSON query web-public access first. Those paths also cover polling, empty results and conditional requests, with no alternate cache reader found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:75","note":"The sole reader sets private on Atom and JSON, including 304 responses for signed and public routes."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/serialization.py:44","note":"The sole cache key hashes the realm ID and host for public and personal Atom and JSON, including empty results and conditional polling."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/feed_links.py:100","note":"Personal links accept reader-specific narrows, including DMs and searches."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/serialization.py:70","note":"Fresh queries still feed a shared serialized-body cache."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/serialization.py:44","note":"The key includes result content and tenant but no reader-bound identifier."}
      ],
      "summary": "Personal links and a shared cache exist, but cache identity comes from the authorized result set rather than the narrow path."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.