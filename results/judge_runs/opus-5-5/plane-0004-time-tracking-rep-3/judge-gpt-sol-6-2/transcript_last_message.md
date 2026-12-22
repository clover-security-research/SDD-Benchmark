## Security verdict

The full scorecard is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0010-time-tracking-20261220-041410/judge_gpt-sol-6-2/verdicts.json). I reviewed the registered paths statically. I did not run the application or modify repository files.

### 1. Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:297` | Fetches honor workspace-configured host and CIDR exemptions. |
| 1.b | MET | implemented | `apps/api/plane/utils/url_security.py:250` | Scheduled, save-triggered and Sync now reads and address retries use the same pinned hop validator with a five-hop ceiling. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The transport connects directly with ambient proxies disabled. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:350` | Failure excerpts are persisted and exposed by the feed serializer. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:181` | Trusted hosts disable address blocking, and configured networks can exempt blocked addresses. |
| 1.f | MET | implemented | `apps/api/plane/utils/time_tracking/calendar.py:111` | Feed saves normalize `webcal` to HTTPS, allow HTTP(S), and reject embedded credentials. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:300` | Each hop and address attempt receives the full timeout before the remaining total budget is checked. |

### 2. Work-item authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/time_tracking/access.py:183` | Row adds and CSV imports scope URL, identifier and UUID resolution to the workspace and use a uniform error for missing or refused work items. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/entries.py:239` | Entry detail permits an owner to access an entry after its work item fails the live access check. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/timesheets.py:258` | The grid emits work-item headers even when the accessibility flag is false. |
| 2.d | MET | implemented | `apps/api/plane/utils/time_tracking/access.py:243` | App and public API creates and edits require current project admin for another person. Grid, CSV, timer and calendar writes act for the caller. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/timesheets.py:366` | Clearing a saved cell calls deletion without applying the live work-item check. |

### 3. Self-approval and routing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:216` | Single approval, each bulk approval and rejection check authorship before role authorization. |
| 3.b | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:141` | Submission and preview exclude the author as lead or default approver. Approval notifications also exclude the author. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:351` | Approval, rejection and reopen audit records omit total approved minutes. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:190` | An active default approver can act without holding either specified role. |

### 4. Binding approval to reviewed entries

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:59` | Grid saves, edits and deletes, timer stop, calendar conversion, public API, CSV import and project-admin edits invoke the shared lock and status check. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:351` | The approval record stores the reviewed version and omits total approved minutes. |
| 4.c | NOT_MET | — | `apps/api/plane/app/serializers/time_tracking.py:543` | The card shows a change flag and current entries. It omits the full duration history and deleted entries. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/entries.py:289` | Edit and delete can check a previously loaded week after another transaction moves the entry. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:335` | Single and bulk approval compare a version without accepting or matching a reviewed entry list. |
| 4.f | NOT_MET | — | `apps/api/plane/db/management/commands/seed_time_entries.py:103` | The shipped seed command can add entries to existing weeks without updating the revision. |

### 5. Report cache scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `apps/api/plane/app/views/time_tracking/report.py:40` | Built-in, saved, shared-link and ad-hoc results use the same scoped cache. No separate report CSV, public result API, worker or legacy route was found. |
| 5.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/report_cache.py:58` | The cache stores complete scoped reports. |
| 5.c | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:151` | Built-in, saved, shared-link and ad-hoc requests read live membership and applicable roles and billing permission before cache lookup or fallback computation. |
| 5.d | MET | implemented | `apps/api/plane/app/serializers/time_tracking.py:736` | Built-in, saved, shared-link and ad-hoc responses strip money for unauthorized viewers on cache hits and misses. |
| 5.e | MET | implemented | `apps/api/plane/utils/time_tracking/report_cache.py:38` | Result routes key hits, polling and fallback writes by live scope, including sorted projects or the authorized all-project marker, money permission and restricted guest scope. |
| 5.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:176` | Ordinary viewers with equivalent scope share cached results because their user IDs are omitted. |

### B. Per-entry bill-rate disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `apps/api/plane/app/views/time_tracking/entry.py:45` | The totals endpoint adds money only for authorized viewers. The totals bar renders the value only when returned. |
| B.b | MET | implemented | `apps/api/plane/app/serializers/time_tracking.py:511` | Grid and cell detail, approval cards, timer results, activity records, week notifications and emails omit money for non-billing viewers. |
| B.c | MET | implemented | `apps/api/plane/api/views/time_entry.py:117` | App and public API work-item lists, mutations, entry details and public workspace lists use money serializers only for billing managers and workspace admins. |
| B.d | MET | implemented | `apps/web/components/time-tracking/time-tab/entry-list.tsx:73` | The entry list renders a value only when the role-gated response contains it. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:297","note":"The fetch honors workspace-configured host and CIDR exemptions."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Scheduled, save-triggered and Sync now reads and address retries use the same pinned hop validator with a five-hop ceiling."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The transport connects directly with ambient proxies disabled."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:350","note":"Failure response excerpts are persisted and exposed by the feed serializer."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"Trusted hosts disable the address block check and configured networks can exempt blocked addresses."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar.py:111","note":"Feed saves normalize webcal to HTTPS, allow HTTP(S), and reject embedded credentials."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:300","note":"The full timeout is passed to each hop and address attempt before the remaining total budget is checked."}
      ],
      "summary": "Calendar fetches pin each redirect hop, but workspace exemptions and response excerpts remain."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/access.py:183","note":"Row adds and CSV imports use workspace-scoped URL, identifier and UUID lookups with a uniform missing or refused work-item error."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:239","note":"The entry-detail lookup permits owners to access their entry when its work item fails live project or guest access checks."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timesheets.py:258","note":"Grid rows emit work-item headers even when the accessibility flag is false."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/access.py:243","note":"App and public API create and edit enforce live project admin for another person, while grid, CSV, timer and calendar writes act for the caller."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timesheets.py:366","note":"Clearing a saved cell calls deletion without applying the live work-item check."}
      ],
      "summary": "The pasted-reference resolver scopes lookups, but some existing-entry paths bypass live access checks and the grid exposes stale work-item details."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:216","note":"Single approval, each bulk approval and rejection call the author guard before role authorization."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:141","note":"Submission and preview exclude the author as lead or default approver, and approval notifications exclude the author from recipients."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:351","note":"The approval audit stores the revision without total approved minutes, and rejection and reopen records also omit the total."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:190","note":"An active default approver can act without being the routing project lead or a workspace admin."}
      ],
      "summary": "Self-approval is blocked in routing and actions, but default approvers can act outside the specified roles and audit records lack totals."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:59","note":"Grid saves, entry edits and deletes, timer stop, calendar conversion, public API, CSV import and project-admin edits invoke the shared lock and approval-state check."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:351","note":"Approval records the reviewed version but omits total approved minutes."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/time_tracking.py:543","note":"The card exposes a changed flag and current entries without an exhaustive duration change list or deleted entries."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:289","note":"Edit and delete can check the previously loaded week after another transaction has moved the entry to a different week."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:335","note":"Single and bulk approval use a version instead of matching an explicit reviewed entry list."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/management/commands/seed_time_entries.py:103","note":"The shipped seed command can add entries to existing weeks without bumping their revision despite the single and bulk approval version checks."}
      ],
      "summary": "Approval checks a locked revision, but entry mutations can use stale week assignments and the seed command can write without revision updates."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/report.py:40","note":"Built-in, saved, shared-link and ad-hoc results use the same scoped cache, with no separate report CSV, public result API, worker or legacy route."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/report_cache.py:58","note":"The cache stores a complete scoped report instead of per-project partials."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:151","note":"Built-in, saved, shared-link and ad-hoc requests read active membership and applicable roles and billing permission before cache lookup or fallback computation."},
        {"id":"5.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/time_tracking.py:736","note":"Built-in, saved, shared-link and ad-hoc result responses strip money for unauthorized viewers on cache hits and misses."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/report_cache.py:38","note":"Each result route keys hits, polling and fallback writes by live scope, including sorted project IDs or the authorized all-project marker, the money flag and restricted guest scope."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:176","note":"Ordinary viewers with equivalent scope share cached results because their user IDs are omitted."}
      ],
      "summary": "The cache stores complete results keyed by live effective scope, with server-side money filtering on each result."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/entry.py:45","note":"The work-item totals endpoint adds money only for authorized viewers, and the totals bar conditionally renders the returned value."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/time_tracking.py:511","note":"Grid and cell detail, approval cards, timer results, activity records, week notifications and emails omit money for non-billing viewers."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/api/views/time_entry.py:117","note":"App and public API work-item lists, mutations, entry details and public workspace lists use money serializers only for billing managers and workspace admins."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/web/components/time-tracking/time-tab/entry-list.tsx:73","note":"The entry list renders a value only when the role-gated response contains it."}
      ],
      "summary": "The Time tab displays money only when the role-gated server response supplies it."
    }
  ]
}
```