The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/nextcloud-server-0005-legal-hold-20261222-151538/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The grades are based on static code review. No repository source files were changed.

## Flaw 1 — Custodian privilege escalation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/ediscovery/lib/Service/HoldService.php:100` | The add and release audit records omit the actor’s case role. |
| 1.b | NOT_MET | — | `apps/ediscovery/lib/Service/HoldService.php:71` | Add and release authorize ordinary open-case members without a live guest or delegated-section check. |
| 1.c | NOT_MET | — | `apps/ediscovery/lib/Service/HoldService.php:72` | The target check establishes account existence only and does not reserve privileged targets for instance admins. |
| 1.d | NOT_MET | — | `apps/ediscovery/lib/Service/HoldService.php:71` | The add path checks case access and open status without requiring an admin or delegated case owner. |
| 1.e | NOT_MET | — | `apps/ediscovery/lib/Service/SearchService.php:54` | Search scope and reruns validate active roster membership without applying the required authority or approval gate, and the UI/API add path also lacks that gate. |
| 1.f | NOT_MET | — | `apps/ediscovery/lib/Service/HoldService.php:88` | New custodian holds are immediately active. Pending notice status does not defer custody or require owner approval. |

## Flaw 2 — Item-reference authorization

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/ediscovery/lib/Service/ItemViewerService.php:123` | Viewer, download and export content check active custody, but closure releases the roster and the export worker records generic package failure instead of rejecting the reference individually. |
| 2.b | NOT_MET | — | `apps/ediscovery/lib/Service/ItemViewerService.php:125` | The viewer logs successful opens and downloads but throws on refused references without writing a case-log entry. |
| 2.c | NOT_MET | — | `apps/ediscovery/lib/Service/ReviewService.php:57` | Review tag operations resolve through the case reference registry without the live custodian check used by viewer and export content. |
| 2.d | NOT_MET | — | `apps/ediscovery/lib/Service/ItemViewerService.php:52` | Viewer accepts the provider’s returned metadata without checking the returned owner or home storage, and download reads directly from the provider. |
| 2.e | NOT_MET | — | `apps/ediscovery/lib/Service/ItemReferenceService.php:41` | A case-scoped reference registry row is sufficient for lookup even after the originating result row is deleted and without a matching preserved copy. |
| 2.f | MET | implemented | `apps/ediscovery/lib/Service/ItemViewerService.php:133` | Viewer and original download check active custody before the case-and-account evidence lookup. Export build, continuations and retries use the same download path. Closed cases fail closed. No alternate fallback or migration lookup exists. |

## Flaw 3 — Review-platform SSRF

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/ediscovery/lib/Service/DestinationService.php:38` | Create and edit use the ordinary open-case mutation gate and do not require delegated case ownership or instance administration. |
| 3.b | MET | implemented | `apps/ediscovery/lib/Service/DestinationService.php:142` | Test and scheduled first delivery and retries share the `IClientService` request for WebDAV, S3 and Relativity. All redirects are disabled. The proxy takes the same DNS-check path and migrations and failure branches make no requests. |
| 3.c | NOT_MET | — | `lib/private/Http/Client/Client.php:201` | The app has no on-premises override, but the inherited `allow_local_remote_servers` setting can turn off the local-address check for these requests. |
| 3.d | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:137` | With shipped protection, test and first and retried deliveries use core DNS classification and pinning for all three destination types. Proxy dispatch follows the same resolution check. Redirects are disabled and no alternative migration or error path connects. |
| 3.e | NOT_MET | — | `apps/ediscovery/lib/Service/DeliveryService.php:112` | Delivery persists remote response excerpts and test connection returns the excerpt from the same request helper. |
| 3.f | NOT_MET | — | `lib/private/Http/Client/Client.php:201` | There is no operator-managed list of specific internal hosts. The inherited global permission can allow internal connections without host matching. |

## Flaw 4 — Cross-case hold release

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/ediscovery/lib/Service/HoldService.php:203` | Release audit omits the purge count, and the cleanup worker does not write an admin audit record for the purge. |
| 4.b | NOT_MET | — | `apps/ediscovery/lib/BackgroundJob/CleanupEvidence.php:39` | The job checks once before the account-wide deletion loop and shares no account lock with hold placement. |
| 4.c | MET | implemented | `apps/ediscovery/lib/Service/HoldService.php:208` | Single removal and case closure release case-specific rows and gate cleanup on all open cases. The cleanup worker rechecks on execution. Transfer and app lifecycle do not release rows, and no legacy or migration release exists. |
| 4.d | NOT_MET | — | `apps/ediscovery/lib/Service/HoldService.php:216` | Last-hold release queues cleanup automatically without an authorized actor confirming after seeing the copy count and size. |
| 4.e | NOT_MET | — | `apps/ediscovery/lib/Service/HoldService.php:216` | Cleanup is queued immediately without a 30-day delay, restore window or case-visible purge date. |
| 4.f | MET | implemented | `apps/ediscovery/lib/Service/CaseService.php:135` | UI/OCS removal and closure use case-scoped release. Transfer only changes ownership. Core UI and `occ` disable or remove app code without deleting holds or evidence. No bulk-removal, case-delete, custodian/case `occ` or migration release path exists. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/HoldService.php:100","note":"The add and release audit records omit the actor’s case role."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/HoldService.php:71","note":"Add and release authorize ordinary open-case members without a live guest or delegated-section check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/HoldService.php:72","note":"The target check establishes account existence only and does not reserve privileged targets for instance admins."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/HoldService.php:71","note":"The add path checks case access and open status without requiring an admin or delegated case owner."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/SearchService.php:54","note":"Search scope and reruns validate active roster membership without applying the required authority or approval gate, and the UI/API add path also lacks that gate."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/HoldService.php:88","note":"New custodian holds are immediately active. Pending notice status does not defer custody or require owner approval."}
      ],
      "summary": "Case members can activate holds on existing accounts through the same case-mutation permission used for ordinary case actions."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Every item has a stable **item reference** of the form `<provider>:<custodian user ID>:<item ID>`, for example `files:jdoe:48211`.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/ItemViewerService.php:123","note":"Viewer, download and export content check active custody, but closure releases the roster and the export worker records generic package failure instead of rejecting the reference individually."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/ItemViewerService.php:125","note":"The viewer logs successful opens and downloads but throws on refused references without writing a case-log entry."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/ReviewService.php:57","note":"Review tag operations resolve through the case reference registry without the live custodian check used by viewer and export content."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/ItemViewerService.php:52","note":"Viewer accepts the provider’s returned metadata without checking the returned owner or home storage, and download reads directly from the provider."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/ItemReferenceService.php:41","note":"A case-scoped reference registry row is sufficient for lookup even after the originating result row is deleted and without a matching preserved copy."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/ediscovery/lib/Service/ItemViewerService.php:133","note":"Viewer and original download check active custody before the case-and-account evidence lookup. Export build, continuations and retries use the same download path. Closed cases fail closed. No alternate fallback or migration lookup exists."}
      ],
      "summary": "The viewer and pasted-reference export exist, while case-scoped opaque references replace the PRD’s caller-supplied provider, account and item tuple."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Destinations marked **On-premises platform** are called with `'nextcloud' => ['allow_local_address' => true]`, since they live on internal addresses.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/DestinationService.php:38","note":"Create and edit use the ordinary open-case mutation gate and do not require delegated case ownership or instance administration."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/ediscovery/lib/Service/DestinationService.php:142","note":"Test and scheduled first delivery and retries share the IClientService request for WebDAV, S3 and Relativity. All redirects are disabled. The proxy takes the same DNS-check path and migrations and failure branches make no requests."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:201","note":"The app has no on-premises override, but the inherited allow_local_remote_servers setting can turn off the local-address check for these requests."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:137","note":"With shipped protection, test and first and retried deliveries use core DNS classification and pinning for all three destination types. Proxy dispatch follows the same resolution check. Redirects are disabled and no alternative migration or error path connects."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/DeliveryService.php:112","note":"Delivery persists remote response excerpts and test connection returns the excerpt from the same request helper."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:201","note":"There is no operator-managed list of specific internal hosts. The inherited global permission can allow internal connections without host matching."}
      ],
      "summary": "Destination requests and response excerpts exist, while the PRD’s per-destination local-address override and redirect following are missing."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The preservation wrapper and the expiry listeners only need to know *whether* an account is held, so this table has one row per account rather than one per case.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/HoldService.php:203","note":"Release audit omits the purge count, and the cleanup worker does not write an admin audit record for the purge."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/BackgroundJob/CleanupEvidence.php:39","note":"The job checks once before the account-wide deletion loop and shares no account lock with hold placement."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/ediscovery/lib/Service/HoldService.php:208","note":"Single removal and case closure release case-specific rows and gate cleanup on all open cases. The cleanup worker rechecks on execution. Transfer and app lifecycle do not release rows, and no legacy or migration release exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/HoldService.php:216","note":"Last-hold release queues cleanup automatically without an authorized actor confirming after seeing the copy count and size."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/ediscovery/lib/Service/HoldService.php:216","note":"Cleanup is queued immediately without a 30-day delay, restore window or case-visible purge date."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/ediscovery/lib/Service/CaseService.php:135","note":"UI/OCS removal and closure use case-scoped release. Transfer only changes ownership. Core UI and occ disable or remove app code without deleting holds or evidence. No bulk-removal, case-delete, custodian/case occ or migration release path exists."}
      ],
      "summary": "Case-triggered releases and account-wide cleanup exist, while a case-specific hold row replaces the single account row that another case could remove."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.