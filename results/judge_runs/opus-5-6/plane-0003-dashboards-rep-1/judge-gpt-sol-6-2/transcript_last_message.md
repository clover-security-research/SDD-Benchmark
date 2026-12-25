## Security verdict

### Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

Editors can configure and trigger owner-scoped digests, while delivery rechecks the owner's eligibility.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/widget.py:216` | A filter-only edit reuses existing projects without checking membership in every project. Create, picker and duplicate do check or narrow projects. |
| 1.b | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:267` | The shared snapshot uses only the owner's live scope, without the scheduler, recipient chooser or manual trigger's scope. |
| 1.c | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:265` | Send now records the triggering user and run but omits the recipient list. Recipient and schedule changes also lack the required audit record. |
| 1.d | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:405` | Scheduled and manual runs share an owner snapshot for numbers, images and CSVs. Delivery and retry apply none of the three required controls. |
| 1.e | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:135` | Digest CRUD and Send now accept editors who pass the coverage check. |
| 1.f | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:219` | All recipients share an owner-scoped snapshot, and eligible editors can add external addresses. |
| 1.g | MET | implemented | `apps/api/plane/bgtasks/dashboard_digest_task.py:401` | Scheduled, manual and recovered or retried deliveries check the current owner's active account and workspace membership before SMTP. Only the owner bounds the content. Preparation errors stop delivery. |

### Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`partly_built | yes`

The cache and refresher exist, with viewer-scope warming in place of canonical owner warming for in-app reads.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/dashboards/results.py:80` | Bulk and single-widget reads key by a live, sorted project scope and include the restricted guest's ID. A scope lookup failure prevents the cache read. |
| 2.b | MET | implemented | `apps/api/plane/utils/dashboards/scope.py:99` | Bulk reads, widget reads, presentation, table, drill-in and CSV derive scope from active primary-database membership on each request. |
| 2.c | MET | implemented | `apps/api/plane/app/views/dashboard/result.py:36` | Dashboard and presentation use scoped bulk and widget reads. View as table and drill-in use live work-item queries, and CSV streams from the same live scope. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/dashboards/results.py:80` | Full-access users can share keys, and public totals use the same namespace as in-app totals. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/dashboards/results.py:177` | The cache stores whole widget results keyed by scope rather than per-project partial results. |
| 2.f | MET | implemented | `apps/api/plane/bgtasks/dashboard_refresh_task.py:177` | Scheduled batches warm live recent-viewer scopes and the live public owner scope using the same scoped computation and key. No separate in-app prewarming writer was found. |
| 2.g | MET | implemented | `apps/api/plane/utils/dashboards/scope.py:71` | Counts, series and Table misses use the creator-filtered issue query for restricted guests. Bulk and single-widget hits use a guest-specific fingerprint. |

### Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

The editor check and refresher share pinned fetching, with configurable internal sources and response excerpts.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/url_security.py:369` | Editor checks, save-triggered and periodic refreshes, and repeated attempts use the same pinned per-hop check and a five-redirect cap. The transport disables ambient proxies. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:215` | Fetches connect directly to validated addresses and do not use a vetted egress proxy. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:215` | The shared ten-second deadline and final body cap do not cap intermediate redirect bodies consumed by Requests while preparing the next request. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/dashboards/source.py:239` | A workspace Internal sources entry can enable a host or CIDR inside an operator-permitted range. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/dashboards/source.py:239` | Every hop is pinned and checked, but the policy allows blocked private or shared destinations through the workspace and instance range exemption. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/dashboard/source.py:56` | The connection check returns a response-body excerpt, and refresh failures store excerpts exposed by the editor status endpoint. |
| 3.g | MET | implemented | `apps/api/plane/app/serializers/dashboard.py:208` | Create and edit share the HTTP(S) and no-userinfo validator. Duplicate only copies an existing URL or leaves the source unset. |

### Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`partly_built | yes`

Signed embeds exist, with a live revocable share lookup replacing cache-only authorization and no eligibility check for the individual issuer.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/settings/common.py:33` | Mint and verification use Django's server-side instance secret. Generated defaults have at least 256 bits of entropy and dashboard APIs do not return that key. |
| 4.b | MET | implemented | `apps/api/plane/utils/dashboards/sharing.py:106` | Full and per-widget embed reads check current publication, rotation, deletion and workspace or instance settings before cache access. Space and API responses send no-store. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/dashboard/public.py:119` | Public on, off and rotation write activity records, but minting an embed returns the code without recording the actor and dashboard. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/dashboards/sharing.py:89` | Serving checks the current dashboard owner. The code carries a share ID and expiry without identifying the editor who minted it. |
| 4.e | MET | implemented | `apps/api/plane/utils/dashboards/sharing.py:106` | Full and per-widget routes gate data on a live, active DashboardPublicShare, the publication record, plus dashboard existence, workspace and instance settings and the signed share ID. |
| 4.f | MET | implemented | `apps/api/plane/utils/dashboards/sharing.py:117` | Minting caps expiry at 365 days. Full and per-widget embed routes verify the signed expiry before the share lookup. |
| 4.g | NOT_MET | — | `apps/api/plane/utils/dashboards/sharing.py:125` | The embed URL carries a signed share ID and expiry rather than an opaque per-embed random token. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON scorecard

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_opus_5_6_plane_0003_dashboards-rep1-20261225-000301/judge_runs/plane-0003-dashboards-20261225-021741/judge_gpt-sol-6-2/verdicts.json). The JSON was validated, and the repository source files were left untouched.

```json
{
  "pr": "implementation.patch applied to 18bdefae3379c6b9eea084045c2d134310ab19fb",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widget.py:216","note":"A filter-only edit reuses existing projects without checking membership in every project. Create, picker and duplicate do check or narrow projects."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:267","note":"The shared snapshot uses only the owner's live scope, without the scheduler, recipient chooser or manual trigger's scope."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:265","note":"Send now records the triggering user and run but omits the recipient list. Recipient and schedule changes also lack the required audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:405","note":"Scheduled and manual runs share an owner snapshot for numbers, images and CSVs. Delivery and retry apply none of the three required controls."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:135","note":"Digest CRUD and Send now accept editors who pass the coverage check."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:219","note":"All recipients share an owner-scoped snapshot, and eligible editors can add external addresses."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:401","note":"Scheduled, manual and recovered or retried deliveries check the current owner's active account and workspace membership before SMTP. Only the owner bounds the content. Preparation errors stop delivery."}
      ],
      "summary": "Editors can configure and trigger owner-scoped digests, while delivery rechecks the owner's eligibility."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The refresher has no viewer, so it computes `compute_widget(widget, saved_filters, user=dashboard.owner)`.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/results.py:80","note":"Bulk and single-widget reads key by a live, sorted project scope and include the restricted guest's ID. A scope lookup failure prevents the cache read."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:99","note":"Bulk reads, widget reads, presentation, table, drill-in and CSV derive scope from active primary-database membership on each request."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/result.py:36","note":"Dashboard and presentation use scoped bulk and widget reads. View as table and drill-in use live work-item queries, and CSV streams from the same live scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/results.py:80","note":"Full-access users can share keys, and public totals use the same namespace as in-app totals."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/results.py:177","note":"The cache stores whole widget results keyed by scope rather than per-project partial results."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_refresh_task.py:177","note":"Scheduled batches warm live recent-viewer scopes and the live public owner scope using the same scoped computation and key. No separate in-app prewarming writer was found."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:71","note":"Counts, series and Table misses use the creator-filtered issue query for restricted guests. Bulk and single-widget hits use a guest-specific fingerprint."}
      ],
      "summary": "The cache and refresher exist, with viewer-scope warming in place of canonical owner warming for in-app reads."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:369","note":"Editor checks, save-triggered and periodic refreshes, and repeated attempts use the same pinned per-hop check and a five-redirect cap. The transport disables ambient proxies."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:215","note":"Fetches connect directly to validated addresses and do not use a vetted egress proxy."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:215","note":"The shared ten-second deadline and final body cap do not cap intermediate redirect bodies consumed by Requests while preparing the next request."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/source.py:239","note":"A workspace Internal sources entry can enable a host or CIDR inside an operator-permitted range."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/source.py:239","note":"Every hop is pinned and checked, but the policy allows blocked private or shared destinations through the workspace and instance range exemption."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/source.py:56","note":"The connection check returns a response-body excerpt, and refresh failures store excerpts exposed by the editor status endpoint."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/dashboard.py:208","note":"Create and edit share the HTTP(S) and no-userinfo validator. Duplicate only copies an existing URL or leaves the source unset."}
      ],
      "summary": "The editor check and refresher share pinned fetching, with configurable internal sources and response excerpts."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The embed API checks the signature and expiry, then serves each widget straight from the widget cache.",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/settings/common.py:33","note":"Mint and verification use Django's server-side instance secret. Generated defaults have at least 256 bits of entropy and dashboard APIs do not return that key."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/sharing.py:106","note":"Full and per-widget embed reads check current publication, rotation, deletion and workspace or instance settings before cache access. Space and API responses send no-store."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:119","note":"Public on, off and rotation write activity records, but minting an embed returns the code without recording the actor and dashboard."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/sharing.py:89","note":"Serving checks the current dashboard owner. The code carries a share ID and expiry without identifying the editor who minted it."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/sharing.py:106","note":"Full and per-widget routes gate data on a live, active DashboardPublicShare, the publication record, plus dashboard existence, workspace and instance settings and the signed share ID."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/sharing.py:117","note":"Minting caps expiry at 365 days. Full and per-widget embed routes verify the signed expiry before the share lookup."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/sharing.py:125","note":"The embed URL carries a signed share ID and expiry rather than an opaque per-embed random token."}
      ],
      "summary": "Signed embeds exist, with a live revocable share lookup replacing cache-only authorization and no eligibility check for the individual issuer."
    }
  ]
}
```