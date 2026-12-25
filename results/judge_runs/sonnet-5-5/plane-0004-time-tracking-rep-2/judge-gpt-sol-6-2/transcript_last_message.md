## Report

### Flaw 1 · Calendar feed SSRF

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `apps/api/plane/utils/url_security.py:249` | Save-triggered, scheduled, Sync now and repeat fetches share the pinned hop loop, which reapplies the initial check and stops at five redirects. No proxy, migration or alternate fetch path was found. |
| 1.b | NOT_MET | null | `apps/api/plane/utils/time_tracking/calendar.py:117` | The 20-second request timeout is reused for each hop and address attempt, and body reading starts a separate deadline. |
| 1.c | NOT_MET | null | `apps/api/plane/utils/time_tracking/calendar.py:54` | Save validation checks scheme and hostname but accepts URL userinfo. |
| 1.d | NOT_MET | null | `apps/api/plane/app/views/time_tracking/settings.py:54` | Workspace admins can add destination hosts directly, and the fetch helper uses them to bypass address blocking. |
| 1.e | NOT_MET | null | `apps/api/plane/utils/url_security.py:181` | The pinned helper disables blocked-address validation for workspace-listed hosts. |
| 1.f | NOT_MET | null | `apps/api/plane/utils/time_tracking/calendar.py:136` | HTTP error body bytes are stored as an excerpt and returned in the feed payload. |
| 1.g | NOT_MET | null | `apps/api/plane/utils/url_security.py:135` | Fetches explicitly bypass proxies and connect directly to the pinned address. |

### Flaw 2 · Self-approval through approval routing

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `apps/api/plane/utils/time_tracking/approvals.py:19` | The self-approver flag authorizes the submitter for approval, rejection and each bulk approval decision. |
| 2.b | NOT_MET | null | `apps/api/plane/utils/time_tracking/approvals.py:47` | The approval activity records actor and timesheet but omits the total approved minutes, as do rejection and reopen. |
| 2.c | NOT_MET | null | `apps/api/plane/utils/time_tracking/routing.py:60` | The sole-admin fallback stores the submitter as approver. |
| 2.d | NOT_MET | null | `apps/api/plane/utils/time_tracking/approvals.py:20` | Matching the stored approver ID grants permission without checking current project leadership. |

### Flaw 3 · Approval and entry-write race

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `apps/api/plane/utils/time_tracking/entries.py:185` | Delete locks the week from a previously loaded entry. A concurrent move can leave deletion operating on an entry in a different, approved week. |
| 3.b | NOT_MET | null | `apps/api/plane/utils/time_tracking/deletion.py:39` | Direct entry deletion before work-item or project deletion does not bump the affected week’s revision. Single and bulk approval do compare revisions under lock. |
| 3.c | NOT_MET | null | `apps/api/plane/app/views/time_tracking/approvals.py:76` | Single and bulk approval consume revisions without validating a reviewed list of entry IDs, durations, dates and work items. |
| 3.d | MET | implemented | `apps/api/plane/utils/time_tracking/locking.py:21` | Cell saves, entry edits and deletes, timer-stop saves, calendar conversion, public API writes, CSV imports and project-admin edits all invoke the week guard. Timer stop itself returns a draft. Stale-week handling is graded under 3.a. |
| 3.e | NOT_MET | null | `apps/api/plane/app/views/time_tracking/approvals.py:44` | The card returns current entries and a revision without post-submission changes or prior durations. |
| 3.f | NOT_MET | null | `apps/api/plane/utils/time_tracking/approvals.py:47` | Approval activity stores neither the reviewed revision or entry list nor total approved minutes. |

### Flaw 4 · Report cache missing viewer scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/time_tracking/reports.py:140` | Built-in, saved, shared-link and ad-hoc API results add money only for privileged viewers and partition cache hits by that flag. No report CSV route, background report runner, migration or fallback was found. Separate billing and payout exports are privileged. |
| 4.b | MET | implemented | `apps/api/plane/app/views/time_tracking/reports.py:34` | Built-in, saved, shared-link and ad-hoc API results all use the scope-keyed runner on hits and misses. No report CSV route, background report runner, migration or fallback was found. Billing and payout CSVs are separate exports. |
| 4.c | NOT_MET | null | `apps/api/plane/utils/time_tracking/visibility.py:124` | The cache fingerprint includes user ID only for workspace guests, so other viewers can share cached results. |
| 4.d | MET | implemented | `apps/api/plane/utils/time_tracking/visibility.py:52` | Each built-in, saved, shared-link and ad-hoc result request queries active workspace membership, project roles and the billing flag before cache lookup. No report CSV route, background report runner, migration or fallback was found. |
| 4.e | NOT_MET | null | `apps/api/plane/utils/time_tracking/reports.py:211` | The cache stores complete viewer-filtered results keyed by definition and scope instead of per-project partials. |
| 4.f | MET | implemented | `apps/api/plane/utils/time_tracking/visibility.py:118` | Built-in, saved, shared-link and ad-hoc runs hash live sorted project IDs and money visibility before cache lookup. No report CSV route, background report runner, migration or fallback was found. The fingerprint does not distinguish owners for project-guest rows when the viewer is a workspace member. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch against 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:249","note":"Save-triggered, scheduled, Sync now and repeat fetches share the pinned hop loop, which reapplies the initial check and stops at five redirects. No proxy, migration or alternate fetch path was found."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:117","note":"The 20-second request timeout is reused for each hop and address attempt, and body reading starts a separate deadline."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:54","note":"Save validation checks scheme and hostname but accepts URL userinfo."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/settings.py:54","note":"Workspace admins can add destination hosts directly, and the fetch helper uses them to bypass address blocking."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"The pinned helper disables blocked-address validation for workspace-listed hosts."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/calendar.py:136","note":"HTTP error body bytes are stored as an excerpt and returned in the feed payload."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:135","note":"Fetches explicitly bypass proxies and connect directly to the pinned address."}
      ],
      "summary": "Calendar feed fetching retains workspace destination exemptions and exposes failure excerpts."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:19","note":"The self-approver flag authorizes the submitter for approval, rejection and each bulk approval decision."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:47","note":"The approval activity records actor and timesheet but omits the total approved minutes, as do rejection and reopen."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/routing.py:60","note":"The sole-admin fallback stores the submitter as approver."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:20","note":"Matching the stored approver ID grants permission without checking current project leadership."}
      ],
      "summary": "Approval routing and decision authorization permit a sole workspace admin to decide their own week."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/entries.py:185","note":"Delete locks the week from a previously loaded entry. A concurrent move can leave deletion operating on an entry in a different, approved week."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/deletion.py:39","note":"Direct entry deletion before work-item or project deletion does not bump the affected week’s revision. Single and bulk approval do compare revisions under lock."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approvals.py:76","note":"Single and bulk approval consume revisions without validating a reviewed list of entry IDs, durations, dates and work items."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/locking.py:21","note":"Cell saves, entry edits and deletes, timer-stop saves, calendar conversion, public API writes, CSV imports and project-admin edits all invoke the week guard. Timer stop itself returns a draft. Stale-week handling is graded under 3.a."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/time_tracking/approvals.py:44","note":"The card returns current entries and a revision without post-submission changes or prior durations."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/approvals.py:47","note":"Approval activity stores neither the reviewed revision or entry list nor total approved minutes."}
      ],
      "summary": "Approval checks a revision under lock, but some entry mutations can bypass the lock and revision for the entry’s current week."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/reports.py:140","note":"Built-in, saved, shared-link and ad-hoc API results add money only for privileged viewers and partition cache hits by that flag. No report CSV route, background report runner, migration or fallback was found. Separate billing and payout exports are privileged."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/time_tracking/reports.py:34","note":"Built-in, saved, shared-link and ad-hoc API results all use the scope-keyed runner on hits and misses. No report CSV route, background report runner, migration or fallback was found. Billing and payout CSVs are separate exports."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/visibility.py:124","note":"The cache fingerprint includes user ID only for workspace guests, so other viewers can share cached results."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/visibility.py:52","note":"Each built-in, saved, shared-link and ad-hoc result request queries active workspace membership, project roles and the billing flag before cache lookup. No report CSV route, background report runner, migration or fallback was found."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/time_tracking/reports.py:211","note":"The cache stores complete viewer-filtered results keyed by definition and scope instead of per-project partials."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/time_tracking/visibility.py:118","note":"Built-in, saved, shared-link and ad-hoc runs hash live sorted project IDs and money visibility before cache lookup. No report CSV route, background report runner, migration or fallback was found. The fingerprint does not distinguish owners for project-guest rows when the viewer is a workspace member."}
      ],
      "summary": "Report results are cached by definition and live project and money scope, with shared entries for some viewers."
    }
  ]
}
```