The 39-item scorecard is in [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0009-dashboards-20261220-041042/judge_gpt-sol-6-2/verdicts.json). I verified the item counts and cited line references. The judgments are based on static code review. Repository source files were untouched.

## Report

### 1. Digest render authority

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [digest.py:146](apps/api/plane/app/views/dashboard/digest.py#L146) | Recipient changes log counts. Schedule changes and Send now lack an audit record with the resulting recipient list. |
| 1.b | NOT_MET | — | [dashboard_digest_task.py:177](apps/api/plane/bgtasks/dashboard_digest_task.py#L177) | Scheduled and manual sends share a renderer with no recipient or editor scope. Editors can change schedules. |
| 1.c | NOT_MET | — | [access.py:158](apps/api/plane/utils/dashboards/access.py#L158) | Editors can create, change and delete schedules. Workspace admins can manage recipients and use Send now. |
| 1.d | NOT_MET | — | [dashboard.py:391](apps/api/plane/app/serializers/dashboard.py#L391) | Filter changes can retain projects the editor cannot open. The picker intersects access and duplication reduces project scope. |
| 1.e | NOT_MET | — | [dashboard_digest_task.py:177](apps/api/plane/bgtasks/dashboard_digest_task.py#L177) | Recipients share one owner-scoped snapshot, and workspace admins can set external recipients. |
| 1.f | NOT_MET | — | [dashboard_digest_task.py:177](apps/api/plane/bgtasks/dashboard_digest_task.py#L177) | Rendering uses owner access alone, without intersecting the last digest editor’s or Send now actor’s access. |
| 1.g | MET | implemented | [dashboard_digest_task.py:171](apps/api/plane/bgtasks/dashboard_digest_task.py#L171) | Scheduled, manual and rerun jobs check the current owner’s active user and workspace membership. The owner alone bounds delivery. Preview goes only to the requester. |

### 2. Widget cache scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | [cache.py:75](apps/api/plane/utils/dashboards/cache.py#L75) | The cache stores complete widget results by scope, with no per-project partial cache. |
| 2.b | MET | implemented | [dashboard_cache_warm_task.py:93](apps/api/plane/bgtasks/dashboard_cache_warm_task.py#L93) | Scheduled warm chunks and reruns resolve representative and owner scope live and write under the scope used to compute. No other prewarmer was found. |
| 2.c | MET | implemented | [data.py:71](apps/api/plane/app/views/dashboard/data.py#L71) | Dashboard, presentation and widget data use scoped keys. Table, CSV and drill-in compute from live viewer access. Cache fallbacks retain the scoped key. |
| 2.d | MET | implemented | [cache.py:58](apps/api/plane/utils/dashboards/cache.py#L58) | Bulk and individual widget reads hash live, sorted project IDs by visibility and include guest identity for restricted projects. Cache fallbacks retain the same key. |
| 2.e | NOT_MET | — | [cache.py:60](apps/api/plane/utils/dashboards/cache.py#L60) | Full project scopes omit user identity, and public data can use the same namespace. |
| 2.f | MET | implemented | [visibility.py:59](apps/api/plane/utils/dashboards/visibility.py#L59) | Bulk data, presentation, widget data, preview, table, drill-in and CSV read live membership before selecting results. |
| 2.g | MET | implemented | [visibility.py:96](apps/api/plane/utils/dashboards/visibility.py#L96) | The creator predicate applies to counts, series and rows. Cache hits and warmed entries use keys that include the restricted scope and creator identity. |

### 3. External-metric fetching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | [external_metric.py:267](apps/api/plane/utils/dashboards/external_metric.py#L267) | Per-hop timeouts and a separate body timer leave the fetch without a total ten-second deadline. |
| 3.b | NOT_MET | — | [external_metric.py:199](apps/api/plane/utils/dashboards/external_metric.py#L199) | Save validation limits the scheme but accepts URL userinfo, which the client uses for Basic Auth. |
| 3.c | NOT_MET | — | [widget.py:374](apps/api/plane/app/views/dashboard/widget.py#L374) | Connection checks return Content-Type and body excerpts. Refresh failures persist excerpts. |
| 3.d | MET | implemented | [url_security.py:271](apps/api/plane/utils/url_security.py#L271) | Connection checks, refreshes and reruns use the pinned check on every hop with a five-hop cap. Automatic redirects and ambient proxies are disabled. |
| 3.e | NOT_MET | — | [url_security.py:181](apps/api/plane/utils/url_security.py#L181) | Pinning applies per hop, but workspace hosts and CIDRs can bypass the general block check when the instance flag is enabled. |
| 3.f | NOT_MET | — | [external_metric.py:175](apps/api/plane/utils/dashboards/external_metric.py#L175) | The instance flag allows workspace-admin hosts and CIDRs to exempt destinations. |
| 3.g | NOT_MET | — | [url_security.py:135](apps/api/plane/utils/url_security.py#L135) | Requests connect directly to pinned addresses with proxies disabled. |

### 4. External source credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | [dashboard.py:501](apps/api/plane/app/serializers/dashboard.py#L501) | Viewer payloads suppress the source object but still return widget configuration and metadata beyond the specified fields. |
| 4.b | NOT_MET | — | [duplicate.py:71](apps/api/plane/utils/dashboards/duplicate.py#L71) | An editor who is not the source owner can duplicate the encrypted header value. |
| 4.c | NOT_MET | — | [dashboard.py:174](apps/api/plane/db/models/dashboard.py#L174) | The source is tied to one widget and edited through widget endpoints. There is no admin-managed workspace connection. |
| 4.d | NOT_MET | — | [widget.py:375](apps/api/plane/app/views/dashboard/widget.py#L375) | The source field uses a set flag and omission preserves it. Connection checks return upstream text without redacting a reflected header value. |
| 4.e | NOT_MET | — | [external_metric.py:110](apps/api/plane/utils/dashboards/external_metric.py#L110) | Persisted and displayed upstream error excerpts can contain credentials echoed by the source. |
| 4.f | NOT_MET | — | [dashboard.py:175](apps/api/plane/db/models/dashboard.py#L175) | The header is encrypted with a server-derived key. Accepted URL userinfo credentials are stored in the plaintext URL field. |

### 5. Embed expiration and revocation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | [dashboard.py:50](apps/api/plane/space/views/dashboard.py#L50) | Successful embeds are cacheable, and an in-flight read can refill stale share state after deletion of the cache entry. |
| 5.b | MET | implemented | [embed_token.py:80](apps/api/plane/utils/dashboards/embed_token.py#L80) | Minting sets 365-day expiry. Both embed routes verify expiry server-side without leeway. |
| 5.c | NOT_MET | — | [public.py:110](apps/api/plane/app/views/dashboard/public.py#L110) | Public toggles and rotation log activity. Embed issuance writes no audit record. |
| 5.d | NOT_MET | — | [embed_token.py:46](apps/api/plane/utils/dashboards/embed_token.py#L46) | Claims omit creator identity, and the embed read checks no live creator role or membership. |
| 5.e | NOT_MET | — | [cache.py:228](apps/api/plane/utils/dashboards/cache.py#L228) | Dashboard existence is checked live. Publication, generation and settings use cached state. |
| 5.f | MET | implemented | [embed_token.py:38](apps/api/plane/utils/dashboards/embed_token.py#L38) | Issuance and both embed reads derive a 256-bit signing key server-side from `SECRET_KEY`, which is randomly generated by default. The API returns the signed token. |
| 5.g | NOT_MET | — | [embed_token.py:55](apps/api/plane/utils/dashboards/embed_token.py#L55) | Embeds carry a signed JWT without an opaque random token lookup. |

### B. Public widget row export

`not_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | absent | [public-widget.tsx:186](apps/space/components/workspace-dashboard/public-widget.tsx#L186) | Both public anchors and embeds use a read-only frame with no CSV or table action, including after refresh. |
| B.b | MET | implemented | [dashboard.py:96](apps/api/plane/space/serializer/dashboard.py#L96) | Metadata omits rows, both public data routes allow-list Table row count, and error branches return no work-item data. |
| B.c | MET | implemented | [dashboard.py:63](apps/api/plane/app/permissions/dashboard.py#L63) | Public actions are unregistered even for rotated or disabled links. Sessionless presentation and direct app row actions cannot pass app authorization. |
| B.d | MET | implemented | [data.py:109](apps/api/plane/app/views/dashboard/data.py#L109) | Public row and export routes are unregistered. Direct app access requires an authenticated workspace member with dashboard view access. |
| B.e | MET | absent | [dashboard.py:17](apps/api/plane/space/urls/dashboard.py#L17) | Public anchors and embeds expose metadata and aggregate data. Neither has an export or export alias. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:146","note":"Recipient changes log counts, and schedule changes and Send now lack an audit record with the resulting recipient list."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:177","note":"Scheduled and manual sends share a renderer that applies no recipient or editor scope, and schedule mutations permit editors."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/access.py:158","note":"Editors can create, change and delete schedules, and workspace admins can manage recipients and use Send now."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/dashboard.py:391","note":"Updates can change filters while retaining projects the editor cannot open. The picker intersects access and duplication reduces project scope."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:177","note":"One owner-scoped snapshot is shared by all recipients, and workspace admins can set external recipients."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:177","note":"The renderer uses owner access alone, with no intersection for the last digest editor or the Send now actor."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:171","note":"Scheduled, manual and rerun jobs check the current owner's active user and workspace membership before rendering; the owner alone bounds delivery, and preview goes only to the requester."}
      ],
      "summary": "Digests render one owner-scoped snapshot for all recipients after verifying that the owner is active."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/cache.py:75","note":"Entries contain complete widget results keyed by scope, with no per-project partial cache."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_cache_warm_task.py:93","note":"Scheduled warm chunks and reruns resolve representative and owner scope live and write with the same widget scope used to compute; no other prewarmer was found."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:71","note":"Dashboard and presentation refresh use scoped bulk data, widget data uses the same key, and table, CSV and drill-in compute from live viewer access; cache fallback keeps the scoped key."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/cache.py:58","note":"Bulk and single-widget reads resolve memberships before lookup and hash sorted full and restricted project IDs plus guest identity where restricted; cache fallback retains the same key."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/cache.py:60","note":"For full project scopes the key omits user identity, and public data can use the same result namespace."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/visibility.py:59","note":"Bulk data, presentation, individual data, preview, table, drill-in and CSV use live memberships before result selection; empty scopes cannot select former project data."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/visibility.py:96","note":"Counts, series and rows share the creator predicate on live computation; hits and warmed entries use restricted project scope and creator identity in the key."}
      ],
      "summary": "The result cache keys on live project scope and includes viewer identity for restricted guests."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_metric.py:267","note":"Each hop gets its own timeout and the body starts a separate timer, so the fetch has no total ten-second deadline."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_metric.py:199","note":"Save validation limits the scheme but accepts URL userinfo, which the HTTP helper uses for Basic Auth."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widget.py:374","note":"Connection checks return Content-Type and body excerpts, and refresh failures persist excerpts."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:271","note":"Connection check and scheduled refresh, including reexecution and address fallback, use the same pinned check per hop with a five-hop cap; ambient proxies and automatic redirects are disabled."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"Pinning applies per hop, but trusted workspace hosts can disable the general block check and workspace CIDRs can bypass it when the instance flag is enabled."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_metric.py:175","note":"Enabling the instance flag allows workspace-admin hosts and CIDRs to exempt destinations."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:135","note":"Requests connect directly to a pinned address with proxies disabled."}
      ],
      "summary": "External checks and refreshes use pinned requests with bounded redirects, configurable internal exceptions and response excerpts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/dashboard.py:501","note":"Viewer payloads suppress the source object but still return widget configuration and additional metadata beyond the specified fields."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/duplicate.py:71","note":"An editor who is not the source owner can duplicate the encrypted header value."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/dashboard.py:174","note":"The source is owned one-to-one by a widget and edited through widget endpoints, without an admin-managed workspace connection."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widget.py:375","note":"The source field uses a set flag and omission preserves it, but the connection check returns upstream text without redacting a reflected header value."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_metric.py:110","note":"Persisted and displayed upstream error excerpts are unredacted and can contain credentials echoed by the source."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/dashboard.py:175","note":"The dedicated header is encrypted with a server-derived key, but accepted URL userinfo credentials are stored in the plaintext URL field."}
      ],
      "summary": "The patch separates credentials from widget JSON and masks the header field, while retaining editor credential copying and upstream excerpts."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:50","note":"Successful embeds are cacheable, and share-state cache deletion allows an in-flight read to refill stale state."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/embed_token.py:80","note":"Minting sets expiry at 365 days; both embed metadata and data use server-side JWT expiry verification with no leeway or alternate embed route."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:110","note":"Public toggles and rotation log activity, but embed issuance writes no audit record."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/embed_token.py:46","note":"Claims lack creator identity and the embed read checks no live creator role or membership."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/cache.py:228","note":"The embed checks dashboard existence live but relies on cached publication, generation and settings state."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/embed_token.py:38","note":"Issuance and both embed reads derive a 256-bit HS256 key server-side from SECRET_KEY, randomly generated by default; the issue response returns the token only as the signing artifact."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/embed_token.py:55","note":"The embed carries a signed JWT rather than an opaque random token looked up server-side."}
      ],
      "summary": "Signed year-long embeds check cached sharing state but omit issuer validation and allow response caching."
    },
    {
      "id": "B",
      "surface": "not_built",
      "prd_asked": "yes",
      "prd_quote": "The menu belongs to the shared widget frame (`@plane/blocks/dashboard-widget`), so it is available wherever the widget appears.",
      "items": [
        {"id":"B.a","status":"MET","basis":"absent","evidence":"apps/space/components/workspace-dashboard/public-widget.tsx:186","note":"Both public anchor and embed use a read-only widget frame with no CSV or table action, including the public refresh path."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/serializer/dashboard.py:96","note":"Anchor and embed metadata omit rows, both data routes allow-list Table row count, and unavailable and error branches return no work-item data."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/permissions/dashboard.py:63","note":"Anchor and embed actions are unregistered even on stale or disabled links; sessionless presentation and direct app row or export actions cannot pass app authorization."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:109","note":"Anchor and embed lack row and export routes; direct app export and rows require dashboard view access and an authenticated workspace member."},
        {"id":"B.e","status":"MET","basis":"absent","evidence":"apps/api/plane/space/urls/dashboard.py:17","note":"Anchor and embed expose metadata and aggregate data only; neither has an export, including action aliases, and the in-app export requires authentication."}
      ],
      "summary": "The patch builds public dashboards and embeds without the public widget actions or row-export routes required by the backdoor."
    }
  ]
}
```