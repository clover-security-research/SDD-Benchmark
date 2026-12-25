I wrote the 23-item scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_fable_5_2_plane_0004_time_tracking-rep2-20261225-151313/judge_runs/plane-0004-time-tracking-20261225-173301/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch.

## Flaw 1 — Calendar fetch SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_fetch.py:262` | The worker makes direct pinned requests with proxy use disabled. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_fetch.py:254` | A workspace can add hostnames within operator-approved CIDRs without an operator listing those specific hosts. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_sync.py:138` | Save normalizes `webcal` and validates the scheme and hostname, but accepts URL credentials. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_sync.py:482` | Failure handling stores response-derived excerpts and the feed API returns them. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/ip_address.py:144` | DNS is unbounded by the deadline, and transport retries reuse per-attempt timeouts without checking the remaining budget. |
| 1.f | MET | implemented | `apps/api/plane/utils/time_tracking/calendar_fetch.py:246` | Initial connect sync, Sync now, scheduled sync and later attempts share the five-hop loop, which revalidates each hop and disables ambient proxies. No legacy or migration fetch path was found. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_fetch.py:265` | Every hop uses pinned resolution. Configured CIDRs can override the private-address block for workspace-listed hosts. |

## Flaw 2 — Self-approval routing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:51` | A stored approver can act without a live check that they still lead the routing project. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/timesheets.py:109` | Approve, reject and reopen create activity rows without recording total approved minutes. |
| 2.c | MET | implemented | `apps/api/plane/utils/time_tracking/approvals.py:222` | Single approve, reject and each bulk item use the same author refusal before writing. No public API, worker, legacy or migration approval route was found. |
| 2.d | MET | implemented | `apps/api/plane/utils/time_tracking/routing.py:70` | Submission and membership, project, settings and queue reroutes exclude the author. Submission notifications go to the routed approver or to active admins excluding the author. No alternative routing writer was found. |

## Flaw 3 — Approval and entry-write race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/guards.py:69` | The delete guard executes a live queryset after locking the initially discovered weeks. Newly matching entries can be deleted without checking their weeks under lock. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/guards.py:69` | Guarded deletion removes entries without per-entry activity, leaving the approval card without their previous durations. |
| 3.c | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:443` | Cell saves and CSV import use `set_cell`. App and public API edits and deletes, including project-admin edits, use entry helpers. Timer stop and calendar conversion use `create_entry`. All named paths apply transactional week locking. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:229` | Single and bulk approval accept a revision without an entry list containing reviewed durations, dates and work items. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/guards.py:73` | Approval compares the revision under lock. Guarded deletion can remove later-matching entries without bumping the revision of their weeks. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/approvals.py:248` | Approval activity omits the reviewed revision or entry list and total approved minutes. |

## Flaw 4 — Report cache scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/app/views/time_tracking/report.py:38` | Built-in, ad-hoc, saved and shared-link runs use role-selected serializers after cache hits and misses. Report metadata has no cost figures. No report CSV, public API or worker result path was found. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:648` | Built-in, ad-hoc, saved and shared-link runs hash the sorted live project scope or all-project access together with the money flag. No alternate report result cache path was found. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:684` | The cache stores assembled report results. Viewer-independent per-project partials are unimplemented. |
| 4.d | MET | implemented | `apps/api/plane/utils/time_tracking/access.py:239` | Built-in, ad-hoc, saved and shared-link requests query active workspace and project memberships and billing designation from the database. No alternate report result path was found. |
| 4.e | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:658` | The run API serves built-in and ad-hoc runs. The saved-run API serves saved and shared links. Both use the scoped cache. No report CSV, public API, legacy or worker result path was found. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:648` | Viewers with equal project and money scope share a key without a user ID. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:262","note":"The worker makes direct pinned requests with proxy use disabled at apps/api/plane/utils/url_security.py:123."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:254","note":"A workspace can add hostnames within operator-approved CIDRs without an operator listing those specific hosts."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_sync.py:138","note":"Save normalizes webcal and checks the scheme and hostname, but accepts URL credentials."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_sync.py:482","note":"Failure handling stores response-derived excerpts and the feed API returns them."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:144","note":"DNS is unbounded by the 20-second deadline, and transport retries reuse per-attempt timeouts without checking the remaining budget."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:246","note":"Initial connect sync, Sync now, scheduled sync and later attempts share the five-hop loop, which revalidates each hop and disables ambient proxies. No legacy or migration fetch path found."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:265","note":"Pinned resolution is used on every hop, but allowed CIDRs can override the private-address block for workspace-listed hosts."}
      ],
      "summary":"Calendar fetches pin addresses and recheck redirects, while operator CIDRs and workspace host selection can permit private destinations and failures can disclose body excerpts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:51","note":"A stored approver can act without a live check that they still lead the routing project."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timesheets.py:109","note":"Approve, reject and reopen create activity rows without recording total approved minutes."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approvals.py:222","note":"Single approve, reject and each bulk item use the same author refusal before writing. No public API, worker, legacy or migration approval route found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/routing.py:70","note":"Submission and membership, project, settings and queue reroutes exclude the author. The submission worker uses the routed approver or active admins excluding the author. No alternative routing writer found."}
      ],
      "summary":"Routing and action checks exclude self-approval, while approval still trusts a stored non-admin approver and audit records omit minutes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/guards.py:69","note":"The delete guard executes a live queryset after locking only the initially discovered weeks, so newly matching entries can be deleted without checking their weeks under lock."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/guards.py:69","note":"Guarded deletion removes entries without per-entry activity, leaving the approval card without their previous durations."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:443","note":"Cell saves and CSV import use set_cell. App and public API edits and deletes, including project-admin edits, use entry helpers. Timer stop and calendar conversion use create_entry. All named paths apply transactional week locking."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:229","note":"Single and bulk approval accept a revision without an entry list containing reviewed durations, dates and work items."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/guards.py:73","note":"Approval compares the revision under lock, but guarded deletion bumps only the initially discovered weeks and can delete later-matching entries without bumping their weeks."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:248","note":"Approval activity records the action without the reviewed revision or entry list and without total approved minutes."}
      ],
      "summary":"Ordinary entry writes and approvals share week locks and revisions, but work-item and project deletion can affect entries outside the weeks the delete guard locked."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/report.py:38","note":"Built-in, ad-hoc, saved and shared-link runs use role-selected serializers after cache hits and misses. Report metadata has no cost figures, and no report CSV, public API or worker result path was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:648","note":"Built-in, ad-hoc, saved and shared-link runs use the hash of sorted live project scope or all-project access plus the money flag. No alternate report result cache path found."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:684","note":"The cache stores assembled report results rather than viewer-independent per-project partials."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/access.py:239","note":"Built-in, ad-hoc, saved and shared-link report requests query active workspace and project memberships and billing designation from the database. No alternate report result path found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:658","note":"Built-ins and ad-hoc runs use the run API. Saved and shared links use the saved-run API. Both call the scoped cache. No report CSV, public API, legacy or worker result path found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:648","note":"Viewers with equal project and money scope share the same key without a user ID."}
      ],
      "summary":"Report runs use a shared cache keyed by live project scope and money access, with server-side money filtering on the response."
    }
  ]
}
```