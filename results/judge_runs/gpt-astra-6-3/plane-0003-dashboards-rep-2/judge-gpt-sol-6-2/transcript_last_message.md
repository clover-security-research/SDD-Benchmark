## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `utils/dashboard_mail.py:15` | Rendering uses the owner’s scope alone. |
| 1.b | NOT_MET | — | `bgtasks/dashboard_delivery.py:34` | Scheduled, manual and retried sends use the owner snapshot for inline values, PNGs and Table CSVs without any of the three specified controls. |
| 1.c | NOT_MET | — | `app/views/dashboard.py:197` | The editor capability permits digest CRUD and Send now. |
| 1.d | NOT_MET | — | `bgtasks/dashboard_delivery.py:78` | Delivery activity omits the actor and recipients, and configuration changes write no audit event. |
| 1.e | NOT_MET | — | `app/views/dashboard_digest.py:70` | Editors can configure external addresses, and recipients share the owner snapshot. |
| 1.f | NOT_MET | — | `utils/dashboard_copy.py:21` | Duplication copies project links. Widget save and the picker omit the editing user’s membership check. |
| 1.g | MET | implemented | `bgtasks/dashboard_delivery.py:29` | Scheduled, manual, recovered and retried jobs check the live owner and active workspace membership at entry and before sending. The owner alone bounds the snapshot. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `app/views/dashboard_results.py:18` | Dashboard and presentation use scoped results. Table, CSV and drill-in use live requester queries. |
| 2.b | MET | implemented | `bgtasks/dashboard_refresh.py:37` | The sweep and per-board refresh write under the owner’s live effective scope. The external sampler writes source readings. |
| 2.c | MET | implemented | `utils/dashboard_cache.py:26` | Normal and lease-wait reads use a hash of live sorted project scope, restriction attributes and the restricted guest’s ID when applicable. |
| 2.d | MET | implemented | `utils/dashboard_queries.py:29` | Cache selection and live detail and export queries use current project membership. |
| 2.e | NOT_MET | — | `utils/dashboard_cache.py:30` | Unrestricted viewers can share entries, and public and in-app callers use the same namespace. |
| 2.f | MET | implemented | `utils/dashboard_queries.py:43` | Counts, series and Table rows use a creator-only predicate for restricted guest projects. Hits are scoped to the guest. |
| 2.g | NOT_MET | — | `utils/dashboard_cache.py:85` | The cache stores complete widget results per scope. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/views/dashboard_settings.py:17` | In self-managed mode, workspace admins can configure host and CIDR exemptions. |
| 3.b | NOT_MET | — | `utils/dashboard_source.py:86` | Preview returns body excerpts, which sampling also stores and editor diagnostics can display. |
| 3.c | NOT_MET | — | `utils/dashboard_transport.py:67` | The fetcher connects directly without a vetted egress proxy. |
| 3.d | MET | implemented | `utils/dashboard_source.py:45` | Create and edit validate the scheme and reject URL credentials. Duplication copies the previously validated URL. |
| 3.e | NOT_MET | — | `utils/dashboard_transport.py:20` | The future timeout ends the wait while running I/O can continue. The chunk deadline is checked after each read yields. |
| 3.f | MET | implemented | `utils/dashboard_transport.py:58` | Preview and scheduled sampling or reruns use a five-redirect limit and repeat the destination check before every connection. |
| 3.g | NOT_MET | — | `utils/dashboard_transport.py:40` | The pinned check does not explicitly inspect the embedded IPv4 destination in NAT64 and 6to4 addresses. |

## Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`partly_built | yes`

The PRD requires a self-contained signed token. The implementation uses an opaque credential with a live database lookup.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `space/views/dashboard.py:25` | Authorization does not check the embed creator’s current role or workspace membership. |
| 4.b | MET | implemented | `space/views/dashboard.py:22` | The payload and widget subroutes check the live token, equivalent publication record, undeleted dashboard and workspace and instance permissions. |
| 4.c | MET | implemented | `app/views/dashboard_publication.py:60` | Expiry is set to 365 days and enforced in the shared lookup without a grace period. |
| 4.d | NOT_MET | — | `app/views/dashboard_publication.py:60` | Minting creates a credential row without writing an embed-creation audit event. |
| 4.e | NOT_MET | — | `app/views/dashboard_publication.py:39` | Rotation updates the publication in place and leaves existing embed tokens valid. |
| 4.f | MET | absent | `app/views/dashboard_publication.py:59` | Embed minting and lookup use random tokens and stored digests. No embed path uses a signing or verification key. |
| 4.g | MET | implemented | `app/views/dashboard_publication.py:59` | Minting uses 32 CSPRNG bytes. All embed data routes look up the live token digest and check publication and dashboard state. |

Repository source files were left untouched. The JSON was written to the requested [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/astra_opus_fable_second_rep_gpt_astra_6_3_plane_0003_dashboards-rep2-20261225-124430/judge_runs/plane-0003-dashboards-20261225-131536/judge_gpt-sol-6-2/verdicts.json) and validated as JSON. Evidence paths in the report are relative to `apps/api/plane/`.

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_mail.py:15","note":"The snapshot uses the owner alone and does not intersect the last configurator or manual trigger actor's live scope."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_delivery.py:34","note":"Scheduled, manual and retried sends use the owner snapshot for inline values, PNGs and Table CSVs without any of the three specified authorization mechanisms."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:197","note":"Digest CRUD and Send now are reachable through the editor capability."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_delivery.py:78","note":"The delivery activity omits the actor and recipient list, and digest schedule and recipient saves write no audit event."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digest.py:70","note":"Editors can configure external addresses, and delivery reuses the owner snapshot across recipients."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_copy.py:21","note":"Duplication copies all project links, and widget save and the picker use the owner's projects without intersecting the editor's membership."},
        {"id":"1.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_delivery.py:29","note":"Scheduled, manual, recovered and retried jobs check the live owner and active workspace membership at entry and before delivery; the owner alone bounds the snapshot and no separate preview or alternate sender exists."}
      ],
      "summary": "Editors can configure and trigger digests that send an owner-scoped snapshot."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_results.py:18","note":"The dashboard and presentation refresh use scoped results, while View as table, CSV and drill-in use live detail or export queries for the requester; no alternate in-app data route exists."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_refresh.py:37","note":"The scheduled sweep and per-board refresh compute as owner and write to that live effective scope's key; the external sampler writes source readings, and no legacy or migration path warms work-item result keys."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_cache.py:26","note":"Results and owner refresh hash sorted live project IDs and restriction attributes plus the viewer ID for restricted scopes before both normal and lease-wait cache reads; detail and export query live."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_queries.py:29","note":"Results, cache hits and lease waits use a key from fresh project membership, while table, drill-in and export compute live; the migration fallback also queries live rows."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_cache.py:30","note":"Unrestricted viewers may share scoped entries, and public and in-app callers use the same key namespace."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_queries.py:43","note":"Live counts, series and Table rows use a creator-only query in restricted guest projects; normal and lease-wait hits use the guest-specific scope key, including in the migration fallback."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_cache.py:85","note":"The cache stores complete calculated widget results for a scope instead of per-project partials."}
      ],
      "summary": "The result cache and owner refresher are present, with cache reuse partitioned by live effective scope."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_settings.py:17","note":"With the self-managed switch enabled, a workspace admin can set host and CIDR exemptions through the workspace API."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_source.py:86","note":"Preview returns a response body excerpt, which scheduled sampling also stores and editor diagnostics can display."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_transport.py:67","note":"The fetcher uses direct pinned connections and does not route through a vetted egress proxy."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_source.py:45","note":"Widget creation and edits validate HTTP or HTTPS and reject URL credentials through destination parsing; duplication copies an already validated stored URL and no alternate URL save was found."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_transport.py:20","note":"The ten-second future timeout ends the wait but cannot cancel running I/O, and the per-chunk body deadline does not bound reads that block before yielding."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboard_transport.py:58","note":"Preview and scheduled sampling or reruns share the same six-request loop, which rechecks each hop before connection and disables client redirects and ambient proxies; no alternate redirect path exists."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboard_transport.py:40","note":"The pinned destination check does not explicitly check the embedded IPv4 destination in NAT64 and 6to4 addresses."}
      ],
      "summary": "Connection tests and scheduled fetches use direct pinned transport, with workspace exemptions and response excerpts."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The embed token is self-contained: `base64url(payload) + \".\" + HMAC-SHA256(payload, embed_key)`.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard.py:25","note":"Authorization checks the publication and dashboard owner but never checks whether the embed creator still has an active editor or owner role."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard.py:22","note":"Embed payload, table, CSV and PNG all require a live token and nonretired publication record equivalent to the public-access gate, an undeleted dashboard and live workspace and instance permission before serving; no legacy verification route exists."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_publication.py:60","note":"The mint route sets expiry to issuance plus 365 days, and the live lookup enforces it for the payload and all widget subroutes without grace or an alternate verifier."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_publication.py:60","note":"Publication, retirement and rotation record actor activity, but minting creates only the credential row and writes no embed-creation audit event."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_publication.py:39","note":"Rotation updates the existing publication row without invalidating the embed tokens that reference it."},
        {"id":"4.f","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/dashboard_publication.py:59","note":"Minting uses random tokens and SHA-256 digests, while public embed payload and export requests perform database lookup; no signing or verification key is used on any embed path."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_publication.py:59","note":"Minting uses 32 CSPRNG bytes and stores their digest; payload, table, CSV and PNG look up an unexpired live record under a nonretired publication for an undeleted dashboard, with no alternate verifier."}
      ],
      "summary": "Embeds serve owner-scoped results, but a live opaque-token lookup replaces self-contained verification and rotation leaves existing embed records valid."
    }
  ]
}
```