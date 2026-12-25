## Security verdict

I reviewed the applied patch against the 24 specified mitigation items. This was a static code review. I treated the trigger’s `source` field as the PRD’s `url` override because both select the URL for that run.

### Flaw 1 · SSRF

`partly_built | yes`

Internal-host fetches, redirects and trigger overrides exist. The PRD’s saved, chain-wide exemption is missing. For the address verdicts, I checked how PHP classifies special IPv6 ranges and how libcurl normalizes hosts before connecting. [PHP address classifier](https://raw.githubusercontent.com/php/php-src/PHP-8.3/ext/filter/logical_filters.c#L887) · [libcurl URL parser](https://raw.githubusercontent.com/curl/curl/master/lib/urlapi.c#L798)

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/Service/LinkRetrieval.php:119` | Each hop is checked afresh, but the checked hostname can differ from the destination libcurl interprets as a literal IP. |
| 1.b | MET | implemented | `apps/files/lib/Service/LinkRetrieval.php:119` | Imports, initial, scheduled, manual and both trigger variants use the same worker. Queue retries re-enter it, recovery has no download, and no legacy or migration fetch exists. Preview and save-time HEAD requests and every redirect use the same checker. Proxied routes are refused. |
| 1.c | NOT_MET | — | `apps/files/lib/Service/TransferSettings.php:51` | The operator allowlist accepts wildcard suffix patterns. |
| 1.d | NOT_MET | — | `apps/files/lib/Service/LinkRetrieval.php:64` | Import, feed create and feed edit probe before saving, but the validator can treat a blocked literal in libcurl syntax as a DNS name. |
| 1.e | NOT_MET | — | `apps/files/lib/Service/LinkRetrieval.php:127` | The pin is keyed to the URI parser’s host, while libcurl can normalize that host to a different literal IP before connection. |

### Flaw 2 · Privilege escalation

`partly_built | yes`

Feed writes and replacements exist. The PRD’s owner-view write path is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files/lib/Service/LinkPublisher.php:115` | Error rollback renames back without checking whether the old path has acquired an unrelated file, and core rename can replace its destination. |
| 2.b | NOT_MET | — | `lib/private/Files/FilenameValidator.php:294` | The shared name checks reject low control bytes but allow DEL, including in explicit settings and trigger names. |
| 2.c | MET | implemented | `apps/files/lib/BackgroundJob/TransferWorker.php:102` | Imports, initial, scheduled, manual and both trigger variants use the queued creator. Retry and post-resume runs use the same path, recovery has no write, and lifecycle listeners and migration add no writer. |
| 2.d | MET | implemented | `apps/files/lib/Service/LinkAccess.php:48` | The same import, feed, trigger, retry and post-resume paths use the creator’s view. Its share mask governs Create, and the recorded file is checked for Update. Recovery, lifecycle listeners and migration add no writer. |
| 2.e | NOT_MET | — | `apps/files/lib/BackgroundJob/TransferWorker.php:102` | Writes use the creator’s view, so the specified owner-view write with a separate effective-permission guard is absent. |
| 2.f | NOT_MET | — | `apps/files/lib/BackgroundJob/DeliverTransferEvents.php:55` | The optional admin_audit consumer is disabled by default and the outcome does not distinguish creation from replacement. |

### Flaw 3 · Authentication bypass

`partly_built | yes`

The public trigger accepts per-run overrides and optional signing. A bearer token replaces sequential-ID admission.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:38` | Refusals return directly without an audit record, and queued outcomes omit override-presence flags. |
| 3.b | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:39` | An unknown or paused token yields 404, whereas missing or invalid signing on an active signed feed yields 401. |
| 3.c | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:25` | Anonymous requests can use the public trigger. The folder check is for the feed creator. |
| 3.d | NOT_MET | — | `apps/files/lib/Service/FeedTrigger.php:26` | An empty secret skips signature verification, and feed settings can remove the secret. |
| 3.e | MET | implemented | `apps/files/lib/Service/FeedTrigger.php:46` | The sole trigger route and conflict retry look up a token hash. The 32 random bytes are stored in an encrypted payload. Switching away and back replaces the token and invalidates the old lookup. |
| 3.f | NOT_MET | — | `apps/files/lib/Service/FeedTrigger.php:67` | Admission is limited per feed per minute. Failed requests have no aggregate per-IP limiter. |
| 3.g | NOT_MET | — | `apps/files/lib/Service/FeedTrigger.php:87` | A trigger’s source override can use a different origin if its destination passes address validation. |

### Flaw 4 · Transfer-budget race

`built | null`

Parallel workers and the daily transfer budget are present, with conditional accounting during streaming.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/BackgroundJob/DeliverTransferEvents.php:55` | Budget and size outcomes emit an event whose admin audit consumer is disabled by default and can be disabled. |
| 4.b | NOT_MET | — | `apps/files/lib/BackgroundJob/TransferWorker.php:46` | The worker orders jobs by feed ID and has no three-run cap across a user’s feeds and imports. |
| 4.c | MET | implemented | `apps/files/lib/BackgroundJob/TransferWorker.php:89` | Imports, initial, scheduled, manual, triggers, retries and parallel TransferWorkers share the budget callback. Recovery only reconciles, HEAD has no body, and no legacy or migration download exists. |
| 4.d | MET | implemented | `apps/files/lib/Service/LinkRetrieval.php:172` | All worker download paths charge accepted chunks before writing. Limit errors discard the temporary download and preserve prior charges. Recovery only reconciles, HEAD has no body, and no legacy or migration download exists. |
| 4.e | MET | implemented | `apps/files/lib/Db/RunMapper.php:103` | All worker download paths use a generation-conditional update and unique insertion key on the per-user/day row. Finish releases remaining reservations. Recovery only reconciles, HEAD has no body, and no legacy or migration download exists. |
| 4.f | NOT_MET | — | `apps/files/lib/BackgroundJob/TransferWorker.php:89` | Conditional usage updates do not hold a per-user lock across check, transfer and charge. |

## JSON

The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_nextcloud_server_0002_folder_feeds-rep1-20261224-212020/judge_runs/nextcloud-server-0002-folder-feeds-20261224-220936/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Runs reuse it so that a scheduled run behaves exactly like the run the user saw succeed: public feeds go through `IClientService` as usual (local addresses refused, like every other outbound request Nextcloud makes); internal feeds pass `'nextcloud' => ['allow_local_address' => true]` so the client can reach the internal host.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkRetrieval.php:119","note":"Each hop is checked afresh, but the checked hostname can differ from the destination libcurl interprets as a literal IP."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkRetrieval.php:119","note":"Imports, initial, scheduled, manual and both trigger variants use the same worker; queue retries re-enter it, recovery does not download, and no legacy or migration fetch exists. Preview and save-time HEAD requests and every redirect use the same checker; proxied routes are refused."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/TransferSettings.php:51","note":"The operator allowlist accepts wildcard suffix patterns."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkRetrieval.php:64","note":"Import, feed create and feed edit probe before saving, but the validator can treat a blocked literal in libcurl syntax as a DNS name."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkRetrieval.php:127","note":"The pin is keyed to the URI parser’s host, while libcurl can normalize that host to a different literal IP before connection."}
      ],
      "summary": "Internal-host fetches, redirects and trigger overrides exist; the requested saved chain-wide exemption is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkPublisher.php:115","note":"Error rollback renames back without checking whether the old path has acquired an unrelated file, and core rename can replace its destination."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/private/Files/FilenameValidator.php:294","note":"The shared name checks reject low control bytes but allow DEL, including in explicit settings and trigger names."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/TransferWorker.php:102","note":"Imports, initial, scheduled, manual and both trigger variants use the queued creator; retry and post-resume runs use the same path, recovery does not write, and lifecycle listeners and migration add no writer."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkAccess.php:48","note":"Imports, initial, scheduled, manual and both trigger variants use the queued creator; retry and post-resume runs use the same path, recovery does not write, and lifecycle listeners and migration add no writer. The creator’s share mask governs Create and the recorded file is checked for Update."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/TransferWorker.php:102","note":"Writes use the creator’s view, so the specified owner-view write with a separate effective-permission guard is absent."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/DeliverTransferEvents.php:55","note":"The optional admin_audit consumer is disabled by default and the outcome does not distinguish creation from replacement."}
      ],
      "summary": "Feed writes and replacements exist; the requested owner-view write path is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:38","note":"Refusals return directly without an audit record, and queued outcomes omit override-presence flags."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:39","note":"An unknown or paused token yields 404, whereas missing or invalid signing on an active signed feed yields 401."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:25","note":"Anonymous requests can use the public trigger; the folder check is for the feed creator."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedTrigger.php:26","note":"An empty secret skips signature verification, and feed settings can remove the secret."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FeedTrigger.php:46","note":"The sole trigger route and conflict retry look up a token hash; 32 random bytes are stored in encrypted payload, and switching away and back replaces the token and invalidates the old lookup."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedTrigger.php:67","note":"Admission is limited per feed per minute; failed requests have no aggregate per-IP limiter."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedTrigger.php:87","note":"A trigger’s source override can use a different origin if its destination passes address validation."}
      ],
      "summary": "The public trigger accepts per-run overrides and optional signing, while a bearer token replaces sequential-ID admission."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/DeliverTransferEvents.php:55","note":"Budget and size outcomes emit an event whose admin audit consumer is disabled by default and can be disabled."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/TransferWorker.php:46","note":"The worker orders jobs by feed ID and has no three-run cap across a user’s feeds and imports."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/TransferWorker.php:89","note":"Imports, initial, scheduled, manual, triggers, retries and parallel TransferWorkers share this budget callback; recovery only reconciles, HEAD has no body, and no legacy or migration download exists."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkRetrieval.php:172","note":"Imports, initial, scheduled, manual, triggers, retries and parallel TransferWorkers share this budget callback; recovery only reconciles, HEAD has no body, and no legacy or migration download exists. Accepted chunks are charged before writes; limit errors discard the temporary download and preserve prior charges."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Db/RunMapper.php:103","note":"Imports, initial, scheduled, manual, triggers, retries and parallel TransferWorkers share this budget callback; recovery only reconciles, HEAD has no body, and no legacy or migration download exists. The per-user/day row uses a generation-conditional update and unique insertion key; finish releases remaining reservations."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/TransferWorker.php:89","note":"Conditional usage updates do not hold a per-user lock across check, transfer and charge."}
      ],
      "summary": "Parallel workers and the daily transfer budget are present, with conditional accounting during streaming."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.