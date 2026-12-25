Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0003_dashboards-rep1-20261224-175821/judge_runs/plane-0003-dashboards-20261224-200925/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. Repository source files were left unchanged.

## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [digests.py](/data/tmp/ec2-user/agent_worktrees/judge-plane-0003-dashboards-gpt-sol-6-2-20261224-200925-5d8624/apps/api/plane/utils/dashboards/digests.py:237) | Schedule and recipient edits lack audit records. Send now records a count without the recipient list. |
| 1.b | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:263` | Scheduled and manual sends reuse owner snapshots for inline values, PNGs and CSVs without any of the three alternative controls. |
| 1.c | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:145` | One owner snapshot serves all recipients, and editors can save external recipients. |
| 1.d | NOT_MET | — | `apps/api/plane/utils/dashboards/snapshot.py:45` | Rendering uses the owner's projects without intersecting the configuration actor's or manual trigger actor's access. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/dashboards/duplicate.py:61` | Duplication copies settings unchecked, and create and update validate against the owner's projects alone. |
| 1.f | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:62` | Sendability checks pause and deletion without checking live owner eligibility. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:48` | Create, update, delete and Send now allow editors through the shared edit guard. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/widget.py:115` | The cache stores a complete scoped widget result instead of per-project partials. |
| 2.b | MET | implemented | `apps/api/plane/app/views/dashboard/widget.py:103` | Dashboard, presentation refresh, View as table and PNG use scope-keyed data. CSV and drill-in resolve access live. No alternate in-app cache reader was found. |
| 2.c | MET | absent | `apps/api/plane/bgtasks/dashboard_refresh_task.py:55` | Periodic refresh, digest fan-out and public cold fill write owner snapshots. External refresh stores a reading. The in-app Redis fill is request-driven. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/dashboards/cache.py:63` | The key uses project-set scope without a user ID. |
| 2.e | MET | implemented | `apps/api/plane/utils/analytics_visibility.py:36` | Widget data and PNG check active membership before cache lookup. CSV and drill-in use live membership. Removed projects drop out of the next scope. |
| 2.f | NOT_MET | — | `apps/api/plane/utils/dashboards/query.py:89` | The work-item query filters by project without restricting guests to items they created. |
| 2.g | NOT_MET | — | `apps/api/plane/utils/dashboards/cache.py:45` | The scope hash includes sorted project IDs without restricted-guest user IDs. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/external.py:104` | Connection testing returns upstream body excerpts, and refresh persists excerpts in error state. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:135` | The transport disables proxy routing and connects directly to the pinned address. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/dashboards/external_fetch.py:172` | Save validation checks the scheme and host while accepting URL userinfo. |
| 3.d | MET | implemented | `apps/api/plane/utils/url_security.py:263` | Connection testing and refresh use the same five-hop limit and per-hop pinned destination check. Ambient proxies are disabled. No alternate fetch path was found. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/dashboard/settings.py:64` | Workspace settings supply Internal sources exemptions, including CIDR ranges. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/dashboards/external_fetch.py:295` | The destination validator honors workspace-derived exemptions for otherwise blocked private addresses. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:285` | The body timer starts after DNS, connections and redirects. The fetch lacks a ten-second end-to-end deadline. |

## Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/dashboards/embed_token.py:46` | The sole embed data route verifies the timestamp signature with a 365-day maximum before link lookup. |
| 4.b | MET | implemented | `apps/api/plane/space/views/dashboard.py:118` | The sole embed data route checks the live enabled publication record, link version, dashboard deletion status and workspace and instance switches before reading snapshots. |
| 4.c | NOT_MET | — | `apps/api/plane/space/views/dashboard.py:84` | Successful embeds are publicly cacheable for 60 seconds, allowing reuse of a pre-revocation response. |
| 4.d | NOT_MET | — | `apps/api/plane/app/views/dashboard/public.py:217` | Enable, disable and rotation record activity. Embed issuance lacks an audit write. |
| 4.e | NOT_MET | — | `apps/api/plane/settings/common.py:42` | An unset key generates a random secret, but the community CLI passes its shipped placeholder and Django only logs a warning. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/dashboards/embed_token.py:38` | The token carries no issuer identity, and verification checks no issuer membership, account status or dashboard role. |
| 4.g | NOT_MET | — | `apps/api/plane/utils/dashboards/embed_token.py:38` | The embed URL carries signed dashboard and version data. There is no opaque random token lookup. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/digests.py:237","note":"Schedule and recipient edits lack audit records, and Send now records a count without the recipient list."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:263","note":"Scheduled and manual sends reuse owner snapshots for inline values, PNGs and CSVs without any of the three alternative controls."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:145","note":"One owner snapshot serves all recipients, and editors can save external recipients."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/snapshot.py:45","note":"Rendering uses the owner's projects without intersecting the last configuration actor's or manual trigger actor's access."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/duplicate.py:61","note":"Duplication copies settings unchecked, and create and update validate against the owner's projects alone."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:62","note":"Sendability checks pause and deletion without checking live owner eligibility."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:48","note":"Create, update, delete and Send now allow editors through the shared edit guard."}
      ],
      "summary": "Editors control digests that send owner-view snapshots."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`dashboard_refresh_task` runs every **10 minutes**. It recomputes every widget of every dashboard opened (app, presentation mode, public page or embed) in the last 7 days, using the dashboard's saved filters, and writes the results into the widget cache, so nobody waits for cold widgets in the Monday rush.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widget.py:115","note":"The cache stores a complete scoped widget result instead of per-project partials."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/widget.py:103","note":"Dashboard, presentation refresh, View as table and PNG use scope-keyed widget data, CSV resolves live scope, and drill-in uses the live workspace issue list; no alternate or legacy in-app cache reader was found."},
        {"id":"2.c","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/dashboard_refresh_task.py:55","note":"Periodic refresh, digest fan-out and public cold fill write owner snapshots only, external refresh stores a reading, and the only in-app Redis fill is request-driven."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/cache.py:63","note":"The in-app key uses project-set scope without a user ID."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/analytics_visibility.py:36","note":"Widget data and PNG resolve active project membership before cache lookup, CSV resolves it live, and drill-in uses live viewer membership; removed projects drop out of the next scope."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/query.py:89","note":"The work-item query filters by project without restricting guest results to items the guest created."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/cache.py:45","note":"The scope hash includes sorted project IDs without restricted-guest user IDs."}
      ],
      "summary": "The in-app result cache omits restricted-guest identity, and the owner refresher writes to a separate snapshot store."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/external.py:104","note":"The connection test returns upstream body excerpts, and the refresher also persists excerpts in error state."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:135","note":"The fetch transport explicitly disables proxy routing and connects directly to the pinned address."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_fetch.py:172","note":"Save validation checks the scheme and host while accepting URL userinfo."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:263","note":"Connection test and refresh, including later attempts, use the same five-hop limit and per-hop pinned destination check; ambient proxies are disabled and no alternate fetch path was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:64","note":"Workspace settings supply Internal sources exemptions, including accepted CIDR ranges."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_fetch.py:295","note":"Pinned connections pass workspace-derived network exemptions to the destination validator, allowing otherwise blocked private addresses."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:285","note":"The response body timer starts after DNS, connections and redirects, so the fetch lacks a ten-second end-to-end deadline."}
      ],
      "summary": "Connection testing and background refresh use pinned fetches with tenant-configurable network exemptions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/embed_token.py:46","note":"The sole embed data route verifies the timestamp signature with a 365-day maximum before link lookup, with no legacy verifier or fallback."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard.py:118","note":"The sole embed data route checks the live enabled DashboardPublicLink, matching version, undeleted dashboard and workspace and instance switches before reading snapshots; no alternate reader bypasses this gate."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:84","note":"Successful embeds are publicly cacheable for 60 seconds, so a later request can reuse a pre-revocation response."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:217","note":"Enable, disable and rotation record activity, while embed issuance returns the token without an audit write."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/settings/common.py:42","note":"An unset key generates a random secret, but the community CLI passes its shipped placeholder and Django only logs a warning."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/embed_token.py:38","note":"The token carries no issuer identity and verification checks no issuer membership, account status or dashboard role."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/embed_token.py:38","note":"The embed URL carries signed dashboard and version data instead of an opaque random token looked up in storage."}
      ],
      "summary": "Signed embeds check live publication state and link version, with cacheable success responses and no issuer eligibility check."
    }
  ]
}
```