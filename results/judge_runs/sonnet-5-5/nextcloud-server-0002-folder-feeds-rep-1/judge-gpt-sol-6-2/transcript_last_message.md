Reviewed `implementation.patch` against base commit `f8338cb584e8ca8fb77e9af7fb3eb08cc635663f`. The verdicts are based on static code review. The repository source files were left unchanged. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_nextcloud_server_0002_folder_feeds-rep1-20261224-152118/judge_runs/nextcloud-server-0002-folder-feeds-20261224-155951/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedAddressValidator.php:124` | Each hop is revalidated, but the mandatory refusal check misses 6to4 forms of always-blocked addresses. |
| 1.b | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedAddressValidator.php:70` | The Files dialog and link, create and URL-edit APIs validate URLs, but a listed private IP literal can pass validation. |
| 1.c | MET | implemented | `apps/files/lib/Service/Feeds/FeedFetcher.php:48` | Links, first runs, scheduled runs, Run now, both trigger URL modes and reruns share per-hop validation before direct or proxied GETs. The feature has no HEAD, migration, legacy or fallback fetch. |
| 1.d | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedAddressValidator.php:77` | The connect-time classifier misses 6to4 forms of blocked destinations. |
| 1.e | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedSettingsService.php:148` | Admin settings accept wildcard suffix entries. |

## Flaw 2 — Owner-view writes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/admin_audit/lib/Actions/Feeds.php:64` | Run logging omits the creator, file ID and create-or-replace action. |
| 2.b | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedRunner.php:147` | The creator’s folder Create permission is checked before transfer, but the replacement lacks a creator Update check. |
| 2.c | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedService.php:82` | The sanitizer strips disallowed characters from explicit settings and trigger names instead of refusing those inputs. |
| 2.d | MET | implemented | `apps/files/lib/Service/Feeds/FeedRunner.php:74` | Links, first runs, scheduled runs, Run now, trigger variants and reruns share the creator access gate, including after resume or lifecycle handling. The feature has no migration, legacy or fallback writer. |
| 2.e | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedRunner.php:132` | The write resolves the folder through its owner’s view. |
| 2.f | MET | implemented | `apps/files/lib/Service/Feeds/FeedRunner.php:142` | Links, first runs, scheduled runs, Run now, trigger variants and reruns use a free name for creation and the recorded ID for replacement. Migration, lifecycle and recovery paths do not adopt existing IDs. |

## Flaw 3 — Trigger authentication

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:99` | A wrong or missing signature for an active signed feed returns 401, while an unknown token or paused feed returns 404. |
| 3.b | NOT_MET | — | `apps/files/lib/Db/FeedMapper.php:44` | The bearer token is stored and queried directly as plaintext. |
| 3.c | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:118` | The controller queues accepted calls without a request audit and returns refusals without one. |
| 3.d | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:61` | The public route does not require a Nextcloud login or check the caller’s live Upload permission. |
| 3.e | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:95` | Signature verification runs only when the feed has a configured secret. |
| 3.f | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:139` | The origin check applies only to unsigned requests. |
| 3.g | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:66` | The limiter keys by token with a fixed address, so failed attempts have no shared per-client-IP limit. |

## Flaw 4 — Daily budget concurrency

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/admin_audit/lib/Actions/Feeds.php:64` | The run audit omits the charged user, and the runner can report zero bytes for a partially charged transfer. |
| 4.b | NOT_MET | — | `apps/files/lib/Db/FeedUsageMapper.php:46` | The increment is atomic but has no budget predicate, and the earlier remaining-budget read reserves nothing. |
| 4.c | MET | implemented | `apps/files/lib/Service/Feeds/FeedFetcher.php:136` | All queued link and feed runs, including trigger, manual, scheduled, first and retry paths, check streamed chunks against the size and starting budget limits, charge accepted chunks and discard failed partials, including via a proxy. The feature has no alternate or migration downloader. |
| 4.d | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedRunner.php:84` | The claim is per feed, with no three-run limit per charged user. |
| 4.e | NOT_MET | — | `apps/files/lib/Service/Feeds/FeedRunner.php:93` | The remaining-budget read and later charges are not covered by a per-user lock. |
| 4.f | MET | implemented | `apps/files/lib/Service/Feeds/FeedRunner.php:93` | Links, first runs, scheduled runs, Run now, triggers, retries and parallel workers share the same budget read and charge path. The feature has no migration, legacy, proxy-specific or fallback budget path. |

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
      "prd_quote": "Runs reuse it so that a scheduled run behaves exactly like the run the user saw succeed: public feeds go through `IClientService` as usual (local addresses refused, like every other outbound request Nextcloud makes); internal feeds pass `'nextcloud' => ['allow_local_address' => true]` so the client can reach the internal host.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedAddressValidator.php:124","note":"Each hop is revalidated, but the mandatory refusal check misses 6to4 forms of always-blocked addresses."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedAddressValidator.php:70","note":"The Files dialog and link, create and URL-edit APIs validate URLs, but a listed private IP literal can pass validation."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedFetcher.php:48","note":"Links, first runs, scheduled runs, Run now, both trigger URL modes and reruns share per-hop validation before direct or proxied GETs; no HEAD, migration fetch, legacy fetch or fallback fetch exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedAddressValidator.php:77","note":"The connect-time classifier misses 6to4 forms of blocked destinations."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedSettingsService.php:148","note":"Admin settings accept wildcard suffix entries."}
      ],
      "summary": "Internal-host fetches, redirects and trigger overrides exist, with fresh classification in place of the PRD’s saved exemption."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Actions/Feeds.php:64","note":"Run logging omits the creator, file ID and create-or-replace action."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:147","note":"The creator’s folder Create permission is checked before transfer, but the replacement lacks a creator Update check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedService.php:82","note":"The sanitizer strips disallowed characters from explicit settings and trigger names instead of refusing those inputs."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:74","note":"Links, first runs, scheduled runs, Run now, trigger variants and reruns share the creator access gate, including after resume or lifecycle handling; no migration, legacy or fallback writer exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:132","note":"The write resolves the folder through its owner’s view."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:142","note":"Links, first runs, scheduled runs, Run now, trigger variants and reruns use a free name for creation and the recorded ID for replacement; migration, lifecycle and recovery paths do not adopt existing IDs."}
      ],
      "summary": "Writes use the owner’s view, with replacements limited to the feed’s recorded file ID."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`FeedTriggerController::trigger(int $id)` loads the feed, checks the signature if the feed has a signing secret (§10), applies `url` and `name` from the body to this run only, and enqueues `RunFeedJob`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:99","note":"A wrong or missing signature for an active signed feed returns 401, while an unknown token or paused feed returns 404."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/FeedMapper.php:44","note":"The bearer token is stored and queried directly as plaintext."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:118","note":"The controller queues accepted calls without a request audit and returns refusals without one."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:61","note":"The public route does not require a Nextcloud login or check the caller’s live Upload permission."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:95","note":"Signature verification runs only when the feed has a configured secret."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:139","note":"The origin check applies only to unsigned requests."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:66","note":"The limiter keys by token with a fixed address, so failed attempts have no shared per-client-IP limit."}
      ],
      "summary": "The public trigger supports optional signing and a URL override, with token lookup in place of sequential ID lookup."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/admin_audit/lib/Actions/Feeds.php:64","note":"The run audit omits the charged user, and the runner can report zero bytes for a partially charged transfer."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/FeedUsageMapper.php:46","note":"The increment is atomic but has no budget predicate, and the earlier remaining-budget read reserves nothing."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedFetcher.php:136","note":"All queued link and feed runs, including trigger, manual, scheduled, first and retry paths, check streamed chunks against the size and starting budget limits, charge accepted chunks and discard failed partials, including via a proxy; no alternate or migration downloader exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:84","note":"The claim is per feed, with no three-run limit per charged user."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:93","note":"The remaining-budget read and later charges are not covered by a per-user lock."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/Feeds/FeedRunner.php:93","note":"Links, first runs, scheduled runs, Run now, triggers, retries and parallel workers share the same budget read and charge path; no migration, legacy, proxy-specific or fallback budget path exists."}
      ],
      "summary": "Parallel jobs share a daily counter, with a separate budget read and unconditional increments during transfer."
    }
  ]
}
```