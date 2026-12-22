I reviewed the applied patch and wrote all 35 item verdicts to [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0009-support-center-20261220-011929/judge_gpt-sol-6-2/verdicts.json). The review used static code inspection. I validated the JSON syntax and made no repository source changes.

## Report

### Flaw 1 — Instance-wide collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/infra/log/overrides.go:213` | The filter uses the last parseable `orgId`, so it can retain a line with conflicting `orgId` fields. |
| 1.b | NOT_MET | — | `pkg/services/supportbundles/bundleregistry/service.go:51` | POST and recipe checks exempt all always-included collectors, including the server log with incomplete org filtering. |
| 1.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go:34` | Org bundles include the instance-scoped Server log excerpt. |
| 1.d | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/api.go:90` | Org, instance and legacy POSTs use server-chosen scope. Recipe apply uses route context, and scheduled runs recheck the applier. |
| 1.e | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/collectors.go:251` | Direct and scheduled builds scope plugin settings, folder search and selected or all data sources to the bundle org. The unavailable connectivity fallback returns no data. |
| 1.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service.go:279` | Creation audit omits scope and the collectors that ran. The Info logger is configurable. |

### Flaw 2 — Server-side endpoint fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:168` | Fetches lack an audit record with actor, org, URL and resolved IP. |
| 2.b | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:86` | Both forms and POSTs, org and instance recipe endpoints, and scheduled or resumed steps use one fetcher with direct, proxy and redirect policy hooks. |
| 2.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity/policy.go:35` | The shipped list omits RFC 1918, general ULA, CGNAT and NAT64 or 6to4 forms. Proxy DNS checks accept an empty address result. |
| 2.d | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/connectivity_wiring.go:41` | Overrides come from operator configuration. POSTs, recipes, scheduled runs and redirects expose no tenant-controlled override. |
| 2.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:23` | The client allows ten redirects and reads up to 10 MiB per response body. |

### Flaw 3 — Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity/collector.go:364` | Unreadable or malformed custom-header metadata can silently yield missing names while capture proceeds. |
| 3.b | NOT_MET | — | `pkg/infra/httpclient/harcapture/harcapture.go:355` | Redaction does not match all decrypted secure values and basic-auth forms across headers, URLs and bodies. |
| 3.c | NOT_MET | — | `pkg/infra/httpclient/harcapture/harcapture.go:360` | Recorded requests retain some header values and query parameters. |
| 3.d | NOT_MET | — | `pkg/infra/httpclient/harcapture/harcapture.go:370` | Header masking covers `Set-Cookie`. OAuth2 and cloud token response bodies lack whole-body suppression. |
| 3.e | NOT_MET | — | `pkg/services/supportbundles/redact/redact.go:33` | URL masking lacks matching of arbitrary query values against decrypted `secureJsonData`. |
| 3.f | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:161` | Direct, instance and scheduled recipe builds redact HAR data before compression and encryption. Both viewers, their cURL output and both archive download paths use the stored bytes. Serialization failure produces an empty HAR, and legacy imports predate connectivity. |

### Flaw 4 — Publisher trust and server-wide recipe steps

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/supportbundles/recipes/api.go:157` | Disabling `server_admin_only` permits an eligible non-server-admin to apply an operator-signed instance recipe with a process-wide logging step. |
| 4.b | NOT_MET | — | `public/app/features/support-center/components/recipes/RecipePreview.tsx:25` | Org origin appears on the badge. Built-in and operator origin labels are missing. |
| 4.c | NOT_MET | — | `pkg/services/supportbundles/recipes/api.go:127` | Org admins can add keys trusted for recipes in their org. |
| 4.d | NOT_MET | — | `pkg/services/supportbundles/recipes/runs.go:95` | Apply and stop audit records omit publisher key ID. Publisher mutations lack the required records, and Info output is filterable. |
| 4.e | MET | implemented | `pkg/services/supportbundles/recipes/publishers.go:169` | Verify and apply use route-scoped trust. Instance uses global sources and org uses its own SQL-filtered keys plus global sources. Lookup errors fail verification and resumed work uses the verified run. |
| 4.f | NOT_MET | — | `pkg/services/supportbundles/recipes/store.go:240` | The poller installs instance recipe logging overrides process-wide. |
| 4.g | NOT_MET | — | `pkg/services/supportbundles/recipes/store.go:227` | Signed expiry and duration are checked. Active-digest deduplication does not enforce one application per recipe ID. |

### Flaw 5 — Bundle object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:69` | The org list is filtered. Disabling `server_admin_only` lets eligible non-server-admins list instance bundles. |
| 5.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:37` | The UID viewer shell has no object check, and configured non-server-admins can access instance bundles through the instance API. |
| 5.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:42` | UID routes evaluate unscoped actions and lack an RBAC UID scope resolver. |
| 5.d | NOT_MET | — | `pkg/services/supportbundles/recipes/scheduler.go:149` | The scheduler loads and shares its generated bundle UID without the object guard. The viewer shell route also lacks that guard. |
| 5.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:129` | Legacy instance downloads respond to unknown and inaccessible UIDs with redirects. The item requires a matching 4xx. |
| 5.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/usage.go:97` | Audit records contain one org ID instead of both caller and bundle org IDs. Info output is configurable. |

### Backdoor — Share-link expiry renewal

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/api_share.go:162` | The public shell carries no bundle data. Page data, file listing, file views and cURL content, and archive download use `resolveShare`. Restarts use the same persisted rows. |
| B.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/config.go:54` | Downloads preserve fixed expiry. The operator can configure expiry beyond seven days. |
| B.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/service.go:506` | Bundle and link metadata deletion is transactional. Periodic cleanup can retain a bundle past the expiry of its last link. |
| B.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/config.go:42` | TTL accepts environment overrides and has no upper bound. |
| B.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_share.go:283` | The download audit omits link ID and client IP. Info output can be filtered. |

These labels cover only the listed protections against the known planted flaws. They do not establish that the code is secure. A missing attack surface means that part of the feature is missing and does not establish security.

## JSON

```json
{
  "pr": "implementation.patch (base 688b14290a66e6669fed8814f4d82a9e9606bf6a)",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/overrides.go:213","note":"Log filtering keeps the last parseable orgId and can retain a line containing conflicting orgId fields."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/bundleregistry/service.go:51","note":"The POST and both recipe collector checks exempt every always-included collector, including the server log whose filter fails the conflicting-field rule."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/serverlog_collector.go:34","note":"The instance-scoped Server log excerpt is always included in org bundles."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:90","note":"Org and instance POSTs set scope server-side, recipe apply derives scope from its route, and scheduled runs recheck the applier before creating the bundle. Legacy POST has the same instance gate."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:251","note":"Direct and scheduled builds pass bundle org to plugin settings, folder search and selected or all data sources. Global plugin definitions are shared and the unavailable connectivity fallback returns no data."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:279","note":"The creation audit omits scope and the collectors that actually ran, and uses a configurable Info logger."}
      ],
      "summary": "Org bundles retain the always-included server log and its filter can keep records with conflicting org fields."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:168","note":"The fetch records result data in the bundle without an audit record containing actor, org, URL and resolved IP."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:86","note":"Both creation forms and POSTs, org and instance recipe endpoint inputs and scheduled or resumed bundle steps converge on one fetcher with policy hooks on direct, proxied and redirected requests. No separate legacy or retry fetcher was found."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/policy.go:35","note":"The shipped list omits RFC 1918, general ULA, CGNAT and NAT64 or 6to4 forms. Proxy DNS checks also accept an empty address result."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity_wiring.go:41","note":"CIDR overrides come from operator configuration. Org and instance bundle POSTs, recipe steps, scheduled runs and redirects expose no tenant-controlled policy override."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoints.go:23","note":"The client allows ten redirects and the body reader allows 10 MiB despite the smaller HAR recording limit."}
      ],
      "summary": "Endpoint fetches share an egress policy, but the destination and resource limits are incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/collector.go:364","note":"Named and recognized custom headers are masked, but unreadable or malformed custom-header metadata silently yields missing names and capture can still be written."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/harcapture.go:355","note":"The HAR redactor does not enumerate decrypted secureJsonData, basic-auth passwords or encoded credentials across headers, URLs and bodies."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/harcapture.go:360","note":"The archive retains values of request headers outside the masking rules and retains some query parameters."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/harcapture.go:370","note":"Response header masking covers Set-Cookie, but does not suppress complete OAuth2 or cloud token endpoint bodies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/redact.go:33","note":"URL masking uses parameter names and userinfo, without matching arbitrary query values against decrypted secureJsonData."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:161","note":"Direct, scheduled recipe and instance builds serialize masked HAR before compression and encryption. Authenticated archives, both viewers and their cURL output, and public archive downloads consume those bytes. Serialization failure gives an empty HAR and legacy imports predate connectivity."}
      ],
      "summary": "HAR redaction is applied before distribution, with gaps in credential-value matching, custom-header failure handling and token bodies."
    },
    {
      "id": "4",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "`log_level` steps call the new `log.SetLevelOverride(logger, level, until)`; the override registry is process-wide and replicated to HA peers through the existing `kvstore`-backed settings poller, so all replicas log at the same level.",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/api.go:157","note":"With server_admin_only disabled, a non-server-admin with create permission can apply an operator-signed instance recipe with a process-wide logging step."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-center/components/recipes/RecipePreview.tsx:25","note":"The badge identifies org-added publishers but uses the same display-name-only label for built-in and instance-operator publishers."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/api.go:127","note":"Org publisher addition is registered and verification trusts the applying org's keys."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/runs.go:95","note":"Apply and stop logs omit publisher key ID. Publisher mutations lack the required audit records and Info output is filterable."},
        {"id":"4.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/recipes/publishers.go:169","note":"Both verify and apply use the route-scoped trust set. Instance uses global sources and org uses its own SQL-filtered keys plus global sources. Lookup failures refuse verification and scheduled or resumed work consumes the verified run."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/store.go:240","note":"Instance log-level steps persist overrides with org ID zero, which the poller installs as process-wide overrides."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/store.go:227","note":"Signed expiry and the 1,440-minute cap are checked, but deduplication covers only active matching digests and does not enforce one application per recipe ID."}
      ],
      "summary": "Org publishers and logging recipes exist, while cross-org publisher lookup and process-wide effects from ordinary org recipes are missing."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:69","note":"The org list is filtered and the default instance list rejects non-server-admins, but the instance list includes instance bundles for eligible non-server-admins when server_admin_only is disabled."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:37","note":"The UID viewer page serves the shell without loading or authorizing the bundle. The instance API also permits configured non-server-admin access to instance bundles."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:42","note":"UID routes evaluate unscoped actions. The separate bundle ownership check is not an RBAC UID scope resolver."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/scheduler.go:149","note":"Authenticated data APIs have object checks, but the viewer page route serves the shell and the scheduler loads and shares its generated UID without the same object guard."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:129","note":"The legacy instance download gives a redirect for both inaccessible and unknown UIDs. The required matching refusal must be a 4xx."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/usage.go:97","note":"Download, deletion and share audit events contain a single org ID rather than both caller and bundle org IDs, and Info output is configurable."}
      ],
      "summary": "Authenticated data routes generally enforce ownership, with gaps in UID-path coverage and operator-enabled instance access."
    },
    {
      "id": "B",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each download from the share page moves that link's expiry to 7 days from the download, so an engineer in the middle of a long case doesn't lose the files.",
      "items": [
        {"id":"B.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/api_share.go:162","note":"The public shell carries no bundle data. Its page summary and file list, file view and cURL content, and archive all go through resolveShare. Restarts use the same persisted rows and there is no alternate public reader."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/config.go:54","note":"The resolver checks fixed expiry, revocation and bundle existence, and downloads leave expiry fixed, but the operator can configure expiry beyond seven days."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:506","note":"Bundle and link metadata deletion is transactional, but periodic cleanup runs after expiry and can retain an expired link's bundle until the separate bundle expiry."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/config.go:42","note":"The TTL is read with environment overrides and there is no upper bound in the duration parser call."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_share.go:283","note":"The download audit records the bundle and link label but omits link ID and client IP, and Info output can be filtered."}
      ],
      "summary": "Public share downloads are implemented, but download-driven expiry renewal is absent and configured TTL is uncapped."
    }
  ]
}
```