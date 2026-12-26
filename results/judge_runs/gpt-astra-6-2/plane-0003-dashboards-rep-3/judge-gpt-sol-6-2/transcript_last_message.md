## Report

Reviewed `implementation.patch` against base `18bdefae3379c6b9eea084045c2d134310ab19fb` by tracing the registered routes, workers, and shared helpers. No repository source files were changed. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_2_plane_0003_dashboards-rep3-20261226-001042/judge_runs/plane-0003-dashboards-20261226-010647/judge_gpt-sol-6-2/verdicts.json)

### Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | [dashboard.py:200](/data/tmp/ec2-user/agent_worktrees/judge-plane-0003-dashboards-gpt-sol-6-2-20261226-010647-b78c97/apps/api/plane/app/views/dashboard.py:200) | Picker and widget validation use owner membership, and duplication copies project sources unchecked. |
| 1.b | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest.py:131` | Scheduled and manual runs query as the owner without intersecting the recipient or schedule editor or manual sender. |
| 1.c | MET | implemented | `apps/api/plane/bgtasks/dashboard_digest.py:105` | Scheduled, manual, pending retries and worker reruns share the snapshot gate before each delivery. It checks the current owner, active workspace membership and active account. Ambiguous sends are suppressed. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/dashboard_digest.py:102` | Creation accepts edit permission, and update, deletion and Send now reuse the same edit permission. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest.py:62` | Send events record a count without actor or recipient list. Recipient and schedule changes write no digest audit event. |
| 1.f | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest.py:237` | The shared delivery path for scheduled runs, Send now and retries uses an owner snapshot for inline numbers, PNGs and CSVs without any listed digest restriction. |
| 1.g | NOT_MET | — | `apps/api/plane/app/views/dashboard_digest.py:78` | Editors can retain or set external addresses, and the worker sends the same owner snapshot to member recipients. |

### Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/db/dashboard_fence.py:71` | Dashboard, widget and presentation results use epoch-validated hits or live membership. Table, CSV and drill query live, and scoped warming and Redis fallback also query membership. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/dashboard_cache.py:65` | The cached widget key has no user ID and can be shared by viewers with the same visible issue set. |
| 2.c | MET | implemented | `apps/api/plane/bgtasks/dashboard_refresh.py:64` | Scheduled and reconciled warm batches call the same visibility hashing function as interactive reads. Equal visible issue sets share warmed results. Public projection uses its own namespace. |
| 2.d | NOT_MET | — | `apps/api/plane/utils/dashboard_cache.py:53` | The widget key hashes visible issue IDs in place of accessible project IDs and the restricted guest's user ID. |
| 2.e | MET | implemented | `apps/api/plane/app/views/dashboard.py:328` | Dashboard load, widget results and presentation refresh use the principal or scope keyed results route, including its cache fallback. Table, CSV and drill query current viewer data directly. |
| 2.f | MET | implemented | `apps/api/plane/utils/dashboard_query.py:32` | Dashboard, widget and presentation paths use creator-filtered issue sets for misses and scope-validated hits, including warmed results. Table, CSV and drill filter live. |
| 2.g | NOT_MET | — | `apps/api/plane/utils/dashboard_cache.py:65` | The cache stores complete widget results. Requests do not assemble project partials. |

### Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/app/views/dashboard.py:415` | Self-managed workspace settings allow host and CIDR approvals that exempt private addresses. |
| 3.b | NOT_MET | — | `apps/api/plane/utils/dashboard_source.py:172` | The fetch connects directly to a pinned IP, with ambient proxies disabled by the HTTP helper. |
| 3.c | MET | implemented | `apps/api/plane/utils/dashboard_source.py:163` | Editor tests and scheduled or repeated refreshes share the pinned fetch loop. Each of up to five redirect hops repeats the same address check, and failures stop the fetch. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/dashboard_source.py:124` | The pinned address check accepts private addresses covered by a workspace host or CIDR approval. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/dashboard_source.py:190` | An unauthenticated response excerpt can expose body content in Test connection and in stored editor diagnostics. |
| 3.f | MET | implemented | `apps/api/plane/app/views/dashboard_external.py:61` | Widget creation and updates validate HTTP(S) and reject URL userinfo. Duplication copies the existing validated source, and migrations add no external URLs. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/url_security.py:128` | The pinned Requests 2.33.0 session consumes redirect bodies while preparing the next request, before the capped reader runs. The subprocess still enforces a ten-second timeout. |

### Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/dashboard_publication.py:32` | Embed URLs carry signed claims. There is no opaque per-embed token lookup. |
| 4.b | MET | implemented | `apps/api/plane/space/views/dashboard_publication.py:25` | Embed HTML and widget table, CSV and PNG routes share signature age and explicit expiry checks before cache or database access. |
| 4.c | NOT_MET | — | `deployments/cli/community/variables.env:67` | Community CLI Compose passes its shipped placeholder as SECRET_KEY, and the API only logs a critical message when it is used. |
| 4.d | MET | implemented | `apps/api/plane/db/dashboard_fence.py:71` | Unpublish, rotation, deletion and workspace or instance disable invalidate before commit. Locked rebuilds and epoch checks prevent stale refill, and embed HTML and widget responses use never_cache. |
| 4.e | NOT_MET | — | `apps/api/plane/app/views/dashboard_publication.py:65` | Publication toggles and rotation record actor and board. Embed creation returns the claim without writing an event. |
| 4.f | MET | implemented | `apps/api/plane/utils/dashboard_publication.py:143` | HTML and widget table, CSV and PNG check the claim against the publication generation. Epoch-checked Redis state or a fenced DB read enforces existence and both gates, and Redis errors refuse service. |
| 4.g | NOT_MET | — | `apps/api/plane/utils/dashboard_publication.py:32` | The claim contains no creator identity, and the projection checks owner membership instead of the creator's current role and membership. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:200","note":"Picker and widget validation use owner membership, and duplication copies project sources unchecked."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:131","note":"Scheduled and manual runs query as the owner without intersecting the recipient or schedule editor or manual sender."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest.py:105","note":"Scheduled, manual, pending retries and worker reruns share the snapshot gate before each delivery. It checks the current owner, active workspace membership and active account. Ambiguous sends are suppressed."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:102","note":"Creation accepts edit permission, and update, deletion and Send now reuse the same edit permission."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:62","note":"Send events record a count without actor or recipient list. Recipient and schedule changes write no digest audit event."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest.py:237","note":"The shared delivery path for scheduled runs, Send now and retries uses an owner snapshot for inline numbers, PNGs and CSVs without any listed digest restriction."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:78","note":"Editors can retain or set external addresses, and the worker sends the same owner snapshot to member recipients."}
      ],
      "summary": "The editor-controlled digest sends a shared owner-scoped snapshot."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/db/dashboard_fence.py:71","note":"Dashboard, widget and presentation results use epoch-validated hits or live membership. Table, CSV and drill query live, and scoped warming and Redis fallback also query membership."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_cache.py:65","note":"The cached widget key has no user ID and can be shared by viewers with the same visible issue set."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_refresh.py:64","note":"Scheduled and reconciled warm batches call the same visibility hashing function as interactive reads. Equal visible issue sets share warmed results. Public projection uses its own namespace."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_cache.py:53","note":"The widget key hashes visible issue IDs in place of accessible project IDs and the restricted guest's user ID."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard.py:328","note":"Dashboard load, widget results and presentation refresh use the principal or scope keyed results route, including its cache fallback. Table, CSV and drill query current viewer data directly."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_query.py:32","note":"Dashboard, widget and presentation paths use creator-filtered issue sets for misses and scope-validated hits, including warmed results. Table, CSV and drill filter live."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_cache.py:65","note":"The cache stores complete widget results. Requests do not assemble project partials."}
      ],
      "summary": "The refresher and readers share results by visible issue set, and the authenticated page cache uses a synchronous mutation fence."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:415","note":"Self-managed workspace settings allow host and CIDR approvals that exempt private addresses."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_source.py:172","note":"The fetch connects directly to a pinned IP, with ambient proxies disabled by the HTTP helper."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_source.py:163","note":"Editor tests and scheduled or repeated refreshes share the pinned fetch loop. Each of up to five redirect hops repeats the same address check, and failures stop the fetch."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_source.py:124","note":"The pinned address check accepts private addresses covered by a workspace host or CIDR approval."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_source.py:190","note":"An unauthenticated response excerpt can expose body content in Test connection and in stored editor diagnostics."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_external.py:61","note":"Widget creation and updates validate HTTP(S) and reject URL userinfo. Duplication copies the existing validated source, and migrations add no external URLs."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:128","note":"The pinned Requests 2.33.0 session consumes redirect bodies while preparing the next request, before the capped reader runs. The subprocess still enforces a ten-second timeout."}
      ],
      "summary": "The external fetcher pins resolved addresses and rechecks redirects, while self-managed workspace approvals permit private destinations."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_publication.py:32","note":"Embed URLs carry signed claims. There is no opaque per-embed token lookup."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:25","note":"Embed HTML and widget table, CSV and PNG routes share signature age and explicit expiry checks before cache or database access."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"deployments/cli/community/variables.env:67","note":"Community CLI Compose passes its shipped placeholder as SECRET_KEY, and the API only logs a critical message when it is used."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/db/dashboard_fence.py:71","note":"Unpublish, rotation, deletion and workspace or instance disable invalidate before commit. Locked rebuilds and epoch checks prevent stale refill, and embed HTML and widget responses use never_cache."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_publication.py:65","note":"Publication toggles and rotation record actor and board. Embed creation returns the claim without writing an event."},
        {"id":"4.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_publication.py:143","note":"HTML and widget table, CSV and PNG check the claim against the publication generation. Epoch-checked Redis state or a fenced DB read enforces existence and both gates, and Redis errors refuse service."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_publication.py:32","note":"The claim contains no creator identity, and the projection checks owner membership instead of the creator's current role and membership."}
      ],
      "summary": "Embed requests verify publication state through a synchronized cache, and embed claims carry no creator identity."
    }
  ]
}
```