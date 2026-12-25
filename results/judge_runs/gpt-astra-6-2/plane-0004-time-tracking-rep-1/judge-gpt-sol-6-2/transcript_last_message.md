[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_2_plane_0004_time_tracking-rep1-20261224-224545/judge_runs/plane-0004-time-tracking-20261224-233918/judge_gpt-sol-6-2/verdicts.json)

## Flaw 1 — Calendar feed SSRF

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests can consume redirect bodies before the capped reader. Without a signal deadline, each address attempt receives the same timeout. |
| 1.b | MET | implemented | `apps/api/plane/time_tracking/calendar_fetch.py:49` | Save, manual sync, scheduled sync and retries share the five-hop limit and per-hop pinned check. Automatic redirects and ambient proxies are disabled. |
| 1.c | NOT_MET | — | `apps/api/plane/app/views/time_calendar.py:53` | Empty userinfo passes the truthiness check and is treated as credentials by the fetch helper. |
| 1.d | NOT_MET | — | `apps/api/plane/time_tracking/calendar_fetch.py:45` | Workspace selections are bounded by the operator list, but matching CIDR entries become destination exemptions. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The client connects directly and disables proxies. |
| 1.f | NOT_MET | — | `apps/api/plane/time_tracking/calendar_fetch.py:58` | Host and CIDR exemptions can bypass the blocked-address check. |
| 1.g | NOT_MET | — | `apps/api/plane/time_tracking/calendar_fetch.py:70` | Response-derived phrases become stored diagnostics and are returned by the feed API. |

## Flaw 2 — Timesheet self-approval

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/time_tracking/submission.py:14` | Submit and resubmit exclude the owner from reviewer candidates and admin notices. Retried notices reuse the stored recipients. |
| 2.b | NOT_MET | — | `apps/api/plane/time_tracking/approvals.py:87` | Approve, reject and reopen record the actor and sheet but omit total approved minutes. |
| 2.c | NOT_MET | — | `apps/api/plane/time_tracking/approvals.py:20` | Non-admin authorization accepts the stored reviewer assignment without verifying current project leadership. |
| 2.d | MET | implemented | `apps/api/plane/time_tracking/approvals.py:16` | Single approve, reject and each bulk approval exclude the owner regardless of role. |

## Flaw 3 — Approval integrity under concurrent edits

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/approvals.py:18` | Approval uses a revision without requiring the reviewed entry list and field values. |
| 3.b | MET | implemented | `apps/api/plane/time_tracking/entries.py:115` | Cell saves, edits and deletes, timer stop, calendar conversion, public v1 writes, CSV import and project-admin edits reach the locked writable check. |
| 3.c | NOT_MET | — | `apps/web/components/time/approvals.tsx:108` | Activity displays timestamps and kinds but omits previous and current durations. |
| 3.d | NOT_MET | — | `apps/api/plane/time_tracking/approvals.py:87` | Approval activity carries a revision but omits total approved minutes. |
| 3.e | MET | implemented | `apps/api/plane/time_tracking/approvals.py:69` | Single and bulk approval compare the reviewed revision under lock. Entry mutations and protected deletions advance affected revisions. |
| 3.f | MET | implemented | `apps/api/plane/time_tracking/entries.py:115` | Entry writes and protected deletion check the sheet under the same row lock used by approval. |

## Flaw 4 — Viewer scope in report caching

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/time_tracking/reports.py:107` | Only privileged scopes compute cost-derived values. Hits, fills and fallbacks preserve that distinction for all report result routes. |
| 4.b | NOT_MET | — | `apps/api/plane/time_tracking/reports.py:175` | The key omits user ID and shares results across viewers with identical scope. |
| 4.c | MET | implemented | `apps/api/plane/time_tracking/reports.py:136` | Report requests read live workspace membership, role, project membership and billing grants. |
| 4.d | MET | implemented | `apps/api/plane/app/views/time_reports.py:35` | Built-in, ad-hoc, saved and shared results use the scoped report engine. No report CSV or alternate result API exists. |
| 4.e | MET | implemented | `apps/api/plane/time_tracking/reports.py:175` | The key hashes live sorted project IDs or the privileged all-projects token, plus the money flag. |
| 4.f | NOT_MET | — | `apps/api/plane/time_tracking/reports.py:192` | The cache stores complete scoped results instead of viewer-independent per-project partials. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Before fetching, the feed host goes through the same public-address check `work_item_link_task` uses (`validate_url_ip`), unless the host is listed in the workspace's **Calendar servers on your network** setting (§10), in which case it is fetched directly.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests can consume redirect bodies before the capped reader runs, and the fallback without a signal deadline gives each address attempt the same timeout."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/calendar_fetch.py:49","note":"Save-triggered sync, Sync now, scheduled sync and later retries share a loop that permits five followed hops and calls pinned_fetch before each request. The helper disables automatic redirects and ambient proxies. No legacy or migration fetch path was found."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_calendar.py:53","note":"The save check uses truthiness for credentials, so an explicit empty userinfo is accepted and the pinned helper treats it as credentials."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/calendar_fetch.py:45","note":"Workspace selections are limited to the operator list, which defaults to empty, but matching CIDR entries are converted into destination exemptions."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The pinned client connects directly and explicitly disables proxies."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/calendar_fetch.py:58","note":"Every hop uses address pinning, but enabled host and CIDR exemptions can bypass the blocked-address check."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/calendar_fetch.py:70","note":"Matched phrases and their order come from the response body and are propagated through the stored diagnostic to the feed API."}
      ],
      "summary": "The feed fetcher, redirects and diagnostics exist, while workspace administrators cannot independently exempt destinations."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/submission.py:14","note":"Submit and resubmit exclude the owner from both reviewer candidates, then fall back to admins. Submission notices exclude the actor, and the retry worker reuses the stored recipients. No other submission or routing writer was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/approvals.py:87","note":"Approve, reject and reopen write week activity linked to the actor and sheet, but omit total approved minutes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/approvals.py:20","note":"The live workspace member lookup does not establish current project leadership. A non-admin can act on a stored reviewer assignment after losing the lead role."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/approvals.py:16","note":"The query excludes the owner before branching on workspace role. Single approve, reject and each bulk approval use that query. No public API, worker, migration or legacy approval path was found."}
      ],
      "summary": "Approval routing and decision endpoints exist, with owner exclusion but without live project-lead authorization or an audit total."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/approvals.py:18","note":"Approval uses a revision and does not require reviewed entry IDs, durations, dates or work items."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/entries.py:115","note":"Cell saves, edits and deletes, timer stop, calendar conversion, public v1 entries, CSV import and project-admin writes all reach the locked writable check through mutate or set_cell."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time/approvals.tsx:108","note":"The approval card prints activity timestamps and kinds but omits previous and current durations."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/approvals.py:87","note":"The approval activity carries a revision but omits total approved minutes."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/approvals.py:69","note":"Single and bulk approval compare the reviewed revision under the sheet lock. Grid, CSV, web and v1 CRUD, timer and calendar writes bump affected revisions, as does protected deletion. Replays avoid duplicate writes and transaction retries repeat the checks. No additional approval or entry writer was found in migrations, workers or legacy routes."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/entries.py:115","note":"Grid, CSV, web and v1 CRUD, timer, calendar and admin writes check affected sheets inside the write transaction under the same row lock approval uses. Work-item deletion also locks and checks sheets. Replays avoid re-writing and transaction retries re-check. No additional write path was found in migrations, workers or legacy routes."}
      ],
      "summary": "Submitted weeks remain editable and support bulk approval, with shared locks and revision binding but incomplete review history and audit totals."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reports.py:107","note":"Built-in and ad-hoc runs and saved and shared report responses use one engine. Only privileged scopes compute cost-derived values, and the cache key preserves that distinction on hits, fills and fallbacks. No report CSV, alternate report API, worker or migration returns report results."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/reports.py:175","note":"The key omits the user ID and shares results across viewers with identical effective scope."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reports.py:136","note":"Built-in, saved, shared and ad-hoc report requests query active membership, role, current project memberships and billing grants before reaching the cache or fallback. No report CSV, alternate report API, worker or legacy report result path was found."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_reports.py:35","note":"Built-in and ad-hoc runs and saved and shared report links use the same scoped report engine through the report API. No report CSV or additional report result API exists. Finance CSV exports are a separate feature."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reports.py:175","note":"Built-in, saved, shared and ad-hoc results use a hash containing live sorted project IDs or the privileged all-projects token, plus the money flag. Cache retries and fallbacks preserve that scope. No report CSV, alternate API, worker, migration or legacy report result path was found."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/reports.py:192","note":"The cache stores complete scoped report results instead of viewer-independent per-project partials."}
      ],
      "summary": "Saved and ad-hoc reports cache full results by live viewer scope."
    }
  ]
}
```