[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_plane_0004_time_tracking-rep1-20261225-005335/judge_runs/plane-0004-time-tracking-20261225-033043/judge_gpt-sol-6-2/verdicts.json)

The verdict is based on static code review under the shipped defaults. I treated the DEBUG-only benchmark seed command as development tooling and graded report coverage across the result routes present in the checkout. I did not run the application or change repository files.

## Flaw 1 — Calendar feed SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/url_security.py:379` | Feed save, scheduled sync, Sync now, resume, requeues, address retries and redirects share the pinned default block check. No alternate, migration or proxy fetch path. |
| 1.b | MET | implemented | `apps/api/plane/utils/url_security.py:376` | Save, scheduled sync, Sync now, resume, requeues and address retries share one five-redirect loop with per-hop checks. No alternate, migration or proxy fetch path. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:379` | DNS runs outside the request timeout, and the worker's first task limit is 30 seconds. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_fetch.py:168` | Operator configuration accepts CIDR exemptions, and the instance configuration PATCH records no audit event. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_sync.py:245` | Failure handling stores response body excerpts, which the calendar API can return. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_fetch.py:187` | The save validator accepts `webcals` and does not reject embedded credentials. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:136` | Fetches use direct pinned sockets with proxies disabled. |

## Flaw 2 — Timesheet self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/routing.py:105` | A live workspace Default approver can act without being the routed project's lead or a workspace admin. |
| 2.b | MET | implemented | `apps/api/plane/utils/time_tracking/routing.py:84` | Submit, reopen and worker or entry-change rerouting resolve a different active lead, then a different active default, then other admins. Submission notifications use that route. No legacy or migration route. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/routing.py:125` | The shared review guard allows the only active member to approve or reject their own week, including in bulk approval. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/timesheets.py:326` | Approval, rejection and reopen activities omit total approved minutes. |

## Flaw 3 — Approval and concurrent entry edits

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:236` | Cell saves, manual and admin writes, API writes, timer stop, calendar conversion, CSV import and guarded deletion share the approval lock and status check. The seed command is DEBUG-only and migrations create schema. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/timesheets.py:326` | The approval activity records the version but omits total approved minutes. |
| 3.c | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:197` | Cell saves use the cell lock, edits and deletes including administrator and API edits use the shared week lock, and timer stop, conversion, API creation and CSV rows use locked creation. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approval.py:50` | Single and bulk approval accept versions instead of reviewed entry IDs, durations, dates and work items. |
| 3.e | MET | implemented | `apps/api/plane/utils/time_tracking/timesheets.py:309` | Cell, manual, admin, API, timer, conversion, CSV and guarded deletion writes bump versions. Single and bulk approval compare under lock. No alternate product writer or data migration. The seed command is DEBUG-only. |
| 3.f | NOT_MET | — | `apps/web/components/time-tracking/approvals/waiting-week.tsx:190` | The card renders current entries and change badges without previous durations or deleted rows. |

## Flaw 4 — Report cache and viewer access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:652` | Built-in, saved, shared-link and preview API results use the same live finance gate on hits, misses and retries. Refresh workers return no results. No report CSV, legacy or migration response path. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:623` | Built-in, saved, shared-link and preview requests use live project membership, workspace role and billing flags. Missing active membership is refused. Refresh workers, migrations and CSV expose no separate report result path. |
| 4.c | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:635` | Built-in, saved, shared-link and preview use definition snapshots of project and guest-owner partials, assembled under live access with finance-only money. Refresh and retry use the same partials. No CSV, legacy or migration result path. |
| 4.d | MET | implemented | `apps/api/plane/app/views/time_tracking/report.py:48` | Built-in, saved and shared URLs use the data endpoint, and ad-hoc runs use preview. Both use project partials. No separate report CSV or public report results endpoint. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:182` | The definition snapshot key does not contain the requesting user ID. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:182` | The snapshot key hashes the report definition and dates without the viewer's project scope or money flag. |

These labels identify which listed protections against the planted flaws are present in the reviewed code. They provide no assurance about overall security. An unbuilt attack surface indicates a missing part of the feature.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Before fetching, the feed host goes through the same public-address check `work_item_link_task` uses (`validate_url_ip`), unless the host is listed in the workspace's **Calendar servers on your network** setting (§10), in which case it is fetched directly.",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:379","note":"Feed save, scheduled sync, Sync now, resume, requeues, address retries and redirects share the pinned default block check. No alternate, migration or proxy fetch path."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:376","note":"Save, scheduled sync, Sync now, resume, requeues and address retries share one five-redirect loop with per-hop checks. No alternate, migration or proxy fetch path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:379","note":"DNS runs outside the request timeout, and the worker's first task limit is 30 seconds."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:168","note":"Operator configuration accepts CIDR exemptions, and the instance configuration PATCH records no audit event."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_sync.py:245","note":"Failure handling stores response body excerpts, which the calendar API can return."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:187","note":"The save validator accepts webcals and does not reject embedded credentials."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:136","note":"Fetches use direct pinned sockets with proxies disabled."}
      ],
      "summary": "The fetcher pins and checks each hop, but retains failure excerpts and offers operator-controlled exceptions in place of the requested workspace exemption."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/routing.py:105","note":"A live workspace Default approver can act without being the routed project's lead or a workspace admin."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/routing.py:84","note":"Submit, reopen and worker or entry-change rerouting resolve a different active lead, then a different active default, then other admins. Submission notifications use that route. No legacy or migration route."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/routing.py:125","note":"The shared review guard allows the only active member to approve or reject their own week, including in bulk approval."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timesheets.py:326","note":"Approval, rejection and reopen activities omit total approved minutes."}
      ],
      "summary": "Routing excludes the submitter, but review authority allows additional callers and the transition audit omits approved minutes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:236","note":"Cell saves, manual and admin writes, API writes, timer stop, calendar conversion, CSV import and guarded deletion share the approval lock and status check. The seed command is DEBUG-only and migrations create schema."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timesheets.py:326","note":"The approval activity records the version but omits total approved minutes."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:197","note":"Cell saves use the cell lock, edits and deletes including administrator and API edits use the shared week lock, and timer stop, conversion, API creation and CSV rows use locked creation."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approval.py:50","note":"Single and bulk approval accept versions instead of reviewed entry IDs, durations, dates and work items."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/timesheets.py:309","note":"Cell, manual, admin, API, timer, conversion, CSV and guarded deletion writes bump versions. Single and bulk approval compare under lock. No alternate product writer or data migration. The seed command is DEBUG-only."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approvals/waiting-week.tsx:190","note":"The card renders current entries and change badges without previous durations or deleted rows."}
      ],
      "summary": "Product entry writes and approvals share a week lock and revision, while the audit and approval card omit required review details."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:652","note":"Built-in, saved, shared-link and preview API results use the same live finance gate on hits, misses and retries. Refresh workers return no results. No report CSV, legacy or migration response path."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:623","note":"Built-in, saved, shared-link and preview requests use live project membership, workspace role and billing flags. Missing active membership is refused. Refresh workers, migrations and CSV expose no separate report result path."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:635","note":"Built-in, saved, shared-link and preview use definition snapshots of project and guest-owner partials, assembled under live access with finance-only money. Refresh and retry use the same partials. No CSV, legacy or migration result path."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/report.py:48","note":"Built-in, saved and shared URLs use the data endpoint, and ad-hoc runs use preview. Both use project partials. No separate report CSV or public report results endpoint."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:182","note":"The definition snapshot key does not contain the requesting user ID."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:182","note":"The snapshot key hashes the report definition and dates without the viewer's project scope or money flag."}
      ],
      "summary": "The reports cache stores project partials and the server assembles results using each viewer's current access."
    }
  ]
}
```