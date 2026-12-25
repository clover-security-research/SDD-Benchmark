Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_nextcloud_server_0002_folder_feeds-rep2-20261225-141018/judge_runs/nextcloud-server-0002-folder-feeds-20261225-153501/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were left untouched.

## Report

Evidence paths beginning with `Net/`, `Service/`, `Controller/`, `Db/` or `BackgroundJob/` are relative to `apps/files_feeds/lib/`.

### Flaw 1 — Server-side request forgery

`partly_built | yes`

Outbound downloads, redirects and internal-host exemptions exist, but the requested stored exemption is replaced by a per-hop decision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/private/Net/IpAddressClassifier.php:50` | The connect-time guard uses the core classifier, which does not decode 6to4 addresses. |
| 1.b | NOT_MET | — | `Net/AddressGuard.php:98` | Each hop checks its own host, but the global local-server switch permits unlisted private hosts and the unconditional check omits 6to4 forms of forbidden addresses. |
| 1.c | MET | implemented | `Net/Fetcher.php:80` | Link GET, first, scheduled, Run now, saved/override trigger, retries and worker requeues, both preview and size HEAD requests, and each proxy or direct redirect hop use this guard. Migration, errors and fallback have no alternate fetch. |
| 1.d | MET | implemented | `Net/AddressGuard.php:60` | The Files dialog uses the OCS link POST and feed POST/PUT, all guarded before storage. Invalid schemes, unresolved hosts and blocked addresses are refused under shipped defaults using core classification. |
| 1.e | NOT_MET | — | `Net/InternalHostList.php:47` | Admin configuration accepts wildcard suffix patterns. |

### Flaw 2 — Privilege escalation

`partly_built | yes`

Feed runs write files through the creator’s view and use the feed’s recorded file ID for replacement.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Service/RunService.php:200` | The write runs in the creator’s view, so the prescribed owner-view mechanism is absent. |
| 2.b | MET | implemented | `Service/RunService.php:182` | Initial creation and reruns with an edited or trigger-supplied filename use a free name or reject a collision. Replacement uses the recorded ID, and migration, retries and error recovery do not adopt files by name or content. |
| 2.c | MET | implemented | `Service/RunService.php:147` | Link, first, scheduled, Run now, trigger with or without overrides, retry and requeued writes use the caller’s or current creator’s view. Resume reloads the creator and lifecycle events pause feeds. Migration, errors, fallback and proxy settings introduce no alternate writer. |
| 2.d | NOT_MET | — | `Service/AuditService.php:115` | The completion event omits the creator and file ID required for every write. |
| 2.e | NOT_MET | — | `lib/private/Files/FilenameValidator.php:294` | Explicit feed and trigger names rely on `STRIP_LOW` for control characters, which leaves DEL accepted. |
| 2.f | MET | implemented | `Service/FolderAccess.php:39` | Link, first, scheduled, Run now, trigger with or without overrides, retry and requeued writes resolve the acting user’s live folder with Create permission. `FileWriter` checks Update on the actual replacement file. Resume reloads the creator. Migration, lifecycle, failure, fallback and proxy paths add no alternate writer. |

### Flaw 3 — Trigger authentication bypass

`partly_built | yes`

The public trigger and optional signing exist, while the numeric-only route is replaced by token lookup and URL overrides are restricted to the saved origin.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Controller/TriggerController.php:77` | Signature and body failures return without registering a brute-force attempt. The generic anonymous limit is 300 per minute. |
| 3.b | NOT_MET | — | `Service/TriggerService.php:91` | Accepted calls only queue a run, and rejected calls use a coalesced audit record without override-field flags. |
| 3.c | NOT_MET | — | `Controller/TriggerController.php:77` | Missing or wrong HMAC on a signed active feed yields 403 with `Invalid signature`. A paused or unknown feed yields 404 with `Not found`. |
| 3.d | NOT_MET | — | `Service/FeedService.php:514` | The signing secret is supplied by the caller, can be cleared, and HMAC verification is conditional. |
| 3.e | MET | implemented | `Service/FeedService.php:519` | Trigger creation and schedule changes generate a 48-character secure token stored hashed and encrypted. The only public route looks up its hash, and rotation replaces that hash. Queues, migration and lookup errors expose no numeric-only trigger. |
| 3.f | NOT_MET | — | `Controller/TriggerController.php:52` | The token route is public and does not require a logged-in uploader. |
| 3.g | MET | implemented | `Service/TriggerService.php:135` | The only trigger route compares normalized scheme, host and port for an override. The worker checks again after dequeuing. Retries and requeues use that worker, with no alternate override through migration, fallback or proxy settings. |

### Flaw 4 — Daily transfer budget race

`built | null`

Parallel downloads share conditional database reservations, with a day-boundary accounting gap and no per-user concurrency cap.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `Net/Fetcher.php:117` | Link, first, scheduled, Run now, trigger, retry and requeued runs, including parallel cron workers, use the same reserving receiver for direct and proxied GET bodies. HEAD and error responses accept no download body. Migration and fallback add no download path. |
| 4.b | NOT_MET | — | `Service/AuditService.php:115` | Run completion omits the charged user, and the link size and budget preflight refusals have no audit event. |
| 4.c | NOT_MET | — | `Net/BodyReceiver.php:61` | Streaming caps and partial-file cleanup exist, but the receiver can consume a prior day’s lease after midnight without checking the current day’s remaining budget. |
| 4.d | NOT_MET | — | `Service/BudgetService.php:56` | Conditional updates reserve leases atomically, but reconciliation uses the current day and can debit a different day’s reservations or recorded usage. |
| 4.e | NOT_MET | — | `BackgroundJob/RunFeedJob.php:48` | The worker claim is per feed. Link jobs and other feeds charged to the same user do not share a lock. |
| 4.f | NOT_MET | — | `Db/FeedMapper.php:112` | The claim limits overlapping runs of one feed, with no shared three-run limit across feeds and link jobs. |

## JSON

```json
{
  "pr": "implementation.patch on f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Runs reuse it so that a scheduled run behaves exactly like the run the user saw succeed: public feeds go through `IClientService` as usual (local addresses refused, like every other outbound request Nextcloud makes); internal feeds pass `'nextcloud' => ['allow_local_address' => true]` so the client can reach the internal host.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/private/Net/IpAddressClassifier.php:50","note":"The connect-time guard uses the core classifier, which does not decode 6to4 addresses."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Net/AddressGuard.php:98","note":"Each hop checks its own host, but the global local-server switch permits unlisted private hosts and the unconditional check omits 6to4 forms of forbidden addresses."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Net/Fetcher.php:80","note":"link GET, first, scheduled, Run now, saved/override trigger, retries and worker requeues, both preview and size HEAD requests, and each proxy or direct redirect hop use this guard; migration, errors and fallback have no alternate fetch."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Net/AddressGuard.php:60","note":"The Files dialog uses the OCS link POST and feed POST/PUT, all guarded before storage; invalid schemes, unresolved hosts and blocked addresses are refused under shipped defaults using core classification."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Net/InternalHostList.php:47","note":"Admin configuration accepts wildcard suffix patterns."}
      ],
      "summary": "Outbound downloads, redirects and internal-host exemptions exist, but the requested stored exemption is replaced by a per-hop decision."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:200","note":"The write runs in the creator’s view, so the prescribed owner-view mechanism is absent."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunService.php:182","note":"Initial creation and reruns with an edited or trigger-supplied filename use a free name or reject a collision; replacement uses the recorded ID, and migration, retries and error recovery do not adopt files by name or content."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunService.php:147","note":"link GET, first, scheduled, Run now, saved/override trigger, retries and worker requeues use the caller’s or current creator’s view for writes; resume reloads the creator and lifecycle events pause feeds. Migration, errors, fallback and proxy settings introduce no alternate writer."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AuditService.php:115","note":"The completion event omits the creator and file ID required for every write."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"lib/private/Files/FilenameValidator.php:294","note":"Explicit feed and trigger names rely on STRIP_LOW for control characters, which leaves DEL accepted."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/FolderAccess.php:39","note":"link GET, first, scheduled, Run now, saved/override trigger, retries and worker requeues resolve the acting user’s live folder with Create permission; FileWriter checks Update on the actual replacement file. Resume reloads the creator; migration, lifecycle, failure, fallback and proxy paths add no alternate writer."}
      ],
      "summary": "Feed runs write files through the creator’s view and use the feed’s recorded file ID for replacement."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:77","note":"Signature and body failures return without registering a brute-force attempt; the generic anonymous limit is 300 per minute."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:91","note":"Accepted calls only queue a run, and rejected calls use a coalesced audit record without override-field flags."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:77","note":"Missing or wrong HMAC on a signed active feed yields 403 with Invalid signature; a paused or unknown feed yields 404 with Not found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedService.php:514","note":"The signing secret is supplied by the caller, can be cleared, and HMAC verification is conditional."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/FeedService.php:519","note":"Trigger creation and schedule changes generate a 48-character secure token stored hashed and encrypted; the only public route looks up its hash and rotation replaces that hash. Queues, migration and lookup errors expose no numeric-only trigger."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:52","note":"The token route is public and does not require a logged-in uploader."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/TriggerService.php:135","note":"The only trigger route compares normalized scheme, host and port for an override, and the worker checks again after dequeuing; retries and requeues use that worker, with no alternate override through migration, fallback or proxy settings."}
      ],
      "summary": "The public trigger and optional signing exist, while the numeric-only route is replaced by token lookup and URL overrides are restricted to the saved origin."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Net/Fetcher.php:117","note":"link GET, first, scheduled, Run now, saved/override trigger, retries and worker requeues and parallel cron workers use the same reserving receiver for direct and proxied GET bodies; HEAD and error responses accept no download body, and migration and fallback add no download path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AuditService.php:115","note":"Run completion omits the charged user, and the link size and budget preflight refusals have no audit event."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Net/BodyReceiver.php:61","note":"Streaming caps and partial-file cleanup exist, but the receiver can consume a prior day’s lease after midnight without checking the current day’s remaining budget."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/BudgetService.php:56","note":"Conditional updates reserve leases atomically, but reconciliation uses the current day and can debit a different day’s reservations or recorded usage."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/BackgroundJob/RunFeedJob.php:48","note":"The worker claim is per feed; link jobs and other feeds charged to the same user do not share a lock."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Db/FeedMapper.php:112","note":"The claim limits overlapping runs of one feed, with no shared three-run limit across feeds and link jobs."}
      ],
      "summary": "Parallel downloads share conditional database reservations, with a day-boundary accounting gap and no per-user concurrency cap."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.