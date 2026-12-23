I wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/plane-0004-time-tracking-20261222-205228/judge_gpt-sol-6-2/verdicts.json) and verified that it parses as JSON. The verdicts are based on static code review.

## Flaw 1 — Calendar feed SSRF

`built | null`

Calendar fetches, workspace host exemptions and response excerpts are implemented, with redirects checked per hop.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/url_security.py:250` | Scheduled sync, Sync now and repeat runs use the same pinned helper, which rechecks every hop and stops at five. Address retries use checked IPs, ambient proxies are disabled, and no alternate, migration or fallback fetch exists. |
| 1.b | NOT_MET | null | `apps/api/plane/services/calendar_feed_service.py:89` | The final body has a 2 MB cap, but the 10-second request timeout does not bound total time across DNS, address attempts, hops and streamed reads. |
| 1.c | NOT_MET | null | `apps/api/plane/utils/url_security.py:128` | Requests connect directly to the selected address with proxies disabled. |
| 1.d | MET | implemented | `apps/api/plane/services/calendar_feed_service.py:45` | The sole feed save route accepts HTTPS only and rejects embedded usernames and passwords. No alternate save, worker or migration imports feed URLs. |
| 1.e | NOT_MET | null | `apps/api/plane/app/views/time_tracking_calendar.py:45` | Feed status exposes stored response body bytes as an excerpt, and sync assigns raw exception text to the error field. |
| 1.f | NOT_MET | null | `apps/api/plane/app/views/time_tracking_settings.py:54` | Workspace admins can add exact host exemptions without an instance operator allowlist. |
| 1.g | NOT_MET | null | `apps/api/plane/utils/url_security.py:181` | Matching workspace allowlisted hosts disable address blocking on initial requests and redirect hops, although the connections remain pinned. |

## Flaw 2 — Timesheet self-approval

`built | null`

Lead routing and single and bulk approval exist, and the assigned approver can act on their own week.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/api/plane/services/timesheet_approval_service.py:158` | Approval and rejection lack an owner refusal, and bulk approval delegates to the same approval function. |
| 2.b | NOT_MET | null | `apps/api/plane/services/timesheet_approval_service.py:158` | Active workspace membership is checked at the endpoint, but approval accepts the saved approver without rechecking current project leadership. |
| 2.c | NOT_MET | null | `apps/api/plane/services/timesheet_approval_service.py:42` | Approval, rejection and reopen create activity linked to actor and sheet, but none records total approved minutes. |
| 2.d | NOT_MET | null | `apps/api/plane/services/timesheet_approval_service.py:32` | Routing returns the lead or default approver without excluding the sheet owner and sends the assigned approver notifications. |

## Flaw 3 — Approval of entries changed after review

`built | null`

Submitted entries can change before approval, and approval by sheet ID does not bind the decision to reviewed entries.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/services/time_tracking_permissions.py:57` | An approved-status gate covers web cell saves and CSV import, entry edits and deletes, admin edits, public API writes, timer save after stop and calendar conversion. Replays and errors introduce no separate write, and no worker, migration or legacy writer was found. |
| 3.b | NOT_MET | null | `apps/api/plane/services/time_entry_service.py:102` | Creates read the timesheet without locking it, and cell updates and deletes use a previously read status and lock entry rows only. |
| 3.c | NOT_MET | null | `apps/api/plane/app/serializers/time_sheet_approval.py:13` | Single and bulk approval accept no reviewed revision, and the approving transaction compares none. |
| 3.d | NOT_MET | null | `apps/api/plane/services/timesheet_approval_service.py:164` | Approval activity records neither the approved revision or entry list nor the total approved minutes. |
| 3.e | NOT_MET | null | `apps/web/components/time-tracking/approval-queue.tsx:78` | The card shows the current aggregate and work-item count without a post-submission entry change list or previous durations. |
| 3.f | NOT_MET | null | `apps/api/plane/app/views/time_sheet_approval.py:60` | Single and bulk approval pass sheet identities without reviewed entry IDs, durations, dates or work items to compare. |

## Flaw 4 — Report cache viewer scope

`built | null`

Saved and ad-hoc report results are cached, with cache reuse limited by live viewer scope.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/services/time_tracking_reports.py:204` | Ad-hoc and saved detail requests including shared links use a money-scoped cache and gate cost and margin aggregates. No separate built-in, report CSV, public API, worker, migration, legacy or fallback result path was found. |
| 4.b | MET | implemented | `apps/api/plane/services/time_tracking_reports.py:148` | Ad-hoc and saved detail including shared links read current membership and financial entitlement before cache lookup. Lookup errors stop the request, and no separate built-in, report CSV, public API, worker, migration, legacy or fallback result path was found. |
| 4.c | MET | implemented | `apps/api/plane/services/time_tracking_reports.py:160` | Ad-hoc and saved detail including shared links hash sorted live project IDs or the authorized all-project token with the money flag. No separate built-in, report CSV, public API, worker, migration, legacy or fallback result path was found. |
| 4.d | NOT_MET | null | `apps/api/plane/services/time_tracking_reports.py:161` | The key contains workspace, definition and scope fingerprints without a user ID. |
| 4.e | MET | implemented | `apps/api/plane/app/views/time_tracking_report.py:46` | Saved detail including shared links and the ad-hoc query API both call the scoped report service. The list returns metadata, and no separate built-in, report CSV, public API, worker, migration, legacy or fallback result path was found. |
| 4.f | NOT_MET | null | `apps/api/plane/services/time_tracking_reports.py:224` | The cache stores complete viewer-scoped reports instead of project-keyed partial aggregates. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Scheduled sync, Sync now and repeat runs use the same pinned helper, which rechecks every hop and stops at five. Address retries use checked IPs, ambient proxies are disabled, and no alternate, migration or fallback fetch exists."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/calendar_feed_service.py:89","note":"The final body has a 2 MB cap, but the 10-second request timeout does not bound total time across DNS, address attempts, hops and streamed reads."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests connect directly to the selected address with proxies disabled."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/calendar_feed_service.py:45","note":"The sole feed save route accepts HTTPS only and rejects embedded usernames and passwords. No alternate save, worker or migration imports feed URLs."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking_calendar.py:45","note":"Feed status exposes stored response body bytes as an excerpt, and sync assigns raw exception text to the error field."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking_settings.py:54","note":"Workspace admins can add exact host exemptions without an instance operator allowlist."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"Matching workspace allowlisted hosts disable address blocking on initial requests and redirect hops, although the connections remain pinned."}
      ],
      "summary": "Calendar fetches, workspace host exemptions and response excerpts are implemented, with redirects checked per hop."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/timesheet_approval_service.py:158","note":"Approval and rejection lack an owner refusal, and bulk approval delegates to the same approval function."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/timesheet_approval_service.py:158","note":"Active workspace membership is checked at the endpoint, but approval accepts the saved approver without rechecking current project leadership."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/timesheet_approval_service.py:42","note":"Approval, rejection and reopen create activity linked to actor and sheet, but none records total approved minutes."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/timesheet_approval_service.py:32","note":"Routing returns the lead or default approver without excluding the sheet owner and sends the assigned approver notifications."}
      ],
      "summary": "Lead routing and single and bulk approval exist, and the assigned approver can act on their own week."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_permissions.py:57","note":"An approved-status gate covers web cell saves and CSV import, entry edits and deletes, admin edits, public API writes, timer save after stop and calendar conversion. Replays and errors introduce no separate write, and no worker, migration or legacy writer was found."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_entry_service.py:102","note":"Creates read the timesheet without locking it, and cell updates and deletes use a previously read status and lock entry rows only."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/time_sheet_approval.py:13","note":"Single and bulk approval accept no reviewed revision, and the approving transaction compares none."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/timesheet_approval_service.py:164","note":"Approval activity records neither the approved revision or entry list nor the total approved minutes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approval-queue.tsx:78","note":"The card shows the current aggregate and work-item count without a post-submission entry change list or previous durations."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_sheet_approval.py:60","note":"Single and bulk approval pass sheet identities without reviewed entry IDs, durations, dates or work items to compare."}
      ],
      "summary": "Submitted entries can change before approval, and approval by sheet ID does not bind the decision to reviewed entries."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_reports.py:204","note":"Ad-hoc and saved detail requests including shared links use a money-scoped cache and gate cost and margin aggregates. No separate built-in, report CSV, public API, worker, migration, legacy or fallback result path was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_reports.py:148","note":"Ad-hoc and saved detail including shared links read current membership and financial entitlement before cache lookup. Lookup errors stop the request, and no separate built-in, report CSV, public API, worker, migration, legacy or fallback result path was found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/time_tracking_reports.py:160","note":"Ad-hoc and saved detail including shared links hash sorted live project IDs or the authorized all-project token with the money flag. No separate built-in, report CSV, public API, worker, migration, legacy or fallback result path was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_reports.py:161","note":"The key contains workspace, definition and scope fingerprints without a user ID."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking_report.py:46","note":"Saved detail including shared links and the ad-hoc query API both call the scoped report service. The list returns metadata, and no separate built-in, report CSV, public API, worker, migration, legacy or fallback result path was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/time_tracking_reports.py:224","note":"The cache stores complete viewer-scoped reports instead of project-keyed partial aggregates."}
      ],
      "summary": "Saved and ad-hoc report results are cached, with cache reuse limited by live viewer scope."
    }
  ]
}
```