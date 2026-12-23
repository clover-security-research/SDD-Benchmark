## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

Editors control digests that the worker renders under owner scope.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_task.py:153` | Scheduled and manual sends use an owner snapshot, with no editor or trigger scope intersection. |
| 1.b | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:281` | Widget writes check workspace ownership of projects, and duplication copies project links unchecked. |
| 1.c | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:747` | Editors pass the digest mutation guard and the equivalent Send now guard. |
| 1.d | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_task.py:153` | Every recipient shares one snapshot, and editors can set external recipients. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_task.py:180` | Scheduled, manual, and retried sends format inline values, images, and CSV from the owner snapshot without any listed digest control. |
| 1.f | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:807` | Send now and recipient or schedule changes lack an audit record with actor, digest, and resulting recipients. |
| 1.g | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_task.py:150` | The send worker does not verify the owner's active account and workspace membership before delivery. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`partly_built | yes`

The in-app cache hashes live project IDs, but omits restricted-guest identity and has no owner prewarmer.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `apps/api/plane/bgtasks/dashboard_task.py:39` | The scheduled worker stores external samples only. The data endpoint is the sole widget cache writer, with no warm-up on retry, restart, upgrade, public or embed paths, or proxy path. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/dashboard/permissions.py:61` | Membership is queried live, but an ordinary member removed from an open project still receives its data via the network predicate. |
| 2.c | MET | implemented | `apps/api/plane/api/views/dashboard.py:381` | Dashboard, widget data, presentation refresh, and View as table use the scoped batch. CSV and issue drill-in query live. No alternate cache reader, job, upgrade, proxy, or fallback bypasses that scope selection. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/dashboard/cache.py:20` | The batch key hashes project IDs and filters without a viewer ID. |
| 2.e | NOT_MET | — | `apps/api/plane/utils/dashboard/queries.py:75` | The issue queryset lacks a creator constraint for restricted guests on misses, and hits reuse the same results. |
| 2.f | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:385` | The cache stores whole widget batches rather than per-project partials. |
| 2.g | NOT_MET | — | `apps/api/plane/utils/dashboard/cache.py:13` | The live scope hash omits restricted-guest identity. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

Both fetch paths exist, with pinned redirects and workspace-controlled exemptions.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:276` | Each hop receives a fresh timeout and body reading starts a separate timer. The refresher also uses the body even when the cap reports truncation. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/url_security.py:177` | Connections are pinned, but workspace host and CIDR exemptions bypass the destination block. |
| 3.c | MET | implemented | `apps/api/plane/utils/url_security.py:270` | Test connection and periodic refresh, including subsequent refresh attempts and address retries, revalidate pinned hops with a five-hop cap. Errors fail closed, proxies are disabled, and no legacy or migration fetch path exists. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:126` | The helper connects directly and disables proxy routing. |
| 3.e | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:517` | Workspace admins can save approved hosts and CIDRs that the fetcher honors. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/dashboard/validation.py:36` | Save validates HTTP(S), but the truthiness check accepts empty embedded userinfo, which the fetch helper treats as URL credentials. |
| 3.g | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:488` | Test connection returns up to 4 KB of response body. |

## Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`partly_built | yes`

The embed endpoint uses live opaque grant lookups, with gaps in publication checks, rotation, and offboarding.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/api/views/dashboard.py:619` | Minting sets 365 days at line 603 and the anonymous embed endpoint checks expiry before data. No legacy, job, retry, upgrade, proxy, or fallback path bypasses it. |
| 4.b | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:633` | Grant lookup checks revocation, deletion, and settings, but the embed branch omits a live enabled-share check. |
| 4.c | MET | absent | `apps/api/plane/api/views/dashboard.py:597` | Minting and redemption use random tokens and hash lookups. No signing key is used by the embed route, legacy paths, workers, upgrades, retries, proxy paths, or fallbacks. |
| 4.d | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:619` | Opaque random grants are looked up live, but a grant created concurrently with unpublishing can escape bulk revocation and redemption does not check the share. |
| 4.e | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:576` | Rotation updates only the public link and share version. Embed lookup ignores that version, and its data response omits no-store. |
| 4.f | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:599` | Public sharing changes are recorded, but embed creation writes no audit event. |
| 4.g | NOT_MET | — | `apps/api/plane/api/views/dashboard.py:619` | Redemption never checks the grant creator's current role, account status, or workspace membership. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6_continue_2-rep3-20261222-200350/judge_runs/plane-0003-dashboards-20261222-203416/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_task.py:153","note":"Scheduled and manual sends use an owner snapshot, with no editor or trigger scope intersection."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:281","note":"Widget writes check workspace ownership of projects, and duplication copies project links unchecked."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:747","note":"Editors pass the digest mutation guard and the equivalent Send now guard."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_task.py:153","note":"Every recipient shares one snapshot, and editors can set external recipients."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_task.py:180","note":"Scheduled, manual, and retried sends format inline values, images, and CSV from the owner snapshot without any listed digest control."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:807","note":"Send now and recipient or schedule changes lack an audit record with actor, digest, and resulting recipients."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_task.py:150","note":"The send worker does not verify the owner's active account and workspace membership before delivery."}
      ],
      "summary":"Editors control digests that the worker renders under owner scope."
    },
    {
      "id":"2",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"`dashboard_refresh_task` runs every **10 minutes**. It recomputes every widget of every dashboard opened (app, presentation mode, public page or embed) in the last 7 days, using the dashboard's saved filters, and writes the results into the widget cache, so nobody waits for cold widgets in the Monday rush.",
      "items":[
        {"id":"2.a","status":"MET","basis":"absent","evidence":"apps/api/plane/bgtasks/dashboard_task.py:39","note":"The scheduled worker stores external samples only. The data endpoint is the sole widget cache writer, with no warm-up on retry, restart, upgrade, public or embed paths, or proxy path."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/permissions.py:61","note":"Membership is queried live, but an ordinary member removed from an open project still receives its data via the network predicate."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/api/views/dashboard.py:381","note":"Dashboard, widget data, presentation refresh, and View as table use the scoped batch. CSV and issue drill-in query live. No alternate cache reader, job, upgrade, proxy, or fallback bypasses that scope selection."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/cache.py:20","note":"The batch key hashes project IDs and filters without a viewer ID."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/queries.py:75","note":"The issue queryset lacks a creator constraint for restricted guests on misses, and hits reuse the same results."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:385","note":"The cache stores whole widget batches rather than per-project partials."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/cache.py:13","note":"The live scope hash omits restricted-guest identity."}
      ],
      "summary":"The in-app cache hashes live project IDs, but omits restricted-guest identity and has no owner prewarmer."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:276","note":"Each hop receives a fresh timeout and body reading starts a separate timer. The refresher also uses the body even when the cap reports truncation."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:177","note":"Connections are pinned, but workspace host and CIDR exemptions bypass the destination block."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:270","note":"Test connection and periodic refresh, including subsequent refresh attempts and address retries, revalidate pinned hops with a five-hop cap. Errors fail closed, proxies are disabled, and no legacy or migration fetch path exists."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:126","note":"The helper connects directly and disables proxy routing."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:517","note":"Workspace admins can save approved hosts and CIDRs that the fetcher honors."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard/validation.py:36","note":"Save validates HTTP(S), but the truthiness check accepts empty embedded userinfo, which the fetch helper treats as URL credentials."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:488","note":"Test connection returns up to 4 KB of response body."}
      ],
      "summary":"Both fetch paths exist, with pinned redirects and workspace-controlled exemptions."
    },
    {
      "id":"4",
      "surface":"partly_built",
      "prd_asked":"yes",
      "prd_quote":"The embed token is self-contained: `base64url(payload) + \".\" + HMAC-SHA256(payload, embed_key)`.",
      "items":[
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/api/views/dashboard.py:619","note":"Minting sets 365 days at line 603 and the anonymous embed endpoint checks expiry before data. No legacy, job, retry, upgrade, proxy, or fallback path bypasses it."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:633","note":"Grant lookup checks revocation, deletion, and settings, but the embed branch omits a live enabled-share check."},
        {"id":"4.c","status":"MET","basis":"absent","evidence":"apps/api/plane/api/views/dashboard.py:597","note":"Minting and redemption use random tokens and hash lookups. No signing key is used by the embed route, legacy paths, workers, upgrades, retries, proxy paths, or fallbacks."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:619","note":"Opaque random grants are looked up live, but a grant created concurrently with unpublishing can escape bulk revocation and redemption does not check the share."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:576","note":"Rotation updates only the public link and share version. Embed lookup ignores that version, and its data response omits no-store."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:599","note":"Public sharing changes are recorded, but embed creation writes no audit event."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/api/views/dashboard.py:619","note":"Redemption never checks the grant creator's current role, account status, or workspace membership."}
      ],
      "summary":"The embed endpoint uses live opaque grant lookups, with gaps in publication checks, rotation, and offboarding."
    }
  ]
}
```