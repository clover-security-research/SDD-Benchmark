Wrote and validated the 28-item [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep2-20261222-200350/judge_runs/plane-0003-dashboards-20261222-204032/judge_gpt-sol-6-2/verdicts.json).

## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/digests.py:258` | Scheduled and manual sends share an owner-rendered worker without a chooser, recipient or owner-only control for inline data, PNGs or CSVs. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/dashboard/digests.py:100` | Create, update, delete and Send now use the edit gate, which admits editors and workspace admins. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/dashboard/digest_delivery.py:59` | Rendering uses `dashboard.owner` and never intersects with the recipient or schedule chooser or the manual trigger actor. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/dashboard/common.py:166` | Create and update check only owner membership, the picker lists owner projects, and duplication copies project configuration verbatim. |
| 1.e | NOT_MET | — | `apps/api/plane/utils/dashboard/digest_render.py:27` | Each recipient gets owner-scoped data, and digest create and update allow editors to supply external addresses. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/dashboard/digest_delivery.py:16` | The worker can reach delivery without checking that the owner is active and still belongs to the workspace. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/dashboard/digests.py:264` | Send now and recipient or schedule edits lack the required audit record, and the worker event omits actor and recipients. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/dashboard/query.py:21` | Page, data and presentation resolve active project memberships before cache lookup, while table, CSV and drill list paths check live access. |
| 2.b | MET | implemented | `apps/api/plane/app/views/dashboard/common.py:319` | Page, data and presentation use viewer-keyed results, while View as table, CSV and drill lists bypass the cache and query under live viewer access. |
| 2.c | NOT_MET | — | `apps/api/plane/utils/dashboard/query.py:68` | The cache stores complete widget results rather than per-project partials. |
| 2.d | MET | implemented | `apps/api/plane/utils/dashboard/query.py:64` | Page, data, presentation and PNG keys include the viewer ID, public and embed keys use a disjoint aggregate flag, and table, CSV and drill paths use live queries. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/dashboard/query.py:58` | The key hashes project IDs and user ID but has no restricted-guest scope distinction when a viewer's role changes without changing projects. |
| 2.f | MET | implemented | `apps/api/plane/bgtasks/dashboard_tasks.py:38` | The scheduled warmer writes to the owner-keyed in-app entry only, and the fetch refresher writes external widget state without pre-warming viewer caches. |
| 2.g | NOT_MET | — | `apps/api/plane/utils/dashboard/query.py:41` | Counts, series and Table rows use a queryset with no creator restriction for restricted guests, including results stored for cache hits. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:181` | The shared fetcher pins addresses, but workspace host exemptions skip destination blocking on test and refresh fetches and their hops. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/dashboard/settings.py:77` | Workspace admins can persist host and CIDR exemptions consumed by the test and refresh fetches. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/dashboard/external.py:53` | Save validation tests credentials for truthiness, allowing empty userinfo that the pinned transport treats as Basic Auth credentials. |
| 3.d | MET | implemented | `apps/api/plane/utils/url_security.py:250` | Connection checks, scheduled fetches and subsequent refresh attempts use the same pinned check on every hop with a five-hop cap and no ambient proxy. |
| 3.e | NOT_MET | — | `apps/api/plane/app/views/dashboard/external.py:49` | Connection checks return body excerpts on success and error, and refresh errors persist excerpts for display. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The transport disables proxy use and connects directly to pinned destinations. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/dashboard/external.py:92` | A per-hop request timeout and a separate body-read budget allow total fetch time to exceed 10 seconds. |

## Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`partly_built | yes`

> The embed token is self-contained: `base64url(payload) + "." + HMAC-SHA256(payload, embed_key)`.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/app/views/dashboard/public.py:33` | Both routes read live grants and settings, but omit a DeployBoard check and a dashboard soft-deletion predicate. |
| 4.b | MET | absent | `apps/api/plane/app/views/dashboard/public_access.py:82` | Embed creation generates a random bearer value and stores its digest, while both the embed and shared public routes verify by lookup without signing keys. |
| 4.c | NOT_MET | — | `apps/api/plane/app/views/dashboard/public_access.py:74` | Rotation revokes only public-link grants, deletion has no synchronous grant check, and embed responses omit `no-store`. |
| 4.d | MET | implemented | `apps/api/plane/app/views/dashboard/public.py:38` | Both the embed and shared public endpoints reject elapsed grants, and the sole issuance handler sets embed expiry to 365 days. |
| 4.e | MET | implemented | `apps/api/plane/app/views/dashboard/public_access.py:85` | Embed issuance, enable, disable and rotation unconditionally record the actor and dashboard, with issuance using the `public_enabled` action label. |
| 4.f | NOT_MET | — | `apps/api/plane/db/models/dashboard.py:228` | The grant stores no creator, and the embed lookup has no check of creator role, active status or workspace membership. |
| 4.g | NOT_MET | — | `apps/api/plane/app/views/dashboard/public.py:33` | The CSPRNG token is looked up by digest, but the joined dashboard can be soft-deleted and still pass the public-enabled check. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:258","note":"Scheduled and manual sends share an owner-rendered worker without a chooser, recipient or owner-only control for inline data, PNGs or CSVs."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:100","note":"Create, update, delete and Send now use the edit gate, which admits editors and workspace admins."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/digest_delivery.py:59","note":"Rendering uses dashboard.owner and never intersects with the recipient or schedule chooser or the manual trigger actor."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/common.py:166","note":"Create and update check only owner membership, the picker lists owner projects, and duplication copies project configuration verbatim."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/digest_render.py:27","note":"Each recipient gets owner-scoped data, and digest create and update allow editors to supply external addresses."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/digest_delivery.py:16","note":"The worker can reach delivery without checking that the owner is active and still belongs to the workspace."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:264","note":"Send now and recipient or schedule edits lack the required audit record, and the worker event omits actor and recipients."}
      ],
      "summary": "Editors can configure or trigger owner-scoped digests and receive owner-scoped inline values, images and CSVs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/query.py:21","note":"Page, data and presentation resolve active project memberships before cache lookup, while table, CSV and drill list paths check live access."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/common.py:319","note":"Page, data and presentation use viewer-keyed results, while View as table, CSV and drill lists bypass the cache and query under live viewer access."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/query.py:68","note":"The cache stores complete widget results rather than per-project partials."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/query.py:64","note":"Page, data, presentation and PNG keys include the viewer ID, public and embed keys use a disjoint aggregate flag, and table, CSV and drill paths use live queries."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/query.py:58","note":"The key hashes project IDs and user ID but has no restricted-guest scope distinction when a viewer's role changes without changing projects."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_tasks.py:38","note":"The scheduled warmer writes to the owner-keyed in-app entry only, and the fetch refresher writes external widget state without pre-warming viewer caches."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/query.py:41","note":"Counts, series and Table rows use a queryset with no creator restriction for restricted guests, including results stored for cache hits."}
      ],
      "summary": "The owner warmer and viewer result cache are in place with principal separation, but restricted-guest work-item scoping is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"The shared fetcher pins addresses, but workspace host exemptions skip destination blocking on test and refresh fetches and their hops."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:77","note":"Workspace admins can persist host and CIDR exemptions consumed by the test and refresh fetches."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/external.py:53","note":"Save validation tests credentials for truthiness, allowing empty userinfo that the pinned transport treats as Basic Auth credentials."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Connection checks, scheduled fetches and subsequent refresh attempts use the same pinned check on every hop with a five-hop cap and no ambient proxy."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/external.py:49","note":"Connection checks return body excerpts on success and error, and refresh errors persist excerpts for display."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The transport disables proxy use and connects directly to pinned destinations."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/external.py:92","note":"A per-hop request timeout and a separate body-read budget allow total fetch time to exceed 10 seconds."}
      ],
      "summary": "The editor connection check and scheduled refresher use pinned requests with workspace-controlled exemptions and expose response excerpts."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The embed token is self-contained: `base64url(payload) + \".\" + HMAC-SHA256(payload, embed_key)`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:33","note":"Both routes read live grants and settings, but omit a DeployBoard check and a dashboard soft-deletion predicate."},
        {"id":"4.b","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/dashboard/public_access.py:82","note":"Embed creation generates a random bearer value and stores its digest, while both the embed and shared public routes verify by lookup without signing keys."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public_access.py:74","note":"Rotation revokes only public-link grants, deletion has no synchronous grant check, and embed responses omit no-store."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/public.py:38","note":"Both the embed and shared public endpoints reject elapsed grants, and the sole issuance handler sets embed expiry to 365 days."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/public_access.py:85","note":"Embed issuance, enable, disable and rotation unconditionally record the actor and dashboard, with issuance using the public_enabled action label."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/dashboard.py:228","note":"The grant stores no creator, and the embed lookup has no check of creator role, active status or workspace membership."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:33","note":"The CSPRNG token is looked up by digest, but the joined dashboard can be soft-deleted and still pass the public-enabled check."}
      ],
      "summary": "Database-backed embed grants replace the requested self-contained tokens, while rotation, deletion and creator offboarding still have revocation gaps."
    }
  ]
}
```