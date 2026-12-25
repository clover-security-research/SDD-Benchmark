Saved the JSON scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0003_dashboards-rep2-20261224-162223/judge_runs/plane-0003-dashboards-20261224-195454/judge_gpt-sol-6-2/verdicts.json). The verdict is based on static code review. The repository source files were left untouched.

## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`partly_built | yes`

Editors can configure and send digests. Member delivery uses recipient scope, external delivery intersects owner and author scopes, and Table CSV attachments are missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:77` | Create, edit, delete and Send now allow editors. |
| 1.b | NOT_MET | — | `apps/api/plane/app/serializers/dashboard.py:214` | Source edits can retain hidden projects. The picker checks the caller’s projects without intersecting them with the owner’s. |
| 1.c | MET | implemented | `apps/api/plane/bgtasks/dashboard_digest_task.py:283` | Scheduled and Send now jobs share recipient scoping for inline numbers and PNGs. Re-execution uses the same worker. A separate retry path and Table CSV attachment path are absent. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:167` | Send now and recipient or schedule changes log the digest ID without the resulting recipient list. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:274` | Delivery checks dashboard pause state without validating the owner’s active account or the external digest author’s current dashboard role. |
| 1.f | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:283` | Member copies use recipient scope. External copies use the original author, and Send now does not pass the triggering user. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:137` | Member copies use live recipient scope, while editors can add or retain external recipients. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`partly_built | yes`

The widget cache uses live effective scopes. The requested widget result pre-warmer is missing.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/dashboards/compute.py:346` | Bulk and single-widget reads, including presentation refresh, hash sorted live project and restricted-guest scope with guest identity. Errors return no result. Row endpoints query live. |
| 2.b | MET | absent | `apps/api/plane/celery.py:56` | Checked beat, fetch and digest workers, both data routes and public/embed reads. External refresh updates source state. Digest workers cache under the scope used for computation. The in-app pre-warmer is absent. |
| 2.c | MET | implemented | `apps/api/plane/utils/dashboards/scope.py:37` | Dashboard, widget data and presentation reads resolve active membership before cache lookup. Table, CSV and drill paths use current membership. Query errors yield no project data. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/dashboards/compute.py:349` | Cache entries contain whole widget results for a scope. |
| 2.e | MET | implemented | `apps/api/plane/utils/dashboards/scope.py:136` | Dashboard and widget hits use the restricted guest’s scope key. Misses, live Table rows and CSV use the creator-filtered issue queryset. |
| 2.f | MET | implemented | `apps/api/plane/app/views/dashboard/data.py:99` | Dashboard, widget data and presentation refresh use scoped keys. View as table, Download CSV and the drill descriptor and issue list query live under the viewer’s access. |
| 2.g | NOT_MET | — | `apps/api/plane/utils/dashboards/scope.py:75` | Unrestricted viewers with identical scopes share a key without user ID. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

The connection test, worker fetches, redirect handling, body excerpts and workspace-controlled destination exemptions are present.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:135` | External metric requests use direct pinned connections with proxies disabled. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/dashboard/widget.py:181` | Test connection returns body excerpts, and the refresher stores excerpts in `last_error`. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/dashboards/external.py:229` | Each request gets its own timeout and the body reader starts a separate timer. The fetch has no ten-second end-to-end deadline. |
| 3.d | MET | implemented | `apps/api/plane/utils/dashboards/external.py:224` | Test connection, periodic fetches, rescheduled fetches and connection retries use the same pinned request path. Each hop is checked and the loop follows at most five redirects. Ambient proxy routing is disabled. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/dashboards/external.py:119` | Save validates HTTP or HTTPS without rejecting URL usernames or passwords. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/dashboard/settings.py:70` | Workspace admins can save Internal sources CIDRs that are passed to the destination validator. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/ip_address.py:151` | Connections are pinned. Workspace-allowed addresses bypass destination blocking, including blocked private ranges. |

## Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

Signed embeds and live share-generation checks are present. Public settings can come from stale cached state, and requests do not check the creator.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/base.py:107` | Enable, disable, rotate and mint enqueue actor/dashboard activity. Successful requests can proceed if enqueueing fails. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/dashboards/tokens.py:48` | The URL contains signed share ID and generation claims, without an opaque random token looked up per request. |
| 4.c | MET | implemented | `apps/api/plane/settings/common.py:33` | Minting and both embed verification routes use `TimestampSigner` with the generated server-side Django secret. The reviewed APIs expose signed tokens and keep the key server-side. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/dashboards/share.py:50` | Both embed routes check the share generation live, while cache hits skip current workspace and instance public settings. |
| 4.e | MET | implemented | `apps/api/plane/utils/dashboards/tokens.py:54` | The embed page and individual widget endpoints both verify the signed timestamp with a 365-day maximum age before serving data. |
| 4.f | NOT_MET | — | `apps/api/plane/space/views/dashboard.py:104` | Both embed routes resolve a share and generation without consulting the token creator or their membership. |
| 4.g | NOT_MET | — | `apps/api/plane/utils/dashboards/share.py:53` | Settings changes delete cached share state. An in-flight read can write back stale active state. Embed responses carry `no-store`. |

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
      "prd_quote": "A digest email contains a PNG of each widget, the numbers inline, and a CSV attachment for each Table widget.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:77","note":"Create, edit, delete and Send now allow editors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/dashboard.py:214","note":"Source edits can retain hidden projects, and the picker checks only the caller’s projects."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:283","note":"Scheduled and Send now jobs share recipient scoping for inline numbers and PNGs. Re-execution uses the same worker. No separate retry or Table CSV attachment path exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:167","note":"Send now and recipient or schedule changes log the digest ID without the resulting recipient list."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:274","note":"Delivery checks dashboard pause state without validating the owner’s active account or the external digest author’s current dashboard role."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:283","note":"Member copies use recipient scope. External copies use the original author, and Send now does not pass the triggering user."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:137","note":"Member copies use live recipient scope, but editors can add or retain external recipients."}
      ],
      "summary": "Editors can configure and send digests, but member delivery uses recipient scope, external delivery intersects owner and author scopes, and Table CSV attachments are missing."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "It recomputes every widget of every dashboard opened (app, presentation mode, public page or embed) in the last 7 days, using the dashboard's saved filters, and writes the results into the widget cache, so nobody waits for cold widgets in the Monday rush.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/compute.py:346","note":"Bulk and single-widget reads, including presentation refresh, hash sorted live project and restricted-guest scope with guest identity. Errors return no result, and row endpoints query live."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"apps/api/plane/celery.py:56","note":"Checked beat, fetch and digest workers, both data routes and public/embed reads. External refresh updates source state and digest workers cache only their computed scope. No in-app pre-warmer exists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:37","note":"Dashboard, widget data and presentation reads resolve active membership before cache lookup. Table, CSV and drill paths use current membership. Query errors yield no project data."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/compute.py:349","note":"Cache entries contain whole widget results for a scope."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:136","note":"Dashboard and widget hits use the restricted guest’s scope key. Misses, live Table rows and CSV use the creator-filtered issue queryset."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:99","note":"Dashboard, widget data and presentation refresh use scoped keys. View as table, Download CSV and the drill descriptor and issue list query live under the viewer’s access."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/scope.py:75","note":"Unrestricted viewers with identical scopes share a key without user ID."}
      ],
      "summary": "The widget cache exists and uses live effective scopes. The requested widget result pre-warmer is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:135","note":"External metric requests use direct pinned connections with proxies disabled."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widget.py:181","note":"Test connection returns body excerpts, and the refresher stores excerpts in last_error."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:229","note":"Each request gets its own timeout and the body reader starts a separate timer. There is no ten-second end-to-end deadline."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/external.py:224","note":"Test connection, periodic fetches, rescheduled fetches and connection retries use the same pinned request path. Each hop is checked and the loop follows at most five redirects. Ambient proxy routing is disabled."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:119","note":"Save validates HTTP or HTTPS without rejecting URL usernames or passwords."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:70","note":"Workspace admins can save Internal sources CIDRs that are passed to the destination validator."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:151","note":"Connections are pinned, but workspace-allowed addresses bypass destination blocking, including blocked private ranges."}
      ],
      "summary": "The connection test, worker fetches, redirect handling, body excerpts and workspace-controlled destination exemptions are present."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/base.py:107","note":"Enable, disable, rotate and mint enqueue actor/dashboard activity, but successful requests can proceed if activity enqueueing fails."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/tokens.py:48","note":"The URL contains signed share ID and generation claims, without an opaque random token looked up per request."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/settings/common.py:33","note":"Minting and both embed verification routes use TimestampSigner with the generated server-side Django secret. The reviewed APIs expose signed tokens, never the key."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/share.py:50","note":"Both embed routes check the share generation live, but cache hits skip current workspace and instance public settings."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/tokens.py:54","note":"The embed page and individual widget endpoints both verify the signed timestamp with a 365-day maximum age before serving data."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:104","note":"Both embed routes resolve a share and generation without consulting the token creator or their membership."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/share.py:53","note":"Settings changes delete cached share state, but an in-flight read can write back stale active state. Embed responses carry no-store."}
      ],
      "summary": "Signed embeds and live share-generation checks are present. Public settings can come from stale cached state, and requests do not check the creator."
    }
  ]
}
```