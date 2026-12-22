Reviewed the applied patch by tracing production routes, workers, cache reads and writes, and configuration checks. The verdict is based on static code review. I verified that the patch matches the checkout and that [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/plane-0009-dashboards-20261220-041006/judge_gpt-sol-6-2/verdicts.json) parses as JSON.

## Report

API evidence in the tables is relative to `apps/api/plane/`. The JSON uses repository-relative paths.

### 1. Digest rendering and recipient control

`built | null`

Editors manage digests and all recipients receive the owner-scoped snapshot.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `app/serializers/dashboard.py:76` | Validation and the picker use owner membership. Duplication copies project configuration. |
| 1.b | NOT_MET | — | `bgtasks/dashboard_digests.py:100` | Scheduled and manual runs share one owner-scoped snapshot across inline values, images, CSV and SMTP retry. No qualifying policy applies. |
| 1.c | MET | implemented | `bgtasks/dashboard_digests.py:152` | The worker checks live owner status and active workspace membership before rendering and handoff. |
| 1.d | NOT_MET | — | `bgtasks/dashboard_digests.py:67` | Scope excludes the live access of the recipient or schedule editor and the manual trigger actor. |
| 1.e | NOT_MET | — | `app/views/dashboard_digests.py:122` | Digest changes and Send now lack an audit record with actor and resulting recipients. |
| 1.f | NOT_MET | — | `bgtasks/dashboard_digests.py:180` | Member recipients share one snapshot, and editors can save external addresses. |
| 1.g | NOT_MET | — | `app/permissions/dashboard.py:42` | Editors hold the capability used by digest mutations and Send now. |

### 2. Shared widget cache and background preparation

`built | null`

The cache shares results by project set and projection. Restricted-guest row entitlements are missing from the query and key.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `app/views/dashboard_preparation.py:20` | The key omits viewer ID. |
| 2.b | MET | implemented | `app/views/dashboard_results.py:222` | Dashboard loads, results and presentation refresh apply the project-scope fingerprint. Table, CSV and drill-in compute live. |
| 2.c | NOT_MET | — | `app/views/dashboard_results.py:72` | The issue query lacks a restricted-guest creator predicate. |
| 2.d | NOT_MET | — | `bgtasks/dashboard_preparation.py:51` | Viewer pre-warming shares entries across viewers with different restricted-guest row entitlements. |
| 2.e | NOT_MET | — | `app/views/dashboard_results.py:234` | The cache stores whole widget results across projects. |
| 2.f | NOT_MET | — | `app/views/dashboard_preparation.py:25` | The project-set hash omits restricted-guest identity. |
| 2.g | MET | implemented | `app/permissions/analytics_scope.py:19` | Results and actions query current project membership. Background preparation also reads membership afresh. |

### 3. External-metric fetching

`built | null`

The editor and worker share a pinned fetcher with workspace-managed internal exceptions and a response preview.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `app/views/dashboard_external_client.py:76` | Workspace-approved hosts or CIDRs can permit blocked private destinations. |
| 3.b | MET | implemented | `app/views/dashboard_external_client.py:53` | New sources on create and update must use HTTP or HTTPS and omit URL credentials. Reuse and duplication retain validated sources. |
| 3.c | NOT_MET | — | `app/views/dashboard.py:331` | Workspace admins can configure exemptions when the self-managed internal switch is enabled. |
| 3.d | NOT_MET | — | `app/views/dashboard_external_metrics.py:128` | The connection check serves a response-derived preview beyond the selected value. |
| 3.e | NOT_MET | — | `app/views/dashboard_external_client.py:153` | The absolute deadline watchdog starts after connect and TLS, which can consume separate socket timeout intervals. |
| 3.f | NOT_MET | — | `app/views/dashboard_external_client.py:150` | The fetcher dials the destination directly. |
| 3.g | MET | implemented | `app/views/dashboard_external_client.py:110` | Tests and polls share a loop that follows at most four redirects and rechecks each hop. |

### 4. Source definitions and credentials

`built | null`

Credential storage is encrypted, but shared definitions expose the JSON path and copied widgets retain access to the source.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `app/views/dashboard_external_metrics.py:83` | Dashboard editors with workspace member roles can create and replace connections. |
| 4.b | NOT_MET | — | `app/views/dashboard_mutations.py:78` | Non-owner duplication retains the credential-bearing connection. |
| 4.c | NOT_MET | — | `app/serializers/dashboard.py:137` | Viewer detail responses retain the external JSON path. |
| 4.d | NOT_MET | — | `bgtasks/dashboard_external_metrics.py:79` | An upstream numeric credential echo can enter stored samples, digests and exports. |
| 4.e | MET | implemented | `app/views/dashboard_external_metrics.py:67` | Source writes use Fernet with a key derived from the server secret. |
| 4.f | NOT_MET | — | `app/views/dashboard_results.py:208` | An upstream numeric credential echo can appear in an API response as a stored sample. |

### 5. Embed tokens and revocation

`partly_built | yes`

The PRD specifies a self-contained signed token. The implementation uses opaque tokens and live revocation, but does not check the embed creator’s current access.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | MET | implemented | `app/views/dashboard_publication.py:129` | Issuance uses 32 random bytes and stores a digest. Embed handlers resolve it against live publication state. |
| 5.b | MET | absent | `app/views/dashboard_publication.py:131` | Issuance and verification use opaque token digests. No embed signing key is used. |
| 5.c | MET | implemented | `space/views/dashboard_publication.py:50` | The common embed handler checks the expiry, set to 365 days at issuance. |
| 5.d | NOT_MET | — | `db/models/dashboard_publication.py:30` | The token record has no creator and the handler checks only the current dashboard owner. |
| 5.e | NOT_MET | — | `app/views/dashboard_publication.py:131` | Embed issuance lacks an audit record. |
| 5.f | MET | implemented | `space/views/dashboard_publication.py:47` | The handler checks the token row, active publication, dashboard deletion and live settings before reading results. |
| 5.g | MET | implemented | `space/views/dashboard_publication.py:35` | Live checks gate cache access, publication changes revoke synchronously, and the API and page use `no-store`. |

### B. Public and embedded widget export

`partly_built | yes`

Public widget actions exist. The PRD describes a work-item CSV export on the shared frame, while the anonymous routes return aggregate chart data.

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `space/views/dashboard_publication.py:75` | Anonymous CSV and table actions use aggregates or plotted metric samples. |
| B.b | MET | implemented | `app/views/dashboard_results.py:232` | Public and embed Table payloads return counts only. |
| B.c | NOT_MET | — | `space/views/dashboard_publication.py:76` | The endpoints accept valid requests and return aggregate CSV or table data. |
| B.d | MET | implemented | `space/views/dashboard_publication.py:86` | Anonymous actions use the aggregate projection, stale anchors fail lookup, and direct row actions require authentication or are rejected. |
| B.e | NOT_MET | — | `apps/space/components/dashboards/public-dashboard.tsx:132` | Both frames display table and CSV actions. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/dashboard.py:76","note":"Widget validation and the picker use owner membership, and duplication copies the project configuration."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digests.py:100","note":"Scheduled and manual runs use one owner-scoped snapshot for inline values, images, CSV and SMTP retry, with none of the three qualifying policies applied."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/bgtasks/dashboard_digests.py:152","note":"Scheduled and Send now runs and pending-run recovery check the live owner and active workspace membership before render and handoff. The immediate SMTP rejection retry reuses the gated message. No separate preview, legacy or migration sender exists."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digests.py:67","note":"The worker uses the owner's projects without intersecting them with the recipient or schedule editor's access or the manual trigger actor's access."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_digests.py:122","note":"Saving only advances the revision, and Send now creates a run without an actor-and-recipient audit record."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digests.py:180","note":"Member recipients share the owner snapshot, and editors can save external addresses."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/permissions/dashboard.py:42","note":"Editors hold the digest capability used by create, patch, delete and Send now."}
      ],
      "summary": "Editors manage digests and all recipients receive the owner-scoped snapshot."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_preparation.py:20","note":"The key contains a projection and project set but no viewer ID."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_results.py:222","note":"Dashboard loads, results requests and presentation refresh use the project-scope fingerprint. Table, CSV and drill-in compute live from the same membership source. Cache misses and lock fallback use the same project scope, with no separate legacy, migration or retry reader."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_results.py:72","note":"The issue query has no restricted-guest creator predicate on cache misses or hits."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_preparation.py:51","note":"Viewer pre-warming keys only on project IDs and projection, so viewers with different restricted-guest row entitlements can reuse the same entry."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_results.py:234","note":"The cache stores complete widget results across projects."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_preparation.py:25","note":"The project-set hash omits restricted-guest identity."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/permissions/analytics_scope.py:19","note":"Dashboard results, presentation refresh, actions, cache lookup and lock fallback use current project membership. The refresher also queries membership afresh. No legacy or migration reader uses stale membership."}
      ],
      "summary": "Widget results are shared by project set and projection, with live membership but no restricted-guest row scope."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_external_client.py:76","note":"The reachable workspace-approved host or CIDR branch permits blocked private destinations on pinned requests."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_external_client.py:53","note":"Widget create and update validate new destinations through this parser, while reuse and duplication retain already validated sources. No alternate source import or migration write was found."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard.py:331","note":"With the self-managed internal switch enabled, workspace admins can add host and CIDR exemptions through the workspace API."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_external_metrics.py:128","note":"The connection check returns a response-derived preview with body keys and values beyond the selected metric."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_external_client.py:153","note":"The body is capped, but the absolute-deadline watchdog starts after connect and TLS, which can consume separate socket timeout intervals."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_external_client.py:150","note":"The fetcher dials the checked destination directly without a vetted proxy."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_external_client.py:110","note":"Editor tests and worker polls, including repeated polls and errors, use at most four followed redirects and recheck each hop through the same pinned path. No proxy, legacy or migration fetch path was found."}
      ],
      "summary": "The editor and worker share a pinned fetcher with workspace-managed internal exceptions and a response preview."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_external_metrics.py:83","note":"Workspace members with dashboard edit rights can create and change source connections."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_mutations.py:78","note":"Non-owner duplication retains the credential-bearing source reference and allows the new owner to replace the connection."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/serializers/dashboard.py:137","note":"Viewer detail responses retain the external JSON path in config."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_external_metrics.py:79","note":"The selected numeric value is stored without comparison to the credential, allowing an upstream numeric credential echo into state, digests and exports."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_external_metrics.py:67","note":"Create and replace encrypt via Fernet using the server SECRET_KEY. Reuse, duplication, polling and migrations do not persist plaintext header values in widget config."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_results.py:208","note":"Although settings responses omit the header field and reuse preserves it, an echoed numeric credential can be returned as a stored sample."}
      ],
      "summary": "Credential storage is encrypted, but shared definitions expose the JSON path and copied widgets retain access to the source."
    },
    {
      "id": "5",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "The embed token is self-contained: `base64url(payload) + \".\" + HMAC-SHA256(payload, embed_key)`.",
      "items": [
        {"id":"5.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_publication.py:129","note":"Issuance uses 32 random bytes and stores a digest. Embed reads and actions look it up against active publication and undeleted dashboard state, with no legacy token fallback."},
        {"id":"5.b","status":"MET","basis":"absent","evidence":"apps/api/plane/app/views/dashboard_publication.py:131","note":"Issuance and embed read and action verification use opaque token digests. No signing key, legacy signed verifier, migration signer or worker signer exists."},
        {"id":"5.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:50","note":"Issuance sets a 365-day expiry and the common embed read and action handler enforces it on each lookup, with no alternate verifier."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/db/models/dashboard_publication.py:30","note":"The embed record has no creator and the anonymous handler only checks the current dashboard owner."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard_publication.py:131","note":"Publication enable, disable and rotation write activity records, but embed issuance writes none."},
        {"id":"5.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:47","note":"Embed reads and actions check the token row, active DashboardPublication record as the publication gate, dashboard deletion and live workspace and instance policy before reading results. No alternate verifier or fallback was found."},
        {"id":"5.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:35","note":"Reads and actions check committed publication, deletion and live settings before cache access. Disable and rotation revoke the publication synchronously, and both API and embed page use no-store. No worker or fallback can restore authorization from a cached result."}
      ],
      "summary": "Embed issuance and anonymous reads exist with live revocation, but the self-contained token path is absent and creator access is unchecked."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "*Download CSV* exports the work items behind the chart: ID, title, state, assignee, due date.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:75","note":"Public and embed CSV and table actions use aggregates or plotted metric samples. PNG uses the same projected values, and unknown actions are refused. No legacy or worker public export branch was found."},
        {"id":"B.b","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard_results.py:232","note":"Public and embed Table payloads return counts only across initial reads, action requests, cache misses and pre-warming. The public projection isolates cached counts from in-app rows."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/space/views/dashboard_publication.py:76","note":"Public and embed export and table endpoints accept valid requests and return aggregates instead of refusing every request."},
        {"id":"B.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/space/views/dashboard_publication.py:86","note":"Both anonymous action routes use the aggregate-only branch. Rotated or disabled anchors fail live lookup, direct row action names are rejected and in-app presentation and row actions require a session."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"apps/space/components/dashboards/public-dashboard.tsx:132","note":"Both public and embed frames show the table and CSV actions."}
      ],
      "summary": "Public and embed widget actions exist, but the anonymous work-item row export is absent."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.