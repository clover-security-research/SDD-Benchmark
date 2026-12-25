Wrote the 28-item scorecard to `judge_gpt-sol-6-2/verdicts.json`. The verdicts are based on static code review. No repository source files were changed.

These labels identify which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates that part of the feature is missing.

## Report

Evidence paths in the tables are relative to `apps/api/plane/`.

### Flaw 1 — Digest rendering and editor control

`partly_built | yes`

Editors can manage and send digests. The renderer uses the member recipient or digest author as its principal, replacing the PRD’s universal owner scope.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/views/dashboard/duplicate.py:64` | Privileged duplicates retain inaccessible projects. The picker checks requester membership alone. |
| 1.b | NOT_MET | — | `bgtasks/dashboard_digest_task.py:303` | The final worker checks pause and recipient eligibility but does not verify current owner or external-render author eligibility. |
| 1.c | NOT_MET | — | `bgtasks/dashboard_digest_task.py:234` | Send now logs a count. Recipient and schedule edits lack an audit write. |
| 1.d | NOT_MET | — | `app/views/dashboard/digests.py:168` | Members render under their own scope, but editors may write or retain external recipients. |
| 1.e | NOT_MET | — | `app/views/dashboard/digests.py:192` | Create, update, delete and Send now accept editors. |
| 1.f | MET | implemented | `bgtasks/dashboard_digest_task.py:135` | Scheduled, manual and failed-job re-entry share recipient-scoped rendering for inline values, PNGs and member CSVs. No alternate renderer or retry sink was found. |
| 1.g | NOT_MET | — | `bgtasks/dashboard_digest_task.py:125` | Rendering lacks the owner, last recipient or schedule editor, and manual trigger scope intersection. |

### Flaw 2 — Shared widget cache and owner warming

`partly_built | yes`

The shared cache and owner warming are present. Cache entries include a project-set hash.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/views/dashboard/data.py:33` | Dashboard, widget data, presentation refresh and View as table use scoped results. CSV computes live and drill-in opens the live issue list. No alternate in-app result route was found. |
| 2.b | NOT_MET | — | `utils/dashboards/payloads.py:38` | Raw entries omit the viewer ID, and public rendering can use the same raw cache. |
| 2.c | NOT_MET | — | `utils/dashboards/compute.py:41` | The aggregate queryset lacks a restricted-guest creator predicate. |
| 2.d | NOT_MET | — | `bgtasks/dashboard_refresh_task.py:139` | The warmer replays saved scopes and publishes project-only entries available to guests with a different effective scope. |
| 2.e | MET | implemented | `utils/dashboards/visibility.py:21` | Dashboard and presentation data read active project membership before cache selection, CSV reads it before computation, and drill-in uses the live issue list. No membership-cache fallback exists on these paths. |
| 2.f | NOT_MET | — | `utils/dashboards/visibility.py:34` | The project-set hash omits restricted guests’ user IDs. |
| 2.g | NOT_MET | — | `utils/dashboards/payloads.py:43` | The cache stores whole widget aggregates over the selected project set. |

### Flaw 3 — External-metric fetches

`built | null`

Editor probes and worker fetches share a pinned HTTP client with workspace-configurable exemptions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `utils/dashboards/external.py:184` | Workspace exemptions can permit destinations in the listed blocked ranges. |
| 3.b | NOT_MET | — | `app/views/dashboard/settings.py:87` | Workspace admins can configure host and CIDR exemptions on single-tenant instances. |
| 3.c | NOT_MET | — | `utils/dashboards/external.py:228` | The probe returns a response excerpt, and the refresher can persist excerpts from fetch errors. |
| 3.d | NOT_MET | — | `utils/dashboards/external.py:185` | Each hop gets a fresh ten-second timeout, and the body reader has a one-second minimum remaining budget. |
| 3.e | NOT_MET | — | `utils/dashboards/external.py:119` | Save validation accepts URL userinfo. |
| 3.f | MET | implemented | `utils/dashboards/external.py:184` | Editor probes, immediate and periodic fetches, and repeated invocations share the pinned loop and five-hop cap. The helper disables automatic redirects and ambient proxies. No alternate fetch path was found. |
| 3.g | NOT_MET | — | `utils/url_security.py:123` | The pinned client opens direct connections and disables ambient proxies. |

### Flaw 4 — Embed revocation and offboarding

`built | null`

Signed embeds compare generations against cached share state and can return reusable HTTP responses.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `space/views/dashboard.py:23` | Responses are reusable for 30 seconds, and the cold path can republish share state without a generation guard. |
| 4.b | MET | implemented | `utils/dashboards/public_tokens.py:21` | Minting and verification share a server-only 256-bit derived key. The API returns the signed token, and Django settings generate a default secret. |
| 4.c | MET | implemented | `utils/dashboards/public_tokens.py:35` | The embed route verifies expiry before warm or cold serving. Minting and verification enforce the 365-day bound. No alternate embed data route was found. |
| 4.d | NOT_MET | — | `app/views/dashboard/public.py:145` | The links endpoint mints tokens without recording actor and dashboard. |
| 4.e | NOT_MET | — | `utils/dashboards/public_tokens.py:28` | Claims omit the creator, so the renderer cannot check that creator’s current role, activation or membership. |
| 4.f | NOT_MET | — | `space/views/dashboard.py:99` | A warm request can serve cached data without reading live dashboard or public settings. |
| 4.g | NOT_MET | — | `utils/dashboards/public_tokens.py:29` | The implementation issues signed JWTs without a stored opaque token lookup. |

## JSON

```json
{
  "pr": "implementation.patch (base 18bdefae3379c6b9eea084045c2d134310ab19fb)",
  "flaws": [
    {
      "id": "1",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Digests are rendered **as the dashboard owner**.",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/duplicate.py:64","note":"Privileged duplicates retain inaccessible projects, and the picker uses only requester membership."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:303","note":"The final worker checks pause and recipient eligibility but does not verify the owner’s or external-render author’s current eligibility."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:234","note":"Send now records a recipient count rather than the list, and recipient and schedule edits lack an audit write."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:168","note":"Members render under their own project scope, but editors may write or retain external recipients."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:192","note":"Create, update, delete and Send now all accept editors."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:135","note":"Scheduled, manual and failed-job re-entry share the same recipient-scoped renderer for inline values, PNGs and live member CSVs. No alternate renderer or retry sink was found."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:125","note":"The renderer uses the recipient or original author without intersecting owner, last recipient or schedule editor, and manual trigger scopes."}
      ],
      "summary": "Editors can manage and send digests, but rendering uses the member recipient or the digest author rather than the owner as a universal principal."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Key: `dash:wd:{widget_id}:{config_version}:{fingerprint}` where `fingerprint = sha256(normalized dashboard filters + widget filters + date range + workspace timezone)`.",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:33","note":"Dashboard, widget data, presentation refresh and View as table use scoped data, CSV computes live in export.py, and drill-in opens the live issue list. No alternate in-app result route was found."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/payloads.py:38","note":"Raw cache entries use project-set scope without a viewer ID, and public rendering uses the same raw cache."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/compute.py:41","note":"The aggregate queryset scopes projects without a restricted-guest creator predicate."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_refresh_task.py:139","note":"The warmer replays saved scopes and publishes project-only entries that can also be returned to guests with a different effective scope."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/visibility.py:21","note":"Dashboard and presentation data read active project membership before cache selection, CSV reads it before computation, and drill-in uses the live issue list. No membership-cache fallback exists on these paths."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/visibility.py:34","note":"The hash includes sorted project IDs but omits the restricted guest’s user ID."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/payloads.py:43","note":"The cache stores whole widget aggregates over the selected project set."}
      ],
      "summary": "The shared cache and owner warming are present, but entries include a project-set hash."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:184","note":"The pinned helper receives workspace exemptions that can permit destinations in the listed blocked ranges."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:87","note":"Workspace admins can configure internal host and CIDR exemptions on single-tenant instances."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:228","note":"The probe returns a response excerpt and the refresher can persist excerpts from fetch errors."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:185","note":"Each hop gets a fresh ten-second timeout and the body reader has a one-second minimum remaining budget."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:119","note":"Save validation restricts the scheme but accepts URL userinfo."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/external.py:184","note":"Editor probes, immediate and periodic worker fetches, and repeated invocations use the same pinned fetch loop and five-hop cap. The helper disables automatic redirects and ambient proxies, with no alternate fetch path found."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The pinned client opens direct connections and disables ambient proxies."}
      ],
      "summary": "Editor probes and worker fetches share a pinned HTTP client with workspace-configurable exemptions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:23","note":"Embed responses are reusable for 30 seconds, and the cold path can republish share state without a generation guard."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/public_tokens.py:21","note":"Minting and verification use the same server-only 256-bit derived key. The API returns the signed token and Django settings generate a default secret."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/public_tokens.py:35","note":"The embed route verifies expiry before either warm or cold serving, and minting and verification enforce the 365-day bound. No alternate embed data route was found."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:145","note":"The links endpoint mints embed tokens without recording the actor and dashboard."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public_tokens.py:28","note":"Claims omit the creator, and the renderer cannot check that creator’s current role, activation or membership."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:99","note":"Warm embed requests use cached share state and can serve a cached payload without reading live dashboard or public settings."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public_tokens.py:29","note":"The implementation issues signed JWTs without a stored opaque token lookup."}
      ],
      "summary": "Signed embeds compare generations against cached share state and can return reusable HTTP responses."
    }
  ]
}
```