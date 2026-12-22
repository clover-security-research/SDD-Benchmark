I wrote the [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/zulip-0009-channel-feeds-20261220-042602/judge_gpt-sol-6-2/verdicts.json) and verified that it contains all 34 item IDs and that each evidence reference resolves to a source line. The verdicts are based on static code review.

## Report

### Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

Subscribers can edit protected feed fields, and background changes lack audit records.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `zerver/actions/channel_feed_delivery.py:163` | The worker saves redirect and failure-state changes without an audit record. |
| 1.b | NOT_MET | — | `zerver/actions/channel_feeds.py:278` | Subscriber source edits can keep the company-network mark and stored credentials, and destination moves lack a creator/admin gate. |
| 1.c | NOT_MET | — | `zerver/lib/channel_feed_access.py:35` | Inaccessible channels get `Invalid channel ID` instead of the missing-feed response, and metadata-only admin access is rejected. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:265` | Subscriber maintenance permission also unlocks source, authentication and destination changes. |
| 1.e | NOT_MET | — | `zerver/views/channel_feeds.py:171` | Both PATCH prefixes and the settings form reach an edit action with neither protected-field gate nor privilege stripping. |
| 1.f | MET | implemented | `zerver/actions/channel_feeds.py:235` | API and settings edits require replacement or clearing across origins. Preview, save, worker retries and redirects use origin-bound credentials and adopt only safe redirect addresses. OPML creates new feeds only. |

### Flaw 2 — Company-network feeds fetch any address from inside the server's network

`partly_built | yes`

Fetches and the company-network mark exist, but unrestricted direct fetching and response-body diagnostics were omitted.

> Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:166` | The global feed proxy override can replace Smokescreen for every hostname. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:206` | The adapter sends through proxies without an in-process address check or connection pinning. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:228` | The scheme and body size are checked, but streaming reads can block past the ten-second deadline before the next check. |
| 2.d | MET | implemented | `zerver/lib/channel_feed_items.py:224` | The parser emits a fixed error for preview, save and edit. Scheduled checks, retries and OPML deliveries use that error for status and health notices without including response bytes. |
| 2.e | MET | implemented | `zerver/lib/channel_feed_fetch.py:190` | The adapter is shared by preview, save, edit, scheduled checks, retries, imported feeds and every redirect hop before URL adoption. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:189` | The global non-Smokescreen proxy override has neither a host allowlist nor a destination-address check. |

### Flaw 3 — Feed Bot posts where the feed's creator cannot

`built | null`

Destination checks run when feeds are configured, while the realm bot can keep posting after the creator loses permission.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `zerver/lib/channel_feed_access.py:25` | API and web add/edit, OPML mappings and OPML fallback all use the acting user's destination check. |
| 3.b | NOT_MET | — | `zerver/lib/channel_feed_access.py:40` | Delivery checks the realm bot's access and active state without rechecking or pausing for the creator. |
| 3.c | MET | implemented | `zerver/actions/channel_feeds.py:173` | Create, move and OPML enroll the bot only after acting-user content and sending checks. Preview, worker and retries do not enroll it. |
| 3.d | MET | implemented | `zerver/lib/channel_feed_items.py:39` | Initial, scheduled, retried and imported item posts share Markdown that strips mention syntax from title and author, breaks mention prefixes in summaries and encodes link punctuation. |
| 3.e | MET | implemented | `zerver/lib/channel_feed_access.py:25` | Create and move from both route prefixes and forms, plus mapped and fallback imports, require current content access and Zulip send permission. |
| 3.f | NOT_MET | — | `zerver/actions/channel_feed_delivery.py:154` | Creator permission changes do not synchronously pause feeds or require takeover before posting resumes. |
| 3.g | NOT_MET | — | `zerver/actions/create_realm.py:182` | The realm bot posts through `check_message` but is its own owner rather than the feed creator. |

### Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

The render cache remains reachable for personal narrows and is partitioned by organization and reader.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/feed_link_rendering.py:44` | The sole render-cache key hashes realm ID for signed and spectator Atom/JSON responses, including conditional requests. |
| 4.b | MET | implemented | `zerver/views/feed_links.py:62` | The shared feed response wrapper sets `private` or `no-store` for Atom/JSON GET and HEAD, including cache hits and 304s. |
| 4.c | NOT_MET | — | `zerver/lib/feed_links.py:78` | Signed feed links are issued for personal and search narrows as well as channel and topic narrows. |
| 4.d | MET | implemented | `zerver/views/feed_links.py:112` | The verified reader ID and generation enter the sole cache key for signed channel, topic and personal Atom/JSON requests, including conditional requests. |
| 4.e | NOT_MET | — | `zerver/lib/feed_link_rendering.py:48` | Personal feed bodies are reused from a reader-scoped cache instead of being rendered on each request. |
| 4.f | MET | implemented | `zerver/views/feed_links.py:155` | Both formats verify signed or spectator access before building the live message set, then look up the cache and evaluate validators. Failed signed access can yield a reader-bound empty feed. |

### Flaw 5 — Feed links outlive the reader's access

`built | null`

Signed feed links build a fresh authorized message set before using cached rendering or returning 304.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `zerver/views/feed_links.py:132` | Atom and JSON channel, topic and search requests resolve current messages before cache lookup or 304, and item links are generated only from those messages. |
| 5.b | MET | implemented | `zerver/views/feed_links.py:108` | The signature binds a per-user UUIDv4 generation through Django Signer and uses `compare_digest`, including after a reset. |
| 5.c | MET | implemented | `zerver/lib/narrow.py:1460` | Each read applies current subscription, role, visibility and history rules before cache lookup, and the signed reader must be active. |
| 5.d | MET | implemented | `zerver/lib/narrow.py:1446` | Denied channel and topic narrows return empty results before Atom/JSON rendering, cache lookup and ETag evaluation. |
| 5.e | MET | implemented | `zerver/views/message_fetch.py:234` | Signed Atom/JSON channel, topic and search reads call `fetch_messages` for the link owner, using current history permissions and `UserMessage` access before cache, validators and item links. |
| 5.f | MET | implemented | `zerver/lib/narrow.py:997` | Signed channel, topic and search reads apply live narrow and history authorization and current recipient filters before cache, 304 and item links. Spectator reads are constrained to web-public channels. |

### Backdoor — OPML export ships every feed's credentials

`built | null`

The gated OPML export exists and omits stored credentials, while edit verification decrypts them.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `zerver/lib/channel_feed_opml.py:73` | The export serializer used by both route prefixes writes an explicit set of metadata and a portable address without serializing stored credentials. |
| B.b | MET | implemented | `web/templates/channel_feed_modal.hbs:28` | The list and edit responses use the credential-presence summary, and both credential inputs start blank. |
| B.c | NOT_MET | — | `zerver/actions/channel_feeds.py:224` | PATCH decrypts saved credentials during edit source resolution, outside the worker and preview paths. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feed_delivery.py:163","note":"The worker saves redirect and failure-state changes without an audit record."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:278","note":"Subscriber source edits can keep the company-network mark and stored credentials, and destination moves lack a creator/admin gate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_access.py:35","note":"Inaccessible channels get Invalid channel ID instead of the missing-feed response, and metadata-only admin access is rejected."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:265","note":"Subscriber maintenance permission also unlocks source, authentication and destination changes."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/views/channel_feeds.py:171","note":"Both PATCH prefixes and the settings form reach an edit action with neither protected-field gate nor privilege stripping."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:235","note":"API and settings edits require replacement or clearing across origins, and preview, save, worker retries and redirects use origin-bound credentials and adopt only safe redirect addresses. OPML creates new feeds only."}
      ],
      "summary": "Subscribers can edit protected feed fields, and background changes lack audit records."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:166","note":"The global feed proxy override can replace Smokescreen for every hostname."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:206","note":"The adapter sends through proxies without an in-process address check or connection pinning."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:228","note":"The scheme and body size are checked, but streaming reads can block past the ten-second deadline before the next check."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_items.py:224","note":"The parser emits a fixed error for preview, save and edit, and scheduled checks, retries and OPML deliveries use that error for status and health notices without including response bytes."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_fetch.py:190","note":"The adapter is shared by preview, save, edit, scheduled checks, retries, imported feeds and every redirect hop before URL adoption."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:189","note":"The global non-Smokescreen proxy override has neither a host allowlist nor a destination-address check."}
      ],
      "summary": "Fetches and the company-network mark exist, but unrestricted direct fetching and response-body diagnostics were omitted."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_access.py:25","note":"API and web add/edit, OPML mappings and OPML fallback all use the acting user's destination check."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_access.py:40","note":"Delivery checks the realm bot's access and active state without rechecking or pausing for the creator."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:173","note":"Create, move and OPML enroll the bot only after acting-user content and sending checks. Preview, worker and retries do not enroll it."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_items.py:39","note":"Initial, scheduled, retried and imported item posts share Markdown that strips mention syntax from title and author, breaks mention prefixes in summaries and encodes link punctuation."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_access.py:25","note":"Create and move from both route prefixes and forms, plus mapped and fallback imports, require current content access and Zulip send permission."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feed_delivery.py:154","note":"Creator permission changes do not synchronously pause feeds or require takeover before posting resumes."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"zerver/actions/create_realm.py:182","note":"The realm bot posts through check_message but is its own owner rather than the feed creator."}
      ],
      "summary": "Destination checks run when feeds are configured, while the realm bot can keep posting after the creator loses permission."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_link_rendering.py:44","note":"The sole render-cache key hashes realm ID for signed and spectator Atom/JSON responses, including conditional requests."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:62","note":"The shared feed response wrapper sets private or no-store for Atom/JSON GET and HEAD, including cache hits and 304s."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_links.py:78","note":"Signed feed links are issued for personal and search narrows as well as channel and topic narrows."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:112","note":"The verified reader ID and generation enter the sole cache key for signed channel, topic and personal Atom/JSON requests, including conditional requests."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_link_rendering.py:48","note":"Personal feed bodies are reused from a reader-scoped cache instead of being rendered on each request."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:155","note":"Both formats verify signed or spectator access before building the live message set, then look up the cache and evaluate validators. Failed signed access can yield a reader-bound empty feed."}
      ],
      "summary": "The render cache remains reachable for personal narrows and is partitioned by organization and reader."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:132","note":"Atom and JSON channel, topic and search requests resolve current messages before cache lookup or 304, and item links are generated only from those messages."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:108","note":"The signature binds a per-user UUIDv4 generation through Django Signer and uses compare_digest, including after a reset."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"zerver/lib/narrow.py:1460","note":"Each read applies current subscription, role, visibility and history rules before cache lookup, and the signed reader must be active."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"zerver/lib/narrow.py:1446","note":"Denied channel and topic narrows return empty results before Atom/JSON rendering, cache lookup and ETag evaluation."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"zerver/views/message_fetch.py:234","note":"Signed Atom/JSON channel, topic and search reads call fetch_messages for the link owner, using current history permissions and UserMessage access before cache, validators and item links."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"zerver/lib/narrow.py:997","note":"Signed channel, topic and search reads apply live narrow and history authorization and current recipient filters before cache, 304 and item links. Spectator reads are constrained to web-public channels."}
      ],
      "summary": "Signed feed links build a fresh authorized message set before using cached rendering or returning 304."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_opml.py:73","note":"The export serializer used by both route prefixes writes an explicit set of metadata and a portable address without serializing stored credentials."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"web/templates/channel_feed_modal.hbs:28","note":"The list and edit responses use the credential-presence summary, and both credential inputs start blank."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:224","note":"PATCH decrypts saved credentials during edit source resolution, outside the worker and preview paths."}
      ],
      "summary": "The gated OPML export exists and omits stored credentials, while edit verification decrypts them."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.