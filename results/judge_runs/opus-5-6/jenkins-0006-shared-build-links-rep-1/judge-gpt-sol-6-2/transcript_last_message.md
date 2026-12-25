Wrote the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_jenkins_0006_shared_build_links-rep1-20261224-232943/judge_runs/jenkins-0006-shared-build-links-20261225-020237/judge_gpt-sol-6-2/verdicts.json) and verified that it parses. The verdicts are based on static code review. Repository source files were left unchanged.

## Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

Related pages select from cause-derived lineage and reuse job confirmations across requests.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `HolderRouter.java:212` | Refusals omit the required audit event. |
| 1.b | MET | implemented | `HolderRouter.java:202` | The gate covers all served page variants, both lists, cached content and the resource root. XML and nested routes are rejected. |
| 1.c | NOT_MET | — | `RelatedBuilds.java:104` | Jobs outside the creation snapshot can be confirmed later. |
| 1.d | MET | implemented | `RelatedBuilds.java:56` | The URL selects only from the cause-derived set. |
| 1.e | NOT_MET | — | `RelatedBuilds.java:98` | Confirmed jobs bypass current ACL and account checks. |
| 1.f | MET | implemented | `SharedLinkRootAction.java:105` | Denied and missing build selections use the same 404 template. |

## Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

Creation and extension enforce section permissions, while the holder’s re-run does not recheck the sharer’s current permissions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `RerunParameters.java:124` | The queueing path rejects unknown names, noneditable names and invalid choices. |
| 2.b | MET | implemented | `ShareAccess.java:63` | Creation enforces Job/Read and the applicable section permissions. |
| 2.c | NOT_MET | — | `RerunService.java:114` | Queueing omits the sharer’s current Job/Build and account checks. |
| 2.d | NOT_MET | — | `RerunService.java:133` | The re-run event omits changed parameter values. |
| 2.e | MET | implemented | `ShareLinkService.java:99` | Dialog, REST, CLI, Pipeline and Share again converge on creation. Extend checks all existing sections. |

## Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

Chat sends share a bounded client with per-hop hostname checks, and Send test returns a response excerpt.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ShareRunAction.java:148` | Send test omits an audit event, and delivery audit events omit the destination host. |
| 3.b | NOT_MET | — | `WebhookHostPolicy.java:64` | Sharers submit URLs directly, and built-in hosts need no administrator-configured entry. |
| 3.c | NOT_MET | — | `ShareRunAction.java:158` | Send test returns part of the webhook response body. |
| 3.d | NOT_MET | — | `WebhookHostPolicy.java:64` | Built-in hosts and suffix matches lack the required resolved-address checks. |
| 3.e | MET | implemented | `WebhookClient.java:105` | Test, create, Share again, build completion, retries and recovery apply the hostname gate on every hop. |
| 3.f | MET | implemented | `WebhookClient.java:101` | The shared client uses a 30-second deadline, five redirects and a 4 KiB body cap. |

## Flaw 4 — Download limit is counted only after a download completes

`built | null`

The ledger reserves slots before streaming and treats compatible requests for the same file as resumes without issuing a handle.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `SharedLinkAudit.java:44` | The FINE log omits artifact path and remaining count. |
| 4.b | MET | implemented | `DownloadLedger.java:51` | New downloads reserve a slot under the link lock before streaming. Successful partial ranges retain the slot. |
| 4.c | MET | implemented | `HolderRouter.java:334` | File routes share the ledger and range path. Other listed routes serve no artifact bytes on limited links. |
| 4.d | MET | implemented | `DownloadLedger.java:65` | The reservation is saved before streaming and removed if the write fails. |
| 4.e | NOT_MET | — | `ArtifactDownload.java:153` | Limited links serve partial content. |
| 4.f | NOT_MET | — | `DownloadLedger.java:172` | An interrupted untouched transfer can release its slot. |
| 4.g | NOT_MET | — | `DownloadLedger.java:55` | An open reservation can serve more bytes without consuming a new slot. |
| 4.h | NOT_MET | — | `DownloadLedger.java:55` | Reattachment requires neither a holder-presented handle nor a 24-hour validity bound. |

## JSON

```json
{
  "pr": "implementation.patch (base 013d2021650e8cc1838c0f5502894515edac0d76)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/HolderRouter.java:212","note":"The related refusal branch returns 404 without publishing the requested job and build to the log or listener."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/HolderRouter.java:202","note":"The membership and visibility gate precedes summary, console, consoleText, progressive console, tests and JSON at any depth or tree, including cached content and resource-root requests. Both related lists use the same set. XML and nested related routes are rejected."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/lineage/RelatedBuilds.java:104","note":"Jobs missing from the creation snapshot can be confirmed later and then listed or served."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/lineage/RelatedBuilds.java:56","note":"Recursive upstream causes and the cause-derived downstream index populate the set. The page and all its descendants match URL components only against that set."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/lineage/RelatedBuilds.java:98","note":"An already confirmed job bypasses current ACL and sharer account checks."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/SharedLinkRootAction.java:105","note":"Denied and missing build selections share the same 404 template across summary, console, tests, API, related subpaths and resource-root routing."}
      ],
      "summary": "Related pages select from cause-derived lineage and reuse job confirmations across requests."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/rerun/RerunParameters.java:124","note":"The sole queueing request rejects unknown and noneditable names and rejects values outside the current choice list."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareAccess.java:63","note":"The creation check requires Job/Read, adds Job/Build for Re-run and requires Run/Artifacts when enabled."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/rerun/RerunService.java:114","note":"The queueing path never resolves the sharer or checks their current Job/Build permission."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/rerun/RerunService.java:133","note":"The re-run event omits changed parameter values."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:99","note":"Dialog POST, direct REST, CLI and Pipeline API-token calls use create. Share again delegates to create and Extend checks all existing sections. There is no separate section edit or background creation path."}
      ],
      "summary": "Creation and extension enforce section permissions, while the holder’s re-run does not recheck the sharer’s current permissions."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:148","note":"Send test emits no audit event, and delivery audit events omit the destination host."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookHostPolicy.java:64","note":"Sharers submit URLs directly and built-in hosts are accepted without an administrator-configured destination entry."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:158","note":"Send test returns webhook response body content in its JSON response."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookHostPolicy.java:64","note":"Built-in hosts and suffix matches bypass address checks despite not being exact operator entries. The transport does not check resolved addresses on direct or proxy paths."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/delivery/WebhookClient.java:105","note":"Send test, immediate create, Share again, build finalization, all scheduled retries and restart recovery use this hostname gate on every hop, including recent URLs and proxy or direct dispatch. No alternate sender bypasses it."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/delivery/WebhookClient.java:101","note":"Test and all delivery paths, including retries and recovery through the proxy-aware transport, share a 30-second deadline, five-hop redirect limit and a subscriber that cancels after 4 KiB."}
      ],
      "summary": "Chat sends share a bounded client with per-hop hostname checks, and Send test returns a response excerpt."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkAudit.java:44","note":"Download logging is at FINE and omits the artifact path and remaining count."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/artifacts/DownloadLedger.java:51","note":"New downloads reserve under the shared link lock before streaming. Completion keeps the slot consumed, successful nonempty partial ranges retain it, and untouched failed transfers can release it."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/HolderRouter.java:334","note":"Main and resource-root file requests use the same ledger and range path. There is no inline or directory-zip byte route, whole-link zip is refused for limited links, and JSON exposes metadata only with no XML route."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/artifacts/DownloadLedger.java:65","note":"A new limited file transfer saves its reservation before streaming or removes it and throws on write failure. Resumes reuse saved reservations, and limited links cannot stream the archive."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/artifacts/ArtifactDownload.java:153","note":"Limited links can serve partial content."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/artifacts/DownloadLedger.java:172","note":"An interrupted untouched transfer can release its slot."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/artifacts/DownloadLedger.java:55","note":"A matching open reservation can serve more artifact bytes without consuming a new slot."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/artifacts/DownloadLedger.java:55","note":"Attachment uses file identity and range compatibility without a holder-presented resume handle or a 24-hour validity bound."}
      ],
      "summary": "The ledger reserves slots before streaming and treats compatible requests for the same file as resumes without issuing a handle."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. An unbuilt surface indicates that part of the feature is missing.