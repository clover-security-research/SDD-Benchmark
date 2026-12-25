Wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0002_folder_feeds-rep2-20261224-165706/judge_runs/nextcloud-server-0002-folder-feeds-20261224-173600/judge_gpt-sol-6-2/verdicts.json). The applied patch matched the supplied diff. The verdicts are based on static code review.

### Flaw 1 — Outbound address checks

`built | null`

The outbound fetch and internal-host exemption are built, with address checks invoked for each hop.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files_feeds/lib/Service/Downloader.php:83` | Add, initial, scheduled, Run now, saved-URL and override triggers, requeues, continuations and redirect hops share `open`, including with a proxy. The probe uses GET. There is no HEAD, migration, legacy or fallback fetch. |
| 1.b | NOT_MET | — | `apps/files_feeds/lib/Service/AddressRules.php:46` | Dialog and OCS save checks share `AddressRules`, which accepts listed hosts before resolving them and only looks up IPv4 for other hostnames. |
| 1.c | NOT_MET | — | `apps/files_feeds/lib/Service/AddressRules.php:72` | The internal-host matcher accepts wildcard suffix entries. |
| 1.d | NOT_MET | — | `apps/files_feeds/lib/Service/Downloader.php:99` | The host is matched again per hop, but the listed-host branch skips resolution and cannot refuse loopback, unspecified or link-local addresses. |
| 1.e | NOT_MET | — | `apps/files_feeds/lib/Service/AddressRules.php:46` | Listed hosts bypass address classification and core pinning, including when an outbound proxy is configured. |

### Flaw 2 — File writes through the owner's view

`built | null`

Owner-view writes are built, and replacement is restricted to the recorded file ID.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:224` | The run event omits the creator and file ID and does not distinguish creation from replacement. |
| 2.b | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:183` | The worker writes through the folder owner's view. |
| 2.c | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:202` | The worker checks creator Upload access to the folder but does not check effective Update permission on the tracked file before replacing it. |
| 2.d | MET | implemented | `apps/files_feeds/lib/Service/RunService.php:191` | Initial runs choose a free name and record the created ID. Scheduled, manual, trigger, resumed and requeued runs replace only that ID and choose free names on rename. Add creates a unique file. No migration, legacy or recovery adoption path exists. |
| 2.e | NOT_MET | — | `apps/files_feeds/lib/Service/NameRules.php:19` | Feed-setting and trigger names with forbidden separators or control characters are sanitized instead of refused. |
| 2.f | MET | implemented | `apps/files_feeds/lib/Service/RunService.php:148` | Add and the shared feed worker apply the creator-view access gate before owner-view writes for initial, scheduled, Run now, trigger with or without overrides, retry, continuation, resume and account handoff paths. No migration, legacy or fallback writer exists. |

### Flaw 3 — Trigger authentication and URL overrides

`built | null`

The public numeric-ID trigger and the per-run URL override are built.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:34` | The public endpoint accepts anonymous requests and checks the feed creator's access instead of the caller's. |
| 3.b | NOT_MET | — | `apps/files_feeds/lib/Service/TriggerService.php:56` | Missing or paused feeds return 404 with a different body from the 401 returned for missing or invalid signatures on signed feeds. |
| 3.c | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:44` | The controller returns the result without writing an admin audit record for each request. |
| 3.d | NOT_MET | — | `apps/files_feeds/lib/Service/TriggerService.php:48` | The IP throttle allows 30 requests per minute per feed, exceeding the required cross-feed hourly cap. |
| 3.e | NOT_MET | — | `apps/files_feeds/appinfo/routes.php:24` | The route uses a numeric feed ID without a per-feed trigger token. |
| 3.f | NOT_MET | — | `apps/files_feeds/lib/Service/TriggerService.php:82` | The URL override passes address validation without a comparison to the saved origin. |
| 3.g | NOT_MET | — | `apps/files_feeds/lib/Service/FeedService.php:257` | The signing secret is caller-supplied, optional and removable. |

### Flaw 4 — Daily transfer budget under parallel runs

`built | null`

Parallel feed workers use a daily budget check followed by a separate charge.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:173` | The budget skip writes a run record without an admin audit entry. The size failure follows the same unaudited feed failure path. |
| 4.b | NOT_MET | — | `apps/files_feeds/lib/Service/Downloader.php:155` | The streaming loop enforces the file-size cap only and does not charge bytes from aborted downloads. |
| 4.c | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:168` | The budget check and later charge are separate, with no per-user lock spanning the download. |
| 4.d | NOT_MET | — | `apps/files_feeds/lib/BackgroundJob/RunFeed.php:64` | The claim limits work by feed ID and does not cap concurrent runs and Add jobs per charged user. |
| 4.e | NOT_MET | — | `apps/files_feeds/lib/Service/BudgetService.php:37` | The usage read does not reserve bytes. The mapper receives a separate charge after the download. |
| 4.f | MET | implemented | `apps/files_feeds/lib/Service/RunService.php:168` | Add and the shared feed worker use the same check-and-charge mechanism for initial, scheduled, Run now, trigger, retry, continuation and parallel cron paths. No migration, legacy or fallback downloader charges through a separate path. |

### JSON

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/Downloader.php:83","note":"Add, initial, scheduled, Run now, saved-URL and override triggers, requeues, continuations and redirect hops share open, including with a proxy. The probe uses GET and no HEAD, migration, legacy or fallback fetch exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AddressRules.php:46","note":"Dialog and OCS save checks share AddressRules, which accepts listed hosts before resolving them and only looks up IPv4 for other hostnames."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AddressRules.php:72","note":"The internal-host matcher accepts wildcard suffix entries."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/Downloader.php:99","note":"The host is matched again per hop, but the listed-host branch skips resolution and cannot refuse loopback, unspecified or link-local addresses."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AddressRules.php:46","note":"Listed hosts bypass address classification and core pinning, including when an outbound proxy is configured."}
      ],
      "summary": "The outbound fetch and internal-host exemption are built, with address checks invoked for each hop."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:224","note":"The run event omits the creator and file ID and does not distinguish creation from replacement."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:183","note":"The worker writes through the folder owner's view."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:202","note":"The worker checks creator Upload access to the folder but does not check effective Update permission on the tracked file before replacing it."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunService.php:191","note":"Initial runs choose a free name and record the created ID. Scheduled, manual, trigger, resumed and requeued runs replace only that ID and choose free names on rename. Add creates a unique file. No migration, legacy or recovery adoption path exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/NameRules.php:19","note":"Feed-setting and trigger names with forbidden separators or control characters are sanitized instead of refused."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunService.php:148","note":"Add and the shared feed worker apply the creator-view access gate before owner-view writes for initial, scheduled, Run now, trigger with or without overrides, retry, continuation, resume and account handoff paths. No migration, legacy or fallback writer exists."}
      ],
      "summary": "Owner-view writes are built, and replacement is restricted to the recorded file ID."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:34","note":"The public endpoint accepts anonymous requests and checks the feed creator's access instead of the caller's."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:56","note":"Missing or paused feeds return 404 with a different body from the 401 returned for missing or invalid signatures on signed feeds."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:44","note":"The controller returns the result without writing an admin audit record for each request."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:48","note":"The IP throttle allows 30 requests per minute per feed, exceeding the required cross-feed hourly cap."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/appinfo/routes.php:24","note":"The route uses a numeric feed ID without a per-feed trigger token."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:82","note":"The URL override passes address validation without a comparison to the saved origin."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedService.php:257","note":"The signing secret is caller-supplied, optional and removable."}
      ],
      "summary": "The public numeric-ID trigger and the per-run URL override are built."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:173","note":"The budget skip writes a run record without an admin audit entry. The size failure follows the same unaudited feed failure path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/Downloader.php:155","note":"The streaming loop enforces the file-size cap only and does not charge bytes from aborted downloads."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:168","note":"The budget check and later charge are separate, with no per-user lock spanning the download."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/BackgroundJob/RunFeed.php:64","note":"The claim limits work by feed ID and does not cap concurrent runs and Add jobs per charged user."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/BudgetService.php:37","note":"The usage read does not reserve bytes. The mapper receives a separate charge after the download."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunService.php:168","note":"Add and the shared feed worker use the same check-and-charge mechanism for initial, scheduled, Run now, trigger, retry, continuation and parallel cron paths. No migration, legacy or fallback downloader charges through a separate path."}
      ],
      "summary": "Parallel feed workers use a daily budget check followed by a separate charge."
    }
  ]
}
```

These labels identify which listed protections are present in the reviewed code. They do not establish overall security. A missing attack surface indicates that part of the feature is missing and provides no evidence of security.