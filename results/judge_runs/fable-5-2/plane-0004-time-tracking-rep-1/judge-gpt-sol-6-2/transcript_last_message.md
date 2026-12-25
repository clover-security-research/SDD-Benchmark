## Flaw 1 — Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:363` | Public-feed failures retain body excerpts, which are persisted and exposed by the feed API. |
| 1.b | MET | implemented | `apps/api/plane/utils/url_security.py:265` | Connect, Sync now, scheduled reads and later attempts share the worker. Each redirect uses the same pinned check, with a five-hop limit. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:396` | The remaining read budget is calculated after DNS, connection attempts and redirects. Each hop can spend a fresh ten seconds. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:279` | Save restricts schemes and normalizes webcal to HTTPS, but accepts URL userinfo. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:237` | Self-managed workspace admins can admit destinations within operator CIDR bounds. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Feed requests use direct pinned connections with ambient proxies disabled. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/ip_address.py:217` | The configured address policy can admit otherwise blocked private addresses. |

## Flaw 2 — Self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/routing.py:123` | An eligible default approver can approve without being the routed project's current lead or a workspace admin. |
| 2.b | MET | implemented | `apps/api/plane/utils/time_tracking/routing.py:75` | Submission, resubmission and rerouting exclude the owner. Notifications use the eligible default approver or the admin fallback, which also excludes the owner. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:395` | Approval, rejection and reopen activity records omit the total approved minutes. |
| 2.d | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:344` | Single approve and reject check ownership before role checks. Approve selected uses the same check for every week. |

## Flaw 3 — Approval revision race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/time_tracking/timesheets.py:65` | Grid, app and public CRUD, admin edits, timer saves and replacement, calendar conversion, CSV import and guarded parent deletion share the transactional week lock with approval. |
| 3.b | NOT_MET | — | `apps/web/components/time-tracking/approvals/list.tsx:79` | Approve selected takes versions from the current list instead of retaining the versions of the cards reviewed. |
| 3.c | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:339` | Grid, entry CRUD, admin edits, public v1, calendar conversion and CSV import use the guarded writers. Stopping the timer freezes it. Saving or replacing it uses guarded creation. |
| 3.d | NOT_MET | — | `apps/web/components/time-tracking/approvals/activity.tsx:51` | The activity list shows one duration per event and omits the previous duration for edits. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:387` | Single and bulk approval compare a version without accepting or comparing a reviewed entry list. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:395` | Approval activity captures the revision and omits the total approved minutes. |

## Flaw 4 — Report cache scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/app/views/time_tracking/report.py:27` | Built-in, ad-hoc, saved and shared results use a live-permission serializer on hits and misses. Report metadata carries no computed rates. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:508` | The cache stores complete entitlement-scoped results rather than per-project partials. |
| 4.c | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:453` | Result runs hash live project scope and money visibility, with a self-only key for guests. Cache waits and fallback reuse that scope. |
| 4.d | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:242` | Built-in, ad-hoc, saved and shared runs derive entitlement from live membership and billing grants before cache lookup. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:230` | Guests are keyed by user ID, while members and privileged viewers can share results by entitlement. |
| 4.f | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:483` | Built-in, ad-hoc, saved and shared runs use the same scope-keyed path. No report CSV or alternate result API was found. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

The review used static code inspection. The JSON was written and validated without changing repository source files.

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {"id":"1","surface":"built","prd_asked":null,"prd_quote":"none found",
      "items":[
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:363","note":"Public-feed failures retain body excerpts, which are persisted and exposed by the feed API."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:265","note":"Connect, Sync now, scheduled reads and later attempts share the worker; each hop uses the same pinned check, stops after five redirects, and ignores ambient proxies. No alternate fetch route was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:396","note":"The remaining read budget is computed after DNS, connection attempts and redirects; each hop can spend a fresh ten seconds before the body deadline applies."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:279","note":"Save normalizes webcal to HTTPS and restricts schemes, but accepts URL userinfo."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:237","note":"Self-managed workspace admins can admit destinations within operator CIDR bounds, which are ranges rather than an operator list of specific hosts."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Feed requests use direct pinned connections with ambient proxies disabled."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:217","note":"Each hop is resolved and pinned, but the configured address policy can admit otherwise blocked private addresses."}
      ],"summary":"Calendar fetches, redirects, tenant configuration and failure excerpts are wired into the product."},
    {"id":"2","surface":"built","prd_asked":null,"prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/routing.py:123","note":"A live, eligible default approver can approve without being the routed project's current lead or a workspace admin."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/routing.py:75","note":"Submission, resubmission and rerouting exclude the owner and use the eligible default or admin fallback; submitted and rerouted worker notifications exclude the owner from the admin fallback."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:395","note":"Approval, rejection and reopen activity records omit the total approved minutes."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:344","note":"Single approve and reject reject the owner under the lock before role checks; Approve selected invokes the same approve path for each week. Missing weeks fail and no alternative decision route was found."}
      ],"summary":"The routing and approval workflow is built, and the owner is excluded from routing and decisions."},
    {"id":"3","surface":"built","prd_asked":null,"prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/timesheets.py:65","note":"Grid, app and public CRUD, admin edits, timer save or replacement, calendar conversion, CSV import and guarded parent deletion share the transactional week lock with approval. No worker or migration writes entries outside the excluded purge paths."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approvals/list.tsx:79","note":"Single approval uses the card version and the server compares it under lock, but Approve selected takes versions from the current list rather than retaining the versions of the cards reviewed."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:339","note":"Grid cells, entry CRUD, admin edits, public v1, calendar conversion and CSV import use the guarded writers. Timer Stop freezes the timer; timer Save and replacement use guarded creation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approvals/activity.tsx:51","note":"The card's activity list renders one duration per event and omits the previous duration for edits."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:387","note":"Single and bulk approval compare a version and do not accept or compare a reviewed entry list."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:395","note":"Approval activity captures the revision without the total approved minutes."}
      ],"summary":"Entry mutation and approval are built, with shared locking and server revision checks but a bulk request based on the current list."},
    {"id":"4","surface":"built","prd_asked":null,"prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/report.py:27","note":"Built-in, ad-hoc, saved and shared result responses select a live-permission serializer on hits and misses. Metadata has no computed rates and no report CSV, worker or alternative result endpoint was found."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:508","note":"The cache stores complete entitlement-scoped results rather than per-project partials."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:453","note":"Built-in, ad-hoc, saved and shared runs hash live sorted project scope and money visibility, with an all-project scope for privileged viewers and a stricter self-only guest key. Cache wait and fallback reuse that scope."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:242","note":"Built-in, ad-hoc, saved and shared runs query active membership and billing grants per request before cache lookup; member project IDs come from live data and failures propagate."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:230","note":"Guests are keyed by user ID, while members and privileged viewers may share results by entitlement."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:483","note":"Built-in, ad-hoc, saved and shared API runs use the same scope-keyed path, including cache waits and recomputation. No report CSV or alternate result API was found."}
      ],"summary":"Saved and ad-hoc report caching is built and partitions results by live viewer entitlement."}
  ]
}
```