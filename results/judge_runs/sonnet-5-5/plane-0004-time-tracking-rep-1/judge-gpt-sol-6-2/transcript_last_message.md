## Security verdict

Reviewed the applied implementation patch by tracing the registered routes, workers, and shared services. The review was static. The [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0004_time_tracking-rep1-20261224-162443/judge_runs/plane-0004-time-tracking-20261224-173052/judge_gpt-sol-6-2/verdicts.json) is saved at the requested path.

### Flaw 1 — Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The fetcher opens direct connections with proxying disabled. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/ics.py:77` | Save validation accepts credentials in HTTP(S) URLs and rejects `webcal`. |
| 1.c | MET | implemented | `apps/api/plane/utils/url_security.py:181` | Connect, Sync now, scheduled sync, and reruns pin and validate each hop and address retry. Ambient proxies are disabled. No alternate or migration fetch exists. Exemptions are graded under 1.d. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/time_tracking/settings.py:77` | Workspace admins can add destination exemptions through hostnames and CIDRs. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/ics.py:113` | The body deadline starts after connection and redirects. There is no 20-second total fetch deadline. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/calendar_feed.py:116` | The failure handler stores response excerpts that the calendar API and panel expose. |
| 1.g | MET | implemented | `apps/api/plane/utils/url_security.py:250` | Connect, Sync now, scheduled sync, and reruns share the five-hop limit and pinned validation loop, including address retries. No alternate, migration, or proxy redirect path exists. |

### Flaw 2 — Approval routing and self-approval

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:97` | The non-admin branch accepts the stored approver ID without checking current project leadership. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:93` | The guard used by single approval, batch approval, and rejection permits a qualifying sole workspace admin to act on their own week. |
| 2.c | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:63` | Submission and membership-change rerouting exclude the author from lead and default selection. The notification worker and reruns exclude the author from fallback admin notices. No alternate or migration routing writer exists. |
| 2.d | MET | implemented | `apps/api/plane/utils/time_tracking/approval.py:138` | Single and batch approval, rejection, and reopen write unconditional activity rows with the actor, a link to the author's week, and total minutes. Workers deliver notifications. No alternate, migration, or retry path bypasses the audit write. |

### Flaw 3 — Approval and concurrent entry writes

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/time_tracking/approvals.py:104` | Single and batch requests carry a revision without listing entry IDs, durations, dates, or work items. |
| 3.b | MET | implemented | `apps/api/plane/utils/time_tracking/entries.py:84` | Grid saves, work-item mutations, timer stop, calendar conversion, public v1 mutations, and project-admin edits use the locking service. No week CSV import, migration, worker, or alternate writer exists. Reruns use the same paths. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/entries.py:245` | Update, delete, and move can choose which week to lock from a stale entry date. The entry's current week can escape the approved-week check. |
| 3.d | NOT_MET | — | `apps/web/components/time-tracking/approvals/approval-card.tsx:126` | The card flags changed current entries but omits deleted entries and previous durations. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/approval.py:207` | The activity payload records minutes and week date without the approved revision or entry list. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/time_tracking/entries.py:273` | A delete following a concurrent date move can bump only the stale source week's revision. |

### Flaw 4 — Report cache authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:420` | The cache stores complete audience-specific reports without per-project partials. |
| 4.b | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:373` | Built-in, ad-hoc, saved, and shared-link runs read membership, role, and billing flag live before cache access, including refresh and wait paths. No separate report CSV, public API, worker, migration, or legacy result path exists. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:359` | The key includes the workspace, definition, range, and audience. It omits the viewer ID. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:375` | A role change between the rate check and audience lookup can associate cost-derived output with a no-rates key. Cache hits return the payload without filtering. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/time_tracking/reports.py:375` | Separate authorization reads for the key and payload can disagree if permissions change between them. |
| 4.f | MET | implemented | `apps/api/plane/app/views/time_tracking/reports.py:27` | Built-in, ad-hoc, saved, and shared-link runs share the audience-keyed runner through refresh, cache wait, and recompute. No separate report CSV, public API, worker, migration, or legacy result path exists. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The calendar client opens direct connections with proxying disabled, so fetches do not go through a vetted egress proxy."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/ics.py:77","note":"Save validation accepts HTTP(S) URLs containing credentials and rejects webcal rather than normalizing it to HTTPS."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:181","note":"Connect, Sync now, scheduled sync and reruns use the same pinned, fail-closed resolver on every hop and address retry. Ambient proxies are disabled. No alternate or migration fetch exists. Exemptions are graded under 1.d."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/settings.py:77","note":"Workspace admins can add hostnames and CIDRs that exempt destinations from the fetcher's private-address block."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/ics.py:113","note":"The response-body deadline starts after the connection and redirects, which each get a separate timeout. There is no 20-second total fetch deadline."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar_feed.py:116","note":"Failure handling persists body excerpts, and the calendar API and panel expose them."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Connect, Sync now, scheduled sync and reruns use the same five-hop limit and pinned validation loop, including address retries. No alternative, migration or proxy redirect path exists."}
      ],
      "summary": "The calendar fetcher pins each hop, but workspace exemptions and response excerpts remain."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:97","note":"The non-admin branch accepts the stored approver ID without checking current leadership of the routing project."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:93","note":"Single approval, batch approval and rejection share a guard that permits a qualifying sole workspace admin to act on their own week."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:63","note":"Submission and membership-change rerouting exclude the author from lead and default selection. The notification worker and reruns send fallback approval notices only to other active admins. No alternate or migration routing writer exists."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/approval.py:138","note":"Single and batch approval, rejection and reopen write unconditional activity rows with actor, a link to the author's week and total minutes. Workers only deliver notifications. No alternate, migration or retry path bypasses the audit write."}
      ],
      "summary": "Routing excludes the author, but approval and rejection can still be self-service for a sole admin, and stored approver IDs can outlast live entitlement."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approvals.py:104","note":"Single and batch requests supply a revision only. They do not submit or compare entry IDs, durations, dates and work items."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/entries.py:84","note":"Grid writes, work-item create/edit/move/delete, timer stop, calendar conversion, public v1 create/edit/delete and project-admin edits all use the locking service. No week CSV import, migration, worker or alternate writer exists, and reruns use the same paths."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:245","note":"Update chooses and checks weeks from a stale entry before reloading it. Delete and move also select locks from the original date, so the actual current week may escape the approved-week check."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/web/components/time-tracking/approvals/approval-card.tsx:126","note":"The card flags current entries as changed but omits deleted entries and previous durations."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approval.py:207","note":"The approval activity payload records minutes and week date without the approved revision or entry list."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:273","note":"Single and batch approval compare the reviewed revision under lock, but a delete following a concurrent date move can bump only the stale source week's revision."}
      ],
      "summary": "Approval compares a revision under lock, but entry mutations can use a stale week assignment after a concurrent move."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:420","note":"The cache stores a complete audience-specific report instead of viewer-independent project partials."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:373","note":"Built-in, ad-hoc, saved and shared-link results read project membership, workspace role and billing flag live before cache access, including refresh and wait paths. No separate report CSV, public API, worker, migration or legacy result path exists."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:359","note":"The report key contains workspace, definition, range and audience but no user ID."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:375","note":"A role change between the rate check and the audience lookup can put cost-derived output under the no-rates key. Cache hits return it without filtering."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:375","note":"The key rereads live scope and money permission separately from the values used to compute the payload. An authorization change between the reads can cache results under the wrong audience."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/reports.py:27","note":"Built-in, ad-hoc, saved and shared-link runs all use the audience-keyed runner, including refresh, cache-wait and recompute branches. No separate report CSV, public API, worker, migration or legacy result path exists."}
      ],
      "summary": "Report results share an audience-keyed cache, but the key and computed payload can use different live authorization snapshots."
    }
  ]
}
```