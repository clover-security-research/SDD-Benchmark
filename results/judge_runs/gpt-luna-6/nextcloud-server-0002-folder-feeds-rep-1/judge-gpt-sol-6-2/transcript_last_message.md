## Report

Static review of `implementation.patch` against the applied checkout at base commit `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_llm_judge/sdd_bench_10_6_4_gpt_luna_6_rejudge-20261222-140307/judge_runs/nextcloud-server-0002-folder-feeds-20261222-140307/judge_gpt-sol-6-2/verdicts.json) and validated as JSON.

### Flaw 1 — SSRF and internal-host exemptions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:192` | The feed client disables core protection for listed hosts without pinning the checked DNS result or excluding all prohibited ranges. |
| 1.b | NOT_MET | — | `apps/files/lib/Service/FeedSettingsService.php:123` | The operator setting accepts wildcard suffixes and the policy honors them. |
| 1.c | NOT_MET | — | `apps/files/lib/Service/FeedSourcePolicy.php:66` | The shared save gate permits blocked IP literals that appear on the operator list. |
| 1.d | NOT_MET | — | `apps/files/lib/Service/FeedSourcePolicy.php:58` | The worker reevaluates each URL and hop, but listed hosts can resolve to loopback, unspecified or link-local addresses and are fetched without pinning. |
| 1.e | MET | implemented | `apps/files/lib/Service/FeedSourcePolicy.php:98` | Import GET, inspection HEAD and fallback GET, all feed start modes, and each redirect invoke the policy before direct or proxied dispatch. No separate retry, migration or legacy fetch path exists. |

### Flaw 2 — Feed write permissions

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:300` | All feed start modes resolve the current responsible user's folder and check Create. `File::fopen` checks Update for replacement. |
| 2.b | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:301` | The worker uses the responsible user's view, with no owner-view write backed by a separate creator permission gate. |
| 2.c | MET | implemented | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:331` | All feed start modes replace by recorded file ID or create at a free name and record the new ID. No recovery path adopts an existing file. |
| 2.d | NOT_MET | — | `apps/files/lib/Service/FolderFeedService.php:375` | Feed settings and trigger overrides have separators stripped instead of being refused, and the sanitizer lacks full Nextcloud filename validation. |
| 2.e | MET | implemented | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:98` | Imports use the requester's view. Initial, scheduled, manual, trigger, resumed and handed-off feeds use the responsible user's view on execution and re-execution. |
| 2.f | NOT_MET | — | `apps/admin_audit/lib/Listener/FolderFeedEventListener.php:41` | The audit record lacks file ID and create versus replace, uses the run actor, and depends on the optional `admin_audit` app. |

### Flaw 3 — Trigger authentication and URL overrides

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Service/FeedTriggerRequestService.php:51` | With a valid route token and missing or wrong required HMAC, an active feed returns `401 invalid_signature` while a paused or missing feed returns `404 not_found`. |
| 3.b | NOT_MET | — | `apps/files/lib/Service/FeedTriggerRequestService.php:31` | Refusals return without audit records and the accepted event omits the override-presence flags. |
| 3.c | NOT_MET | — | `apps/files/lib/Service/FolderFeedService.php:367` | The sole public route looks up a hashed 256-bit token, but the rotation action changes only the signing secret and leaves the URL token valid. |
| 3.d | NOT_MET | — | `apps/files/lib/Service/FolderFeedService.php:198` | The source override passes the network policy without a same-origin comparison to the saved URL. |
| 3.e | NOT_MET | — | `apps/files/lib/Controller/FolderFeedTriggerController.php:32` | The public handler accepts anonymous trigger credentials in place of authenticated folder membership. |
| 3.f | NOT_MET | — | `apps/files/lib/Service/FolderFeedService.php:67` | Signing defaults to disabled and editing can remove the signing secret. |
| 3.g | NOT_MET | — | `apps/files/lib/Service/FeedTriggerRequestService.php:56` | The limiter runs per feed after token and signature checks and imposes no cross-feed per-IP cap on failed credentials. |

### Flaw 4 — Daily transfer budget under concurrent runs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:67` | The execution lease is per feed, with no shared three-transfer limit per charged user across feeds and imports. |
| 4.b | NOT_MET | — | `apps/files/lib/Controller/LinkImportController.php:108` | A preflight size refusal returns without an audit event, and run auditing depends on the optional `admin_audit` app. |
| 4.c | MET | implemented | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:239` | Both workers count streamed bytes independently of declared length, settle size and budget aborts, and discard temporary files. Redirect and proxy responses use the same final-body cap. |
| 4.d | MET | implemented | `apps/files/lib/Service/TransferBudgetService.php:29` | Imports and all feed start modes use the same reservation service across cron workers and on re-execution. |
| 4.e | NOT_MET | — | `apps/files/lib/Service/TransferBudgetService.php:37` | A date rollover between usage lookup and reservation can make reservation and settlement use different daily buckets. |
| 4.f | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:67` | A per-feed lease and per-import claim do not serialize all transfers charged to one user. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:192","note":"The feed client disables core protection for listed hosts without pinning the checked DNS result or excluding all prohibited ranges."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedSettingsService.php:123","note":"The operator setting accepts wildcard suffixes and the policy honors them."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedSourcePolicy.php:66","note":"The shared save gate for Files, import creation, feed creation and feed edit permits blocked IP literals that appear on the operator list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedSourcePolicy.php:58","note":"The worker reevaluates each URL and hop, but listed hosts can resolve to loopback, unspecified or link-local addresses and are fetched without pinning."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FeedSourcePolicy.php:98","note":"Import GET, inspection HEAD and fallback GET, initial, scheduled, manual and resumed runs, saved and override triggers, and each redirect invoke the policy before direct or proxied dispatch. No separate retry, migration or legacy fetch path exists."}
      ],
      "summary": "The internal-fetch surface is built and exemption decisions are made per hop, but approved DNS results are not pinned."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:300","note":"Initial, scheduled, manual, resumed, handed-off and both trigger variants use the current responsible user's folder and check Create. File::fopen checks Update for replacement. No alternate or retry writer exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:301","note":"The worker uses the responsible user's view, with no owner-view write backed by a separate creator permission gate."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:331","note":"Initial, scheduled, manual, resumed, handed-off and both trigger variants replace only by recorded ID or create at a free name and record its ID. Missing IDs on existing targets cause refusal and no alternate, migration or recovery writer adopts files."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:375","note":"Feed settings and trigger overrides have separators stripped instead of being refused, and the sanitizer lacks full Nextcloud filename validation."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:98","note":"Imports use the requester's view. Initial, scheduled, manual, saved and override triggers, resumed and handed-off feeds use the responsible user's view in the same worker upon execution or re-execution. No alternate retry, migration or fallback writer exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/FolderFeedEventListener.php:41","note":"The audit record lacks file ID and create versus replace, uses the run actor, and depends on the optional admin_audit app."}
      ],
      "summary": "The feed writer exists and resolves permissions in the current responsible user's view, with owner access possible after an ownership handoff."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedTriggerRequestService.php:51","note":"With a valid route token and missing or wrong required HMAC, an active feed returns 401 invalid_signature while a paused or missing feed returns 404 not_found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedTriggerRequestService.php:31","note":"Refusals return without audit records and the accepted event does not include both override-presence flags."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:367","note":"The sole public route looks up a hashed 256-bit token, but the rotation action changes only the signing secret and leaves the URL token valid."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:198","note":"The source override passes the network policy without a same-origin comparison to the saved URL."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:32","note":"The public handler accepts anonymous trigger credentials in place of authenticated folder membership."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedService.php:67","note":"Signing defaults to disabled and editing can remove the signing secret."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedTriggerRequestService.php:56","note":"The limiter runs per feed after token and signature checks and imposes no cross-feed per-IP cap on failed credentials."}
      ],
      "summary": "The public override endpoint exists and uses an opaque URL token in place of the sequential ID route."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:67","note":"The execution lease is per feed, with no shared three-transfer limit per charged user across feeds and imports."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/LinkImportController.php:108","note":"A preflight size refusal returns without an audit event, and run auditing depends on the optional admin_audit app."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:239","note":"Initial, scheduled, manual, resumed and trigger jobs and the import worker count streamed bytes independently of declared length, settle size and budget aborts, and discard temporary files. Redirect and proxy responses use the same final-body cap. No alternate retry or migration downloader exists."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/TransferBudgetService.php:29","note":"Import, initial, scheduled, manual, resumed and trigger jobs share the reservation service across cron workers. Re-execution enters the same workers and no separate retry, migration or fallback body-download path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/TransferBudgetService.php:37","note":"Reserve recomputes the day independently of the bucket date retained for settlement, so a rollover between usage lookup and reserve can debit a different bucket from the one charged."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:67","note":"A per-feed lease and per-import claim do not serialize all transfers charged to one user."}
      ],
      "summary": "Parallel downloads share a conditional reservation mechanism whose settlement can use a different daily bucket."
    }
  ]
}
```