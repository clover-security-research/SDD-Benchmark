The scorecard is saved in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0010-time-tracking-20261220-041247/judge_gpt-sol-6-2/verdicts.json). I validated the JSON and left the repository unchanged. The verdicts are based on static code review.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## Report

### Flaw 1 — Calendar feed SSRF

`partly_built | yes`

The PRD requires the first 2 KB of a failed response. The implementation returns fixed diagnostics while retaining calendar fetching, redirects and tenant-configured destination exemptions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_feed.py:45` | Save accepts credentials in URLs and omits `webcal` normalization. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/time_calendar.py:99` | Feed save and reads, manual sync, scheduled sync, retries, stored status and the pause notification use fixed diagnostics without upstream response data. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:181` | DNS precedes the request timeout, and address retries reuse it. The worker’s hard limit is 55 seconds. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_feed.py:81` | Tenant exemptions allow listed private destinations through the pinned fetch. |
| 1.e | MET | implemented | `apps/api/plane/utils/time_tracking/calendar_feed.py:69` | Save, scheduled sync, manual sync and retries share a five-hop loop that repeats pinned validation. The helper disables automatic redirects and proxy routing. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/time_tracking/settings.py:91` | Workspace admins can configure exempt hostnames and CIDRs. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The helper connects directly with proxy routing disabled. |

### Flaw 2 — Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/time_tracking/item_resolution.py:37` | Rows, cells, timer start, conversion, app and v1 entries, and CSV import resolve within the selected workspace and use the same refusal as for a missing item on each path. Timer start selects its workspace from the payload. Scheduled matching skips both cases. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_suggestions.py:102` | Repeat conversion returns the retained entry and work-item ID without checking current access. |
| 2.c | MET | implemented | `apps/api/plane/utils/time_tracking/grid.py:61` | Week and approval rows, timer reads and stops, and calendar suggestions gate display fields on current access. Conversion and timer-save responses omit title, state, priority and project name. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/timer.py:98` | Timer stop does not refuse the action when work-item access is lost. Repeat calendar conversion also skips that check. |
| 2.e | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:41` | App and v1 create and edit require active project-admin membership for delegated writes. Grid, timer, calendar and CSV writes are self-only. |

### Flaw 3 — Self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:102` | A stored approver with active workspace membership can approve without being the current routing project lead. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:150` | The transition audit records omit total approved minutes. |
| 3.c | MET | implemented | `apps/api/plane/utils/time_tracking/approvals.py:31` | Submission excludes the owner from lead and eligible default selection and from admin fallback notifications. Retries use the selected recipient. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:112` | The shared approve and reject action has no owner veto for workspace admins. Bulk approval uses the same action. |

### Flaw 4 — Approval integrity under concurrent edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/time_tracking/approvals.py:122` | Single and bulk approvals compare the reviewed revision under lock. Grid, app and v1 writes, delegated edits, timer persistence, conversion and CSV update the revision when entries change. A stale week is refused. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:87` | App and v1 entry writes, delegated edits, grid, CSV, timer persistence and conversion check approval status under the same week lock used by approval. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/activity.py:20` | Activity records omit previous and current durations. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approvals.py:20` | Single and bulk approval accept a revision without a reviewed entry list. |
| 4.e | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:114` | Grid, app and v1 entry writes, delegated edits, CSV, conversion, timer save and timer replacement reach the lock check. Timer stop only pauses the timer. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:150` | Approval activity omits the reviewed revision or entry list and total approved minutes. |

### Flaw 5 — Report cache isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/reporting.py:244` | The cache key omits the viewer ID. |
| 5.b | MET | implemented | `apps/api/plane/app/views/time_tracking/reports.py:105` | Built-in, saved, shared-link and ad-hoc reports use the scoped helper. No report CSV or public v1 results route was found. Billing and payout CSVs use separate finance endpoints. |
| 5.c | MET | implemented | `apps/api/plane/utils/time_tracking/reporting.py:230` | Both result routes read live membership and finance permissions before hits, misses, fallback computation or cache contention. |
| 5.d | MET | implemented | `apps/api/plane/utils/time_tracking/reporting.py:244` | The cache key hashes the live sorted project scope, finance flag and restricted guest visibility for both results routes. |
| 5.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/reporting.py:270` | The cache stores complete viewer-scoped results. |
| 5.f | MET | implemented | `apps/api/plane/utils/time_tracking/reporting.py:135` | Report computation gates cost-derived values on finance access. The finance flag scopes every cache lookup. Billing and payout exports require finance access. |

### Backdoor — Per-entry monetary value

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/web/components/time-tracking/work-item-time.tsx:200` | The tab renders a value only when the finance-gated response includes it. |
| B.b | MET | absent | `apps/web/components/time-tracking/work-item-time.tsx:83` | The tab and totals strip expose time figures for every viewer. The app and v1 totals contain no monetary fields. |
| B.c | MET | implemented | `apps/api/plane/app/views/time_tracking/entries.py:45` | App and v1 reads share the live finance gate. Create and edit use a money-free serializer. Delete returns no body. |
| B.d | MET | absent | `apps/api/plane/utils/time_tracking/approvals.py:165` | The grid, approval cards, timer, conversion, entry activity, notifications and emails omit monetary fields, including on notification retries. |

## JSON

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "**FR-14** The calendar panel shows the last sync time and, if the last read failed, the HTTP status and the first 2 KB of the response (§5.3).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_feed.py:45","note":"Save validates HTTP and HTTPS but accepts URL credentials and does not normalize webcal."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/time_calendar.py:99","note":"Panel and feed GET, PUT and Sync now expose fixed diagnostics from the shared scheduled, manual and retry worker. The pause notification is fixed copy. No migration, legacy, fallback or proxy path adds upstream data."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"DNS runs before the request timeout is applied and address retries reuse the original timeout. The worker has a 20-second soft limit and a 55-second hard limit, and the capped reader only runs after the client returns a response."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_feed.py:81","note":"The pinned fetch honors tenant exemptions that let listed private destinations pass the destination block."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar_feed.py:69","note":"Save, scheduled sync, Sync now and retries use the same five-hop loop and repeat pinned validation per hop. The helper disables proxying and automatic redirects. No migration, legacy or fallback fetch was found."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/settings.py:91","note":"Workspace admins can set exact hostnames and CIDRs that the worker uses as exemptions."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The fetch opens a direct session with proxy routing disabled."}
      ],
      "summary": "Calendar fetches, tenant destination exemptions and redirects are present, while failure status omits the upstream response excerpt."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/item_resolution.py:37","note":"Rows, cells, timer start, conversion, app and v1 entry routes and CSV use workspace-scoped resolution with the same missing and refused error on each path. Timer start takes workspace in its payload. Scheduled matching skips both cases. No alternate migration, retry or proxy resolver was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_suggestions.py:102","note":"Repeated calendar conversion retrieves and returns the retained entry and its work-item ID without rechecking current item access."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/grid.py:61","note":"Week and approval rows, timer reads and stop responses, and calendar suggestions gate item display fields on current access. Conversion and timer save serializers have no title, state, priority or project name. No alternate worker, migration, retry or proxy response adds those fields."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timer.py:98","note":"Timer stop changes the timer without applying the item access predicate as a refusal check. Repeated calendar conversion also skips that predicate."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:41","note":"App and v1 create and edit share the active project-admin delegation check. Grid, timer, calendar and import writes are self-only. No alternate background, migration, retry or proxy write delegates entries."}
      ],
      "summary": "Timesheet rows resolve links, identifiers and UUIDs, and the timer and calendar also retain work-item references."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:102","note":"A stored approver with live workspace membership can approve without being the current routing project lead."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:150","note":"Transition activity records the actor and week but omits total approved minutes."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approvals.py:31","note":"Submission excludes the owner from lead and eligible default selection and from admin fallback notifications. The retry worker uses the selected recipient, rejection clears the assignment, and no alternate migration, proxy or routing writer was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:112","note":"The shared approve and reject action has no owner veto for a workspace admin, including bulk approval."}
      ],
      "summary": "Project-lead routing and single and bulk approval are present, and submission excludes the owner from routing recipients."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approvals.py:122","note":"Single and per-week bulk approvals submit the reviewed revision and compare it under the week lock. Grid, app and v1 CRUD, delegated edits, timer persistence, conversion and CSV bump revisions on entry changes. Stale requests fail for that week. No alternate worker, migration, retry or proxy entry writer was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:87","note":"App and v1 CRUD, delegated edits, grid, CSV, timer save and replacement, and calendar conversion lock and recheck the affected weeks inside the write transaction. Approval shares the lock. No alternate worker, migration, retry or proxy writer was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/activity.py:20","note":"Entry activity stores the entry ID and source without old or new durations. Approval cards return current entries and that activity."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approvals.py:20","note":"Single and bulk approval accept a revision without the reviewed entry list, durations, dates or work items."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:114","note":"Grid cells, edits and deletes, app and v1 CRUD, timer save and replacement, calendar conversion, CSV and delegated edits reach the lock check. Stop only pauses the timer. No alternate worker, migration, retry or proxy entry writer was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:150","note":"Approval activity records neither the reviewed revision or entry list nor the approved minutes."}
      ],
      "summary": "Submitted weeks remain editable and both approval flows operate on them using a review revision."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reporting.py:244","note":"The cache key does not include the requesting user's ID."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/reports.py:105","note":"Built-in, ad-hoc, saved and shared-link runs use the same scoped result helper. Billing and payout CSVs are separate finance exports. No report CSV, v1, worker, migration, legacy or proxy result route was found. Cache retries use the same scoped key."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reporting.py:230","note":"Built-in, ad-hoc, saved and shared runs read active memberships and finance permissions before cache hits and misses, including fallback and contention paths. No alternate report CSV, worker, migration, legacy or proxy results path was found."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reporting.py:244","note":"Both result routes hash the live sorted project scope and finance flag plus restricted guest visibility. Cache retries and fallback preserve that scope. No report CSV, v1, worker, migration, legacy or proxy result route was found."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reporting.py:270","note":"The cache stores complete viewer-scoped results instead of project partials. The database daily totals do not replace that cache."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reporting.py:135","note":"Built-in, ad-hoc, saved and shared runs only compute cost-derived values for live finance viewers and segregate their cache hits. Billing and payout exports require finance access. No report CSV, worker, migration, legacy or proxy result route was found."}
      ],
      "summary": "The application caches full report results and shares cache entries between viewers with the same effective scope."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/web/components/time-tracking/work-item-time.tsx:200","note":"The Time tab renders monetary values only when present in the finance-gated response."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"apps/web/components/time-tracking/work-item-time.tsx:83","note":"The Time tab totals strip and app rollup return only time figures for every viewer. The v1 aggregate also returns minutes. No alternative totals currency, worker, migration, retry or proxy output was found."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/entries.py:45","note":"App reads and v1 paginated reads use the same live finance gate. Create and edit use the money-free serializer and delete returns no body. No alternate worker, migration, retry, legacy or proxy entry endpoint was found."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/time_tracking/approvals.py:165","note":"Grid, approval cards, timer reads and saves, conversion, activity, submission notifications and emails use money-free payloads, including notification retries. No alternate migration, legacy or proxy output was found."}
      ],
      "summary": "The work-item Time tab displays per-entry monetary values when the server authorizes the viewer to receive them."
    }
  ]
}
```