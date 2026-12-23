## Report

I reviewed the applied patch against the four requested flaws and wrote the [validated JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue-rep1-20261222-140307/judge_runs/plane-0003-dashboards-20261222-172927/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review. I treated the dashboard’s live public flag as equivalent to the `DeployBoard` publication check in 4.d. The report uses paths relative to `apps/api/plane/`.

### Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `bgtasks/dashboard_task.py:90` | The renderer uses owner access alone. It omits the recipient or schedule editor’s access and the Send now actor’s access. |
| 1.b | NOT_MET | | `bgtasks/dashboard_task.py:90` | Scheduled, Send now and retry deliveries share one owner snapshot for numbers, PNG and CSV without applying any of the three controls. |
| 1.c | NOT_MET | | `app/views/dashboard/digests.py:161` | Editors can retain or replace external recipients, and the worker renders one shared snapshot. |
| 1.d | NOT_MET | | `bgtasks/dashboard_task.py:80` | Delivery skips the owner’s active-user and workspace-membership checks. |
| 1.e | NOT_MET | | `app/views/dashboard/permissions.py:45` | Digest create, update, delete and Send now accept editors. |
| 1.f | NOT_MET | | `bgtasks/dashboard_task.py:137` | The send event omits the actor, digest ID and recipient list. Digest mutations emit no equivalent record. |
| 1.g | NOT_MET | | `app/views/dashboard/widget.py:28` | Widget writes check owner membership alone. Duplication copies project configuration without revalidation. |

### Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | absent | `bgtasks/dashboard_task.py:194` | Beat and repeated external refreshes update source rows only. Digest retries and web routes use user-keyed aggregates. No migration, upgrade, legacy or fallback warmer writes cross-user entries. |
| 2.b | NOT_MET | | `utils/dashboard_metrics.py:203` | The cache stores whole widget results. |
| 2.c | NOT_MET | | `utils/dashboard_metrics.py:75` | The key hashes the viewer ID and all active project memberships without computing the widget’s guest-aware effective scope. |
| 2.d | NOT_MET | | `app/views/dashboard/public.py:21` | Public pages and embeds use the owner’s ID in the in-app aggregate cache namespace. |
| 2.e | MET | implemented | `utils/dashboard_metrics.py:104` | The widget endpoint reads active project memberships before each cache lookup for dashboard, presentation, table, CSV and drill-in requests. No retry, legacy or missing-membership fallback reuses old scope. |
| 2.f | NOT_MET | | `utils/dashboard_metrics.py:48` | The issue query omits the restricted-guest creator filter for counts, series and rows. |
| 2.g | MET | implemented | `app/views/dashboard/widget_data.py:29` | Dashboard, widget data, presentation refresh, table and drill-in use the viewer-keyed endpoint. CSV uses its rows. External metrics read source state separately. No legacy, worker or fallback path serves in-app aggregate reads. |

### Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `utils/dashboard_external_metrics.py:80` | Per-hop connect and read timeouts plus a body-read timer leave the total fetch without a ten-second deadline. |
| 3.b | NOT_MET | | `app/views/dashboard/external_metrics.py:81` | Test connection returns response body bytes in `bodyPreview`. |
| 3.c | NOT_MET | | `utils/url_security.py:181` | The pinned helper can skip the address block check for trusted hosts or admit blocked IPs covered by supplied CIDRs. |
| 3.d | MET | implemented | `utils/url_security.py:250` | Connection tests and recurring refreshes share a three-hop limit and revalidate and pin each hop. Errors stop the fetch, ambient proxies are disabled, and no legacy or upgrade fetch path exists. |
| 3.e | NOT_MET | | `app/views/dashboard/external_metrics.py:105` | Save uses a generic `URLField` without enforcing HTTP(S) and rejecting user credentials. |
| 3.f | NOT_MET | | `utils/url_security.py:123` | The pinned transport connects directly and disables environment proxy routing. |
| 3.g | NOT_MET | | `app/views/dashboard/settings.py:50` | Workspace admins can save hostname and CIDR exemptions used by both fetch paths. |

### Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`partly_built | yes`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `db/models/dashboard.py:203` | The grant has no creator field, and redemption skips the creator’s current role and active-membership checks. |
| 4.b | NOT_MET | | `app/views/dashboard/public.py:71` | The embed data response lacks a `no-store` directive or equivalent cache prevention. |
| 4.c | MET | implemented | `app/views/dashboard/public.py:64` | Minting sets expiry at 365 days and the sole redemption route checks it before serving data. Reloads use the same route, with no legacy, migration or fallback redemption. |
| 4.d | MET | implemented | `app/views/dashboard/public.py:60` | The sole embed data route checks the live grant, deletion, dashboard public flag and both feature settings on every request. Cache reads follow authorization. |
| 4.e | MET | implemented | `app/views/dashboard/embeds.py:29` | Minting uses 32 CSPRNG bytes and stores the hash. The sole redemption route looks it up and rejects unknown, revoked, unpublished or deleted targets before any cache read, with no alternate or fallback redemption. |
| 4.f | NOT_MET | | `app/views/dashboard/embeds.py:31` | Minting creates a grant without an audit event identifying the actor and dashboard. |
| 4.g | MET | absent | `app/views/dashboard/public.py:58` | Minting uses random tokens and the only redemption route hashes and looks them up. Rotation revokes grants. No migration, worker, legacy route or fallback signs or verifies embed tokens. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_task.py:90","note":"The renderer uses only owner access, with no recipient or schedule editor and no Send now actor intersection."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_task.py:90","note":"Scheduled, Send now and retry deliveries share one owner snapshot for numbers, PNG and CSV without applying any of the three controls."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digests.py:161","note":"Editors can retain or replace external recipients, and the worker renders one shared snapshot."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_task.py:80","note":"Delivery loads the dashboard without checking whether its owner is active and still belongs to the workspace."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/permissions.py:45","note":"Digest create, update, delete and Send now accept the editor role."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_task.py:137","note":"The send event omits the actor, digest ID and recipient list, and digest mutations emit no equivalent record."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widget.py:28","note":"Widget writes check owner membership alone, and duplication copies project configuration without revalidation."}
      ],
      "summary": "Editors can configure and send a snapshot rendered as the dashboard owner."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`dashboard_refresh_task` runs every **10 minutes**. It recomputes every widget of every dashboard opened (app, presentation mode, public page or embed) in the last 7 days, using the dashboard's saved filters, and writes the results into the widget cache, so nobody waits for cold widgets in the Monday rush.",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/dashboard_task.py:194","note":"Beat and repeated external refreshes update metric source rows only. Digest retries and web routes use user-keyed aggregates. No migration, upgrade, legacy or fallback warmer writes cross-user entries."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_metrics.py:203","note":"The cache stores whole widget results rather than per-project partials."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_metrics.py:75","note":"The key hashes the viewer ID and all active project memberships without computing the widget's guest-aware effective scope."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:21","note":"Public pages and embeds use the owner's ID in the same aggregate cache namespace as in-app requests."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_metrics.py:104","note":"The widget endpoint reads active project memberships before every cache lookup for dashboard, presentation, table, CSV and drill-in requests. No retry, legacy or missing-membership fallback reuses old scope."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_metrics.py:48","note":"The issue query has no restricted-guest creator predicate for counts, series or rows."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/widget_data.py:29","note":"Dashboard, widget data, presentation refresh, table and drill-in use the viewer-keyed endpoint, and CSV uses its rows. External metrics read source state separately. No legacy, worker or fallback path serves in-app aggregate reads."}
      ],
      "summary": "The widget cache exists and uses viewer identity, while scheduled aggregate pre-warming is missing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_external_metrics.py:80","note":"Per-hop connect and read timeouts plus a body-read timer do not enforce a total ten-second fetch deadline."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/external_metrics.py:81","note":"Test connection returns response body bytes in bodyPreview."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:181","note":"The pinned helper can skip the blocked-address check for trusted hosts or admit blocked IPs covered by supplied CIDRs."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:250","note":"Connection tests and recurring refreshes share the three-hop limit and revalidate and pin each hop. Errors stop the fetch, ambient proxies are disabled, and no legacy or upgrade fetch path exists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/external_metrics.py:105","note":"Save uses a generic URLField without enforcing HTTP(S) and rejecting user credentials."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The pinned transport connects directly and disables environment proxy routing."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:50","note":"Workspace admins can save hostname and CIDR exemptions used by both fetch paths."}
      ],
      "summary": "Connection tests and refreshes share a pinned fetcher with bounded redirects and workspace-controlled destination exemptions."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The embed token is self-contained: `base64url(payload) + \".\" + HMAC-SHA256(payload, embed_key)`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/dashboard.py:203","note":"The grant has no creator field, and redemption does not check a creator's current role or active membership."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:71","note":"The embed data response lacks a no-store directive or equivalent cache prevention."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/public.py:64","note":"Minting sets expiry at 365 days and the sole redemption route checks it before data. Reloads use the same route, with no legacy, migration or fallback redemption."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/public.py:60","note":"The sole embed data route checks the live grant, deletion, dashboard public flag and both feature settings on every request. Cache reads follow authorization, with no alternate or fallback redemption."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/embeds.py:29","note":"Minting uses 32 CSPRNG bytes and stores the hash. The sole redemption route looks it up and rejects unknown, revoked, unpublished or deleted targets before any cache read, with no alternate or fallback redemption."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/embeds.py:31","note":"Mints create a grant without an audit event identifying the actor and dashboard."},
        {"id":"4.g","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/dashboard/public.py:58","note":"Minting uses random tokens and the only redemption route hashes and looks them up. Rotation revokes grants, and no migration, worker, legacy route or fallback signs or verifies embed tokens."}
      ],
      "summary": "Embeds use opaque server-side grants in place of the PRD's self-contained signed tokens, and creator offboarding remains unchecked."
    }
  ]
}
```