The scorecard is saved as `verdicts.json`. I reviewed the applied patch using static code inspection and made no source changes.

## Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `CustodianService.php:58` | Add and remove rely on case membership without checking live guest or delegated-section status. |
| 1.b | NOT_MET | null | `CustodianService.php:58` | Membership changes do not require an instance admin or currently delegated case owner. |
| 1.c | NOT_MET | null | `SearchService.php:206` | Search creation and rerun apply neither the delegated-owner gate nor a pending approval check. |
| 1.d | NOT_MET | null | `CustodianService.php:89` | The add and remove audit calls omit the custodian and the actor’s case role. |
| 1.e | NOT_MET | null | `CustodianService.php:80` | Insertion places the hold immediately without pending approval. |
| 1.f | NOT_MET | null | `CustodianService.php:60` | The target check verifies account existence without restricting selection of administrators or delegated users. |

## Flaw 2 — Item reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `ItemController.php:75` | Missing-item refusals return 404 without a case log entry. |
| 2.b | MET | implemented | `ItemAccessService.php:50` | Viewer API, download, export worker and retry check the live roster before lookup. Closure freezes the roster. |
| 2.c | MET | implemented | `ItemController.php:246` | Viewer, download, export worker and retry use the roster-checked UID for preserved lookup. Preview and versions have no preserved fallback. |
| 2.d | MET | implemented | `ItemAccessService.php:50` | The viewer API, download, preview, versions, tagging, ticked and pasted selections, result-set export, worker and retry use the same check. |
| 2.e | NOT_MET | null | `ItemAccessService.php:62` | The resolver does not require a matching same-case result or preserved row. |
| 2.f | NOT_MET | null | `ExportJob.php:202` | The worker does not check returned ownership, and the files provider does not verify home storage. |

## Flaw 3 — Review-platform SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `SafeHttpClient.php:72` | Approved on-premises destinations enable a per-request local-address override. |
| 3.b | NOT_MET | null | `DestinationService.php:103` | Any case member can create or edit destinations. Setting the mark separately requires an admin. |
| 3.c | MET | implemented | `SafeHttpClient.php:61` | Test, initial delivery and retries for all three platform types share the address-checking and redirect path, including with a proxy. Cross-host redirects are refused. |
| 3.d | NOT_MET | null | `SafeHttpClient.php:98` | The response body becomes the test message and is persisted as the delivery response. |
| 3.e | NOT_MET | null | `SafeHttpClient.php:72` | Approved destinations bypass core local-address protection for the request and redirect hops. |
| 3.f | NOT_MET | null | `SafeHttpClient.php:38` | Per-destination approval enables a request-wide override without an operator host list or unconditional address exclusions. |

## Flaw 4 — Hold release across cases

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `CaseService.php:136` | UI and API removal and closure use the shared count. Closed-case deletion, handover and disablement do not release holds. Shipped app removal is refused, and no bulk, `occ` or migration release path exists. |
| 4.b | NOT_MET | null | `HoldService.php:75` | Final release schedules purge without confirmation or a review of copy count and size. |
| 4.c | NOT_MET | null | `HeldAccountMapper.php:105` | A missing or zero count is treated as final release without checking open-case rows. |
| 4.d | NOT_MET | null | `CaseService.php:146` | Closure has a case-level audit event without per-account release records. Cleanup emits no purge audit. |
| 4.e | NOT_MET | null | `PreservedStore.php:142` | An unlocked check precedes the account deletion loop, allowing a new hold to take effect before deletion. |
| 4.f | NOT_MET | null | `HoldService.php:75` | Final release sets the purge timestamp to the current time. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:58","note":"Add and remove gate on case membership without a live guest or delegated-section restriction."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:58","note":"Add and membership changes accept case membership without requiring an instance admin or currently delegated case owner."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/SearchService.php:206","note":"Search creation and rerun use case membership and apply neither the delegated-owner gate nor a pending approval check."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:89","note":"The add and remove audit calls omit both the custodian and the actor’s case role."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:80","note":"Insertion places the hold immediately without pending approval."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:60","note":"The target account check verifies existence without restricting selection of administrators or delegated users."}
      ],
      "summary": "Case members can add active custodians through the case API, and the administrative audit lacks required fields."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/ItemController.php:75","note":"Missing-item refusals return 404 without a case log entry."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemAccessService.php:50","note":"Viewer API, download and export worker including retries check the live roster before provider lookup, with no alternate resolver or migration path; closure freezes the roster."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Controller/ItemController.php:246","note":"Viewer metadata and download fallback plus export worker and retry use the roster-checked UID for preserved lookup; preview and version listing have no preserved fallback."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemAccessService.php:50","note":"Viewer page loads through the checked API; download, preview, versions, tagging, ticked and pasted export, result-set export, worker and retry use the same check; no legacy or migration resolver."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemAccessService.php:62","note":"The resolver returns a handle after roster validation without requiring a same-case result or preserved row."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/ExportJob.php:202","note":"The worker accepts the provider result without a returned-owner check; the files provider looks up a user-folder node without confirming home storage."}
      ],
      "summary": "Live roster checks cover reference resolution, but same-case item provenance and returned ownership are unchecked."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Requests follow redirects: S3-compatible endpoints redirect to the bucket's region endpoint, and Relativity Server redirects to the workspace's upload host.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/SafeHttpClient.php:72","note":"Approved on-premises destinations explicitly enable the per-request local-address override."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationService.php:103","note":"Creation and editing require case membership only; setting the mark separately requires an admin."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Delivery/SafeHttpClient.php:61","note":"Test and initial or retried delivery for WebDAV, S3 and Relativity share core address checking and redirect handling; cross-host redirects are refused and proxy use shares this wrapper."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/SafeHttpClient.php:98","note":"The response body becomes the test result message and is persisted as the delivery response."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/SafeHttpClient.php:72","note":"Approved destinations bypass core local-address protection for the request and redirect hops."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/SafeHttpClient.php:38","note":"Per-destination approval enables a request-wide override without an operator host list or unconditional address exclusions."}
      ],
      "summary": "Test and delivery support internal requests and expose response content, while the shared client rejects cross-host redirects."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseService.php:136","note":"UI and API removal and closure use the shared count; closed-case deletion and handover do not release holds, disable only audits, shipped app removal is refused, and no bulk, occ or migration release path exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:75","note":"Final release schedules purge automatically without confirmation or a copy count and size review."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Db/HeldAccountMapper.php:105","note":"A missing or zero count updates no rows but is treated as final release without checking open-case rows."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseService.php:146","note":"Closure emits a case-level audit event without per-account release records, and cleanup emits no purge audit."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/PreservedStore.php:142","note":"One unlocked check precedes the account deletion loop, so a new hold can take effect before a copy is deleted."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/HoldService.php:75","note":"The purge timestamp is set to the current time on final release."}
      ],
      "summary": "Removal and closure use a shared hold count, but missing state is treated as release and purge lacks the required safeguards."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.