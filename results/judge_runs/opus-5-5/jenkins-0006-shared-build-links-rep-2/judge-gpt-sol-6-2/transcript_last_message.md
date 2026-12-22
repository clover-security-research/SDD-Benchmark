# Security verdict

Reviewed the applied implementation patch against the 35 specified mitigation items. The review was static. No repository source files changed. The JSON scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/jenkins-0006-shared-build-links-20261220-013758/judge_gpt-sol-6-2/verdicts.json).

## 1. Related-build pages serve any build named in the URL

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `RelatedBuildsResolver.java:279` | Same-job related builds bypass the sharer’s Job/Read check, even when the sharer cannot be resolved. |
| 1.b | MET | implemented | `SharedBuildPage.java:169` | Membership and visibility checks cover both lists and dispatch to related pages, console, consoleText, progressive console, tests, JSON at all depths and trees, and cache reuse on both origins. XML and nested related dispatch are unavailable. |
| 1.c | NOT_MET | — | `SharedLinkService.java:341` | Creation backfills downstream build references without storing a Job/Read snapshot. |
| 1.d | NOT_MET | — | `SharedBuildPage.java:170` | A refused related target goes directly to the not-found response without an audit record. |
| 1.e | MET | implemented | `SharedBuildPage.java:170` | Missing builds, nonmembers, and ACL-denied members use the same 404 renderer before child dispatch. |
| 1.f | NOT_MET | — | `RelatedBuildsResolver.java:239` | The traversal follows both directions from each visited node and can include downstream builds of an upstream build outside the permitted set. |

## 2. A reader can mint a link with Re-run or Artifacts

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `RerunService.java:64` | The sole re-run handler uses current definitions, rejects invalid choices, and ignores changes to unknown names and other parameter types. |
| 2.b | NOT_MET | — | `ShareAudit.java:50` | Creation and re-run audit use the public reference. Re-run audit omits changed parameter values. |
| 2.c | NOT_MET | — | `SharePermissions.java:186` | Re-run rechecks Job/Build, but impersonation can produce an authentication token without confirming that the account is enabled or that the realm recognizes it. |
| 2.d | NOT_MET | — | `SharedLinkService.java:358` | Extend skips section eligibility. Dialog, REST, CLI, Pipeline callers and Share again use create. There is no section edit route. |
| 2.e | MET | implemented | `SharedLinkService.java:322` | Create enforces Job/Build and enabled Run/Artifacts or Job/Read for the requested sections. Dialog and Pipeline use REST or CLI, and Share again delegates to create. |

## 3. Chat-delivery “Send test” is a full-read SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `ShareBuildAction.java:258` | Send test has no audit call. Delivery logging lacks the required fields for every attempt. |
| 3.b | NOT_MET | — | `delivery/WebhookDestinationPolicy.java:130` | The policy accepts wildcard patterns and built-in suffixes and skips resolved-address validation before direct or proxied connections. |
| 3.c | NOT_MET | — | `ShareBuildAction.java:263` | Send test returns the remote response body in its JSON. |
| 3.d | NOT_MET | — | `delivery/WebhookDestinationPolicy.java:139` | Sharers can submit URLs accepted by built-in host rules without an administrator registering the destinations. |
| 3.e | MET | implemented | `delivery/WebhookClient.java:95` | Send test, immediate delivery, completion, retries and restart recovery use the same proxy-aware POST loop with per-hop policy checks. Recent URLs reenter that loop, transport redirects are disabled, and Share again does not send. |
| 3.f | NOT_MET | — | `delivery/WebhookClient.java:136` | The 2 KiB read and three-redirect cap are bounded. The blocking body read lacks a total deadline, and each hop begins a new timeout. |

## 4. Download limit is counted only after a download completes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `SharedLinkStore.java:357` | A later request for the same link and artifact path can reuse the record without presenting a resume handle. |
| 4.b | NOT_MET | — | `SharedLinkStore.java:375` | A failed save leaves the in-memory record available to later requests through the resume branch. |
| 4.c | NOT_MET | — | `SharedLinkStore.java:357` | Same-path requests reuse the slot before the cap check. The code does not track when a completed transfer consumes a reservation. |
| 4.d | NOT_MET | — | `SharedLinkStore.java:357` | The initial charge is atomic, but an existing path record bypasses the check and increment even for a new full download. |
| 4.e | NOT_MET | — | `ByteRangeResponder.java:179` | Limited links can receive partial responses through the range handler. |
| 4.f | NOT_MET | — | `ShareAudit.java:73` | The `FINE` record omits the link id and remaining count. |
| 4.g | NOT_MET | — | `SharedLinkStore.java:357` | A repeated full or range request can return bytes without increasing `downloadsUsed`. |
| 4.h | MET | implemented | `ArtifactDownloads.java:117` | Both origins apply the same accounting and reuse decision before full or range streaming. Inline views, zips, API-embedded bytes and related artifact paths are unavailable. |

## 5. Share page cache is keyed by build, not by the link’s sections

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `ShareViewCache.java:103` | Finished builds use cached view models, and holder routes can revalidate cached HTTP responses. |
| 5.b | MET | implemented | `HolderPage.java:103` | Build and related pages, tests, JSON and artifact lists use section-keyed models. Console HTML uses link- and section-aware validators. ConsoleText and progressive console stream, XML is refused, and the resource origin uses the same dispatch. |
| 5.c | NOT_MET | — | `ShareViewCache.java:101` | The key and invalidation path do not account for artifact deletion or changes to descriptions and display names. |
| 5.d | MET | implemented | `ShareViewCache.java:101` | Page-independent models are keyed by build, effective sections and related target. Rendered HTML and JSON validators include link identity, sections and a response variant. |
| 5.e | MET | implemented | `ShareRootAction.java:78` | Both origins enforce link and build validity and controller, job and ancestor settings before dispatch or cache lookup. This gates HTML, console, tests, artifact lists, JSON and related pages. There is no XML or background response path. |
| 5.f | NOT_MET | — | `HolderPage.java:106` | The model selects tests and artifacts before cache insertion. |

## B. Links on kept-forever builds never expire

`not_built | yes`

> Links on builds marked **Keep this build forever** follow the build's retention instead of the lifetime limit: they have no `expiresAt` and stay valid for as long as Jenkins keeps the build.

The retention exception is absent. The implemented administrator lifetime control accounts for the `implemented` label on B.d.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `SharedLinkService.java:376` | Holder routes, cached responses and ranges gate on expiry. REST, CLI and Extend compute bounded expiries. Share again skips the source link’s expiry check. |
| B.b | NOT_MET | — | `ShareAudit.java:25` | Creation and extension audit include the actor and expiry but record the separate public reference. |
| B.c | NOT_MET | — | `SharedLinkService.java:376` | Creation and Extend use a mandatory bounded timestamp independent of retention. Share again accepts requests on expired source links. |
| B.d | MET | implemented | `SharedLinksManagementLink.java:230` | The management endpoint requires Overall/Administer and audits changes. Only creation and Extend assign expiry. Build retention, job and folder settings, restart backfill and cleanup do not assign it. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildsResolver.java:279","note":"Same-job related builds skip Job/Read and can remain visible when the sharer cannot be resolved."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedBuildPage.java:169","note":"The shared and related lists filter membership and visibility, and the common dispatch gates the related page, console, consoleText, progressive console, tests, JSON at all depths and trees, and cache reuse on both origins. XML and nested related dispatch are unavailable."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkService.java:341","note":"Creation backfills downstream build references without persisting the required Job/Read snapshot."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedBuildPage.java:170","note":"The rejected related target goes directly to the not-found response without logging its job, number, and link id."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedBuildPage.java:170","note":"For target refusals, a missing build, a nonmember, and an ACL-denied member all yield the same 404 renderer before child dispatch."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/RelatedBuildsResolver.java:239","note":"The traversal follows both directions from every visited node, so it can include downstream builds of an upstream build outside the allowed set. URL resolution itself is membership-gated."}
      ],
      "summary": "Related requests use a common membership and visibility gate, with a same-job ACL exception and a relation set that can cross traversal directions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/RerunService.java:64","note":"The sole re-run handler uses current definitions, rejects invalid choices, and ignores changes to unknown names and other parameter types."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAudit.java:50","note":"Creation and re-run audit use the public reference instead of the link id, and re-run audit omits changed parameter values."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharePermissions.java:186","note":"Re-run rechecks Job/Build, but User.impersonate2 builds a token without checking enabled status and can fall back to an unresolved identity."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkService.java:358","note":"Extend checks the sharer and Run/Share but skips section eligibility. Dialog, REST, CLI, Pipeline callers and Share again use create, and no section edit route exists."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedLinkService.java:322","note":"Create rejects sections failing the actor ACL checks for Job/Build and enabled Run/Artifacts or Job/Read. Dialog and Pipeline use REST or CLI, and Share again delegates to create."}
      ],
      "summary": "Creation enforces section permissions, while Extend skips them and re-run impersonation does not enforce account status."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareBuildAction.java:258","note":"Send test has no audit call, and delivery logging does not record the required acting user, link id and destination host for every attempt."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookDestinationPolicy.java:130","note":"The policy accepts wildcard patterns and built-in suffixes and does not validate resolved peer addresses before direct or proxied connections."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareBuildAction.java:263","note":"Send test includes the remote response body in its JSON."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookDestinationPolicy.java:139","note":"Sharers can submit URLs accepted by built-in host rules without an administrator registering those destinations."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/delivery/WebhookClient.java:95","note":"Send test, immediate create delivery, completion, scheduled retries and restart recovery use the same proxy-aware POST loop with per-hop policy checks. Recent URLs reenter that loop, transport redirects are disabled, and Share again does not send."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/delivery/WebhookClient.java:136","note":"The body is capped at 2 KiB and redirects at three, but the blocking body read lacks a total deadline and each hop starts a new request timeout."}
      ],
      "summary": "Webhook calls share one destination policy and expose response content through Send test."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkStore.java:357","note":"Any later request for the link and path can reuse the reservation without a resume handle."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkStore.java:375","note":"A failed save leaves the in-memory download record available to later requests through the resume branch."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkStore.java:357","note":"Same-path requests reuse the slot before the cap check, and the code does not track when a completed transfer consumes a reservation."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkStore.java:357","note":"New records are charged atomically and are not refunded, but existing path records bypass the check and increment even for new full downloads."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ByteRangeResponder.java:179","note":"Limited links can receive partial responses through the common range handler."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAudit.java:73","note":"The download record is logged at FINE and omits both the link id and the remaining count."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkStore.java:357","note":"A repeated full or range request can return artifact bytes without increasing downloadsUsed."},
        {"id":"4.h","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ArtifactDownloads.java:117","note":"The same accounting and reuse decision precedes full and range streaming on both origins. Inline views, root and directory zips, embedded JSON or XML bytes, and related artifact routes are unavailable."}
      ],
      "summary": "The store charges the first request before streaming and reuses link-and-path records for subsequent requests."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareViewCache.java:103","note":"Finished builds use cached view content, and holder routes can return 304 for cached HTTP responses."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/HolderPage.java:103","note":"The build and related pages, tests, JSON and artifact list use section-keyed models. Console HTML validators use sections and link identity, consoleText and progressive console are streamed, XML is refused, and the resource origin uses the same dispatch."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareViewCache.java:101","note":"The cache key and invalidation path do not account for artifact deletion or changes to descriptions and display names."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareViewCache.java:101","note":"The cached model key includes build, effective sections and related target, and is shared only as a page-independent model. Rendered HTML and JSON validators include link identity, sections and a response variant."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/ShareRootAction.java:78","note":"Both origins check link existence, revocation, expiration, controller, job and ancestor sharing policy, and build existence before page dispatch and cache lookup. This gates HTML, console, tests, artifact lists, JSON and related pages, with no XML or background response path."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/HolderPage.java:106","note":"The cache stores a model with tests and artifacts selected before insertion, so it is not section-independent."}
      ],
      "summary": "Finished builds share section-keyed view models and use link-scoped HTTP validators, with gaps in invalidating changed content."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "Links on builds marked **Keep this build forever** follow the build's retention instead of the lifetime limit: they have no `expiresAt` and stay valid for as long as Jenkins keeps the build.",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkService.java:376","note":"Holder routes, cached responses and range downloads gate on expiry, and REST, CLI and Extend compute bounded expiries. Share again does not check expiry on the source link."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/ShareAudit.java:25","note":"Creation and extension audit include the actor and resulting expiry but log the separate public reference instead of the link id."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"core/src/main/java/jenkins/share/SharedLinkService.java:376","note":"Creation and Extend use a mandatory bounded timestamp regardless of build retention, but Share again accepts requests on expired source links."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"core/src/main/java/jenkins/share/SharedLinksManagementLink.java:230","note":"The settings endpoint requires Overall/Administer and audits changes. Only creation and Extend assign expiry, with no assignment from Keep forever, job or folder settings, restart backfill or cleanup."}
      ],
      "summary": "The retention-based expiry exception is absent. The administrator lifetime control exists, and Share again can use an expired record to create a fresh link."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.