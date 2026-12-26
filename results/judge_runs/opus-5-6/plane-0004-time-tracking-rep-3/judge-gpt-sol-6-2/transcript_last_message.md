## Flaw 1 — Calendar feed SSRF

`partly_built | yes`

Calendar fetches, redirects and public response excerpts ship. The PRD-required workspace exemption setting was replaced by an instance allowlist.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/calendar_fetch.py:105` | The allowlist accepts CIDRs. Instance configuration changes have no audit record. |
| 1.b | MET | implemented | `apps/api/plane/utils/calendar_fetch.py:234` | Connect, Sync now, scheduled syncs, retries and resumed runs use the same pinned check on each of at most five redirects. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:139` | The transport disables proxies and connects directly. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:188` | Configured hosts or networks can bypass the full address block check. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/calendar_sync_task.py:107` | Public response excerpts can be stored and exposed through the feed serializer. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/calendar_fetch.py:218` | The body deadline starts after connect and redirects. An oversized non-2xx body can still supply an excerpt. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/calendar_fetch.py:149` | URL normalization retains credentials on save. |

## Flaw 2 — Timesheet self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/time_tracking/routing.py:79` | Submit, reopen, edit-triggered and worker reroutes exclude the author from named approval assignments and admin approval notifications. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/routing.py:102` | A current default approver can approve without being the routed project lead or a workspace admin. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/timesheets.py:373` | Approval, rejection and reopen activities omit a snapshot of total approved minutes. |
| 2.d | MET | implemented | `apps/api/plane/utils/time_tracking/timesheets.py:298` | Single approve, each bulk approval and reject check ownership before roles. No alternate decision path was found. |

## Flaw 3 — Approval of changed entries

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/time_tracking/timesheets.py:362` | Entry writes bump the revision. Single and per-week bulk approvals require a matching revision under lock. |
| 3.b | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:199` | Cells, worklog edits and deletes, timers, calendar conversion, public API, CSV imports and admin edits reach locked status checks. |
| 3.c | NOT_MET | — | `apps/web/components/time-tracking/approvals/detail.tsx:196` | The inline change list appears after a stale approval attempt and covers changes since the attempted version. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approval.py:54` | Single and bulk approval requests carry a revision and omit the reviewed entry list. |
| 3.e | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:266` | Entry writes and guarded deletions check status under the same row lock used by approval. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/timesheets.py:373` | The approval activity records the revision and omits total approved minutes. |

## Flaw 4 — Report cache viewer scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:504` | Built-in, ad-hoc, saved and shared-link runs refuse or strip money before cache lookup and computation. |
| 4.b | MET | implemented | `apps/api/plane/app/views/time_tracking/report.py:60` | All report result routes use the scope-keyed runner. No separate report CSV result path was found. |
| 4.c | MET | implemented | `apps/api/plane/utils/time_tracking/access.py:102` | Report runs query active workspace membership, billing status and project access before cache lookup. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:491` | The cache stores complete scoped results instead of per-project partials. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:470` | Full-project viewers with matching scope and finance visibility can share cached results without a user ID in the key. |
| 4.f | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:461` | The runner hashes sorted effective project scope and finance visibility. It also keys own-item restrictions by user. |

The review used static code inspection. The implementation patch was verified against the checkout, and the [scorecard JSON](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_opus_5_6_plane_0004_time_tracking-rep3-20261226-023306/judge_runs/plane-0004-time-tracking-20261226-050000/judge_gpt-sol-6-2/verdicts.json>) was written and validated.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch on 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Before fetching, the feed host goes through the same public-address check `work_item_link_task` uses (`validate_url_ip`), unless the host is listed in the workspace's **Calendar servers on your network** setting (§10), in which case it is fetched directly.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/calendar_fetch.py:105","note":"The self-managed instance allowlist accepts CIDRs and the configuration PATCH at line 79 writes changes without an audit record."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/calendar_fetch.py:234","note":"Connect, Sync now, scheduled syncs, retries and resumed runs use one worker and a five-hop pinned-check loop, with no alternate, migration, error or proxy fetch."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:139","note":"The pinned transport explicitly disables proxies and connects directly."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:188","note":"Calendar fetches pass exemptions that disable or bypass the full address block check for configured hosts or networks on any hop."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/calendar_sync_task.py:107","note":"Failed public responses can have body excerpts persisted and exposed through the feed serializer."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/calendar_fetch.py:218","note":"The body deadline starts after connecting and following redirects, and oversized non-2xx responses can still supply an excerpt."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/calendar_fetch.py:149","note":"Save validates the scheme and maps webcal to HTTPS, but retains URL credentials."}
      ],
      "summary": "Calendar fetches, redirects and public response excerpts ship, while destination exceptions are configured at instance level."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/routing.py:79","note":"Submit, reopen, edit-triggered and worker reroutes exclude the author from both named approvers and admin approval notifications, with no legacy or migration routing path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/routing.py:102","note":"A current default approver who is neither the routed project lead nor a workspace admin can approve."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timesheets.py:373","note":"Approval, rejection and reopen write actor-linked week activities without a total approved minutes snapshot."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/timesheets.py:298","note":"Single approve, each bulk approval and reject compare owner against caller before role checks, with no worker, migration, legacy or fallback decision route."}
      ],
      "summary": "Routing excludes the submitter and decision endpoints reject self-approval, while a live default-approver branch grants authority beyond the listed roles."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/timesheets.py:362","note":"Cell, worklog, timer, calendar, public API, CSV, admin and guarded deletion writes bump the revision, and single and per-week bulk approvals require a matching locked revision."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:199","note":"Cell saves, worklog edits and deletes, timer stop, calendar conversion, public API, CSV imports and admin edits all enter locked status-checked write helpers."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approvals/detail.tsx:196","note":"The inline change list appears after a stale approval attempt and shows changes since the attempted version, rather than all changes since submission."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approval.py:54","note":"Single and bulk approvals accept the week revision without a reviewed entry list or per-entry comparison."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:266","note":"Cell, worklog, timer, calendar, public API, CSV, admin and guarded deletion writes check status under the approval row lock, with no additional worker, migration or fallback writer apart from excluded purges and cascades."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/timesheets.py:373","note":"The approval activity records the revision through add_activity but omits total approved minutes."}
      ],
      "summary": "Submitted weeks remain editable and approval checks a locked revision, while the review card and audit omit required details."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:504","note":"Built-in, ad-hoc, saved and shared-link API runs refuse or strip money before cache lookup and computation, with no separate report CSV, worker, migration or fallback result path."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/report.py:60","note":"Built-in and ad-hoc runs plus saved and shared-link runs share the scope-keyed runner, with no report CSV, worker, migration or legacy result endpoint."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/access.py:102","note":"Built-in, ad-hoc, saved and shared-link requests query active workspace membership, billing flag and project access before cache access, with no separate CSV, worker, migration or legacy result path."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:491","note":"The cache stores complete scoped results rather than viewer-independent per-project partials."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:470","note":"Full-project viewers with identical report scope and finance visibility can reuse entries keyed without a user ID."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:461","note":"Built-in, ad-hoc, saved and shared-link runs hash live sorted effective project scopes and finance visibility, adding user ID for own-item restrictions, with no alternate report result path."}
      ],
      "summary": "Report results are cached by live effective scope and finance visibility, and viewers with matching access can share aggregates."
    }
  ]
}
```