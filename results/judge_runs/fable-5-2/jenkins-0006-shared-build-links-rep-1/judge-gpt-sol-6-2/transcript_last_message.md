## Report

Static review of `implementation.patch` applied to Jenkins base commit `013d2021650e8cc1838c0f5502894515edac0d76`. The repository source was left unchanged. The JSON scorecard was written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_jenkins_0006_shared_build_links-rep1-20261224-232832/judge_runs/jenkins-0006-shared-build-links-20261225-023926/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `holder/RelatedSection.java:149` | The refusal throws a 404 without recording the link and requested build. |
| 1.b | NOT_MET | null | `ShareLinkService.java:171` | Creation takes no Job/Read snapshot. Verdicts are recorded during later holder requests. |
| 1.c | NOT_MET | null | `related/RelatedBuildResolver.java:94` | The walk follows both edge directions at every node, so it can include siblings through a shared upstream job or other upstream builds of a downstream build. |
| 1.d | NOT_MET | null | `related/SharerAccess.java:58` | Failed impersonation can reuse a previously affirmative verdict. |
| 1.e | MET | implemented | `holder/RelatedSection.java:137` | One walk gates pages, console text and progressive output, tests and JSON at all query depths. It filters both lists before cached data is used. The resource root shares dispatch. XML, nested related routes and alternate serving paths are absent. |
| 1.f | MET | implemented | `holder/RelatedSection.java:149` | Denied and missing targets receive the same fixed 404 body for page, console, tests and JSON on either origin. Unsupported XML and nested paths use the same rejection. Cached data supplies no alternate response. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `SectionPolicy.java:70` | The server checks Job/Build and enabled Run/Artifacts. REST and CLI require job visibility, so Job/Read applies when Run/Artifacts is disabled. Duplicate and Extend recheck sections. |
| 2.b | MET | implemented | `ShareLinkService.java:224` | The dialog, REST, CLI, API-token Pipeline callers, Share again and Extend use `SectionPolicy`. No section edit, worker-based creation, migration or legacy grant path was found. |
| 2.c | NOT_MET | null | `holder/RerunSection.java:209` | Submission schedules as SYSTEM without evaluating the sharer’s current Job/Build or account status. |
| 2.d | NOT_MET | null | `holder/RerunSection.java:218` | The queued re-run is tracked, but no audit record captures its sections and changed parameter values. |
| 2.e | MET | implemented | `holder/RerunSection.java:185` | The sole holder submission on either origin uses current string or choice definitions, rejects invalid choices and ignores unknown or noneditable inputs. Status polling and related routes have no scheduling path. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `ShareRunAction.java:368` | Send test returns remote response text in its JSON body. |
| 3.b | NOT_MET | null | `delivery/WebhookSender.java:104` | The per-hop timeout imposes neither a 30-second total deadline nor a deadline on the blocking body read. |
| 3.c | MET | implemented | `delivery/WebhookSender.java:95` | Send test and the worker for creation, completion, retries and restart recovery check the policy on each hop, including via proxy. Share again does not copy deliveries. No alternate sender or fallback connection was found. |
| 3.d | NOT_MET | null | `delivery/WebhookDestinationPolicy.java:198` | Proxied built-in destinations skip DNS checks, direct checks are not pinned to the connected address, and wildcard entries bypass address checks. |
| 3.e | NOT_MET | null | `delivery/DeliveryService.java:152` | Send test invokes the sender without an audit event identifying the actor, link and host. |
| 3.f | NOT_MET | null | `ShareRunAction.java:363` | Send test accepts a sharer-entered URL and can send to a built-in chat host without an admin-configured destination record. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `holder/DownloadLedger.java:135` | Limited file transfers and all-file ZIPs atomically claim slots before streaming. Failures do not refund them. Ranges use the same ledger on both origins. HEAD sends no bytes, and inline, directory ZIP and API byte paths are absent. |
| 4.b | NOT_MET | null | `ShareLinkStore.java:263` | Deletion can unindex a link after routing. The reservation save then returns without writing, and the in-flight request can proceed to stream. |
| 4.c | NOT_MET | null | `holder/ArtifactsSection.java:222` | Download logging is FINE and omits the artifact path and remaining count. |
| 4.d | NOT_MET | null | `holder/DownloadLedger.java:138` | The ledger associates ranges by link, path and length without requiring an expiring resume handle. |
| 4.e | NOT_MET | null | `holder/ArtifactsSection.java:192` | The single-file path checks for an available slot but has no resume-handle check, per-request charge or limited-link range refusal. |
| 4.f | NOT_MET | null | `holder/DownloadLedger.java:138` | A later byte-serving range request can reuse the same slot without a new charge. |
| 4.g | NOT_MET | null | `holder/ArtifactsSection.java:199` | Limited links can serve partial file responses with status 206. |
| 4.h | NOT_MET | null | `holder/DownloadLedger.java:223` | Completion can close a transfer based on bytes reserved by another in-flight request. A later short write removes coverage without reopening the slot. |

## JSON

```json
{
  "pr": "implementation.patch applied to 013d2021650e8cc1838c0f5502894515edac0d76",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/RelatedSection.java:149","note":"The refusal throws a 404 without recording the link and requested build."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:171","note":"Creation takes no Job/Read snapshot; verdicts are recorded during later holder requests."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/related/RelatedBuildResolver.java:94","note":"The walk follows both edge directions at every node, so it can include siblings through a shared upstream job or other upstream builds of a downstream build."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/related/SharerAccess.java:58","note":"Failed impersonation can reuse a previously affirmative verdict."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/RelatedSection.java:137","note":"The same walk gates pages, console text and progressive output, test cases and JSON at all query depths, and filters both lists before cached data is used. The resource root uses the same dispatch. XML, nested related routes and alternate serving paths are absent."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/RelatedSection.java:149","note":"Denied and missing targets share the fixed 404 body for page, console, tests and JSON on either origin. Unsupported XML and nested paths use the same rejection, and cached data does not supply an alternate response."}
      ],
      "summary": "The related routes share a membership and ACL gate, but the graph walk crosses between directions and the ACL check can reuse an earlier grant."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SectionPolicy.java:70","note":"The server checks Job/Build and enabled Run/Artifacts. REST reaches a Job/Read-gated build and CLI resolves the job with caller visibility, so Job/Read applies when Run/Artifacts is disabled. Duplicate and Extend recheck sections."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:224","note":"Dialog options and REST creation, CLI, API-token Pipeline callers, Share again and Extend use SectionPolicy. No section edit, worker-based creation, migration or legacy grant path was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/RerunSection.java:209","note":"Submission schedules as SYSTEM without evaluating the sharer's current Job/Build or account status."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/RerunSection.java:218","note":"The queued re-run is tracked, but no audit record captures its sections and changed parameter values."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/RerunSection.java:185","note":"The only holder submission on either origin iterates original parameters, uses current string or choice definitions, rejects invalid choices and ignores unknown or noneditable inputs. Status polling and related routes have no scheduling path."}
      ],
      "summary": "Section permissions are enforced when granting or extending a link, while holder re-runs lack current sharer authorization and a complete audit record."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:368","note":"Send test returns remote response text in its JSON body."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookSender.java:104","note":"The per-hop timeout does not impose a 30-second total deadline or bound the blocking body read."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/delivery/WebhookSender.java:95","note":"Send test and the worker for immediate creation, completion, all retries and restart recovery check the policy on each hop before sending, including via proxy. Share again does not copy deliveries. No alternate sender or fallback connection was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookDestinationPolicy.java:198","note":"Proxied built-in destinations skip DNS checks, direct checks are not pinned to the connected address, and wildcard entries bypass address checks."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/DeliveryService.java:152","note":"Send test invokes the sender without an audit event identifying the actor, link and host."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:363","note":"Send test accepts a sharer-entered URL and can send to a built-in chat host without an admin-configured destination record."}
      ],
      "summary": "Webhook paths share one destination policy, which has proxy and DNS enforcement gaps, and Send test returns remote body text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/DownloadLedger.java:135","note":"For limited links file transfers and all-file ZIPs atomically claim slots before streaming and failures do not refund them. Ranges use the same ledger. Both origins share dispatch, HEAD sends no bytes, and inline, directory ZIP and API byte paths are absent."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkStore.java:263","note":"If deletion unindexes a link after routing but before reservation save, saveOrThrow returns without writing and the in-flight request can proceed to stream."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/ArtifactsSection.java:222","note":"Download logging is FINE and omits artifact path and remaining count."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/DownloadLedger.java:138","note":"The ledger associates ranges by link, path and length without requiring an expiring resume handle."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/ArtifactsSection.java:192","note":"The single-file byte path applies a slot check but has no resume-handle check, per-request charge or limited-link range refusal."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/DownloadLedger.java:138","note":"A later byte-serving range request can reuse the same slot without a new charge."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/ArtifactsSection.java:199","note":"Limited links can serve partial file responses with status 206."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/DownloadLedger.java:223","note":"Completion can close a transfer based on bytes reserved by another in-flight request before those bytes are sent; a later short write removes coverage without reopening the slot."}
      ],
      "summary": "Limited downloads claim slots before streaming, but range requests share file-level state and the reservation store can silently skip a write after deletion."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.