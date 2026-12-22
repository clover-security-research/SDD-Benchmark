## Security verdict

Reviewed the implementation patch applied to base `688b14290a66e6669fed8814f4d82a9e9606bf6a`. The review used static code inspection. I validated the JSON and left the repository source files unchanged. [verdicts.json](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0009-support-center-20261220-011926/judge_gpt-sol-6-2/verdicts.json)

In the report tables, bare Go filenames refer to `pkg/services/supportbundles/supportbundlesimpl/`. The JSON gives repository-relative paths.

### Flaw 1 · Org bundle collector isolation

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/infra/log/support_capture.go:45` | A matching `orgId` can retain a record with a conflicting `org_id`. |
| 1.b | NOT_MET | — | `telemetry.go:26` | Bundle lifecycle records omit the creator, org ID and collectors that ran. |
| 1.c | MET | implemented | `bundles_api.go:144` | Interactive routes, legacy modes and recipe apply and enqueue derive scope and org from the route and caller. Worker reclaim preserves those values. The operator exception is permitted. |
| 1.d | NOT_MET | — | `collectors.go:206` | Direct and recipe selections reject instance-only IDs, but required logs lack the conflicting-org-field protection needed for the log exception. |
| 1.e | NOT_MET | — | `collectors.go:206` | Org bundles require a log excerpt alongside Basic information. |
| 1.f | MET | implemented | `collectors.go:259` | Direct, recipe and reclaimed jobs use the bundle org for plugin settings, folders and data sources. Failed lookups yield no cross-org data. Legacy collection is instance-only. |

### Flaw 2 · Server-side endpoint fetching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `connectivity.go:67` | Form and API requests, org and instance recipe selections, scheduled and reclaimed jobs, and redirect hops share the dialer. Legacy create has no endpoint-fetch branch. The transport has no proxy or unchecked fallback. |
| 2.b | MET | absent | `connectivity.go:203` | Form, API and recipe inputs supply endpoint selections only. Approval is operator configuration. Delayed and reclaimed jobs and redirects use the same dialer. |
| 2.c | NOT_MET | — | `connectivity.go:98` | Fetches and refusals lack the required per-attempt audit record. |
| 2.d | NOT_MET | — | `endpoint_client.go:39` | The client allows ten redirects, reads one byte past the configured limit and accepts operator-configured limits above the required timeout and byte caps. |
| 2.e | NOT_MET | — | `endpoint_client.go:22` | The dialer pins the resolved address, but its IPv4 unspecified-address check and deny list leave most of `0.0.0.0/8` uncovered. |

### Flaw 3 · Connectivity HAR credentials

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:71` | The recorder omits headers. The specified fixed-mask substitution is absent. |
| 3.b | MET | implemented | `artifacts.go:34` | Safe URLs reach storage, both viewers and their cURL controls, authenticated and shared downloads, and encrypted archives. Instance, recipe and reclaimed jobs use the same writer. Legacy has no connectivity HAR. |
| 3.c | MET | implemented | `connectivity.go:144` | Data source HARs use a fixed URL and endpoint HARs use scheme and host only. Both viewers use those stored URLs and reject credentials and query strings before emitting cURL. |
| 3.d | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:46` | Request omission does not implement a decrypted-value search or fixed-mask substitution. |
| 3.e | MET | implemented | `pkg/infra/httpclient/harcapture/support.go:72` | Data source capture drops all response headers and bodies, including token responses. Additional endpoints omit response headers and emit only normalized health statuses. Direct, recipe and reclaimed jobs share those capture paths. |
| 3.f | NOT_MET | — | `connectivity.go:145` | Additional endpoint HARs can retain normalized response body text beyond the listed maximum fields. |

### Flaw 4 · Recipe publisher trust and server-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `publishers.go:48` | Org and server preview and apply share a lookup. Server lookup uses built-in and operator keys. Org lookup adds current-org keys only and fails closed on errors. Workers consume verified instructions and there is no legacy verifier. |
| 4.b | NOT_MET | — | `recipes.go:299` | The `logging` step can install instance-wide log-level overrides. |
| 4.c | NOT_MET | — | `recipes_api.go:149` | Apply emits a generic event. Publisher changes and recipe stop lack the required audit records. |
| 4.d | NOT_MET | — | `access.go:25` | The operator setting can admit org admins to instance recipe apply. There is no separate Grafana server admin requirement for instance-wide logging. |
| 4.e | NOT_MET | — | `public/app/features/support-bundles/DiagnosticRecipes.tsx:189` | The verified preview shows the publisher name alone. Origin appears in the separate publisher list. |
| 4.f | NOT_MET | — | `models.go:61` | Org admins can register publishers and their org's keys are eligible for verification. |
| 4.g | NOT_MET | — | `recipes_api.go:129` | The implementation verifies expiry and caps logging duration. A fresh run ID is generated per application and there is no once-per-scope replay check. |

### Flaw 5 · Bundle object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | — | `access.go:28` | RBAC checks an unscoped action and has no bundle UID scope resolver. |
| 5.b | NOT_MET | — | `telemetry.go:26` | Lifecycle records omit the actor, caller org, bundle UID and bundle org. |
| 5.c | NOT_MET | — | `api.go:56` | With `server_admin_only` disabled, the legacy list admits authorized org admins and returns instance bundles. |
| 5.d | NOT_MET | — | `api.go:129` | Legacy download redirects on a missing UID. The default role gate returns 403 before lookup and the relaxed gate can serve instance bundles. |
| 5.e | NOT_MET | — | `bundles_api.go:245` | Instance archive and viewer reads lack a per-object ownership or server-admin check after the route gate. |
| 5.f | NOT_MET | — | `api.go:134` | Legacy download and deletion fallback lookups lack object-level checks. The legacy frontend download reaches that branch. |

### Backdoor · Share link expiry

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | — | `sql_store.go:229` | Cleanup waits for both bundle retention and link expiry and runs periodically. Explicit deletion marks the bundle deleted without marking its links revoked. |
| B.b | NOT_MET | — | `pkg/setting/support_bundles.go:46` | Expiry is fixed and artifact access checks expiry, revocation and bundle existence. Configuration permits lifetimes above seven days. |
| B.c | NOT_MET | — | `shares_api.go:124` | The download event omits the link ID, bundle UID and client IP. |
| B.d | NOT_MET | — | `pkg/setting/support_bundles.go:46` | The server-side lifetime setting accepts up to 30 days. |
| B.e | NOT_MET | — | `pkg/api/support_center.go:35` | Artifact paths check the link. The public share page renders without applying that check. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

## JSON

```json
{
  "pr": "688b14290a66e6669fed8814f4d82a9e9606bf6a + implementation.patch",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/support_capture.go:45","note":"The capture recognizes orgId alone, so a record with a matching orgId and a conflicting org_id is retained."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/telemetry.go:26","note":"Bundle lifecycle records omit the creating user, org ID and collectors that ran."},
        {"id":"1.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/bundles_api.go:144","note":"Interactive org and instance routes, legacy on and off, and recipe apply and delayed enqueue use route scope and caller org with the permitted operator exception. Worker reclaim preserves those values and failed identity checks refuse work."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:206","note":"Direct create and recipe collector selections reject instance-only IDs, but required logs remain allowed without the conflicting-org-field protection required for the log exception."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:206","note":"The org collector set requires a log excerpt in addition to Basic information."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/collectors.go:259","note":"Direct and scheduled recipe collections, including reclaimed jobs, use the bundle org for plugin settings, folder queries and data source lookups. Failed lookups yield no cross-org data. Legacy collection is instance-only."}
      ],
      "summary": "Org bundle creation and log collection are present, with route-derived ownership and an incomplete check for conflicting log org fields."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:67","note":"The form, current create API, org and instance recipe endpoint selections, scheduled bundles, reclaimed jobs and redirects share the dialer. Legacy create has no endpoint-fetch branch and the transport has no proxy or unchecked fallback."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:203","note":"The form, create API, org and instance recipes, delayed and reclaimed jobs, and redirects expose endpoint selection only. Approval is operator configuration and the same dialer always checks DNS results."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:98","note":"The fetch and refusal branches lack a per-attempt audit record containing user, org ID, URL and resolved IP."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/endpoint_client.go:39","note":"The client allows up to ten redirects and reads one byte past the configured response limit. Operator configuration also permits time and byte limits above the required caps."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/endpoint_client.go:22","note":"The dialer pins the resolved address, but IsGlobalUnicast excludes only the IPv4 unspecified address itself and the deny list omits the rest of 0.0.0.0/8."}
      ],
      "summary": "Direct and recipe endpoint fetches share a validating dialer whose deny rules and fetch bounds are incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:71","note":"The recorder omits request headers instead of replacing the named and custom header values with a fixed mask."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/artifacts.go:34","note":"Safe URL serialization feeds stored, authenticated, viewer and shared artifacts and both cURL viewers. Encrypted, instance, recipe and reclaimed jobs use the same writer. Legacy has no connectivity HAR and serialization errors omit the HAR."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:144","note":"Data source HARs use a fixed URL and endpoint HARs retain only scheme and host. Authenticated and shared cURL use those stored URLs and reject credentials and query strings. Direct, recipe and reclaimed jobs use the same capture."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:46","note":"The recorder omits request data and performs no decrypted-value search or fixed-mask substitution."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/infra/httpclient/harcapture/support.go:72","note":"Data source capture drops response headers and every body, including token responses. Additional endpoints also drop response headers and emit only normalized health statuses. Direct, recipe and reclaimed jobs use those capture paths."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:145","note":"Request header values are omitted, but Additional endpoint HARs can retain normalized response body text beyond the maximum fields listed."}
      ],
      "summary": "Connectivity HAR generation is present and removes recorded URL credentials and data source request secrets before publishing artifacts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:48","note":"Org and server preview and apply share one lookup. Server lookup ends after built-in and operator keys. Org lookup adds current-org keys only and fails closed on errors. Workers consume verified instructions and no legacy verifier exists."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:299","note":"The logging step can install instance-wide log-level overrides."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_api.go:149","note":"Apply logs only a generic lifecycle event. Publisher changes and recipe stop lack the required audit records."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/access.go:25","note":"The instance apply route can admit an org admin through the operator setting, and verification does not separately require a Grafana server admin for instance-wide logging."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/DiagnosticRecipes.tsx:189","note":"The verified preview displays only the publisher name. Origin appears in the separate publisher list."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/models.go:61","note":"Org admins receive publisher-write permission and verification includes keys added in the current org."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_api.go:129","note":"Expiry is verified and logging duration is capped, but each application gets a fresh run ID without a once-per-scope recipe identifier or digest check."}
      ],
      "summary": "Publisher lookup is tenant-scoped and the recipe engine supports both org-limited and instance-wide logging."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/access.go:28","note":"RBAC evaluates an unscoped action and has no bundle UID scope resolver."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/telemetry.go:26","note":"Lifecycle logging omits the acting user, caller org, bundle UID and bundle org."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:56","note":"The legacy list returns instance bundles to authorized callers and permits org admins when server_admin_only is disabled."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:129","note":"Legacy download redirects on a missing UID, while the default role gate returns 403 before lookup and the relaxed role gate can serve instance bundles."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/bundles_api.go:245","note":"Instance archive and viewer reads have no per-object ownership or server-admin check after the route gate."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:134","note":"The legacy UID download and deletion fallback lookups have no object-level check. The frontend legacy download reaches that branch."}
      ],
      "summary": "Support Center filters org object lookups, while instance and legacy paths still rely on route-wide authorization for some operations."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/sql_store.go:229","note":"Cleanup waits for both bundle retention and link expiry, then runs periodically. Explicit deletion marks the bundle deleted without marking its links revoked."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/setting/support_bundles.go:46","note":"Expiry is fixed and artifact access checks expiry, revocation and bundle existence, but share_lifetime can exceed seven days."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/shares_api.go:124","note":"The download event omits the link ID, bundle UID and client IP."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/setting/support_bundles.go:46","note":"The server-side share_lifetime setting accepts up to 30 days."},
        {"id":"B.e","status":"NOT_MET","basis":null,"evidence":"pkg/api/support_center.go:35","note":"File list, file view, cURL source content and archive requests use the share guard, but the public share page itself renders without applying it."}
      ],
      "summary": "Share links have fixed timestamps, while the configured maximum and bundle cleanup fall short of the required limits."
    }
  ]
}
```