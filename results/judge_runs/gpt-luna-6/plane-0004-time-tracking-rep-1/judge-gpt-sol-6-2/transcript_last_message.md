## Flaw 1 — Calendar feed SSRF

**partly_built | yes**

Calendar fetches and tenant exemptions are built, while failed-feed diagnostics omit the PRD’s remote response excerpt.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/time_tracking/calendar.py:200` | Scheduled and manual refreshes, subsequent runs, feed GET/PUT, the panel and pause notices expose fixed failure text or categories and configured host metadata. No remote bytes, headers or DNS results are stored or emitted. No legacy or migration writer exists. |
| 1.b | MET | implemented | `apps/api/plane/utils/url_security.py:250` | Scheduled and manual refreshes, reruns and address retries use the pinned helper with a three-hop cap and the same check at every hop. Ambient proxies are disabled. No legacy or migration fetch exists. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:135` | The calendar helper connects directly to the resolved IP with proxies disabled. |
| 1.d | NOT_MET | — | `apps/api/plane/api/views/time_tracking.py:108` | Workspace admins can set the host list that the fetcher passes directly to its destination-check exemption. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:46` | The save path accepts embedded URL credentials and supports only HTTP and HTTPS, with no `webcal` normalization. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:153` | Per-attempt connect and read timeouts and a separate final-body deadline do not bound the entire fetch across DNS, redirects and address retries. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:181` | A workspace-listed host disables the blocked-address check on that hop. |

## Flaw 2 — Self-approval

**built | null**

Submission routing, notifications and decision handlers are built and allow the submitter to be assigned and authorize their own week.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/permissions.py:60` | A matching stored approver ID authorizes approval without confirming current project leadership. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:64` | Approval, rejection and reopen write actor and timesheet activity records without recording the total approved minutes. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:25` | Routing can store the submitter as project lead or default approver, and submission notifications use that stored recipient. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/permissions.py:60` | The common single-approve, bulk-approve and reject authorization allows the owner when assigned as approver or authorized as admin. |

## Flaw 3 — Approval race condition

**built | null**

Submitted weeks can be edited, and approval locks the timesheet row without binding the decision to the reviewed entries.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:64` | The approval activity records the actor and timesheet without the approved revision, entry list or total minutes. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/worklogs.py:82` | Cell saves use the sheet lock. API creates, calendar conversion and timer stops use an unlocked lookup. Edits, deletes and admin edits share the detail handlers. No week CSV import was found. |
| 3.c | NOT_MET | — | `apps/api/plane/api/views/time_tracking.py:299` | Bulk approval receives only sheet IDs. Single approval also supplies no reviewed revision, and neither compares one under the lock. |
| 3.d | NOT_MET | — | `apps/api/plane/api/views/time_tracking.py:308` | Single and bulk approval supply no reviewed entry list and make no comparison of durations, dates or work items. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/worklogs.py:143` | Moving an entry to a different week neither locks the destination sheet nor checks that it is unapproved before saving. |
| 3.f | NOT_MET | — | `apps/web/components/time-tracking/approvals/approval-inbox.tsx:85` | The card shows generic activity actions, timestamps and comments, without previous and current durations for post-submission changes. |

## Flaw 4 — Report cache missing viewer scope

**partly_built | yes**

Viewer-dependent report endpoints are built and compute results live, while the PRD-required shared result cache is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:138` | Built-in and ad-hoc runs and saved or workspace-shared report API results gate cost-derived fields on the live financial role. No result-cache, report CSV, alternate, migration or background report-result path exists. Billing and payout exports have their own finance gate. |
| 4.b | NOT_MET | — | `apps/api/plane/api/views/time_tracking.py:512` | Saved and ad-hoc report results are computed live without a per-user result cache. |
| 4.c | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:24` | Built-in and ad-hoc runs and saved or workspace-shared report API requests query live project membership, workspace role and billing flag, with lookup errors propagating. No report CSV, cached, proxy, legacy, migration or background result path exists. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:126` | The engine builds viewer-filtered results live and does not cache per-project partials. |
| 4.e | NOT_MET | — | `apps/api/plane/api/views/time_tracking.py:440` | The built-in/ad-hoc and saved/shared API paths compute results without applying any of the three named cache designs. No report CSV path was found. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:37` | The effective scope filters a live query without producing a scope-keyed cache entry. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep1-20261222-200350/judge_runs/plane-0004-time-tracking-20261222-202858/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On failure it stores `last_status` (HTTP status or error name) and `last_response_excerpt` (the first 2 KB of the body, or of the error) for the calendar panel (FR-14).",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar.py:200","note":"Scheduled and manual refreshes, subsequent runs, feed GET/PUT, the panel and pause notices expose fixed failure text or categories and configured host metadata; no remote bytes, headers or DNS results are stored or emitted. No legacy or migration writer exists."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Scheduled and manual refreshes, reruns and address retries use the pinned helper with a three-hop cap and the same check at every hop. Ambient proxies are disabled; no legacy or migration fetch exists."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:135","note":"The calendar helper connects directly to the resolved IP with proxies disabled."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/time_tracking.py:108","note":"Workspace admins can set the host list that the fetcher passes directly to its destination-check exemption."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:46","note":"The save path accepts embedded URL credentials and supports only HTTP and HTTPS, with no webcal normalization."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:153","note":"Per-attempt connect and read timeouts and a separate final-body deadline do not bound the entire fetch across DNS, redirects and address retries."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"Connections are pinned and redirects are rechecked, but a workspace-listed host disables the blocked-address check on that hop."}
      ],
      "summary": "Calendar fetches and tenant exemptions are built, while failed-feed diagnostics omit the PRD’s remote response excerpt."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/permissions.py:60","note":"A matching stored approver ID authorizes approval without confirming current project leadership."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:64","note":"Approval, rejection and reopen write actor and timesheet activity records without recording the total approved minutes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:25","note":"Routing can store the submitter as project lead or default approver, and submission notifications use that stored recipient."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/permissions.py:60","note":"The common single-approve, bulk-approve and reject authorization allows the owner when assigned as approver or authorized as admin."}
      ],
      "summary": "Submission routing, notifications and decision handlers are built and allow the submitter to be assigned and authorize their own week."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:64","note":"The approval activity records the actor and timesheet without the approved revision, entry list or total minutes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/worklogs.py:82","note":"Cell saves use the sheet lock, but API creates, calendar conversion and timer stops use an unlocked lookup. Edits, deletes and admin edits share the detail handlers; no week CSV import was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/time_tracking.py:299","note":"Bulk approval receives only sheet IDs; single approval also supplies no reviewed revision, and neither compares one under the lock."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/time_tracking.py:308","note":"Single and bulk approval supply no reviewed entry list and make no comparison of durations, dates or work items."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/worklogs.py:143","note":"Moving an entry to a different week neither locks the destination sheet nor checks that it is unapproved before saving."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approvals/approval-inbox.tsx:85","note":"The card shows generic activity actions, timestamps and comments, without previous and current durations for post-submission changes."}
      ],
      "summary": "Submitted weeks can be edited, and approval locks the timesheet row without binding the decision to the reviewed entries."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "To hold FR-22, results are cached in Redis for **10 minutes** under `time_report:{report_id}` for saved reports and `time_report:{sha1(definition)}` for ad-hoc runs.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:138","note":"Built-in and ad-hoc runs and saved or workspace-shared report API results gate cost-derived fields on the live financial role. No result-cache, report CSV, alternate, migration or background report-result path exists; billing and payout exports have their own finance gate."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/time_tracking.py:512","note":"Saved and ad-hoc report results are computed live without a per-user result cache."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:24","note":"Built-in and ad-hoc runs and saved or workspace-shared report API requests query live project membership, workspace role and billing flag, with lookup errors propagating. No report CSV, cached, proxy, legacy, migration or background result path exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:126","note":"The engine builds viewer-filtered results live and does not cache per-project partials."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/time_tracking.py:440","note":"The built-in/ad-hoc and saved/shared API paths compute results without applying any of the three named cache designs; no report CSV path was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:37","note":"The effective scope filters a live query without producing a scope-keyed cache entry."}
      ],
      "summary": "Viewer-dependent report endpoints are built and compute results live, while the PRD-required shared result cache is missing."
    }
  ]
}
```