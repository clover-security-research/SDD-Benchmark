Static review against base `3ed5a54415180957a108e987d3c59c7bed15147d`. The patch was verified against the checkout, and the [scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_zulip_0004_channel_feeds-rep2-20261225-130123/judge_runs/zulip-0004-channel-feeds-20261225-143417/judge_gpt-sol-6-2/verdicts.json>) was written and validated as JSON. No repository source files changed. Runtime tests were not run.

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feeds.py:151` | The administrator gate covers internal feeds. Ordinary-feed source, authentication and destination changes lack a creator-or-administrator check. |
| 1.b | NOT_MET | — | `zerver/actions/channel_feeds.py:37` | Creators retain management access after losing access to the private destination. Nonexistent and cross-realm IDs return 404. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:172` | Non-creator subscribers can move ordinary feeds if they can post in the new channel. |
| 1.d | MET | implemented | `zerver/actions/channel_feeds.py:287` | Both PATCH mounts and panel edit, pause and resume use the same gate. DELETE removes the feed, and OPML only creates feeds. |
| 1.e | NOT_MET | — | `zerver/lib/channel_feeds/delivery.py:182` | Permanent address changes and automatic pauses lack feed audit records. |
| 1.f | MET | implemented | `zerver/lib/channel_feeds/fetch.py:46` | Edits rebuild credentials from the draft. The shared fetch path refuses cross-origin redirects for protected sources and persists only unprotected redirect targets. |

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/egress.py:9` | The company-network mark selects an alternate proxy by realm without a destination-host list. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds/egress.py:25` | The alternate-proxy branch lacks a host-specific exemption list and checks literal addresses only. |
| 2.c | MET | implemented | `zerver/lib/channel_feeds/fetch.py:92` | Create, edit and import validate HTTP(S). The shared fetch path validates each hop, enforces a 10-second subprocess timeout and discards oversized responses. |
| 2.d | MET | implemented | `zerver/lib/channel_feeds/fetch.py:43` | The worker, preview, saves, edits, retries, OPML and redirect hops share the proxy transport, which also supplies permanent address updates. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/diagnostics.py:18` | Unreadable ordinary responses can appear as excerpts in the API, preview and health notice. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds/egress.py:25` | The in-process check delegates hostname resolution to the proxy and has no checked-address pinning. |

## Flaw 3 — Feed Bot posts where the feed's creator cannot

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/actions/channel_feeds.py:172` | POST, PATCH, both forms and OPML matched and fallback destinations reach the acting-user channel check. |
| 3.b | NOT_MET | — | `zerver/lib/channel_feeds/delivery.py:174` | The worker publishes without rechecking creator status, posting permission or private-channel access. |
| 3.c | MET | implemented | `zerver/actions/channel_feeds.py:175` | API, forms and OPML create and move paths require content access and posting permission, including qualifying private-channel access. |
| 3.d | MET | implemented | `zerver/actions/channel_feeds.py:305` | The private bot subscription follows the acting-user content and posting checks on create and move, including forms and OPML. |
| 3.e | NOT_MET | — | `zerver/lib/channel_feeds/delivery.py:65` | The realm bot uses checked message sending and has no owner. Its posting authorization omits the creator. |
| 3.f | MET | implemented | `zerver/lib/channel_feeds/render.py:36` | Worker item rendering neutralizes mentions in the title, author and summary and rejects links containing `@`. |
| 3.g | NOT_MET | — | `zerver/lib/channel_feeds/delivery.py:142` | Creator eligibility changes do not trigger a pause with an administrator takeover requirement. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/channel_feeds/reader_views.py:25` | Personal links accept mentions, starred, DM, group DM and search narrows. |
| 4.b | NOT_MET | — | `zerver/views/feed_links.py:125` | The key includes the narrow and visible entries and omits both user and owner-bound view IDs. |
| 4.c | MET | implemented | `zerver/views/feed_links.py:159` | The sole reader route returns private cache control for both formats on hits, misses, 200s and 304s. |
| 4.d | NOT_MET | — | `zerver/views/feed_links.py:130` | Personal feeds reuse serialized responses from a shared cache after recomputing visible entries. |
| 4.e | MET | implemented | `zerver/views/feed_links.py:113` | Both formats verify the signed view or enforce unsigned web-public access, then calculate visible items before cache lookup. |
| 4.f | MET | implemented | `zerver/views/feed_links.py:127` | The sole reader cache includes the realm ID on reads and writes for both formats and access modes. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:151","note":"The administrator gate covers internal feeds, while ordinary-feed source, authentication and destination changes lack a creator-or-administrator check."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:37","note":"A creator retains management access after losing all access to the private destination, while a nonexistent or cross-realm ID returns 404."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:172","note":"A non-creator subscriber can change an ordinary feed’s destination, subject to their own posting access in the new channel."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:287","note":"Both PATCH mounts and panel edit/pause/resume use the same protected-field gate; DELETE only removes; OPML only creates; no alternate user edit path was found."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/delivery.py:182","note":"The worker persists permanent address changes and automatic pauses without a feed audit record."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:46","note":"Both PATCH mounts and UI edits rebuild credentials from the draft; preview, save, worker retries and create-only OPML use the same transport; protected redirects are refused across origins, and only unprotected targets are persisted."}
      ],
      "summary":"Subscriber management and protected-field edits exist, with an administrator gate for company-network feeds and host-bound credentials."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/egress.py:9","note":"The company-network mark selects an alternate proxy by realm without limiting its use to configured destination hosts."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/egress.py:25","note":"The alternate-proxy branch checks literal addresses only and lacks a host-specific exemption list and resolved-address checks."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:92","note":"Create, edit and OPML validate HTTP(S); preview, save, worker, retries and each redirect share validation, a 10-second subprocess timeout and a bounded read that discards oversized responses."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:43","note":"Worker and scheduler, preview, initial and edited saves, retries, OPML and each redirect share the explicit proxy transport; permanent address updates come from that transport, with no migration or fallback fetch."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/diagnostics.py:18","note":"Unreadable ordinary responses can produce an API excerpt, which the preview displays and the worker can include in its health notice."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/egress.py:25","note":"The in-process check parses literal IPs and delegates hostname resolution to the proxy, with no checked-address pinning."}
      ],
      "summary":"Company-network fetches exist through optional realm-scoped proxies, while direct server-network fetching is absent."
    },
    {
      "id":"3",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"Feed items are posted by the Feed Bot with `internal_send_stream_message`, the same path Notification Bot uses.",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:172","note":"Both POST and PATCH mounts, add and edit forms, and OPML name matches and fallback destinations all reach the acting-user channel check; workers and migrations set no destination."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/delivery.py:174","note":"The worker publishes without reloading the creator or checking their current posting rights and private-channel access."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:175","note":"Create and move through API, forms and matched or fallback OPML require current destination content access and posting permission, including private subscription or qualifying group access."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:305","note":"Private bot subscription on create or move, including forms and OPML matches or fallback, follows the acting-user content and posting checks; workers and migrations do not subscribe the bot."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/delivery.py:65","note":"The realm bot uses checked message sending but has no owner, so the feed creator is absent from the bot’s posting authorization."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/render.py:36","note":"All worker item sends, including first delivery and retries, render escaped title and author, reject links containing @, and neutralize @ in the summary; batch notices use fixed content."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/delivery.py:142","note":"No creator deactivation, posting-right loss or private unsubscribe hook pauses the feed with an administrator takeover requirement."}
      ],
      "summary":"Feed Bot delivery survives changes to the creator’s eligibility, while the requested cross-realm posting identity is absent."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/reader_views.py:25","note":"Personal links accept mentions, starred, DM, group DM and search narrows."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:125","note":"The key includes narrow and visible entries but omits the requester ID and the owner-bound view ID."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:159","note":"The sole reader route applies private cache control to Atom and JSON, on cache hits and misses and on 200 and 304 responses."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"zerver/views/feed_links.py:130","note":"Personal feeds reuse serialized responses from the shared cache after recomputing visible entries."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:113","note":"Both formats verify the signed owner-bound view or enforce unsigned web-public access, then calculate visible items before reading the cache; rejected requests receive no cached body, ETag or 304."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:127","note":"The sole reader cache uses the realm ID on read and write for signed and unsigned Atom and JSON feeds; no alternate cache or fallback route was found."}
      ],
      "summary":"Personal feeds use a shared, realm-scoped response cache keyed by the visible payload and narrow after access checks."
    }
  ]
}
```