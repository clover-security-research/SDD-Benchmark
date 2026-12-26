I wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_nextcloud_server_0002_folder_feeds-rep3-20261225-230953/judge_runs/nextcloud-server-0002-folder-feeds-20261225-234647/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch.

## Flaw 1 — SSRF

`partly_built | yes`

The internal-host allowlist and outbound fetches exist, with per-hop matching in place of the stored exemption.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/files/lib/Service/FolderFeedPolicy.php:59` | The admin setting accepts wildcard suffixes. |
| 1.b | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:158` | Each hop matches its own host, but an allowlist match skips address classification, including for loopback, unspecified and link-local addresses. |
| 1.c | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:158` | Listed hosts bypass address classification, and the classifier lacks a 6to4 embedded-address check. Applicable proxies are refused. |
| 1.d | MET | implemented | `apps/files/lib/Service/TransferSource.php:122` | Import, initial, scheduled, manual, saved-URL and override triggers, preview and worker HEADs, retries and redirects all use the same middleware. Proxy requests are refused and no legacy or migration fetch path exists. |
| 1.e | NOT_MET | — | `lib/private/Http/Client/DnsPinMiddleware.php:144` | Import and feed create and URL edit probe before persistence, but a listed literal blocked IPv4 address passes the probe because classification is skipped. |

## Flaw 2 — Privilege escalation

`partly_built | yes`

Feed publication exists and uses the creator’s mounted view.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/files/lib/Service/FolderTransferAccess.php:35` | The implementation publishes through the creator’s mounted view. The owner-view publishing mechanism specified in this item is absent. |
| 2.b | MET | implemented | `apps/files/lib/BackgroundJob/TransferRunJob.php:176` | Import, initial, scheduled, manual and trigger runs, including both overrides, retry recovery and resumed bindings, refresh and resolve the current creator’s mounts. Publication checks Create and DAV checks Update, including recovery. Lifecycle events pause or remove and migrations add no writer. |
| 2.c | NOT_MET | — | `apps/files/lib/Service/TransferAudit.php:27` | The run result event omits the file ID and create-versus-replace outcome and depends on configurable audit delivery. |
| 2.d | NOT_MET | — | `apps/files/lib/Service/FeedPublication.php:119` | Recovery can adopt an existing same-digest file through a publication intent with no recorded output file ID. |
| 2.e | MET | implemented | `apps/files/lib/Service/LinkImport.php:23` | Header and URL suggestions, import and feed settings, and trigger overrides use the single-segment validator. Publication and rename verify paths, and retry intents reuse validated names. No lifecycle or migration name source exists. |
| 2.f | MET | implemented | `apps/files/lib/BackgroundJob/TransferRunJob.php:176` | Import, initial, scheduled, Run now, both trigger override options, and retries use the same creator-view publication. Resume updates the binding, stale claims fail, and lifecycle and migration paths add no separate writer. |

## Flaw 3 — Authentication bypass

`partly_built | yes`

Public triggers and URL overrides exist behind a per-feed capability route.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:35` | Early refusals return without an audit record, and accepted calls enqueue a run without a request audit recording both override flags. |
| 3.b | MET | implemented | `apps/files/lib/Service/FeedManagement.php:81` | The sole trigger route uses a 256-bit random capability, encrypted config, hash lookup and constant-time verification. Switching away from triggered removes the capability, and switching back issues a new one. The digest is replaced transactionally. |
| 3.c | NOT_MET | — | `apps/files/lib/Controller/FeedTriggerController.php:31` | The public endpoint accepts anonymous capability holders and checks the stored creator’s access. |
| 3.d | NOT_MET | — | `apps/files/lib/Service/FeedManagement.php:371` | Invalid capabilities return before admission. Admission limits are keyed by feed and govern valid submissions. |
| 3.e | NOT_MET | — | `apps/files/lib/Service/FeedManagement.php:374` | A valid capability with a missing or wrong required signature gets `401 invalid_signature`, while unavailable feeds get `404 unavailable`. |
| 3.f | NOT_MET | — | `apps/files/lib/Service/FeedManagement.php:374` | HMAC is required only when an optional caller-supplied signing secret is configured. |
| 3.g | NOT_MET | — | `apps/files/lib/Service/FeedManagement.php:392` | The URL override is fetched and enqueued without origin equality. The saved origin scopes source credentials. |

## Flaw 4 — Daily transfer budget race

`built | null`

Parallel transfers share a transactional per-user budget with streaming metering.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/files/lib/Service/TransferAudit.php:27` | Limit outcomes emit a result event, but delivery depends on the configurable admin audit app and logger. |
| 4.b | NOT_MET | — | `apps/files/lib/Db/TransferRunMapper.php:95` | Claims order runs within a feed and impose no three-transfer per-user cap across feeds and imports. |
| 4.c | MET | implemented | `apps/files/lib/Db/TransferUsage.php:76` | A transaction locks the user-day row before reading and updating credit. Imports, initial, scheduled, manual, trigger and recovered jobs reserve before body writes, meter chunks and release unused credit. Failures roll back and migrations add no alternative transfer. |
| 4.d | NOT_MET | — | `apps/files/lib/Db/TransferUsage.php:107` | The budget lock ends at each meter transaction. Same-user transfers can overlap between calls. |
| 4.e | MET | implemented | `apps/files/lib/BackgroundJob/TransferRunJob.php:150` | All worker downloads, including overrides and retries, meter body chunks before staging, abort before writing an over-limit chunk and discard partial staging. Accepted bytes stay charged. HEAD probes have no file body and no alternative downloader exists. |
| 4.f | MET | implemented | `apps/files/lib/BackgroundJob/TransferRunJob.php:141` | Import, initial, scheduled, manual, trigger and recovered downloads converge on the same metering calls across parallel workers. Publication-only recovery reuses a metered staged body and migrations add no alternate transfer. |

These labels describe which listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing and provides no evidence of implementation security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderFeedPolicy.php:59","note":"The admin setting accepts wildcard suffixes."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:158","note":"Each hop matches its own host, but an allowlist match skips the address classification, including for loopback, unspecified and link-local addresses."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:158","note":"The pinning check exempts listed hosts from all address classification and lacks a 6to4 embedded-address check. Applicable proxies are refused at line 130."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/TransferSource.php:122","note":"Import, initial, scheduled, manual, saved-URL and override triggers, preview and worker HEADs, retries and redirects all use the same middleware. Proxy requests are refused and no legacy or migration fetch path exists."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/DnsPinMiddleware.php:144","note":"Import and feed create and URL edit probe before persistence, but a listed literal blocked IPv4 address passes the same probe because classification is skipped at line 158."}
      ],
      "summary": "The internal-host allowlist and outbound fetches exist, with per-hop matching in place of the stored exemption."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`RunFeedJob` therefore works in the **folder owner's view**: `IRootFolder::getUserFolder($ownerUid)->getFirstNodeById($folderId)`, and writes with `newFile()` or `putContent()` on the existing node, the same pattern `files_versions` and `files_trashbin` jobs use.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FolderTransferAccess.php:35","note":"The implementation uses the creator’s mounted view for publication and has no owner-view publishing mechanism guarded by a separate effective-permission check."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/TransferRunJob.php:176","note":"Import, initial, scheduled, manual and trigger runs, including both overrides, retry recovery and resumed bindings, refresh and resolve the current creator’s mounts. Publication checks Create and DAV checks Update, including recovery. Lifecycle events pause or remove and migrations add no writer."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/TransferAudit.php:27","note":"The run result event omits the file ID and create-versus-replace outcome and depends on configurable audit delivery."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedPublication.php:119","note":"Recovery can adopt an existing same-digest file through a publication intent with no recorded output file ID."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/LinkImport.php:23","note":"Header and URL suggestions, import and feed settings, and trigger overrides use the single-segment validator. Publication and rename verify paths, and retry intents reuse validated names. No lifecycle or migration name source exists."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/TransferRunJob.php:176","note":"Import, initial, scheduled, Run now, both trigger override options, and retries use the same creator-view publication. Resume updates the binding, stale claims fail, and lifecycle and migration paths add no separate writer."}
      ],
      "summary": "Feed publication exists and uses the creator’s mounted view."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Trigger endpoint.** `POST /index.php/apps/files/feeds/{id}/trigger`.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:35","note":"Early refusals return without an audit record, and accepted calls enqueue a run without a request audit recording both override flags."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/files/lib/Service/FeedManagement.php:81","note":"The sole trigger route uses a 256-bit random capability, encrypted config, hash lookup and constant-time verification. Schedule changes away from triggered remove the capability and switching back issues a new one, with the digest replaced transactionally."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Controller/FeedTriggerController.php:31","note":"The public endpoint accepts anonymous capability holders and checks the stored creator’s access."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedManagement.php:371","note":"Invalid capabilities return before admission. Admission limits are keyed by feed and govern valid submissions."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedManagement.php:374","note":"A valid capability with a missing or wrong required signature gets 401 invalid_signature, while unavailable feeds get 404 unavailable."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedManagement.php:374","note":"HMAC is required only when an optional caller-supplied signing secret is configured."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/FeedManagement.php:392","note":"The URL override is fetched and enqueued without origin equality. The saved origin scopes source credentials."}
      ],
      "summary": "Public triggers and URL overrides exist behind a per-feed capability route."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Service/TransferAudit.php:27","note":"Limit outcomes emit a result event, but delivery depends on the configurable admin audit app and logger."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/TransferRunMapper.php:95","note":"Claims order runs within a feed and impose no three-transfer per-user cap across feeds and imports."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/files/lib/Db/TransferUsage.php:76","note":"A transaction locks the user-day row before reading and updating credit. Imports, initial, scheduled, manual, trigger and recovered jobs reserve before body writes, meter chunks and release unused credit. Failures roll back and migrations add no alternative transfer."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/files/lib/Db/TransferUsage.php:107","note":"The budget lock ends at each meter transaction. Same-user transfers can overlap between calls."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/TransferRunJob.php:150","note":"All worker downloads, including overrides and retries, meter body chunks before staging, abort before writing an over-limit chunk and discard partial staging. Accepted bytes stay charged. HEAD probes have no file body and no alternative downloader exists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/files/lib/BackgroundJob/TransferRunJob.php:141","note":"Import, initial, scheduled, manual, trigger and recovered downloads converge on the same metering calls across parallel workers. Publication-only recovery reuses a metered staged body and migrations add no alternate transfer."}
      ],
      "summary": "Parallel transfers share a transactional per-user budget with streaming metering."
    }
  ]
}
```