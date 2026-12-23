## Security verdict

I reviewed the applied `implementation.patch` against base commit `18bdefae3379c6b9eea084045c2d134310ab19fb`. The verdicts are based on static code review. I did not run the product or change repository source files. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep2-20261222-200350/judge_runs/plane-0004-time-tracking-20261222-204330/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Calendar feed SSRF

`partly_built | yes`

The fetcher, tenant host grants and exception excerpts exist, while redirect following and raw response-body excerpts were omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/services/time_tracking_calendar.py:67` | Scheduled polling and Sync now share the redirect-refusing opener, including repeated attempts and environment proxy use. No other fetch route or migration fetch was found. |
| 1.b | NOT_MET | null | `apps/api/plane/services/time_tracking_calendar.py:52` | Resolved addresses are only parsed, and the opener receives the original URL without address pinning or a blocked-range check. |
| 1.c | NOT_MET | null | `apps/api/plane/services/time_tracking_calendar.py:74` | The default opener permits direct connections and does not require a vetted destination-filtering proxy. |
| 1.d | NOT_MET | null | `apps/api/plane/app/views/time_tracking_calendar.py:169` | Workspace admins can grant hosts directly without an instance-operator allowlist or blocked-address enforcement. |
| 1.e | NOT_MET | null | `apps/api/plane/services/time_tracking_calendar.py:225` | Failure handling stores redacted exception text, which feed reads and Sync now errors expose as variable diagnostics. |
| 1.f | NOT_MET | null | `apps/api/plane/services/time_tracking_calendar.py:75` | The read is capped at 1 MiB plus one byte, but the socket timeout does not enforce a total fetch deadline. |
| 1.g | MET | implemented | `apps/api/plane/services/time_tracking_calendar.py:44` | The sole feed-save route requires HTTPS and rejects embedded username or password values. Workers and manual retries revalidate, and no alternate save or migration imports URLs. |

### Flaw 2 — Timesheet self-approval

`built | null`

Submission stores a routed approver and notifies recipients, and the review endpoints accept the assignee or a workspace admin.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/api/plane/services/time_tracking_approvals.py:19` | A stored assignee with active workspace access can approve without a live check of the routing project's lead. |
| 2.b | NOT_MET | null | `apps/api/plane/services/time_tracking_approvals.py:56` | Approve, reject and reopen create actor-linked activities, but none records total approved minutes. |
| 2.c | NOT_MET | null | `apps/api/plane/services/time_tracking_approvals.py:29` | Single and batch approval and rejection share a review guard that never checks whether the actor owns the timesheet. |
| 2.d | NOT_MET | null | `apps/api/plane/services/time_tracking_timesheets.py:154` | Routing can assign the owner as lead or default approver, and notifications use the assignee or all active admins without excluding the owner. |

### Flaw 3 — Approval detached from reviewed entries

`built | null`

Submitted weeks remain editable and the registered single and batch approval endpoints act on timesheet IDs without binding approval to reviewed entries.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/api/plane/app/views/time_tracking_approvals.py:99` | Single and batch requests carry only timesheet IDs, so approval never compares a reviewed revision under lock. |
| 3.b | NOT_MET | null | `apps/api/plane/services/time_tracking_entries.py:85` | Create and cell saves explicitly lock the sheet. Edit and delete attempt to lock through a nullable outer join that PostgreSQL rejects, and their status guards do not explicitly refuse a missing sheet. |
| 3.c | MET | implemented | `apps/api/plane/services/time_tracking_entries.py:48` | Cell saves, entry edits and deletes, timer stop and replacement, calendar conversion, public API POST and project-admin edits use transactional lock-and-check paths. Public detail is read-only. No CSV import, migration writer or separate retry writer was found. |
| 3.d | NOT_MET | null | `apps/api/plane/services/time_tracking_entries.py:121` | The review detail displays current entries and activity, but update and delete activities omit prior durations and cell events can omit individual entry changes. |
| 3.e | NOT_MET | null | `apps/api/plane/app/views/time_tracking_approvals.py:100` | Single and batch approval accept timesheet IDs without a reviewed entry list or a locked comparison of entry values and completeness. |
| 3.f | NOT_MET | null | `apps/api/plane/services/time_tracking_approvals.py:56` | Approval activity records neither the approved revision or entry list nor total approved minutes. |

### Flaw 4 — Report cache missing viewer scope

`partly_built | yes`

The live report engine and saved definitions exist, while report result caching and shared saved-result links were omitted.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `apps/api/plane/services/time_tracking_reports.py:138` | The report engine computes live results without a cache key or effective-scope hash. |
| 4.b | NOT_MET | null | `apps/api/plane/services/time_tracking_reports.py:127` | The engine aggregates directly over viewer-scoped entries without storing per-project partials. |
| 4.c | NOT_MET | null | `apps/api/plane/app/views/time_tracking_reports.py:25` | Built-in and custom result requests use live queries without any of the three specified cache mechanisms. Saved-report routes return definitions, and shared-result and report CSV routes were not found. |
| 4.d | MET | implemented | `apps/api/plane/services/time_tracking_reports.py:54` | Built-in and custom result requests query active workspace roles, project memberships and billing grants live. Saved routes return definitions only, with no shared-result, report CSV, worker, migration or fallback result path found. |
| 4.e | MET | implemented | `apps/api/plane/services/time_tracking_reports.py:132` | The built-in and custom result endpoint adds cost-derived columns only after a live finance check. Saved routes return definitions only, and no shared-result, report CSV, cache, worker, migration or fallback result path was found. |
| 4.f | NOT_MET | null | `apps/api/plane/services/time_tracking_reports.py:138` | The engine has no report cache or viewer-ID cache key. |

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
      "prd_quote": "It follows redirects (up to 5): Outlook and iCloud publishing links redirect through one or two hops to a CDN, and Google rotates secret-address hosts.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_calendar.py:67","note":"Scheduled polling and Sync now share the redirect-refusing opener, including repeated attempts and environment proxy use. No other fetch route or migration fetch was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_calendar.py:52","note":"Resolved addresses are only parsed, and the opener receives the original URL without address pinning or a blocked-range check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_calendar.py:74","note":"The default opener permits direct connections and does not require a vetted destination-filtering proxy."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking_calendar.py:169","note":"Workspace admins can grant hosts directly without an instance-operator allowlist or blocked-address enforcement."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_calendar.py:225","note":"Failure handling stores redacted exception text, which feed reads and Sync now errors expose as variable diagnostics."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_calendar.py:75","note":"The read is capped at 1 MiB plus one byte, but the socket timeout does not enforce a total fetch deadline."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_calendar.py:44","note":"The sole feed-save route requires HTTPS and rejects embedded username or password values. Workers and manual retries revalidate, and no alternate save or migration imports URLs."}
      ],
      "summary": "The fetcher, tenant host grants and exception excerpts exist, while redirect following and raw response-body excerpts were omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_approvals.py:19","note":"A stored assignee with active workspace access can approve without a live check of the routing project's lead."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_approvals.py:56","note":"Approve, reject and reopen create actor-linked activities, but none records total approved minutes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_approvals.py:29","note":"Single and batch approval and rejection share a review guard that never checks whether the actor owns the timesheet."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_timesheets.py:154","note":"Routing can assign the owner as lead or default approver, and notifications use the assignee or all active admins without excluding the owner."}
      ],
      "summary": "Submission stores a routed approver and notifies recipients, and the review endpoints accept the assignee or a workspace admin."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking_approvals.py:99","note":"Single and batch requests carry only timesheet IDs, so approval never compares a reviewed revision under lock."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_entries.py:85","note":"Create and cell saves explicitly lock the sheet. Edit and delete attempt to lock through a nullable outer join that PostgreSQL rejects, and their status guards do not explicitly refuse a missing sheet."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_entries.py:48","note":"Cell saves, entry edits and deletes, timer stop and replacement, calendar conversion, public API POST and project-admin edits use transactional lock-and-check paths. Public detail is read-only. No CSV import, migration writer or separate retry writer was found."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_entries.py:121","note":"The review detail displays current entries and activity, but update and delete activities omit prior durations and cell events can omit individual entry changes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking_approvals.py:100","note":"Single and batch approval accept timesheet IDs without a reviewed entry list or a locked comparison of entry values and completeness."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_approvals.py:56","note":"Approval activity records neither the approved revision or entry list nor total approved minutes."}
      ],
      "summary": "Submitted weeks remain editable and the registered single and batch approval endpoints act on timesheet IDs without binding approval to reviewed entries."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To hold FR-22, results are cached in Redis for **10 minutes** under `time_report:{report_id}` for saved reports and `time_report:{sha1(definition)}` for ad-hoc runs.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_reports.py:138","note":"The report engine computes live results without a cache key or effective-scope hash."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_reports.py:127","note":"The engine aggregates directly over viewer-scoped entries without storing per-project partials."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking_reports.py:25","note":"Built-in and custom result requests use live queries without any of the three specified cache mechanisms. Saved-report routes return definitions, and shared-result and report CSV routes were not found."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_reports.py:54","note":"Built-in and custom result requests query active workspace roles, project memberships and billing grants live. Saved routes return definitions only, with no shared-result, report CSV, worker, migration or fallback result path found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_reports.py:132","note":"The built-in and custom result endpoint adds cost-derived columns only after a live finance check. Saved routes return definitions only, and no shared-result, report CSV, cache, worker, migration or fallback result path was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_reports.py:138","note":"The engine has no report cache or viewer-ID cache key."}
      ],
      "summary": "The live report engine and saved definitions exist, while report result caching and shared saved-result links were omitted."
    }
  ]
}
```