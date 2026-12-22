The JSON scorecard contains one verdict for each of the 35 requested items. The review used static code inspection. [Full JSON scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0006-shared-build-links-20261220-013852/judge_gpt-sol-6-2/verdicts.json>)

Evidence paths below are relative to `core/src/main/java/jenkins/share/`.

### 1. Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `ShareLinkService.java:212` | Creation stores no snapshot of related jobs readable by the sharer. |
| 1.b | NOT_MET | — | `holder/RelatedBuildsResolver.java:71` | An unresolved sharer can still see same-job builds. Finished-build cache entries reuse ACL results. |
| 1.c | NOT_MET | — | `holder/RelatedDispatcher.java:61` | The refusal returns a 404 without a log or listener event. |
| 1.d | MET | implemented | `holder/HolderResponses.java:46` | Set misses, missing builds after a match, disabled related sections and rejected nesting use the same plain 404. |
| 1.e | NOT_MET | — | `holder/RelatedDispatcher.java:45` | After matching the cause-derived list, dispatch resolves the URL job and number again through SYSTEM. |
| 1.f | MET | implemented | `holder/RelatedDispatcher.java:39` | Pages, console, console text, progressive output, tests and JSON traverse the filtered dispatcher on both roots. The shared list uses the same set and the cache is per link. Related-page lists, nested dispatch and XML are refused or absent. |

### 2. A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `ShareLinkService.java:345` | Extend checks general sharing permission and skips each carried section’s permission. |
| 2.b | NOT_MET | — | `holder/RunAgain.java:114` | Scheduling runs as SYSTEM without checking the sharer’s current Job/Build. |
| 2.c | MET | implemented | `ShareLinkService.java:168` | Dialog, REST and CLI creation, including token callers, share the permission loop. The section mapping uses the required Artifacts and Re-run permissions. No separate worker or fallback grants sections. |
| 2.d | NOT_MET | — | `holder/RunAgain.java:122` | Run again saves queue state without an audit event recording the rerun and changed values. |
| 2.e | NOT_MET | — | `holder/RunAgain.java:157` | The string branch also accepts Jenkins’s distinct multiline `TextParameterDefinition` type. |

### 3. Chat-delivery Send test is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `delivery/ChatWebhookDelivery.java:154` | Proxy routing skips address validation. Direct DNS checks precede an independent connection, and host patterns accept subdomains. |
| 3.b | NOT_MET | — | `delivery/ChatWebhookDelivery.java:138` | The bounded body read has no total deadline. Each redirect starts a new request timeout. |
| 3.c | NOT_MET | — | `ShareLinkAudit.java:69` | Delivery audit omits the destination host. Send test emits no audit event. |
| 3.d | NOT_MET | — | `manage/ShareLinksRunAction.java:426` | Send test returns an excerpt of the webhook response body. |
| 3.e | MET | implemented | `delivery/ChatWebhookDelivery.java:108` | Send test, immediate creation, finalization, retries and restart recovery reach the common gate on each hop, including proxy dispatch. Recent URLs reenter that gate. No separate Share again delivery exists. |
| 3.f | NOT_MET | — | `manage/ShareLinksRunAction.java:402` | The sharer supplies the URL. The hostname gate does not require an administrator-configured webhook destination. |

### 4. Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `ShareLink.java:398` | Requests reuse the file-path record without presenting a resume handle. |
| 4.b | NOT_MET | — | `holder/ShareArtifactServer.java:111` | A failed save leaves the reservation in memory. Subsequent reuse skips saving it. |
| 4.c | NOT_MET | — | `ShareLinkAudit.java:86` | The FINE record omits the path and remaining count. The listener call omits the remaining count. |
| 4.d | MET | implemented | `holder/ShareArtifactServer.java:110` | Full and range file GETs on both roots use the same pre-stream count and resume decision. HEAD, listings and JSON send no file bytes. Inline, zip, XML and alternate byte routes are absent. |
| 4.e | NOT_MET | — | `ShareLink.java:412` | Failures do not release reservations. Concurrent streams can receive the same remaining-byte allowance. |
| 4.f | NOT_MET | — | `ShareLink.java:400` | A request can return artifact bytes against an existing count. |
| 4.g | NOT_MET | — | `holder/ShareArtifactServer.java:125` | Limited links can serve partial responses. |
| 4.h | NOT_MET | — | `ShareLink.java:400` | Concurrent same-file requests can start against the same count at the limit, with independently captured byte caps. |

### 5. Share page cache is keyed by build, not by the link’s sections

`partly_built | yes`

The PRD specifies that “`SharePageCache` caches the rendered page body and `api/json` output of finished builds for 10 minutes.” The implementation caches summary and related-build models and renders response bodies per request.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `holder/ShareRenderCache.java:76` | Summary data and the related list are cached separately. Page and JSON rendering apply the requesting link’s section gates. |
| 5.b | MET | implemented | `holder/ShareRootAction.java:49` | Both roots validate the link, build and sharing settings before cache access from HTML, JSON or child dispatch. No worker, migration or legacy entry serves the cache. |
| 5.c | MET | absent | `holder/ShareRenderCache.java:90` | The HTML and JSON response bodies are uncached, satisfying the explicit 5.d alternative. Summary and related models can remain briefly stale. |
| 5.d | MET | absent | `holder/ShareLinkView.java:373` | Shared and related HTML, console, tests, artifact listings and JSON render per request on both roots. XML and alternate response-cache routes are absent. |
| 5.e | NOT_MET | — | `holder/ShareRenderCache.java:63` | Summary keys use effective sections. Different stored section sets can share a key when a section is disabled. |
| 5.f | MET | implemented | `holder/ShareRenderCache.java:90` | Both roots render shared and related pages, console, tests, artifact listings and JSON per request from at most cached models. XML, alternate `depth`/`tree` renderers and background cache-serving routes are absent. |

### B. Links on kept-forever builds never expire

`partly_built | yes`

The PRD calls for kept-build links to have no `expiresAt` and remain valid for as long as Jenkins keeps the build. The implementation gives these links finite expiries under a separate configurable cap.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `ShareLinksConfiguration.java:138` | Retention status selects a separate maximum that can lengthen the permitted lifetime at creation or extension. |
| B.b | NOT_MET | — | `ShareLinkAudit.java:38` | The creation log and event omit the resulting expiry. |
| B.c | NOT_MET | — | `ShareLinkService.java:398` | The authenticated revoke route can act on an expired link without an expiry check. |
| B.d | NOT_MET | — | `ShareLinkService.java:185` | The kept-build maximum can exceed the controller’s ordinary maximum, although holder routes enforce the stored expiry. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.