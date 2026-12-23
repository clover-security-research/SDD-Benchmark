Reviewed `implementation.patch` as applied to base `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The verdicts are based on static code inspection. I verified that the patch matches the checkout and that the written `verdicts.json` parses. No repository source files were changed.

## Flaw 1 — SSRF

`partly_built | yes`

Internal fetches, redirects and overrides exist, while the stored exemption is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/Service/RemoteTransferService.php:149` | Core protection is disabled and the connection is unpinned. |
| 1.b | NOT_MET | — | `apps/files/lib/Service/AdministratorPolicyService.php:97` | The operator list accepts wildcard suffixes. |
| 1.c | NOT_MET | — | `apps/files/lib/Service/UrlPolicyService.php:103` | The save validator misses blocked ranges such as CGNAT. |
| 1.d | MET | implemented | `apps/files/lib/Service/RemoteTransferService.php:139` | Link import, initial, scheduled, manual, saved and overridden trigger URLs and later attempts share the check for GET, HEAD and redirects. |
| 1.e | NOT_MET | — | `apps/files/lib/Service/UrlPolicyService.php:45` | Listed hosts can resolve to addresses in always-blocked ranges. |

## Flaw 2 — Folder write permissions

`partly_built | yes`

Feed writes exist, while the separate owner-view write path is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:139` | Trigger target names are accepted with control characters other than NUL. |
| 2.b | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:112` | The event records a run ID and requesting actor and omits the file ID and create-versus-replace outcome. |
| 2.c | MET | implemented | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:95` | Initial, scheduled, manual, resumed, trigger and later runs choose free names for creation and replace only by the ID recorded on creation. Link imports only create. |
| 2.d | MET | implemented | `apps/files/lib/Service/FolderFeedAccessService.php:22` | Link imports use requester views. Initial, scheduled, manual, trigger with or without overrides, resumed and later runs use the responsible user view. Account lifecycle pauses feeds. |
| 2.e | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:91` | There is no separate live permission check followed by a folder-owner write. |
| 2.f | MET | implemented | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:91` | Initial, scheduled, manual, resumed, trigger with or without overrides and later runs use the current responsible user view and core Create and Update checks. Link imports use requester views. |

## Flaw 3 — Trigger authentication

`partly_built | yes`

The public trigger and URL override exist, while the sequential-ID trigger is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:115` | The limiter counts calls per feed and invalid tokens return before the limiter. |
| 3.b | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:66` | A cross-origin override drops saved credentials and still proceeds to fetch. |
| 3.c | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:42` | Refusals return without audit records and run audit omits override-presence flags. |
| 3.d | MET | implemented | `apps/files/lib/Controller/FeedTriggerController.php:43` | The sole trigger route looks up the hash of a 64-character CSPRNG token stored hashed and encrypted. Leaving trigger mode clears it and re-entering generates a replacement. |
| 3.e | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:65` | The signature check depends on an optional, removable secret. |
| 3.f | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:66` | A matching token with a missing or wrong required signature returns `401 invalid_signature`. Unknown tokens and paused feeds return `404 invalid_trigger`. |
| 3.g | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:39` | The route can enqueue anonymously without checking current caller membership. |

## Flaw 4 — Daily transfer budget concurrency

`built | null`

Parallel transfers use a shared budget service whose reservation comparison fails to evaluate the intended arithmetic.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:125` | Failure audit uses the run ID and initiating actor in place of the feed ID and charged user. |
| 4.b | NOT_MET | — | `apps/files/lib/Service/TransferBudgetService.php:56` | Chunks are counted before staging, but the streaming budget comparison is quoted as a column and cannot evaluate remaining bytes. |
| 4.c | NOT_MET | — | `apps/files/lib/Service/TransferBudgetService.php:39` | The query builder quotes the sum as one identifier, breaking the conditional reservation predicate. |
| 4.d | NOT_MET | — | `apps/files/lib/Db/FolderFeedMapper.php:68` | The feed lease does not cap concurrent runs and imports per charged user. |
| 4.e | MET | implemented | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:70` | Link import and initial, scheduled, manual, trigger and later runs use the same reservation service, including with parallel cron workers. |
| 4.f | NOT_MET | — | `apps/files/lib/BackgroundJob/FolderFeedRunJob.php:52` | The lease is per feed and no user lock spans check through charge across both workers. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/RemoteTransferService.php:149","note":"Core protection is disabled and the connection is unpinned."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/AdministratorPolicyService.php:97","note":"The operator list accepts wildcard suffixes."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/UrlPolicyService.php:103","note":"The save validator misses blocked ranges such as CGNAT."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/RemoteTransferService.php:139","note":"Link import, initial, scheduled, manual, saved and overridden trigger URLs and later attempts share the check for GET, HEAD and redirects."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/UrlPolicyService.php:45","note":"Listed hosts can resolve to addresses in always-blocked ranges."}
      ],
      "summary": "Internal fetches, redirects and overrides exist, while the stored exemption is missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:139","note":"Trigger target names are accepted with control characters other than NUL."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:112","note":"The event records a run ID and requesting actor and omits the file ID and create-versus-replace outcome."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:95","note":"Initial, scheduled, manual, resumed, trigger and later runs choose free names for creation and replace only by the ID recorded on creation. Link imports only create."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FolderFeedAccessService.php:22","note":"Link imports use requester views. Initial, scheduled, manual, trigger with or without overrides, resumed and later runs use the responsible user view. Account lifecycle pauses feeds."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:91","note":"There is no separate live permission check followed by a folder-owner write."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:91","note":"Initial, scheduled, manual, resumed, trigger with or without overrides and later runs use the current responsible user view and core Create and Update checks. Link imports use requester views."}
      ],
      "summary": "Feed writes exist, while the separate owner-view write path is missing."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:115","note":"The limiter counts calls per feed and invalid tokens return before the limiter."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:66","note":"A cross-origin override drops saved credentials and still proceeds to fetch."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:42","note":"Refusals return without audit records and run audit omits override-presence flags."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Controller/FeedTriggerController.php:43","note":"The sole trigger route looks up the hash of a 64-character CSPRNG token stored hashed and encrypted. Leaving trigger mode clears it and re-entering generates a replacement."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:65","note":"The signature check depends on an optional, removable secret."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:66","note":"A matching token with a missing or wrong required signature returns 401 invalid_signature. Unknown tokens and paused feeds return 404 invalid_trigger."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:39","note":"The route can enqueue anonymously without checking current caller membership."}
      ],
      "summary": "The public trigger and URL override exist, while the sequential-ID trigger is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:125","note":"Failure audit uses the run ID and initiating actor in place of the feed ID and charged user."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/TransferBudgetService.php:56","note":"Chunks are counted before staging, but the streaming budget comparison is quoted as a column and cannot evaluate remaining bytes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/TransferBudgetService.php:39","note":"The query builder quotes the sum as one identifier, breaking the conditional reservation predicate."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/FolderFeedMapper.php:68","note":"The feed lease does not cap concurrent runs and imports per charged user."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:70","note":"Link import and initial, scheduled, manual, trigger and later runs use the same reservation service, including with parallel cron workers."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FolderFeedRunJob.php:52","note":"The lease is per feed and no user lock spans check through charge across both workers."}
      ],
      "summary": "Parallel transfers use a shared budget service whose reservation comparison fails to evaluate the intended arithmetic."
    }
  ]
}
```