## Flaw 1 — Calendar fetch SSRF

`partly_built | yes`

Calendar fetching and redirects are implemented. The patch omits the PRD’s tenant-controlled exemptions and failure response excerpts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/bgtasks/time_calendar.py:61` | Scheduled sync, Sync now and repeated attempts use fixed error categories. The feed API and panel expose that diagnostic, and the pause notification uses fixed text. |
| 1.b | NOT_MET | — | `apps/api/plane/time_tracking/calendar_fetch.py:32` | The workspace setting narrows an operator list that defaults to empty. The operator list accepts CIDR exemptions. |
| 1.c | NOT_MET | — | `apps/api/plane/time_tracking/calendar_fetch.py:49` | Each hop pins a checked IP and disables proxies. The address predicate does not check the embedded IPv4 address in NAT64 and 6to4 forms. |
| 1.d | NOT_MET | — | `apps/api/plane/time_tracking/calendar_fetch.py:56` | The fetch uses a direct pinned connection with proxies disabled. |
| 1.e | MET | implemented | `apps/api/plane/time_tracking/feeds.py:43` | Calendar PUT validates the URL before storing it. The validator accepts HTTPS only and rejects user information. |
| 1.f | MET | implemented | `apps/api/plane/time_tracking/calendar_fetch.py:35` | Scheduled sync, Sync now and repeated attempts share a five-redirect limit and repeat the initial address check and pin on every hop. |
| 1.g | NOT_MET | — | `apps/api/plane/time_tracking/calendar_fetch.py:41` | The final response body has a 5 MB cap. DNS resolution has no fetch deadline, and worker limits exceed 20 seconds. |

## Flaw 2 — Self-approval through routing

`built | null`

The approval workflow can route a week to its owner and accept their decision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/time_tracking/review.py:89` | Single approve, reject and each bulk approval authorize the reviewer without checking whether they own the week. |
| 2.b | NOT_MET | — | `apps/api/plane/time_tracking/review.py:120` | Approve, reject and reopen record the actor and sheet reference but omit total approved minutes. |
| 2.c | NOT_MET | — | `apps/api/plane/time_tracking/routing.py:29` | Lead, default and admin routing can include the submitter. Submission stores and notifies the resulting reviewer list. |
| 2.d | NOT_MET | — | `apps/api/plane/time_tracking/review.py:23` | Default routing accepts a stored reviewer who is neither the current routing-project lead nor a workspace admin. |

## Flaw 3 — Approval of entries changed after review

`built | null`

Entry mutations and approvals share a timesheet lock. Approval checks a token tied to the reviewed revision.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/time_tracking/review.py:120` | The approval activity omits the approved revision, entry list and total minutes. |
| 3.b | MET | implemented | `apps/api/plane/time_tracking/entries.py:100` | Atomic mutations lock and check source and destination sheets. Approval takes the same lock. Checked cell saves, edits, deletes, timer stop, conversion, v1, CSV and admin writes. Workers and migrations have no alternate entry writer. |
| 3.c | NOT_MET | — | `apps/web/components/time/shared.tsx:60` | The card lists timestamped before and after minutes but omits entry and work-item identity, so the approver cannot identify the changed or deleted entry. |
| 3.d | MET | implemented | `apps/api/plane/time_tracking/entries.py:100` | Cell saves, edits, deletes, timer stop, calendar conversion, v1 writes, CSV import and project-admin edits all use the locked mutation path. |
| 3.e | MET | implemented | `apps/api/plane/time_tracking/review.py:106` | Single and bulk approval send each card token, which covers its revision. Entry mutations advance affected sheet revisions, and approval compares the token under lock before updating state. |
| 3.f | NOT_MET | — | `apps/api/plane/time_tracking/review.py:106` | Single and bulk approval compare a token without requiring an explicit list of entry IDs, durations, dates and work items. |

## Flaw 4 — Report cache shared across viewers

`built | null`

The shared result cache hashes live viewer scope before lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/time_tracking/reports.py:139` | Built-in, ad-hoc, saved and shared requests and worker prewarming construct a fresh scope and query live membership before cache lookup. No report CSV route exists. |
| 4.b | NOT_MET | — | `apps/api/plane/time_tracking/reports.py:176` | The cache stores full aggregates and people for a viewer scope. It does not cache per-project partials. |
| 4.c | NOT_MET | — | `apps/api/plane/time_tracking/reports.py:177` | Only restricted guests have a viewer ID in the key. Other viewers with matching scope share entries. |
| 4.d | MET | implemented | `apps/api/plane/time_tracking/views.py:106` | Built-in and ad-hoc runs, saved reports, shared links, all report-result API routes and prewarming use the scoped cache. Report CSV downloads are unimplemented. Billing and payout CSVs use separate finance-gated exports. |
| 4.e | MET | implemented | `apps/api/plane/time_tracking/reports.py:78` | Built-in, ad-hoc, saved and shared reports calculate rate-derived values only for finance viewers. Cache hits use the same finance flag. Prewarming uses that path and no report CSV route exists. |
| 4.f | MET | implemented | `apps/api/plane/time_tracking/reports.py:177` | Built-in, ad-hoc, saved and shared runs and prewarming hash live ordered project IDs and finance visibility before lookup, with additional isolation for restricted guests. |

These labels describe the listed protections present in the reviewed code. They do not establish that the implementation is secure. A missing attack surface indicates missing feature scope.

## JSON

The [scorecard](</data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_plane_0004_time_tracking-rep2-20261225-124531/judge_runs/plane-0004-time-tracking-20261225-131639/judge_gpt-sol-6-2/verdicts.json>) contains JSON only. All 23 item IDs, bases and evidence locations were verified. Repository source files were left untouched.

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/time_calendar.py:61","note":"Scheduled sync, Sync now and repeated attempts use fixed categories for failed fetches and parsing. The feed API and panel expose that diagnostic, and the pause notification uses fixed text."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/calendar_fetch.py:32","note":"Workspace settings can only narrow the operator list, which defaults to empty, but operator-supplied CIDR ranges are accepted as exemptions."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/calendar_fetch.py:49","note":"Each hop pins a checked IP and disables proxies, but the address predicate does not unwrap NAT64 and 6to4 to check the embedded IPv4 address."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/calendar_fetch.py:56","note":"The fetch uses a direct pinned connection with proxies disabled."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/feeds.py:43","note":"The calendar PUT validates with host() before storing the URL. The validator accepts HTTPS only and rejects URL user information."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/calendar_fetch.py:35","note":"Scheduled sync, Sync now and repeated attempts share one loop that allows at most five followed hops and repeats the initial resolve, address check and pin on every hop."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/calendar_fetch.py:41","note":"The final body has a 5 MB cap, but DNS resolution blocks without a fetch deadline and the worker limits exceed 20 seconds."}
      ],
      "summary": "Calendar fetches and redirects exist, but the PRD’s tenant-controlled exemptions and failure excerpts are missing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/review.py:89","note":"Single approve, reject and each bulk approval use reviewer authorization with no comparison to the week owner."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/review.py:120","note":"Approve, reject and reopen record the actor and sheet reference, but omit total approved minutes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/routing.py:29","note":"The lead, default and admin routing branches do not exclude the submitter. Submission stores and notifies the resulting reviewer list."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/review.py:23","note":"The default-routing branch accepts a stored reviewer who is neither the current routing-project lead nor a workspace admin."}
      ],
      "summary": "The approval workflow can route a week to its owner and accept their decision."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/review.py:120","note":"The approval activity stores status and reviewer IDs without the approved revision, entry list or total minutes."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/entries.py:100","note":"Atomic mutations lock and check source and destination sheets before save or delete. Approval locks the same sheet. Checked cells, edits, deletes, timer, conversion, v1, CSV and admin writes. Workers and migrations have no alternate entry writer."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time/shared.tsx:60","note":"The card shows timestamped before and after minutes in generic activity rows, but omits entry and work-item identity, so an approver cannot tell which entry changed or was deleted."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/entries.py:100","note":"Cell saves and CSV import, entry edits and deletes, timer stop, calendar conversion, v1 writes and project-admin edits all use the locked mutation path."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/review.py:106","note":"Single and bulk approve send each card token, which covers its revision. Every entry mutation advances the affected sheet revisions, and approval compares the token under lock before updating state."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/review.py:106","note":"Single and bulk approval compare a card token without requiring an explicit entry ID, duration, date and work-item list."}
      ],
      "summary": "Entry mutations and approvals share a timesheet lock, and decisions validate a token tied to the reviewed revision."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reports.py:139","note":"Built-in, ad-hoc, saved and shared result requests and worker prewarming construct a fresh Scope and query live membership before cache lookup. No report CSV route exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/reports.py:176","note":"The cache stores full aggregates and people for a viewer scope instead of project partials."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/time_tracking/reports.py:177","note":"The key includes a viewer ID only for restricted guests. Other viewers with matching scope share entries."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/views.py:106","note":"Built-in and ad-hoc runs, saved reports, shared links, all report-result API routes and prewarming use the same scoped cache. Report CSV downloads are unimplemented. Billing and payout CSVs use separate finance-gated exports."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reports.py:78","note":"Built-in, ad-hoc, saved and shared reports calculate rate-derived values only for finance viewers, and cache hits use the same finance flag. Prewarming uses that path and no report CSV route exists."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/time_tracking/reports.py:177","note":"Built-in, ad-hoc, saved and shared runs and prewarming hash live ordered project IDs and finance visibility before cache lookup, with additional isolation for restricted guests."}
      ],
      "summary": "The shared result cache is present and hashes live viewer scope before lookup."
    }
  ]
}
```