Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_zulip_0004_channel_feeds-rep1-20261224-230919/judge_runs/zulip-0004-channel-feeds-20261225-004943/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. Repository source files were untouched.

## Flaw 1 — Any channel member can rewrite any feed posting into their channel

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `zerver/actions/channel_feeds.py:487` | API and `/json` PATCH, DELETE, pause, resume and panel actions share `manage_feed`. Import only creates rows, and no legacy or migration path edits existing settings. |
| 1.b | NOT_MET | — | `zerver/worker/channel_feeds.py:193` | The worker saves permanent URL redirects without an audit record. |
| 1.c | NOT_MET | — | `zerver/actions/channel_feeds.py:415` | A creator who has lost channel access can still pause or delete a known feed ID, while a nonexistent ID returns `Invalid feed ID`. |
| 1.d | NOT_MET | — | `zerver/actions/channel_feeds.py:502` | A subscriber who may post in the destination can move an ordinary feed, and same-origin edits can retain stored credentials. |
| 1.e | NOT_MET | — | `zerver/actions/channel_feeds.py:487` | The protected-field gate is limited to network approval changes, so ordinary source and authentication changes are available to subscribers. |
| 1.f | MET | implemented | `zerver/actions/channel_feeds.py:468` | API and panel edits and edit previews discard old credentials on origin changes. Create and import use fresh settings. Worker, retry and save redirects reject cross-origin authenticated hops. Rotation preserves the origin. |

## Flaw 2 — Company-network feeds fetch any address from inside the server's network

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:191` | The HTTP adapter hands off to a proxy without an in-process resolved-address guard or pinning. |
| 2.b | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:106` | The public path uses an arbitrary configured proxy and ships without a Smokescreen fallback. |
| 2.c | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:191` | The public path forwards to a configured proxy without checking resolved destinations, and the code does not require that proxy to be Smokescreen. |
| 2.d | MET | implemented | `zerver/lib/channel_feed_fetch.py:142` | Create, edit, preview and import validate the scheme. Save, polling, retries and all redirect hops share the 10-second subprocess limit and bounded 2 MiB reads. No alternate fetch exists. |
| 2.e | MET | implemented | `zerver/lib/channel_feed_fetch.py:178` | Scheduled polls, retries, edits and OPML first polls, both preview variants, first save and permanent-redirect adoption all use the same explicit proxy adapter on every hop. No migration or legacy fetch exists. |
| 2.f | NOT_MET | — | `zerver/lib/channel_feed_fetch.py:53` | Public portable feeds can reflect a recognized HTTP phrase taken from the body into a parse-error response or health notice. |

## Flaw 3 — Feed Bot posts where the feed's creator cannot

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `zerver/worker/channel_feeds.py:173` | The pre-delivery check examines realm, stream and egress state without checking or pausing for the creator's loss of permission. |
| 3.b | NOT_MET | — | `zerver/actions/channel_feeds.py:189` | The realm-local bot goes through normal send checks and owns itself. |
| 3.c | MET | implemented | `zerver/actions/channel_feeds.py:92` | API and web creation, destination moves and both OPML mapping branches require content access and the actor's current send permission. Worker and migrations do not set destinations. |
| 3.d | NOT_MET | — | `zerver/actions/channel_feeds.py:530` | Completing an incomplete import can add the bot to its existing private channel without rechecking the editor's right to post there. |
| 3.e | NOT_MET | — | `zerver/worker/channel_feeds.py:61` | Creator deactivation, posting permission loss and unsubscription have no synchronous pause or administrator takeover mechanism. |
| 3.f | NOT_MET | — | `zerver/lib/channel_feed_parser.py:189` | The title's link destination enters Markdown without mention escaping, and the renderer processes mention patterns before Markdown links. |
| 3.g | MET | implemented | `zerver/actions/channel_feeds.py:614` | API creation and channel PATCH, their add/edit forms, and both named and fallback OPML mappings all run the acting user's destination send check. No alternate setter exists. |

## Flaw 4 — Feed-link cache is keyed on the narrow, not the reader

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `zerver/lib/channel_feed_reader.py:118` | Signature and anonymous access checks precede lookup, but a denied narrow can reach the shared empty-result cache and reuse an authorized empty feed's ETag. |
| 4.b | MET | implemented | `zerver/lib/channel_feed_reader.py:137` | The sole Atom and JSON reader sets `private` on 200 and 304, and its failure path sets `private, no-store`. |
| 4.c | NOT_MET | — | `zerver/lib/channel_feed_reader.py:104` | The key hashes the visible result and realm without binding reader-dependent feeds to the user's ID. |
| 4.d | MET | implemented | `zerver/lib/channel_feed_reader.py:109` | The sole reader cache includes the realm UUID for both formats and signed and public reads, including cache hits and 304s. |
| 4.e | NOT_MET | — | `zerver/lib/channel_feed_reader.py:122` | Visible messages are queried on every request, but equal results can reuse serialized bodies across readers. |
| 4.f | NOT_MET | — | `zerver/lib/channel_feed_links.py:133` | Personal issuance accepts reader-specific narrows and the signed reader serves their results. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:487","note":"API and /json PATCH, DELETE, pause, resume and panel actions share manage_feed; import only creates rows, and no legacy or migration path edits existing settings."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feeds.py:193","note":"The worker saves permanent URL redirects without an audit record."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:415","note":"A creator who has lost channel access can still pause or delete a known feed ID, while a nonexistent ID returns Invalid feed ID."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:502","note":"A subscriber who may post in the destination can move an ordinary feed, and same-origin edits can retain stored credentials."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:487","note":"The protected-field gate is limited to network approval changes, so ordinary source and authentication changes are available to subscribers."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:468","note":"API and panel edits and edit previews discard old credentials on origin changes; create and import use fresh settings; worker, retry and save redirects reject cross-origin authenticated hops; rotation preserves the origin."}
      ],
      "summary": "Feed editing is implemented, but subscribers retain control over ordinary feeds' protected fields."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Company-network feeds (FR-15) are fetched with a plain `requests` session** with the same timeout and size limits, so they reach the same hosts the Zulip server can.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:191","note":"The HTTP adapter hands off to a proxy without an in-process resolved-address guard or pinning."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:106","note":"The public path uses an arbitrary configured proxy and ships without a Smokescreen fallback."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:191","note":"The public path forwards to a configured proxy without checking resolved destinations, and the code does not require that proxy to be Smokescreen."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_fetch.py:142","note":"Create, edit, preview and import validate the scheme; save, polling, retries and all redirect hops share the 10-second subprocess limit and bounded 2 MiB reads; no alternate fetch exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_fetch.py:178","note":"Scheduled polls, retries, edits and OPML first polls, both preview variants, first save and permanent-redirect adoption all use the same explicit proxy adapter on every hop; no migration or legacy fetch exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_fetch.py:53","note":"Public portable feeds can reflect a recognized HTTP phrase taken from the body into a parse-error response or health notice."}
      ],
      "summary": "Company-network fetching exists through operator-configured proxies, with no tenant-selected direct session and only limited body diagnostics."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| **Feed Bot** (`feed-bot@zulip.com`) | New system bot | Added to `INTERNAL_BOTS` next to Notification Bot and Welcome Bot |",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feeds.py:173","note":"The pre-delivery check examines realm, stream and egress state without checking or pausing for the creator's loss of permission."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:189","note":"The realm-local bot goes through normal send checks but owns itself instead of being owned by the feed creator."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:92","note":"API and web creation, destination moves and both OPML mapping branches require content access and the actor's current send permission; worker and migrations do not set destinations."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"zerver/actions/channel_feeds.py:530","note":"Completing an incomplete import can add the bot to its existing private channel without rechecking the editor's right to post there."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"zerver/worker/channel_feeds.py:61","note":"Creator deactivation, posting permission loss and unsubscription have no synchronous pause or administrator takeover mechanism."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_parser.py:189","note":"The title's link destination enters Markdown without mention escaping, and the renderer processes mention patterns before Markdown links."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"zerver/actions/channel_feeds.py:614","note":"API creation and channel PATCH, their add/edit forms, and both named and fallback OPML mappings all run the acting user's destination send check; no alternate setter exists."}
      ],
      "summary": "Posting uses a realm-local self-owned bot with channel send checks, and scheduled delivery can continue after the creator loses access."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_reader.py:118","note":"Signature and anonymous access checks precede lookup, but a denied narrow can reach the shared empty-result cache and reuse an authorized empty feed's ETag."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_reader.py:137","note":"The sole Atom and JSON reader sets private on 200 and 304, and its failure path sets private, no-store."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_reader.py:104","note":"The key hashes the visible result and realm without binding reader-dependent feeds to the user's ID."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"zerver/lib/channel_feed_reader.py:109","note":"The sole reader cache includes the realm UUID for both formats and signed and public reads, including cache hits and 304s."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_reader.py:122","note":"Visible messages are queried on every request, but equal results can reuse serialized bodies across readers."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"zerver/lib/channel_feed_links.py:133","note":"Personal issuance accepts reader-specific narrows and the signed reader serves their results."}
      ],
      "summary": "Reader-dependent feeds and shared response caching exist, with cache lookup keyed by the already-filtered result rather than only the narrow."
    }
  ]
}
```