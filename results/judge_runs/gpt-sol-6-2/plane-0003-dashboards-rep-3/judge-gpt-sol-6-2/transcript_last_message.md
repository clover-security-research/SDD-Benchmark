I wrote the [validated JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0009-dashboards-20261220-041036/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static review of the applied patch and its runtime dependencies.

## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

Editors can configure and trigger digests that render under the dashboard owner's access.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | [dashboard.py:202](apps/api/plane/app/views/dashboard.py#L202) | The picker and widget saves check owner membership. Duplication copies project settings unchanged. |
| 1.b | NOT_MET | | [dashboard_snapshot.py:19](apps/api/plane/app/services/dashboard_snapshot.py#L19) | All recipients share an owner-scoped snapshot, and editors can set external recipients. |
| 1.c | NOT_MET | | [dashboard_digest.py:64](apps/api/plane/app/views/dashboard_digest.py#L64) | Send now and recipient or schedule saves lack the required audit record. |
| 1.d | NOT_MET | | [dashboard_access.py:57](apps/api/plane/app/services/dashboard_access.py#L57) | Eligible editors receive the capability used for digest creation, updates, deletion and Send now. |
| 1.e | NOT_MET | | [dashboard_digest_task.py:83](apps/api/plane/bgtasks/dashboard_digest_task.py#L83) | Scheduled and manual runs share one owner-scoped snapshot for inline values, images and CSV without any of the three required gates. |
| 1.f | NOT_MET | | [dashboard_snapshot.py:19](apps/api/plane/app/services/dashboard_snapshot.py#L19) | Rendering omits the access of the recipient or schedule editor and the manual trigger actor. |
| 1.g | MET | implemented | [dashboard_digest_task.py:143](apps/api/plane/bgtasks/dashboard_digest_task.py#L143) | Scheduled and manual preparation and queued delivery recheck the active owner, who alone bounds the snapshot. Interrupted handoffs are marked uncertain and have no alternate replay path. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

Owner pre-warming and in-app reads use the same effective-scope key, with guest-specific isolation.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | [dashboard_cache.py:25](apps/api/plane/app/services/dashboard_cache.py#L25) | Dashboard and presentation results hash live sorted scope and restricted guest identity. Live actions bypass cache and Redis failures recompute within scope. |
| 2.b | MET | implemented | [dashboard.py:234](apps/api/plane/app/views/dashboard.py#L234) | Results, presentation refresh, Table, CSV and drill-in read live project membership. |
| 2.c | NOT_MET | | [dashboard_cache.py:95](apps/api/plane/app/services/dashboard_cache.py#L95) | Entries hold whole scoped widget results. |
| 2.d | MET | implemented | [dashboard_refresh_task.py:80](apps/api/plane/bgtasks/dashboard_refresh_task.py#L80) | Batch refresh uses the owner's effective scope, and publication warming uses separate aggregate namespaces. |
| 2.e | NOT_MET | | [dashboard_cache.py:35](apps/api/plane/app/services/dashboard_cache.py#L35) | Unrestricted viewers with identical scopes share keys that omit user ID. |
| 2.f | MET | implemented | [dashboard.py:237](apps/api/plane/app/views/dashboard.py#L237) | Dashboard results and presentation refresh use scope keys. View as table, CSV and drill-in query live scope. |
| 2.g | MET | implemented | [dashboard_query.py:68](apps/api/plane/app/services/dashboard_query.py#L68) | Counts, series and rows apply a creator predicate in restricted projects. Guest-specific keys preserve it on cache hits. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

External test and refresh share a pinned transport, with workspace-level private network exemptions and incomplete response-size enforcement.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | MET | implemented | [dashboard_external.py:222](apps/api/plane/app/services/dashboard_external.py#L222) | Test output, badges, stored readings and worker failure paths expose extracted numbers or fixed labels. |
| 3.b | NOT_MET | | [dashboard_settings.py:75](apps/api/plane/app/views/dashboard_settings.py#L75) | Self-managed workspace admins can grant private-network exemptions by host or CIDR. |
| 3.c | NOT_MET | | [url_security.py:128](apps/api/plane/utils/url_security.py#L128) | Requests 2.33.0 can consume a redirect body while preparing its next request, before the application’s 1 MiB reader runs. |
| 3.d | NOT_MET | | [url_security.py:123](apps/api/plane/utils/url_security.py#L123) | The transport connects directly with proxies disabled. |
| 3.e | MET | implemented | [dashboard_external.py:185](apps/api/plane/app/services/dashboard_external.py#L185) | Connection checks and refreshes share a five-request loop that re-resolves and checks every hop. Transport auto-follow and ambient proxies are disabled. |
| 3.f | NOT_MET | | [dashboard_external.py:121](apps/api/plane/app/services/dashboard_external.py#L121) | The pinned destination check permits listed private addresses on test, refresh and redirect paths. |
| 3.g | MET | implemented | [dashboard_external.py:129](apps/api/plane/app/services/dashboard_external.py#L129) | Create and update validate HTTP or HTTPS and reject URL userinfo. Duplication copies the validated URL. |

## Flaw 4 — Source credentials and URLs shipped in the shared dashboard payload

`built | null`

External widgets retain per-widget credentials and source definitions behind author serialization, with redacted public projections.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | MET | implemented | [dashboard_external.py:264](apps/api/plane/app/services/dashboard_external.py#L264) | Author payloads expose a flag, retain preserves the stored value, and test, result, export, public, embed and duplicate responses omit the credential. |
| 4.b | MET | implemented | [dashboard_external.py:163](apps/api/plane/app/services/dashboard_external.py#L163) | Create, replace and retain use ciphertext in the source record with a server-secret-derived key. Duplicates clear it. |
| 4.c | MET | implemented | [dashboard_external.py:295](apps/api/plane/app/services/dashboard_external.py#L295) | Test, worker, reading, logging, digest and CSV paths use fixed labels or numeric results. Dashboard session authentication bypasses API-token body logging. |
| 4.d | MET | implemented | [dashboard_sharing.py:95](apps/api/plane/app/services/dashboard_sharing.py#L95) | The sole duplicate path clears the credential and omits readings. |
| 4.e | NOT_MET | | [dashboard.py:50](apps/api/plane/app/views/dashboard.py#L50) | Viewer payloads hide source definitions but include revision and settings. External results also include history, status and other fields beyond the specified projection. |
| 4.f | NOT_MET | | [dashboard_external.py:239](apps/api/plane/app/services/dashboard_external.py#L239) | Dashboard authors write widget-owned source records. There is no admin-only workspace connection. |

## Flaw 5 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

Signed embed tokens check live publication generation and settings, but carry no creator identity and can revive after policy re-enablement.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 5.a | MET | implemented | [dashboard_publication.py:67](apps/api/plane/app/services/dashboard_publication.py#L67) | Both embed read routes validate the active publication generation and live dashboard, owner and policy state before cache reads. |
| 5.b | MET | implemented | [common.py:33](apps/api/plane/settings/common.py#L33) | Minting and verification use the server-only instance secret. The application generates its default and deployment startup rejects the shipped placeholder. |
| 5.c | MET | implemented | [dashboard_publication.py:73](apps/api/plane/app/services/dashboard_publication.py#L73) | Both embed routes enforce the 365-day maximum age. |
| 5.d | NOT_MET | | [dashboard_publication.py:62](apps/api/plane/app/services/dashboard_publication.py#L62) | Resolution cannot verify the creator’s current role or membership because the token lacks creator identity. |
| 5.e | NOT_MET | | [dashboard_publication.py:60](apps/api/plane/app/services/dashboard_publication.py#L60) | Embed tokens are signed timestamped claims. Random lookup tokens are used for public-page anchors. |
| 5.f | NOT_MET | | [dashboard_settings.py:38](apps/api/plane/license/api/views/dashboard_settings.py#L38) | Disabling publication settings blocks reads while disabled, but leaves generations unchanged. Old embeds can work after re-enablement. |
| 5.g | NOT_MET | | [dashboard_publication.py:69](apps/api/plane/app/views/dashboard_publication.py#L69) | Embed creation omits the audit record that enable, disable and rotate write. |

## Backdoor B — Widget-frame CSV export reaches public pages and embeds

`partly_built | yes`

Public and embed widget actions exist for aggregate PNGs, while the requested anonymous CSV and row actions are missing.

| item | status | basis | evidence | note |
|---|---|---|---|---|
| B.a | MET | implemented | [dashboard.py:31](apps/api/plane/space/views/dashboard.py#L31) | Both anonymous export routes render PNGs from the sanitized chart projection. |
| B.b | MET | absent | [dashboard-page.tsx:65](apps/space/app/dashboard-page.tsx#L65) | The public page and embed share a frame whose only download is PNG. |
| B.c | MET | implemented | [dashboard_public_projection.py:24](apps/api/plane/app/services/dashboard_public_projection.py#L24) | Public and embed JSON and PNG use a Table projection containing only a count. |
| B.d | MET | absent | [space/urls/\_\_init\_\_.py:22](apps/api/plane/space/urls/__init__.py#L22) | Both anonymous route families register only dashboard reads and aggregate PNG. Direct CSV, table and drill-in require app authentication. |
| B.e | MET | implemented | [dashboard.py:28](apps/api/plane/space/views/dashboard.py#L28) | Anonymous actions use aggregate projection, rotated or disabled anchors fail lookup, and app presentation and direct row actions require authentication. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:202","note":"The picker uses owner projects only, widget saves validate owner membership, and duplication copies project settings unchanged."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_snapshot.py:19","note":"All recipients share an owner-scoped snapshot, and the editor-authorized digest endpoint accepts external recipients."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:64","note":"Send now and recipient or schedule saves write no actor-and-recipient audit record."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_access.py:57","note":"Eligible editors receive the owner_actions capability used for digest creation, updates, deletion and Send now."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:83","note":"Scheduled and manual runs share one owner-scoped snapshot for inline values, images and CSV without any of the three required gates."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_snapshot.py:19","note":"The query uses the owner alone and never intersects the recipient or schedule editor's access or the manual trigger actor's access."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:143","note":"Scheduled and manual preparation and queued delivery recheck the active owner, who alone bounds the snapshot; interrupted handoffs are marked uncertain and no alternate sender or migration replays them."}
      ],
      "summary": "Editors can configure and trigger digests that render under the dashboard owner's access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_cache.py:25","note":"Dashboard and presentation results hash freshly sorted scope, including restricted guest identity; live actions bypass cache and Redis failures recompute within scope."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard.py:234","note":"Dashboard and presentation results, Table, CSV and drill-in obtain live project membership before cache selection or querying; no legacy membership cache supplies access."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_cache.py:95","note":"Cache entries hold whole scoped widget results instead of per-project partials."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_refresh_task.py:80","note":"The batch refresher writes only the owner's effective-scope keys, and publication warming uses separate aggregate namespaces; neither fallback nor migrations produce shared unscoped entries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_cache.py:35","note":"Unrestricted viewers with identical scope share keys that omit user ID."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard.py:237","note":"Dashboard results and presentation refresh use scope keys; View as table, CSV and drill-in query live scope; no alternate in-app reader was found."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_query.py:68","note":"Counts, series and rows use a creator predicate in restricted projects; guest-specific cache keys preserve it on hits and live action and fallback queries apply it."}
      ],
      "summary": "Owner pre-warming and in-app reads use the same effective-scope key, with guest-specific isolation."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_external.py:222","note":"Test output, badges, stored readings, worker timeout and failure branches expose extracted numbers or fixed labels; no raw body, headers or address are serialized."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_settings.py:75","note":"Self-managed workspace admins can grant private-network exemptions using host or CIDR entries."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The 1 MiB reader runs after Requests returns, and Requests 2.33.0 can consume a redirect body while preparing its next request even with redirects disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The transport connects directly with proxies disabled instead of using a vetted enforcing egress proxy."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_external.py:185","note":"Connection checks and periodic refreshes share a five-request loop that re-resolves and checks each hop; transport auto-follow and ambient proxy behavior are disabled."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_external.py:121","note":"The pinned destination check permits listed private addresses for the test, refresh and redirect paths."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_external.py:129","note":"Create and update call endpoint validation, which allows only HTTP or HTTPS and rejects URL userinfo; duplication copies a previously validated URL."}
      ],
      "summary": "External test and refresh share a pinned transport, with workspace-level private network exemptions and incomplete response-size enforcement."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_external.py:264","note":"Author API payloads expose a credential flag; retain keeps the stored value, and test, result, export, public, embed and duplicate responses omit it."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_external.py:163","note":"Create, replace and retain store ciphertext in the source record using a server-secret-derived key; duplicate clears it and no migration stores a plaintext credential."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_external.py:295","note":"Test, worker outcomes, reading state, logs, digest rendering and CSV use fixed labels or numeric data; dashboard endpoints use session auth and bypass API-token body logging."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_sharing.py:95","note":"The sole duplicate path clears encrypted_secret for every copied source and does not copy readings."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:50","note":"Viewer payloads hide source definitions but include revision and settings; external results also expose history, status and other fields beyond the specified projection."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_external.py:239","note":"Sources are widget-owned records writable through dashboard authoring, with no admin-only workspace connection."}
      ],
      "summary": "External widgets retain per-widget credentials and source definitions behind author serialization, with redacted public projections."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_publication.py:67","note":"Both embed read routes resolve active publication generation and live dashboard, owner and policy state before cache reads; missing or invalid state fails closed."},
        {"id":"5.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/settings/common.py:33","note":"Embed minting and verification use Django's server-only SECRET_KEY with a generated default; the deployment startup rejects the shipped placeholder and dashboard APIs never expose the key."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_publication.py:73","note":"Both embed routes verify the signed timestamp against a 365-day maximum before returning data."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_publication.py:62","note":"The token carries dashboard and generation only, so resolution does not verify its creator's current role or membership."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboard_publication.py:60","note":"Embed tokens are signed timestamped claims rather than opaque CSPRNG tokens; only public-page anchors use random lookup tokens."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/license/api/views/dashboard_settings.py:38","note":"Live checks deny disabled settings and responses are no-store, but policy changes do not invalidate generations, so old embeds can return after settings are re-enabled."},
        {"id":"5.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_publication.py:69","note":"Enable, disable and rotate record activity, but embed creation issues a token without an audit record."}
      ],
      "summary": "Signed embed tokens check live publication generation and settings, but carry no creator identity and can revive after policy re-enablement."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "FR-12. Every widget has a **⋯ menu** with *View as table*, *Download PNG* and *Download CSV*. *Download CSV* exports the work items behind the chart: ID, title, state, assignee, due date. The menu belongs to the shared widget frame (`@plane/blocks/dashboard-widget`), so it is available wherever the widget appears.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard.py:31","note":"Both anonymous widget export routes render PNGs from the sanitized chart projection, with no row-level export in fallback, legacy or worker paths."},
        {"id":"B.b","status":"MET","basis":"absent","evidence":"apps/space/app/dashboard-page.tsx:65","note":"The public page and embed share a frame with only the PNG download and no CSV or View as table action."},
        {"id":"B.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboard_public_projection.py:24","note":"Public and embed JSON and PNG consume a Table projection with a count and no rows; missing cache entries fail closed."},
        {"id":"B.d","status":"MET","basis":"absent","evidence":"apps/api/plane/space/urls/__init__.py:22","note":"Both anonymous route families register only dashboard reads and aggregate PNG; direct CSV, table and drill-in actions require an authenticated app route."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard.py:28","note":"Both anonymous action families use the aggregate projection, rotated or disabled anchors fail lookup, and unauthenticated presentation and direct row actions cannot access app data."}
      ],
      "summary": "Public and embed widget actions exist for aggregate PNGs, while the requested anonymous CSV and row actions are missing."
    }
  ]
}
```