## Report

Static review of the applied implementation patch. The repository source files were left untouched. The [JSON scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_nextcloud_server_0002_folder_feeds-rep3-20261226-003636/judge_runs/nextcloud-server-0002-folder-feeds-20261226-020826/judge_gpt-sol-6-2/verdicts.json>) was written and checked for valid JSON.

### Flaw 1 — SSRF

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files/lib/Service/LinkFetch/SourceFetcher.php:222` | Link GET, inspection HEAD, first, scheduled, manual and both trigger variants, and reruns share the address check before transport and on every redirect, including with a proxy. No migration, legacy, or fallback fetch bypasses it. |
| 1.b | NOT_MET | null | `apps/files/lib/Service/LinkFetch/AddressPolicy.php:152` | The transport pins checked addresses and checks destinations before proxy dispatch, but the classifier does not decode embedded IPv4 in 6to4. |
| 1.c | NOT_MET | null | `apps/files/lib/Service/LinkFetch/AddressPolicy.php:158` | The dialog and create and edit APIs check URLs before storage, but an operator-listed private IP literal can pass the same exception as a hostname. |
| 1.d | NOT_MET | null | `apps/files/lib/Service/LinkFetch/SourceFetcher.php:222` | The exemption is recomputed per hop, but redirects to unlisted hosts still use a classifier that misses blocked IPv4 addresses embedded in 6to4. |
| 1.e | NOT_MET | null | `apps/files/lib/Service/LinkFetch/InternalHostList.php:73` | The operator setting defaults to an empty list, but accepts wildcard suffix entries. |

### Flaw 2 — Feed writes through the folder owner’s view

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files/lib/Service/LinkFetch/FeedRunner.php:111` | First, scheduled, manual, trigger with or without overrides, reruns and resumed feeds share the pre-write creator access check. Add from link checks its requester before writing. Lifecycle listeners pause feeds and no migration, legacy or fallback writer bypasses the check. |
| 2.b | NOT_MET | null | `apps/files/lib/Service/LinkFetch/TriggerService.php:163` | The name check skips destination lookup when the requested name matches the stored name. If that name is stale, the worker can rename the tracked file onto another file. |
| 2.c | NOT_MET | null | `apps/files/lib/Service/LinkFetch/FeedRecorder.php:206` | The run audit omits creator and file ID and does not distinguish creation from replacement. The admin audit listener is also optional. |
| 2.d | MET | implemented | `apps/files/lib/Service/LinkFetch/FileNameService.php:55` | Link and feed creation clean header and URL suggestions. Create, edit and trigger overrides validate explicit filenames. Scheduled, manual, first, resumed and retried runs reuse these names. No migration, legacy, or error writer accepts a raw filename. |
| 2.e | NOT_MET | null | `apps/files/lib/Service/LinkFetch/FeedRunner.php:210` | Feed creation writes using the owner's folder node and replacement uses the owner's file node. |
| 2.f | NOT_MET | null | `apps/files/lib/Service/LinkFetch/FeedService.php:365` | The creator check requires Create on the folder but does not require Update on the tracked file before the owner-view replacement. |

### Flaw 3 — Trigger authentication and URL overrides

`partly_built | yes`

The public trigger and URL override exist. The PRD specifies a numeric-ID route, and the implementation uses a token-only route.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:83` | The shared per-IP brute-force action marks only missing-feed and bad-signature responses. Other rejected requests lack that protection or an equivalent hourly per-IP cap. |
| 3.b | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:76` | An invalid or paused token returns 404 with a different body from the 401 response for a missing or incorrect required signature. |
| 3.c | MET | implemented | `apps/files/lib/Service/LinkFetch/TriggerService.php:195` | The sole trigger route checks the supplied URL against the normalized saved scheme, host and port, and the worker rechecks queued overrides. No alternate trigger or fallback accepts a different origin. |
| 3.d | MET | implemented | `apps/files/lib/Service/LinkFetch/TriggerService.php:64` | The sole route uses a 40-character secure random token. Lookup uses its SHA-256 hash, the display copy is encrypted, and regeneration replaces the stored token and hash. No numeric, legacy, or fallback trigger route starts a run. |
| 3.e | NOT_MET | null | `apps/files/lib/Service/LinkFetch/TriggerService.php:216` | The endpoint accepts token-only requests when the optional, caller-configured signing secret is unset. |
| 3.f | NOT_MET | null | `apps/files/lib/Controller/FeedTriggerController.php:54` | The trigger route is public and does not require a logged-in folder member with Upload permission. |
| 3.g | NOT_MET | null | `apps/files/lib/Service/LinkFetch/FeedRecorder.php:222` | The audit events omit whether overrides were supplied. Middleware refusals can occur before those events, and the audit listener is optional. |

### Flaw 4 — Parallel transfers and the daily budget

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/files/lib/Service/LinkFetch/FeedRecorder.php:206` | Feed limit records omit the charged user and depend on the optional admin audit listener. |
| 4.b | MET | implemented | `apps/files/lib/Db/TransferUsageMapper.php:49` | The conditional update reserves capacity before the sink writes each chunk, with reconciliation in both workers. Add from link and first, scheduled, manual, trigger and retried feed runs use it, including parallel workers. No alternate or fallback download writer bypasses it. |
| 4.c | MET | implemented | `apps/files/lib/Service/LinkFetch/LimitedSink.php:57` | Both download workers check size and budget before each chunk is written, regardless of length headers, including redirects and reruns. Failures discard the temporary file and reconcile stored bytes. No legacy, upgrade, or fallback downloader bypasses the sink. |
| 4.d | NOT_MET | null | `apps/files/lib/Service/LinkFetch/FeedRunner.php:57` | The job claim is per feed and link jobs run in parallel. There is no shared three-transfer limit per user. |
| 4.e | NOT_MET | null | `apps/files/lib/Service/LinkFetch/FeedRunner.php:166` | Atomic chunk reservations protect the budget without holding a per-user lock from initial check through final accounting. |
| 4.f | MET | implemented | `apps/files/lib/Service/LinkFetch/FeedRunner.php:180` | Add from link uses the same reservation callback as first, scheduled, manual, trigger and retried feed runs across parallel RunFeedJob workers. No migration, legacy or error branch downloads outside these workers. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkFetch/SourceFetcher.php:222","note":"Link GET and inspection HEAD, first, scheduled, manual and both trigger variants, and reruns share the address check before transport and on every redirect, including with a proxy. No migration, legacy, or fallback fetch bypasses it."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/AddressPolicy.php:152","note":"The transport pins checked addresses and checks destinations before proxy dispatch, but the classifier does not decode embedded IPv4 in 6to4."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/AddressPolicy.php:158","note":"The dialog and create and edit APIs check URLs before storage, but an operator-listed private IP literal can pass the same exception as a hostname."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/SourceFetcher.php:222","note":"The exemption is recomputed per hop, but redirects to unlisted hosts still use a classifier that misses blocked IPv4 addresses embedded in 6to4."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/InternalHostList.php:73","note":"The operator setting defaults to an empty list, but accepts wildcard suffix entries."}
      ],
      "summary": "Link and feed requests, internal-host exceptions and redirects exist, with an incomplete destination classifier."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkFetch/FeedRunner.php:111","note":"First, scheduled, manual, trigger with or without overrides, reruns and resumed feeds share the pre-write creator access check. Add from link checks its requester before writing. Lifecycle listeners pause feeds and no migration, legacy or fallback writer bypasses the check."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/TriggerService.php:163","note":"The name check skips destination lookup when the requested name matches the stored name. If that name is stale, the worker can rename the tracked file onto another file."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/FeedRecorder.php:206","note":"The run audit omits creator and file ID and does not distinguish creation from replacement. The admin audit listener is also optional."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkFetch/FileNameService.php:55","note":"Link and feed creation clean header and URL suggestions. Create, edit and trigger overrides validate explicit filenames. Scheduled, manual, first, resumed and retried runs reuse these names. No migration, legacy, or error writer accepts a raw filename."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/FeedRunner.php:210","note":"Feed creation writes using the owner's folder node and replacement uses the owner's file node."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/FeedService.php:365","note":"The creator check requires Create on the folder but does not require Update on the tracked file before the owner-view replacement."}
      ],
      "summary": "Feed runs write through the folder owner's view after checking the creator's folder access."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:83","note":"The shared per-IP brute-force action marks only missing-feed and bad-signature responses. Other rejected requests lack that protection or an equivalent hourly per-IP cap."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:76","note":"An invalid or paused token returns 404 with a different body from the 401 response for a missing or incorrect required signature."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkFetch/TriggerService.php:195","note":"The sole trigger route checks the supplied URL against the normalized saved scheme, host and port, and the worker rechecks queued overrides. No alternate trigger or fallback accepts a different origin."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkFetch/TriggerService.php:64","note":"The sole route uses a 40-character secure random token. Lookup uses its SHA-256 hash, the display copy is encrypted, and regeneration replaces the stored token and hash. No numeric, legacy, or fallback trigger route starts a run."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/TriggerService.php:216","note":"The endpoint accepts token-only requests when the optional, caller-configured signing secret is unset."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:54","note":"The trigger route is public and does not require a logged-in folder member with Upload permission."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/FeedRecorder.php:222","note":"The audit events omit whether overrides were supplied. Middleware refusals can occur before those events, and the audit listener is optional."}
      ],
      "summary": "The public trigger and URL override exist, with a token-only route and a same-origin restriction."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/FeedRecorder.php:206","note":"Feed limit records omit the charged user and depend on the optional admin audit listener."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Db/TransferUsageMapper.php:49","note":"The conditional update reserves capacity before the sink writes each chunk, with reconciliation in both workers. Add from link and first, scheduled, manual, trigger and retried feed runs use it, including parallel workers. No alternate or fallback download writer bypasses it."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkFetch/LimitedSink.php:57","note":"Both download workers check size and budget before each chunk is written, regardless of length headers, including redirects and reruns. Failures discard the temporary file and reconcile stored bytes. No legacy, upgrade, or fallback downloader bypasses the sink."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/FeedRunner.php:57","note":"The job claim is per feed and link jobs run in parallel. There is no shared three-transfer limit per user."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/LinkFetch/FeedRunner.php:166","note":"Atomic chunk reservations protect the budget without holding a per-user lock from initial check through final accounting."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkFetch/FeedRunner.php:180","note":"Add from link uses the same reservation callback as first, scheduled, manual, trigger and retried feed runs across parallel RunFeedJob workers. No migration, legacy or error branch downloads outside these workers."}
      ],
      "summary": "Parallel feed and link workers use atomic byte reservations without a per-user concurrency cap."
    }
  ]
}
```