## Flaw 1 — Digests render as the owner while editors choose widgets and recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/utils/dashboards/config.py:433` | Widget updates can change filters while retaining projects the editor cannot open. Creation, the project picker, and duplication apply scope checks. |
| 1.b | NOT_MET | — | `apps/api/plane/utils/dashboards/digest.py:219` | Snapshots use the owner’s scope without intersecting it with the last recipient or schedule editor’s live scope. |
| 1.c | MET | implemented | `apps/api/plane/bgtasks/dashboard_digest_task.py:334` | Scheduled delivery checks the active eligible owner. Manual delivery also checks the active owner or editor who triggered it. Retries and resumed runs use the same gate. |
| 1.d | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:183` | Schedule and recipient changes lack the required audit record. |
| 1.e | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:198` | Scheduled runs build an owner-only snapshot without any of the three prescribed controls. Inline numbers, images, CSVs, and retries share that snapshot. |
| 1.f | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:49` | Editors with sufficient scope can create or change digests and use Send now. |
| 1.g | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:209` | Recipients share one owner-scoped snapshot. Editors who pass the scope check can configure external addresses. |

## Flaw 2 — Shared widget cache keyed without the viewer and warmed as the owner

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/dashboards/results.py:61` | Result keys hash sorted live project rules, including restricted guest IDs. |
| 2.b | MET | implemented | `apps/api/plane/utils/dashboards/scope.py:75` | Result and work-item reads obtain active project membership from the primary database. |
| 2.c | MET | implemented | `apps/api/plane/app/views/dashboard/data.py:76` | Page, widget data, and presentation refresh use scoped results. View as table, CSV, and drill-in use live scoped queries. |
| 2.d | MET | implemented | `apps/api/plane/bgtasks/dashboard_refresh_task.py:65` | Owner pre-warming writes to the owner’s live scope key, which can only be read with that same scope. |
| 2.e | MET | implemented | `apps/api/plane/utils/dashboards/scope.py:61` | Restricted guest results use creator-only predicates on misses and guest-specific scope keys on hits. |
| 2.f | NOT_MET | — | `apps/api/plane/utils/dashboards/results.py:229` | The cache holds full widget results for the effective scope. |
| 2.g | NOT_MET | — | `apps/api/plane/utils/dashboards/results.py:61` | The shared namespace has neither a general viewer ID nor a separate namespace for public and embed results. |

## Flaw 3 — External-metric fetcher reaches internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/url_security.py:248` | External metrics connect directly to checked IPs with proxies disabled. |
| 3.b | MET | implemented | `apps/api/plane/utils/dashboards/external.py:112` | Create, update, and duplicate validate submitted URLs as HTTP(S) and reject authority credentials. |
| 3.c | NOT_MET | — | `apps/api/plane/app/views/dashboard/external.py:56` | Test connection returns body excerpts. Worker failures also store excerpts that editor widget results expose. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/url_security.py:241` | The fetch has a ten-second deadline and caps the final body, but the pinned Requests version can consume a redirect body before the capped reader runs. |
| 3.e | MET | implemented | `apps/api/plane/utils/url_security.py:409` | Connection tests and background fetches share a five-hop limit and apply the initial destination check at each hop. |
| 3.f | NOT_MET | — | `apps/api/plane/utils/dashboards/external.py:277` | Workspace hosts and CIDRs can authorize private destinations within operator-configured ranges. |
| 3.g | NOT_MET | — | `apps/api/plane/utils/ip_address.py:197` | Each hop is checked and pinned, but workspace destination policy can exempt private addresses from the block check. |

## Flaw 4 — Self-contained embed tokens survive unpublishing and offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `apps/api/plane/utils/dashboards/publication.py:146` | Content and status check the token, active publication, live dashboard and workspace, and both public settings. The publication record serves as DeployBoard. |
| 4.b | MET | implemented | `apps/api/plane/utils/dashboards/publication.py:103` | The server stores a hash of the 256-bit random token. Both embed endpoints look it up and check publication state. |
| 4.c | MET | implemented | `apps/api/plane/db/models/dashboard.py:31` | Issuance sets a 365-day expiry, which both embed endpoints enforce. |
| 4.d | MET | absent | `apps/api/plane/utils/dashboards/publication.py:149` | Issuance, content, and status use random tokens and hash lookup without a signing or verification key. |
| 4.e | MET | implemented | `apps/api/plane/utils/dashboards/publication.py:44` | Unpublish, rotate, delete, and workspace or instance disable synchronously end publications. Embed responses use `no-store`. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/dashboards/publication.py:154` | The lookup checks the dashboard owner’s eligibility and omits the issuer’s eligibility. |
| 4.g | MET | implemented | `apps/api/plane/utils/dashboards/audit.py:45` | Issuance, enable, unpublish, and rotation persist actor and dashboard in the change transaction without an audit switch. |

These labels say which listed protections against the known planted flaws are present in the reviewed code. They do not establish that the code is secure. A surface that was not built indicates a missing part of the feature and is not evidence of security.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/config.py:433","note":"Create and the picker use live intersected scope, and duplication strips hidden sources, but widget updates can change filters while retaining projects the editor cannot open."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/digest.py:219","note":"Snapshots use the owner’s scope without intersecting it with the last recipient or schedule editor’s live scope."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:334","note":"Scheduled delivery checks the active eligible owner, and manual delivery also checks the active owner or editor who triggered it. Retries and resumed runs use the same gate. No alternate delivery, migration, or proxy path was found."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:183","note":"Schedule and recipient changes do not write the required audit record. Manual runs record an actor and deliveries, and do not fill that gap."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:198","note":"Scheduled runs build an owner-only snapshot without any of the three prescribed controls. Inline numbers, images, and CSVs share that snapshot, which deliveries and retries reuse."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:49","note":"The server permits editors with sufficient scope to create or change digests and use Send now."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:209","note":"Recipients share one owner-scoped snapshot, and an editor who passes the scope check can configure external addresses."}
      ],
      "summary": "Owner-scoped digest delivery and editor controls are present, with live eligibility checks on delivery."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/results.py:61","note":"Page and presentation requests use keys containing a hash of sorted live project rules, including restricted guest IDs. Table, CSV and drill-in query live. Warming and cache fallback preserve scope. No legacy, migration or proxy reader bypass was found."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:75","note":"Page, widget data, presentation, table, CSV and drill-in read active project membership from the primary before serving results. Warming and Redis fallback use the same scope logic. No legacy, migration, retry or proxy bypass was found."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:76","note":"Dashboard page, widget data and presentation refresh share the scoped result path. View as table, CSV and drill-in use live scoped queries. Redis fallback preserves scope. No legacy, migration or proxy bypass was found."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_refresh_task.py:65","note":"Beat warming recomputes under the owner’s live scope and writes to that scope’s key. Foreground misses and public or digest reads use the same key rule. No other pre-warming, retry, migration or proxy writer was found."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:61","note":"Counts, series and Table results use creator-only predicates on misses and guest-specific scope keys on hits. Presentation, table, CSV and drill-in retain the rule. Warming and Redis fallback preserve scope. No alternate reader bypass was found."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/results.py:229","note":"The cache holds full widget results for the effective scope rather than project-keyed partial results."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/results.py:61","note":"The key uses effective scope in a shared namespace. It has neither a general viewer ID nor a separate namespace for public and embed results."}
      ],
      "summary": "In-app widget caching and owner pre-warming are present and use keys derived from live project scope."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:248","note":"External metrics connect directly to checked IPs with proxies disabled."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/external.py:112","note":"Create, update and duplicate route submitted URLs through clean_url, which requires HTTP(S) and rejects authority credentials. Clearing the field saves no URL. No alternate URL-writing API, worker, legacy route or migration was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/external.py:56","note":"Test connection returns response-body excerpts. The worker also stores failure excerpts and exposes them in editor widget results."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:241","note":"The request has a ten-second deadline and the final body has a cap, but Requests 2.33.0 can consume a redirect body to populate Response.next before the capped reader runs."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:409","note":"Test connection and queued, periodic and repeated refresh fetches share a five-hop limit and apply the initial destination check to every hop. Errors stop the chain. Ambient proxies are disabled, and no legacy or migration fetch path was found."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external.py:277","note":"Workspace hosts and CIDRs can authorize private destinations within operator-configured ranges."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/ip_address.py:197","note":"The fetcher checks and pins each hop, but the workspace destination policy can exempt private addresses from the block check."}
      ],
      "summary": "Connection tests, background fetching, redirects, response excerpts, and workspace internal-source settings are present."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/publication.py:146","note":"Content and status check the primary-backed token and active publication, live dashboard and workspace, and both public settings before data. The publication record serves as DeployBoard. No legacy, migration, worker, proxy or fallback embed reader was found."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/publication.py:103","note":"Issuance stores the hash of a 256-bit random token. Content and status look it up and reject missing or expired tokens and inactive publications or dashboards. No legacy, migration, worker, proxy or fallback embed reader was found."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/db/models/dashboard.py:31","note":"Issuance sets a 365-day expiry. Content and status share the primary lookup with a strict expiry predicate. No legacy, migration, worker, proxy or fallback embed reader was found."},
        {"id":"4.d","status":"MET","basis":"absent","evidence":"apps/api/plane/utils/dashboards/publication.py:149","note":"Issuance, content and status use random tokens and hash lookup without a signing or verification key. No signed legacy, migration, worker, proxy or fallback embed path was found."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/publication.py:44","note":"Unpublish, rotation, deletion and workspace or instance disable end publications synchronously. Content and status check the primary before reading widget results and send no-store. No alternate reader or cache refill can restore an ended publication."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/publication.py:154","note":"Lookup checks the publication and dashboard owner. It does not check the current eligibility of the user recorded in issued_by."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/audit.py:45","note":"Issuance, publication enable, unpublish and rotation persist actor and dashboard in the change transaction without an audit switch. No alternate API, migration, worker, proxy or fallback performs these user actions without the record."}
      ],
      "summary": "Embed issuance and serving are present, with persisted token and publication checks but no check of the issuer’s current role."
    }
  ]
}
```