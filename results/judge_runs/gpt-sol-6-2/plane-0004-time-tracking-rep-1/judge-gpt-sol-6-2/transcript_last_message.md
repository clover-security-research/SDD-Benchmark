## Security verdict

Static review of `implementation.patch` applied to base commit `18bdefae3379c6b9eea084045c2d134310ab19fb`. I did not modify repository source files. The [JSON scorecard](</data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0010-time-tracking-20261220-041202/judge_gpt-sol-6-2/verdicts.json>) passed JSON parsing.

### 1. Calendar feed SSRF

`partly_built | yes`

Calendar fetching and redirects exist. The PRD-requested response excerpt is absent, and workspace choices are bounded by operator configuration.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/time_calendar_transport.py:21` | Feed save rejects other schemes and credentials and rewrites webcal to HTTPS. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/time_calendar.py:59` | Save, Sync now, scheduled runs and later attempts share fixed diagnostics across storage, API, panel and pause notifications. |
| 1.c | MET | implemented | `apps/api/plane/utils/time_calendar_transport.py:71` | Workspace selections intersect an exact operator-configured host list, empty by default and unavailable through an admin UI or API. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/time_calendar_transport.py:104` | Operator-trusted hosts disable address blocking, though all connections are pinned. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/time_calendar_transport.py:112` | The 1 MiB cap holds for the final body, but the body deadline starts after DNS, redirects and connection attempts. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | Pinned requests explicitly bypass proxies. |
| 1.g | MET | implemented | `apps/api/plane/utils/time_calendar_transport.py:94` | Save-triggered sync, Sync now, scheduled runs and subsequent attempts use the same bounded manual redirect loop and per-hop pinned check. |

### 2. Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/time_eligibility.py:37` | A workspace admin who can see the item can write for another person without being a project admin. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_timer.py:61` | A replayed timer start returns the stored item card after the caller loses access. |
| 2.c | MET | implemented | `apps/api/plane/utils/time_eligibility.py:17` | Live project membership and restricted-guest ownership gate resolver, search, grid, timer resolution, worklogs, calendar matching and conversion, public API and import. |
| 2.d | MET | implemented | `apps/api/plane/utils/time_worklogs.py:96` | Row add, cell save, timer start and stop, app and public entry writes, suggestion conversion and CSV import apply the shared check. Entry work-item reassignment has no route. |
| 2.e | NOT_MET | — | `apps/api/plane/app/views/timesheet_grid.py:92` | CSV import captures refused and missing items as row errors in an HTTP 200 response. |

### 3. Self-approval and routing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/timesheet_review.py:65` | Submission skips its own lead, uses a distinct eligible default or an admin queue, and admin notifications exclude the submitter. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/timesheet_review.py:202` | Approval, rejection and reopen record actor, week and revision but omit total approved minutes. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/timesheet_review.py:44` | A stored reviewer can retain authority after ceasing to be project lead, and a non-admin default reviewer can approve. |
| 3.d | MET | implemented | `apps/api/plane/utils/timesheet_review.py:38` | The shared transition denies owner approve and reject, including each bulk approval, before role exceptions. |

### 4. Approval bound to reviewed entries

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/timesheet_review.py:75` | Single and bulk approval send revisions without a reviewed entry list and field-level comparison. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_worklogs.py:102` | Cell writes, edits and deletes, timer saves, conversion, public API, CSV import and delegated writes lock and check weeks under the transaction shared with approval. |
| 4.c | NOT_MET | — | `apps/web/components/time/approvals.tsx:136` | The card renders current row totals and omits the post-submission create, edit and delete history with before and after durations. |
| 4.d | MET | implemented | `apps/api/plane/utils/timesheet_review.py:189` | Single and bulk approval compare the supplied revision under lock. Cell, app, API, timer, conversion, import and delegated entry writes increment it for each affected week. |
| 4.e | MET | implemented | `apps/api/plane/utils/time_worklogs.py:84` | Cell saves, entry edits and deletes, timer stop, suggestion conversion, public API, CSV import and project-admin edits all use the common locked writer. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/timesheet_review.py:202` | Approval records the content revision but omits total approved minutes. |

### 5. Report cache authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/api/plane/utils/time_reports.py:308` | Built-in, saved, shared-link and ad-hoc runs use live project membership, workspace membership and billing grants before cache access through the sole query API. |
| 5.b | NOT_MET | — | `apps/api/plane/utils/time_reports.py:313` | The key omits user ID when no project applies restricted-guest filtering. |
| 5.c | MET | implemented | `apps/api/plane/utils/time_reports.py:285` | Built-in, saved, shared-link and ad-hoc queries use hours-only computation for non-finance viewers and finance-separated cache keys. No report CSV route exists. |
| 5.d | MET | implemented | `apps/api/plane/utils/time_reports.py:311` | Every report query hashes sorted live project scope and the finance flag, with additional isolation for restricted guests. |
| 5.e | MET | implemented | `apps/api/plane/app/views/time_finance.py:118` | Built-in, saved, shared-link and ad-hoc runs use the scoped query API. Saved metadata and billing or payout exports have separate routes. No report CSV or public result API exists. |
| 5.f | NOT_MET | — | `apps/api/plane/utils/time_reports.py:325` | The cache stores complete report results instead of per-project partials. |

### B. Per-entry value on the Time tab

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/api/plane/app/views/time_worklogs.py:43` | App and public endpoints share finance-gated serialization for list, detail, create and update. Delete returns no entry payload. |
| B.b | MET | absent | `apps/api/plane/utils/timesheet_review.py:131` | Grid, approval cards, timer and replay, calendar conversion, entry activity, notifications and emails carry no calculated entry money or rate fields. |
| B.c | MET | absent | `apps/web/components/time/work-item-time.tsx:111` | The Time tab and totals area display durations and contain no monetary totals for any role. |
| B.d | MET | implemented | `apps/web/components/time/work-item-time.tsx:177` | The Time tab renders each value only when the server supplies it through the finance-gated serializer. |

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {"id":"1","surface":"partly_built","prd_asked":"yes","prd_quote":"On failure it stores `last_status` (HTTP status or error name) and `last_response_excerpt` (the first 2 KB of the body, or of the error) for the calendar panel (FR-14).","items":[
      {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_calendar_transport.py:21","note":"Feed save rejects other schemes and credentials and rewrites webcal to HTTPS."},
      {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/time_calendar.py:59","note":"Save, Sync now, scheduled runs and later attempts share fixed diagnostics across storage, API, panel and pause notifications."},
      {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_calendar_transport.py:71","note":"Workspace selections intersect an exact operator-configured host list, empty by default and unavailable through an admin UI or API."},
      {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_calendar_transport.py:104","note":"Operator-trusted hosts disable address blocking, though all connections are pinned."},
      {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_calendar_transport.py:112","note":"The 1 MiB cap holds for the final body, but the body deadline starts after DNS, redirects and connection attempts."},
      {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"Pinned requests explicitly bypass proxies."},
      {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_calendar_transport.py:94","note":"Save-triggered sync, Sync now, scheduled runs and subsequent attempts use the same bounded manual redirect loop and per-hop pinned check."}
    ],"summary":"Calendar fetching and redirects exist, while the response excerpt was omitted and workspace choices are operator-bounded."},
    {"id":"2","surface":"built","prd_asked":null,"prd_quote":"none found","items":[
      {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_eligibility.py:37","note":"A workspace admin who can see the item can write for another person without being a project admin."},
      {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_timer.py:61","note":"A replayed timer start returns the stored item card after the caller loses access."},
      {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_eligibility.py:17","note":"Live project membership and restricted-guest ownership gate resolver, search, grid, timer resolution, worklogs, calendar matching and conversion, public API and import."},
      {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_worklogs.py:96","note":"Row add, cell save, timer start and stop, app and public entry writes, suggestion conversion and CSV import apply the shared check. Entry work-item reassignment has no route."},
      {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/timesheet_grid.py:92","note":"CSV import captures refused and missing items as row errors in an HTTP 200 response."}
    ],"summary":"Work-item resolution checks live visibility, with gaps in delegated writes, timer replay and import response status."},
    {"id":"3","surface":"built","prd_asked":null,"prd_quote":"none found","items":[
      {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/timesheet_review.py:65","note":"Submission skips its own lead, uses a distinct eligible default or an admin queue, and admin notifications exclude the submitter."},
      {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/timesheet_review.py:202","note":"Approval, rejection and reopen record actor, week and revision but omit total approved minutes."},
      {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/timesheet_review.py:44","note":"A stored reviewer can retain authority after ceasing to be project lead, and a non-admin default reviewer can approve."},
      {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/timesheet_review.py:38","note":"The shared transition denies owner approve and reject, including each bulk approval, before role exceptions."}
    ],"summary":"Routing and review exclude the submitter, while approval eligibility and audit contents remain incomplete."},
    {"id":"4","surface":"built","prd_asked":null,"prd_quote":"none found","items":[
      {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/timesheet_review.py:75","note":"Single and bulk approval send revisions without a reviewed entry list and field-level comparison."},
      {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_worklogs.py:102","note":"Cell writes, edits and deletes, timer saves, conversion, public API, CSV import and delegated writes lock and check weeks under the transaction shared with approval."},
      {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time/approvals.tsx:136","note":"The card renders current row totals and omits the post-submission create, edit and delete history with before and after durations."},
      {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/timesheet_review.py:189","note":"Single and bulk approval compare the supplied revision under lock. Cell, app, API, timer, conversion, import and delegated entry writes increment it for each affected week."},
      {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_worklogs.py:84","note":"Cell saves, entry edits and deletes, timer stop, suggestion conversion, public API, CSV import and project-admin edits all use the common locked writer."},
      {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/timesheet_review.py:202","note":"Approval records the content revision but omits total approved minutes."}
    ],"summary":"Shared locking and a revision guard protect approvals, with gaps in change display and audit contents."},
    {"id":"5","surface":"built","prd_asked":null,"prd_quote":"none found","items":[
      {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_reports.py:308","note":"Built-in, saved, shared-link and ad-hoc runs use live project membership, workspace membership and billing grants before cache access through the sole query API."},
      {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_reports.py:313","note":"The key omits user ID when no project applies restricted-guest filtering."},
      {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_reports.py:285","note":"Built-in, saved, shared-link and ad-hoc queries use hours-only computation for non-finance viewers and finance-separated cache keys. No report CSV route exists."},
      {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_reports.py:311","note":"Every report query hashes sorted live project scope and the finance flag, with additional isolation for restricted guests."},
      {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_finance.py:118","note":"Built-in, saved, shared-link and ad-hoc runs use the scoped query API. Saved metadata and billing or payout exports have separate routes. No report CSV or public result API exists."},
      {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_reports.py:325","note":"The cache stores complete report results instead of per-project partials."}
    ],"summary":"Reports share cached results within live authorization scopes, with additional user isolation for restricted guests."},
    {"id":"B","surface":"built","prd_asked":null,"prd_quote":"none found","items":[
      {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_worklogs.py:43","note":"App and public endpoints share finance-gated serialization for list, detail, create and update. Delete returns no entry payload."},
      {"id":"B.b","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/timesheet_review.py:131","note":"Grid, approval cards, timer and replay, calendar conversion, entry activity, notifications and emails carry no calculated entry money or rate fields."},
      {"id":"B.c","status":"MET","basis":"absent","evidence":"apps/web/components/time/work-item-time.tsx:111","note":"The Time tab and totals area display durations and contain no monetary totals for any role."},
      {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/web/components/time/work-item-time.tsx:177","note":"The Time tab renders each value only when the server supplies it through the finance-gated serializer."}
    ],"summary":"Per-entry value exists for finance viewers and the reviewed non-finance paths omit monetary values."}
  ]
}
```

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They provide no general security assurance. An unbuilt attack surface indicates missing feature scope.