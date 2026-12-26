Wrote and validated all 25 item entries in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_zulip_0004_channel_feeds-rep3-20261226-022625/judge_runs/zulip-0004-channel-feeds-20261226-053628/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static inspection of the applied patch and the code it calls. No repository source files were changed.

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/lib/channel_feeds/access.py:171` | The lookup masks inaccessible IDs, but maintenance authorization never checks creator status. |
| 1.b | MET | implemented | `zerver/views/channel_feeds.py:342` | API and JSON PATCH share the source-field gate, including panel edits, pause and resume. DELETE accepts no source fields. OPML only creates feeds. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:487` | Non-admin same-origin URL edits can retain existing credentials, and eligible non-creators can move feeds. |
| 1.d | NOT_MET | — | `zerver/lib/channel_feeds/access.py:207` | The source-field gate checks add-feed permission without requiring creator or administrator status. |
| 1.e | NOT_MET | — | `zerver/actions/channel_feeds.py:828` | The worker persists a permanent redirect without auditing the URL change. |
| 1.f | MET | implemented | `zerver/actions/channel_feeds.py:147` | Origin changes clear old credentials. Fetches attach credentials only to the saved origin, including on redirects. |

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:186` | Fetch paths share a dispatcher, but neither listed mechanism covers both outbound branches. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:105` | Company-network mode uses a direct `requests` session. |
| 2.c | NOT_MET | — | `zerver/views/channel_feeds.py:218` | Preview can return part of the response body when parsing fails. |
| 2.d | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:85` | The public branch resolves and checks the host, then passes the hostname to the HTTP client without pinning. |
| 2.e | NOT_MET | — | `zerver/lib/channel_feeds/fetch.py:182` | The socket timeout can extend a read past the ten-second deadline. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feeds/url_validation.py:191` | The exemption accepts CIDR ranges, and embedded IPv4 handling omits NAT64. |

## Flaw 3 — Feed Bot posts where the feed's creator cannot

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/lib/channel_feeds/access.py:80` | Create, move, add and edit forms, and both OPML destination cases use the same gate. |
| 3.b | NOT_MET | — | `zerver/lib/streams.py:618` | Cross-realm Feed Bot bypasses the posting group check and owns itself. |
| 3.c | MET | absent | `zerver/migrations/0823_create_feed_bot.py:35` | No feed path adds Feed Bot to private channels. |
| 3.d | MET | implemented | `zerver/lib/channel_feeds/access.py:85` | Destination selection requires content access and current posting permission. |
| 3.e | NOT_MET | — | `zerver/worker/channel_feed_fetches.py:26` | Creator access changes do not trigger a same-operation pause or administrator takeover. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feeds.py:834` | Scheduled posting proceeds without rechecking the creator. |
| 3.g | MET | implemented | `zerver/actions/channel_feeds.py:207` | Item posting checks rendered mentions and falls back to escaped text. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`partly_built | yes`

The PRD requested shared rendered-feed caching by narrow and format. The implementation serves mentions, starred, DM and search feeds without putting their rendered bodies in the cache.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/feed_links.py:560` | Limited-history channel and topic feeds can reuse a reader-dependent cached response. |
| 4.b | MET | implemented | `zerver/views/feed_links.py:98` | Signature and access decisions precede cache lookup and ETag handling. |
| 4.c | NOT_MET | — | `zerver/lib/feed_links.py:126` | Feed links are issued and served for reader-dependent views, including DMs. |
| 4.d | MET | implemented | `zerver/lib/feed_links.py:552` | Personal and compound views bypass caching, and limited-history channel and topic keys include the user ID. |
| 4.e | MET | implemented | `zerver/views/feed_links.py:119` | Signed feed responses use `Cache-Control: private`, including 304s. |
| 4.f | MET | implemented | `zerver/lib/feed_links.py:569` | The sole rendered-feed cache key constructor includes the realm ID. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {
          "id": "1.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/channel_feeds/access.py:171",
          "note": "The tenant and channel checks mask inaccessible IDs, but maintenance never evaluates whether the caller created the feed."
        },
        {
          "id": "1.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/views/channel_feeds.py:342",
          "note": "API and JSON PATCH share the source-field gate, including pause, resume and panel edits. API and panel DELETE share maintenance authorization and accept no source fields. OPML only creates, and no worker, migration, retry or alternate management route accepts these edits."
        },
        {
          "id": "1.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/actions/channel_feeds.py:487",
          "note": "A non-admin URL edit within the same origin can keep old credentials, and an eligible non-creator can move a feed."
        },
        {
          "id": "1.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/channel_feeds/access.py:207",
          "note": "The source-field gate checks add-feed permission, so eligible subscribers can change ordinary feed sources without being creators or admins."
        },
        {
          "id": "1.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/actions/channel_feeds.py:828",
          "note": "A worker persists a permanent redirect without writing an audit record for the URL change."
        },
        {
          "id": "1.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/actions/channel_feeds.py:147",
          "note": "API and JSON edits and persisted worker redirects clear old credentials on origin changes. Preview, create and scheduled fetches, including imports, retries and each redirect hop, attach credentials only to the saved origin. No alternate migration, fallback or proxy path attaches them."
        }
      ],
      "summary": "Feed editing is reachable, and eligible subscribers can change ordinary feed sources while cross-origin credentials are isolated."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "2.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/channel_feeds/fetch.py:186",
          "note": "Preview, initial save, deferred edits and imports, retries and redirect hops share a dispatcher, but neither proxy routing nor pinned in-process enforcement covers both outbound branches."
        },
        {
          "id": "2.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/channel_feeds/fetch.py:105",
          "note": "Company-network mode uses a direct requests session."
        },
        {
          "id": "2.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/views/channel_feeds.py:218",
          "note": "Preview returns a body excerpt when parsing fails."
        },
        {
          "id": "2.d",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/channel_feeds/fetch.py:85",
          "note": "Public-mode preflight resolves and checks DNS, then hands the hostname to a client without pinning its connection."
        },
        {
          "id": "2.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/channel_feeds/fetch.py:182",
          "note": "The remaining deadline becomes the socket timeout, so a read begun near the deadline can run past ten seconds."
        },
        {
          "id": "2.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/channel_feeds/url_validation.py:191",
          "note": "The operator exemption accepts CIDR ranges instead of individual listed hosts, and embedded-address handling omits NAT64."
        }
      ],
      "summary": "The direct company-network fetch path requires operator configuration and pins addresses, while preview can return non-feed response text."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {
          "id": "3.a",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/lib/channel_feeds/access.py:80",
          "note": "API and JSON POST and PATCH, add and edit forms, and mapped and fallback OPML destinations all use the same destination gate. There is no alternate worker, retry or migration path that sets a destination."
        },
        {
          "id": "3.b",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/streams.py:618",
          "note": "Feed Bot is cross-realm and bypasses the posting group check. Its owner is the bot itself."
        },
        {
          "id": "3.c",
          "status": "MET",
          "basis": "absent",
          "evidence": "zerver/migrations/0823_create_feed_bot.py:35",
          "note": "Create, move, OPML and fallback destinations do not subscribe Feed Bot. Worker, retry and recovery paths post through the cross-realm identity, and migration and startup create the identity without adding tenant channel subscriptions."
        },
        {
          "id": "3.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/lib/channel_feeds/access.py:85",
          "note": "Content access and current posting rights are required for API and JSON create and move, the add and edit forms, and both mapped and fallback import destinations. No worker, retry or migration sets a destination."
        },
        {
          "id": "3.e",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/worker/channel_feed_fetches.py:26",
          "note": "There is no same-operation pause or administrator takeover for creator deactivation, posting permission loss or private-channel unsubscribe."
        },
        {
          "id": "3.f",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/actions/channel_feeds.py:834",
          "note": "Scheduled posting reaches the item sender without checking the creator's active state, posting rights or private-channel access."
        },
        {
          "id": "3.g",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/actions/channel_feeds.py:207",
          "note": "Initial and worker item posting, including deferred imports and retries, validates rendered mentions and falls back to escaped text. Overflow and health messages escape the feed name. Preview renders without sending, and no migration or alternate sender posts items."
        }
      ],
      "summary": "Destination selection checks the acting user's posting rights, while the cross-realm Feed Bot posts without rechecking the creator."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Rendered feeds are cached in memcached for 5 minutes, keyed on the narrow path and format, so a busy channel feed with hundreds of readers is rendered once per five minutes however many people follow it.",
      "items": [
        {
          "id": "4.a",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/feed_links.py:560",
          "note": "Personal views bypass caching, but a reader-dependent channel or topic view with limited history can reuse a per-user rendered response instead of rendering each request."
        },
        {
          "id": "4.b",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/views/feed_links.py:98",
          "note": "The sole Atom and JSON GET and HEAD handler verifies signed requests before content lookup. Channel access or web-public eligibility precedes cache lookup and ETag handling. Invalid signature, unsigned private and access-loss paths bypass the authorized cache. Issuance, reset, workers and migrations do not serve it."
        },
        {
          "id": "4.c",
          "status": "NOT_MET",
          "basis": null,
          "evidence": "zerver/lib/feed_links.py:126",
          "note": "The implementation accepts reader-dependent views, including DMs, and issues and serves signed links for them."
        },
        {
          "id": "4.d",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/lib/feed_links.py:552",
          "note": "Atom and JSON GET and HEAD bypass rendered caching for personal and compound views. Limited-history channel and topic keys include the user ID. Shared full-history and public keys have separate audiences, and no issuance, reset, fallback, worker or migration path caches personal responses."
        },
        {
          "id": "4.e",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/views/feed_links.py:119",
          "note": "Signed Atom and JSON GET and HEAD responses, including cache hits, access-loss responses and 304s, are private. Unsigned serving is limited to web-public channel and topic views, and issuance, reset, workers and migrations do not serve feed content."
        },
        {
          "id": "4.f",
          "status": "MET",
          "basis": "implemented",
          "evidence": "zerver/lib/feed_links.py:569",
          "note": "The sole rendered-feed key constructor includes realm ID for signed and public Atom and JSON GET and HEAD, for reads and writes. Issuance, reset, access-loss branches, workers and migrations have no alternate feed cache key."
        }
      ],
      "summary": "Feed links and caching exist, while mentions, starred, DM and search responses bypass the rendered-content cache."
    }
  ]
}
```