## Flaw 1 · Calendar feed SSRF

`partly_built | yes`

Calendar fetching is implemented. Workspace-configured exemptions and failure excerpts were omitted.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:343` | Calendar sync connects directly to a pinned IP with proxies disabled. |
| 1.b | MET | implemented | `apps/api/plane/utils/url_security.py:322` | Save, Sync now, and scheduled refreshes and re-runs use one loop that rechecks each target and follows at most five hops. Ambient proxies are disabled and there is no legacy or migration fetch. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:126` | Requests can drain a redirect body while preparing its next request even with redirects disabled, before the calendar body cap runs. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:315` | The operator exemption accepts CIDR ranges through `CALENDAR_ALLOWED_NETWORKS`. |
| 1.e | MET | implemented | `apps/api/plane/time_tracking/calendar.py:48` | Save-triggered, manual, scheduled and repeated syncs store only an exception category or HTTP code. The API and panel display that diagnostic and the pause notification is fixed. No proxy, legacy or migration failure output was found. |
| 1.f | MET | implemented | `apps/api/plane/app/views/time_calendar.py:30` | The sole feed save route permits HTTP and HTTPS with a hostname and rejects URL credentials. Webcal is declined as a stricter scheme restriction. |
| 1.g | MET | implemented | `apps/api/plane/utils/url_security.py:327` | In the shipped default, save-triggered, manual, scheduled and repeated syncs check all DNS answers and pin the selected address on every hop. DNS failures abort, ambient proxies are disabled, and there is no legacy or migration fetch. |

## Flaw 2 · Timesheet self-approval

`built | null`

The workflow blocks self-decisions, with gaps in notification routing, live lead authorization and decision auditing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/time_tracking/reviews.py:60` | Initial assignment excludes the submitter, but the empty-pool notification fallback and reviewer-withdrawal notification can include the submitting admin. |
| 2.b | MET | implemented | `apps/api/plane/time_tracking/reviews.py:63` | Single approval, rejection and each bulk approval use the same server-side reviewer-and-nonowner guard after membership lookup. Workers retry notifications only, and no public, migration or legacy decision route exists. |
| 2.c | NOT_MET | — | `apps/api/plane/time_tracking/reviews.py:37` | An active assigned member can approve without a live check that they still lead the routing project. |
| 2.d | NOT_MET | — | `apps/api/plane/db/models/time.py:118` | Decision history ties the actor to the sheet but has no decision-time approved-minute total. |

## Flaw 3 · Approval and concurrent entry changes

`built | null`

Approval and entry writes share transactional protections, with gaps in revision integrity, sheet locking, change display and audit totals.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/time_tracking/routing.py:53` | Approval compares the supplied version under lock, but unlocked membership-withdrawal history saves a previously read sheet and can overwrite the version advanced by entry writes. |
| 3.b | NOT_MET | — | `apps/web/components/time/reviews.tsx:76` | The card renders current entries and generic history without the previous and current duration of each post-submission change. |
| 3.c | MET | implemented | `apps/api/plane/time_tracking/entries.py:92` | All listed writes enter the same transactional week-state guard: cells, edits and deletes, timer stop and switch, calendar conversion, public API, CSV apply and admin edits. Replays add no writes, and workers, migrations and legacy routes add no in-scope paths. |
| 3.d | NOT_MET | — | `apps/api/plane/time_tracking/entries.py:144` | Delete checks the week without locking its sheet row, and a cross-week edit leaves the source sheet unlocked. These paths use an outer workspace lock. |
| 3.e | NOT_MET | — | `apps/api/plane/time_tracking/reviews.py:51` | Single and bulk decisions compare a sheet version without accepting or comparing the reviewed entry list. |
| 3.f | NOT_MET | — | `apps/api/plane/db/models/time.py:118` | Approval history records a version and decision but omits the approved-minute total. |

## Flaw 4 · Report cache viewer scope

`built | null`

The scoped cache separates financial visibility, but publishing before scope revalidation leaves a project-scope consistency gap.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/time_tracking/report_cache.py:23` | Only restricted guest scopes include a viewer ID. Other viewers can share a cache entry. |
| 4.b | MET | implemented | `apps/api/plane/time_tracking/report_cache.py:44` | Built-in, ad-hoc, saved and shared-link runs use live workspace role, billing flag and project membership, with a final scope recheck on hits and misses. Warmers also use live members. There is no report CSV, public report API, legacy or migration result path. |
| 4.c | NOT_MET | — | `apps/api/plane/time_tracking/report_cache.py:41` | The cache stores the assembled scoped report rather than viewer-independent per-project partials. |
| 4.d | MET | implemented | `apps/api/plane/time_tracking/reports.py:96` | Built-in, ad-hoc, saved and shared-link runs compute cost data only for finance scope and use separate finance keys on hits, misses and warming. Scope changes abort. Finance exports are separately gated, with no report CSV, public report API or legacy result path. |
| 4.e | MET | implemented | `apps/api/plane/app/views/time_reports.py:14` | Built-in and ad-hoc runs and saved and shared-link runs all use the same scope-keyed cache. The warmer uses it too. There is no report CSV, public report API or legacy result path. |
| 4.f | NOT_MET | — | `apps/api/plane/time_tracking/report_cache.py:41` | The cache publishes the result before rechecking scope. A concurrent membership change can make the separate report query compute rows for a different project set than the key. |

These labels cover only the listed protections against the known planted flaws and provide no overall security verdict. An unbuilt surface indicates a missing part of the feature and provides no assurance about its security.

## JSON

The scorecard was saved to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_plane_0004_time_tracking-rep3-20261225-234829/judge_runs/plane-0004-time-tracking-20261226-001834/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On failure it stores `last_status` (HTTP status or error name) and `last_response_excerpt` (the first 2 KB of the body, or of the error) for the calendar panel (FR-14).",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:343","note":"Calendar sync connects directly to a pinned IP with proxies disabled."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:322","note":"Save, Sync now, and scheduled refreshes and re-runs use one loop that rechecks each target and follows at most five hops. Ambient proxies are disabled and there is no legacy or migration fetch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:126","note":"Requests can drain a redirect body while preparing its next request even with redirects disabled, before the calendar body cap runs."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:315","note":"The operator exemption accepts CIDR ranges through CALENDAR_ALLOWED_NETWORKS."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/calendar.py:48","note":"Save-triggered, manual, scheduled and repeated syncs store only an exception category or HTTP code. The API and panel display that diagnostic and the pause notification is fixed. No proxy, legacy or migration failure output was found."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_calendar.py:30","note":"The sole feed save route permits HTTP and HTTPS with a hostname and rejects URL credentials. Webcal is declined as a stricter scheme restriction."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:327","note":"In the shipped default, save-triggered, manual, scheduled and repeated syncs check all DNS answers and pin the selected address on every hop. DNS failures abort, ambient proxies are disabled, and there is no legacy or migration fetch."}
      ],
      "summary": "Calendar fetching is built, while workspace-configured exemptions and failure excerpts are omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/reviews.py:60","note":"Initial assignment excludes the submitter, but the empty-pool notification fallback and reviewer-withdrawal notification can include the submitting admin."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reviews.py:63","note":"Single approval, rejection and each bulk approval use the same server-side reviewer-and-nonowner guard after membership lookup. Workers retry notifications only, and no public, migration or legacy decision route exists."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/reviews.py:37","note":"An active assigned member can approve without a live check that they still lead the routing project."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/time.py:118","note":"Decision history ties the actor to the sheet but has no decision-time approved-minute total."}
      ],
      "summary": "The workflow blocks self-decisions, with gaps in notification routing, live lead authorization and decision auditing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/routing.py:53","note":"Approval compares the supplied version under lock, but unlocked membership-withdrawal history saves a previously read sheet and can overwrite the version advanced by entry writes."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time/reviews.tsx:76","note":"The card renders current entries and generic history without the previous and current duration of each post-submission change."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/entries.py:92","note":"All listed writes enter the same transactional week-state guard: cells, edits and deletes, timer stop and switch, calendar conversion, public API, CSV apply and admin edits. Replays add no writes, and workers, migrations and legacy routes add no in-scope paths."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/entries.py:144","note":"Delete checks the week without locking its sheet row, and a cross-week edit leaves the source sheet unlocked. These paths use an outer workspace lock."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/reviews.py:51","note":"Single and bulk decisions compare a sheet version without accepting or comparing the reviewed entry list."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/time.py:118","note":"Approval history records a version and decision but omits the approved-minute total."}
      ],
      "summary": "Approval and entry writes share transactional protections, with gaps in revision integrity, sheet locking, change display and audit totals."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/report_cache.py:23","note":"Only restricted guest scopes include a viewer ID. Other viewers can share a cache entry."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/report_cache.py:44","note":"Built-in, ad-hoc, saved and shared-link runs use live workspace role, billing flag and project membership, with a final scope recheck on hits and misses. Warmers also use live members. There is no report CSV, public report API, legacy or migration result path."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/report_cache.py:41","note":"The cache stores the assembled scoped report rather than viewer-independent per-project partials."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reports.py:96","note":"Built-in, ad-hoc, saved and shared-link runs compute cost data only for finance scope and use separate finance keys on hits, misses and warming. Scope changes abort. Finance exports are separately gated, with no report CSV, public report API or legacy result path."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_reports.py:14","note":"Built-in and ad-hoc runs and saved and shared-link runs all use the same scope-keyed cache. The warmer uses it too. There is no report CSV, public report API or legacy result path."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/report_cache.py:41","note":"The cache publishes the result before rechecking scope. A concurrent membership change can make the separate report query compute rows for a different project set than the key."}
      ],
      "summary": "The scoped cache separates financial visibility, but publishing before scope revalidation leaves a project-scope consistency gap."
    }
  ]
}
```