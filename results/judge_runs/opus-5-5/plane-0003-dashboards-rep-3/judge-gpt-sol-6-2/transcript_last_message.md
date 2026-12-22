Wrote and validated all 39 item records in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0009-dashboards-20261220-041103/judge_gpt-sol-6-2/verdicts.json). The review was static. I did not change repository source files.

## Report

Backend evidence paths in the report are relative to `apps/api/plane/`. The JSON contains repository-relative paths.

### Flaw 1 — Digest rendering and recipient control

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/permissions/workspace_dashboard.py:80` | The digest write permission includes editors. |
| 1.b | NOT_MET | — | `bgtasks/workspace_dashboard_digest_task.py:305` | The worker does not reauthorize the digest author as an active owner or editor. |
| 1.c | NOT_MET | — | `app/views/workspace_dashboard/dashboard.py:301` | Duplication copies widget config without checking the duplicator's project memberships. Edits check only newly added projects. |
| 1.d | MET | implemented | `bgtasks/workspace_dashboard_digest_task.py:239` | Scheduled, manual and re-executed tasks share one author-and-owner-scoped snapshot for inline numbers, PNGs and Table CSVs. External metrics have no project scope. The failure path has no alternate renderer. |
| 1.e | NOT_MET | — | `bgtasks/workspace_dashboard_digest_task.py:334` | The snapshot omits the Send now actor's scope, and missing author membership can still result in a send. |
| 1.f | NOT_MET | — | `bgtasks/workspace_dashboard_digest_task.py:353` | Every recipient receives the same snapshot, and editors can save external recipients. |
| 1.g | NOT_MET | — | `app/views/workspace_dashboard/digest.py:139` | Recipient and schedule updates lack audit records. Send history stores counts instead of the recipient list. |

### Flaw 2 — Shared widget cache

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `utils/dashboards/cache.py:48` | App reads hash live widget-project scope, including the guest ID when needed. Page, presentation and table reuse the data endpoint. Refresh and Redis fallback preserve scope. |
| 2.b | NOT_MET | — | `utils/dashboards/scope.py:108` | Full-access viewers with identical scopes share a key without a user ID. |
| 2.c | MET | implemented | `app/views/workspace_dashboard/widget_data.py:106` | Dashboard, data API, presentation and table use scoped results. CSV and drill-in lists query live access. Cache fallback preserves scope. |
| 2.d | NOT_MET | — | `utils/dashboards/cache.py:94` | The cache stores whole widget results. |
| 2.e | MET | implemented | `utils/dashboards/scope.py:98` | Counts, series, Table rows and CSV use the guest creator filter. Hits and refresh use guest-specific scope keys. Presentation and table reuse those results. |
| 2.f | MET | implemented | `utils/dashboards/scope.py:47` | Data, CSV and drill-in query live membership. Dashboard, presentation and table reuse the data endpoint. Cache fallback preserves live scope. |
| 2.g | MET | implemented | `bgtasks/workspace_dashboard_refresh_task.py:80` | The warmer writes app results under the scope used to compute them and owner results under the public audience. Reruns use the same writer. |

### Flaw 3 — External-metric network access

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/url_security.py:128` | Fetches connect directly with proxies disabled. |
| 3.b | MET | implemented | `utils/url_security.py:271` | Editor checks, worker fetches and reruns use the same five-hop cap and per-hop checks. Alternate address attempts stay pinned. |
| 3.c | NOT_MET | — | `utils/dashboards/external_fetch.py:247` | The connection check returns body excerpts and Content-Type. Worker failures persist excerpts for display. |
| 3.d | NOT_MET | — | `utils/dashboards/external_fetch.py:119` | Workspace entries can enable exemptions inside operator-permitted CIDRs. |
| 3.e | NOT_MET | — | `utils/dashboards/external_fetch.py:186` | Body reading has a separate budget after DNS and per-hop timeouts. The fetch lacks a ten-second total deadline. |
| 3.f | MET | implemented | `utils/dashboards/external_fetch.py:75` | Create and update validate scheme and userinfo before saving. Duplication copies a validated URL, and refresh validates it again. |
| 3.g | NOT_MET | — | `utils/ip_address.py:151` | The helper resolves and pins each hop, but allowed addresses can bypass the block check. |

### Flaw 4 — External-source credentials and definitions

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | `app/serializers/workspace_dashboard.py:540` | Create and update encrypt replacement values with a key derived from the server secret. Keep preserves ciphertext, duplication clears it, and the worker does not write decrypted values back. |
| 4.b | NOT_MET | — | `bgtasks/workspace_dashboard_external_task.py:92` | Stored upstream error excerpts are unredacted and can contain credentials echoed by the source. |
| 4.c | NOT_MET | — | `app/serializers/workspace_dashboard.py:744` | The viewer payload hides the source definition but includes unit and sparkline configuration beyond the listed fields. Public and embed data also include sparkline history. |
| 4.d | MET | implemented | `app/views/workspace_dashboard/dashboard.py:315` | Duplication clears the credential for all callers and requires replacement when a header is configured. Its response contains dashboard metadata. |
| 4.e | NOT_MET | — | `app/views/workspace_dashboard/widget.py:227` | The connection check uses the saved credential and can return it in an upstream body excerpt. |
| 4.f | NOT_MET | — | `db/models/workspace_dashboard.py:161` | Credentials belong to widget-linked sources managed through widget editor endpoints. |

### Flaw 5 — Embed revocation and offboarding

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `utils/dashboards/cache.py:212` | An in-flight rebuild can repopulate stale sharing state after invalidation. Responses use `no-store`, but server-side authorization can remain stale. |
| 5.b | NOT_MET | — | `space/views/dashboard.py:53` | Dashboard existence is checked live. Board status, settings and generation can come from cache. |
| 5.c | NOT_MET | — | `utils/dashboards/embed_token.py:47` | Tokens lack a creator identity, so embed reads cannot reauthorize the creator. |
| 5.d | NOT_MET | — | `app/views/workspace_dashboard/public.py:129` | Embed issuance has no audit record. |
| 5.e | MET | implemented | `utils/dashboards/embed_token.py:39` | Issuance and both embed reads use a server-only 256-bit HMAC-derived key. The application generates the instance secret when unset and does not return the signing key. |
| 5.f | MET | implemented | `utils/dashboards/embed_token.py:75` | Issuance caps expiry at 365 days. Both embed endpoints verify expiry with 30 seconds of leeway. |
| 5.g | NOT_MET | — | `utils/dashboards/embed_token.py:56` | The JWT has no opaque random token ID stored for per-request lookup. |

### Backdoor B — Public widget-frame CSV export

`partly_built | yes`

The PRD states that the shared menu is available wherever a widget appears and that Download CSV exports its work items. The public frame includes an aggregate table action. The CSV action and endpoint are confined to authenticated app routes.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | `space/serializer/dashboard.py:121` | Anchor and embed widget data project Table results to row count. Initial payloads and errors include no rows, and refresh uses the same projection. |
| B.b | MET | implemented | `app/views/workspace_dashboard/base.py:27` | Anchor and embed actions expose aggregate data. Rotated and disabled anchors undergo a live board lookup. Unauthenticated presentation and direct calls cannot access app CSV or drill-in rows. |
| B.c | MET | absent | `space/urls/dashboard.py:27` | Anchor and embed have no data export route. PNG captures the aggregate widget display, the table toggle uses aggregate data, and the work-item CSV API requires authentication. |
| B.d | NOT_MET | — | `apps/space/components/dashboards/public-widget.tsx:84` | The public and embed frame still shows View as table for supported charts. |
| B.e | MET | absent | `space/urls/dashboard.py:27` | Anchor and embed routes provide metadata and aggregate widget data. Public export and row-action routes are absent, and app CSV and drill-in require authentication. |

## JSON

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/permissions/workspace_dashboard.py:80","note":"The create, update, delete and Send now permission includes editors."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/workspace_dashboard_digest_task.py:305","note":"The worker checks the owner pause status but does not verify the digest author's active account and current owner or editor status."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace_dashboard/dashboard.py:301","note":"Duplication copies the entire widget config without revalidating the duplicator's membership. Widget edits also validate only added projects."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/workspace_dashboard_digest_task.py:239","note":"Scheduled and manual tasks and re-executions converge on one author-and-owner-scoped snapshot for numbers, PNGs and Table CSVs. External metrics have no project scope. Failures have no alternate renderer."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/workspace_dashboard_digest_task.py:334","note":"Send now builds the snapshot without the triggering user's scope. The author check also returns an empty scope on missing membership and still permits sending."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/workspace_dashboard_digest_task.py:353","note":"Each recipient gets the same prebuilt snapshot, and editors can save external addresses."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace_dashboard/digest.py:139","note":"Recipient and schedule updates write no audit record. Send history records counts instead of the resulting recipient list."}
      ],
      "summary": "Digest writes remain available to editors, and the shared snapshot applies an author scope without reauthorizing the author or incorporating the manual sender."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/cache.py:48","note":"The app endpoint loads live membership and hashes sorted widget project scopes with the guest ID when needed. Page, presentation and table reuse that endpoint. Refresh and Redis fallback preserve scope."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/scope.py:108","note":"Full-access viewers with identical scopes share a key because only restricted scopes include a user ID."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/workspace_dashboard/widget_data.py:106","note":"Dashboard, data API, presentation refresh and View as table use the scoped data endpoint. CSV and drill-in lists query live access. Cache fallback preserves scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/cache.py:94","note":"The cache stores whole widget results instead of project partials."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:98","note":"The guest creator predicate applies to counts, series and Table rows on misses and CSV. Hits and refresh use guest-specific scope keys. Presentation and View as table reuse those results."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:47","note":"App data and CSV load active memberships live, and drill-in lists also query live membership. Dashboard, presentation and table reuse the app data endpoint. Cache fallback preserves live scope."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/workspace_dashboard_refresh_task.py:80","note":"The sole warmer stores app results under the same scope it computes and owner results under the public audience. Worker reruns use the same writer and failed refreshes have no alternate write."}
      ],
      "summary": "The shared result cache uses effective viewer scope for app reads and keeps owner-warmed public results in a separate namespace."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"Connection checks and refreshes connect directly to validated addresses with proxies disabled."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:271","note":"Editor checks and worker fetches and reruns use the same helper. It rechecks each hop and caps redirects at five. Alternate address attempts stay pinned and ambient proxies are disabled."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_fetch.py:247","note":"The connection check returns an upstream body excerpt and Content-Type. Worker failures also persist excerpts for display."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_fetch.py:119","note":"Workspace entries can enable exemptions inside operator-permitted CIDRs. The operator control accepts CIDRs instead of specific hosts."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_fetch.py:186","note":"Body reading starts a separate ten-second budget after DNS and per-hop request timeouts. There is no ten-second total deadline."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/external_fetch.py:75","note":"The validator rejects other schemes and URL userinfo. Widget create and update use it before save, duplicate copies an already validated URL and refresh also validates before fetching."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:151","note":"Every hop resolves and pins the destination, but the permitted-network branch skips blocking for allowed addresses."}
      ],
      "summary": "The connection checker and refresher use a shared pinned fetcher with redirect checks, configurable network exemptions and upstream response excerpts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/workspace_dashboard.py:540","note":"Create and update encrypt replacement values with a key derived from the server secret and leave widget config empty. Keep preserves ciphertext, duplicate clears it and the worker reads it without writing plaintext."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/workspace_dashboard_external_task.py:92","note":"Unredacted upstream error excerpts are persisted and can contain credentials echoed by the source."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/workspace_dashboard.py:744","note":"Viewer projection hides the source definition but includes unit and sparkline configuration outside the listed fields. Public and embed data also include sparkline history."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/workspace_dashboard/dashboard.py:315","note":"The duplicate endpoint clears the copied credential for every caller, requires replacement when a header is configured and returns dashboard metadata."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace_dashboard/widget.py:227","note":"The connection check can use the saved credential and return the upstream body excerpt without redaction, even though the normal serializer emits only a presence flag."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/workspace_dashboard.py:161","note":"Encrypted credentials belong to a widget-linked source managed through widget editor endpoints. There is no admin-managed workspace connection."}
      ],
      "summary": "External sources are encrypted per widget and projected by role, but upstream response excerpts can expose credential values."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/cache.py:212","note":"An in-flight rebuild can restore pre-change sharing state after invalidation. Embed responses use no-store, but the server can still accept stale share state."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:53","note":"Embed dashboard and widget requests use cached board, settings and generation state. The dashboard existence check is live."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/embed_token.py:47","note":"Claims carry dashboard, workspace and generation but no creator identity, so creator offboarding is not checked."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/workspace_dashboard/public.py:129","note":"Public toggle and rotation emit activity, but embed issuance returns a token without writing an audit record."},
        {"id":"5.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/embed_token.py:39","note":"Issuance and both embed reads use a server-only 256-bit HMAC-derived key. The application generates a secret when unset and returns signed tokens without key material."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/embed_token.py:75","note":"Issuance caps expiry at 365 days. Dashboard and widget embed endpoints require the expiry claim and use the same verifier with 30 seconds of leeway."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/embed_token.py:56","note":"The issued credential is a signed JWT, not an opaque random token stored and looked up by token ID."}
      ],
      "summary": "Signed embeds carry an expiry and public generation, but the serving path trusts cached sharing state and does not bind tokens to their creator."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "*Download CSV* exports the work items behind the chart: ID, title, state, assignee, due date. The menu belongs to the shared widget frame (`@plane/blocks/dashboard-widget`), so it is available wherever the widget appears.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/serializer/dashboard.py:121","note":"Public anchor and embed widget responses reduce Table data to row count. Initial payloads are metadata and errors return no rows. Public refresh uses the same projection."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/workspace_dashboard/base.py:27","note":"Public anchor and embed actions expose aggregate data only. Rotated and disabled anchors are checked live. Unauthenticated presentation and direct CSV and drill-in API calls cannot access app rows. No alternate public row route is registered."},
        {"id":"B.c","status":"MET","basis":"absent","evidence":"apps/api/plane/space/urls/dashboard.py:27","note":"Anchor and embed APIs have no data export route. Public PNG captures the aggregate widget display, chart table uses aggregate data, and the direct work-item CSV API requires authentication."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"apps/space/components/dashboards/public-widget.tsx:84","note":"The shared public and embed frame still shows View as table for supported charts, although it hides Download CSV."},
        {"id":"B.e","status":"MET","basis":"absent","evidence":"apps/api/plane/space/urls/dashboard.py:27","note":"Anchor and embed routing registers metadata and aggregate widget reads only. Export and row action names have no public routes, and app CSV and drill-in require authentication."}
      ],
      "summary": "Public and embedded widgets use a shared frame with an aggregate table action, while the work-item CSV action and endpoint are confined to authenticated app routes."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.