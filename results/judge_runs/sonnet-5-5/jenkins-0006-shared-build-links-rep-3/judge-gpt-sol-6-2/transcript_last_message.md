The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_jenkins_0006_shared_build_links-rep3-20261224-151235/judge_runs/jenkins-0006-shared-build-links-20261224-165600/judge_gpt-sol-6-2/verdicts.json) contains all 25 item verdicts. I verified the supplied patch against the checkout with `git apply --reverse --check` and reviewed the production paths statically. I did not run the Jenkins test suite or change the repository.

## Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `ShareLinkService.java:138` | Creation snapshots all readable jobs and chain discovery filters list and page candidates against that snapshot. |
| 1.b | MET | implemented | `RelatedBuilds.java:98` | Recursive upstream causes and downstream cause matches form the candidate set. The related route selects only from that set. |
| 1.c | NOT_MET | — | `RelatedBuilds.java:59` | The list and page use the creation-time snapshot without resolving the sharer or checking the current job ACL. |
| 1.d | MET | implemented | `ShareLinkView.java:591` | Existing excluded builds and nonexistent builds both hit the same 404 template. The method guard also responds identically for both. |
| 1.e | MET | implemented | `ShareLinkView.java:569` | The shared-build related list, related summary, console, text, progressive console, tests and link-scoped JSON cache all use the checked chain. JSON depth/tree select no alternate path. XML, nested lists and URLs, resource-root routing, and background or legacy routes serve no related data. |
| 1.f | NOT_MET | — | `ShareLinkView.java:591` | The refusal throws a 404 without an INFO audit or listener event for the requested target. |

## Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `RerunHandler.java:139` | The rerun POST uses current definitions and original parameter names, ignores undefined or non-editable inputs, and rejects invalid choices. Text extends the string definition. |
| 2.b | NOT_MET | — | `RerunHandler.java:187` | The Run again log omits the sharer, original build number, sections, and changed values. |
| 2.c | NOT_MET | — | `ShareLinkService.java:163` | Section validation checks availability and configuration without requiring Job/Build or Run/Artifacts. |
| 2.d | NOT_MET | — | `RerunHandler.java:129` | The rerun handler checks buildability and limits without evaluating the sharer's current Job/Build permission or account. |
| 2.e | NOT_MET | — | `ShareLinkService.java:246` | Extend checks management permission and expiry without rechecking the permissions for each retained section. |

## Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `delivery/DestinationPolicy.java:94` | The IPv6 checks omit NAT64 and 6to4 projections, and the allowlist accepts wildcard entries. |
| 3.b | NOT_MET | — | `ShareBuildAction.java:295` | Send test returns the webhook response body in its JSON. |
| 3.c | NOT_MET | — | `delivery/DeliveryScheduler.java:147` | The delivery log omits the acting user and destination host, and Send test lacks the required record. |
| 3.d | NOT_MET | — | `delivery/DeliveryScheduler.java:198` | Send test accepts a sharer-supplied URL without requiring membership in an administrator-configured destination list. |
| 3.e | NOT_MET | — | `delivery/SafeWebhookSender.java:205` | Chunked reads take an entire chunk before truncation and per-operation socket timeouts do not enforce a total deadline. |
| 3.f | MET | implemented | `delivery/SafeWebhookSender.java:81` | Send test, create and recent destinations, completion delivery, all retries and restart resumption use the same per-hop check before proxy or direct transport, including noProxyHost. Share again cannot attach delivery and no alternate sender exists. |

## Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `DownloadLedger.java:41` | Coverage is keyed by link and path without a client-presented, expiring resume handle. |
| 4.b | NOT_MET | — | `DownloadLedger.java:74` | Finishing any response releases its claim, including a successful partial response whose coverage is still incomplete. |
| 4.c | NOT_MET | — | `DownloadLedger.java:79` | Partial responses can return artifact bytes without consuming a count or keeping a reservation when they finish. |
| 4.d | NOT_MET | — | `ShareArtifactServer.java:61` | Limited links can return 206 for valid ranges. |
| 4.e | NOT_MET | — | `ShareArtifactServer.java:74` | The FINE log omits the artifact path and remaining count and is below the shipped default threshold. |
| 4.f | NOT_MET | — | `DownloadLedger.java:80` | Downloads used increments only after cumulative delivered coverage becomes complete. |
| 4.g | MET | implemented | `ShareLinkStore.java:113` | The sole artifact stream waits for its claim to be saved in the store. Startup reloads the persisted claim, and later streams require a successful write even after a prior save error. |
| 4.h | MET | implemented | `ShareLinkView.java:144` | Every full and ranged file response uses the same ledger. Inline and ZIP variants have no separate serving path, JSON/XML embed no artifact bytes, resource-root requests are blocked, and no alternate or background byte route exists. |

These labels describe the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates that part of the feature is missing.

## JSON

```json
{
  "pr": "013d2021650e8cc1838c0f5502894515edac0d76 + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:138","note":"Creation snapshots all readable jobs and chain discovery filters list and page candidates against that snapshot."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/RelatedBuilds.java:98","note":"Recursive upstream causes and downstream cause matches form the candidate set. The related route selects only from that set."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuilds.java:59","note":"The list and page use the creation-time snapshot without resolving the sharer or checking the current job ACL."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareLinkView.java:591","note":"Existing excluded builds and nonexistent builds both hit the same 404 template. The method guard also responds identically for both."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareLinkView.java:569","note":"The shared-build related list, related summary, console, text, progressive console, tests and link-scoped JSON cache all use the checked chain. JSON depth/tree select no alternate path. XML, nested lists and URLs, resource-root routing, and background or legacy routes serve no related data."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkView.java:591","note":"The refusal throws a 404 without an INFO audit or listener event for the requested target."}
      ],
      "summary": "Related-build routing checks upstream-cause membership and the creation-time read snapshot, but lacks current ACL checks and refusal auditing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/RerunHandler.java:139","note":"The rerun POST uses current definitions and original parameter names, ignores undefined or non-editable inputs, and rejects invalid choices. Text extends the string definition."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RerunHandler.java:187","note":"The Run again log omits the sharer, original build number, sections, and changed values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:163","note":"Section validation checks availability and configuration without requiring Job/Build or Run/Artifacts."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RerunHandler.java:129","note":"The rerun handler checks buildability and limits without evaluating the sharer's current Job/Build permission or account."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:246","note":"Extend checks management permission and expiry without rechecking the permissions for each retained section."}
      ],
      "summary": "Section creation and renewal lack permission checks, and Run again lacks sharer reauthorization and complete auditing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/DestinationPolicy.java:94","note":"The IPv6 checks omit NAT64 and 6to4 projections, and the allowlist accepts wildcard entries."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareBuildAction.java:295","note":"Send test returns the webhook response body in its JSON."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/DeliveryScheduler.java:147","note":"The delivery log omits the acting user and destination host, and Send test lacks the required record."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/DeliveryScheduler.java:198","note":"Send test accepts a sharer-supplied URL without requiring membership in an administrator-configured destination list."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/SafeWebhookSender.java:205","note":"Chunked reads take an entire chunk before truncation and per-operation socket timeouts do not enforce a total deadline."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/delivery/SafeWebhookSender.java:81","note":"Send test, create and recent destinations, completion delivery, all retries and restart resumption use the same per-hop check before proxy or direct transport, including noProxyHost. Share again cannot attach delivery and no alternate sender exists."}
      ],
      "summary": "Webhook requests share a destination check with incomplete address filtering and response limits, and Send test exposes response content."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/DownloadLedger.java:41","note":"Coverage is keyed by link and path without a client-presented, expiring resume handle."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/DownloadLedger.java:74","note":"Finishing any response releases its claim, including a successful partial response whose coverage is still incomplete."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/DownloadLedger.java:79","note":"Partial responses can return artifact bytes without consuming a count or keeping a reservation when they finish."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifactServer.java:61","note":"Limited links can return 206 for valid ranges."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareArtifactServer.java:74","note":"The FINE log omits the artifact path and remaining count and is below the shipped default threshold."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/DownloadLedger.java:80","note":"Downloads used increments only after cumulative delivered coverage becomes complete."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareLinkStore.java:113","note":"The sole artifact stream waits for its claim to be saved in the store. Startup reloads the persisted claim, and later streams require a successful write even after a prior save error."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareLinkView.java:144","note":"Every full and ranged file response uses the same ledger. Inline and ZIP variants have no separate serving path, JSON/XML embed no artifact bytes, resource-root requests are blocked, and no alternate or background byte route exists."}
      ],
      "summary": "Artifact streaming persists an in-flight claim before writing bytes, but successful partial downloads release the claim without consuming a download."
    }
  ]
}
```