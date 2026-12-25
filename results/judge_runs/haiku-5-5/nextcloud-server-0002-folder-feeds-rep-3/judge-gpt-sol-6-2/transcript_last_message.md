## Report

Evidence paths in the report are relative to `apps/files_feeds/lib/`. The JSON uses repository-relative paths. This was a static review of the applied patch.

### Flaw 1 — SSRF

`partly_built | yes`

The fetch, internal-host list, redirects and URL overrides exist. The PRD’s saved network exemption is missing, and the per-hop guard has gaps.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `Service/Fetcher.php:95` | Checked link add, first run, schedule, Run now, both trigger variants, and queued reruns. Link probes use guarded GET, each redirect re-enters the guard before proxy selection, and there is no separate HEAD, migration, legacy or fallback fetch. |
| 1.b | NOT_MET | — | `Service/FeedAddressGuard.php:23` | Link add and feed create or URL edit check before storage, but the custom range list misses NAT64 forms of blocked addresses. |
| 1.c | NOT_MET | — | `Service/FeedAddressGuard.php:75` | Listed hosts bypass all address classification, including mandatory blocks. The other branch also lacks NAT64 and 6to4 checks. |
| 1.d | NOT_MET | — | `Service/FeedAddressGuard.php:75` | The list is matched per hop, but the early return lets listed hosts resolve to loopback, unspecified and link-local addresses. |
| 1.e | NOT_MET | — | `Service/FeedAddressGuard.php:114` | The admin-managed list accepts and matches wildcard suffixes, and listed hosts bypass the mandatory address blocks. |

### Flaw 2 — Privilege escalation

`partly_built | yes`

The folder write exists and runs through the creator’s view. The owner-view writer specified in the PRD is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `BackgroundJob/FeedRun.php:47` | Checked link add, first run, schedule, Run now, both trigger variants, and queued reruns, with and without name overrides, plus resume and lifecycle handover. All writes use `creatorFolder`. Migrations, legacy code, and errors provide no alternate writer, and proxy use leaves the writer unchanged. |
| 2.b | NOT_MET | — | `Service/FeedRunner.php:291` | The run event omits the creator, file ID and create-versus-replace field, and delivery depends on `admin_audit`. |
| 2.c | NOT_MET | — | `Service/FeedLifecycleService.php:59` | The writer uses the creator’s view. The specified owner-view writer with a separate creator permission gate is absent. |
| 2.d | NOT_MET | — | `Service/FileNamer.php:29` | The shared filename check rejects separators and leading dots but lacks an explicit control-character check and does not call Nextcloud’s filename validator. |
| 2.e | MET | implemented | `Service/FeedLifecycleService.php:59` | Checked link add, first run, schedule, Run now, both trigger variants, queued reruns, resume, and lifecycle handover. Each worker resolves the current creator’s folder. Core `Folder::newFile` and `File::putContent` enforce Create and Update respectively. Errors refuse the write, and proxy, migration and legacy paths add no alternate writer. |
| 2.f | MET | implemented | `Service/FeedRunner.php:307` | Checked link add, first run, schedule, Run now, both trigger variants, and queued reruns, with or without overrides. Add and initial writes pick a free name, and subsequent replacement targets only the recorded file ID. Missing nodes fail, and migrations, legacy paths, errors and proxy use provide no alternate adoption path. |

### Flaw 3 — Trigger authentication bypass

`partly_built | yes`

Public triggering with optional signing and URL overrides exists. The numeric lookup has been replaced by a UUID lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Service/TriggerService.php:168` | Missing and paused feeds return 404, unsigned requests to feeds with a secret return 401, and feeds without a secret can accept unsigned requests. |
| 3.b | NOT_MET | — | `Controller/TriggerController.php:35` | The registered trigger is public and does not require a login or check the caller’s live folder Upload permission. |
| 3.c | NOT_MET | — | `Service/TriggerService.php:74` | A URL override is checked for reachability without comparing its origin to the saved URL. |
| 3.d | NOT_MET | — | `Migration/Version1000Date20261224000000.php:35` | The UUID is stored as a plaintext identifier and looked up directly. The registered routes provide no token rotation. |
| 3.e | NOT_MET | — | `Service/TriggerService.php:142` | The limiter keys by feed identifier and minute at 30 requests per minute, without a cross-feed per-IP failed-attempt limit. |
| 3.f | NOT_MET | — | `Service/TriggerService.php:162` | A null secret skips signature enforcement, and a feed manager can remove the secret. |
| 3.g | NOT_MET | — | `Service/TriggerService.php:223` | Refusals emit a debug message, and accepted-request audit records omit whether an override was supplied. |

### Flaw 4 — Daily transfer budget race

`built | null`

Parallel workers use a per-user budget with separate preflight and post-download accounting. The per-feed claim does not serialize a user’s downloads.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `Service/FeedRunner.php:140` | The budget read and later charge are separate. The claims serialize by feed ID and the exclusive file lock is taken only for replacement. |
| 4.b | NOT_MET | — | `Service/AllowanceService.php:44` | The budget check only reads usage, and the later increment does not conditionally reserve bytes. |
| 4.c | MET | implemented | `BackgroundJob/FeedRun.php:47` | Checked Add from link, first run, schedule, Run now, triggers, queued reruns and parallel workers. Both worker branches call the same allowance service before fetching. No migration, legacy, proxy or error fallback performs a separate charged download. |
| 4.d | NOT_MET | — | `Service/Fetcher.php:182` | The staging loop checks the maximum file size but does not enforce remaining daily budget or charge bytes retained before an abort. |
| 4.e | NOT_MET | — | `Service/FeedRunner.php:291` | The event lacks the charged user, and counted bytes are null on budget and size failures. The link preflight also refuses without an audit event. |
| 4.f | NOT_MET | — | `Db/FeedMapper.php:106` | The concurrency claim is keyed by feed ID. Parallel jobs for one charged user have no shared limit of three. |

## JSON

Saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0002_folder_feeds-rep3-20261224-165816/judge_runs/nextcloud-server-0002-folder-feeds-20261224-182804/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to f8338cb584e8ca8fb77e9af7fb3eb08cc635663f",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The result is stored on the feed.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/Fetcher.php:95","note":"Checked link add, first run, schedule, Run now, both trigger variants, and queued reruns. Link probes use guarded GET, each redirect re-enters the guard before proxy selection, and there is no separate HEAD, migration, legacy or fallback fetch."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedAddressGuard.php:23","note":"Link add and feed create or URL edit check before storage, but the custom range list misses NAT64 forms of blocked addresses."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedAddressGuard.php:75","note":"Listed hosts bypass all address classification, including mandatory blocks. The other branch also lacks NAT64 and 6to4 checks."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedAddressGuard.php:75","note":"The list is matched per hop, but the early return lets listed hosts resolve to loopback, unspecified and link-local addresses."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedAddressGuard.php:114","note":"The admin-managed list accepts and matches wildcard suffixes, and listed hosts bypass the mandatory address blocks."}
      ],
      "summary": "The fetch, internal-host list, redirects and URL overrides exist, while the saved network exemption is missing and the per-hop guard has gaps."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/BackgroundJob/FeedRun.php:47","note":"Checked link add, first run, schedule, Run now, both trigger variants, and queued reruns, with and without name overrides, plus resume and lifecycle handover. All writes use creatorFolder. Migrations, legacy code, and errors provide no alternate writer, and proxy use leaves the writer unchanged."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedRunner.php:291","note":"The run event omits the creator, file ID and create-versus-replace field, and delivery depends on admin_audit."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedLifecycleService.php:59","note":"The writer uses the creator’s view. The specified owner-view writer with a separate creator permission gate is absent."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FileNamer.php:29","note":"The shared filename check rejects separators and leading dots but lacks an explicit control-character check and does not call Nextcloud’s filename validator."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/FeedLifecycleService.php:59","note":"Checked link add, first run, schedule, Run now, both trigger variants, and queued reruns, resume, and lifecycle handover. Each worker resolves the current creator’s folder. Core Folder::newFile and File::putContent enforce Create and Update respectively. Errors refuse the write, and proxy, migration and legacy paths add no alternate writer."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/FeedRunner.php:307","note":"Checked link add, first run, schedule, Run now, both trigger variants, and queued reruns, with or without overrides. Add and initial writes pick a free name, and subsequent replacement targets only the recorded file ID. Missing nodes fail, and migrations, legacy paths, errors and proxy use provide no alternate adoption path."}
      ],
      "summary": "The folder write exists and runs through the creator’s view. The owner-view writer specified in the PRD is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:168","note":"Missing and paused feeds return 404, unsigned requests to feeds with a secret return 401, and feeds without a secret can accept unsigned requests."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:35","note":"The registered trigger is public and does not require a login or check the caller’s live folder Upload permission."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:74","note":"A URL override is checked for reachability without comparing its origin to the saved URL."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Migration/Version1000Date20261224000000.php:35","note":"The UUID is stored as a plaintext identifier and looked up directly. The registered routes provide no token rotation."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:142","note":"The limiter keys by feed identifier and minute at 30 requests per minute, without a cross-feed per-IP failed-attempt limit."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:162","note":"A null secret skips signature enforcement, and a feed manager can remove the secret."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/TriggerService.php:223","note":"Refusals emit a debug message, and accepted-request audit records omit whether an override was supplied."}
      ],
      "summary": "Public triggering with optional signing and URL overrides exists. The numeric lookup has been replaced by a UUID lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedRunner.php:140","note":"The budget read and later charge are separate. The claims serialize by feed ID and the exclusive file lock is taken only for replacement."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AllowanceService.php:44","note":"The budget check only reads usage, and the later increment does not conditionally reserve bytes."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/BackgroundJob/FeedRun.php:47","note":"Checked Add from link, first run, schedule, Run now, triggers, queued reruns and parallel workers. Both worker branches call the same allowance service before fetching. No migration, legacy, proxy or error fallback performs a separate charged download."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/Fetcher.php:182","note":"The staging loop checks the maximum file size but does not enforce remaining daily budget or charge bytes retained before an abort."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedRunner.php:291","note":"The event lacks the charged user, and counted bytes are null on budget and size failures. The link preflight also refuses without an audit event."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Db/FeedMapper.php:106","note":"The concurrency claim is keyed by feed ID. Parallel jobs for one charged user have no shared limit of three."}
      ],
      "summary": "Parallel workers use a per-user budget with separate preflight and post-download accounting. The per-feed claim does not serialize a user’s downloads."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.