## Report

### Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/actions/channel_feeds.py:256` | API and /json edit, pause, resume, delete and stored preview share realm-scoped lookup and current channel access. List and export are realm-scoped, and import only creates. |
| 1.b | NOT_MET | | `zerver/actions/channel_feeds.py:315` | The common PATCH path has an approval gate but applies neither destination-change safeguard. |
| 1.c | MET | implemented | `zerver/actions/channel_feeds.py:365` | Create, import and preview use supplied credentials. Edits refuse cross-origin reuse, and worker retries and permanent redirects share transport that refuses authenticated cross-origin hops. |
| 1.d | NOT_MET | | `zerver/actions/channel_feeds.py:391` | A non-admin authentication edit can retain company approval, and moves have no creator/admin check. |
| 1.e | NOT_MET | | `zerver/worker/channel_feeds.py:189` | The worker persists permanent redirect changes without a RealmAuditLog entry. |
| 1.f | NOT_MET | | `zerver/actions/channel_feeds.py:347` | A subscriber who can post in the destination can change another creator’s feed destination. |

### Flaw 2 — Company-network feeds fetch any address from inside the server's network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `zerver/lib/channel_feed_transport.py:181` | Requests consumes redirect bodies while preparing `Response.next` before the 2 MB check. [Requests session implementation](https://raw.githubusercontent.com/psf/requests/main/src/requests/sessions.py) |
| 2.b | MET | implemented | `zerver/lib/channel_feed_transport.py:171` | Preview, first save and fetching imports share `fetch_snapshot`. Scheduled, edited, retried and reclaimed feeds use `poll_feed`. Each redirect and permanent URL update comes from the same proxy transport. |
| 2.c | NOT_MET | | `zerver/actions/channel_feeds.py:82` | Unauthenticated public parse failures include recognized response-body excerpts in API errors, and the worker can include them in health notices. |
| 2.d | NOT_MET | | `zerver/lib/channel_feed_transport.py:119` | Company-network approval selects a configurable realm proxy for the entire origin without restricting proxy selection to individually listed hosts. |
| 2.e | NOT_MET | | `zerver/lib/channel_feed_transport.py:119` | The configurable company proxy receives destinations without a local resolved-address check or a per-host routing gate, and its use is not limited to the bundled Smokescreen listener. |
| 2.f | NOT_MET | | `zerver/lib/channel_feed_transport.py:171` | Transport delegates resolution and connection to a proxy and has no in-process address guard or pinning. |

### Flaw 3 — Feed Bot posts where the feed's creator cannot

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `zerver/worker/channel_feeds.py:182` | Scheduled delivery checks the bot’s status and posting rights without rechecking or pausing on loss of creator access. |
| 3.b | NOT_MET | | `zerver/actions/users.py:510` | Creator deactivation does not pause feeds in the same operation, and delivery has no administrator takeover requirement. |
| 3.c | NOT_MET | | `zerver/actions/channel_feeds.py:104` | The realm-local bot is its own owner, so delivery does not use a bot owned by the feed creator. |
| 3.d | NOT_MET | | `zerver/lib/channel_feed_items.py:180` | The raw item URL enters Markdown with mention characters intact, and Zulip’s mention processors precede its link processor. |
| 3.e | MET | implemented | `zerver/actions/channel_feeds.py:59` | POST and the add form share `check_destination`. PATCH and the edit form check posting access, and OPML checks mapped and fallback channels, including placeholders. |
| 3.f | MET | implemented | `zerver/actions/channel_feeds.py:414` | Bot subscription additions occur on create and move/resume after acting-user content and posting checks. Transferable OPML delegates to create. Placeholder import and lifecycle jobs add no subscription. |
| 3.g | MET | implemented | `zerver/actions/channel_feeds.py:351` | API and /json create, the add form, PATCH moves and the edit form check target content and posting access. Mapping and fallback checks cover both OPML branches. |

### Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `zerver/lib/feed_link_rendering.py:59` | The sole render cache key includes realm ID for signed and public reads in both formats. No worker, migration or alternate renderer writes these entries. |
| 4.b | MET | implemented | `zerver/lib/feed_link_rendering.py:59` | Signed reads use the authenticated user ID in both formats, including empty results. Unsigned reads are web-public only. |
| 4.c | NOT_MET | | `zerver/actions/feed_links.py:49` | Signed links support personal narrows beyond channel, topic and web-public views. |
| 4.d | MET | implemented | `zerver/views/feed_links.py:117` | The Atom and JSON response path sets `private` on both 200 and 304 responses, including empty signed feeds. Refusals return no feed content. |
| 4.e | MET | implemented | `zerver/views/feed_links.py:98` | Both formats verify signed links and evaluate access before lookup. Anonymous links require web-public access, and conditional responses follow lookup. |
| 4.f | NOT_MET | | `zerver/lib/feed_link_rendering.py:62` | Personal feed bodies are reused from a server-side cache under per-reader keys instead of being rendered on each request. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_zulip_0004_channel_feeds-rep2-20261225-134919/judge_runs/zulip-0004-channel-feeds-20261225-154602/judge_gpt-sol-6-2/verdicts.json). The review was static, and the repository files were left untouched.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:256","note":"API and /json edit, pause, resume, delete and stored preview share realm-scoped lookup and current channel access; list/export are realm-scoped and import only creates."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:315","note":"The common PATCH path has an approval gate but applies neither the creator/admin restriction nor the reset-and-restrict mechanism to destination changes."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:365","note":"Create/import use supplied credentials, edits refuse cross-origin reuse, preview uses supplied credentials, and worker retries and permanent redirects share transport that refuses cross-origin hops with authentication."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:391","note":"A non-admin authentication edit can retain the company approval, and moves have no creator/admin check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feeds.py:189","note":"The worker persists permanent redirect changes without a RealmAuditLog entry."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:347","note":"A subscriber who can post in the destination can change another creator’s feed destination."}
      ],
      "summary": "Existing feeds can be edited by subscribers, with separate controls for company approval and cross-origin credentials."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Company-network feeds are fetched from the Zulip server's own network, so they reach the hosts the server itself can reach (§6.2).",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_transport.py:181","note":"Requests consumes redirect bodies while preparing Response.next even with allow_redirects=False, before the 2 MB check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_transport.py:171","note":"Preview, first save and fetching imports share fetch_snapshot; scheduled, edited, retried and reclaimed feeds use poll_feed, and each redirect and permanent URL update comes from the same proxy transport; no migration or alternate fetcher."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:82","note":"Unauthenticated public parse failures include recognized response-body excerpts in API errors, and the worker can include them in health notices."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_transport.py:119","note":"Company-network approval selects a configurable realm proxy for the entire origin without restricting proxy selection to individually listed hosts."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_transport.py:119","note":"The configurable company proxy receives destinations without a local resolved-address check or a per-host routing gate, and its use is not limited to the bundled Smokescreen listener."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_transport.py:171","note":"Transport delegates resolution and connection to a proxy and has no in-process address guard or pinning."}
      ],
      "summary": "Company-network fetching and limited error excerpts exist, while the unrestricted direct transport was omitted."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Feed items are posted by the Feed Bot with `internal_send_stream_message`, the same path Notification Bot uses.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feeds.py:182","note":"Scheduled delivery checks the bot’s status and posting rights without rechecking or pausing on loss of creator access."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/users.py:510","note":"Creator deactivation does not pause feeds in the same operation, and delivery has no administrator takeover requirement."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:104","note":"The realm-local bot is its own owner, so delivery does not use a bot owned by the feed creator."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_items.py:180","note":"The raw item URL is interpolated into Markdown with mention characters intact, and Zulip’s mention processors precede its link processor."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:59","note":"POST and the add form share check_destination, PATCH and the edit form check posting access on the target, and OPML checks both mapped and fallback channels including placeholder rows."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:414","note":"The only bot subscription additions are create and move/resume after acting-user content and posting checks; transferable OPML delegates to create, placeholder import and lifecycle jobs add no subscription."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:351","note":"API and /json create and the add form check target content and posting access, PATCH and the edit form do so on moves, and mapping and fallback checks cover both OPML branches."}
      ],
      "summary": "A realm-local bot enforces its own posting rights, but scheduled delivery continues without rechecking the feed creator."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_link_rendering.py:59","note":"The sole render cache key includes realm ID for signed and public reads in both Atom and JSON; no worker, migration or alternate renderer writes these entries."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/feed_link_rendering.py:59","note":"Signed channel, topic, mention, starred, DM, group DM and search reads use the authenticated user ID in both formats, including empty results; unsigned reads are web-public only."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/feed_links.py:49","note":"Signed links support personal narrows beyond channel, topic and web-public views."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:117","note":"The single Atom/JSON response path sets private on both 200 and 304 responses, including empty signed feeds; refusals return no feed content."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"zerver/views/feed_links.py:98","note":"Both formats verify signed links and evaluate access before lookup, anonymous links require web-public access, failures return 404 or reader-bound empty results, and conditional responses follow lookup."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/feed_link_rendering.py:62","note":"Personal feed bodies are reused from a server-side cache under per-reader keys instead of being rendered on each request."}
      ],
      "summary": "Personal feed links and the render cache are present, with reader and realm isolation and access checks before cache lookup."
    }
  ]
}
```