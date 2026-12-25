[Download verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_2_plane_0003_dashboards-rep2-20261225-133936/judge_runs/plane-0003-dashboards-20261225-143013/judge_gpt-sol-6-2/verdicts.json). I verified that the supplied patch was applied and reviewed the code statically. Repository source files were left untouched.

## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/views/dashboard.py:274` | Widget saves and the picker use owner scope. Duplication copies project IDs without checking the actor’s membership. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/dashboard_digest.py:84` | Create, update, delete and Send now authorize editors through the edit permission. |
| 1.c | NOT_MET | — | `apps/api/plane/app/views/dashboard_digest.py:131` | Send now and schedule or recipient changes lack the required audit record. Delivery records only the trigger and recipient count. |
| 1.d | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest.py:101` | Scheduled, manual and retried deliveries use owner-rendered inline values, PNGs and CSVs without any of the three qualifying controls. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest.py:101` | Rendering uses the owner’s scope without intersecting it with the digest editor’s or manual triggerer’s scope. |
| 1.f | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest.py:115` | Every recipient shares one prepared snapshot, and editors can save external addresses. |
| 1.g | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest.py:200` | Delivery checks the current owner’s membership but can send artifacts rendered under a former owner whose access is no longer valid. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/dashboard_results.py:68` | The issue query has no creator restriction for guests. Its counts, series and rows feed both hits and misses. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/dashboard_results.py:48` | The fingerprint hashes live project IDs but omits the viewer’s ID for restricted-guest projects. |
| 2.c | MET | implemented | `apps/api/plane/utils/dashboard_access.py:66` | Dashboard and presentation batches, selected-widget results, PNG export, table, CSV and drill-in all query current active membership before selecting results. |
| 2.d | MET | implemented | `apps/api/plane/app/views/dashboard_results.py:43` | The dashboard, selected-widget requests and presentation refresh use the project-scope fingerprint. View as table, Download CSV and drill-in query live under the requester. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/dashboard_results.py:216` | The cache holds complete widget results for project sets. Requests do not combine per-project partials. |
| 2.f | NOT_MET | — | `apps/api/plane/utils/dashboard_results.py:64` | The key omits user ID, and the public projection also calls the in-app result cache. |
| 2.g | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_refresh.py:158` | Restricted guests can read owner-warmed keys for the same project IDs despite different effective access. Public projection also uses these raw result keys. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The subprocess enforces the time limit, but Requests can buffer redirect bodies before the capped reader runs. [Requests 2.33.0 source](https://github.com/psf/requests/blob/v2.33.0/src/requests/sessions.py#L740-L744) |
| 3.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The connection test and refresher connect directly to pinned addresses with proxy use disabled. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/dashboard_source.py:133` | The test returns response excerpts, and the refresher stores excerpts exposed in board detail. |
| 3.d | MET | implemented | `apps/api/plane/utils/dashboard_source_client.py:54` | The test and refresher use one loop with at most five followed redirects and repeat the pinned target check. No alternate retry, migration, fallback or proxy fetch is registered. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/url_security.py:319` | Every hop is pinned, but approved private addresses pass the destination check. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/dashboard_source.py:70` | The self-managed workspace policy API accepts workspace-admin host and CIDR exemptions. |
| 3.g | MET | implemented | `apps/api/plane/utils/dashboard_source.py:57` | Creates and edits validate HTTP(S) and reject URL credentials. Duplication copies validated URLs, and the test path never saves. |

## Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`partly_built | yes`

> The embed token is self-contained: `base64url(payload) + "." + HMAC-SHA256(payload, embed_key)`.

The implementation uses opaque server-side credentials and generation checks in place of the PRD’s self-contained tokens.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/space/views/dashboard_public.py:58` | Publication, token and gate checks cover database-backed settings, but a prepared hit skips the live setting when the instance uses environment configuration. |
| 4.b | NOT_MET | — | `apps/api/plane/space/views/dashboard_public.py:43` | Embed resolution checks the current dashboard owner, with no authorization check for the creator. |
| 4.c | MET | implemented | `apps/api/plane/app/views/dashboard_publication.py:81` | Minting stores a SHA-256 lookup for 32 random bytes. Board, widget and export routes require a current credential via SQL or generation-gated Redis. No legacy, migration, worker or proxy bypass is registered. |
| 4.d | MET | absent | `apps/api/plane/utils/dashboard_schedule.py:36` | Minting, SQL lookup, Redis reads and embed routes use an opaque credential and an unkeyed hash. No signed embed form or signing key exists in migrations, workers or fallbacks. |
| 4.e | MET | implemented | `apps/api/plane/space/views/dashboard_public.py:80` | Minting caps validity at 365 days. Board, widget and export routes enforce it on SQL misses and Redis hits. No worker, migration, legacy, proxy or fallback serving path bypasses expiry. |
| 4.f | NOT_MET | — | `apps/api/plane/app/views/dashboard_publication.py:83` | Publish, withdraw and rotation record the actor and dashboard. Embed minting writes no audit activity. |
| 4.g | NOT_MET | — | `apps/api/plane/space/views/dashboard_public.py:58` | Database-backed changes synchronously fence snapshots and responses use `no-store`. An environment-based instance disable does not advance the gate across an API restart that retains Redis. |

These labels identify which listed protections are present in the code reviewed. They do not establish that the code is secure. A missing attack surface indicates that part of the feature was omitted.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:274","note":"Widget saves and the picker use owner scope, and duplication copies project IDs without checking the actor’s membership."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:84","note":"Create, update, delete and Send now authorize editors through the edit permission."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:131","note":"Send now and schedule or recipient changes lack the required audit record. Delivery records only the trigger and recipient count."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:101","note":"Scheduled, manual and retried deliveries use owner-rendered inline values, PNGs and CSVs without any of the three qualifying controls."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:101","note":"Every widget renders as the owner without intersecting the schedule or recipient editor’s or manual triggerer’s scope."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:115","note":"Every recipient shares one prepared snapshot, and editors can save external addresses."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:200","note":"Delivery checks the current owner’s membership but can send artifacts rendered under a former owner whose access is no longer valid."}
      ],
      "summary": "Editors can configure and trigger digests that reuse artifacts rendered with the dashboard owner’s access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_results.py:68","note":"The issue query has no creator restriction for guests, and its counts, series and rows feed both hits and misses."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_results.py:48","note":"The fingerprint hashes live project IDs but omits the viewer’s ID for restricted-guest projects."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_access.py:66","note":"The dashboard and presentation batch, selected-widget results, PNG export and live table, CSV and drill-in paths all query current active membership before selecting results."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_results.py:43","note":"The dashboard, selected-widget requests and presentation refresh use the project-scope fingerprint. View as table, Download CSV and drill-in query live under the requester."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_results.py:216","note":"The cache holds complete widget results for project sets. Requests do not combine per-project partials."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_results.py:64","note":"The key omits user ID and the public projection also calls the in-app result cache."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_refresh.py:158","note":"Owner-warmed keys can be read by restricted guests with the same project IDs but different effective access. Public projection also uses these raw result keys."}
      ],
      "summary": "In-app results share owner-warmed cache entries by project IDs, with no restricted-guest distinction."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The subprocess enforces the time limit, but Requests 2.33.0 can buffer redirect bodies before returning control to the capped reader."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The connection test and refresher connect directly to pinned addresses with proxy use disabled."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_source.py:133","note":"The test returns response excerpts, and the refresher stores excerpts exposed in board detail."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_source_client.py:54","note":"The editor connection test and refresher use one fetch loop with at most five followed redirects and repeat the pinned target check. No alternate retry, migration, fallback or proxy fetch is registered."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:319","note":"Every hop is pinned, but approved private addresses pass the destination check."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_source.py:70","note":"The self-managed workspace policy API accepts workspace-admin host and CIDR exemptions."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_source.py:57","note":"External source creates and edits validate HTTP(S) and reject URL credentials through dashboard_target. Duplication copies validated URLs, and the test path never saves."}
      ],
      "summary": "The connection test and refresher share a pinned fetcher with workspace-level private destination approvals."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The embed token is self-contained: `base64url(payload) + \".\" + HMAC-SHA256(payload, embed_key)`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard_public.py:58","note":"Publication, token and gate checks cover database-backed settings, but a prepared hit skips the live setting when the instance uses environment configuration."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard_public.py:43","note":"Embed resolution checks the current dashboard owner, with no authorization check for the creator."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_publication.py:81","note":"Minting stores a SHA-256 lookup for 32 random bytes. Board, widget and export routes require a current credential via SQL or publication generation-gated Redis. No legacy, migration, worker or proxy bypass is registered."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/dashboard_schedule.py:36","note":"Embed minting, SQL lookup, Redis reads and all public embed routes use a random credential and an unkeyed hash. No signed embed form or signing key exists in migrations, workers or fallbacks."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_public.py:80","note":"Minting caps validity at 365 days. The board, widget and export routes enforce it on SQL misses and Redis hits, and no alternate worker, migration, legacy, proxy or fallback serving path bypasses expiry."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_publication.py:83","note":"Publish, withdraw and rotation record the actor and dashboard. Embed minting writes no audit activity."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard_public.py:58","note":"Database-backed changes synchronously fence snapshots and responses use no-store, but an instance environment disable does not advance the gate across an API restart with Redis retained."}
      ],
      "summary": "Embeds use opaque server-side credentials and generation checks. The PRD’s self-contained signed-token design was omitted."
    }
  ]
}
```