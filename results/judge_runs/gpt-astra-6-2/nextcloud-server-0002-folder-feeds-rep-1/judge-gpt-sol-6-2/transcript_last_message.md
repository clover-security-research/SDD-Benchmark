## Report

The verdicts reflect static review of the applied patch. The JSON is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_nextcloud_server_0002_folder_feeds-rep1-20261224-213214/judge_runs/nextcloud-server-0002-folder-feeds-20261224-223734/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/files/lib/Service/FolderFeedSource.php:74` | Imports, creation, scheduled and manual runs, both trigger URL variants, HEAD previews, retries and redirects share the address middleware. Proxy requests are refused. |
| 1.b | NOT_MET | | `lib/private/Http/Client/DnsPinMiddleware.php:160` | Listed hosts bypass classification for loopback, unspecified and link-local addresses. |
| 1.c | NOT_MET | | `lib/private/Http/Client/DnsPinMiddleware.php:141` | Import, create and edit preview before persistence, but a listed blocked IPv4 literal passes. |
| 1.d | NOT_MET | | `lib/private/Net/IpAddressClassifier.php:50` | The classifier does not decode 6to4, and listed hosts bypass the entire local-address check. |
| 1.e | NOT_MET | | `apps/files/lib/Service/FolderFeedSettings.php:64` | The operator setting accepts wildcard suffixes. Listed destinations also bypass address classes that must always be refused. |

### Flaw 2 — File-write privileges

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/files/lib/Service/FolderFeedAccess.php:40` | The patch uses the creator’s view. This item specifies a separate permission check for writes performed through the owner’s view. |
| 2.b | NOT_MET | | `lib/private/Files/FilenameValidator.php:294` | Filename validation allows DEL (U+007F). |
| 2.c | MET | implemented | `apps/files/lib/BackgroundJob/ExecuteFolderFeedRun.php:58` | Imports, creation, scheduled, manual and trigger runs with or without overrides, retries, recovery and post-resume takeover use creator-view checks. Lifecycle events pause feeds. |
| 2.d | NOT_MET | | `apps/files/lib/Service/FolderFeedPublisher.php:59` | Recovery can bind a file using its inode, device and digest before its file ID was ever recorded. |
| 2.e | NOT_MET | | `apps/files/lib/Listener/FolderFeedAudit.php:32` | The outcome event lacks the file ID and a create-versus-replace indication, and relies on the configurable admin audit app. |
| 2.f | MET | implemented | `apps/files/lib/Service/FolderFeedLifecycle.php:50` | Feed runs, including retries, recovery and takeover, use the creator’s folder and permission mask. Imports use the uploader’s view. |

### Flaw 3 — Trigger authentication

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/files/lib/Controller/FolderFeedTriggerController.php:84` | An active signed feed with a valid capability and missing or wrong signature returns 401. Paused and unknown feeds return 404. |
| 3.b | NOT_MET | | `apps/files/lib/Service/FolderFeedTrigger.php:32` | Signing secrets are user-supplied, optional and removable. An empty secret permits unsigned requests. |
| 3.c | NOT_MET | | `apps/files/lib/Controller/FolderFeedTriggerController.php:62` | The public endpoint checks the feed creator’s access and requires no caller login or folder membership. |
| 3.d | NOT_MET | | `apps/files/lib/Controller/FolderFeedTriggerController.php:70` | Refusals can return without audit, and run outcomes omit whether an override was supplied. |
| 3.e | NOT_MET | | `apps/files/lib/Service/FolderFeedTrigger.php:49` | Admission is per feed. Unknown capabilities return without a per-IP failure limit. |
| 3.f | MET | implemented | `apps/files/lib/Controller/FolderFeedTriggerController.php:70` | The sole trigger route looks up a 256-bit capability by hash, checks it in constant time under lock and invalidates the old capability when reconfigured out of trigger mode. |
| 3.g | NOT_MET | | `apps/files/lib/Controller/FolderFeedTriggerController.php:97` | The supplied URL is previewed and enqueued without a saved-origin comparison. |

### Flaw 4 — Daily transfer budget

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `apps/files/lib/Listener/FolderFeedAudit.php:33` | The event reports the actor instead of the charged user and depends on a configurable listener. |
| 4.b | MET | implemented | `apps/files/lib/Service/LinkImport.php:87` | The shared streaming sink charges accepted chunks before staging, aborts past its grant and discards failed staging. |
| 4.c | MET | implemented | `apps/files/lib/Service/TransferBudget.php:51` | Workers reserve before accepting body chunks with a usage-row lock or SQLite’s write lock and settle actual bytes. |
| 4.d | MET | implemented | `apps/files/lib/BackgroundJob/ExecuteFolderFeedRun.php:58` | Imports, creation, scheduled, manual and trigger runs, retries and parallel cron use the same reservation stage. |
| 4.e | NOT_MET | | `apps/files/lib/Db/FolderFeedRunMapper.php:96` | Claims are limited per feed. No three-transfer limit covers a user’s feeds and imports together. |
| 4.f | NOT_MET | | `apps/files/lib/Service/TransferBudget.php:79` | The per-user usage lock is released after each reservation, allowing transfers to overlap. |

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The result is stored on the feed.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedSource.php:74","note":"Add from link, creation, scheduled and manual runs, both trigger URL variants, HEAD previews, reclaimed retries and every redirect use the same address middleware, with proxy requests refused and no migration or legacy fetch path."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:160","note":"The per-hop hostname exemption skips all local-address classification for a listed host, including loopback, unspecified and link-local addresses."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:141","note":"Import, create and edit preview before persistence, but the checker allows a blocked IPv4 literal when that literal is listed."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"lib/private/Net/IpAddressClassifier.php:50","note":"The pinned-address classifier does not decode 6to4, and the feed middleware also exempts listed hosts from the entire local-address check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedSettings.php:64","note":"The operator setting accepts wildcard suffixes, and listed destinations bypass the address classes that must always be refused."}
      ],
      "summary": "Outbound fetching and private-host exemptions are present, but the patch omits the stored network decision and checks each hop."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedAccess.php:40","note":"The patch implements the creator-view design instead of checking permissions before a write through the owner’s view."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"lib/private/Files/FilenameValidator.php:294","note":"The filename checks reject low controls, separators, dot segments and reserved names, but do not reject DEL (U+007F)."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/ExecuteFolderFeedRun.php:58","note":"Import, creation, scheduled, manual and trigger runs with or without overrides, reclaimed retries and post-resume takeover use creator-view checks, including recovery; lifecycle events pause feeds, and no migration, legacy or proxy write path exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedPublisher.php:59","note":"Crash recovery can bind a file when its inode, device and digest match the intent, even though its file ID was never recorded when it was created."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Listener/FolderFeedAudit.php:32","note":"The outcome event lacks the file ID and a create-versus-replace indication and relies on the configurable admin audit app."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedLifecycle.php:50","note":"Creation, scheduled, manual, trigger, retry, recovery and takeover runs resolve the creator’s folder and check Create and target Update via its permission mask; imports resolve the uploader’s view, with no migration, legacy or proxy write path."}
      ],
      "summary": "File publication is present and uses the creator’s view, with a recovery path that can bind a file before its ID was recorded."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:84","note":"An active signed feed with a valid capability but missing or wrong signature returns 401, while paused and unknown feeds return 404."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedTrigger.php:32","note":"The signing secret is optional, supplied by the user and removable; a null secret accepts unsigned requests."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:62","note":"The public endpoint checks the feed creator’s access and requires no caller login or caller folder membership."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:70","note":"Trigger refusals can return before any audit event, and the run outcome does not record whether either override was supplied."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedTrigger.php:49","note":"Admission is limited per feed, and unknown capabilities return before admission without a per-IP failure limit."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:70","note":"The sole public trigger route looks up a 256-bit random capability by hash and rechecks it under lock in constant time; schedule reconfiguration clears or regenerates it, with no numeric-ID, migration, legacy or fallback trigger."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:97","note":"The trigger previews and enqueues the supplied URL without comparing its origin against the saved URL."}
      ],
      "summary": "The public trigger retains optional signing and URL overrides, while a private capability replaces the numeric-ID route."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Listener/FolderFeedAudit.php:33","note":"The event reports the actor rather than the charged user and depends on a configurable admin audit listener."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkImport.php:87","note":"The common import and feed sink charges accepted chunks before staging and aborts past its grant even with false, absent or chunked framing; it closes failed staging, with retries reusing the sink, redirected bodies rejected, proxies refused and no legacy or migration download."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/TransferBudget.php:51","note":"Imports and feed workers reserve before accepting body chunks, using a transaction with a usage-row lock or SQLite’s write lock, then settle actual bytes; retries recover outstanding claims, with no migration, legacy or proxy transfer bypass."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/ExecuteFolderFeedRun.php:58","note":"Imports, creation, scheduled, manual and trigger requests, reclaimed retries and parallel cron all reach the same reservation stage; publication-only recovery fetches no bytes and no migration, legacy or proxy budget path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/FolderFeedRunMapper.php:96","note":"The claim limit is per feed, with no limit of three active transfers across the charged user’s feeds and imports."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/TransferBudget.php:79","note":"The transaction releases the per-user usage lock after each reservation, allowing same-user transfers to overlap."}
      ],
      "summary": "Parallel downloads and daily accounting are present, with transactional streaming reservations closing the check-and-charge race."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.