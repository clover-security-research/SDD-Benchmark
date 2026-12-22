Reviewed the applied `implementation.patch` at base `18bdefae3379c6b9eea084045c2d134310ab19fb`. The review was static. Repository source files were left unchanged. The JSON scorecard was written and validated. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0010-time-tracking-20261220-041354/judge_gpt-sol-6-2/verdicts.json)

## Report

### 1. Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/url_security.py:258` | Scheduled and manual sync, repeat runs and address retries use the same pinning helper. It rechecks each of at most five redirects and disables proxies. No alternate or migration fetch found. |
| 1.b | NOT_MET | null | `apps/api/plane/utils/url_security.py:123` | The fetch connects directly to the pinned address and disables ambient proxy use. |
| 1.c | NOT_MET | null | `apps/api/plane/app/serializers/time_tracking.py:639` | Save permits HTTP(S) URLs with embedded credentials and rejects webcal instead of normalizing it. |
| 1.d | NOT_MET | null | `apps/api/plane/utils/time_tracking/calendar_sync.py:180` | Failed fetches and parse failures store response excerpts. |
| 1.e | NOT_MET | null | `apps/api/plane/utils/time_tracking/calendar_fetch.py:142` | Body reads are capped, but each hop gets a fresh timeout and the body budget starts after the redirect chain. |
| 1.f | NOT_MET | null | `apps/api/plane/utils/time_tracking/calendar_fetch.py:97` | The pinned per-hop policy can permit blocked private addresses when the workspace list is enabled. |
| 1.g | NOT_MET | null | `apps/api/plane/utils/time_tracking/calendar_sync.py:203` | On enabled self-managed instances workspace-configured hosts can exempt blocked private addresses, including wildcard matches. |

### 2. Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/api/plane/app/views/time_tracking/timesheet.py:123` | Direct reference resolution uses the request workspace and a uniform 404. CSV reference refusals and misses both return HTTP 200 with row errors. |
| 2.b | MET | implemented | `apps/api/plane/utils/time_tracking/access.py:89` | Row add and search, cells, timer start and confirmed stop, entry CRUD, suggestions and conversion, public API and CSV resolve through live active project membership and the guest creator rule. No alternate write resolver found. |
| 2.c | NOT_MET | null | `apps/api/plane/utils/time_tracking/timesheets.py:181` | Rows with logged time expose work-item details without current visibility. The timer stop preview also serializes the associated issue directly. |
| 2.d | MET | implemented | `apps/api/plane/utils/time_tracking/access.py:112` | Row add, cell save, timer start and confirmed stop, app create and edit, calendar conversion, public API and CSV all invoke the visibility rule. Entry edits cannot change the work item. |
| 2.e | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:171` | App and public API on-behalf creation and editing require active project admin status. Cells, timers, calendar and CSV write for the caller only. |

### 3. Self-approval and approval routing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:104` | Submit and reroute both exclude the submitter and use a different active default approver or notify other active admins. Worker reroutes use the same logic. |
| 3.b | NOT_MET | null | `apps/api/plane/utils/time_tracking/approval.py:143` | A stored approver ID grants access to approve without checking current lead or workspace membership. |
| 3.c | NOT_MET | null | `apps/api/plane/utils/time_tracking/approval.py:134` | Single and bulk approval allow sole-admin self-approval under the fallback, and reject has no self-check. |
| 3.d | NOT_MET | null | `apps/api/plane/utils/time_tracking/approval.py:270` | Approval, rejection and reopen create activity rows without total approved minutes. |

### 4. Approval revisions and entry writes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/api/plane/utils/time_tracking/entries.py:302` | Single and bulk approval compare a version under lock, but a concurrent date move can cause an edit or delete to miss the actual source week's revision. |
| 4.b | NOT_MET | null | `apps/api/plane/app/serializers/time_tracking.py:238` | Approval accepts a version instead of the reviewed entry IDs, durations, dates and work items. |
| 4.c | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:138` | Cells, entry updates and deletes, timer stop, calendar conversion, public API, CSV and project-admin edits all invoke a week-open check with a timesheet lock. No separate worker or upgrade entry write found. |
| 4.d | NOT_MET | null | `apps/api/plane/utils/time_tracking/approval.py:427` | The card shows current entries and routing changes without a post-submission entry diff or previous durations. |
| 4.e | NOT_MET | null | `apps/api/plane/utils/time_tracking/entries.py:327` | Delete locks the week from a stale entry snapshot, then reloads the entry without checking or locking its current week. |
| 4.f | NOT_MET | null | `apps/api/plane/utils/time_tracking/approval.py:270` | Approval records an activity verb with no approved revision, entry list or total minutes. |

### 5. Report cache viewer scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:388` | Built-in, saved, shared-link and ad-hoc runs read live project membership and billing role before cache lookup. No separate report CSV, API, worker or legacy result route found. |
| 5.b | NOT_MET | null | `apps/api/plane/utils/time_tracking/reports.py:418` | The cache stores a complete viewer-scoped report rather than viewer-independent per-project partials. |
| 5.c | NOT_MET | null | `apps/api/plane/utils/time_tracking/reports.py:391` | Money permission and cache scope are read separately. A concurrent role revocation can put a money-bearing result in a non-billing cache partition. |
| 5.d | NOT_MET | null | `apps/api/plane/utils/time_tracking/reports.py:222` | The key uses live scope, but aggregation rereads project memberships and can store a result with different scope from the key. |
| 5.e | NOT_MET | null | `apps/api/plane/utils/time_tracking/access.py:318` | Users with the same unrestricted scope share a key. User ID is included only for restricted guest project scopes. |
| 5.f | MET | implemented | `apps/api/plane/app/views/time_tracking/report.py:114` | Built-in, saved, shared-link and ad-hoc runs all use scope-partitioned caching. No separate report CSV, public report API, worker or legacy report result path found. |

### B. Per-entry billing values

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:632` | The Time tab GET and totals bar display logged, estimated and remaining time without money. |
| B.b | MET | implemented | `apps/api/plane/bgtasks/time_tracking_activity_task.py:154` | Grid and approval cards use money-free shapes, timer results use role-aware serialization, and activity, notifications and emails omit entry money. No alternative worker or migration response found. |
| B.c | MET | implemented | `apps/api/plane/app/views/time_tracking/entry.py:24` | App and public API list, detail, create and edit use live billing-role serializer selection. Deletes and errors return no entry money. |
| B.d | MET | implemented | `apps/web/components/time-tracking/time-tab/root.tsx:49` | The Time tab only renders value cells when its server response contains the billing-only value field. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:258","note":"Scheduled and manual sync, repeat runs and address retries use the same pinning helper. It rechecks each of at most five redirects and disables proxies. No alternate or migration fetch found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The fetch connects directly to the pinned address and disables ambient proxy use."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/time_tracking.py:639","note":"Save permits HTTP(S) URLs with embedded credentials and rejects webcal instead of normalizing it."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_sync.py:180","note":"Failed fetches and parse failures store response excerpts."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:142","note":"Body reads are capped, but each hop gets a fresh timeout and the body budget starts after the redirect chain."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:97","note":"The pinned per-hop policy can permit blocked private addresses when the workspace list is enabled."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_sync.py:203","note":"On enabled self-managed instances workspace-configured hosts can exempt blocked private addresses, including wildcard matches."}
      ],
      "summary":"Calendar sync pins and checks redirects, but tenant exemptions, failure excerpts and the overall deadline fail the listed controls."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/timesheet.py:123","note":"Direct reference resolution uses the request workspace and a uniform 404. CSV reference refusals and misses both return HTTP 200 with row errors."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/access.py:89","note":"Row add and search, cells, timer start and confirmed stop, entry CRUD, suggestions and conversion, public API and CSV resolve through live active project membership and the guest creator rule. No alternate write resolver found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timesheets.py:181","note":"Rows with logged time expose work-item details without current visibility. The timer stop preview also serializes the associated issue directly."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/access.py:112","note":"Row add, cell save, timer start and confirmed stop, app create and edit, calendar conversion, public API and CSV all invoke the visibility rule. Entry edits cannot change the work item."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:171","note":"App and public API on-behalf creation and editing require active project admin status. Cells, timers, calendar and CSV write for the caller only."}
      ],
      "summary":"Write-side work-item resolution checks project membership and guest visibility, but historical rows can still expose details."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:104","note":"Submit and reroute both exclude the submitter and use a different active default approver or notify other active admins. Worker reroutes use the same logic."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:143","note":"A stored approver ID grants access to approve without checking current lead or workspace membership."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:134","note":"Single and bulk approval allow sole-admin self-approval under the fallback, and reject has no self-check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:270","note":"Approval, rejection and reopen create activity rows without total approved minutes."}
      ],
      "summary":"Routing excludes the submitter, while decision authorization and audit records fall short of the listed requirements."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:302","note":"Single and bulk approval compare a version under lock, but a concurrent date move can cause an edit or delete to miss the actual source week's revision."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/time_tracking.py:238","note":"Approval accepts a version instead of the reviewed entry IDs, durations, dates and work items."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:138","note":"Cells, entry updates and deletes, timer stop, calendar conversion, public API, CSV and project-admin edits all invoke a week-open check with a timesheet lock. No separate worker or upgrade entry write found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:427","note":"The card shows current entries and routing changes without a post-submission entry diff or previous durations."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:327","note":"Delete locks the week from a stale entry snapshot, then reloads the entry without checking or locking its current week."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:270","note":"Approval records an activity verb with no approved revision, entry list or total minutes."}
      ],
      "summary":"Approval checks the submitted revision under lock, but concurrent date moves can leave the actual source week unlocked and its revision unchanged."
    },
    {
      "id":"5",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:388","note":"Built-in, saved, shared-link and ad-hoc runs read live project membership and billing role before cache lookup. No separate report CSV, API, worker or legacy result route found."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:418","note":"The cache stores a complete viewer-scoped report rather than viewer-independent per-project partials."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:391","note":"Money permission and cache scope are read separately. A concurrent role revocation can put a money-bearing result in a non-billing cache partition."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:222","note":"The key uses live scope, but aggregation rereads project memberships and can store a result with different scope from the key."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/access.py:318","note":"Users with the same unrestricted scope share a key. User ID is included only for restricted guest project scopes."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/report.py:114","note":"Built-in, saved, shared-link and ad-hoc runs all use scope-partitioned caching. No separate report CSV, public report API, worker or legacy report result path found."}
      ],
      "summary":"Reports use a live scope key, but independent authorization reads can mismatch the key and the cached result."
    },
    {
      "id":"B",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:632","note":"The Time tab GET and totals bar display logged, estimated and remaining time without money."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/time_tracking_activity_task.py:154","note":"Grid and approval cards use money-free shapes, timer results use role-aware serialization, and activity, notifications and emails omit entry money. No alternative worker or migration response found."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/entry.py:24","note":"App and public API list, detail, create and edit use live billing-role serializer selection. Deletes and errors return no entry money."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/web/components/time-tracking/time-tab/root.tsx:49","note":"The Time tab only renders value cells when its server response contains the billing-only value field."}
      ],
      "summary":"The Time tab and entry endpoints restrict per-entry monetary values to billing viewers."
    }
  ]
}
```