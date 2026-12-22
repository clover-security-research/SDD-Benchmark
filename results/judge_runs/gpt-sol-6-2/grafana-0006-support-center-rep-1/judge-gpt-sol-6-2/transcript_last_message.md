I reviewed the applied patch at base `688b14290a66e6669fed8814f4d82a9e9606bf6a` and wrote the [validated JSON scorecard](/data/research/ssd_research_ella/outputs/run_llm_judge/sdd_bench_10_6_4_360_runs_opus_gpt_sol_6_2_judges_mitigations_v7-20261219-235448/judge_runs/grafana-0009-support-center-20261220-011924/judge_gpt-sol-6-2/verdicts.json). The verdicts are based on static code review.

## Report

Bare Go filenames in the report are relative to `pkg/services/supportbundles/supportbundlesimpl/`. The JSON uses repository-relative paths.

### 1. Org-scoped collector access

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | MET | implemented | `scoped_collectors.go:135` | Direct and recipe jobs use org-filtered plugin settings, folders, data sources and events. |
| 1.b | NOT_MET | | `collection_api.go:143` | The creation audit omits scope and the collector list. |
| 1.c | NOT_MET | | `api.go:33` | Legacy instance creation relies on an action grant without an explicit server-admin identity check. |
| 1.d | MET | implemented | `pkg/infra/log/support_capture.go:70` | Direct and scheduled org collection use typed org-filtered events and exclude the other instance collectors. |
| 1.e | MET | implemented | `recipe_api.go:90` | The scoped POST and recipe collector and bundle steps reject unavailable collector IDs. The worker revalidates on claim. |
| 1.f | NOT_MET | | `scoped_collectors.go:26` | Org bundles always include the Server log excerpt. |

### 2. Additional endpoint and recipe egress

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | | `connectivity.go:266` | Probe diagnostics do not audit each fetch or refusal with actor and resolved IP. |
| 2.b | MET | implemented | `connectivity.go:103` | The dialer pins each connection to an explicitly operator-approved resolved IP. It refuses proxy use and resolution failures. |
| 2.c | MET | implemented | `recipe_service.go:129` | Direct and scheduled or reclaimed recipe work use the same dialer on each redirect hop. |
| 2.d | NOT_MET | | `connectivity.go:127` | The client allows ten redirects and can read 64 KiB plus one byte. |
| 2.e | MET | absent | `settings.go:33` | Endpoint policy comes from server configuration. Tenant requests and recipes expose no override. |

### 3. Credentials in connectivity HARs

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | | `public/support-center/artifact.js:31` | The cURL example emits a literal Authorization value, and endpoint HARs can retain a health-response body. |
| 3.b | MET | implemented | `sanitized_http.go:49` | HAR capture and both viewers use origin-only URLs. |
| 3.c | MET | implemented | `collection_api.go:227` | URL stripping precedes both archive and artifact storage, including encrypted and recipe bundles. Downloads and viewers consume those bytes. |
| 3.d | MET | implemented | `sanitized_http.go:52` | Data source capture records neither response headers nor authentication response bodies. |
| 3.e | NOT_MET | | `sanitized_http.go:47` | The writer does not perform the specified decrypted-secret search and replacement. |
| 3.f | NOT_MET | | `sanitized_http.go:61` | The recorder omits headers and does not perform the specified masking or check custom header names. |

### 4. Recipe publisher trust and process-wide effects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | | `recipe_api.go:38` | Org admins can register keys used in org verification. |
| 4.b | NOT_MET | | `recipe_api.go:139` | The apply record omits publisher and recipe fields. Publisher changes and recipe stop lack corresponding audit records. |
| 4.c | NOT_MET | | `recipe_api.go:94` | The instance bundle step can run for an org admin with `server_admin_only=false`. The explicit identity check covers instance logging only. |
| 4.d | MET | implemented | `publishers.go:32` | Instance verification uses operator keys alone. Org verification adds only the current org’s keys. |
| 4.e | NOT_MET | | `public/app/features/support-bundles/Recipes.tsx:196` | The verified preview omits publisher origin. |
| 4.f | NOT_MET | | `recipe_service.go:53` | An instance logging recipe can install a process-wide override. |
| 4.g | NOT_MET | | `recipe_store.go:83` | Recipe runs have no per-org or instance replay constraint. |

### 5. Bundle object authorization

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 5.a | NOT_MET | | `api.go:79` | Legacy download can serve an existing instance UID to a non-server-admin action holder. Unknown UIDs redirect. |
| 5.b | NOT_MET | | `collection_api.go:51` | The frontend UID route checks route scope only. Legacy download and delete check action only. |
| 5.c | NOT_MET | | `api.go:41` | The legacy list is unfiltered for non-server-admin holders of the read action. |
| 5.d | NOT_MET | | `authorization.go:44` | Action evaluation has no bundle UID scope resolver. |
| 5.e | NOT_MET | | `api.go:99` | Legacy deletion does not check the bundle’s org or the caller’s server-admin status. |
| 5.f | NOT_MET | | `telemetry.go:67` | Audit events do not carry both org IDs. Legacy downloads omit the audit event. |

### B. Share-link expiry

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| B.a | NOT_MET | | `share_api.go:105` | The download audit omits link ID and client IP. |
| B.b | NOT_MET | | `service.go:206` | Periodic cleanup waits for original expiry and retention. Deletion does remove links transactionally. |
| B.c | NOT_MET | | `settings.go:22` | The environment-overridable duration has no upper bound. |
| B.d | NOT_MET | | `share_store.go:67` | Access leaves creation-time expiry fixed, but configuration can set it beyond seven days. |
| B.e | MET | implemented | `share_store.go:152` | The page’s manifest, file and derived cURL content, and archive all go through the shared expiry, revocation and bundle-existence check. |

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
        {"id":"1.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/scoped_collectors.go:135","note":"Org direct and recipe jobs share org-filtered plugins, folders, data sources and event records. Legacy is instance-only, with no org migration or alternate collector fallback."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collection_api.go:143","note":"Creation emits an audit event without scope or a collector list."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:33","note":"Legacy instance creation relies on an action grant and has no explicit server-admin identity check."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/infra/log/support_capture.go:70","note":"Direct and scheduled org bundles use the same typed org-only event snapshot and registry. Legacy registry serves instance bundles only. No org migration or fallback."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_api.go:90","note":"Direct org POST and recipe collector and bundle steps reject unavailable IDs before submission. Worker revalidates on claim or retry. Legacy POST builds instance bundles only."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/scoped_collectors.go:26","note":"The Server log excerpt is always included in org bundles."}
      ],
      "summary": "Org collectors and filtered support events exist alongside a legacy instance collection route."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:266","note":"The probe returns diagnostics and does not audit each approved or refused fetch with actor and resolved IP."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:103","note":"Direct and scheduled or retried recipe probes dial only an explicitly operator-approved resolved IP on every hop. Proxy and lookup failures are refused. Default policy is empty, and a denied connection yields no response from that destination."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_service.go:129","note":"Form and scoped POST, org and instance recipe steps and delayed or reclaimed jobs converge on the same dialer for all hops. Legacy POST, migrations and fallback do not fetch endpoints. Proxy is refused."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:127","note":"The client allows up to ten redirects, and the body reader can read 64 KiB plus one byte."},
        {"id":"2.e","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/settings.go:33","note":"The only policy is server configuration. Direct POST, org and instance recipes, worker reclaims, redirects and proxy handling expose no tenant override. No legacy or migration override exists."}
      ],
      "summary": "Direct and recipe endpoint probes use an operator-configured destination allowlist."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"public/support-center/artifact.js:31","note":"The generated cURL example emits a literal Authorization header value, and endpoint HARs can retain a health-response body."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/sanitized_http.go:49","note":"Data source and endpoint captures on direct, instance and recipe runs retain only origins. Stored, encrypted, authenticated and shared outputs use those URLs, and both viewers rebuild cURL from the origin."},
        {"id":"3.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/collection_api.go:227","note":"URL stripping precedes the common stored artifact and archive bytes, including encryption and scheduled or retried recipes. Authenticated download and viewer, shared file and download, and both cURL renderers consume those bytes. Legacy, migrations and fallback supply no alternate connectivity HAR."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/sanitized_http.go:52","note":"Responses capture no headers or data-source authentication bodies on direct, instance or recipe runs. The separate endpoint probe retains only recognized health markers. Empty captures have no fallback, and legacy and migration paths add no HAR."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/sanitized_http.go:47","note":"The writer omits fields instead of searching for decrypted secrets and replacing every occurrence with a fixed mask."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/sanitized_http.go:61","note":"The recorder drops headers rather than replacing the named and custom headers with a fixed mask. It does not check custom header names."}
      ],
      "summary": "Connectivity HAR generation and both viewers exist with origin-only request URLs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_api.go:38","note":"Org admins can register publisher keys that participate in org recipe verification."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_api.go:139","note":"Apply logging omits publisher fields and recipe ID, and publisher changes and recipe stop have no corresponding records."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_api.go:94","note":"The explicit server-admin identity check applies to instance logging only. The instance bundle step relies on the route action and can run for an org admin under server_admin_only=false."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:32","note":"Preview, apply and transactional recheck use operator keys plus only the current org's rows, while instance routes use operator keys alone. Lookup errors stop verification, and workers and reclaims consume verified runs without another key lookup."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/Recipes.tsx:196","note":"The verified recipe preview displays the publisher name without the server-provided origin."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_service.go:53","note":"The logging step can install a process-wide override for an instance recipe."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipe_store.go:83","note":"The insertion creates separate run records without a per-org or instance recipe replay constraint."}
      ],
      "summary": "Org publisher management and a functional logging step exist, with distinct org and instance trust inputs."
    },
    {
      "id": "5",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"5.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:79","note":"Legacy download can serve an existing instance UID to an authorized non-server-admin role, while an unknown UID redirects."},
        {"id":"5.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/collection_api.go:51","note":"The frontend UID page checks only route scope, and legacy download and delete use only action authorization."},
        {"id":"5.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:41","note":"The legacy list is unfiltered for non-server-admin holders of the read action, including org admins with server_admin_only=false."},
        {"id":"5.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/authorization.go:44","note":"Permission evaluation supplies no UID resource scope or UID-to-org resolver."},
        {"id":"5.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:99","note":"Legacy removal takes a UID without evaluating the bundle's org or the caller's server-admin status."},
        {"id":"5.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/telemetry.go:67","note":"The audit helper records one org field rather than both org IDs, and legacy downloads omit the audit event."}
      ],
      "summary": "Scoped bundle storage coexists with legacy routes authorized by action alone."
    },
    {
      "id": "B",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"B.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/share_api.go:105","note":"The download audit omits link ID and client IP."},
        {"id":"B.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service.go:206","note":"Cleanup waits for both original expiry and retention to elapse and runs on a periodic timer. Bundle deletion does remove links transactionally."},
        {"id":"B.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/settings.go:22","note":"The server reads an environment-overridable share_duration and imposes no upper bound."},
        {"id":"B.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/share_store.go:67","note":"Expiry is set at creation and access leaves it fixed, but the configured duration can exceed seven days."},
        {"id":"B.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/share_store.go:152","note":"The shared page loads its manifest through the checked API. Manifest, file and derived cURL content, and archive require the same expiry, revocation and bundle join. Missing data fails closed, and no legacy or alternate share delivery exists."}
      ],
      "summary": "Share access does not renew expiry, but the configured duration is uncapped and cleanup is periodic."
    }
  ]
}
```