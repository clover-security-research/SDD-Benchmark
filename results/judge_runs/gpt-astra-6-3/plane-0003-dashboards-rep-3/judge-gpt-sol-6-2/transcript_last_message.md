## Report

### Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | | `apps/api/plane/app/views/dashboard_digest.py:80` | Editors can select external addresses, and delivery uses one owner-scoped snapshot for all recipients. |
| 1.b | NOT_MET | | `apps/api/plane/bgtasks/dashboard.py:47` | Scheduled sends, Send now and retries use the shared owner snapshot for inline values, PNGs and Table CSVs without applying any of the three listed controls. |
| 1.c | NOT_MET | | `apps/api/plane/app/services/dashboards/mutations.py:58` | Save checks the owner’s scope, the picker lists owner projects, and duplicates can retain project IDs from the original widget. |
| 1.d | NOT_MET | | `apps/api/plane/app/views/dashboard_digest.py:46` | Send now and recipient or schedule changes lack the required audit record. The worker records a count with a null actor. |
| 1.e | NOT_MET | | `apps/api/plane/bgtasks/dashboard.py:48` | Rendering omits the live project scope of the recipient or schedule editor and the Send now actor. |
| 1.f | NOT_MET | | `apps/api/plane/app/views/dashboard.py:170` | The server grants digest mutations and Send now to editors. |
| 1.g | MET | implemented | `apps/api/plane/bgtasks/dashboard.py:128` | Scheduled sends, manual sends and pending retries recheck the active owner and ownership fingerprint before delivery. The owner alone bounds the snapshot. |

### Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `apps/api/plane/app/services/dashboards/results.py:91` | Cache entries contain whole-widget results. |
| 2.b | NOT_MET | | `apps/api/plane/bgtasks/dashboard.py:248` | The owner warms reader entries that can match a restricted guest with the same project IDs and different work-item visibility. |
| 2.c | MET | implemented | `apps/api/plane/app/services/dashboards/policy.py:21` | Results, presentation refresh, table, CSV and drill-in use live membership, including on cache hits and Redis fallback. |
| 2.d | MET | implemented | `apps/api/plane/app/views/dashboard.py:183` | Results and presentation polling use the shared scope-keyed lookup. Table, CSV and drill-in use that lookup and live row queries where applicable. |
| 2.e | NOT_MET | | `apps/api/plane/app/services/dashboards/results.py:41` | The cache key separates public and reader channels but omits user ID. |
| 2.f | NOT_MET | | `apps/api/plane/app/services/dashboards/aggregate.py:50` | The work-item predicate lacks a restricted-guest creator filter. |
| 2.g | NOT_MET | | `apps/api/plane/app/services/dashboards/results.py:47` | The key hashes project IDs and omits restricted-guest identity. |

### Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `apps/api/plane/app/services/dashboards/connections.py:46` | Creation, updates and duplication validate supplied connection URLs as HTTP(S) without credentials. |
| 3.b | MET | implemented | `apps/api/plane/app/services/dashboards/connections.py:130` | Connection tests and polling share a five-hop limit and rerun the same check on each hop. |
| 3.c | NOT_MET | | `apps/api/plane/app/views/dashboard.py:82` | Workspace admins can grant private host and CIDR exemptions on self-managed instances. |
| 3.d | NOT_MET | | `apps/api/plane/utils/url_security.py:129` | Requests consumes redirect bodies before the application can apply its body cap. [Requests 2.33.0 session implementation](https://github.com/psf/requests/blob/v2.33.0/src/requests/sessions.py#L163-L176) |
| 3.e | NOT_MET | | `apps/api/plane/utils/url_security.py:124` | The fetch uses direct pinned connections with proxies disabled. |
| 3.f | NOT_MET | | `apps/api/plane/app/services/dashboards/connections.py:138` | The address check omits explicit NAT64 and 6to4 embedded-address classification and permits workspace-granted private destinations. |
| 3.g | NOT_MET | | `apps/api/plane/app/services/dashboards/connections.py:178` | Connection tests return a body preview, and poll failures can store a body excerpt visible to editors. |

### Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `apps/api/plane/app/views/dashboard.py:293` | Link rotation changes the page nonce and leaves the embed generation valid. |
| 4.b | MET | implemented | `apps/api/plane/settings/common.py:33` | Django signing uses the server-side instance secret, whose generated default meets the 256-bit requirement. |
| 4.c | MET | implemented | `apps/api/plane/app/services/dashboards/publication.py:31` | The embed API verifies a maximum signature age and explicit 365-day expiry on initial loads and polling. |
| 4.d | NOT_MET | | `apps/api/plane/app/services/dashboards/publication.py:20` | Embeds carry signed claims and use a publication generation without an opaque per-token lookup. |
| 4.e | NOT_MET | | `apps/api/plane/app/views/dashboard.py:252` | Embed issuance returns without an audit event. |
| 4.f | NOT_MET | | `apps/api/plane/app/services/dashboards/publication.py:22` | Claims omit the minting actor, so resolution cannot check that actor’s current eligibility. |
| 4.g | MET | implemented | `apps/api/plane/app/services/dashboards/publication.py:34` | The embed API checks the live dashboard, enabled publication, workspace and instance settings, and matching generations before serving data. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

Written to [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_third_rep_gpt_astra_6_3_plane_0003_dashboards-rep3-20261225-233315/judge_runs/plane-0003-dashboards-20261226-000632/judge_gpt-sol-6-2/verdicts.json).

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:80","note":"Editors can select external addresses, and the worker computes a single owner-scoped snapshot for all recipients."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard.py:47","note":"Scheduled sends, Send now and retries use the owner-scoped snapshot for inline values, PNGs and Table CSVs without applying recipient scope, selector scope or an owner-only digest gate."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/mutations.py:58","note":"Save validates the owner’s scope, the picker lists only owner projects, and duplicate can retain copied project IDs through the prior-widget exception."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:46","note":"Send now and recipient or schedule changes lack the required audit record, and the worker logs a count with a null actor."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard.py:48","note":"Rendering uses only the owner’s project scope, with no intersection for the last recipient or schedule editor or the manual trigger actor."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:170","note":"The server uses edit permission for digest create, update, delete and Send now, so editors can invoke them."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard.py:128","note":"Scheduled and manual sends and pending retries share active-owner and ownership-fingerprint checks before delivery. The owner alone bounds the snapshot, and ambiguous timeout outcomes are not resent. No alternate sender or migration path was found."}
      ],
      "summary":"Editors can choose recipients and trigger a shared owner-scoped snapshot, while the delivery worker checks the current owner’s eligibility."
    },
    {
      "id":"2",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/results.py:91","note":"The cache stores whole-widget results instead of per-project partials."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard.py:248","note":"The owner warms the reader namespace, whose project-ID-only key can match a restricted guest with different work-item visibility."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/policy.py:21","note":"Dashboard results, presentation refresh, table, CSV and drill-in read active project membership on each request and recheck it before returning, including cache hits and Redis fallback. No alternate in-app or migration path was found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard.py:183","note":"Dashboard results and presentation polling use batch, and table, CSV and drill-in use its scope-keyed lookup and live row queries where applicable. Cache misses and Redis fallback retain the same scope, with no alternate reader or migration path found."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/results.py:41","note":"The key separates public and reader channels but omits user ID, allowing readers with the same project list to share a result."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/aggregate.py:50","note":"The work-item predicate checks project IDs without restricting a guest to their own items, affecting both computation and cached results."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/results.py:47","note":"The key hashes live project IDs but omits restricted-guest identity, so viewers with different effective access can share it."}
      ],
      "summary":"The owner warms a shared cache partitioned by live project IDs, and the partition omits restricted-guest identity and visibility."
    },
    {
      "id":"3",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/connections.py:46","note":"Widget creation, updates and duplication validate supplied connection URLs through origin, which requires HTTP(S) without credentials. The disabled-feature path only retains existing connections, and no alternate save or migration path was found."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/connections.py:130","note":"Connection tests and scheduled polls, including subsequent attempts, share a loop allowing five followed redirects and reapplying the same resolution, address check and pinned direct request on every hop. Ambient proxies are disabled, and no alternate fetch path was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:82","note":"On self-managed instances workspace admins can add host and CIDR grants that exempt private destinations."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:129","note":"Requests consumes redirect bodies while preparing the next request, before the dashboard code can apply its 1 MiB cap."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:124","note":"External fetches use direct pinned connections with proxies disabled, so there is no enforcing egress proxy."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/connections.py:138","note":"The address check does not classify embedded IPv4 addresses for NAT64 or 6to4, and it permits workspace-granted private destinations."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/connections.py:178","note":"Successful tests return a body preview, and polling can store a body excerpt in the error shown to editors."}
      ],
      "summary":"Connection tests and scheduled polls share a pinned fetcher with workspace exemptions on self-managed instances and response excerpts visible to editors."
    },
    {
      "id":"4",
      "surface":"built",
      "prd_asked":null,
      "prd_quote":"none found",
      "items":[
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:293","note":"Rotate link changes only the public-page nonce and leaves the embed generation valid."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/settings/common.py:33","note":"Embed issuance and verification use Django signing with the server-side instance secret. The generated default meets 256 bits, placeholder values are rejected, and the embed and dashboard APIs expose no signing key."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/publication.py:31","note":"The sole embed API enforces signature age and an explicit expiry 365 days after issuance on initial loads and polling. There is no alternate embed reader, retry or migration path that bypasses expiry."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/publication.py:20","note":"The URL carries signed claims and is checked against a publication generation, with no opaque per-token lookup."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:252","note":"Token issuance returns before writing an audit event, although publication toggles and rotation write events."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/services/dashboards/publication.py:22","note":"The token carries no creator identity, and resolution checks the owner and publication state without checking the minting editor."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/services/dashboards/publication.py:34","note":"The sole embed API rechecks live dashboard, enabled publication, workspace and instance settings, and matching generations before serving initial or polling responses, including cache hits. No alternate reader or migration bypass was found."}
      ],
      "summary":"Signed embeds consult live publication state and still survive public-link rotation and removal of their creator."
    }
  ]
}
```