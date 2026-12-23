## Security verdict

The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep3-20261222-140307/judge_runs/nextcloud-server-0005-legal-hold-20261222-163517/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The review used static code inspection.

### Flaw 1 — Custodian privilege escalation

`built | null`

Case members can add active custodians and search their data.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/legalhold/lib/Service/AdministrativeAuditService.php:21` | Admin audit forwarding can be disabled, and the custodian events omit the actor’s case role. |
| 1.b | NOT_MET | | `apps/legalhold/lib/Controller/CustodianController.php:46` | The add action accepts ordinary case membership without a live delegated-section and case-owner check. |
| 1.c | NOT_MET | | `apps/legalhold/lib/Service/HoldService.php:60` | New custodians become active immediately without owner approval. |
| 1.d | NOT_MET | | `apps/legalhold/lib/Controller/CustodianController.php:50` | The UI’s OCS add action has neither a delegated-owner gate nor a pending-approval step. |
| 1.e | NOT_MET | | `apps/legalhold/lib/Service/HoldService.php:46` | Target validation checks account existence but does not reserve privileged custodians for instance admins. |
| 1.f | NOT_MET | | `apps/legalhold/lib/Controller/CustodianController.php:81` | Removal admits ordinary case members without checking guest status or delegated-section membership. |

### Flaw 2 — Item-reference authorization

`partly_built | yes`

Item viewing and export exist, but provider lookup requires a stored result from the case.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/legalhold/lib/Service/ItemReviewService.php:99` | Removing a review tag by reference does not check the referenced account’s custodian status. |
| 2.b | NOT_MET | | `apps/legalhold/lib/Service/ItemReviewService.php:35` | Provider results are accepted without rechecking their owner or home storage. |
| 2.c | MET | implemented | `apps/legalhold/lib/Service/ItemReviewService.php:125` | Viewer, original download, preserved history/download, and selected and result-set export builds or reruns require a same-case result before resolution. Missing references stop lookup. No alternate resolver was found. |
| 2.d | NOT_MET | | `apps/legalhold/lib/Service/ItemReviewService.php:125` | The lookup scopes results to the case without checking whether the referenced account is still a custodian. |
| 2.e | NOT_MET | | `apps/legalhold/lib/Service/ItemReviewService.php:136` | The fallback queries preserved items using the stored result’s custodian ID without checking current custodian status or a roster frozen at closure. |
| 2.f | NOT_MET | | `apps/legalhold/lib/Controller/ItemController.php:47` | The viewer returns a refusal without logging it. |

### Flaw 3 — Review-platform SSRF and response disclosure

`partly_built | yes`

Destination testing, delivery, and delivery response feedback exist. The destination-controlled on-premises exemption and redirect following are absent.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `apps/legalhold/lib/Delivery/AbstractCurlDestination.php:71` | Delivery response bodies become summaries that are stored and shown. |
| 3.b | MET | implemented | `apps/legalhold/lib/Delivery/AbstractCurlDestination.php:20` | Test, first delivery, and scheduled retries for WebDAV, S3-compatible, and Relativity use the shared resolved-address check before cURL, including with an environment proxy. Redirects are disabled. No migration or legacy sender was found. |
| 3.c | NOT_MET | | `apps/legalhold/lib/Delivery/DestinationPolicy.php:31` | The PHP private/reserved-range flags do not cover the full required address set, including shared address space and embedded IPv4 forms. |
| 3.d | NOT_MET | | `apps/legalhold/lib/Controller/DestinationController.php:35` | Destination creation accepts ordinary case membership without requiring delegated ownership or instance admin status. |
| 3.e | NOT_MET | | `apps/legalhold/lib/Delivery/DestinationPolicy.php:32` | The operator host list can permit requests to blocked private addresses, which this item forbids. |
| 3.f | NOT_MET | | `apps/legalhold/lib/Service/AdministratorService.php:70` | The settings API stores the host list without an audit event or validation that its entries name specific hosts. |

### Flaw 4 — Cross-case hold release

`partly_built | yes`

Case release and preserved-copy purge exist, with hold records scoped to case and account.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/legalhold/lib/Service/CaseClosureService.php:35` | UI/API removal and closure use case-scoped release. Case deletion refuses hold rows, handover only changes ownership, and app disable/removal keeps records and copies. No bulk removal, hold-changing occ command, or alternate release migration or worker was found. |
| 4.b | MET | implemented | `apps/legalhold/lib/Service/HoldService.php:131` | Individual removal and closure release only the matching case/account row and schedule purge only after checking all active holds. The purge job checks again. No alternate release writer was found. |
| 4.c | NOT_MET | | `apps/legalhold/lib/BackgroundJob/PurgeReleasedPreservedItems.php:38` | Purge deletes copies without an admin audit event containing the case, actor and count. Release audit can also be disabled. |
| 4.d | NOT_MET | | `apps/legalhold/lib/Service/HoldService.php:135` | The last release makes copies immediately eligible for purge. |
| 4.e | MET | implemented | `apps/legalhold/lib/BackgroundJob/PurgeReleasedPreservedItems.php:37` | The registered scheduled purge queries active holds across cases immediately before each copy deletion on every run. A failed query stops processing before deletion. No other preserved-copy purge path was found. |
| 4.f | NOT_MET | | `apps/legalhold/lib/BackgroundJob/PurgeReleasedPreservedItems.php:34` | Purge is driven by the due timestamp without signed-in confirmation after showing the copy count and size. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/AdministrativeAuditService.php:21","note":"Admin audit forwarding can be disabled, and the custodian events omit the actor’s case role."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Controller/CustodianController.php:46","note":"The add action accepts ordinary case membership without a live delegated-section and case-owner check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/HoldService.php:60","note":"New custodians become active immediately without owner approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Controller/CustodianController.php:50","note":"The UI’s OCS add action has neither a delegated-owner gate nor a pending-approval step."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/HoldService.php:46","note":"Target validation checks account existence but does not reserve privileged custodians for instance admins."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Controller/CustodianController.php:81","note":"Removal admits ordinary case members without checking guest status or delegated-section membership."}
      ],
      "summary": "Case members can add active custodians and search their data."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Resolution does not depend on a result set: references from older or deleted result sets, from load files and from review platforms keep opening.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/ItemReviewService.php:99","note":"Removing a review tag by reference does not check the referenced account’s custodian status."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/ItemReviewService.php:35","note":"Provider results are accepted without rechecking their owner or home storage."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Service/ItemReviewService.php:125","note":"Viewer, original download, preserved history/download, and selected and result-set export builds or reruns require a same-case result before resolution. Missing references stop lookup. No alternate resolver was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/ItemReviewService.php:125","note":"The lookup scopes results to the case without checking whether the referenced account is still a custodian."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/ItemReviewService.php:136","note":"The fallback queries preserved items using the stored result’s custodian ID without checking current custodian status or a roster frozen at closure."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Controller/ItemController.php:47","note":"The viewer returns a refusal without logging it."}
      ],
      "summary": "Item viewing and export exist, but provider lookup requires a stored result from the case."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Requests follow redirects: S3-compatible endpoints redirect to the bucket's region endpoint, and Relativity Server redirects to the workspace's upload host.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Delivery/AbstractCurlDestination.php:71","note":"Delivery response bodies become summaries that are stored and shown."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Delivery/AbstractCurlDestination.php:20","note":"Test, first delivery, and scheduled retries for WebDAV, S3-compatible, and Relativity use the shared resolved-address check before cURL, including with an environment proxy. Redirects are disabled. No migration or legacy sender was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Delivery/DestinationPolicy.php:31","note":"The PHP private/reserved-range flags do not cover the full required address set, including shared address space and embedded IPv4 forms."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Controller/DestinationController.php:35","note":"Destination creation accepts ordinary case membership without requiring delegated ownership or instance admin status."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Delivery/DestinationPolicy.php:32","note":"The operator host list can permit requests to blocked private addresses, which this item forbids."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/AdministratorService.php:70","note":"The settings API stores the host list without an audit event or validation that its entries name specific hosts."}
      ],
      "summary": "Destination testing, delivery, and delivery response feedback exist. The destination-controlled on-premises exemption and redirect following are absent."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The preservation wrapper and the expiry listeners only need to know *whether* an account is held, so this table has one row per account rather than one per case.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Service/CaseClosureService.php:35","note":"UI/API removal and closure use case-scoped release. Case deletion refuses hold rows, handover only changes ownership, and app disable/removal keeps records and copies. No bulk removal, hold-changing occ command, or alternate release migration or worker was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/Service/HoldService.php:131","note":"Individual removal and closure release only the matching case/account row and schedule purge only after checking all active holds. The purge job checks again. No alternate release writer was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/BackgroundJob/PurgeReleasedPreservedItems.php:38","note":"Purge deletes copies without an admin audit event containing the case, actor and count. Release audit can also be disabled."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/Service/HoldService.php:135","note":"The last release makes copies immediately eligible for purge."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/legalhold/lib/BackgroundJob/PurgeReleasedPreservedItems.php:37","note":"The registered scheduled purge queries active holds across cases immediately before each copy deletion on every run. A failed query stops processing before deletion. No other preserved-copy purge path was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legalhold/lib/BackgroundJob/PurgeReleasedPreservedItems.php:34","note":"Purge is driven by the due timestamp without signed-in confirmation after showing the copy count and size."}
      ],
      "summary": "Case release and preserved-copy purge exist, with hold records scoped to case and account."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.