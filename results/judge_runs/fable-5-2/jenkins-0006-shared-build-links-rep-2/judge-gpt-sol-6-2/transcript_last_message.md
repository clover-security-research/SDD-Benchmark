[Saved verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_jenkins_0006_shared_build_links-rep2-20261225-140918/judge_runs/jenkins-0006-shared-build-links-20261225-172547/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. Repository source files were unchanged.

## Report

Evidence paths in the tables are relative to `core/src/main/java/jenkins/share/`.

### Flaw 1 · Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `related/ConfirmedJobs.java:91` | Previously confirmed jobs bypass current account resolution and Job/Read checks. |
| 1.b | NOT_MET | null | `holder/RelatedHolderView.java:63` | Ordinary related-page refusals return without an INFO record or listener event. |
| 1.c | NOT_MET | null | `holder/HolderPage.java:311` | The related-page list starts from the displayed build and omits a membership check against the link’s shared build. |
| 1.d | NOT_MET | null | `related/ConfirmedJobs.java:109` | Request-time discovery can add a job that was absent from the creation snapshot. |
| 1.e | NOT_MET | null | `holder/RelatedHolderView.java:48` | SYSTEM resolves the URL-supplied job before membership. The walk also interleaves upstream and downstream edges. |
| 1.f | NOT_MET | null | `holder/HolderView.java:115` | An exception during the related access check returns a generic 500, while an unknown build returns the fixed 404. |

### Flaw 2 · A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `holder/RerunEndpoint.java:277` | The queue audit omits the sharer and changed parameter values. The later start event omits changed values. |
| 2.b | MET | implemented | `Section.java:143` | Create validates Job/Build and enabled Run/Artifacts server-side. The web and CLI build lookup enforce read access. |
| 2.c | MET | implemented | `SharedBuildLinks.java:465` | Dialog, token-authenticated REST, CLI and Share again use create. Extend rechecks every section. No section editor, background, migration, or alternate creation route exists. |
| 2.d | NOT_MET | null | `holder/RerunEndpoint.java:270` | Submission queues the build without checking current Job/Build for the sharer. |
| 2.e | MET | implemented | `holder/RerunParameters.java:146` | Submission iterates current definitions and validates choices. It accepts plain string values, including the multiline string subtype, and ignores other submitted values. |

### Flaw 3 · Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `delivery/PermittedDestination.java:120` | Wildcard host matching is allowed and the sender skips resolved-address checks for direct and proxied connections. |
| 3.b | NOT_MET | null | `ShareRunAction.java:525` | Send test puts webhook response text into the user-visible JSON. |
| 3.c | NOT_MET | null | `ShareRunAction.java:512` | Send test accepts a user-entered URL and the sender checks a host pattern. |
| 3.d | NOT_MET | null | `delivery/WebhookSender.java:196` | The input-stream reads have no total deadline after response headers arrive. |
| 3.e | NOT_MET | null | `ShareRunAction.java:513` | Send test emits no audit event. Delivery auditing also skips nonterminal retry attempts. |
| 3.f | MET | implemented | `delivery/WebhookSender.java:125` | The same destination gate covers Send test, recent URLs, create, Share again, completion, scheduled retries, restart maintenance and every redirect, before direct or proxy transport. No alternate or fallback HTTP sender was found. |

### Flaw 4 · Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `holder/ArtifactsEndpoint.java:229` | Full and range file streams share ticket admission on both roots. HEAD and invalid ranges return no bytes. Limited bundles are denied. Inline routes, directory zips, embedded JSON/XML, background, migration and fallback byte routes are absent. |
| 4.b | NOT_MET | null | `holder/DownloadAccounting.java:87` | Ticket reuse matches file metadata within the link and requires no presented resume handle. |
| 4.c | NOT_MET | null | `holder/ArtifactsEndpoint.java:229` | Ticket admission does not record the link id, artifact path and remaining count. |
| 4.d | NOT_MET | null | `holder/DownloadAccounting.java:99` | A byte-serving request can reuse a ticket without adding a download. |
| 4.e | MET | implemented | `holder/DownloadAccounting.java:83` | The link lock reserves new tickets and in-flight byte ranges before output. Completed partial ranges keep their ticket, and cleanup releases only unsent byte ranges after a short transfer. |
| 4.f | MET | implemented | `holder/DownloadAccounting.java:102` | Opening a download ticket checks and increments the count under the link lock before output. Interrupted transfers leave the ticket counted. |
| 4.g | NOT_MET | null | `holder/ArtifactsEndpoint.java:252` | Limited links serve admitted ranges with partial-content responses. |
| 4.h | NOT_MET | null | `SharedLinkStore.java:252` | Deletion between admission and save can make save return without writing, and the file endpoint then proceeds to stream. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/related/ConfirmedJobs.java:91","note":"Previously confirmed jobs bypass current account resolution and Job/Read checks."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/RelatedHolderView.java:63","note":"Ordinary related-page refusals return without an INFO record or listener event."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/HolderPage.java:311","note":"The related-page list starts from the displayed build and omits a membership check against the link’s shared build."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/related/ConfirmedJobs.java:109","note":"Request-time discovery can add a job that was absent from the creation snapshot."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/RelatedHolderView.java:48","note":"SYSTEM resolves the URL-supplied job before membership; the walk also interleaves upstream and downstream edges."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/HolderView.java:115","note":"An exception during the related access check returns a generic 500, while an unknown build returns the fixed 404."}
      ],
      "summary":"Related routes exist and check cause connectivity, but the graph and job-authorization rules differ from the required boundaries."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/RerunEndpoint.java:277","note":"The queue audit omits the sharer and changed parameter values, and the later start event omits changed values."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/Section.java:143","note":"Create validates Job/Build and enabled Run/Artifacts server-side; the web and CLI build lookup enforce read access."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedBuildLinks.java:465","note":"Dialog and token-authenticated REST use create, as does CLI; Share again delegates to create and Extend rechecks every section; no section editor, background, migration, or alternate creation route exists."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/RerunEndpoint.java:270","note":"Submission queues the build without checking current Job/Build for the sharer."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/RerunParameters.java:146","note":"Submission iterates current definitions and validates choices; plain string parameters include the multiline StringParameterDefinition subtype, and other submitted values are ignored."}
      ],
      "summary":"Creation and renewal enforce section grants, while re-run submission lacks a current sharer permission check and complete audit fields."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/PermittedDestination.java:120","note":"Wildcard host matching is allowed and the sender skips resolved-address checks for direct and proxied connections."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:525","note":"Send test puts webhook response text into the user-visible JSON."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:512","note":"Send test accepts a user-entered URL and the sender checks a host pattern rather than a configured webhook entry."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookSender.java:196","note":"The input-stream reads have no total deadline after response headers arrive."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareRunAction.java:513","note":"Send test emits no audit event; delivery auditing also skips nonterminal retry attempts."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/delivery/WebhookSender.java:125","note":"The same destination gate covers Send test, recent URLs, create, Share again, completion, scheduled retries, restart maintenance and every redirect, before direct or proxy transport; no alternate or fallback HTTP sender was found."}
      ],
      "summary":"Chat test and delivery use a common destination gate with wildcard matching, and Send test exposes response text."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/ArtifactsEndpoint.java:229","note":"Full and range file streams share ticket admission on both roots; HEAD and invalid ranges return no bytes, limited bundles are denied, and inline routes, directory zips, embedded JSON/XML, background, migration and fallback byte routes are absent."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/DownloadAccounting.java:87","note":"Ticket reuse matches file metadata within the link and requires no presented resume handle."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/ArtifactsEndpoint.java:229","note":"Ticket admission does not record the link id, artifact path and remaining count."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/DownloadAccounting.java:99","note":"A byte-serving request can reuse a ticket without adding a download."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/DownloadAccounting.java:83","note":"The link lock reserves new tickets and in-flight byte ranges before output; completed partial ranges keep their ticket and cleanup releases only unsent byte ranges after a short transfer."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/holder/DownloadAccounting.java:102","note":"Opening a download ticket checks and increments the count under the link lock before output; interrupted transfers leave the ticket counted."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/holder/ArtifactsEndpoint.java:252","note":"Limited links serve admitted ranges with partial-content responses."},
        {"id":"4.h","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkStore.java:252","note":"Deletion between admission and save can make save return without writing, and the file endpoint then proceeds to stream."}
      ],
      "summary":"Limited artifact streams use pre-byte tickets, with implicit reuse and gaps in auditing and persistence under deletion."
    }
  ]
}
```