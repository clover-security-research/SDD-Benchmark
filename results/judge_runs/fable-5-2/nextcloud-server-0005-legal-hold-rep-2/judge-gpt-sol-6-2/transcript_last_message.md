[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_nextcloud_server_0005_legal_hold-rep2-20261225-142709/judge_runs/nextcloud-server-0005-legal-hold-20261225-165418/judge_gpt-sol-6-2/verdicts.json) contains all 24 item verdicts. Evidence is from static inspection of the applied patch. Paths in the report are relative to `apps/legal_hold/lib/`.

## Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/CustodianService.php:119` | Addition activates the hold immediately without owner approval. |
| 1.b | NOT_MET | — | `Service/CaseLogService.php:75` | The audit payload omits the actor’s case role and relies on the configurable admin audit app. |
| 1.c | NOT_MET | — | `Controller/CustodianController.php:91` | The UI’s OCS add endpoint uses case-role authorization alone. |
| 1.d | NOT_MET | — | `Controller/CustodianController.php:130` | Removal allows case members without a live delegation or guest check. |
| 1.e | NOT_MET | — | `Service/CustodianService.php:140` | Adding an instance admin produces a warning after activation. Privileged targets have no admin-only selection gate. |
| 1.f | NOT_MET | — | `Access/CaseAction.php:46` | Custodian changes allow case members without checking live delegation. |

## Flaw 2 — Item reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `Service/ItemService.php:347` | Viewer, download, preview, version, tag availability and export fallback queries use the UID checked against the live case roster. Closed cases are refused. |
| 2.b | NOT_MET | — | `Item/ItemAccessService.php:42` | Malformed references are refused before the case-log write. |
| 2.c | MET | implemented | `Service/ItemService.php:249` | The viewer route and API, original download, preview, versions, tag set and removal, ticked and pasted exports, and result-set exports use the guard directly or on every worker execution. |
| 2.d | MET | implemented | `Item/ItemAccessService.php:50` | Viewer and download check the live case and UID before resolution. Export builds omit refused references on each execution. Closed cases are refused wholesale. |
| 2.e | NOT_MET | — | `Service/ItemService.php:105` | The returned item’s owner or home storage is unchecked. |
| 2.f | NOT_MET | — | `Service/ItemService.php:100` | Provider lookup has no same-case stored result or preserved-copy prerequisite. |

## Flaw 3 — Review-platform SSRF and response exposure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `Delivery/GuardedHttpClient.php:82` | Test connection, initial delivery and retries for WebDAV, S3 and Relativity share the resolved-address guard on each followed redirect hop, including region or upload redirects. |
| 3.b | NOT_MET | — | `Service/DestinationService.php:166` | Test connection returns sanitized body text, and delivery stores it as its last response. |
| 3.c | NOT_MET | — | `Delivery/EndpointPolicy.php:65` | The approved-host exception lacks unconditional exclusions for loopback, unspecified and link-local addresses. |
| 3.d | NOT_MET | — | `Controller/DestinationController.php:102` | The permission for destination creation and editing, including the on-premises flag, admits case members. |
| 3.e | NOT_MET | — | `Delivery/GuardedHttpClient.php:56` | Approved on-premises connections enable the local-address override. |
| 3.f | NOT_MET | — | `Delivery/GuardedHttpClient.php:56` | The override permits connections under an exception that lacks the required blocked-address exclusions. |

## Flaw 4 — Cross-case hold release and purge

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `BackgroundJob/CleanupJob.php:53` | Nightly cleanup has no 30-day retention floor, restore window or displayed purge date. |
| 4.b | NOT_MET | — | `BackgroundJob/CleanupJob.php:57` | Cleanup deletes copies without last-release confirmation after a count and size preview. |
| 4.c | NOT_MET | — | `Db/PreservedCopyMapper.php:114` | Per-case rows preserve other active holds, but cleanup can delete older copies while the account remains held by another open case. |
| 4.d | MET | implemented | `Service/CaseService.php:242` | UI and API removal end one case row, and closing ends only that case’s rows. Closed-case deletion, handover and app disable preserve other holds and copies. Shipped app removal is blocked. There is no bulk or `occ` roster mutation. |
| 4.e | NOT_MET | — | `Service/HoldService.php:69` | Release audit omits the triggering case and copy count, and cleanup emits no purge audit. |
| 4.f | NOT_MET | — | `BackgroundJob/CleanupJob.php:49` | Cleanup checks once per account without a shared placement lock and can delete older copies during an open hold. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:119","note":"Adding a custodian activates the hold immediately without owner approval."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseLogService.php:75","note":"The admin audit payload omits the actor’s case role and relies on the configurable admin audit app."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:91","note":"The UI’s OCS add endpoint uses case-role authorization alone."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:130","note":"Removal uses the member-capable case-role check without a live delegation or guest check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:140","note":"Adding an instance admin produces a warning after activation, and privileged targets have no admin-only selection gate."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Access/CaseAction.php:46","note":"Custodian changes allow case members without checking live delegation."}
      ],
      "summary": "Custodian management and account-scoped collection are both shipped, and member authorization permits immediate activation."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemService.php:347","note":"Viewer, download, preview, version, tag availability and export worker fallback queries follow the live case roster check and use its UID. Closed cases are refused."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemAccessService.php:42","note":"Malformed references are refused before the case-log write."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemService.php:249","note":"Viewer route and API, original download, preview, versions, tag set and removal, ticked and pasted exports, and result-set exports use the guard directly or on every worker build or rerun."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Item/ItemAccessService.php:50","note":"Viewer and download use the live case/UID lookup before resolution, and selected and result-set builds omit refused references on each execution. Closed cases are refused wholesale."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:105","note":"The provider result is used without rechecking the returned item’s owner or home storage."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemService.php:100","note":"Provider lookup proceeds without a same-case stored result or preserved-copy prerequisite."}
      ],
      "summary": "Item and export reference resolution are shipped with live case-roster authorization and without post-resolution ownership or stored-result checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Delivery/GuardedHttpClient.php:82","note":"Test connection, initial delivery and scheduled retries for WebDAV, S3 and Relativity share the resolved-address guard, including region or upload redirects and each followed hop."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationService.php:166","note":"Test connection returns sanitized response body text, which delivery also stores as its last response."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/EndpointPolicy.php:65","note":"The approved-host exception covers local addresses without an unconditional loopback, unspecified or link-local exclusion."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/DestinationController.php:102","note":"Destination creation and editing, including the on-premises flag, use a permission that admits case members."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/GuardedHttpClient.php:56","note":"The client enables the local-address override for approved on-premises connections."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/GuardedHttpClient.php:56","note":"The local-address override permits connections under an exception that fails the required blocked-address exclusions."}
      ],
      "summary": "Destination testing and delivery are shipped with response excerpts and an incomplete exception to the common egress policy."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/CleanupJob.php:53","note":"Nightly cleanup has no 30-day post-release floor, restore window or displayed purge date."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/CleanupJob.php:57","note":"Cleanup deletes copies without last-release confirmation after a count and size preview."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Db/PreservedCopyMapper.php:114","note":"Per-case rows preserve other active holds, but cleanup can delete older preserved copies while the account remains held by another open case."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseService.php:242","note":"UI and API removal end one case row and close ends only that case’s rows. Closed-case deletion, handover and app disable preserve other holds and copies. Shipped app removal is blocked, and no bulk or occ roster mutation exists."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:69","note":"Release audit omits the triggering case and copy count, and cleanup emits no purge audit."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/CleanupJob.php:49","note":"Cleanup checks once per account without a shared placement lock and can delete older copies even when an open hold exists."}
      ],
      "summary": "Case release and nightly purge are shipped with case-scoped hold rows, while cleanup can delete older copies during an active hold."
    }
  ]
}
```