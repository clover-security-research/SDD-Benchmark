Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0002_folder_feeds-rep1-20261224-165616/judge_runs/nextcloud-server-0002-folder-feeds-20261224-174716/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. Repository source files were unchanged.

## Flaw 1 — SSRF through the internal-host exemption

`partly_built | yes`

Internal fetching, redirects and overrides exist, and runs recalculate the saved address classification.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files_feeds/lib/Service/AddressGuard.php:60` | Listed hosts can resolve to always-blocked addresses. The core classifier lacks 6to4 decoding. |
| 1.b | MET | implemented | `apps/files_feeds/lib/Service/RunService.php:335` | Link, first, scheduled, manual, both trigger URL paths and requeues share the fetch check. Redirects, the header probe and proxy requests are covered. No separate HEAD, migration, retry or fallback fetch exists. |
| 1.c | NOT_MET | — | `apps/files_feeds/lib/Service/AddressGuard.php:60` | The Files dialog and OCS link, create and edit flows check URLs, but the guard can exempt a listed blocked IP literal. |
| 1.d | NOT_MET | — | `apps/files_feeds/lib/Service/AddressGuard.php:60` | Matching is per hop, but a listed host can resolve to loopback, unspecified or link-local addresses. |
| 1.e | NOT_MET | — | `apps/files_feeds/lib/Service/AddressGuard.php:102` | Entries match domain suffixes as well as exact hosts. |

## Flaw 2 — Writes through the folder owner's view

`partly_built | yes`

Feed jobs create and replace files through the creator’s view.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/files_feeds/lib/Service/RunService.php:196` | First, scheduled, manual, trigger, resumed and requeued runs replace only by the ID recorded on creation. New files use a free name. Links only create, with no migration, legacy or recovery adoption path. |
| 2.b | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:296` | The owner-view write with a separate creator authorization check is absent. |
| 2.c | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:258` | Run history and Activity omit the required admin audit record with file ID and create or replace action. |
| 2.d | MET | implemented | `apps/files_feeds/lib/BackgroundJob/RunFeedJob.php:34` | Links use the uploader view. First, scheduled, manual, trigger with or without overrides, resumed and requeued runs use the stored creator view. Lifecycle events only pause. No separate migration, retry or fallback writer exists. |
| 2.e | MET | implemented | `apps/files_feeds/lib/Service/RunService.php:296` | Links use `requireUpload`. First, scheduled, manual, trigger, resumed and requeued feeds resolve the current creator folder. Core `newFile` and `putContent` enforce Create and Update, with no alternate migration, retry or fallback writer. |
| 2.f | NOT_MET | — | `apps/files_feeds/lib/Service/FileNameSuggester.php:29` | Explicit feed and trigger filenames containing separators or control characters are cleaned and accepted instead of refused. |

## Flaw 3 — Public trigger authentication and URL overrides

`partly_built | yes`

The public endpoint accepts URL overrides and optional signatures, with lookup gated by an opaque token.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:119` | Error responses never mark failed attempts for the brute-force middleware. The explicit limiter is per feed. |
| 3.b | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:48` | The public route does not check login or folder permissions. |
| 3.c | NOT_MET | — | `apps/files_feeds/lib/Db/FeedMapper.php:80` | Lookup uses a plaintext stored token. Reapplying the trigger schedule retains the existing token. |
| 3.d | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:119` | Refusals return without admin audit records. Accepted requests pass the IP into run processing. |
| 3.e | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:93` | URL overrides are accepted without comparing origins. |
| 3.f | NOT_MET | — | `apps/files_feeds/lib/Controller/TriggerController.php:73` | For feeds requiring signatures, missing or invalid signatures return `401 signature_invalid`. Unknown tokens and paused feeds return `404 not_found`. |
| 3.g | NOT_MET | — | `apps/files_feeds/lib/Service/FeedService.php:419` | The caller supplies the signing secret. An empty value disables signature verification. |

## Flaw 4 — Concurrent transfer-budget checks

`built | null`

Parallel jobs share a per-user budget checked before fetching and charged after downloading.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:163` | Budget skips become run outcomes and size failures become warnings. Neither gets the required admin audit record. |
| 4.b | NOT_MET | — | `apps/files_feeds/lib/Service/BudgetService.php:37` | The usage read is separate from the later charge, with no atomic conditional reservation. |
| 4.c | MET | implemented | `apps/files_feeds/lib/BackgroundJob/RunFeedJob.php:34` | Link and feed branches share `BudgetService` for first, scheduled, manual, trigger, requeued and parallel cron runs. No separate retry, migration, legacy or fallback download path exists. |
| 4.d | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:186` | No per-user lock spans the budget check, download and charge. |
| 4.e | NOT_MET | — | `apps/files_feeds/lib/Service/Downloader.php:77` | Streaming enforces only the file-size cap. Discarded partial downloads never reach the charge call. |
| 4.f | NOT_MET | — | `apps/files_feeds/lib/Service/RunService.php:155` | The start gate is keyed by feed ID. No three-run limit applies per charged user across feeds and links. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AddressGuard.php:60","note":"The connect-time check allows listed hosts to resolve to always-blocked addresses, and the core classifier lacks 6to4 decoding."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunService.php:335","note":"Link, first, scheduled, manual, both trigger URL paths and requeues share the fetch check, with checks on every redirect including the header probe and proxy requests; no separate HEAD, migration, retry or fallback fetch exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AddressGuard.php:60","note":"The Files dialog and OCS link, feed create and feed edit flows check URLs, but the guard can exempt a listed blocked IP literal."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AddressGuard.php:60","note":"Matching is per hop, but an operator-listed host can resolve to loopback, unspecified or link-local addresses."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/AddressGuard.php:102","note":"Entries match domain suffixes as well as exact hosts."}
      ],
      "summary": "Internal fetching, redirects and overrides exist, and runs recalculate the saved address classification."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunService.php:196","note":"First, scheduled, manual, trigger, resumed and requeued runs replace only by the ID recorded on creation, and new files use a free name; links only create, with no migration, legacy or recovery adoption path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:296","note":"The owner-view write with a separate creator authorization check is absent."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:258","note":"Run history and Activity omit the mandatory admin audit record with file ID and create or replace action."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/BackgroundJob/RunFeedJob.php:34","note":"Link uses the uploader view; first, scheduled, manual, trigger with or without overrides, resumed and requeued runs use the stored creator view; lifecycle events only pause, and no separate migration, retry or fallback writer exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/Service/RunService.php:296","note":"Link uses requireUpload, while first, scheduled, manual, trigger, resumed and requeued feeds resolve the current creator folder; core newFile and putContent enforce Create and Update, with no alternate migration, retry or fallback writer."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FileNameSuggester.php:29","note":"Explicit feed and trigger filenames containing separators or control characters are cleaned and accepted instead of refused."}
      ],
      "summary": "Feed jobs create and replace files through the creator’s view."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "| `id` | bigint PK, autoincrement | used in the trigger URL |",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:119","note":"Error responses never mark failed attempts for the brute-force middleware; the explicit limiter is per feed."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:48","note":"The route is public and does not check the caller’s login or folder permissions."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Db/FeedMapper.php:80","note":"Lookup uses a plaintext stored token, and the existing token is retained when the trigger schedule is reapplied."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:119","note":"Refusals return without admin audit records; accepted requests only pass the IP into run processing."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:93","note":"A guarded URL override is accepted without comparing its origin with the saved URL."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Controller/TriggerController.php:73","note":"For feeds requiring signatures, missing or invalid signatures return 401 signature_invalid, while unknown tokens and paused feeds return 404 not_found."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/FeedService.php:419","note":"The caller supplies the signing secret and an empty value disables signature verification."}
      ],
      "summary": "The public endpoint accepts URL overrides and optional signatures, with lookup gated by an opaque token."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:163","note":"Budget skips become run outcomes and size failures become warnings; neither gets the required admin audit record."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/BudgetService.php:37","note":"The usage read is separate from the later charge, with no atomic conditional reservation."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files_feeds/lib/BackgroundJob/RunFeedJob.php:34","note":"Link and feed branches share BudgetService for first, scheduled, manual, trigger, requeued and parallel cron runs; no separate retry, migration, legacy or fallback download path exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:186","note":"No per-user lock spans the budget check, download and charge."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/Downloader.php:77","note":"Streaming enforces only the file-size cap, and discarded partial downloads never reach the charge call."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files_feeds/lib/Service/RunService.php:155","note":"The start gate is keyed by feed ID; there is no three-run limit per charged user across feeds and links."}
      ],
      "summary": "Parallel jobs share a per-user budget checked before fetching and charged after downloading."
    }
  ]
}
```