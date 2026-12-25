## Flaw 1 — Digest rendering and editor controls

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `bgtasks/dashboard_digest_task.py:453` | The worker checks workspace membership before rendering. It does not check the owner’s account status or recheck ownership and membership at delivery. |
| 1.b | NOT_MET | — | `app/views/dashboard/digest.py:243` | Recipient and schedule edits do not write audit events. Send now queues the digest and returns only a count. |
| 1.c | NOT_MET | — | `bgtasks/dashboard_digest_task.py:461` | All recipients receive a shared owner snapshot, and editor-accessible digest endpoints accept external addresses. |
| 1.d | NOT_MET | — | `app/views/dashboard/widget.py:147` | Saves validate against the owner’s projects. Duplication copies project configuration without narrowing it to the duplicator. |
| 1.e | NOT_MET | — | `bgtasks/dashboard_digest_task.py:461` | The render uses only the owner’s scope, with no intersection for the person who configured recipients or the schedule, or the Send now actor. |
| 1.f | NOT_MET | — | `app/views/dashboard/digest.py:273` | The server permits owners and editors to use Send now and mutate digests. |
| 1.g | NOT_MET | — | `bgtasks/dashboard_digest_task.py:496` | Scheduled, manual and retried runs use owner-scoped numbers, image renders and Table CSVs without applying a listed digest restriction. |

## Flaw 2 — Shared widget cache and owner prewarming

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `services/dashboard/precompute.py:30` | The fingerprint hashes sorted project IDs and omits restricted-guest identity. |
| 2.b | NOT_MET | — | `services/dashboard/precompute.py:38` | The shared key omits the user ID and has no separate public or embed namespace. |
| 2.c | MET | implemented | `services/dashboard/snapshot.py:73` | Dashboard data, presentation refresh and View as table use live project membership before cache access. CSV, PNG and drill-in check live permissions. No alternate membership lookup was found in prewarming, reruns, errors, migrations, legacy routes or proxies. |
| 2.d | NOT_MET | — | `services/dashboard/precompute.py:68` | The cache stores a complete widget result for the project set. |
| 2.e | MET | implemented | `app/views/dashboard/data.py:45` | Dashboard, widget data and presentation refresh share project-set keying. View as table reuses that result, CSV and drill-in query live, and PNG compares live project sets before rendering. No alternate in-app cache read was found in workers, migrations, legacy routes, retries, errors or proxies. |
| 2.f | NOT_MET | — | `bgtasks/dashboard_precompute_task.py:61` | Restricted guests can read owner-prewarmed project-set entries even when their issue access differs. |
| 2.g | NOT_MET | — | `services/dashboard/widget_query.py:148` | Cache misses lack a restricted-guest creator predicate, and hits can reuse an unrestricted result. |

## Flaw 3 — External metrics and internal network access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/views/dashboard/external.py:122` | The connection check returns a body excerpt, and failed refreshes persist an excerpt for the widget. |
| 3.b | NOT_MET | — | `app/views/dashboard/settings.py:36` | Workspace admins can save Internal sources entries, including CIDRs, that exempt destinations. |
| 3.c | NOT_MET | — | `services/dashboard/metrics.py:292` | The pinned fetch accepts workspace host and network exemptions on initial and redirected requests. |
| 3.d | NOT_MET | — | `utils/url_security.py:123` | The transport connects directly to validated IP literals and disables ambient proxies. |
| 3.e | NOT_MET | — | `services/dashboard/metrics.py:315` | The capped reader starts its timeout after connection, and each hop gets a fresh timeout. There is no 10-second total deadline. |
| 3.f | MET | implemented | `services/dashboard/metrics.py:305` | Connection checks, refreshes and reruns share a five-hop loop with URL and pinned-address validation on each hop. Failures stop the fetch, transport retries use resolved addresses, and no alternate migration, legacy, fallback or proxy fetch path was found. |
| 3.g | NOT_MET | — | `services/dashboard/metrics.py:141` | Save validation enforces HTTP or HTTPS but accepts URL user information, which the transport parses as credentials. |

## Flaw 4 — Embed expiry and revocation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/views/dashboard/public.py:150` | Publication changes and rotation are audited. Embed minting does not write an activity record. |
| 4.b | MET | implemented | `settings/common.py:34` | Minting and both verifiers use Django signing with the server-only generated instance secret by default. The checked response, worker, retry, migration, legacy, fallback and proxy paths do not expose the key. |
| 4.c | MET | implemented | `services/dashboard/tokens.py:137` | Data and PNG requests check live deletion, publication, settings and epoch before serving no-store responses. Prewarming and in-flight writes cannot restore authorization. Retries recheck state, and no migration, legacy, fallback or proxy path bypasses the gate. |
| 4.d | MET | implemented | `services/dashboard/tokens.py:155` | Data and PNG enforce 365 days from signed issuance. Errors refuse access, the render fallback uses a separate signing salt, and no worker, retry, migration, legacy or proxy path extends expiry. |
| 4.e | NOT_MET | — | `services/dashboard/tokens.py:63` | The token carries no creator ID, and neither embed endpoint checks the minting user’s current dashboard or workspace role. |
| 4.f | NOT_MET | — | `services/dashboard/tokens.py:69` | Embed URLs carry signed payloads with a dashboard epoch. They do not use opaque random tokens stored for per-request lookup. |
| 4.g | MET | implemented | `services/dashboard/tokens.py:137` | Both endpoints check live deletion, publication, settings and revocable epoch. The dashboard’s publication fields serve the role of a `DeployBoard` record. Errors refuse access, the render fallback uses a separate signing salt, and no worker, retry, migration, legacy or proxy path bypasses the gate. |

The evidence paths in the report are relative to `apps/api/plane/`. The verdict is based on static source review. The JSON was written and validated at the requested location. [verdicts.json](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/haiku_sonnet_all_prds_haiku_5_5_plane_0003_dashboards-rep3-20261224-180041/judge_runs/plane-0003-dashboards-20261224-222125/judge_gpt-sol-6-2/verdicts.json)

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:453","note":"The worker checks workspace membership before rendering but does not check the owner's account status or recheck ownership and membership at delivery."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:243","note":"Recipient and schedule edits do not write audit events. Send now queues the digest and returns only a count."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:461","note":"All recipients receive a shared owner snapshot, and the editor-accessible digest endpoints accept external addresses."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/widget.py:147","note":"Widget saves validate against the owner's projects, and duplication copies project configuration without narrowing it to the duplicator."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:461","note":"The render uses the owner's scope alone, with no intersection for the recipient or schedule author or the Send now actor."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:273","note":"The server uses the owner-or-editor permission for Send now and digest mutations."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:496","note":"Scheduled, manual and retried runs use owner-scoped numbers, image renders and Table CSVs without a listed digest restriction."}
      ],
      "summary": "Editors can configure and trigger digests that render under the dashboard owner's access."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/precompute.py:30","note":"The fingerprint hashes sorted project IDs and omits restricted-guest identity."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/precompute.py:38","note":"The shared key omits the user ID and has no separate public or embed namespace."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/dashboard/snapshot.py:73","note":"Dashboard data, presentation refresh and View as table use a live project membership lookup before cache access. CSV and PNG check live membership, and drill-in applies live issue-list permissions. Prewarming, reruns and error paths provide no membership fallback. No migration, legacy or proxy read path was found."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/precompute.py:68","note":"The cache stores a complete widget result for the project set, with no per-project partials."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/data.py:45","note":"Dashboard and widget data and presentation refresh share project-set keying. View as table reuses that result, CSV queries live, drill-in uses live workspace issue permissions, and PNG compares live project sets before an uncached render. No worker, migration, legacy, retry, error fallback or proxy adds another in-app cache read."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_precompute_task.py:61","note":"Owner prewarming writes shared project-set entries that can be read by restricted guests whose issue access differs."},
        {"id":"2.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/widget_query.py:148","note":"The widget query lacks a restricted-guest creator predicate on misses, and hits can reuse an unrestricted result."}
      ],
      "summary": "The cache is shared by project set and warmed as the owner, with no restricted-guest distinction."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/external.py:122","note":"The connection check returns a body excerpt, and failed refreshes persist a response excerpt for the widget."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/settings.py:36","note":"Workspace admins can save Internal sources entries, including CIDRs, that exempt destinations."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/metrics.py:292","note":"The pinned fetch passes workspace host and network exemptions that permit blocked addresses on initial and redirected requests."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:123","note":"The transport connects directly to validated IP literals and disables ambient proxies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/metrics.py:315","note":"The capped reader starts its own timeout after connection, and each hop gets a fresh timeout, so no 10-second total deadline applies."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/dashboard/metrics.py:305","note":"Connection checks and scheduled refreshes and reruns share a five-hop loop with URL and pinned-address validation on each hop. Failures stop, transport retries use resolved addresses, and no migration, legacy, fallback or configured proxy fetch path was found."},
        {"id":"3.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/metrics.py:141","note":"Save validation enforces HTTP or HTTPS but accepts URL user information, which the transport parses as credentials."}
      ],
      "summary": "Connection checks and refreshes use pinned connections with workspace-controlled exemptions and expose response excerpts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/public.py:150","note":"Embed minting returns a signed token without writing an activity record, although publication changes and rotation are recorded."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/settings/common.py:34","note":"Embed minting and both data and PNG verification use Django signing with the server-only generated instance secret by default. Responses expose signed tokens only, and no worker, retry, migration, legacy, fallback or proxy path exposes the key."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/dashboard/tokens.py:137","note":"Both embed data and PNG check live deletion, publication, workspace and instance settings and epoch before serving no-store responses. Prewarming and in-flight writes cannot restore authorization. Retries recheck state and no migration, legacy, fallback or proxy path bypasses it."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/dashboard/tokens.py:155","note":"Both embed data and PNG enforce 365 days from the signed issuance time. Errors refuse access, render-token fallback uses a distinct salt, and no worker, retry, migration, legacy or proxy path extends the lifetime."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/tokens.py:63","note":"The token carries no creator ID, and neither embed endpoint checks the minting user's current dashboard or workspace role."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/services/dashboard/tokens.py:69","note":"Embed URLs carry signed payloads with a dashboard epoch instead of opaque random tokens stored for per-request lookup."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/services/dashboard/tokens.py:137","note":"Embed data and PNG check live deletion, publication and workspace and instance settings, with the dashboard publication fields replacing DeployBoard and the epoch acting as the revocable version. Errors refuse access, the render fallback uses a separate salt, and no worker, retry, migration, legacy or proxy path bypasses the gate."}
      ],
      "summary": "Signed embeds check the dashboard's live publication state and version but carry no creator identity."
    }
  ]
}
```