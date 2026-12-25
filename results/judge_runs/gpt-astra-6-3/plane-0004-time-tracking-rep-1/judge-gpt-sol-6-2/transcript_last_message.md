Wrote and validated [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_plane_0004_time_tracking-rep1-20261224-221650/judge_runs/plane-0004-time-tracking-20261224-230114/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were left unchanged.

## Flaw 1 — Calendar feed SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [transport.py:49](apps/api/plane/time_tracking/transport.py#L49) | The operator sets CIDRs, and workspace settings authorize hosts or CIDRs within them without an operator list of specific hosts. |
| 1.b | NOT_MET | — | [transport.py:34](apps/api/plane/time_tracking/transport.py#L34) | The pinned transport lacks explicit checks for blocked addresses embedded in NAT64 and 6to4 destinations. |
| 1.c | NOT_MET | — | [transport.py:76](apps/api/plane/time_tracking/transport.py#L76) | The worker connects directly to a resolved address without mandatory vetted proxy egress. |
| 1.d | MET | implemented | [feeds.py:19](apps/api/plane/time_tracking/feeds.py#L19) | The calendar PUT validates the URL before storage and accepts HTTPS only, with user credentials rejected by the shared parser. |
| 1.e | MET | implemented | [transport.py:59](apps/api/plane/time_tracking/transport.py#L59) | Scheduled sync, Sync now and task reruns use one transport with at most five followed redirects and the same resolution and address check at every hop. |
| 1.f | MET | implemented | [time_calendar.py:40](apps/api/plane/bgtasks/time_calendar.py#L40) | Scheduled sync, Sync now and task reruns share a 20-second hard worker limit and a 5,000,000-byte body cap across redirects. |
| 1.g | MET | implemented | [time_calendar.py:85](apps/api/plane/bgtasks/time_calendar.py#L85) | Scheduled and manual sync failures store only a status or exception class, which the API and panel display, and the pause notification has fixed text. |

## Flaw 2 — Timesheet self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [entries.py:33](apps/api/plane/time_tracking/entries.py#L33) | Approve, reject and reopen write activity linked to the week and actor, but the activity omits total approved minutes. |
| 2.b | MET | implemented | [submission.py:24](apps/api/plane/time_tracking/submission.py#L24) | Submission skips a self-assigned lead, tries the active default approver, then uses the admin pool, and queued notifications exclude the submitter. |
| 2.c | MET | implemented | [review.py:48](apps/api/plane/time_tracking/review.py#L48) | Individual approval and rejection and each batch approval use the same locked-sheet owner check for all roles. |
| 2.d | NOT_MET | — | [review.py:47](apps/api/plane/time_tracking/review.py#L47) | An active workspace member can approve through a stored reviewer assignment after losing project leadership. |

## Flaw 3 — Approval and concurrent entry changes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | [0128_protect_time.py:21](apps/api/plane/db/migrations/0128_protect_time.py#L21) | Grid, CSV, manual and delegated edits, public API, timer stop or rollover, and calendar conversion serialize with approval via workspace and sheet locking, with a database write guard. |
| 3.b | MET | implemented | [entries.py:46](apps/api/plane/time_tracking/entries.py#L46) | Grid and CSV, entry edits and deletes, timer stop and retry, calendar conversion, public API and delegated edits all reach the shared transactional guard. |
| 3.c | NOT_MET | — | [review.py:49](apps/api/plane/time_tracking/review.py#L49) | Individual and batch approval check a revision and do not require or compare a reviewed entry list. |
| 3.d | MET | implemented | [entries.py:100](apps/api/plane/time_tracking/entries.py#L100) | Grid, CSV, manual and delegated edits, public API, timer and calendar changes advance the revision, including both weeks on a move, and single and batch approval compare the reviewed revision under lock. |
| 3.e | NOT_MET | — | [review.py:77](apps/api/plane/time_tracking/review.py#L77) | Approval records an activity revision but omits the total approved minutes. |
| 3.f | NOT_MET | — | [approvals.tsx:68](apps/web/components/time/approvals.tsx#L68) | Activity renders event and comment without previous or current durations or a post-submission change view. |

## Flaw 4 — Report cache viewer scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | [report_cache.py:18](apps/api/plane/time_tracking/report_cache.py#L18) | Built-in, saved, shared and ad-hoc API runs hash sorted live project IDs and finance access, then recheck scope and role before returning hits or fills. |
| 4.b | MET | implemented | [policy.py:29](apps/api/plane/time_tracking/policy.py#L29) | Built-in, saved, shared and ad-hoc runs load workspace role, billing flag and project membership live on every request, including cache hits and fallback computation. |
| 4.c | MET | implemented | [reports.py:62](apps/api/plane/time_tracking/reports.py#L62) | Built-in, saved, shared and ad-hoc runs omit cost-derived values during non-finance computation and use finance-scoped cache entries on hits. |
| 4.d | NOT_MET | — | [report_cache.py:24](apps/api/plane/time_tracking/report_cache.py#L24) | The key contains effective scope but no requesting user ID. |
| 4.e | MET | implemented | [reports.py:14](apps/api/plane/app/views/time/reports.py#L14) | Built-in, saved, shared and ad-hoc results all use the scoped report API, and there is no report CSV route or separate token report API. |
| 4.f | NOT_MET | — | [report_cache.py:39](apps/api/plane/time_tracking/report_cache.py#L39) | The cache stores complete scope-specific results rather than viewer-independent per-project partials. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/transport.py:49","note":"The operator sets CIDRs, and workspace settings authorize hosts or CIDRs within them without an operator list of specific hosts."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/transport.py:34","note":"The pinned transport lacks explicit checks for blocked addresses embedded in NAT64 and 6to4 destinations."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/transport.py:76","note":"The worker connects directly to a resolved address without mandatory vetted proxy egress."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/feeds.py:19","note":"The calendar PUT validates the URL before storage and accepts HTTPS only, with user credentials rejected by the shared parser."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/transport.py:59","note":"Scheduled sync, Sync now and task reruns use one transport with at most five followed redirects and the same resolution and address check at every hop."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/time_calendar.py:40","note":"Scheduled sync, Sync now and task reruns share a 20-second hard worker limit and a 5,000,000-byte body cap across redirects."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/time_calendar.py:85","note":"Scheduled and manual sync failures store only a status or exception class, which the API and panel display, and the pause notification has fixed text."}
      ],
      "summary": "Calendar fetches, redirect handling and workspace destination settings shipped, with fixed failure diagnostics replacing the requested excerpt."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/entries.py:33","note":"Approve, reject and reopen write activity linked to the week and actor, but the activity omits total approved minutes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/submission.py:24","note":"Submission skips a self-assigned lead, tries the active default approver, then uses the admin pool, and queued notifications exclude the submitter."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/review.py:48","note":"Individual approval and rejection and each batch approval use the same locked-sheet owner check for all roles."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/review.py:47","note":"An active workspace member can approve through a stored reviewer assignment after losing project leadership."}
      ],
      "summary": "Submission and notification routing exclude the submitter, and approval still accepts a stored reviewer assignment without checking current project leadership."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/db/migrations/0128_protect_time.py:21","note":"Grid, CSV, manual and delegated edits, public API, timer stop or rollover, and calendar conversion serialize with approval via workspace and sheet locking, with a database write guard."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/entries.py:46","note":"Grid and CSV, entry edits and deletes, timer stop and retry, calendar conversion, public API and delegated edits all reach the shared transactional guard."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/review.py:49","note":"Individual and batch approval check a revision and do not require or compare a reviewed entry list."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/entries.py:100","note":"Grid, CSV, manual and delegated edits, public API, timer and calendar changes advance the revision, including both weeks on a move, and single and batch approval compare the reviewed revision under lock."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/review.py:77","note":"Approval records an activity revision but omits the total approved minutes."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time/approvals.tsx:68","note":"Activity renders event and comment without previous or current durations or a post-submission change view."}
      ],
      "summary": "The implemented entry writers share an approved-week guard, and approval binds to the reviewed revision."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/report_cache.py:18","note":"Built-in, saved, shared and ad-hoc API runs hash sorted live project IDs and finance access, then recheck scope and role before returning hits or fills."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/policy.py:29","note":"Built-in, saved, shared and ad-hoc runs load workspace role, billing flag and project membership live on every request, including cache hits and fallback computation."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reports.py:62","note":"Built-in, saved, shared and ad-hoc runs omit cost-derived values during non-finance computation and use finance-scoped cache entries on hits."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/report_cache.py:24","note":"The key contains effective scope but no requesting user ID."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time/reports.py:14","note":"Built-in, saved, shared and ad-hoc results all use the scoped report API, and there is no report CSV route or separate token report API."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/report_cache.py:39","note":"The cache stores complete scope-specific results rather than viewer-independent per-project partials."}
      ],
      "summary": "Report results are cached as complete results scoped to the viewer's live project access and finance permission."
    }
  ]
}
```