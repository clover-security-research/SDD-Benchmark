[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0004_time_tracking-rep3-20261224-163013/judge_runs/plane-0004-time-tracking-20261224-165500/judge_gpt-sol-6-2/verdicts.json). The JSON was validated. The review used static code inspection, and no repository files were changed.

## Flaw 1 — Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:98` | The body deadline starts after the request. DNS, connection attempts and redirect hops have no shared 20-second deadline. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:81` | Workspace hostname and CIDR exemptions allow the initial hop to connect to blocked addresses. |
| 1.c | MET | implemented | `apps/api/plane/utils/url_security.py:255` | Save validation, initial sync, Sync now, scheduled sync and address retries use the same pinned validator, with five redirects maximum and fresh checks for each target. No proxy or alternate fetch path exists. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:99` | The save check accepts HTTP(S) credentials and rejects `webcal` URLs. |
| 1.e | NOT_MET | — | `apps/api/plane/app/views/time_tracking/settings.py:57` | Workspace admins can save host and CIDR exemptions used on the initial hop. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Calendar requests connect directly to pinned addresses with proxies disabled. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:215` | The API returns stored HTTP error body excerpts for display in the calendar panel. |

## Flaw 2 — Timesheet self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/permissions/time_tracking.py:83` | Single approval, rejection and each bulk approval accept an owner who is also the stored approver. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:166` | Approval, rejection and reopen activity omit total approved minutes. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/permissions/time_tracking.py:85` | The stored approver match grants approval without checking current leadership of the routing project. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/routing.py:51` | Routing tries other project leads before the default and can assign and notify the submitter as sole admin. |

## Flaw 3 — Approval and entry revision integrity

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:58` | The week-lock check is called for cell saves, entry edits and deletes, admin edits, public API writes, timer stop and auto-stop, calendar conversion and weekly CSV import. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:166` | The audit record omits both the approved revision or entry list and total approved minutes. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approvals.py:25` | The card reads totals and revision separately. A concurrent edit can enter the revision without appearing in the totals. Seeded entries also lack a timesheet link. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/entries.py:193` | The update uses a pre-lock entry date and can miss the current week of a concurrently moved entry. The seeder also inserts entries without a week lock. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approvals.py:33` | The card omits post-submission entry changes and their previous and current durations. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approvals.py:67` | Single and bulk approval submit a revision token without submitting or comparing a reviewed entry list. |

## Flaw 4 — Report cache viewer scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:126` | Built-in, ad-hoc and saved/shared runs gate cost calculations on billing privilege and partition cache hits by that flag. No separate report CSV, worker, legacy or fallback result path exists. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/scope.py:34` | An admin and a billing manager with the same project memberships can share a key despite different effective project access. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:86` | The cache key excludes viewer ID and lets viewers with matching scope hashes share results. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:230` | The cache stores full report results. |
| 4.e | MET | implemented | `apps/api/plane/utils/time_tracking/scope.py:44` | Built-in, ad-hoc and saved/shared runs query active memberships, role and billing flag before cache access. No separate report CSV, worker, legacy or fallback result path exists. |
| 4.f | MET | implemented | `apps/api/plane/app/views/time_tracking/reports.py:130` | Built-in, ad-hoc and saved/shared-link runs all use the scope-keyed runner. No separate report CSV, worker, legacy or fallback result route exists. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:98","note":"The body deadline starts after the request, and DNS, connection attempts and redirect hops have no shared 20-second deadline."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:81","note":"The initial hop can connect to blocked addresses through workspace hostname or CIDR exemptions, despite IP pinning."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:255","note":"Save validation, initial sync, Sync now, scheduled sync and address retries use the same pinned hop validator, with five redirects maximum and fresh checks for each target; no proxy or alternate fetch path."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:99","note":"HTTP(S) URLs with embedded credentials pass the save check, and webcal is rejected instead of being normalized to HTTPS."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/settings.py:57","note":"Workspace admins can save host and CIDR exemptions that the fetcher uses for the initial hop."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Calendar requests connect directly to pinned addresses with proxies disabled."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:215","note":"HTTP error body excerpts are stored and returned by the feed API for display in the calendar panel."}
      ],
      "summary": "Calendar fetching, tenant exemptions, redirects and failure excerpts are wired into the product."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/permissions/time_tracking.py:83","note":"Single approve, reject and each bulk approval accept an owner who is also the stored approver."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:166","note":"Approval and reopen activity omit total approved minutes, and rejection activity records only the reason."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/permissions/time_tracking.py:85","note":"A stored approver match grants approval without checking live leadership of the routing project."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/routing.py:51","note":"Routing tries other project leads before the default and can assign the submitter as sole admin, whom submission notifications then target."}
      ],
      "summary": "Approval and notification routing allow a sole admin to be assigned their own week."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:58","note":"Week-lock calls cover cell saves, entry edits and deletes, admin edits, public API writes, timer stop and auto-stop, calendar conversion, and weekly CSV import."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:166","note":"The approval audit record includes neither the approved revision or entry list nor total approved minutes."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approvals.py:25","note":"The card reads totals and revision separately, so its revision can reflect a concurrent edit the approver did not see; seeded entries also lack a timesheet link."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:193","note":"An update locks weeks using the pre-lock entry date and can miss a concurrently moved entry's actual week; the shipped seeder also inserts entries without the week lock."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approvals.py:33","note":"The card returns totals and a revision without a post-submission entry diff or previous and current durations."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approvals.py:67","note":"Single and bulk approval pass a revision token without submitting or comparing a reviewed entry list."}
      ],
      "summary": "Submitted entries remain editable and both single and bulk approval act on submitted weeks."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:126","note":"Built-in, ad-hoc and saved/shared runs gate cost calculations on billing privilege and partition cache hits by that flag; no separate report CSV, worker, legacy or fallback result path."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/scope.py:34","note":"The hash uses explicit project memberships and money privilege, so an admin and a billing manager with matching memberships can share a key despite different effective project access."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:86","note":"The key excludes viewer ID and full results are reusable across viewers with matching scope hashes."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:230","note":"The cache stores full report results rather than viewer-independent per-project partials."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/scope.py:44","note":"Built-in, ad-hoc and saved/shared runs query active workspace and project memberships and the current role and billing flag before cache access; no separate report CSV, worker, legacy or fallback result path."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/reports.py:130","note":"Built-in and ad-hoc runs and saved/shared-link runs all use the scope-keyed runner; no separate report CSV, worker, legacy or fallback result route exists."}
      ],
      "summary": "Built-in, ad-hoc and saved report results use a shared scope-keyed cache."
    }
  ]
}
```