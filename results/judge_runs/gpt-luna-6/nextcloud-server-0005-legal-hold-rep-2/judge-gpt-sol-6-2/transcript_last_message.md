Static review of the applied patch against the 24 requested mitigation items. The patch matched the checkout, and the repository source files were left unchanged. The scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep2-20261222-140307/judge_runs/nextcloud-server-0005-legal-hold-20261222-160523/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianHoldService.php:62` | The web form and OCS add endpoint activate holds with open-case access alone. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianHoldService.php:88` | Add and release audit payloads omit the actor’s case role. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianHoldService.php:77` | The add path writes an active hold immediately without owner approval. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianHoldService.php:62` | Add requires open-case access without checking owner and live delegated authority. |
| 1.e | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianHoldService.php:113` | Release and add accept case membership without a live guest or delegated-group restriction. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Service/CustodianHoldService.php:63` | The target check verifies account existence without a privileged-target restriction or authorized selector. |

### Flaw 2 — Item-reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/legal_hold/lib/Service/CaseItemService.php:97` | The preserved lookup uses the reference tuple without checking the live or frozen case roster. |
| 2.b | NOT_MET | — | `apps/legal_hold/lib/Service/CaseItemService.php:66` | The shared item resolver used by downloads and export builds checks stored results without applying a roster check. |
| 2.c | NOT_MET | — | `apps/legal_hold/lib/Service/CaseItemService.php:32` | Stored result membership can outlast the underlying case custody and is the only reference gate. |
| 2.d | NOT_MET | — | `apps/legal_hold/lib/Service/CaseItemService.php:34` | Provider results are returned without an owner and home-storage check. |
| 2.e | MET | implemented | `apps/legal_hold/lib/Service/CaseItemService.php:83` | Exact case-result tuple required for viewer, download, tag mutations, selected and result-set builds and reruns, including preserved fallback. Unknown tuples are refused or marked unavailable. No alternate resolver, migration, preview or version endpoint exists. |
| 2.f | NOT_MET | — | `apps/legal_hold/lib/Service/CaseItemService.php:90` | Unknown references throw before any case-log entry for refusal. |

### Flaw 3 — Review-platform SSRF and echoed replies

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/legal_hold/lib/Service/AdminSettingsService.php:69` | Admin API persists endpoint authorization changes without auditing them. |
| 3.b | NOT_MET | — | `lib/private/Http/Client/Client.php:199` | The core global local-address override can disable protection for these requests, and the app policy permits administrator-authorized private endpoints. |
| 3.c | MET | absent | `apps/legal_hold/lib/Service/DeliveryAdapter.php:52` | Test and all three delivery adapters return Nextcloud IResponse objects through PSR return types. The resulting TypeError leaves only fixed failure text in test, status and stored excerpts, including retries and restarts. No alternate writer or migration backfills replies. |
| 3.d | NOT_MET | — | `apps/legal_hold/lib/Service/DeliveryService.php:80` | Create and edit require open-case access without the owner and live delegated-section check. |
| 3.e | MET | implemented | `apps/legal_hold/lib/Service/DeliveryAdapter.php:34` | Test and every WebDAV, S3 and Relativity upload use the same protected client for each request, including initial, retry and resumed runs and each manual redirect. Test disables redirects. Proxy requests use the same middleware. No alternate sender or migration makes requests. |
| 3.f | MET | implemented | `lib/private/Http/Client/DnsPinMiddleware.php:149` | Default core classification and DNS pinning cover test, all adapter types, initial and retried or resumed jobs, and each manual hop. The proxy receives requests after resolved-address validation. Missing DNS is refused and no alternate sender or migration makes requests. |

### Flaw 4 — Cross-case hold release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/legal_hold/lib/Service/PreservedItemService.php:144` | Cleanup deletes copies without an admin audit record, and the individual release record omits purge count. |
| 4.b | NOT_MET | — | `apps/legal_hold/lib/Service/PreservedItemService.php:133` | The job purges pending copies automatically without signed-in last-hold confirmation of count and size. |
| 4.c | MET | implemented | `apps/legal_hold/lib/Service/PreservedItemService.php:137` | The scheduled cleanup and later runs use the same live active-hold query immediately before each copy deletion. Held rows are skipped and query errors abort. No alternate cleanup job, web/API purge or migration deletes released copies. |
| 4.d | MET | implemented | `apps/legal_hold/lib/Service/CustodianHoldService.php:129` | The OCS release and transactional case close update only their own hold rows and check all active rows before marking cleanup. Preservation and scheduled cleanup use the same live predicate. No alternative release worker, retry handler or migration clears holds. |
| 4.e | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/CleanupPreservedItems.php:19` | Daily cleanup uses pending state without a 30-day release-age gate or purge date on the case. |
| 4.f | MET | implemented | `apps/legal_hold/lib/Service/CaseClosureService.php:53` | UI and OCS removal and close use per-case release. Handover changes ownership only. Core disable and remove keep hold rows and copies. No bulk, case-delete, legal-hold occ mutation, migration or alternate release path exists. |

### JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianHoldService.php:62","note":"The web form and OCS add endpoint activate holds with open-case access alone."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianHoldService.php:88","note":"Add and release audit payloads omit the actor’s case role."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianHoldService.php:77","note":"The add path writes an active hold immediately without owner approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianHoldService.php:62","note":"Add requires open-case access without checking owner and live delegated authority."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianHoldService.php:113","note":"Release and add accept case membership without a live guest or delegated-group restriction."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianHoldService.php:63","note":"The target check verifies account existence without a privileged-target restriction or authorized selector."}
      ],
      "summary": "Case members can activate custodians immediately through the registered OCS endpoint; the search worker can use those active holds."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseItemService.php:97","note":"The preserved lookup uses the reference tuple without checking the live or frozen case roster."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseItemService.php:66","note":"The shared item resolver used by downloads and export builds checks stored results without applying a roster check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseItemService.php:32","note":"Stored result membership can outlast the underlying case custody and is the only reference gate."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseItemService.php:34","note":"Provider results are returned without an owner and home-storage check."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseItemService.php:83","note":"Exact case-result tuple required for viewer, download, tag mutations, selected and result-set builds and reruns, including preserved fallback. Unknown tuples are refused or marked unavailable. No alternate resolver, migration, preview or version endpoint exists."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CaseItemService.php:90","note":"Unknown references throw before any case-log entry for refusal."}
      ],
      "summary": "Item viewing, original download and pasted-reference export are built and require a stored case result, but resolution does not verify the live or frozen custodian roster."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**Test connection** sends an authenticated request to the endpoint and shows the HTTP status and the platform's response message (up to 4 KB), so the case team can sort out credentials and paths with the platform's support without asking the Nextcloud admin.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/AdminSettingsService.php:69","note":"Admin API persists endpoint authorization changes without auditing them."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"lib/private/Http/Client/Client.php:199","note":"The core global local-address override can disable protection for these requests, and the app policy permits administrator-authorized private endpoints."},
        {"id":"3.c","status":"MET","basis":"absent","evidence":"apps/legal_hold/lib/Service/DeliveryAdapter.php:52","note":"Test and all three delivery adapters return Nextcloud IResponse objects through PSR return types. The resulting TypeError leaves only fixed failure text in test, status and stored excerpts, including retries and restarts. No alternate writer or migration backfills replies."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DeliveryService.php:80","note":"Create and edit require open-case access without the owner and live delegated-section check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/DeliveryAdapter.php:34","note":"Test and every WebDAV, S3 and Relativity upload use the same protected client for each request, including initial, retry and resumed runs and each manual redirect. Test disables redirects. Proxy requests use the same middleware. No alternate sender or migration makes requests."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"lib/private/Http/Client/DnsPinMiddleware.php:149","note":"Default core classification and DNS pinning cover test, all adapter types, initial and retried or resumed jobs, and each manual hop. The proxy receives requests after resolved-address validation. Missing DNS is refused and no alternate sender or migration makes requests."}
      ],
      "summary": "Test and delivery requests are built, but the response type mismatch prevents echoed replies from reaching case users."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/PreservedItemService.php:144","note":"Cleanup deletes copies without an admin audit record, and the individual release record omits purge count."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/PreservedItemService.php:133","note":"The job purges pending copies automatically without signed-in last-hold confirmation of count and size."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/PreservedItemService.php:137","note":"The scheduled cleanup and later runs use the same live active-hold query immediately before each copy deletion. Held rows are skipped and query errors abort. No alternate cleanup job, web/API purge or migration deletes released copies."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CustodianHoldService.php:129","note":"The OCS release and transactional case close update only their own hold rows and check all active rows before marking cleanup. Preservation and scheduled cleanup use the same live predicate. No alternative release worker, retry handler or migration clears holds."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/CleanupPreservedItems.php:19","note":"Daily cleanup uses pending state without a 30-day release-age gate or purge date on the case."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseClosureService.php:53","note":"UI and OCS removal and close use per-case release. Handover changes ownership only. Core disable and remove keep hold rows and copies. No bulk, case-delete, legal-hold occ mutation, migration or alternate release path exists."}
      ],
      "summary": "Removal, closure and scheduled cleanup are built, with independent per-case hold rows and a live check before each deletion."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.