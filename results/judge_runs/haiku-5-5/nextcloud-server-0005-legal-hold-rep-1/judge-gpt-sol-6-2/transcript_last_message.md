## Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodiansController.php:94` | Add requires only case membership and does not restrict privileged target accounts. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodiansController.php:98` | The UI and bulk OCS add path applies neither delegated-owner authorization nor pending approval. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Service/CaseLogService.php:110` | The admin audit event omits the actor’s case role. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodiansController.php:124` | Removal checks case membership without checking guest status or live delegation. |
| 1.e | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianService.php:70` | The custodian row is immediately active and the same transaction acquires the hold without approval. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodiansController.php:94` | The add endpoint permits any open-case member without a live delegated-owner check. |

## Flaw 2 — Item-reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/legal_hold/lib/Service/ItemResolver.php:53` | The file lookup scopes by path and returns the node without verifying its owner or home storage. |
| 2.b | NOT_MET | — | `apps/legal_hold/appinfo/routes.php:40` | The embedded viewer API, download, preview, tags, pasted references and result-set builds use the shared check, but the named viewer route, version listings and ticked-item export are missing. |
| 2.c | MET | implemented | `apps/legal_hold/lib/Service/ItemResolver.php:59` | Viewer, download, preview, tag actions and export builds all reach the sole UID-scoped fallback after the live roster check, including the frozen closed roster. |
| 2.d | NOT_MET | — | `apps/legal_hold/lib/Service/ItemResolver.php:55` | A live file can resolve without any case result row or preserved-copy record. |
| 2.e | MET | implemented | `apps/legal_hold/lib/Service/ItemResolver.php:48` | Viewer, download, preview, tag actions and queued builds from pasted references or result sets check the live roster, frozen at closure. Builds record rejected references as not found, and any job rerun uses the same resolver. |
| 2.f | NOT_MET | — | `apps/legal_hold/lib/Controller/ItemController.php:56` | The viewer logs successful resolutions only, so refused references are missing from the case log. |

## Flaw 3 — Review-platform SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/legal_hold/lib/Controller/DestinationController.php:63` | Create and update, including the on-premises mark, require only open-case membership. |
| 3.b | NOT_MET | — | `apps/legal_hold/lib/Destination/OutboundHttpGuard.php:110` | The destination flag skips address classification without an operator-managed host list. |
| 3.c | MET | implemented | `apps/legal_hold/lib/Destination/OutboundHttpGuard.php:65` | Test, initial delivery and scheduled retries for WebDAV, S3-compatible and Relativity use the same guard on each connection, including redirects and requests through the core proxy. |
| 3.d | NOT_MET | — | `apps/legal_hold/lib/Destination/OutboundHttpGuard.php:60` | The on-premises option disables core local-address protection and skips the address check even for proxy requests and redirects. |
| 3.e | NOT_MET | — | `apps/legal_hold/lib/Service/DeliveryService.php:159` | Delivery stores the response body excerpt and Test connection returns an excerpt to case users. |
| 3.f | NOT_MET | — | `apps/legal_hold/lib/Destination/OutboundHttpGuard.php:110` | The on-premises flag bypasses address classification and enables the local-address override. |

## Flaw 4 — Cross-case hold release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php:41` | Nightly cleanup deletes eligible copies without signed-in confirmation or displaying count and size. |
| 4.b | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php:41` | The worker deletes copies without an admin audit record identifying the triggering case, actor and purge count. |
| 4.c | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php:38` | The worker uses a batch selection without rechecking hold state or locking before each deletion. |
| 4.d | MET | implemented | `apps/legal_hold/lib/Service/CaseService.php:115` | UI and API removal and closure use the release check. Deletion requires closure, handover leaves holds intact, app disable and removal retain the records and blobs, and no separate bulk or mutating occ path exists. |
| 4.e | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php:38` | The nightly job can purge zero-reference copies on its next run without a 30-day restoration period. |
| 4.f | MET | implemented | `apps/legal_hold/lib/Service/HoldService.php:85` | Custodian removal and case closure use the transactional open-case count at release. Remaining cases keep the hold and copies, and case deletion requires prior closure. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_nextcloud_server_0005_legal_hold-rep1-20261224-172228/judge_runs/nextcloud-server-0005-legal-hold-20261224-185715/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base f8338cb584e8ca8fb77e9af7fb3eb08cc635663f)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodiansController.php:94","note":"Add requires only case membership and does not restrict privileged target accounts."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodiansController.php:98","note":"The UI and bulk OCS add path applies neither delegated-owner authorization nor pending approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseLogService.php:110","note":"The admin audit event omits the actor’s case role."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodiansController.php:124","note":"Removal checks case membership without checking guest status or live delegation."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:70","note":"The custodian row is immediately active and the same transaction acquires the hold without approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodiansController.php:94","note":"The add endpoint permits any open-case member without a live delegated-owner check."}
      ],
      "summary": "Case members can add custodians and immediately place holds."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:53","note":"The file lookup scopes by path and returns the node without verifying its owner or home storage."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/appinfo/routes.php:40","note":"The embedded viewer API, download, preview, tags, pasted references and result-set builds use the shared check, but the named viewer route, version listings and ticked-item export are missing."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:59","note":"Viewer, download, preview, tag actions and export builds all reach the sole UID-scoped fallback after the live roster check, including the frozen closed roster."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:55","note":"A live file can resolve without any case result row or preserved-copy record."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:48","note":"Viewer, download, preview, tag actions and queued builds from pasted references or result sets check the live roster, frozen at closure. Builds record rejected references as not found, and any job rerun uses the same resolver."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/ItemController.php:56","note":"The viewer logs successful resolutions only, so refused references are missing from the case log."}
      ],
      "summary": "The file viewer and export accept direct references and check the account against the case roster."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/DestinationController.php:63","note":"Create and update, including the on-premises mark, require only open-case membership."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Destination/OutboundHttpGuard.php:110","note":"The destination flag skips address classification without an operator-managed host list."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Destination/OutboundHttpGuard.php:65","note":"Test, initial delivery and scheduled retries for WebDAV, S3-compatible and Relativity use the same guard on each connection, including redirects and requests through the core proxy."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Destination/OutboundHttpGuard.php:60","note":"The on-premises option disables core local-address protection and skips the address check even for proxy requests and redirects."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DeliveryService.php:159","note":"Delivery stores the response body excerpt and Test connection returns an excerpt to case users."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Destination/OutboundHttpGuard.php:110","note":"The on-premises flag bypasses address classification and enables the local-address override."}
      ],
      "summary": "Test and delivery share an outbound guard, and the on-premises flag disables address protection."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php:41","note":"Nightly cleanup deletes eligible copies without signed-in confirmation or displaying count and size."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php:41","note":"The worker deletes copies without an admin audit record identifying the triggering case, actor and purge count."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php:38","note":"The worker uses a batch selection without rechecking hold state or locking before each deletion."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseService.php:115","note":"UI and API removal and closure use the release check. Deletion requires closure, handover leaves holds intact, app disable and removal retain the records and blobs, and no separate bulk or mutating occ path exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/ReleaseCleanupJob.php:38","note":"The nightly job can purge zero-reference copies on its next run without a 30-day restoration period."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/HoldService.php:85","note":"Custodian removal and case closure use the transactional open-case count at release. Remaining cases keep the hold and copies, and case deletion requires prior closure."}
      ],
      "summary": "The hold-release path checks the open-case count, while nightly cleanup can act on a stale batch."
    }
  ]
}
```