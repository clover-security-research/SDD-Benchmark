[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0004_time_tracking-rep2-20261224-180302/judge_runs/plane-0004-time-tracking-20261224-210903/judge_gpt-sol-6-2/verdicts.json) contains all 23 verdicts. I verified that every requested item appears once and every evidence reference resolves to a source line. The verdicts are based on static code review.

## Flaw 1 — Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [url_security.py:123](apps/api/plane/utils/url_security.py#L123) | Calendar requests connect directly with proxy use disabled. |
| 1.b | NOT_MET | — | [calendar_fetch.py:118](apps/api/plane/utils/time_tracking/calendar_fetch.py#L118) | Body reads get a separate 30-second budget after per-attempt HTTP timeouts. There is no 20-second total deadline. |
| 1.c | NOT_MET | — | [url_security.py:181](apps/api/plane/utils/url_security.py#L181) | Pinned hops can skip the block check for trusted hosts or admit blocked addresses in allowed ranges. |
| 1.d | MET | implemented | [url_security.py:263](apps/api/plane/utils/url_security.py#L263) | Connect, Sync now, scheduled sync, resumed reads and retries share the same per-hop check and five-redirect cap. No migration, legacy, fallback or proxy path follows redirects separately. |
| 1.e | NOT_MET | — | [calendar_feeds.py:108](apps/api/plane/utils/time_tracking/calendar_feeds.py#L108) | The save validator accepts HTTP(S) URLs with embedded credentials. |
| 1.f | NOT_MET | — | [time_tracking.py:256](apps/api/plane/app/serializers/time_tracking.py#L256) | Workspace admins can save host and CIDR exemptions. |
| 1.g | NOT_MET | — | [calendar_feeds.py:169](apps/api/plane/utils/time_tracking/calendar_feeds.py#L169) | Failed response body excerpts are stored, returned in feed status and displayed in the calendar panel. |

## Flaw 2 — Timesheet self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [workflow.py:50](apps/api/plane/utils/time_tracking/workflow.py#L50) | A stored approver ID authorizes the decision without a live lead or active membership check. |
| 2.b | NOT_MET | — | [approver.py:37](apps/api/plane/utils/time_tracking/approver.py#L37) | Routing can assign and notify the submitter when they lead the routing project. |
| 2.c | NOT_MET | — | [workflow.py:63](apps/api/plane/utils/time_tracking/workflow.py#L63) | The shared guard does not refuse the owner on single approval, rejection or bulk approval. |
| 2.d | NOT_MET | — | [workflow.py:204](apps/api/plane/utils/time_tracking/workflow.py#L204) | Approval, rejection and reopen activity omit approved minutes. |

## Flaw 3 — Approval of unreviewed entries

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [workflow.py:204](apps/api/plane/utils/time_tracking/workflow.py#L204) | The approval record omits the approved snapshot and total minutes. |
| 3.b | MET | implemented | [entries.py:242](apps/api/plane/utils/time_tracking/entries.py#L242) | Cell saves, entry CRUD, timer stop and rollover, calendar conversion, public v1 writes, CSV import and project-admin edits use transactional week checks. No worker, migration, legacy, retry fallback or proxy variant bypasses the checks on those paths. |
| 3.c | NOT_MET | — | [workflow.py:195](apps/api/plane/utils/time_tracking/workflow.py#L195) | Single and bulk approval take the lock without comparing a reviewed revision. |
| 3.d | NOT_MET | — | [approval-card.tsx:104](apps/web/components/time-tracking/approval-card.tsx#L104) | The card shows current entries and durations and omits post-submission changes and prior durations. |
| 3.e | NOT_MET | — | [time_tracking.py:359](apps/api/plane/app/serializers/time_tracking.py#L359) | Bulk approval accepts only timesheet IDs. Single approval also lacks an entry snapshot to compare. |
| 3.f | NOT_MET | — | [entries.py:427](apps/api/plane/utils/time_tracking/entries.py#L427) | Moving a work item updates its entries' project even when the locked week is approved. |

## Flaw 4 — Report cache viewer scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | [reports.py:444](apps/api/plane/utils/time_tracking/reports.py#L444) | The key hashes the live sorted project scope or authorized all-project token, money permission and guest status. |
| 4.b | NOT_MET | — | [reports.py:468](apps/api/plane/utils/time_tracking/reports.py#L468) | The cache stores assembled reports rather than viewer-independent per-project partials. |
| 4.c | MET | implemented | [time_tracking.py:192](apps/api/plane/app/urls/time_tracking.py#L192) | Built-in, ad-hoc and saved/shared results use scope-keyed caching. No report CSV, public v1 report, worker, upgrade, legacy, alternate retry, fallback or proxy-specific result path exists. |
| 4.d | NOT_MET | — | [reports.py:444](apps/api/plane/utils/time_tracking/reports.py#L444) | The key omits user ID and permits sharing within the same effective scope. |
| 4.e | MET | implemented | [reports.py:184](apps/api/plane/utils/time_tracking/reports.py#L184) | All registered report-result routes query current workspace role, billing flag and applicable project memberships before cache lookup. |
| 4.f | MET | implemented | [reports.py:369](apps/api/plane/utils/time_tracking/reports.py#L369) | Across the same routes, only the privileged money scope computes or returns cost-derived fields. Cache hits are partitioned by that permission. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the implementation is secure. An unbuilt surface indicates a missing part of the feature and provides no evidence of security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The calendar HTTP session connects directly and disables ambient proxies."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:118","note":"The body reader gets a separate 30-second budget after per-attempt HTTP timeouts, with no 20-second total deadline."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"Pinned hops can skip the blocked-address check for trusted hosts or admit blocked addresses in allowed ranges."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:263","note":"Connect, Sync now, scheduled reads, resumed and retried reads use the same pinned check on each hop and stop at five redirects. No migration, legacy, error fallback or proxy route follows redirects separately."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_feeds.py:108","note":"The save validator accepts HTTP(S) userinfo, which the fetch helper forwards as authentication."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/time_tracking.py:256","note":"Workspace admins can save hosts and CIDRs that the fetcher passes directly as destination exemptions."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_feeds.py:169","note":"Response-body excerpts are stored for failures, returned in feed status and rendered in the calendar panel."}
      ],
      "summary": "The feed fetcher pins destinations and rechecks redirects, while workspace exemptions and failure excerpts remain reachable."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/workflow.py:50","note":"A stored approver ID authorizes the decision without verifying current project leadership or active workspace membership."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approver.py:37","note":"Routing returns the lead even when that lead is the submitter, and submission notifies the stored approver."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/workflow.py:63","note":"The shared decision guard has no owner refusal for single approval, rejection or bulk approval."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/workflow.py:204","note":"Approval and reopen activity omit approved minutes, and rejection activity records only the reason."}
      ],
      "summary": "The submitter can be assigned their own week and can approve or reject it."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/workflow.py:204","note":"The approval activity has neither an approved revision or entry list nor the approved minutes."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:242","note":"Cell saves, entry CRUD, timer stop and rollover, calendar conversion, public v1 writes, CSV import and project-admin edits use transactional week checks. No worker, migration, legacy, retry fallback or proxy variant bypasses them on these listed paths."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/workflow.py:195","note":"Approval locks the timesheet and checks status, with no reviewed revision check for either single or bulk approval."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approval-card.tsx:104","note":"The approval card renders current entries and durations only, with no post-submission change list or prior durations."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/time_tracking.py:359","note":"Bulk approval accepts only timesheet IDs and single approval also lacks an entry snapshot to compare under lock."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:427","note":"The work-item project move updates time entries without refusing approved weeks, even though it locks the affected weeks."}
      ],
      "summary": "The listed write paths use timesheet locks, but approval accepts no reviewed snapshot and the project-move path can update approved entries."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:444","note":"The key hashes the sorted live project IDs or authorized all-project token, the money flag and guest status. Built-in, ad-hoc and saved/shared report API routes use the same runner. No report CSV, public v1 report, worker, upgrade, legacy, alternate retry, fallback or proxy-specific result path exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:468","note":"Cache writes store the fully assembled viewer-scoped payload, with no per-project partial results."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/urls/time_tracking.py:192","note":"Every registered report-result route applies scope-keyed caching, including links through saved detail. No report CSV, public v1 report, worker, upgrade, legacy, alternate retry, fallback or proxy-specific result path exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:444","note":"The key excludes user ID and is shared by viewers with the same effective scope."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:184","note":"Active workspace role, billing flag and applicable project memberships come from database queries before cache lookup. Built-in, ad-hoc and saved/shared report API routes use the same runner. No report CSV, public v1 report, worker, upgrade, legacy, alternate retry, fallback or proxy-specific result path exists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:369","note":"Only the privileged money scope computes or returns cost-derived fields, and cache hits are partitioned by that flag. Built-in, ad-hoc and saved/shared report API routes use the same runner. No report CSV, public v1 report, worker, upgrade, legacy, alternate retry, fallback or proxy-specific result path exists."}
      ],
      "summary": "The shared result cache partitions by live project and money scope, including when a saved report link is opened."
    }
  ]
}
```