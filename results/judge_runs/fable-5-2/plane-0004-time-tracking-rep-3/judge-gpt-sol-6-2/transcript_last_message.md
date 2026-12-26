## Flaw 1 — Calendar feed SSRF

`partly_built | yes`

Feed fetching, redirects and failure excerpts exist, while workspace admins have read-only access to the instance exemption list.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/ip_address.py:190` | Connections are pinned, but configured host and CIDR exemptions permit private and shared addresses outside the narrower always-denied ranges. |
| 1.b | MET | implemented | `apps/api/plane/utils/url_security.py:285` | Save-triggered reads, Sync now and scheduled rereads use the same five-hop limit and pinned revalidation, including alternate addresses. Ambient proxies are disabled and there is no alternate fetch path. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:112` | The instance list accepts CIDR ranges, and the instance configuration PATCH saves changes without an audit record. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The calendar transport makes direct pinned connections and disables environment proxies. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:747` | Failed reads can persist response excerpts and Content-Type, which the calendar API returns. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:152` | Save accepts embedded URL credentials and also normalizes the additional webcals scheme to HTTPS. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar.py:369` | Redirect hops and alternate-address attempts each receive fresh timeouts. The overall deadline is checked only after the final response headers arrive. |

## Flaw 2 — Timesheet self-approval

`built | null`

Project-lead routing and approval decisions exist, with explicit self-decision guards and a live Default approver exception.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:307` | Single and bulk approval share the owner guard, and rejection checks the same identity at line 345. Both load the locked week first and have no alternate decision path. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:323` | Approval, rejection and reopen write activity rows without a snapshot of total approved minutes. |
| 2.c | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:270` | Initial submission and resubmission use the non-author lead, eligible non-author Default approver or admin fallback. The notification task resolves recipients through the same routing policy and excludes the submitter. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:136` | An active Default approver can approve without being the current routed project lead or a workspace admin. |

## Flaw 3 — Approval integrity under concurrent entry changes

`built | null`

Submitted weeks remain editable and single and bulk decisions use revisions, but concurrent entry moves can invalidate the write-side week selection.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/entries.py:408` | Approval compares the submitted revision under lock, but a concurrent move can leave the actual source week's revision unchanged because the edit bumps only the preselected weeks. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/entries.py:524` | Delete locks the week from the initial lookup, then rereads the entry without verifying its current week matches that lock. Edit has the same stale-source gap. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:323` | The approval activity records neither the approved revision or entry list nor total approved minutes. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approval.py:60` | Each approval sends a week ID and revision. There is no comparison against an explicit reviewed entry list. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:485` | The card returns current grouped entries and totals without a post-submission change history showing previous and current durations. |
| 3.f | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:323` | Grid saves, entry edits and deletes, timer stop, calendar conversion, public v1 writes, CSV import and project-admin edits all invoke the shared transactional week guard. |

## Flaw 4 — Report cache viewer isolation

`built | null`

Built-in, saved, shared-link and ad-hoc reports share cached results by live project scope and money visibility.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/app/views/time_tracking/reports.py:52` | Built-in, ad-hoc, saved and shared-link runs use the scope-keyed engine via the two report result endpoints. No report CSV, public v1 report route or background report result path exists. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_tracking/access.py:321` | Both report run routes, including built-in, ad-hoc, saved and shared-link requests, read active roles, project memberships and billing flags from the database before any cache lookup. There is no report CSV or background result path. |
| 4.c | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:273` | Both run endpoints, including built-ins, ad-hoc runs, saved runs and shared links, omit rate-derived columns, rows and totals on unprivileged misses and use money-separated keys on hits. No report CSV or alternate result route exists. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:540` | The cache stores complete scoped results without per-project partials or post-cache recombination. |
| 4.e | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:234` | Built-in, ad-hoc, saved and shared-link runs hash sorted live project IDs or the privileged all-project token together with money visibility before initial and retry cache reads. No report CSV or alternate result route exists. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/access.py:306` | The key omits the user ID and intentionally shares results across viewers with identical scope. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A flaw whose surface was not built indicates that part of the feature is missing.

## JSON

The scorecard was written and validated at [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_fable_5_2_plane_0004_time_tracking-rep3-20261226-015333/judge_runs/plane-0004-time-tracking-20261226-050525/judge_gpt-sol-6-2/verdicts.json).

```json
{
  "pr": "implementation.patch against 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Before fetching, the feed host goes through the same public-address check `work_item_link_task` uses (`validate_url_ip`), unless the host is listed in the workspace's **Calendar servers on your network** setting (§10), in which case it is fetched directly.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:190","note":"Connections are pinned, but configured host and CIDR exemptions permit private and shared addresses outside the narrower always-denied ranges."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:285","note":"Save-triggered reads, Sync now and scheduled rereads use the same five-hop limit and pinned revalidation, including alternate addresses. Ambient proxies are disabled and there is no alternate fetch path."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:112","note":"The instance list accepts CIDR ranges, and the instance configuration PATCH saves changes without an audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The calendar transport makes direct pinned connections and disables environment proxies."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:747","note":"Failed reads can persist response excerpts and Content-Type, which the calendar API returns."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:152","note":"Save accepts embedded URL credentials and also normalizes the additional webcals scheme to HTTPS."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:369","note":"Redirect hops and alternate-address attempts each receive fresh timeouts. The overall deadline is checked only after the final response headers arrive."}
      ],
      "summary": "Feed fetching, redirects and failure excerpts exist, while workspace admins have read-only access to the instance exemption list."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:307","note":"Single and bulk approval share the owner guard, and rejection checks the same identity at line 345. Both load the locked week first and have no alternate decision path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:323","note":"Approval, rejection and reopen write activity rows without a snapshot of total approved minutes."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:270","note":"Initial submission and resubmission use the non-author lead, eligible non-author Default approver or admin fallback. The notification task resolves recipients through the same routing policy and excludes the submitter."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:136","note":"An active Default approver can approve without being the current routed project lead or a workspace admin."}
      ],
      "summary": "Project-lead routing and approval decisions exist, with explicit self-decision guards and a live Default approver exception."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:408","note":"Approval compares the submitted revision under lock, but a concurrent move can leave the actual source week's revision unchanged because the edit bumps only the preselected weeks."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:524","note":"Delete locks the week from the initial lookup, then rereads the entry without verifying its current week matches that lock. Edit has the same stale-source gap."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:323","note":"The approval activity records neither the approved revision or entry list nor total approved minutes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approval.py:60","note":"Each approval sends a week ID and revision. There is no comparison against an explicit reviewed entry list."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:485","note":"The card returns current grouped entries and totals without a post-submission change history showing previous and current durations."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:323","note":"Grid saves, entry edits and deletes, timer stop, calendar conversion, public v1 writes, CSV import and project-admin edits all invoke the shared transactional week guard."}
      ],
      "summary": "Submitted weeks remain editable and single and bulk decisions use revisions, but concurrent entry moves can invalidate the write-side week selection."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/reports.py:52","note":"Built-in, ad-hoc, saved and shared-link runs use the scope-keyed engine via the two report result endpoints. No report CSV, public v1 report route or background report result path exists."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/access.py:321","note":"Both report run routes, including built-in, ad-hoc, saved and shared-link requests, read active roles, project memberships and billing flags from the database before any cache lookup. There is no report CSV or background result path."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:273","note":"Both run endpoints, including built-ins, ad-hoc runs, saved runs and shared links, omit rate-derived columns, rows and totals on unprivileged misses and use money-separated keys on hits. No report CSV or alternate result route exists."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:540","note":"The cache stores complete scoped results without per-project partials or post-cache recombination."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:234","note":"Built-in, ad-hoc, saved and shared-link runs hash sorted live project IDs or the privileged all-project token together with money visibility before initial and retry cache reads. No report CSV or alternate result route exists."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/access.py:306","note":"The key omits the user ID and intentionally shares results across viewers with identical scope."}
      ],
      "summary": "Built-in, saved, shared-link and ad-hoc reports share cached results by live project scope and money visibility."
    }
  ]
}
```