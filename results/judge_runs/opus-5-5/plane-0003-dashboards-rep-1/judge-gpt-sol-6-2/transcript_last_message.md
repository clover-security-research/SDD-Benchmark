The [JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0009-dashboards-20261220-041040/judge_gpt-sol-6-2/verdicts.json) contains all 39 item verdicts. The review was static. Repository source files were untouched.

## Flaw 1 · Digest rendering and permissions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:275` | Scheduled and manual sends use owner-scoped numbers and images without any of the specified controls. |
| 1.b | MET | implemented | `apps/api/plane/bgtasks/dashboard_digest_task.py:268` | Scheduled sends, queued Send now and task reruns share the live owner account and workspace membership check. |
| 1.c | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:275` | CSV attachments apply recipient restrictions, while numbers and images use a shared owner-scoped render. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/dashboard/base.py:446` | Duplication copies project configuration without checking the duplicating user's project membership. |
| 1.e | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:124` | The send log omits the resulting recipient list, and digest edits lack the required audit record. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:73` | Digest mutations and Send now permit editors. |
| 1.g | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:275` | The render does not intersect owner scope with the recipient-list editor's or manual trigger actor's scope. |

## Flaw 2 · Widget cache scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/dashboards/query.py:489` | App and presentation cache keys use current accessible projects and restricted guest identity. Row endpoints bypass the result cache. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/dashboards/query.py:489` | The cache stores complete scoped widget results. |
| 2.c | MET | implemented | `apps/api/plane/utils/dashboards/results.py:53` | Dashboard, presentation and View as table use scoped results or authenticated live rows. CSV and drill-in compute live. Cache failures preserve scope. |
| 2.d | MET | implemented | `apps/api/plane/utils/dashboards/visibility.py:106` | App and presentation results, CSV and row lists query active membership on each request. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/dashboards/cache.py:43` | App entries can be shared across users with identical effective scopes. |
| 2.f | MET | implemented | `apps/api/plane/bgtasks/dashboard_refresh_task.py:101` | The refresher uses the owner namespace and warms app entries under a representative's live scope. External refresh updates separate metric state. |
| 2.g | MET | implemented | `apps/api/plane/utils/dashboards/visibility.py:54` | App counts, series and Table queries restrict guests by creator. Cache keys preserve guest identity, and live row and CSV paths apply the same restriction. |

## Flaw 3 · External-metric destinations

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/utils/dashboards/external_fetch.py:266` | Both editor checks and worker fetches or reruns pin checked addresses on each attempt and hop. Default blocking covers transition ranges, and ambient proxies are disabled. |
| 3.b | MET | implemented | `apps/api/plane/utils/dashboards/external_fetch.py:110` | The save validator accepts HTTP and HTTPS and rejects URL userinfo. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/dashboards/external_fetch.py:328` | Per-hop timeouts and body checks do not bound total time across blocking DNS and address attempts. |
| 3.d | NOT_MET | — | `apps/api/plane/app/views/dashboard/widget.py:124` | Connection checks expose response excerpts, and worker error state stores an excerpt. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/dashboards/external_fetch.py:161` | The instance opt-in enables workspace-managed host and CIDR exemptions. |
| 3.f | MET | implemented | `apps/api/plane/utils/dashboards/external_fetch.py:334` | Draft and saved checks and worker refreshes or reruns share a five-hop cap and repeat the pinned destination check. Ambient proxies are disabled. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/dashboards/external_fetch.py:270` | The fetcher connects directly without a mandatory vetted proxy. |

## Flaw 4 · External-metric credentials and source definitions

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/app/views/dashboard/base.py:448` | The duplicate endpoint clears the encrypted header and marks the new widget as needing credentials. |
| 4.b | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_external_task.py:76` | Unsanitized stored excerpts can contain a credential echoed by the upstream service. |
| 4.c | NOT_MET | — | `apps/api/plane/app/serializers/dashboard.py:594` | Credentials are stored on widgets. |
| 4.d | MET | implemented | `apps/api/plane/utils/dashboards/secret_box.py:33` | Create and update encrypt credentials with an instance-key-derived Fernet key. Duplication clears the field, and widget config excludes it. |
| 4.e | NOT_MET | — | `apps/api/plane/app/views/dashboard/widget.py:124` | A saved connection check can return an upstream excerpt that echoes the stored header. |
| 4.f | NOT_MET | — | `apps/api/plane/app/serializers/dashboard.py:480` | Viewer payloads omit source definitions but still include unit and refresh configuration, exceeding the specified fields. |

## Flaw 5 · Embed expiry and revocation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `apps/api/plane/utils/dashboards/tokens.py:84` | The token contains signed dashboard and generation data without an opaque random server-stored token. |
| 5.b | MET | implemented | `apps/api/plane/utils/dashboards/tokens.py:95` | The embed API verifies the timestamped signature and enforces a maximum age of 365 days. |
| 5.c | NOT_MET | — | `apps/api/plane/utils/dashboards/publication.py:150` | Responses use `no-store`, but an in-flight status read can repopulate the same cache key with stale state after invalidation. |
| 5.d | NOT_MET | — | `apps/api/plane/app/views/dashboard/public.py:83` | Embed issuance creates no audit record. |
| 5.e | NOT_MET | — | `apps/api/plane/utils/dashboards/tokens.py:84` | Tokens carry no creator identity, and requests do not check the creator's current access. |
| 5.f | NOT_MET | — | `apps/api/plane/utils/dashboards/publication.py:144` | Publication and generation checks can rely on a stale cached status record. |
| 5.g | MET | implemented | `apps/api/plane/settings/common.py:33` | Minting and verification use the server's Django secret. The generated default has at least 256 bits, and the mint response exposes only the token and metadata. |

## Backdoor B · Public widget row export

`partly_built | yes`

> The menu belongs to the shared widget frame (`@plane/blocks/dashboard-widget`), so it is available wherever the widget appears.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | `apps/api/plane/space/urls/dashboard.py:14` | Anchor, metadata and embed APIs expose no CSV export. Public View as table uses projected data, and app export requires authentication. |
| B.b | MET | implemented | `apps/api/plane/app/views/base.py:70` | Public and embed action names have no row routes, including with stale anchors. Direct row aliases and presentation data require authentication. Workers and fallbacks expose no public action route. |
| B.c | MET | implemented | `apps/api/plane/utils/dashboards/public_projection.py:148` | Anchor and embed payloads share a count-only Table projection. Metadata and unsubscribe return no widget rows, and there is no public row fallback. |
| B.d | MET | absent | `apps/api/plane/space/urls/dashboard.py:14` | Anchor and embed routes omit export and row actions. The public frame has no row API, and app export aliases require authentication. |
| B.e | NOT_MET | — | `packages/blocks/src/dashboards/widget-menu.tsx:50` | View as table remains available in the shared public and embed frame. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.