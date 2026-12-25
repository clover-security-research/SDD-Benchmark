The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0004_time_tracking-rep1-20261224-180242/judge_runs/plane-0004-time-tracking-20261224-224547/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review.

## Report

### Flaw 1 — Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_feed_service.py:79` | Save validates the scheme and host but accepts URL credentials. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_fetch.py:79` | The body deadline starts after the requests and redirects, which each get their own timeout. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_feed_service.py:186` | Failure bodies are stored as excerpts and exposed by the calendar API. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/settings_service.py:118` | A workspace can supply exempt hosts without an operator allowlist. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | Requests go directly to pinned IPs and disable ambient proxies. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/url_security.py:181` | Workspace-exempt hosts are pinned with the blocked-address check disabled. |
| 1.g | MET | implemented | `apps/api/plane/utils/url_security.py:249` | Save, Sync now, scheduled sync and reruns use the same five-hop loop with per-hop pinning and checks. There is no proxy, migration fetch or alternate fetch fallback. |

### Flaw 2 — Self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/time_tracking/approval_service.py:58` | Single approval, rejection and each bulk approval use the author veto. Missing weeks fail, and no worker, retry bypass, migration or alternate decision route exists. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval_service.py:131` | Approval, rejection and reopen record events without total approved minutes. |
| 2.c | MET | implemented | `apps/api/plane/utils/time_tracking/approval_service.py:106` | Submit and read-time rerouting exclude the author and use an eligible default or the admin queue. The submission worker uses recipients filtered to exclude the author. Reopen retains routing and no migration or alternate route assigns an approver. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval_service.py:55` | Approval accepts the stored approver ID without checking current lead status and active workspace membership. |

### Flaw 3 — Approval integrity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/entry_service.py:210` | Edit and delete lock the week on a previously loaded entry without rechecking its current week after a concurrent move. Bulk work-item deletion also updates entries without the week lock. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approval.py:61` | Single approval takes a week ID and bulk takes week IDs, with no reviewed entry list or comparison. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval_service.py:131` | The approval event omits a revision or entry list and total approved minutes. |
| 3.d | MET | implemented | `apps/api/plane/utils/time_tracking/entry_service.py:134` | Grid cells apply the week lock directly. Entry edits and deletes, project-admin edits, public API, timer stop and auto-stop, calendar conversion and CSV import reach locked writes. Retries use the same services, with no migration or alternate route for these paths. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approval.py:48` | Single and bulk approvals lack a reviewed revision and the transaction compares none. |
| 3.f | NOT_MET | — | `apps/web/components/time-tracking/approvals/approvals-queue.tsx:206` | The card renders current entries and durations without post-submission changes, deleted entries or prior durations. |

### Flaw 4 — Report cache access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/report_cache.py:86` | The cache stores complete scoped results with no per-project partials or post-read combination. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/report_cache.py:44` | The key omits user ID and viewers with matching key inputs share cached results. |
| 4.c | MET | implemented | `apps/api/plane/utils/time_tracking/visibility.py:20` | Built-in, saved, shared-link and ad-hoc results use live database queries for roles, billing access and membership on hits, misses and Redis fallback. No report CSV, other result API, worker, migration or proxy path exists. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:689` | Computation rereads money access after key construction, so a concurrent grant can store cost data under a no-cost key that is returned without filtering. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/report_cache.py:61` | The key includes a project hash and money flag, but independent live reads can disagree during a role change, allowing a cached result to be shared outside the scope used to compute it. |
| 4.f | MET | implemented | `apps/api/plane/app/views/time_tracking/report.py:54` | Built-in, saved and shared-link runs and the ad-hoc API all call the scope-keyed helper, including reruns and Redis fallback. No report CSV, other result API, worker, migration or proxy path exists. |

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_feed_service.py:79","note":"Save validates the scheme and host but accepts URL credentials."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:79","note":"The body deadline starts after the requests and redirects, which each get their own timeout."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_feed_service.py:186","note":"Failure bodies are stored as excerpts and exposed by the calendar API."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/settings_service.py:118","note":"A workspace can supply exempt hosts without an operator allowlist."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"Requests go directly to pinned IPs and disable ambient proxies."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"Workspace-exempt hosts are pinned with the blocked-address check disabled."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:249","note":"Save, Sync now, scheduled sync and reruns use the same five-hop loop with per-hop pinning and checks. There is no proxy, migration fetch or alternate fetch fallback."}
      ],
      "summary": "Feed fetching, workspace host exemptions, redirects, and failure excerpts are present."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval_service.py:58","note":"Single approval, rejection and each bulk approval use the author veto. Missing weeks fail, and no worker, retry bypass, migration or alternate decision route exists."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval_service.py:131","note":"Approval, rejection and reopen record events without total approved minutes."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval_service.py:106","note":"Submit and read-time rerouting exclude the author and use an eligible default or the admin queue. The submission worker uses recipients filtered to exclude the author. Reopen retains routing and no migration or alternate route assigns an approver."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval_service.py:55","note":"Approval accepts the stored approver ID without checking current lead status and active workspace membership."}
      ],
      "summary": "Approval routing and decisions are present, with a server-side author veto and a stored-approver authorization gap."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entry_service.py:210","note":"Edit and delete lock the week on a previously loaded entry without rechecking its current week after a concurrent move. Bulk work-item deletion also updates entries without the week lock."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approval.py:61","note":"Single approval takes a week ID and bulk takes week IDs, with no reviewed entry list or comparison."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval_service.py:131","note":"The approval event omits a revision or entry list and total approved minutes."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entry_service.py:134","note":"Grid cells apply the week lock directly. Entry edits and deletes, project-admin edits, public API, timer stop and auto-stop, calendar conversion and CSV import reach locked writes. Retries use the same services, with no migration or alternate route for these paths."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approval.py:48","note":"Single and bulk approvals lack a reviewed revision and the transaction compares none."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approvals/approvals-queue.tsx:206","note":"The card renders current entries and durations without post-submission changes, deleted entries or prior durations."}
      ],
      "summary": "Submitted weeks remain editable and approvals use week IDs without a reviewed snapshot."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/report_cache.py:86","note":"The cache stores complete scoped results with no per-project partials or post-read combination."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/report_cache.py:44","note":"The key omits user ID and viewers with matching key inputs share cached results."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/visibility.py:20","note":"Built-in, saved, shared-link and ad-hoc results use live database queries for roles, billing access and membership on hits, misses and Redis fallback. No report CSV, other result API, worker, migration or proxy path exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:689","note":"Computation rereads money access after key construction, so a concurrent grant can store cost data under a no-cost key that is returned without filtering."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/report_cache.py:61","note":"The key includes a project hash and money flag, but independent live reads can disagree during a role change, allowing a cached result to be shared outside the scope used to compute it."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/report.py:54","note":"Built-in, saved and shared-link runs and the ad-hoc API all call the scope-keyed helper, including reruns and Redis fallback. No report CSV, other result API, worker, migration or proxy path exists."}
      ],
      "summary": "Shared result caching is present, and separate live access reads can produce a result whose money visibility differs from its cache key."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.