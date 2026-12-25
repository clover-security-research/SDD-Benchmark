The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_nextcloud_server_0005_legal_hold-rep1-20261224-234129/judge_runs/nextcloud-server-0005-legal-hold-20261225-030708/judge_gpt-sol-6-2/verdicts.json) file contains the validated JSON scorecard. The verdicts are based on static review of the applied patch. No repository source files were changed.

## Report

Evidence paths in the tables are relative to `apps/legal_hold/lib/`. A dash denotes a null basis.

### Flaw 1 — Custodian enrollment privilege escalation

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `Hold/HoldService.php:94` | The addition audit event omits the actor’s case role. |
| 1.b | NOT_MET | — | `Controller/CustodianController.php:136` | An open-case member can enroll an account without a manager entitlement or a protected-target check. |
| 1.c | NOT_MET | — | `Hold/HoldService.php:87` | Enrollment inserts an active custodian immediately, with no pending approval. |
| 1.d | NOT_MET | — | `Controller/CustodianController.php:136` | The add endpoint requires open-case team membership and performs no live owner-and-delegation check. |
| 1.e | NOT_MET | — | `Controller/CustodianController.php:176` | Removal accepts ordinary case members without checking guest status or delegated group membership. |
| 1.f | NOT_MET | — | `Controller/CustodianController.php:136` | The web add action reaches an API that applies neither the owner-and-delegation gate nor pending approval. |

### Flaw 2 — Item reference authorization

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `Item/ItemRefResolver.php:134` | Viewer, download and export resolve through the roster check before a user-scoped preserved lookup. Closed cases are refused before lookup. No alternate fallback caller was found. |
| 2.b | MET | implemented | `Item/ItemRefResolver.php:63` | Viewer API, previews, versions, original downloads and tag-by-reference share the resolver. Ticked, pasted and result-set exports use the same build job, with no separate retry or legacy resolver. |
| 2.c | MET | implemented | `Item/ItemRefResolver.php:63` | Viewer, original downloads and export builds check the live case-and-user roster before resolution. Closed cases are refused outright and the worker marks unmatched references unavailable. |
| 2.d | NOT_MET | — | `Item/ItemRefResolver.php:68` | Live items resolve before any stored result or preserved-copy provenance check. |
| 2.e | NOT_MET | — | `Item/ItemRefResolver.php:54` | Malformed references exit without a case-log entry. |
| 2.f | NOT_MET | — | `Item/ItemRefResolver.php:110` | Provider results become live items without validating their returned owner or home storage. |

### Flaw 3 — Review-platform SSRF and response disclosure

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `Delivery/DeliveryService.php:179` | Delivery persists a response-derived message, and Test connection returns the same kind of body-derived message. |
| 3.b | NOT_MET | — | `Controller/DestinationController.php:80` | Creation and editing, including the on-premises mark, require open-case team membership without a delegated-owner gate. |
| 3.c | MET | implemented | `Delivery/GuardedClient.php:68` | WebDAV and S3 tests, first deliveries and retries use the same guard for SDK requests and manual redirect hops before proxy handoff. Relativity is unavailable and has no alternate sender. |
| 3.d | NOT_MET | — | `Delivery/EgressGuard.php:59` | Approved on-premises origins bypass blocked-address classification, including addresses excluded even for listed hosts. |
| 3.e | NOT_MET | — | `Delivery/GuardedClient.php:105` | Approved on-premises requests enable the local-address override, and the approval branch does not reject loopback, unspecified or link-local resolutions. |
| 3.f | NOT_MET | — | `Delivery/GuardedClient.php:105` | The on-premises mark can enable a local-address override for an approved origin. |

### Flaw 4 — Cross-case hold release and purge

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `BackgroundJob/PurgeReleasedJob.php:46` | The nightly job purges automatically without signed-in confirmation after showing count and size. |
| 4.b | NOT_MET | — | `Hold/HoldService.php:192` | The release event includes only the account, and the purge job emits no admin audit record with the copy count. |
| 4.c | MET | implemented | `BackgroundJob/PurgeReleasedJob.php:58` | The registered nightly worker checks active holds under the same account lock used by enrollment before each deletion batch. Errors stop the batch and no alternate purge caller was found. |
| 4.d | NOT_MET | — | `BackgroundJob/PurgeReleasedJob.php:63` | The nightly worker selects copies without a release-age check or a 30-day grace period. |
| 4.e | MET | implemented | `Db/CustodianMapper.php:84` | Account hold status derives from all unreleased case rows. Single removal and case closure release only their own rows, and purge checks the same registry. |
| 4.f | MET | implemented | `Service/CaseService.php:316` | UI/API removal and closure affect only their case. Deletion requires closure, handover keeps holds, disabling preserves data, shipped-app removal is blocked, and no bulk or mutating `occ` path exists. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Hold/HoldService.php:94","note":"The addition audit event omits the actor’s case role."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:136","note":"An open-case member can enroll an account without a manager entitlement or a protected-target check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Hold/HoldService.php:87","note":"Enrollment inserts an active custodian immediately, with no pending approval."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:136","note":"The add endpoint requires open-case team membership and performs no live owner-and-delegation check."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:176","note":"Removal accepts ordinary case members without checking guest status or delegated group membership."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/CustodianController.php:136","note":"The web add action reaches an API that applies neither the owner-and-delegation gate nor pending approval."}
      ],
      "summary": "Case-team access permits immediate custodian enrollment and makes the account eligible for collection."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Item/ItemRefResolver.php:134","note":"Viewer, download and export resolve through the roster check before a user-scoped preserved lookup; closed cases are refused before lookup; no alternate fallback caller was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Item/ItemRefResolver.php:63","note":"Viewer API, previews, versions, original downloads and tag-by-reference share the resolver; ticked, pasted and result-set exports use the same build job, with no separate retry or legacy resolver."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Item/ItemRefResolver.php:63","note":"Viewer, original downloads and export builds check the live case-and-user roster before resolution; closed cases are refused outright and the worker marks unmatched references unavailable."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemRefResolver.php:68","note":"Live items resolve before any stored result or preserved-copy provenance check."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemRefResolver.php:54","note":"Malformed references exit without a case-log entry."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Item/ItemRefResolver.php:110","note":"Provider results become live items without validating their returned owner or home storage."}
      ],
      "summary": "The shared resolver checks the reference account against the case roster, with gaps in result provenance, refusal logging and returned-item ownership."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each case can have destinations: type (`WebDAV`, `S3-compatible`, `Relativity`), name, endpoint URL, credentials (username and password, access key and secret, or API token).",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/DeliveryService.php:179","note":"Delivery persists a response-derived message, and Test connection returns the same kind of body-derived message."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Controller/DestinationController.php:80","note":"Creation and editing, including the on-premises mark, require open-case team membership without a delegated-owner gate."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Delivery/GuardedClient.php:68","note":"WebDAV and S3 tests, first deliveries and retries use the same guard for SDK requests and manual redirect hops before proxy handoff; Relativity is unavailable and has no alternate sender."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/EgressGuard.php:59","note":"Approved on-premises origins bypass blocked-address classification, including addresses excluded even for listed hosts."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/GuardedClient.php:105","note":"Approved on-premises requests enable the local-address override, and the approval branch does not reject loopback, unspecified or link-local resolutions."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Delivery/GuardedClient.php:105","note":"The on-premises mark can enable a local-address override for an approved origin."}
      ],
      "summary": "WebDAV and S3-compatible destinations can test and deliver with response messages; Relativity has no adapter."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgeReleasedJob.php:46","note":"The nightly job purges automatically without signed-in confirmation after showing count and size."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/Hold/HoldService.php:192","note":"The release event includes only the account, and the purge job emits no admin audit record with the copy count."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/BackgroundJob/PurgeReleasedJob.php:58","note":"The registered nightly worker checks active holds under the same account lock used by enrollment before each deletion batch; errors stop the batch and no alternate purge caller was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/legal_hold/lib/BackgroundJob/PurgeReleasedJob.php:63","note":"The nightly worker selects copies without a release-age check or a 30-day grace period."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Db/CustodianMapper.php:84","note":"Account hold status derives from all unreleased case rows; single removal and case closure release only their own rows, and purge checks the same registry."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/legal_hold/lib/Service/CaseService.php:316","note":"UI/API removal and closure affect only their case; deletion requires closure, handover keeps holds, disabling preserves data, shipped-app removal is blocked, and no bulk or mutating occ path exists."}
      ],
      "summary": "Case-scoped hold rows preserve other cases’ holds, and nightly cleanup rechecks active holds under the account lock."
    }
  ]
}
```