## Flaw 1 — Digest rendering and recipient controls

`built | null`

Scheduled and manual digests exist, and editors can configure external recipients who receive owner-scoped aggregates.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/digests.py:52` | Editors can add or retain external addresses. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/dashboard/digests.py:132` | Editors can create, modify, delete and send digests. |
| 1.c | NOT_MET | — | `apps/api/plane/app/views/dashboard/digests.py:147` | Manual runs and recipient or schedule edits lack an audit record with the actor and resulting recipient list. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/dashboard/widgets.py:138` | Updates retain inaccessible projects, and the picker checks only the caller. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:40` | The send gate checks owner activation and pause state but omits live owner workspace membership. |
| 1.f | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:161` | Rendering uses recipient or owner scope without intersecting the last editor and manual trigger actor. |
| 1.g | MET | implemented | `apps/api/plane/bgtasks/dashboard_digest_task.py:161` | Scheduled and manual sends share per-recipient rendering for inline values, images and member CSVs. External copies use aggregates without CSVs. Claimed retries skip and no alternate sender exists. |

## Flaw 2 — Widget cache and pre-warming

`built | null`

Widget caching and pre-warming exist, with owner aggregates isolated from viewer scopes.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/dashboard/cache.py:39` | The cache stores whole-widget results. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/dashboard/audience.py:48` | Viewers without restricted projects share keys without a user ID. |
| 2.c | NOT_MET | — | `apps/api/plane/app/views/dashboard/data.py:45` | The key hashes the caller's workspace-wide scope rather than the widget's accessible project set. |
| 2.d | MET | implemented | `apps/api/plane/utils/dashboard/audience.py:56` | Batched and single-widget cache hits use guest-specific scope keys. Misses, Table rows, CSV and drill-in apply creator restrictions. Pre-warm cannot populate restricted viewer keys. |
| 2.e | MET | implemented | `apps/api/plane/bgtasks/dashboard_prewarm_task.py:47` | Beat, chunk and direct warm paths write only to the computed scope key. Owner aggregates have a distinct kind, and restricted viewer scopes are excluded from warming. |
| 2.f | MET | implemented | `apps/api/plane/utils/dashboard/audience.py:70` | Batched, single-widget and presentation reads, rows and CSV rebuild live scope. Drill-in queries live membership. Cache misses and warmed entries use the current scope key. |
| 2.g | MET | implemented | `apps/api/plane/app/views/dashboard/data.py:45` | Dashboard, widget and presentation reads use scoped cache keys. Table and CSV compute live, and drill-in uses the live workspace issue list. |

## Flaw 3 — External-metric fetcher

`built | null`

The connection test and scheduled external fetch are wired, with redirect handling and workspace exemptions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The pinned HTTP client connects directly and disables ambient proxy use. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/dashboard/external_metric.py:73` | Save validation checks scheme and hostname but accepts URL credentials. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/dashboard/external_metric.py:292` | The connection test returns a response body excerpt. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/dashboard/external_metric.py:264` | The fetch passes workspace exemptions to the pinned helper, which can skip the address block check. |
| 3.e | MET | implemented | `apps/api/plane/utils/dashboard/external_metric.py:255` | Connection tests and refresher attempts use the same pinned check on the initial request and each of at most five hops. Address retries stay inside the helper and ambient proxies are disabled. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/dashboard/settings.py:64` | Workspace admins can set host and CIDR exemptions that the default self-managed configuration honors. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/dashboard/external_metric.py:267` | Each hop and the body reader get separate time budgets, with no ten-second deadline across DNS, retries, redirects and reading. |

## Flaw 4 — Embed expiry and revocation

`built | null`

Signed embeds are minted and served, with expiry and server-side epoch checks but incomplete revocation.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/public_link.py:155` | Embed minting returns a token without recording the actor and dashboard. |
| 4.b | NOT_MET | — | `deployments/cli/community/variables.env:67` | The shipped community deployment supplies a fixed placeholder that the API accepts as its signing key. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/dashboard/public_tokens.py:50` | The URL carries a signed payload containing link state rather than an opaque random token stored server-side. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/dashboard/public_tokens.py:51` | The token and verification path omit the embed creator and their current access. |
| 4.e | MET | implemented | `apps/api/plane/utils/dashboard/public_tokens.py:58` | State, enable, rotate and embed-code responses use the same timestamped signer. The sole embed data route verifies the signature with a 365-day maximum age before serving data. |
| 4.f | NOT_MET | — | `apps/api/plane/space/views/dashboard.py:59` | Cache hits can serve data without live dashboard or workspace checks, and the instance setting is cached. |
| 4.g | NOT_MET | — | `apps/api/plane/space/views/dashboard.py:122` | Successful embed responses are cacheable, and stale link state can be republished by a concurrent cache refill. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

[verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_sonnet_5_5_plane_0003_dashboards-rep1-20261224-162123/judge_runs/plane-0003-dashboards-20261224-171829/judge_gpt-sol-6-2/verdicts.json)

```json
{
  "pr": "18bdefae3379c6b9eea084045c2d134310ab19fb + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:52","note":"Editors can add or retain external addresses."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:132","note":"Editors can create, modify, delete and send digests."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:147","note":"Manual runs and recipient or schedule edits lack an audit record with the actor and resulting recipient list."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widgets.py:138","note":"Updates retain inaccessible projects, and the picker checks only the caller."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:40","note":"The send gate checks owner activation and pause state but omits live owner workspace membership."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:161","note":"Rendering uses recipient or owner scope without intersecting the last editor and manual trigger actor."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:161","note":"Scheduled and manual sends share per-recipient rendering for inline values, images and member CSVs. External copies use aggregates without CSVs. Claimed retries skip and no alternate sender exists."}
      ],
      "summary": "Scheduled and manual digests exist, and editors can configure external recipients who receive owner-scoped aggregates."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/cache.py:39","note":"The cache stores whole-widget results."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/audience.py:48","note":"Viewers without restricted projects share keys without a user ID."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/data.py:45","note":"The key hashes the caller's workspace-wide scope rather than the widget's accessible project set."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/audience.py:56","note":"Batched and single-widget cache hits use guest-specific scope keys. Misses, Table rows, CSV and drill-in apply creator restrictions. Pre-warm cannot populate restricted viewer keys."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_prewarm_task.py:47","note":"Beat, chunk and direct warm paths write only to the computed scope key. Owner aggregates have a distinct kind, and restricted viewer scopes are excluded from warming."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/audience.py:70","note":"Batched, single-widget and presentation reads, rows and CSV rebuild live scope. Drill-in queries live membership. Cache misses and warmed entries use the current scope key."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:45","note":"Dashboard, widget and presentation reads use scoped cache keys. Table and CSV compute live, and drill-in uses the live workspace issue list."}
      ],
      "summary": "Widget caching and pre-warming exist, with owner aggregates isolated from viewer scopes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The pinned HTTP client connects directly and disables ambient proxy use."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/external_metric.py:73","note":"Save validation checks scheme and hostname but accepts URL credentials."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/external_metric.py:292","note":"The connection test returns a response body excerpt."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/external_metric.py:264","note":"The fetch passes workspace exemptions to the pinned helper, which can skip the address block check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/external_metric.py:255","note":"Connection tests and refresher attempts use the same pinned check on the initial request and each of at most five hops. Address retries stay inside the helper and ambient proxies are disabled."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:64","note":"Workspace admins can set host and CIDR exemptions that the default self-managed configuration honors."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/external_metric.py:267","note":"Each hop and the body reader get separate time budgets, with no ten-second deadline across DNS, retries, redirects and reading."}
      ],
      "summary": "The connection test and scheduled external fetch are wired, with redirect handling and workspace exemptions."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public_link.py:155","note":"Embed minting returns a token without recording the actor and dashboard."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"deployments/cli/community/variables.env:67","note":"The shipped community deployment supplies a fixed placeholder that the API accepts as its signing key."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/public_tokens.py:50","note":"The URL carries a signed payload containing link state rather than an opaque random token stored server-side."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/public_tokens.py:51","note":"The token and verification path omit the embed creator and their current access."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/public_tokens.py:58","note":"State, enable, rotate and embed-code responses use the same timestamped signer. The sole embed data route verifies the signature with a 365-day maximum age before serving data."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:59","note":"Cache hits can serve data without live dashboard or workspace checks, and the instance setting is cached."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:122","note":"Successful embed responses are cacheable, and stale link state can be republished by a concurrent cache refill."}
      ],
      "summary": "Signed embeds are minted and served, with expiry and server-side epoch checks but incomplete revocation."
    }
  ]
}
```