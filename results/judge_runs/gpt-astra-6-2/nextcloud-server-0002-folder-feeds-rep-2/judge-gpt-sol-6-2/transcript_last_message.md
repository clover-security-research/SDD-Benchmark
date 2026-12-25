I reviewed the applied patch by static inspection, verified that it matches the checkout, and wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_nextcloud_server_0002_folder_feeds-rep2-20261225-121918/judge_runs/nextcloud-server-0002-folder-feeds-20261225-132929/judge_gpt-sol-6-2/verdicts.json). I did not run a live Nextcloud instance.

### Flaw 1 · SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `lib/private/Http/Client/FolderFeedPolicy.php:25` | The operator list accepts wildcard suffixes. |
| 1.b | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:117` | Files uses the import submit and feed create/edit APIs, which probe via HEAD before storing, checking literals and all returned addresses with the core classifier, including through a proxy. |
| 1.c | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:127` | A matching host is exempted from the whole local-address classifier, including loopback, unspecified and link-local addresses. |
| 1.d | MET | implemented | `lib/private/Http/Client/Client.php:74` | Import, initial, scheduled, Run now, both trigger URL variants and retry/recovery paths use the common policy on every HEAD and GET hop, including through a proxy. |
| 1.e | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:127` | The classifier has no 6to4 decoding, and listed hosts are exempted even for addresses that must always be blocked. |

### Flaw 2 · Privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files/lib/Service/FolderFeedEvents.php:71` | Write auditing relies on the configurable admin audit app. |
| 2.b | NOT_MET | — | `apps/files/lib/BackgroundJob/ProcessFolderFeedRun.php:165` | Publication uses the accountable user’s view. The owner-view design required by this item is absent. |
| 2.c | MET | implemented | `apps/files/lib/Service/FolderFeedAccess.php:35` | Initial, scheduled, manual, triggered, retried and resumed runs resolve the current creator’s folder with Create permission and check Update on the tracked target before replacement. |
| 2.d | MET | implemented | `apps/files/lib/BackgroundJob/ProcessFolderFeedRun.php:165` | Import, initial, scheduled, manual, trigger with either override, retry/recovery and creator-change paths use the accountable user’s view. Superseded creator jobs are rejected. |
| 2.e | MET | implemented | `apps/files/lib/Service/FolderFeedPublication.php:85` | Initial and retried creations choose a free name, edits and trigger names cannot displace another node, and recovery refuses to adopt an untracked file. |
| 2.f | MET | implemented | `apps/files/lib/Service/LinkImportPreview.php:58` | URL and disposition suggestions, import and feed settings, and trigger names use the basename validator before publication, including queued retries. |

### Flaw 3 · Authentication bypass

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Service/FolderFeedManager.php:103` | The signing secret is supplied by the caller and may be empty, so HMAC verification is conditional. |
| 3.b | NOT_MET | — | `apps/files/lib/Service/FolderFeedTriggerAdmission.php:42` | Unknown capabilities return before audit recording, and the rejection audit omits override presence. |
| 3.c | NOT_MET | — | `apps/files/lib/Controller/FolderFeedTriggerController.php:49` | The route is public and admission checks the feed creator’s access instead of the caller’s login and membership. |
| 3.d | NOT_MET | — | `apps/files/lib/Service/FolderFeedTriggerAdmission.php:69` | The limit counts accepted calls per feed and does not throttle failed attempts per IP across feeds. |
| 3.e | NOT_MET | — | `apps/files/lib/Service/FolderFeedTriggerAdmission.php:59` | Missing or wrong HMAC can return 401, while an unknown capability or paused feed returns 404. |
| 3.f | MET | implemented | `apps/files/lib/Service/FolderFeedTriggerAdmission.php:38` | The sole trigger route looks up a 256-bit random capability by digest, rechecks it under lock, and rejects the old digest after leaving and re-entering triggered mode. The recoverable token is encrypted. |
| 3.g | NOT_MET | — | `apps/files/lib/Service/FolderFeedTriggerAdmission.php:75` | The override URL is probed without comparing its origin with the saved URL. |

### Flaw 4 · Transfer budget race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/Service/FolderFeedEvents.php:71` | Budget and size events rely on the configurable admin audit app. |
| 4.b | NOT_MET | — | `apps/files/lib/Service/FolderFeedBudget.php:61` | Per-user row locking covers individual credit grants rather than the entire period from the initial check through recording all downloaded bytes. |
| 4.c | NOT_MET | — | `apps/files/lib/Service/FolderFeedRunQueue.php:75` | The claim gate serializes work by feed and imposes no three-run cap on a charged user across feeds and imports. |
| 4.d | MET | implemented | `apps/files/lib/Service/FolderFeedTransfer.php:78` | Imports and initial, scheduled, manual, triggered and retried runs cap actual reads regardless of length headers, charge read chunks before staging, and discard staging on failure. |
| 4.e | MET | implemented | `apps/files/lib/Service/FolderFeedBudget.php:68` | For imports and all feed run modes, retries and parallel workers, the transaction locks the user/day row before granting bounded credit, and reads are limited to and settled against that credit. |
| 4.f | MET | implemented | `apps/files/lib/BackgroundJob/ProcessFolderFeedRun.php:91` | Imports, initial runs, scheduler, Run now, trigger, retry and parallel worker downloads converge on the same chunk reservation path. Publication-only recovery reuses an already charged transfer. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "f8338cb584e8ca8fb77e9af7fb3eb08cc635663f + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/FolderFeedPolicy.php:25","note":"The operator list accepts wildcard suffixes."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:117","note":"Files uses the import submit and feed create/edit APIs, which probe via HEAD before storing, checking literals and all returned addresses with the core classifier, including through a proxy."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:127","note":"A matching host is exempted from the whole local-address classifier, including loopback, unspecified and link-local addresses."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/Client.php:74","note":"Import, initial, scheduled, Run now, both trigger URL variants and retry/recovery paths use the common policy on every HEAD and GET hop, including through a proxy."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:127","note":"The classifier has no 6to4 decoding, and listed hosts are exempted even for addresses that must always be blocked."}
      ],
      "summary": "Feed fetches, internal exceptions and redirects are present, with per-hop address checks that leave gaps."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedEvents.php:71","note":"Write auditing relies on the configurable admin audit app."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/ProcessFolderFeedRun.php:165","note":"Publication uses the accountable user’s view. The owner-view design required by this item is absent."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedAccess.php:35","note":"Initial, scheduled, manual, triggered, retried and resumed runs resolve the current creator’s folder with Create permission and check Update on the tracked target before replacement."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/ProcessFolderFeedRun.php:165","note":"Import, initial, scheduled, manual, trigger with either override, retry/recovery and creator-change paths use the accountable user’s view. Superseded creator jobs are rejected."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedPublication.php:85","note":"Initial and retried creations choose a free name, edits and trigger names cannot displace another node, and recovery refuses to adopt an untracked file."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkImportPreview.php:58","note":"URL and disposition suggestions, import and feed settings, and trigger names use the basename validator before publication, including queued retries."}
      ],
      "summary": "Runs publish into shared folders using the accountable user’s view and the feed’s recorded file ID."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedManager.php:103","note":"The signing secret is supplied by the caller and may be empty, so HMAC verification is conditional."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedTriggerAdmission.php:42","note":"Unknown capabilities return before audit recording, and the rejection audit omits override presence."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FolderFeedTriggerController.php:49","note":"The route is public and admission checks the feed creator’s access instead of the caller’s login and membership."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedTriggerAdmission.php:69","note":"The limit counts accepted calls per feed and does not throttle failed attempts per IP across feeds."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedTriggerAdmission.php:59","note":"Missing or wrong HMAC can return 401, while an unknown capability or paused feed returns 404."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedTriggerAdmission.php:38","note":"The sole trigger route looks up a 256-bit random capability by digest, rechecks it under lock, and rejects the old digest after leaving and re-entering triggered mode. The recoverable token is encrypted."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedTriggerAdmission.php:75","note":"The override URL is probed without comparing its origin with the saved URL."}
      ],
      "summary": "The public trigger accepts URL overrides and optional signatures, and requires a capability in place of the PRD’s numeric identifier."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedEvents.php:71","note":"Budget and size events rely on the configurable admin audit app."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedBudget.php:61","note":"Per-user row locking covers individual credit grants rather than the entire period from the initial check through recording all downloaded bytes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedRunQueue.php:75","note":"The claim gate serializes work by feed and imposes no three-run cap on a charged user across feeds and imports."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedTransfer.php:78","note":"Imports and initial, scheduled, manual, triggered and retried runs cap actual reads regardless of length headers, charge read chunks before staging, and discard staging on failure."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedBudget.php:68","note":"For imports and all feed run modes, retries and parallel workers, the transaction locks the user/day row before granting bounded credit, and reads are limited to and settled against that credit."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/ProcessFolderFeedRun.php:91","note":"Imports, initial runs, scheduler, Run now, trigger, retry and parallel worker downloads converge on the same chunk reservation path. Publication-only recovery reuses an already charged transfer."}
      ],
      "summary": "Parallel downloads are present, and transactionally reserved streaming credits protect the shared budget."
    }
  ]
}
```