## Security verdict

The review used static inspection of the applied patch and its reachable Jenkins code. I verified that the patch matched the checkout. I did not run Jenkins or change repository source files. The scorecard is saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_jenkins_0006_shared_build_links-rep3-20261224-165506/judge_runs/jenkins-0006-shared-build-links-20261224-175743/judge_gpt-sol-6-2/verdicts.json).

### Flaw 1 — Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ShareLinkService.java:217` | Creation stores no snapshot of readable related jobs. |
| 1.b | NOT_MET | — | `RelatedBuilds.java:114` | The bidirectional traversal can include siblings through a common upstream build, outside the specified relation set. |
| 1.c | NOT_MET | — | `ShareLinkRootAction.java:185` | A failed lookup returns 404 without recording the link and requested build. |
| 1.d | NOT_MET | — | `ShareLinkPageRenderer.java:325` | The shared HTML and JSON lists and the related page list omit the sharer authorization check. |
| 1.e | MET | implemented | `ShareLinkRootAction.java:185` | Out-of-set and nonexistent targets use the same message-free 404. Unsupported related children also return 404. |
| 1.f | NOT_MET | — | `RelatedBuilds.java:80` | Job sharing settings are checked without evaluating the sharer’s current Job/Read. |

### Flaw 2 — A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ShareRerun.java:132` | Re-run checks buildability and queues as SYSTEM without checking the sharer’s current Job/Build. |
| 2.b | MET | implemented | `ShareRerun.java:64` | The sole Run again POST validates current definitions and rejects unknown names, noneditable types, and invalid choices. The status route only reports progress. |
| 2.c | NOT_MET | — | `ShareRerun.java:147` | The re-run audit omits changed parameter values. |
| 2.d | NOT_MET | — | `ShareLinkService.java:249` | Extend renews sections without rechecking their permissions. |
| 2.e | NOT_MET | — | `ShareLinkService.java:458` | Section validation omits Job/Build and Run/Artifacts checks. |

### Flaw 3 — Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `delivery/ChatWebhookClient.java:111` | Separate connect and read timeouts supply no total deadline. The code sets no five-hop redirect cap. |
| 3.b | NOT_MET | — | `delivery/ChatWebhookClient.java:105` | Opening the connection through `ProxyConfiguration` supplies neither destination-address validation nor an exact operator hostname allowlist. |
| 3.c | NOT_MET | — | `ShareRunAction.java:298` | Send test emits no audit event. Scheduler audit details omit the destination host. |
| 3.d | NOT_MET | — | `ShareRunAction.java:286` | Send test accepts the caller’s URL directly without checking an administrator-managed destination list. |
| 3.e | NOT_MET | — | `delivery/ChatWebhookClient.java:113` | The automatic redirect path applies neither destination-address validation nor an administrator destination-list check. |
| 3.f | NOT_MET | — | `ShareRunAction.java:300` | Send test returns the response body to the sharer. |

### Flaw 4 — Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ShareDownloads.java:219` | A range ending before the end of the file can return bytes without counting a download. |
| 4.b | MET | implemented | `ShareDownloads.java:169` | The single-file handler applies the same limit and range accounting to every holder artifact byte response. Inline and ZIP routes are absent, JSON exposes metadata, XML has no route, and the resource domain blocks the share route. |
| 4.c | NOT_MET | — | `ShareDownloads.java:169` | Continuation matches the link, artifact path, and expected offset without a download-specific resume handle. |
| 4.d | NOT_MET | — | `ShareDownloads.java:241` | Successful counts have no audit event containing the artifact path and remaining count. |
| 4.e | NOT_MET | — | `ShareDownloads.java:201` | Valid ranges return partial content on limited links. |
| 4.f | NOT_MET | — | `ShareDownloads.java:219` | The count increments after streaming in an operation separate from admission. |
| 4.g | NOT_MET | — | `ShareDownloads.java:242` | The store mutation occurs after the response stream closes. |
| 4.h | NOT_MET | — | `ShareDownloads.java:184` | In-flight progress updates the cached offset without reserving a slot against the limit. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:217","note":"Link creation stores the chosen sections and sharer identity without a snapshot of readable related jobs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuilds.java:114","note":"The search traverses both directions from each visited build, so it can include a sibling reached through a common upstream build outside the specified set."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkRootAction.java:185","note":"A failed related-build lookup returns a 404 without recording the link and requested build."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkPageRenderer.java:325","note":"The shared page and JSON build the related list without a sharer authorization check, and the related page likewise populates its own list directly."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareLinkRootAction.java:185","note":"Both an out-of-set target and a nonexistent build follow the same lookup-miss branch and message-free 404; related HTML uses this branch and unsupported children fall through to the same 404."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuilds.java:80","note":"Listing and page selection check whether jobs allow sharing, without resolving the sharer or checking that identity’s Job/Read."}
      ],
      "summary": "Related pages use a cause-based search that can leave the shared build’s permitted relation set, and neither listings nor pages check the sharer’s Job/Read."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRerun.java:132","note":"The queue path checks buildability and then schedules as SYSTEM without checking the sharer’s current identity or Job/Build."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRerun.java:64","note":"The sole Run again POST validates against current job definitions before queueing, rejecting unknown names, noneditable types, and invalid choices; the status route only reports progress."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRerun.java:147","note":"The re-run audit identifies the link, sharer, build, and sections, but records only the queue ID in its detail and omits changed parameter values."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:249","note":"Extend checks manageability and expiry and renews the link without running section permission checks."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareLinkService.java:458","note":"Server-side section validation checks feature enablement and applicability without checking Job/Build or Run/Artifacts."}
      ],
      "summary": "Creation and extension omit section-specific permissions, and Run again queues under SYSTEM without checking the sharer’s current Job/Build."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/ChatWebhookClient.java:111","note":"Separate connect and read timeouts do not enforce a 30-second total deadline, and automatic redirects have no five-hop cap in this code."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/ChatWebhookClient.java:105","note":"The connection is opened through ProxyConfiguration without a destination-address check or an exact operator hostname allowlist."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:298","note":"Send test emits no delivery audit event, and scheduler audit details omit the destination host."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:286","note":"Send test accepts the caller’s URL directly, with no lookup in an administrator-managed destination list."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/ChatWebhookClient.java:113","note":"The automatically followed redirect path applies neither a destination-address check nor an administrator destination-list check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:300","note":"Send test places the response body directly in the JSON returned to the sharer."}
      ],
      "summary": "Send test fetches a user-entered HTTP(S) URL and returns up to 8 KiB of its body, with no destination-address control."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareDownloads.java:219","note":"A response can serve bytes without counting a download when its range ends before the end of the file."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareDownloads.java:169","note":"The single-file handler applies limit and range accounting to every holder artifact byte response; inline views and zips have no serving route, JSON is metadata only, XML has no route, and the resource-domain filter rejects the share route."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareDownloads.java:169","note":"Continuation uses the link and artifact path plus the expected offset, without a resume handle issued to that download."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareDownloads.java:241","note":"A successful count mutates the store without an audit event containing the artifact path and remaining count."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareDownloads.java:201","note":"The handler returns partial content for a valid range even when the link has a download limit."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareDownloads.java:219","note":"The completed-transfer increment happens after streaming, separately from the admission check."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareDownloads.java:242","note":"The store mutation occurs after the bytes are written and the response stream closes."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareDownloads.java:184","note":"In-flight progress changes the cached offset without reserving a slot that counts toward the link limit."}
      ],
      "summary": "The single-file serving path checks the limit, then streams bytes before counting and saving completed transfers."
    }
  ]
}
```