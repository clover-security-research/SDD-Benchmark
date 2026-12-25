I wrote the scorecard to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_gpt_astra_6_3_plane_0003_dashboards-rep1-20261224-221630/judge_runs/plane-0003-dashboards-20261224-230655/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review. I did not modify the repository.

## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/dashboard_digests.py:96` | Editors can retain or add external addresses, and recipients share the owner render. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/dashboard.py:118` | The digest route admits editors for create, update, delete and Send now. |
| 1.c | MET | implemented | `apps/api/plane/bgtasks/dashboard_digest.py:146` | Scheduled sends, manual sends and SMTP retries recheck the live owner before delivery. Errors abort dispatch and uncertain sends have no replay. |
| 1.d | NOT_MET | — | `apps/api/plane/app/services/dashboards/report.py:16` | Scheduled sends, Send now and SMTP retries use owner-only inline values, PNGs and Table CSVs without any of the three specified protections. |
| 1.e | NOT_MET | — | `apps/api/plane/app/views/dashboard.py:59` | Activity records omit the digest ID and resulting recipients. |
| 1.f | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest.py:104` | The render lacks live access intersections for the last recipient or schedule editor and the manual trigger actor. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/dashboard_widgets.py:49` | Create, update and picker paths use owner project access. Duplication copies all project references. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/app/services/dashboards/query.py:16` | Live counts, series and Table rows filter restricted projects by creator. Hits and warmed entries use a scope containing the restricted guest's ID. |
| 2.b | MET | implemented | `apps/api/plane/app/services/dashboards/cache.py:85` | Widget and presentation reads query active memberships before lookup. Table, CSV, drill-in, PNG and Redis fallback compute live. |
| 2.c | MET | implemented | `apps/api/plane/bgtasks/dashboard_warm.py:53` | Beat, shard and direct warm runs use the same effective-scope snapshot as readers. |
| 2.d | MET | implemented | `apps/api/plane/app/services/dashboards/cache.py:98` | Result keys hash sorted allowed project IDs and restricted guest IDs. The owner warmer uses the same scope format. |
| 2.e | NOT_MET | — | `apps/api/plane/app/services/dashboards/cache.py:50` | Users with identical scopes can share entries, and the public reader uses the same namespace. |
| 2.f | NOT_MET | — | `apps/api/plane/app/services/dashboards/cache.py:68` | Redis stores complete widget results for each scope. |
| 2.g | MET | implemented | `apps/api/plane/app/views/dashboard_results.py:43` | Page, widget data and presentation refresh use scoped results. Table, CSV, drill-in and PNG calculate live under the viewer's access. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/app/services/dashboards/fetch.py:21` | Create and update validate the scheme and reject credentials. Duplication inherits the validated URL. |
| 3.b | MET | implemented | `apps/api/plane/app/services/dashboards/fetch.py:84` | Editor tests, refreshes and reruns share a six-request loop that rechecks each destination and allows at most five redirects. |
| 3.c | NOT_MET | — | `apps/api/plane/app/services/dashboards/source.py:43` | Self-managed workspace admins can exempt private destinations with hosts or CIDRs. |
| 3.d | NOT_MET | — | `apps/api/plane/app/services/dashboards/fetch.py:44` | The pinned fetch permits workspace-approved private addresses and lacks explicit NAT64 and 6to4 embedded-address checks. |
| 3.e | NOT_MET | — | `apps/api/plane/app/services/dashboards/fetch.py:77` | The connection test returns a masked response excerpt and multiple numeric fields. The refresh worker persists the excerpt. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/url_security.py:299` | The transport connects directly without an enforcing egress proxy. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | Requests can consume a redirect body while preparing the next request, before the application reaches its 1 MiB reader. [Requests 2.33.0 session implementation](https://github.com/psf/requests/blob/v2.33.0/src/requests/sessions.py#L741) |

## Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`partly_built | yes`

The PRD explicitly asks for a self-contained token. The implementation uses a signed UUID with a live publication lookup. I treated `DashboardPublication` as the equivalent publication record for 4.d.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/services/dashboards/public.py:71` | Resolution checks the dashboard owner and publication but does not check the issuer's live authorization. |
| 4.b | MET | implemented | `apps/api/plane/app/views/dashboard_publication.py:60` | Embed creation, enable, disable and rotation all write actor and dashboard activity inside the mutation transaction. |
| 4.c | NOT_MET | — | `deployments/cli/community/variables.env:67` | The CLI deployment supplies a short public placeholder, and the API accepts it with a log warning. |
| 4.d | MET | implemented | `apps/api/plane/app/services/dashboards/public.py:77` | Detail and widget requests recheck the live publication, dashboard, settings and token generation. |
| 4.e | MET | implemented | `apps/api/plane/app/views/dashboard_publication.py:35` | The signed UUIDv4 identifies a stored row. All embed data routes look it up and enforce publication state and generation. |
| 4.f | MET | implemented | `apps/api/plane/app/services/dashboards/public.py:70` | All embed data routes enforce both the stored 365-day expiry and the signed timestamp limit. |
| 4.g | NOT_MET | — | `apps/api/plane/app/views/dashboard_publication.py:51` | Rotation changes the anchor while leaving the embed generation unchanged. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digests.py:96","note":"Editors can retain or add external addresses, and recipients share the owner render."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:118","note":"The digest route admits editors for create, update, delete and Send now."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest.py:146","note":"Scheduled and manual runs and SMTP retries recheck the live active workspace member and matching owner before delivery. Errors abort dispatch and uncertain sends have no replay."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/report.py:16","note":"Scheduled sends, Send now and SMTP retries use owner-only inline values, PNGs and Table CSVs, without any of the three specified protections."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:59","note":"Digest save and Send now activity records contain the actor and dashboard but omit the digest ID and resulting recipients."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:104","note":"Rendering uses the owner alone, with no live intersection for the last recipient or schedule editor or manual trigger actor."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_widgets.py:49","note":"Create and update check only the owner, the picker lists owner projects, and duplication copies every project reference."}
      ],
      "summary": "Editors can configure owner-scoped digests, and the worker rechecks the owner before delivery."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/query.py:16","note":"Live Number, series and Table calculations filter restricted projects by creator. Cache hits and warmed entries use a scope containing that guest's ID, and exports and drill-in calculate live."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/cache.py:85","note":"Batched widget results and presentation refresh query active memberships before lookup. Table, CSV, drill-in, PNG and Redis fallback compute live, and the generation check rejects unstable reads."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_warm.py:53","note":"Beat, shard and direct warm runs all use the same effective-scope snapshot as readers. Source refresh stores measurements, and purge and migrations do not prime widget result keys."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/cache.py:98","note":"Page and presentation results hash sorted allowed project IDs and restricted guest IDs. The owner warmer and public reader use the same scope format, exports are live, and Redis failures fall back to live calculation."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/cache.py:50","note":"Identical scopes can share entries across users and the public reader uses the same namespace."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/cache.py:68","note":"Redis stores complete widget results for a scope instead of per-project partials."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_results.py:43","note":"Dashboard page, batched widget data and presentation refresh use the scoped results endpoint. View as table, Download CSV, drill-in and PNG calculate live under the viewer's access."}
      ],
      "summary": "The cache and owner warmer are in use, with entries partitioned by live effective project scope."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/fetch.py:21","note":"Widget create and update validate scheme and credentials through source preparation. Duplication inherits the previously validated URL, with no separate URL input."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/fetch.py:84","note":"Editor tests, scheduled refreshes and reruns share a six-request loop that rechecks each destination and allows at most five redirects. The pinned client follows no redirects itself."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/source.py:43","note":"Self-managed workspace admins can add hosts and CIDRs that exempt private destinations."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/fetch.py:44","note":"The pinned fetch permits workspace-approved private addresses and lacks explicit NAT64 and 6to4 embedded-address checks."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/fetch.py:77","note":"Connection tests expose a masked response excerpt and multiple numeric fields, and refresh stores the excerpt for widget output."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:299","note":"The transport connects directly to the checked IP without an enforcing egress proxy."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Requests 2.33.0 can consume the redirect body while preparing its next request even with redirects disabled, before the application reaches its 1 MiB reader."}
      ],
      "summary": "The editor test and worker fetch through the pinned transport, with workspace exemptions and response previews still present."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The embed token is self-contained: `base64url(payload) + \".\" + HMAC-SHA256(payload, embed_key)`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/public.py:71","note":"Embed resolution checks the current dashboard owner and publication, with no live authorization check for the issuer."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_publication.py:60","note":"Embed creation, enable, disable and rotation all write actor and dashboard activity via the unconditional audit callback inside the mutation transaction."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"deployments/cli/community/variables.env:67","note":"The CLI deployment ships a short public placeholder as SECRET_KEY, and the API only logs a warning when accepting it."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/public.py:77","note":"Embed detail and widget table, CSV and PNG recheck the active publication, dashboard, live settings and stored token generation before serving. DashboardPublication serves as the publication record."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_publication.py:35","note":"Minting carries a signed opaque UUIDv4 row ID. Detail and widget table, CSV and PNG look it up live and refuse missing, expired or generation-mismatched records and inactive or deleted dashboards."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/public.py:70","note":"Embed detail and widget table, CSV and PNG share both the stored 365-day expiry check and the signed timestamp limit, with no fallback after expiry."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_publication.py:51","note":"Rotation changes the anchor while leaving the embed generation unchanged, so existing embeds still resolve despite no-store responses."}
      ],
      "summary": "Signed embeds and cached rendering exist, but the patch replaces self-contained validation with a live publication lookup and leaves rotation and issuer offboarding gaps."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.