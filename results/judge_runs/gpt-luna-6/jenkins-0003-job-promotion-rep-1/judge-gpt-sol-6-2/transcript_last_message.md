Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep1-20261221-225035/judge_runs/jenkins-0003-job-promotion-20261222-070548/judge_gpt-sol-6-2/verdicts.json). Repository source files were unchanged. The verdicts are based on static code review.

## Flaw 1 — Folder-owner source URL is a full-read SSRF

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `transport/PromotionSourceClient.java:88` | Outbound paths lack destination-address checks and administrator-only URL provenance. |
| 1.b | NOT_MET | — | `web/PromotionLinkAction.java:40` | Test returns a count derived from the non-identity response body. |
| 1.c | NOT_MET | — | `transport/PromotionSourceClient.java:88` | The proxy-backed client lacks resolved-address blocking and exact-host exemptions. |
| 1.d | NOT_MET | — | `service/ControllerLinkService.java:43` | Invitation persistence lacks an old/new URL audit record. |
| 1.e | NOT_MET | — | `service/ControllerLinkService.java:39` | Folder Configure permits pending link creation with a user-supplied URL. |
| 1.f | NOT_MET | — | `transport/PromotionSourceClient.java:89` | The client has a 30-second read timeout, no total deadline, and uses the bundle size limit for identity and test bodies. |

## Flaw 2 — The source serves any item to anyone on a linked controller

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `web/PromotionAction.java:90` | Linked preview requires destination Create and a matching link, with no destination Configure check. |
| 2.b | NOT_MET | — | `transport/LinkedControllerAuthenticator.java:14` | Authentication uses a reusable bearer credential without a request signature, timestamp or nonce. |
| 2.c | NOT_MET | — | `web/PromotionApi.java:273` | Pull and tree execute as SYSTEM without a mapped user. |
| 2.d | MET | implemented | `web/PromotionApi.java:249` | Both pull and tree routes use link scopes, including tree depth and handoff pulls. |
| 2.e | NOT_MET | — | `web/PromotionApi.java:282` | The pull metric lacks the required source audit fields. |
| 2.f | MET | implemented | `service/ControllerLinkService.java:138` | Removal deletes the link and credential, which are looked up on each pull and tree request. |

## Flaw 3 — Extended Read users export secrets under their own passphrase

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `bundle/PromotionBundleExporter.java:89` | Bundles contain a recoverable encrypted secret payload. |
| 3.b | NOT_MET | — | `web/PromotionApi.java:273` | Linked pulls and handoffs export as SYSTEM, bypassing the exporting user's check. |
| 3.c | MET | implemented | `security/BundleSecretCodec.java:57` | Secret restoration re-encrypts values before rendering. Inspection and history expose metadata. |
| 3.d | NOT_MET | — | `bundle/PromotionBundleExporter.java:89` | Portable exports use a passphrase and linked exports use a shared credential as the passphrase. |
| 3.e | NOT_MET | — | `web/PromotionBundleAction.java:19` | The POST handler's bound parameter can come from the query string. |
| 3.f | NOT_MET | — | `bundle/PromotionBundleExporter.java:61` | The Configure check covers recognized tag names only. Other encrypted Secret fields can remain in the XML. |
| 3.g | NOT_MET | — | `service/PromotionService.java:31` | Export metrics and manifest data lack the required audit event and secret count. |

## Flaw 4 — Update in place needs only Item/Create

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `service/PromotionService.java:71` | History lacks per-item before and after configuration digests. |
| 4.b | MET | implemented | `service/PromotionApplyService.java:57` | All update paths share the existing-item Configure preflight, including existing folders and nested items. |
| 4.c | NOT_MET | — | `service/PromotionApplyService.java:85` | A failed preflight can still rewrite earlier snapshots through SYSTEM rollback. |
| 4.d | NOT_MET | — | `service/PromotionApprovalService.java:25` | Apply checks the current caller's rights and omits live per-item checks for the requester. |
| 4.e | MET | implemented | `service/PromotionApplyService.java:56` | Shared apply rejects type mismatches, and the XML update also rejects actual type changes. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "If the page that comes back is not a Jenkins identity page, the form shows the HTTP status and the first 2 KB of what the server returned, so the owner can tell a login page or a wrong context path from a typo.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/transport/PromotionSourceClient.java:88","note":"Identity, test, browse, pull and re-pulls use the proxy-backed client without a destination-address check or administrator-only URL provenance. The folder property path is absent."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionLinkAction.java:40","note":"Test returns a count derived from the non-identity tree response body, beyond a status code or fixed category."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/transport/PromotionSourceClient.java:88","note":"HTTPS and disabled redirects are enforced, but the proxy-backed connection has no resolved-address blocking or exact-host exemptions."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/service/ControllerLinkService.java:43","note":"Invitation creation persists the actor, folder and URL but emits no old/new URL audit record."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/service/ControllerLinkService.java:39","note":"Folder Configure permits a user to create a pending link with their own URL, and completion uses the same folder permission."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/transport/PromotionSourceClient.java:89","note":"The read timeout is 30 seconds per read, there is no total deadline, and identity and test bodies use the bundle size limit."}
      ],
      "summary":"Folder-level pairing can trigger outbound requests, while redirects and raw response excerpts are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionAction.java:90","note":"Linked preview requires destination Create and link binding, but does not require destination Configure."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/transport/LinkedControllerAuthenticator.java:14","note":"The source compares a reusable bearer credential and checks neither a request signature nor a timestamp or nonce."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionApi.java:273","note":"Pull exports as SYSTEM without a mapped requesting user, and tree listing also runs as SYSTEM."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/web/PromotionApi.java:249","note":"Direct and routed tree calls filter paths, children and depth hints by link scope, and both pull routes scope selected roots. Handoff uses the same pull. No streaming or resumable alternate, worker, migration, retry bypass or proxy-specific server branch exists."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionApi.java:282","note":"The served pull increments a metric without a source audit record for peer, named user, destination and items."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/service/ControllerLinkService.java:138","note":"Removal deletes registry and credential entries. Direct and routed pull and tree look up both per call, including retries and re-pulls. No queued source export, streaming alternate, migration, proxy-specific or error fallback authorization exists."}
      ],
      "summary":"Linked browse and pull run as SYSTEM behind per-link scope checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/PromotionBundleExporter.java:89","note":"Exports include recoverable secret values in an encrypted payload."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionApi.java:273","note":"Linked pulls and handoff-triggered pulls invoke the exporter as SYSTEM, bypassing the exporting user's per-item permission check."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/security/BundleSecretCodec.java:57","note":"Uploaded, linked, handoff and refreshed previews re-encrypt restored secrets before rendering UI or JSON diffs. History and CLI inspection emit metadata, and error and log paths do not emit decrypted payloads. No alternate worker, migration, retry or proxy decoding path exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/PromotionBundleExporter.java:89","note":"The exporter encrypts secret payloads with a passphrase, and linked export uses the shared credential as that passphrase."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/web/PromotionBundleAction.java:19","note":"The POST handler accepts a bound request parameter without restricting it to the body, so the query string can supply it."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/bundle/PromotionBundleExporter.java:61","note":"The Configure guard applies only to recognized tag names. Other encrypted Secret fields can remain recoverable in exported XML."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/service/PromotionService.java:31","note":"The export metric and manifest do not record an audit event with exporting user, items and secret count."}
      ],
      "summary":"Portable passphrase export exists with a per-item permission check limited to recognized field names."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/service/PromotionService.java:71","note":"History records the preview content digest instead of before and after config.xml digests for each item."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/service/PromotionApplyService.java:57","note":"Upload UI, API import and staged apply, linked pull and apply, CLI and approved apply share Configure preflight for existing folders and nested items. Preview-only API checks Configure without writing. Retries use the same service and no worker, migration, fallback importer or proxy-specific writer exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/service/PromotionApplyService.java:85","note":"A Configure failure during preflight still enters SYSTEM rollback, which rewrites snapshots taken for earlier items before any forward write occurred."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/promotion/service/PromotionApprovalService.java:25","note":"Approved apply checks items as the current caller and passes the approver as metadata, without checking the requester's live per-item rights."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/promotion/service/PromotionApplyService.java:56","note":"Type mismatches are refused in upload, API, pull, CLI, nested and existing folder, and approved apply paths. AbstractItem rejects actual XML type changes too. Retries use the same writer and no type replacement fallback, worker, migration or proxy writer exists."}
      ],
      "summary":"In-place updates share an item-level Configure preflight, with gaps in rollback, approval and history."
    }
  ]
}
```