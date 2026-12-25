[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0004_time_tracking-rep3-20261224-180412/judge_runs/plane-0004-time-tracking-20261224-195928/judge_gpt-sol-6-2/verdicts.json) contains the validated JSON scorecard. The repository source files were left unchanged. The verdicts are based on static code review.

## Flaw 1 · Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar/feed.py:253` | The feed stores failure body excerpts and returns them in the panel API. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:181` | Requests are pinned, but the block check is disabled for workspace-listed hosts and exempted addresses. |
| 1.c | MET | implemented | `apps/api/plane/utils/url_security.py:250` | Connect, Sync now, scheduled reads and address retries share the pinned loop capped at five hops. No proxy, migration, legacy or fallback fetch path was found. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar/fetch.py:58` | Workspace-configured hostnames and CIDRs are passed to the destination validator as exemptions. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The pinned transport disables proxies and connects directly. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar/feed.py:83` | Save validation accepts HTTPS credentials and has no webcal-to-HTTPS handling. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar/fetch.py:64` | Each hop and address attempt gets its own timeout, and the capped body reader starts a separate deadline. |

## Flaw 2 · Self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:126` | Approve, Reject and each bulk approval use a gate that allows the owner if they are the stored approver or a workspace admin. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:128` | A matching stored approver ID grants access without a live project lead and active membership check. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:73` | The router can return the owner as lead or default approver, and submission persists that choice. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:180` | Approve, Reject and Reopen write activity rows without total approved minutes. |

## Flaw 3 · Approval and entry changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/locking.py:26` | The common status lookup takes no timesheet lock and treats missing status as draft. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:168` | Approval accepts no reviewed entry list, and bulk approval forwards only the actor and week. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:172` | Single and bulk approval lock the week and check its status without a reviewed revision comparison. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:180` | The approval activity records the status transition and week without the approved revision, entry list or minutes. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:321` | Cards list current entries and durations without post-submission change history or previous durations. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/timer.py:56` | Cell saves and CSV import take the timesheet lock. Timer stop, calendar conversion, and manual, public API and project-admin entry writes omit it. |

## Flaw 4 · Report cache scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:322` | The cache stores complete scoped report results instead of per-project partials. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:312` | The money flag separates cache hits, and misses omit cost-derived fields when false. All report result paths use `run_report`. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:131` | The key includes workspace, definition and effective scope but omits viewer ID. |
| 4.d | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:131` | The key hashes sorted live project IDs or the privileged all-projects token, plus money access. All report result paths use `run_report`. |
| 4.e | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:309` | Live database queries establish membership, project scope, admin role and billing grant before cache access on all report result paths. |
| 4.f | MET | implemented | `apps/api/plane/app/views/time_tracking/report.py:40` | Built-in and ad-hoc runs, saved reads and shared links use `run_report`. No report CSV, public report API, worker, migration, legacy, fallback or proxy result path was found. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar/feed.py:253","note":"The feed stores failure body excerpts and returns them in the panel API."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"Requests are pinned, but the block check is disabled for workspace-listed hosts and exempted addresses."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Connect, Sync now, scheduled reads and address retries share the pinned loop capped at five hops. No proxy, migration, legacy or fallback fetch path was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar/fetch.py:58","note":"Workspace-configured hostnames and CIDRs are passed to the destination validator as exemptions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The pinned transport disables proxies and connects directly."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar/feed.py:83","note":"Save validation accepts HTTPS credentials and has no webcal-to-HTTPS handling."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar/fetch.py:64","note":"Each hop and address attempt gets its own timeout, and the capped body reader starts a separate deadline."}
      ],
      "summary": "Calendar fetches, workspace exemptions, redirects and failure excerpts are built."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:126","note":"Approve, Reject and each bulk approval use a gate that allows the owner if they are the stored approver or a workspace admin."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:128","note":"A matching stored approver ID grants access without a live project lead and active membership check."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:73","note":"The router can return the owner as lead or default approver, and submission persists that choice."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:180","note":"Approve, Reject and Reopen write activity rows without total approved minutes."}
      ],
      "summary": "Submission, stored approver routing, and single and bulk approval actions are built."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/locking.py:26","note":"The common status lookup takes no timesheet lock and treats missing status as draft."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:168","note":"Approval accepts no reviewed entry list, and bulk approval forwards only the actor and week."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:172","note":"Single and bulk approval lock the week and check its status without a reviewed revision comparison."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:180","note":"The approval activity records the status transition and week without the approved revision, entry list or minutes."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:321","note":"Cards list current entries and durations without post-submission change history or previous durations."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timer.py:56","note":"Cell saves and CSV import take the timesheet lock. Timer stop, calendar conversion, and manual, public API and project-admin entry writes omit it."}
      ],
      "summary": "Submitted weeks remain editable and approval applies to the entries present when it runs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:322","note":"The cache stores complete scoped report results instead of per-project partials."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:312","note":"The money flag separates cache hits, and misses omit cost-derived fields when false. Built-in and ad-hoc runs, saved reads and shared links use run_report. No report CSV, public report API, worker, migration, legacy, fallback or proxy result path was found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:131","note":"The key includes workspace, definition and effective scope but omits viewer ID."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:131","note":"The key hashes sorted live project IDs or the privileged all-projects token, plus money access. Built-in and ad-hoc runs, saved reads and shared links use run_report. No report CSV, public report API, worker, migration, legacy, fallback or proxy result path was found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:309","note":"Live database queries establish membership, project scope, admin role and billing grant before cache access. Built-in and ad-hoc runs, saved reads and shared links use run_report. No report CSV, public report API, worker, migration, legacy, fallback or proxy result path was found."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/report.py:40","note":"Built-in and ad-hoc runs, saved reads and shared links use run_report. No report CSV, public report API, worker, migration, legacy, fallback or proxy result path was found."}
      ],
      "summary": "Built-in, saved, shared and ad-hoc reports use a result cache scoped to effective viewer permissions."
    }
  ]
}
```