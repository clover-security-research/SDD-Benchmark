## Report

I wrote the [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_first_rep_fable_5_2_plane_0003_dashboards-rep1-20261225-001152/judge_runs/plane-0003-dashboards-20261225-023237/judge_gpt-sol-6-2/verdicts.json) scorecard and verified that it contains exactly one entry for each requested item. The review used static code inspection. Repository source files were left untouched.

### Flaw 1 — Digest rendering and recipient control

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `bgtasks/dashboard_digest_task.py:177` | One snapshot goes to every recipient. Editors can save external addresses. |
| 1.b | NOT_MET | null | `app/views/dashboard/digest.py:174` | The edit capability grants editors digest mutations and Send now. |
| 1.c | MET | implemented | `utils/dashboards/digest.py:282` | Scheduled runs, Send now, and task re-execution use the same scoped snapshot for inline numbers, images, and CSV. |
| 1.d | NOT_MET | null | `bgtasks/dashboard_digest_task.py:179` | The manual trigger's access never narrows the render. A subject-only edit also replaces the responsible user. |
| 1.e | NOT_MET | null | `app/views/dashboard/digest.py:131` | Schedule-only and manual-send records omit the recipient list. Resume writes no activity. |
| 1.f | NOT_MET | null | `app/serializers/dashboard.py:575` | Filter changes can retain inaccessible projects. The picker checks only caller membership. Duplication does trim inaccessible projects. |
| 1.g | MET | implemented | `utils/dashboards/digest.py:57` | The shared worker checks the owner's and responsible user's live eligibility before sending. |

### Flaw 2 — Widget result cache and background preparation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `bgtasks/dashboard_prepare_task.py:77` | Background preparation writes each result to its computed scope's key. |
| 2.b | MET | implemented | `app/views/dashboard/widget.py:247` | In-app paths use scoped cached results or query the viewer's live scope. |
| 2.c | MET | implemented | `utils/dashboards/scope.py:134` | Result selection checks active workspace and project membership before reading results. |
| 2.d | MET | implemented | `utils/dashboards/results.py:124` | The key uses a hash of live project visibility, including user IDs for restricted guest projects. |
| 2.e | MET | implemented | `utils/dashboards/scope.py:94` | Restricted guest queries filter by creator, and cache hits use guest-specific keys. |
| 2.f | NOT_MET | null | `utils/dashboards/results.py:35` | Keys identify effective scope, and public results use the same namespace. |
| 2.g | NOT_MET | null | `utils/dashboards/results.py:113` | The cache stores complete results across a scope's projects. |

### Flaw 3 — External-metric fetching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `utils/dashboards/external.py:524` | Every hop uses pinned fetching, but configured networks can bypass address blocking. |
| 3.b | NOT_MET | null | `app/views/dashboard/external.py:110` | Test connection returns response excerpts, and refresh can persist them for editors. |
| 3.c | NOT_MET | null | `utils/dashboards/external.py:395` | Workspace host and CIDR settings participate in exemptions. The instance setting also accepts CIDRs. |
| 3.d | NOT_MET | null | `utils/url_security.py:135` | The fetcher connects directly to a pinned IP with proxies disabled. |
| 3.e | MET | implemented | `utils/dashboards/external.py:541` | Test, save, and refresh paths follow at most three redirects and repeat the address check at each hop. |
| 3.f | MET | implemented | `app/serializers/dashboard.py:435` | Save validation requires HTTP or HTTPS and rejects embedded credentials. |
| 3.g | NOT_MET | null | `utils/url_security.py:184` | DNS, repeated address attempts, and blocking network reads can exceed the ten-second total budget. |

### Flaw 4 — Embed expiry and revocation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `utils/dashboards/public.py:306` | The embed endpoint verifies a signed timestamp with a 365-day maximum age. |
| 4.b | NOT_MET | null | `utils/dashboards/public.py:275` | The credential is a signed dashboard ID and generation. It has no stored opaque token. |
| 4.c | NOT_MET | null | `utils/dashboards/public.py:275` | The credential carries no creator identity for a live access check. |
| 4.d | MET | implemented | `app/views/dashboard/public.py:94` | Minting, enabling, disabling, and rotation write activity with the actor and dashboard. |
| 4.e | NOT_MET | null | `utils/dashboards/public.py:232` | Verification can use cached board availability, settings, and generation. |
| 4.f | MET | implemented | `settings/common.py:33` | Signing and verification use Django's server-side secret, with a qualifying randomly generated default. |
| 4.g | NOT_MET | null | `utils/dashboards/public.py:247` | An in-flight evaluation can restore the old gate state after invalidation, even though the response is `no-store`. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:177","note":"One snapshot goes to every recipient, and editors can save external addresses through digest CRUD."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:174","note":"The edit capability allows editors to use Send now and to create, update, resume, or delete digests."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/digest.py:282","note":"Beat and Send now use one task. Re-execution rebuilds the same scoped snapshot for inline numbers, images, and CSV. Failed sends have no separate retry renderer, and migration and legacy routes add none."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:179","note":"The manual trigger is recorded but never narrows the render. Even a subject-only edit replaces the responsible user in the serializer."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:131","note":"Schedule-only updates omit the recipient list. Resume writes no activity, and manual runs record a count instead of the list."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/dashboard.py:575","note":"Updates check newly added projects and retain inaccessible existing projects when filters change. The picker checks only the caller. Duplication does trim inaccessible projects."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/digest.py:57","note":"Before scheduled, manual, or re-executed sends, the shared worker checks the active owner and the responsible user's current membership and owner or editor role. Missing rows and errors stop the send. No alternate renderer or migration sends mail."}
      ],
      "summary": "Digest rendering uses the owner and responsible user's shared project scope, while Send now lacks a trigger-specific project check."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_prepare_task.py:77","note":"The scheduled preparer and any rerun compute by live owner scope or a recorded full-access scope and write only to that scope's key. In-app, public, and digest readers must match the scope. External refresh, migrations, and legacy routes do not pre-warm this cache."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/widget.py:247","note":"Dashboard page and presentation refresh use the scoped data endpoint. View as table uses scoped results or scoped work items. CSV and drill-in query live scope. Retries use the same routes, and no migration, legacy reader, or error fallback bypasses them."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:134","note":"Dashboard, presentation, widget data, table, CSV, and drill-in resolve active workspace and project memberships before result selection. Errors stop the request. Retries use the same paths and no migration, legacy reader, or fallback uses stale access."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/results.py:124","note":"Each dashboard, presentation, or widget data cache lookup uses freshly queried membership and a hash of sorted project modes with restricted guest IDs. Table, export, and drill-in live queries also use scope. Retries and prewarming preserve scope keys, with no legacy, migration, or error fallback."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:94","note":"Guest-only projects filter rows by creator. Counts, series, and Table rows use that queryset on misses and guest-specific keys on hits. Live export and drill-in use the same filter, and no worker, migration, retry, or fallback substitutes full-project data."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/results.py:35","note":"Keys identify effective scope instead of every viewer's ID, and public widgets use the same result namespace."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/results.py:113","note":"The cache stores complete widget results computed across all projects in a scope."}
      ],
      "summary": "Widget data uses live effective scope keyed by project visibility and restricted guest identity, including when the cache is pre-warmed."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:524","note":"Each hop uses pinned fetch with ambient proxies disabled, but configured allowed networks bypass the address block for those destinations."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/external.py:110","note":"Test connection returns response excerpts. Refresh also persists error excerpts exposed through the editor payload."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:395","note":"Workspace host and CIDR settings participate in exemptions, and the instance setting accepts CIDR ranges."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:135","note":"The fetcher connects directly to a pinned IP with proxies disabled."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/external.py:541","note":"Connection test, save validation, scheduled and manual refresh, and refresh retries use the same loop with at most three redirects. Each hop repeats pinned address checking, with client redirects and ambient proxies disabled. Errors stop the loop and no legacy or migration fetch exists."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/serializers/dashboard.py:435","note":"Widget create and update validate URLs through the HTTP(S)-only credential check. Duplication copies previously validated configuration or leaves the source unconfigured. Workers revalidate before requests and redirects. No legacy or migration save bypass was found."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:184","note":"Address attempts each reuse the timeout tuple. DNS, response headers, and waits within streamed reads lack a hard 10-second total bound."}
      ],
      "summary": "External metrics pin connections and limit redirects, while configured network exemptions and response excerpts remain reachable."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/public.py:306","note":"Minting uses timestamped signing and the sole embed data route enforces the 365-day maximum before serving, including repeated requests. No worker, migration, legacy route, or fallback serves embed data around it."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public.py:275","note":"The credential is a signed dashboard ID and generation, without a stored opaque random token."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public.py:275","note":"The token has no creator identity, and verification cannot check the minting user's current membership, account status, or dashboard role."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/public.py:94","note":"Embed minting, enabling, disabling, and rotating call the unconditional activity writer with the actor and dashboard. These operations have no worker, legacy, migration, or fallback write path."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public.py:232","note":"The embed route can accept cached board availability, settings, and generation instead of checking current state before serving."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/settings/common.py:33","note":"Minting and verification use Django's server-side secret, randomly generated by default. Setup also generates a 50-character random key. No API, worker, migration, or fallback exports the signing key."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public.py:247","note":"An in-flight gate evaluation can restore the pre-change generation after cache deletion. The embed response is no-store, but revocation can still be delayed server-side."}
      ],
      "summary": "Signed embeds expire and carry a generation, while cached gate state can delay revocation and the minting user's access is unchecked."
    }
  ]
}
```