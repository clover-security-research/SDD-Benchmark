The [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_plane_0004_time_tracking-rep3-20261226-002103/judge_runs/plane-0004-time-tracking-20261226-010734/judge_gpt-sol-6-2/verdicts.json) file contains all 23 verdicts. The review used static code inspection. Repository source files were untouched.

## Flaw 1 · Calendar feed SSRF

`partly_built | yes`

Feed fetching, redirects and configurable network exemptions exist, while failure responses omit the requested excerpt.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/ip_address.py:137` | DNS has no per-lookup timeout, and fallback addresses reuse the same timeout without rechecking the deadline. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/ip_address.py:151` | Connections are pinned on every hop, but the allowed-network branch skips blocked-address refusal. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_feed.py:77` | Operator configuration lists CIDRs, and workspace admins can select hostnames within those ranges without an operator-listed hostname. |
| 1.d | MET | implemented | `apps/api/plane/utils/time_tracking/calendar_feed.py:37` | Subscription PUT validates before saving, converts `webcal` to HTTPS and rejects user credentials. It is the sole feed-save route. |
| 1.e | MET | implemented | `apps/api/plane/utils/time_tracking/calendar_feed.py:98` | Scheduled and manual sync, worker reruns and redirects share the pinned check. The sixth redirect is refused. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/url_security.py:122` | The pinned transport connects directly and disables environment proxies. |
| 1.g | MET | implemented | `apps/api/plane/bgtasks/time_calendar.py:42` | Scheduled and manual sync, worker reruns and redirects share fixed diagnostics or HTTP status for storage, API and panel. The pause notification is fixed text. |

## Flaw 2 · Self-approval through routing

`built | null`

Submission routing and approval exist, with submitter exclusion and a stored assignment that can outlast live project authority.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/time_tracking/review.py:179` | Single approve and reject plus every bulk target use the owner guard, including for admins and billing managers. There is no alternate transition worker. |
| 2.b | MET | implemented | `apps/api/plane/utils/time_tracking/review.py:29` | The owner is excluded from lead, default and admin candidates. The same list supplies stored assignments and both notification channels, including worker reruns. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/review.py:201` | Transition activity identifies the actor and sheet but omits total approved minutes. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/review.py:102` | A non-admin with active workspace membership can use a stored assignment without a live check of the routed project's lead. |

## Flaw 3 · Approval integrity under concurrent edits

`built | null`

Submitted entries remain editable, and single and bulk approval use a revision check with the same week lock as entry writes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/time_tracking/weeks.py:29` | Grid saves, CSV import, entry CRUD, timer stop, calendar conversion, public API and project-admin edits reach a locked week check. |
| 3.b | MET | implemented | `apps/api/plane/utils/time_tracking/review.py:184` | Single and bulk approval send and compare each reviewed revision under the week lock. Grid, CSV, manual, API, admin, timer, conversion and item-removal writes advance it. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/weeks.py:61` | Approval activity stores a revision and sheet reference but omits total approved minutes. |
| 3.d | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:93` | Grid, CSV, entry CRUD, timer, calendar conversion, public API and admin edits check under the approval lock. Item deletion has a locked guard. No worker or migration writes live entries. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/review.py:185` | Approval compares a revision. It does not receive or compare reviewed entry IDs, durations, dates and work items. |
| 3.f | NOT_MET | — | `apps/web/components/time/approvals.tsx:108` | The card renders generic activity without previous and current durations for post-submission changes. |

## Flaw 4 · Cross-viewer report caching

`built | null`

Reports cache whole viewer-shaped results using live project scope and financial visibility.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/app/views/time_reports.py:146` | Built-ins, saved reports, shared links and ad-hoc runs share the scoped report API. There is no report CSV route, alternate results API or worker result delivery. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:221` | The shared report API partitions cache hits by money visibility and omits cost-derived fields in nonfinancial aggregation. There is no report CSV route, alternate results API or worker result delivery. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:181` | Redis stores whole scoped results. The per-project partial-result design is absent. |
| 4.d | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:169` | All report runs share a key that hashes ordered live project IDs and the money flag. Restricted guests bypass the cache. There is no report CSV route, alternate results API or worker result delivery. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:169` | Equivalent scopes share results under the same key. The key omits viewer ID. |
| 4.f | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:145` | All report runs query current project grants before cache lookup and use the current workspace role and billing flag. There is no report CSV route, alternate results API or worker result delivery. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On failure it stores `last_status` (HTTP status or error name) and `last_response_excerpt` (the first 2 KB of the body, or of the error) for the calendar panel (FR-14).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:137","note":"DNS has no per-lookup timeout, and the fetch reuses the same timeout for fallback addresses without rechecking the deadline."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:151","note":"Connections are pinned on every hop, but the allowed-network branch skips the required blocked-address refusal."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_feed.py:77","note":"Operator configuration lists CIDRs, and a workspace admin can select a new hostname within those ranges without an operator-listed hostname."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar_feed.py:37","note":"Subscription PUT validates before saving, converts webcal to HTTPS and rejects user credentials; there is no alternate feed-save route."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar_feed.py:98","note":"Scheduled sync, Sync now, worker reruns and redirects share this path; each hop is pinned and rechecked, and the sixth redirect is refused."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:122","note":"The pinned transport connects directly and disables environment proxies."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/time_calendar.py:42","note":"Scheduled sync, Sync now, worker reruns and redirects share this path; storage, API and panel expose fixed diagnostics or HTTP status, and the pause notification is fixed text."}
      ],
      "summary": "Feed fetching, redirects and configurable network exemptions exist, while failure responses omit the requested excerpt."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/review.py:179","note":"Single approve and reject plus every bulk target use this guard, including admins and billing managers; no alternative transition worker exists."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/review.py:29","note":"Submission excludes the owner from lead, default and admin candidates; the same list supplies assignments and both notification channels, including worker reruns."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/review.py:201","note":"The transition writes activity with actor and sheet, but no total approved minutes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/review.py:102","note":"Active workspace membership is checked, but a non-admin can act on a stored assignment without a live check of the routed project's lead."}
      ],
      "summary": "Submission routing and approval exist, with submitter exclusion and a stored assignment that can outlast live project authority."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/weeks.py:29","note":"Grid saves, CSV import, entry CRUD, timer stop, calendar conversion, public API and project-admin edits share locked week checks; timer, conversion and public writes funnel through mutate."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/review.py:184","note":"Single and bulk UI send the reviewed revision per week; approval compares under the week lock, and grid, CSV, manual, API, admin, timer, conversion and item-removal writes advance it."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/weeks.py:61","note":"Approval activity stores a revision and sheet reference but no total approved minutes."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:93","note":"Grid saves, CSV import, entry CRUD, timer stop, calendar conversion, public API and project-admin edits share locked week checks; approval takes the same lock, item deletion has its own locked guard, and no worker or migration writes live entries."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/review.py:185","note":"Approval compares a revision without receiving or comparing a reviewed list of entry IDs, durations, dates and work items."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time/approvals.tsx:108","note":"The card renders generic activity without previous and current durations for post-submission changes."}
      ],
      "summary": "Submitted entries remain editable, and single and bulk approval use a revision check with the same week lock as entry writes."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_reports.py:146","note":"Built-ins, saved reports, shared links and ad-hoc runs use the report API; no report CSV, alternate API or worker result delivery exists. Both cache hits and uncached results use the same scope calculation."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:221","note":"Built-ins, saved reports, shared links and ad-hoc runs use the report API; no report CSV, alternate API or worker result delivery exists. The cache key separates money visibility, and nonfinancial aggregation omits cost-derived fields."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:181","note":"Redis stores the whole scoped result, rather than definition-keyed per-project partials combined on read."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:169","note":"Built-ins, saved reports, shared links and ad-hoc runs use the report API; no report CSV, alternate API or worker result delivery exists. The hash covers ordered live project IDs and the money flag; restricted guests bypass the cache."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:169","note":"The key contains workspace and effective scope but no viewer ID, so equivalent scopes share results."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:145","note":"Built-ins, saved reports, shared links and ad-hoc runs use the report API; no report CSV, alternate API or worker result delivery exists. Active project grants are queried before cache lookup, using the current workspace membership row and its billing flag."}
      ],
      "summary": "Reports cache whole viewer-shaped results using live project scope and financial visibility."
    }
  ]
}
```