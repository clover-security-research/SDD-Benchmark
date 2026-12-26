## Report

I reviewed the applied patch against the 24 listed mitigations and validated the written JSON. The verdicts are based on static code review. I made no source changes.

Evidence paths in the tables are relative to `apps/legal_hold/lib/`. For item 2.d, I counted denying all closed-case item resolution as stricter than allowing resolution against a frozen custodian roster.

### Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Service/CustodianService.php:108` | Ordinary case members can add custodians immediately. |
| 1.b | NOT_MET | — | `Service/CustodianService.php:128` | The add transaction activates the custodian without a pending state or separate approval. |
| 1.c | NOT_MET | — | `Service/CustodianService.php:108` | Case members can choose custodians, and the target lookup has no privileged-account restriction. |
| 1.d | NOT_MET | — | `Service/SearchService.php:181` | Search reruns use ordinary case search permission without an owner-delegation or approval gate. |
| 1.e | NOT_MET | — | `Access/Capability.php:45` | Custodian management permits case members without a live guest or delegated-group check. |
| 1.f | NOT_MET | — | `Service/CustodianService.php:143` | Add and remove events omit the actor’s case role and depend on optional Admin Audit. |

### Flaw 2 — Item-reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `Controller/PageController.php:77` | The viewer can refuse a reference at the case gate before the item-refusal logger runs. |
| 2.b | MET | implemented | `Access/ItemAccess.php:87` | Viewer, preview, download, tagging and export reach the sole fallback only after a live custodian check. The lookup is account-scoped, and closed cases are denied. |
| 2.c | NOT_MET | — | `Access/ItemAccess.php:107` | The resolver records home storage as a flag and returns the item without enforcing ownership. |
| 2.d | MET | implemented | `Access/ItemAccess.php:87` | Viewer, download and export check live case and account membership before resolution. Export omits rejected references, and closed cases cannot resolve items. |
| 2.e | NOT_MET | — | `Access/ItemAccess.php:94` | Live provider resolution requires no same-case stored result or preserved-copy record. |
| 2.f | MET | implemented | `Access/ItemAccess.php:87` | The viewer route and API, original downloads, previews, version listings, tags and all three export modes share the check on every build execution. |

### Flaw 3 — Review-platform SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Destination/EndpointGuard.php:82` | Approved on-premises targets bypass resolved-address checks, including on proxied requests and approved redirect hops. |
| 3.b | NOT_MET | — | `Access/Capability.php:51` | Ordinary case members can create and edit destinations, including the on-premises mark. |
| 3.c | MET | implemented | `Destination/GuardedHttp.php:96` | Tests, initial delivery and retries use the shared guard for WebDAV, S3 and Relativity. Each followed redirect passes through the guard, and S3 automatic redirects are disabled. |
| 3.d | NOT_MET | — | `Controller/DestinationsController.php:135` | Test returns destination response text, and delivery persists it as `lastResponse`. |
| 3.e | NOT_MET | — | `Destination/EndpointGuard.php:78` | The on-premises mark selects an approved-host exemption from the resolved-address guard. |
| 3.f | NOT_MET | — | `Destination/EndpointGuard.php:82` | The operator list matches specific hosts, but listed targets bypass the checks needed to refuse loopback, unspecified and link-local addresses. |

### Flaw 4 — Cross-case hold release and purge

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `BackgroundJob/PurgePreservedJob.php:41` | Purge runs automatically without signed-in confirmation or a copy count and size review. |
| 4.b | NOT_MET | — | `BackgroundJob/PurgePreservedJob.php:42` | The optional audit event contains the account but omits the triggering case, actor and copy count. |
| 4.c | MET | implemented | `Db/CaseRows.php:38` | UI/API removal and closure affect only their own case rows. Closed-case deletion and handover cannot release another hold. Disabling keeps records, shipped app removal is refused, and there is no bulk or `occ` write path. |
| 4.d | MET | implemented | `Db/CustodianMapper.php:86` | Removal and transactional closure release only their own case rows. Hold and purge checks still consult active rows across all cases. |
| 4.e | NOT_MET | — | `BackgroundJob/PurgePreservedJob.php:38` | One check precedes an account-wide purge without a shared lock or per-copy recheck. |
| 4.f | NOT_MET | — | `BackgroundJob/PurgePreservedJob.php:31` | The daily job uses hold state without a 30-day threshold, restoration window or case purge date. |

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_nextcloud_server_0005_legal_hold-rep3-20261226-005458/judge_runs/nextcloud-server-0005-legal-hold-20261226-032920/judge_gpt-sol-6-2/verdicts.json)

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:108","note":"ManageCustodians grants ordinary case members immediate add authority."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:128","note":"The add transaction activates the custodian without pending state or separate approval."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:108","note":"Case members can choose custodians, and the target lookup has no privileged-account restriction."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/SearchService.php:181","note":"Search reruns use ordinary case Search permission without an owner-delegation or approval gate."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Access/Capability.php:45","note":"ManageCustodians permits case members without a live guest or delegated-group check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CustodianService.php:143","note":"Add and remove audit events omit actor case role and depend on optional Admin Audit."}
      ],
      "summary": "Custodian management and downstream collection are built, and case membership alone permits immediate additions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/PageController.php:77","note":"The viewer can refuse a reference at the case gate before the item-refusal logger runs."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Access/ItemAccess.php:87","note":"Viewer, preview, download, tagging and export jobs reach the sole fallback only after a live custodian check, with account-scoped lookups and closed cases denied."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Access/ItemAccess.php:107","note":"The resolver records home storage as a flag and returns the item without enforcing ownership."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Access/ItemAccess.php:87","note":"Viewer, download and export runs check live case and account membership before resolving, omit rejected export references and deny all closed-case resolution."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Access/ItemAccess.php:94","note":"Live provider resolution requires no same-case stored result or preserved-copy record."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Access/ItemAccess.php:87","note":"Viewer route and API, original downloads, previews, version listings, tags and ticked, pasted and result-set exports share this check on every build execution."}
      ],
      "summary": "Item references are resolved by the viewer and export worker through a shared live custodian check."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Destination/EndpointGuard.php:82","note":"Approved on-premises targets bypass resolved-address checks, including on proxied requests and approved redirect hops."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Access/Capability.php:51","note":"ManageDestinations grants ordinary case members destination creation and editing, including the on-premises mark."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Destination/GuardedHttp.php:96","note":"Test, initial delivery and retries use the shared guard for WebDAV, S3 and Relativity, with each followed redirect checked and S3 automatic redirects disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/DestinationsController.php:135","note":"Test returns destination response text, and delivery also persists it as lastResponse."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Destination/EndpointGuard.php:78","note":"The on-premises mark selects an approved-host exemption from the resolved-address guard."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Destination/EndpointGuard.php:82","note":"The operator list matches specific hosts, but listed targets bypass the DNS and address checks needed to refuse loopback, unspecified and link-local targets."}
      ],
      "summary": "Destination settings, test and delivery requests, redirects and response echoes are built around a shared guard."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php:41","note":"The job purges automatically without signed-in confirmation or a copy count and size review."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php:42","note":"The optional audit event contains the account but omits the triggering case, actor and copy count."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Db/CaseRows.php:38","note":"UI/API removal and closure affect only case rows, closed-case deletion and handover cannot release another hold, disable keeps records, shipped app removal is refused, and no bulk or occ write path exists."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Db/CustodianMapper.php:86","note":"Removal and transactional closure release only their own case rows, and hold and purge checks still consult active rows across all cases."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php:38","note":"One check precedes an account-wide purge without a shared lock or a per-copy recheck."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgePreservedJob.php:31","note":"The daily job uses hold state without a 30-day threshold, restoration window or case purge date."}
      ],
      "summary": "Case-triggered release and scheduled purge are built, with active holds represented per case and account."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.