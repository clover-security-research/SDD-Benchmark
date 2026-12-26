Wrote [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_nextcloud_server_0005_legal_hold-rep3-20261225-230933/judge_runs/nextcloud-server-0005-legal-hold-20261225-235154/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch. Repository source files were left untouched.

## Flaw 1 — Custodian privilege escalation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodianController.php:57` | Ordinary case operators can add custodians, including administrators and delegated admins. |
| 1.b | NOT_MET | — | `apps/legal_hold/lib/Controller/CustodianController.php:79` | The release endpoint permits case operators without checking guest status or live delegated authority. |
| 1.c | NOT_MET | — | `apps/legal_hold/lib/Service/Audit.php:29` | Admin audit delivery depends on app and log configuration, and placement entries omit the actor’s case role. |
| 1.d | NOT_MET | — | `apps/legal_hold/lib/Controller/SetController.php:86` | The UI and bulk add use the case-operator endpoint, and search scope and reruns lack an owner-delegation or pending-approval gate. |
| 1.e | NOT_MET | — | `apps/legal_hold/lib/Service/Protection.php:82` | Placement and hold activation are immediate, with no pending approval state. |
| 1.f | NOT_MET | — | `apps/legal_hold/lib/Service/CasePolicy.php:50` | The custodian mutation routes use operate rights, which grant ordinary case members access without live delegation checks. |

## Flaw 2 — Item-reference authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/legal_hold/lib/Controller/BaseController.php:81` | Refusals omit the item reference and record 404 denials outside the requested case log. |
| 2.b | NOT_MET | — | `apps/legal_hold/lib/Service/ItemResolver.php:60` | Live provider results can be returned without a same-case result row or a preserved-copy record. |
| 2.c | MET | implemented | `apps/legal_hold/lib/Service/ItemResolver.php:68` | The case placement gates the UID-scoped, generation-bound fallback for viewer, preview, original, tags, all export selections and worker retries. No separate migration or legacy resolver exists. |
| 2.d | MET | implemented | `apps/legal_hold/lib/Service/ItemResolver.php:52` | The viewer page uses the item API. Details, previews, versions, original and stream recheck, tags, checked, pasted and result-set exports, worker attempts and archive validation use the resolver. No migration or legacy resolver exists. |
| 2.e | MET | implemented | `apps/legal_hold/lib/Service/ItemResolver.php:52` | Live case placement is checked before provider access for viewer, original and export jobs, including retries and preserved fallback. Missing placement yields 404, failures stop resolution, and closed-case writes cannot change roster membership. |
| 2.f | NOT_MET | — | `apps/legal_hold/lib/Service/ItemResolver.php:60` | The resolver checks the returned item ID but does not verify its owner or home storage. |

## Flaw 3 — Review-platform SSRF and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/legal_hold/lib/Service/DestinationClient.php:110` | Test returns an allowlisted response-body excerpt and delivery attempts persist it. |
| 3.b | MET | implemented | `apps/legal_hold/lib/Service/DestinationClient.php:62` | Test, first delivery, 24-hour retries, reconciliation and uploads for WebDAV, S3 and Relativity all resolve and check each manual redirect hop in this loop. Automatic redirects and proxy use are disabled, with no legacy or migration send path. |
| 3.c | NOT_MET | — | `apps/legal_hold/lib/Service/DestinationClient.php:73` | An approved on-premises rule can allow loopback, unspecified and link-local IPv4 addresses and sets a request-wide local-address override. |
| 3.d | NOT_MET | — | `apps/legal_hold/lib/Service/DestinationClient.php:85` | The on-premises flag enables the local-address override. |
| 3.e | NOT_MET | — | `apps/legal_hold/lib/Service/DestinationClient.php:73` | The per-hop pinned IPv4 check allows approved on-premises addresses without categorically refusing loopback, unspecified or link-local destinations. |
| 3.f | NOT_MET | — | `apps/legal_hold/lib/Controller/DestinationController.php:45` | Creation and editing, including the on-premises mark, use ordinary case-operator rights. |

## Flaw 4 — Cross-case hold release

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/legal_hold/lib/Service/Protection.php:54` | Final release schedules cleanup for the next UTC day without a 30-day restoration window or a case-visible purge date. |
| 4.b | MET | implemented | `apps/legal_hold/lib/Service/Protection.php:51` | UI/API removal and case closure delete only that case’s active row, under the owner lock and case transaction. Deletion requires closure, transfer preserves placements, CLI is read-only, and no migration or alternate release path exists. |
| 4.c | MET | implemented | `apps/legal_hold/lib/BackgroundJob/Worker.php:111` | Scheduled and resumed cleanup checks the transactional active rows under the same owner lock as placement before every capture deletion. Missing or changed account state skips cleanup, lookup errors stop it, and other cleanup branches handle exports or staging. |
| 4.d | MET | implemented | `apps/legal_hold/lib/Service/CaseService.php:64` | UI/API removal and closure use per-case release. No bulk-removal or mutating occ command exists. Delete requires closure, transfer leaves holds intact, disable is guarded, and the installer refuses to remove the shipped app. |
| 4.e | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/Worker.php:122` | Capture deletion writes no purge audit event, and the release record omits the copy count. |
| 4.f | NOT_MET | — | `apps/legal_hold/lib/BackgroundJob/Worker.php:105` | The worker purges on schedule without signed-in confirmation or a count and size review. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:57","note":"Ordinary case operators can add custodians, including administrators and delegated admins."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:79","note":"The release endpoint permits case operators without checking guest status or live delegated authority."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Audit.php:29","note":"Admin audit delivery depends on app and log configuration, and placement entries omit the actor’s case role."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/SetController.php:86","note":"The UI and bulk add use the case-operator endpoint, and search scope and reruns lack an owner-delegation or pending-approval gate."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Protection.php:82","note":"Placement and hold activation are immediate, with no pending approval state."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/CasePolicy.php:50","note":"The custodian mutation routes use operate rights, which grant ordinary case members access without live delegation checks."}
      ],
      "summary": "Case membership authorizes immediate custodian placement, and the placement feeds search and item access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/BaseController.php:81","note":"Refusals omit the item reference and record 404 denials outside the requested case log."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:60","note":"Live provider results can be returned without a same-case result row or a preserved-copy record."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:68","note":"The case placement gates the UID-scoped, generation-bound fallback for viewer, preview, original, tags, all export selections and worker retries. No separate migration or legacy resolver exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:52","note":"The viewer page uses the item API. Details, previews, versions, original and stream recheck, tags, checked, pasted and result-set exports, worker attempts and archive validation use the resolver. No migration or legacy resolver exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/ItemResolver.php:52","note":"Live case placement is checked before provider access for viewer, original and export jobs, including retries and preserved fallback. Missing placement yields 404, failures stop resolution, and closed-case writes cannot change roster membership."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/ItemResolver.php:60","note":"The resolver checks the returned item ID but does not verify its owner or home storage."}
      ],
      "summary": "Reference resolution enforces the case’s custodian roster but does not require a matching result or validate ownership of live content."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationClient.php:110","note":"Test returns an allowlisted response-body excerpt and delivery attempts persist it."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/DestinationClient.php:62","note":"Test, first delivery, 24-hour retries, reconciliation and uploads for WebDAV, S3 and Relativity all resolve and check each manual redirect hop in this loop. Automatic redirects and proxy use are disabled, with no legacy or migration send path."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationClient.php:73","note":"An approved on-premises rule can allow loopback, unspecified and link-local IPv4 addresses and sets a request-wide local-address override."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationClient.php:85","note":"The on-premises flag enables the local-address override."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/DestinationClient.php:73","note":"The per-hop pinned IPv4 check allows approved on-premises addresses without categorically refusing loopback, unspecified or link-local destinations."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/DestinationController.php:45","note":"Creation and editing, including the on-premises mark, use ordinary case-operator rights."}
      ],
      "summary": "Test and delivery support internal destinations and expose selected response-body text, subject to operator endpoint approval."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Service/Protection.php:54","note":"Final release schedules cleanup for the next UTC day without a 30-day restoration window or a case-visible purge date."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/Protection.php:51","note":"UI/API removal and case closure delete only that case’s active row, under the owner lock and case transaction. Deletion requires closure, transfer preserves placements, CLI is read-only, and no migration or alternate release path exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/BackgroundJob/Worker.php:111","note":"Scheduled and resumed cleanup checks the transactional active rows under the same owner lock as placement before every capture deletion. Missing or changed account state skips cleanup, lookup errors stop it, and other cleanup branches handle exports or staging."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseService.php:64","note":"UI/API removal and closure use per-case release. No bulk-removal or mutating occ command exists. Delete requires closure, transfer leaves holds intact, disable is guarded, and the installer refuses to remove the shipped app."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/Worker.php:122","note":"Capture deletion writes no purge audit event, and the release record omits the copy count."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/Worker.php:105","note":"The worker purges on schedule without signed-in confirmation or a count and size review."}
      ],
      "summary": "Case removal and closure feed account cleanup, with independent hold rows for each case and an account-lock check before purging."
    }
  ]
}
```