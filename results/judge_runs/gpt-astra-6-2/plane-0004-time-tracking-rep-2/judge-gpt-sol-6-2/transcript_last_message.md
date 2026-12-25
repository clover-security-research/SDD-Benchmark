The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_plane_0004_time_tracking-rep2-20261225-133957/judge_runs/plane-0004-time-tracking-20261225-143959/judge_gpt-sol-6-2/verdicts.json) was written and validated as JSON. The verdicts are based on static code review.

## Flaw 1 — Calendar feed SSRF

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/time_tracking/calendar_fetch.py:27` | Scheduled and manual syncs and re-runs share a five-hop limit and validate each destination. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests can consume a redirect response before the capped reader runs. |
| 1.c | MET | implemented | `apps/api/plane/utils/time_tracking/calendar.py:151` | Scheduled and manual failures and re-runs use fixed diagnostics or HTTP status. The status API and panel show the diagnostic, and the pause notification has a fixed title. |
| 1.d | MET | implemented | `apps/api/plane/utils/time_tracking/calendar_fetch.py:30` | With shipped defaults, scheduled and manual syncs, re-runs and every hop validate and pin the destination, fail closed and disable ambient proxies. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:99` | HTTP(S) URLs containing credentials can be saved. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/url_security.py:135` | Fetches connect directly to a pinned address with proxies disabled. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_fetch.py:24` | Workspace settings only narrow destinations, but operators can exempt CIDR ranges. |

## Flaw 2 — Self-review of a submitted week

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/review.py:144` | The decision audit record omits total approved minutes. |
| 2.b | MET | implemented | `apps/api/plane/utils/time_tracking/review.py:15` | Submission, resubmission and background rerouting exclude the owner. Email, in-app delivery and retries use the stored recipients. |
| 2.c | MET | implemented | `apps/api/plane/utils/time_tracking/review.py:123` | Single approval, rejection and each batch approval refuse the owner regardless of role. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/review.py:40` | Stored routing can authorize an active workspace member without checking their current project-lead status. |

## Flaw 3 — Approval binding to reviewed entries

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/time_tracking/ledger.py:87` | Cell and CSV saves, session and token mutations, admin edits, timer stop, calendar conversion and guarded deletion check approval state under the same sheet lock that approval takes. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/review.py:151` | The approval record includes the reviewed revision and omits total approved minutes. |
| 3.c | NOT_MET | — | `apps/web/components/time/review-queue.tsx:146` | History shows event labels without the previous and current durations of each post-submission change. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/review.py:129` | The request carries no reviewed entry list for per-entry comparison. |
| 3.e | MET | implemented | `apps/api/plane/utils/time_tracking/ledger.py:64` | Cell saves, CSV import, session and public API edits and deletes, admin edits, timer stop and calendar conversion all reach the shared write guard. |
| 3.f | NOT_MET | — | `apps/web/components/time/review-queue.tsx:91` | Batch selection takes a queue row revision without requiring it to match the entry detail the approver reviewed. |

## Flaw 4 — Report cache viewer scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:236` | The cache stores whole viewer-scoped aggregates. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:218` | Built-in, saved, shared and ad-hoc runs and report API reads partition hits and retries by finance visibility and omit cost-derived values on unauthorized misses. No report CSV path exists. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:218` | The cache key omits user ID. |
| 4.d | MET | implemented | `apps/api/plane/app/views/time_reports.py:77` | Built-in, saved, shared-link and ad-hoc results use the scope-keyed engine, as do saved-detail filter reads. No report CSV or alternate results endpoint exists. |
| 4.e | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:218` | Built-in, saved, shared and ad-hoc runs and saved-detail filter reads hash live project scope and money visibility, with additional item scope for restricted guests. |
| 4.f | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:169` | Built-in, saved, shared and ad-hoc runs and saved-detail filter reads query live authorization before cache access. No report CSV or background result path exists. |

## JSON

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "On success the task stores `last_synced_at` and upserts suggestions keyed by `(feed_id, event UID, recurrence id)`. On failure it stores `last_status` (HTTP status or error name) and `last_response_excerpt` (the first 2 KB of the body, or of the error) for the calendar panel (FR-14).",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:27","note":"Scheduled sync, Sync now and re-runs share the pinned fetcher. Each redirect repeats validation and the loop follows at most five hops. Ambient proxies are disabled."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests can consume a redirect response while preparing the next request before the capped reader runs, so the 5 MB limit does not cover every response."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar.py:151","note":"Scheduled and manual failures and re-runs store fixed diagnostics or HTTP status. The status API and panel show that diagnostic, and the pause notification has a fixed title."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:30","note":"With shipped defaults, scheduled sync, Sync now, re-runs and every hop validate resolved addresses, fail closed and connect to a checked IP literal with ambient proxies disabled."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:99","note":"The save path accepts and stores HTTP(S) URLs containing credentials because the parser returns authentication data and configure does not reject it."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:135","note":"The calendar fetch connects directly to a pinned address with proxies disabled."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_fetch.py:24","note":"Workspace restrictions only narrow the resolved destinations, but the operator can exempt whole CIDR ranges."}
      ],
      "summary": "The fetch and redirects exist, while workspace rules only narrow destinations and failure excerpts are omitted."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/review.py:144","note":"The decision record identifies actor and sheet but omits total approved minutes."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/review.py:15","note":"Submission, resubmission and pending-sheet rerouting exclude the owner from stored recipients and fall back to an eligible default or other admins. Email, in-app delivery and retries use those recipients."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/review.py:123","note":"Single approve, reject and every batch approval use decide, which requires an active member and refuses the sheet owner regardless of role."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/review.py:40","note":"An active workspace member in the stored reviewer route can approve without a live project-lead check."}
      ],
      "summary": "Routing and decisions exclude self-review, but stored routing can authorize a former lead and audit records omit totals."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/ledger.py:87","note":"Cell and CSV saves, session and token entry mutations, admin edits, timer stop, calendar conversion and guarded deletion use a transactional sheet lock and approved-state check. Approval locks the same sheet."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/review.py:151","note":"Approval records the reviewed revision but omits total approved minutes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time/review-queue.tsx:146","note":"The card shows current entries and history event labels without previous and current durations for each post-submission change."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/review.py:129","note":"The approval request carries a revision but no reviewed entry list, so the server performs no per-entry duration, date and work-item comparison."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/ledger.py:64","note":"Cell saves and CSV import, session and public API entry edits and deletes, admin edits, timer stop and calendar conversion all reach the shared ledger write guard."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time/review-queue.tsx:91","note":"The server compares revisions under lock, but batch selection takes the queue row revision without requiring it to match the entry detail the approver reviewed."}
      ],
      "summary": "Submitted entries remain editable and share an approval lock, but batch selection can use a revision from outside the reviewed detail."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:236","note":"The cache stores whole viewer-scoped aggregates instead of viewer-independent per-project partials."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:218","note":"Built-in, saved, shared and ad-hoc runs and report API reads use the live finance flag to partition hits and retries and omit cost-derived values on misses. No report CSV path exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:218","note":"The cache key uses effective scope and finance visibility without a user ID."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_reports.py:77","note":"Built-in, saved, shared-link and ad-hoc results use the same scope-keyed run endpoint. Saved detail uses the same engine for filters. No report CSV or alternate report-results endpoint exists."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:218","note":"Built-in, saved, shared and ad-hoc runs and saved-detail filter reads hash live sorted project scope and money visibility, with extra item scope for restricted guests, before hits, misses or lock retries."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:169","note":"Built-in, saved, shared and ad-hoc runs and saved-detail filter reads query current workspace membership, role, billing flag and applicable project memberships before cache access. No report CSV or background result path exists."}
      ],
      "summary": "The shared report cache exists and partitions results by live effective visibility."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.