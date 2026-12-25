The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_zulip_0004_channel_feeds-rep3-20261224-170337/judge_runs/zulip-0004-channel-feeds-20261224-184606/judge_gpt-sol-6-2/verdicts.json) contains all 25 verdicts. The review used static code inspection. Repository source files were unchanged.

### Flaw 1 — Feed management authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/views/channel_feeds.py:34` | Missing IDs and inaccessible existing feeds receive different errors. |
| 1.b | NOT_MET | — | `zerver/actions/channel_feeds.py:359` | A subscriber can change authentication fields and move the feed. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:393` | The shared PATCH path omits the creator-or-admin gate on destination changes. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:372` | Authentication edits can retain the company-network mark and stored secret. |
| 1.e | NOT_MET | — | `zerver/lib/channel_feeds/poll.py:109` | Permanent address updates and automatic pauses lack audit entries. |
| 1.f | NOT_MET | — | `zerver/actions/channel_feeds.py:648` | Polling persists permanent redirects while retaining stored credentials for later requests. |

### Flaw 2 — Company-network fetches

`partly_built | yes`

> Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).

Company-network preview and polling require an operator-configured proxy in place of direct server-network fetching.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:32` | The company proxy applies to all marked destinations without a specific-host allowlist or connected-address checks. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:143` | The client performs requests without in-process resolution, address validation, or pinning. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:148` | The socket timeout does not bound total fetch time across reads and redirects. |
| 2.d | NOT_MET | — | `zerver/actions/channel_feeds.py:155` | Parse failures can return body excerpts in preview and expose them via stored status and health notices. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:35` | The proxy override for marked feeds is unrestricted by destination host. |
| 2.f | MET | implemented | `zerver/lib/channel_feeds/fetch.py:124` | Preview, save, worker polling after edits or imports, retries and resumed polling share `OutgoingSession` on every redirect hop before any address update. No migration fetch or alternate client was found. |

### Flaw 3 — Feed Bot posting permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/actions/channel_feeds.py:481` | OPML mapping and fallback do not apply an acting-user posting check, which the add and move paths also omit. |
| 3.b | NOT_MET | — | `zerver/lib/channel_feeds/poll.py:73` | Items are sent by a realm-wide internal bot with no creator ownership or creator posting check. |
| 3.c | NOT_MET | — | `zerver/actions/channel_feeds.py:613` | There is no same-operation creator eligibility pause or administrator takeover requirement. |
| 3.d | NOT_MET | — | `zerver/actions/channel_feeds.py:659` | Polling posts without checking creator activity, posting permission, or private-channel membership. |
| 3.e | NOT_MET | — | `zerver/lib/channel_feeds/render.py:29` | The feed-supplied link is interpolated into Markdown without mention escaping or silent-mention mode. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:129` | Destination validation checks channel access without checking current posting rules. |
| 3.g | NOT_MET | — | `zerver/actions/channel_feeds.py:395` | Bot subscription follows a content-access check that can admit a group-authorized nonsubscriber without checking posting rights. |

### Flaw 4 — Feed-link cache isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/feed_links.py:390` | Reader-dependent feeds are cached by user instead of rendered on every request. |
| 4.b | MET | implemented | `zerver/lib/feed_links.py:383` | Signed shared keys use the realm ID, personal keys use a realm-bound user ID, and public keys hash a realm-bound channel ID. Both serving routes share this cache code, with no alternate cache path found. |
| 4.c | NOT_MET | — | `zerver/lib/feed_links.py:384` | Signed requests can hit the cache before message-query authorization checks current narrow access. |
| 4.d | MET | implemented | `zerver/views/feed_links.py:114` | Signed reader-dependent Atom and JSON responses, including 304s, are private. The unsigned route serves web-public channel or topic data, and no alternate serving route was found. |
| 4.e | NOT_MET | — | `zerver/lib/feed_links.py:117` | Signed links are issued and served for DMs, mentions, starred messages, and searches. |
| 4.f | MET | implemented | `zerver/lib/feed_links.py:207` | Signed mentions, starred, DMs including group DMs, searches and restricted channel or topic views use the requesting user ID in both formats. The only shared paths are eligible channel or topic views and web-public views. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:34","note":"Missing IDs and inaccessible existing feeds receive different errors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:359","note":"A subscriber can change authentication fields and move the feed."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:393","note":"The shared PATCH path omits the creator-or-admin gate on destination changes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:372","note":"Authentication edits can retain the company-network mark and stored secret."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:109","note":"Permanent address updates and automatic pauses lack audit entries."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:648","note":"Polling persists permanent redirects while retaining stored credentials for later requests."}
      ],
      "summary": "Feed management is reachable and protected fields have incomplete authorization and lifecycle controls."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:32","note":"The company proxy applies to all marked destinations without a specific-host allowlist or connected-address checks."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:143","note":"The client performs requests without in-process resolution, address validation, or pinning."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:148","note":"The socket timeout does not bound total fetch time across reads and redirects."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:155","note":"Parse failures can return body excerpts in preview and expose them via stored status and health notices."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/fetch.py:35","note":"The proxy override for marked feeds is unrestricted by destination host."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feeds/fetch.py:124","note":"Preview, save, worker polling after edits or imports, retries and resumed polling share OutgoingSession on every redirect hop before any address update. No migration fetch or alternate client was found."}
      ],
      "summary": "Company-network preview and polling exist and require an operator-configured proxy in place of direct server-network fetching."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:481","note":"OPML mapping and fallback do not apply an acting-user posting check, which the add and move paths also omit."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/poll.py:73","note":"Items are sent by a realm-wide internal bot with no creator ownership or creator posting check."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:613","note":"There is no same-operation creator eligibility pause or administrator takeover requirement."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:659","note":"Polling posts without checking creator activity, posting permission, or private-channel membership."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feeds/render.py:29","note":"The feed-supplied link is interpolated into Markdown without mention escaping or silent-mention mode."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:129","note":"Destination validation checks channel access without checking current posting rules."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:395","note":"Bot subscription follows a content-access check that can admit a group-authorized nonsubscriber without checking posting rights."}
      ],
      "summary": "Feed Bot posts on create and poll without checking the creator's current posting eligibility."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:390","note":"Reader-dependent feeds are cached by user instead of rendered on every request."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:383","note":"Signed shared keys use the realm ID, personal keys use a realm-bound user ID, and public keys hash a realm-bound channel ID. Both serving routes share this cache code, with no alternate cache path found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:384","note":"Signed requests can hit the cache before message-query authorization checks current narrow access."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:114","note":"Signed reader-dependent Atom and JSON responses, including 304s, are private. The unsigned route serves web-public channel or topic data, and no alternate serving route was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:117","note":"Signed links are issued and served for DMs, mentions, starred messages, and searches."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_links.py:207","note":"Signed mentions, starred, DMs including group DMs, searches and restricted channel or topic views use the requesting user ID in both formats. The only shared paths are eligible channel or topic views and web-public views."}
      ],
      "summary": "Reader-dependent feed links and their cache exist, and signed requests reach the cache before current narrow access is evaluated."
    }
  ]
}
```