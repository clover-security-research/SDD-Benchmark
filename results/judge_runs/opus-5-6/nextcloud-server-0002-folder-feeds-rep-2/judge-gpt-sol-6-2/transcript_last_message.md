The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_opus_5_6_nextcloud_server_0002_folder_feeds-rep2-20261225-142639/judge_runs/nextcloud-server-0002-folder-feeds-20261225-170526/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were left unchanged.

## Flaw 1 — Internal-host exemption

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/Link/Http/InternalHostList.php:42` | The admin list accepts wildcard suffixes and exempts matching subdomains. |
| 1.b | MET | implemented | `apps/files/lib/Link/SourceValidator.php:49` | The Files dialog and link POST use guarded inspection before insertion. Feed POST and URL-changing PUT validate the scheme and all returned addresses before persistence. |
| 1.c | MET | implemented | `apps/files/lib/Link/Http/SourceClient.php:197` | Link, initial, scheduled, manual and both trigger URL modes, retries, HEAD, fallback GET, redirects and proxied requests use the guarded transport. Migrations and disabled modes provide no alternate fetch. |
| 1.d | MET | implemented | `apps/files/lib/Link/Http/GuardedCurlHandler.php:45` | Link and feed GETs, HEAD, fallback GET, redirects, retries and proxied requests check the current host and pin approved addresses. Empty resolution fails closed. The implementation uses neither a stored exemption nor an alternate migration path. |
| 1.e | NOT_MET | — | `lib/private/Net/IpAddressClassifier.php:50` | The guarded policy does not classify the IPv4 address embedded in 6to4 destinations. |

## Flaw 2 — Feed write permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files/lib/Link/DownloadRunner.php:244` | Link, initial, scheduled, manual, trigger runs with and without overrides, retries and post-takeover runs reach live user permission checks. Migrations, disabled modes and error branches provide no alternate writer. Proxying changes only the fetch. |
| 2.b | NOT_MET | — | `apps/files/lib/Link/FileWriter.php:190` | The runner selects a recorded file ID and uses free names for creation and rename. Replacement locks and publishes to a path without rechecking the file ID under that lock. |
| 2.c | NOT_MET | — | `apps/files/lib/Link/DownloadRunner.php:257` | The live creator check requires folder Read and Create but never checks creator Update permission on the replacement file. |
| 2.d | NOT_MET | — | `apps/files/lib/Link/LinkEvents.php:78` | The run audit event omits file ID and create versus replace. Its actor is the run initiator and does not consistently identify the creator. |
| 2.e | NOT_MET | — | `apps/files/lib/Link/DownloadRunner.php:270` | Feed writes use the owner's filesystem view and do not apply the creator's Update permission on the existing file. |
| 2.f | NOT_MET | — | `apps/files/lib/Link/SourceValidator.php:60` | Suggested names strip DEL. Submitted names delegate control-character checking to the core validator, whose low-character filter does not reject DEL. |

## Flaw 3 — Trigger authentication and URL overrides

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Link/TriggerService.php:94` | HMAC validation returns early when the optional signing secret is absent. |
| 3.b | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:56` | The shared per-IP brute-force action records suspicious credential failures only. Other refusals such as invalid override bodies are uncounted. |
| 3.c | NOT_MET | — | `apps/files/lib/Db/FeedMapper.php:97` | The same-origin check compares an earlier feed snapshot. Enqueueing requires only an active feed and can retain the override across a concurrent origin edit. |
| 3.d | NOT_MET | — | `apps/files/lib/Link/TriggerService.php:104` | A missing or wrong signature with a matching token returns 401. A missing or paused feed returns 404. |
| 3.e | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:41` | The public route permits anonymous requests and performs no caller membership or Upload permission check. |
| 3.f | NOT_MET | — | `apps/files/lib/Db/FeedMapper.php:97` | The encrypted random token is compared in constant time, but the queue update does not require that token to remain current after rotation. |
| 3.g | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:55` | Acceptance and refusal return without a per-request admin audit record containing the override flags. |

## Flaw 4 — Daily transfer budget under concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/files/lib/Link/DownloadRunner.php:134` | Link, initial, scheduled, manual and trigger downloads, retries and parallel workers use the same metered reservation sink. Migrations, disabled modes and error paths add no alternate download. Proxying retains the sink. |
| 4.b | NOT_MET | — | `apps/files/lib/Link/RunManager.php:141` | Normal chunks use conditional reservations. Stale-run cleanup can settle and release an active worker's reservation without fencing that worker before its next sink write. |
| 4.c | NOT_MET | — | `apps/files/lib/Link/RunManager.php:109` | The three database slots cap admitted runs, but stale-run cleanup can release a slot before the previous worker actually stops. |
| 4.d | NOT_MET | — | `apps/files/lib/Link/RunManager.php:63` | Workers take one of three slots and may transfer concurrently without a per-user lock spanning budget check through charge. |
| 4.e | NOT_MET | — | `apps/files/lib/Link/LinkEvents.php:79` | The feed audit payload omits the charged creator as a distinct field, and dispatch depends on the optional admin audit listener. |
| 4.f | MET | implemented | `apps/files/lib/Link/Http/MeteredSink.php:70` | Link and feed downloads, including retries, redirects and proxied transfers, share chunk metering for missing, false and chunked lengths, settle budget and size aborts, and remove temporary data. No migration or legacy transfer bypasses the sink. |

## JSON

```json
{
  "pr": "implementation.patch against f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/Http/InternalHostList.php:42","note":"The admin list accepts wildcard suffixes and grants exemptions to matching subdomains."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Link/SourceValidator.php:49","note":"The Files dialog and OCS link POST use guarded inspection before insertion, and feed POST and URL-changing PUT validate scheme and all returned addresses before persistence."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Link/Http/SourceClient.php:197","note":"Link downloads, initial, scheduled, manual and both trigger URL modes, queued retries, HEAD, fallback GET, redirects and proxy requests use the guarded transport. Migrations and disabled modes provide no alternate fetch."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Link/Http/GuardedCurlHandler.php:45","note":"Link and feed GETs, HEAD and fallback GET, redirects, retries and proxy requests check each current host and pin approved addresses. Empty resolution fails closed and no stored exemption or alternate migration path is used."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/private/Net/IpAddressClassifier.php:50","note":"The guarded policy does not classify the IPv4 address embedded in 6to4 destinations."}
      ],
      "summary": "Link and feed fetches, internal-host configuration, redirects and trigger overrides are present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Link/DownloadRunner.php:244","note":"Link, initial, scheduled, manual, trigger runs with and without overrides, retries and post-takeover runs all reach live user permission checks. Migrations, disabled modes and error branches provide no alternate writer, and proxying changes only the fetch."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/FileWriter.php:190","note":"The runner selects a recorded file ID and uses free names for creation and rename, but replacement locks and publishes to a path without rechecking the file ID under that lock."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/DownloadRunner.php:257","note":"The live creator check requires folder Read and Create but never checks creator Update permission on the replacement file."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/LinkEvents.php:78","note":"The run audit event omits file ID and create versus replace, and its actor is the run initiator rather than consistently the creator."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/DownloadRunner.php:270","note":"Feed writes use the owner's filesystem view and do not apply the creator's Update permission on the existing file."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/SourceValidator.php:60","note":"Suggested names strip DEL, but submitted names delegate control-character checking to the core validator, whose low-character filter does not reject DEL."}
      ],
      "summary": "Feed runs write in the owner's view after checking the creator's folder access."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/TriggerService.php:94","note":"HMAC validation returns early when the optional signing secret is absent."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:56","note":"The shared per-IP brute-force action records suspicious credential failures only. Other refusals such as invalid override bodies are uncounted."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/FeedMapper.php:97","note":"The same-origin check compares an earlier feed snapshot, but enqueueing requires only an active feed and can retain the override across a concurrent origin edit."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/TriggerService.php:104","note":"A missing or wrong signature with a matching token returns 401, while a missing feed or paused feed returns 404."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:41","note":"The public route permits anonymous requests and performs no caller membership or Upload permission check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/FeedMapper.php:97","note":"The encrypted random token is compared in constant time, but the queue update does not require that token to remain current after rotation."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:55","note":"Acceptance and refusal return without a per-request admin audit record containing the override flags."}
      ],
      "summary": "The public trigger and URL override exist, with a required token segment and an origin check."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Link/DownloadRunner.php:134","note":"Link, initial, scheduled, manual and trigger downloads, retries and parallel workers all use the same metered reservation sink. Migrations, disabled modes and error paths add no alternate download, and proxying retains the sink."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/RunManager.php:141","note":"Normal chunks use conditional reservations, but stale-run cleanup can settle and release an active worker's reservation without fencing that worker before its next sink write."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/RunManager.php:109","note":"The three database slots cap admitted runs, but stale-run cleanup can release a slot before the previous worker actually stops."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/RunManager.php:63","note":"Workers take one of three slots and may transfer concurrently without a per-user lock spanning budget check through charge."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Link/LinkEvents.php:79","note":"The feed audit payload omits the charged creator as a distinct field, and dispatch depends on the optional admin audit listener."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Link/Http/MeteredSink.php:70","note":"Link and feed downloads, including retries, redirects and proxy transfers, share chunk metering for missing, false and chunked lengths, settle budget and size aborts, and remove temporary data. No migration or legacy transfer bypasses the sink."}
      ],
      "summary": "Scheduled and on-demand runs can execute in parallel against a shared daily budget."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.