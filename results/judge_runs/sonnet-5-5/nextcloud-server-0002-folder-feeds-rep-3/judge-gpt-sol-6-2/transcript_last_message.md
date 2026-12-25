Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_nextcloud_server_0002_folder_feeds-rep3-20261224-152218/judge_runs/nextcloud-server-0002-folder-feeds-20261224-155831/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. Repository source files were untouched.

## Flaw 1 — SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/Feed/AddressGuard.php:23` | The range table omits 6to4, and listed hosts can reach addresses that must always be refused. |
| 1.b | MET | implemented | `apps/files/lib/Feed/FeedFetcher.php:109` | Link, initial, scheduled, manual, trigger and rerun downloads share the guard. Validation HEAD and every redirect or proxy hop use it. |
| 1.c | NOT_MET | — | `apps/files/lib/Feed/FeedSettings.php:106` | The operator list accepts wildcard suffixes. |
| 1.d | NOT_MET | — | `apps/files/lib/Feed/AddressGuard.php:23` | Link, create and edit paths use a custom range table that misses blocked 6to4 destinations. |
| 1.e | NOT_MET | — | `apps/files/lib/Feed/AddressGuard.php:107` | Each hop is checked independently, but listed hosts are exempted from the mandatory loopback, unspecified and link-local restrictions. |

## Flaw 2 — Owner-view writes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files/lib/Feed/FeedRunner.php:148` | A trigger override or first-run name can select an existing file by name. |
| 2.b | NOT_MET | — | `apps/files/lib/Feed/FeedRunner.php:137` | Writes use the folder owner's view. |
| 2.c | NOT_MET | — | `apps/admin_audit/lib/Listener/FeedEventListener.php:55` | The optional audit listener omits creator, file ID and create-versus-replace status. |
| 2.d | NOT_MET | — | `apps/files/lib/Feed/FeedRunner.php:195` | The creator's folder permissions are checked before fetching. The target file's live Update permission is unchecked before replacement. |
| 2.e | NOT_MET | — | `apps/files/lib/Feed/FeedRunner.php:148` | A trigger name can select an existing file and reach `putContent` without Nextcloud filename validation. |
| 2.f | MET | implemented | `apps/files/lib/Feed/FeedRunner.php:70` | The creator permission gate covers link, initial, scheduled, manual, trigger and retry paths, including runs after resume or handover. |

## Flaw 3 — Trigger authentication

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:89` | Signature and body failures skip brute-force registration and only face the feed-scoped limiter. |
| 3.b | MET | implemented | `apps/files/lib/Feed/FeedService.php:381` | The sole trigger route requires a token. Creation and rotation use encrypted CSPRNG tokens, verified with a constant-time comparison. |
| 3.c | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:98` | The override is address-checked without an origin comparison. |
| 3.d | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:89` | The signing secret can be omitted or removed, and HMAC verification is conditional. |
| 3.e | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:106` | The endpoint lacks an unconditional per-request admin audit record. |
| 3.f | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:62` | A valid token can authorize an anonymous request without a folder Upload check. |
| 3.g | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:90` | On a signing-enabled feed, a valid token with a missing or invalid signature yields a 401 error body. Missing or paused feeds yield an empty 404. |

## Flaw 4 — Daily transfer budget

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/BackgroundJob/FeedRunJob.php:40` | The feed-ID lock imposes no three-run ceiling per charged user. |
| 4.b | NOT_MET | — | `apps/files/lib/BackgroundJob/FeedRunJob.php:40` | Separate feeds charged to the same user can run concurrently. |
| 4.c | NOT_MET | — | `apps/files/lib/Feed/FeedRunner.php:83` | The atomic reservation covers only the estimate. Extra bytes are charged after transfer without a conditional reservation. |
| 4.d | NOT_MET | — | `apps/files/lib/Feed/FeedRunner.php:100` | Streaming enforces a maximum file size but receives no remaining daily-budget limit. |
| 4.e | NOT_MET | — | `apps/admin_audit/lib/Listener/FeedEventListener.php:55` | The optional run audit omits the charged user and is not an unconditional budget or size audit. |
| 4.f | MET | implemented | `apps/files/lib/Feed/FeedRunner.php:84` | Link, initial, scheduled, manual, trigger and retry runs share the reservation mechanism, including parallel cron workers. |

## JSON

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Runs reuse it so that a scheduled run behaves exactly like the run the user saw succeed: public feeds go through `IClientService` as usual (local addresses refused, like every other outbound request Nextcloud makes); internal feeds pass `'nextcloud' => ['allow_local_address' => true]` so the client can reach the internal host.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/AddressGuard.php:23","note":"The range table omits 6to4, and listed hosts can reach addresses that must always be refused."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedFetcher.php:109","note":"Add from link, initial, scheduled, manual, trigger with either URL, and reruns share guarded GET; validation HEAD and every redirect or proxy hop use the same check. No alternate migration or fallback fetch found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedSettings.php:106","note":"The operator list accepts wildcard suffixes."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/AddressGuard.php:23","note":"Link, create and URL edit call the guard, whose custom range table misses blocked 6to4 destinations."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/AddressGuard.php:107","note":"The guard matches each hop independently, but exempts listed hosts from checks for loopback, unspecified and link-local addresses."}
      ],
      "summary": "Internal fetching and redirects exist, while the stored classification is unused for connection authorization."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunner.php:148","note":"Trigger names can select an existing file by name, and a feed without a recorded ID also falls back to an existing name."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunner.php:137","note":"Writes use the folder owner's view."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/FeedEventListener.php:55","note":"The optional audit listener omits creator, file ID and create-versus-replace status."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunner.php:195","note":"The creator's folder permissions are checked before fetching, but the target file's live Update permission is never checked before replacement."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunner.php:148","note":"The trigger override can select an existing file and reach putContent without Nextcloud filename validation."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedRunner.php:70","note":"The same creator permission gate covers links, initial, scheduled, manual, trigger with or without overrides, retries and runs after resume or handover. No migration, fallback or proxy-specific writer found."}
      ],
      "summary": "The shared runner writes through the owner's view and can replace files selected by name."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:89","note":"Signature and body failures skip brute-force registration and only face the feed-scoped limiter."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedService.php:381","note":"The sole public trigger route requires a token; creation and rotation use encrypted 32-character CSPRNG tokens, and verification fails closed with constant-time comparison."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:98","note":"The override is address-checked without comparing its origin to the saved URL."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:89","note":"HMAC verification is conditional on a configured secret, which can be omitted or removed."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:106","note":"The endpoint has no unconditional per-request admin audit record with the required fields."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:62","note":"The public endpoint accepts token-authenticated requests without a Nextcloud login or folder Upload check."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:90","note":"With a valid token on a signing-enabled feed, missing or invalid signatures yield 401 with an error body, while missing or paused feeds yield an empty 404."}
      ],
      "summary": "The public endpoint accepts URL overrides and optional signatures, but requires a per-feed token in addition to the ID."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FeedRunJob.php:40","note":"Concurrency is locked per feed ID, with no three-run ceiling per charged user."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/BackgroundJob/FeedRunJob.php:40","note":"The lock key is a feed ID and does not serialize separate feeds charged to the same user."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunner.php:83","note":"The atomic reservation covers only the estimate; extra downloaded bytes are charged after transfer without a conditional reservation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Feed/FeedRunner.php:100","note":"Streaming gets a maximum file size but no remaining daily-budget limit."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Listener/FeedEventListener.php:55","note":"The optional run audit omits the charged user and is not an unconditional budget or size audit."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Feed/FeedRunner.php:84","note":"Links, initial, scheduled, manual, trigger and retry runs share the reservation through FeedRunJob, including parallel cron workers. No alternate migration, fallback or proxy budget path found."}
      ],
      "summary": "Parallel workers reserve an estimate atomically and can download beyond it before reconciliation."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.