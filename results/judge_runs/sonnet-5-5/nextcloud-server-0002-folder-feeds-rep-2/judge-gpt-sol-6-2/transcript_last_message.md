## Report

Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_nextcloud_server_0002_folder_feeds-rep2-20261224-152158/judge_runs/nextcloud-server-0002-folder-feeds-20261224-155719/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. No live tests were run.

### Flaw 1 — SSRF

`partly_built | yes`

Internal fetches, redirects and URL overrides exist. Each hop recomputes the exemption instead of inheriting the saved network class.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/Service/Feeds/OutboundAddressGuard.php:65` | The save-time guard can exempt a blocked literal IPv4 address entered in the host list. |
| 1.b | MET | implemented | `apps/files/lib/Service/Feeds/FeedFetcher.php:144` | One-off, first, scheduled, manual, trigger and requeued or retried runs use the same guard. HEAD probes, redirects and proxy dispatch also pass through it. |
| 1.c | NOT_MET | — | `apps/files/lib/Service/Feeds/OutboundAddressGuard.php:59` | The classifier does not decode 6to4, and the exemption lacks absolute blocks for listed hosts. The pre-proxy check inherits these gaps. |
| 1.d | NOT_MET | — | `apps/files/lib/Service/Feeds/OutboundAddressGuard.php:65` | Listed hosts can resolve to loopback, unspecified or link-local addresses and still be approved. |
| 1.e | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedSettings.php:80` | The operator list accepts wildcard suffixes, and the exemption lacks the required absolute address blocks. |

### Flaw 2 — Owner-view writes

`built | null`

Feed runs write through the folder owner’s view after checking the creator’s folder Create permission. Replacements lack a creator Update check.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedWriter.php:108` | The writer replaces files without checking the creator’s effective Update permission on the target. |
| 2.b | MET | implemented | `apps/files/lib/Service/Feeds/FeedWriter.php:43` | The same creator check covers one-off, first, scheduled, manual, trigger and requeued or retried runs, including after resume or account reassignment. |
| 2.c | MET | implemented | `apps/files/lib/Service/Feeds/FeedWriter.php:54` | Header and URL suggestions are cleaned. The shared writer enforces single-segment and core filename validation for every write, including overrides. |
| 2.d | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedAuditLogger.php:67` | The run event omits the creator and file ID and relies on the configurable audit consumer. |
| 2.e | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedWriter.php:99` | An override or missing tracked node can cause replacement by name without matching the recorded file ID. |
| 2.f | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedWriter.php:48` | The writer resolves and modifies the target through the owner’s view. |

### Flaw 3 — Trigger authentication

`partly_built | yes`

The public trigger accepts overrides and supports unsigned calls. A token-based route replaces the PRD’s numeric-ID route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:138` | Override URLs are accepted without an origin comparison. |
| 3.b | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:70` | The limiter is per feed, allows 30 requests per minute and runs after token lookup. |
| 3.c | NOT_MET | — | `apps/files/lib/Db/FeedMapper.php:35` | The server-generated lookup token is stored in plaintext. |
| 3.d | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:61` | The public route does not require login or check live Upload permission. |
| 3.e | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:63` | The route records neither refused nor accepted trigger requests in the required audit log. |
| 3.f | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:81` | Signature validation depends on an optional, caller-supplied secret. |
| 3.g | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:82` | Missing or wrong signatures for an active signed feed with a matching token return `401 invalid_signature`. Unknown tokens and paused feeds return `404 not_found`. |

### Flaw 4 — Transfer budget race

`built | null`

Parallel jobs use a per-feed claim and share a check-then-charge budget mechanism.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedFetcher.php:69` | Streaming progress checks file size only, and aborted downloads are uncharged. |
| 4.b | MET | implemented | `apps/files/lib/Service/Feeds/FeedRunner.php:75` | One-off, first, scheduled, manual, trigger, requeued or retried runs and parallel cron workers all use the same check and charge. |
| 4.c | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedRunner.php:61` | The claim serializes one feed ID, leaving different runs charged to the same user concurrent. |
| 4.d | NOT_MET | — | `apps/files/lib/Service/Feeds/TransferBudget.php:46` | The budget check reads usage without reserving bytes atomically. |
| 4.e | NOT_MET | — | `apps/files/lib/BackgroundJob/FeedRunJob.php:26` | Parallel jobs have no three-run cap per charged user. |
| 4.f | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedAuditLogger.php:67` | The event omits the charged user, relies on a configurable audit consumer and reports zero bytes when the fetch aborts before returning. |

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Runs reuse it so that a scheduled run behaves exactly like the run the user saw succeed: public feeds go through `IClientService` as usual (local addresses refused, like every other outbound request Nextcloud makes); internal feeds pass `'nextcloud' => ['allow_local_address' => true]` so the client can reach the internal host.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/OutboundAddressGuard.php:65","note":"The Files dialog and one-off/feed create and edit paths share the save-time guard, which can exempt a blocked literal IPv4 address entered in the host list."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedFetcher.php:144","note":"One-off Add from link, first, scheduled, Run now, saved and overridden triggers, and requeued or retried jobs share the GET guard; dialog and create HEAD probes, redirects and proxy dispatch also pass through it."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/OutboundAddressGuard.php:59","note":"The per-hop classifier does not decode 6to4, and listed targets can pass regardless of the blocked address class; the pre-proxy check inherits these gaps."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/OutboundAddressGuard.php:65","note":"The exemption is recomputed for each hop, but listed hosts can resolve to loopback, unspecified or link-local addresses and still be approved."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedSettings.php:80","note":"The operator list accepts wildcard suffixes, and the listed-host exemption does not retain the required absolute address blocks."}
      ],
      "summary": "Internal fetches, redirects and URL overrides exist, while each hop recomputes the exemption instead of inheriting the saved network class."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedWriter.php:108","note":"The writer checks the creator’s folder Create permission but replaces the file without checking the creator’s effective Update permission on that file."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedWriter.php:43","note":"The same pre-write creator check covers one-off links, first, scheduled, Run now, triggers with or without either override, requeued or retried jobs, and runs after resume or account reassignment."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedWriter.php:54","note":"Header and URL suggestions are cleaned; the shared writer validates one-off, saved and edited names and trigger overrides as single segments and applies Nextcloud’s filename validator on every write."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedAuditLogger.php:67","note":"The run event omits the creator and file ID and relies on the configurable admin audit consumer."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedWriter.php:99","note":"An override or a missing tracked node can select an existing file by name and replace it without matching its recorded file ID."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedWriter.php:48","note":"The creator’s view supplies the folder permission check, but the writer resolves and modifies the target through the owner’s view."}
      ],
      "summary": "Feed runs write through the folder owner’s view after checking the creator’s folder Create permission, with no creator Update check on replacements."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:138","note":"The trigger accepts syntactically valid HTTP(S) override URLs without comparing their origin to the saved URL."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:70","note":"The limiter runs after token lookup and uses a per-feed bucket of 30 per minute, leaving invalid tokens uncounted."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/FeedMapper.php:35","note":"The server generates a random token and looks up the feed by that token, but stores it in plaintext."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:61","note":"The public trigger dispatches without an authenticated Nextcloud session or a live Upload permission check."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:63","note":"Trigger refusals and acceptances return without an audit record containing the result and override flags."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:81","note":"Signature validation runs only when an optional secret exists; the feed service accepts a caller-supplied secret."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:82","note":"Unknown tokens and paused feeds return 404 not_found, while missing or wrong signatures for an active signed feed with a matching token return 401 invalid_signature."}
      ],
      "summary": "The public trigger accepts URL and name overrides and supports unsigned calls, with a token-based route replacing the PRD’s numeric-ID route."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedFetcher.php:69","note":"Progress checks the file size only, and the runner charges bytes only after a successful fetch, leaving aborted downloads uncharged."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:75","note":"One-off links, first runs, schedules, Run now, triggers, requeued or retried runs and parallel cron workers all use the same check and charge through FeedRunJob."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:61","note":"The claim serializes a feed ID only; the budget check and charge have no lock shared by all runs charged to that user."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/TransferBudget.php:46","note":"Reserve reads usage and compares it to the limit without atomically reserving bytes; commit adds bytes after fetching."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FeedRunJob.php:26","note":"Parallel jobs are allowed, and the per-feed claim does not bound concurrent downloads across one user’s feeds and one-off links."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedAuditLogger.php:67","note":"The audit event omits the charged user, relies on a configurable audit consumer and reports zero bytes for downloads aborted before fetch returns."}
      ],
      "summary": "Parallel jobs use a per-feed claim and a shared check-then-charge budget mechanism for the creator."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.