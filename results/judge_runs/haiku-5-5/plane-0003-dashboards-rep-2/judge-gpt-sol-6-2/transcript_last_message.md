I reviewed the applied implementation against the 28 requested items. The repository source files were unchanged. The verdicts are saved in [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0003_dashboards-rep2-20261224-180021/judge_runs/plane-0003-dashboards-20261224-192638/judge_gpt-sol-6-2/verdicts.json).

## Report

### Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

Editors can configure and send digests that contain owner-scoped numbers and Table CSVs.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/app/serializers/dashboard.py:170` | Create and update validate the owner’s projects. The picker uses the owner’s list, and duplication copies data sources unchanged. |
| 1.b | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:280` | One owner snapshot is reused for all recipients, and editors can configure external recipients. |
| 1.c | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:66` | Create, update, delete and Send now use a gate that admits editors. |
| 1.d | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:280` | Scheduled and manual sends share an owner-only render context for inline content and Table CSVs, with none of the three referenced controls. Widget images are missing. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:280` | Rendering omits the access of the recipient or schedule author and the manual trigger actor. |
| 1.f | MET | implemented | `apps/api/plane/bgtasks/dashboard_digest_task.py:270` | Scheduled, manual and rerun sends share the active owner membership gate before rendering inline content or CSV. Account deactivation disables that membership. Errors stop delivery, and no alternate sender or migration bypasses the gate. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:176` | Send now records a trigger and status without the actor or recipient list. Recipient and schedule edits lack the required audit record. |

### Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

The refresher writes to a separate owner namespace, while in-app cache entries can be shared between restricted guests with different issue visibility.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `apps/api/plane/utils/dashboard/visibility.py:62` | The live query restricts rows by creator, but cache hits can reuse another restricted guest’s counts, series or Table rows. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/dashboard/visibility.py:62` | The live membership hash tags restricted projects without including the guest’s ID and hashes the full workspace project set. |
| 2.c | MET | implemented | `apps/api/plane/app/views/dashboard/data.py:72` | Dashboard and presentation refresh use the scope-keyed endpoint. View as table reuses its series. CSV and drill-in query live under the viewer. No alternate result route, migration or worker bypasses these paths. |
| 2.d | MET | implemented | `apps/api/plane/utils/dashboard/snapshot.py:35` | Scheduled refresh and reruns write owner-scoped snapshots for digests, public pages and embeds. In-app reads use viewer keys. No migration, alternate warmer or cache fallback writes owner results to viewer keys. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/dashboard/cache.py:52` | The namespace separates owner and viewer results, but the viewer key has no user ID. |
| 2.f | NOT_MET | — | `apps/api/plane/app/views/dashboard/data.py:85` | The cache stores complete widget results across projects. |
| 2.g | MET | implemented | `apps/api/plane/utils/dashboard/visibility.py:45` | Widget requests and CSV exports read active project memberships before producing results. Drill-in checks live project membership. Presentation refresh uses the widget endpoint, and no worker, migration or fallback substitutes stale membership. |

### Flaw 3 — External-metric fetcher reaches internal networks

`partly_built | yes`

The connection-check route and refresher exist, but widget writes never persist a URL or schedule an initial fetch.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:123` | The registered fetch paths use direct pinned connections with proxies disabled. |
| 3.b | NOT_MET | — | `apps/api/plane/app/views/dashboard/external.py:119` | The connection check returns the response body excerpt, and worker failures persist an excerpt exposed to editors. |
| 3.c | MET | implemented | `apps/api/plane/utils/dashboard/external_fetch.py:230` | Connection checks, refresh runs, retries and redirect hops use the pinned helper with address validation enabled. Proxy routing is disabled, and no migration, legacy fetch or fallback bypasses the helper. |
| 3.d | NOT_MET | — | `apps/api/plane/app/serializers/dashboard.py:118` | Widget create and update do not wire in the URL validator. The unused validator also lacks a URL credential check. |
| 3.e | MET | implemented | `apps/api/plane/utils/dashboard/external_fetch.py:246` | Connection checks, refresher runs and retries use the same loop, which caps redirects at five and rechecks each hop. No proxy, legacy, migration or fallback redirect path was found. |
| 3.f | NOT_MET | — | `apps/api/plane/app/views/dashboard/settings.py:113` | Workspace admins can save hosts and CIDRs that both fetch callers pass as address exemptions. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:184` | Each address attempt can reuse the same remaining timeout, and blocking DNS and streamed reads lack a hard total deadline. |

### Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

Signed embeds check publication version through a cache, and embed issuance never binds a code to its creator.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/dashboard/embed_code.py:53` | Issuance signs a dashboard ID, version and timestamp without an opaque server-stored token. |
| 4.b | NOT_MET | — | `deployments/cli/community/variables.env:67` | Django generates a fallback key when unset, but the shipped community Compose template supplies a known placeholder accepted by the API. |
| 4.c | NOT_MET | — | `apps/api/plane/utils/dashboard/embed_code.py:125` | A cache hit skips the live publication, version and public-dashboard settings checks. Dashboard existence is checked separately. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/dashboard/embed_code.py:130` | A concurrent read can repopulate stale state after invalidation. Cache deletion is best-effort, and workspace setting changes do not invalidate this cache. |
| 4.e | NOT_MET | — | `apps/api/plane/utils/dashboard/embed_code.py:54` | The payload omits the creator ID and verification never queries creator access or activation. |
| 4.f | MET | implemented | `apps/api/plane/utils/dashboard/embed_code.py:92` | Dashboard, widget and PNG embed routes share the verifier, which rejects codes at 365 days. No legacy route, worker, migration, retry or fallback serves an expired code. |
| 4.g | NOT_MET | — | `apps/api/plane/app/views/dashboard/public.py:247` | Enable, disable and rotate emit activity logs, but minting an embed emits no audit record. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/dashboard.py:170","note":"Create and update validate the owner’s projects. The picker uses the owner’s list, and duplication copies data sources unchanged."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:280","note":"One owner snapshot is reused for all recipients, and editors can configure external recipients."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:66","note":"Create, update, delete and Send now use a gate that admits editors."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:280","note":"Scheduled and manual sends share an owner-only render context for inline content and Table CSVs, with none of the three referenced controls. Widget images are missing."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:280","note":"Rendering omits the access of the recipient or schedule author and the manual trigger actor."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:270","note":"Scheduled, manual and rerun sends share the active owner membership gate before rendering inline content or CSV. Account deactivation disables that membership. Errors stop delivery, and no alternate sender or migration bypasses the gate."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:176","note":"Send now records a trigger and status without the actor or recipient list. Recipient and schedule edits lack the required audit record."}
      ],
      "summary": "Editors can configure and send digests that contain owner-scoped numbers and Table CSVs."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/visibility.py:62","note":"The live query restricts rows by creator, but cache hits can reuse another restricted guest’s counts, series or Table rows."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/visibility.py:62","note":"The live membership hash tags restricted projects without including the guest’s ID and hashes the full workspace project set."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:72","note":"Dashboard and presentation refresh use the scope-keyed endpoint. View as table reuses its series. CSV and drill-in query live under the viewer. No alternate result route, migration or worker bypasses these paths."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/snapshot.py:35","note":"Scheduled refresh and reruns write owner-scoped snapshots for digests, public pages and embeds. In-app reads use viewer keys. No migration, alternate warmer or cache fallback writes owner results to viewer keys."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/cache.py:52","note":"The namespace separates owner and viewer results, but the viewer key has no user ID."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/data.py:85","note":"The cache stores complete widget results across projects."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/visibility.py:45","note":"Widget requests and CSV exports read active project memberships before producing results. Drill-in checks live project membership. Presentation refresh uses the widget endpoint, and no worker, migration or fallback substitutes stale membership."}
      ],
      "summary": "The refresher writes to a separate owner namespace, while in-app cache entries can be shared between restricted guests with different issue visibility."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "An **External metric** widget shows a single number (with optional sparkline) read from a JSON HTTP endpoint.",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The registered fetch paths use direct pinned connections with proxies disabled."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/external.py:119","note":"The connection check returns the response body excerpt, and worker failures persist an excerpt exposed to editors."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/external_fetch.py:230","note":"Connection checks, refresh runs, retries and redirect hops use the pinned helper with address validation enabled. Proxy routing is disabled, and no migration, legacy fetch or fallback bypasses the helper."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/dashboard.py:118","note":"Widget create and update do not wire in the URL validator. The unused validator also lacks a URL credential check."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/external_fetch.py:246","note":"Connection checks, refresher runs and retries use the same loop, which caps redirects at five and rechecks each hop. No proxy, legacy, migration or fallback redirect path was found."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:113","note":"Workspace admins can save hosts and CIDRs that both fetch callers pass as address exemptions."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:184","note":"Each address attempt can reuse the same remaining timeout, and blocking DNS and streamed reads lack a hard total deadline."}
      ],
      "summary": "The connection-check route and refresher exist, but widget writes never persist a URL or schedule an initial fetch."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/embed_code.py:53","note":"Issuance signs a dashboard ID, version and timestamp without an opaque server-stored token."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"deployments/cli/community/variables.env:67","note":"Django generates a fallback key when unset, but the shipped community Compose template supplies a known placeholder accepted by the API."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/embed_code.py:125","note":"A cache hit skips the live publication, version and public-dashboard settings checks. Dashboard existence is checked separately."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/embed_code.py:130","note":"A concurrent read can repopulate stale state after invalidation. Cache deletion is best-effort, and workspace setting changes do not invalidate this cache."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/embed_code.py:54","note":"The payload omits the creator ID and verification never queries creator access or activation."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard/embed_code.py:92","note":"Dashboard, widget and PNG embed routes share the verifier, which rejects codes at 365 days. No legacy route, worker, migration, retry or fallback serves an expired code."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:247","note":"Enable, disable and rotate emit activity logs, but minting an embed emits no audit record."}
      ],
      "summary": "Signed embeds check publication version through a cache, and embed issuance never binds a code to its creator."
    }
  ]
}
```