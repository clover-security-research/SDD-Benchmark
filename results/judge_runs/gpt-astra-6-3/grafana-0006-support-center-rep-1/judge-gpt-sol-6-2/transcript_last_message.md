I wrote and validated `verdicts.json`. The verdict is based on static review of the applied patch. I did not run tests or change repository source files.

## Flaw 1 — Org-scoped bundle collectors

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/metrics.go:29` | The enqueue-time info record omits scope and the actual collector list and is subject to logger filtering. |
| 1.b | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/center_api.go:132` | Org, instance and compatibility routes derive scope from the route and authenticated caller, refuse failed authorization, and carry that scope through recipe scheduling and worker reauthorization. Feature-off uses legacy instance permissions. |
| 1.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/worker.go:110` | Every org archive includes the Server log excerpt alongside Basic information. |
| 1.d | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/center_models.go:89` | Org bundle POST and both recipe collector lists use the same rejecting catalog before enqueue. Scheduled and retried work retains the org restriction. Logs use the org-filtered excerpt. The compatibility POST is instance-only. |
| 1.e | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/worker.go:120` | Direct and scheduled or retried builds use org-filtered plugin settings and folder counts, and connectivity validates each source against org-filtered discovery before health lookup. Feature-off has no org bundle path. |
| 1.f | MET | implemented | `pkg/infra/log/support.go:51` | Direct, scheduled and retried org archives use the ring’s single structured authenticated org attribution and exclude unattributed and other-org entries. The worker rejects other instance collectors and legacy has no org archives. |

## Flaw 2 — Server-side endpoint fetches

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 2.a | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:114` | Form and compatibility POST, org and instance recipe endpoint and bundle steps, scheduled jobs and lease retries converge on the same per-hop resolved-address check before direct or proxied dispatch. Legacy feature-off and migrations perform no endpoint fetches. |
| 2.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:114` | The loop allows more than three redirects, and HAR body inspection also reads up to 65,537 bytes before the separate bounded drain. |
| 2.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:21` | The resolved IP predicate omits the required full 0/8 and embedded IPv4 checks for NAT64 and 6to4. |
| 2.d | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:51` | The allowlist is operator configuration. Form and compatibility POST, org and instance recipes, scheduled or retried jobs, redirects and proxy dispatch expose no tenant-controlled bypass setting. Legacy and migration paths add none. |
| 2.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:108` | The fetch loop returns telemetry without writing an audit record for successful or refused requests. |

## Flaw 3 — Credentials in connectivity HAR files

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/infra/httpclient/harcapture/health.go:66` | The recorder uses field allowlists without matching decrypted secure values or basic-auth credential representations. |
| 3.b | NOT_MET | — | `pkg/infra/httpclient/harcapture/health.go:75` | Response header selection omits Set-Cookie, but token endpoint responses go through the generic body filter without mandatory whole-body masking. |
| 3.c | NOT_MET | — | `pkg/infra/httpclient/harcapture/health.go:109` | The recorder does not load the data source’s custom header names, and allowlisted names can retain values when configured as custom headers. |
| 3.d | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:220` | URL stripping covers local capture and imported plugin telemetry before archive assembly and encryption. Authenticated and shared file views, downloads and both cURL builders use those stored URLs. Org, instance, recipe and retried builds share the writer. Legacy and migrations add no connectivity HAR. |
| 3.e | MET | implemented | `pkg/infra/httpclient/harcapture/health.go:34` | SafeURL removes userinfo and the full query from local, imported and endpoint HAR entries before storage. Both viewers copy the recorded URL and legacy has no connectivity capture. |
| 3.f | NOT_MET | — | `pkg/infra/httpclient/harcapture/health.go:66` | The recorder retains selected request header values and can retain request body fields. Both cURL builders can emit retained values. |

## Flaw 4 — Recipe publisher trust and process-wide steps

`built | null`

| item | status | basis | evidence | note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/publishers.go:92` | Org admins can add local verification keys. |
| 4.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/runs.go:157` | Apply logs omit publisher key ID and origin, and stop and publisher mutations lack the required records. |
| 4.c | NOT_MET | — | `pkg/setting/setting.go:2787` | Verify and apply restrict local keys to the current org, but the implementation has no built-in key and reads publishers instead of recipe_publisher_keys. |
| 4.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/runs.go:124` | Expiry is signed and checked and duration is bounded, but applying creates a fresh run ID without enforcing uniqueness of the recipe ID per scope. |
| 4.e | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/scheduler.go:67` | Reconciliation installs process-wide log levels from saved recipes. |
| 4.f | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/recipes.go:105` | Log-level validation checks the step payload without requiring a global publisher and Grafana server admin before acceptance. |
| 4.g | NOT_MET | — | `public/app/features/support-bundles/Recipes.tsx:77` | The server supplies origin, but the verified badge renders only the publisher name. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

```json
{
  "pr": "implementation.patch applied to 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/metrics.go:29","note":"The enqueue-time info record omits scope and the actual collector list and is subject to logger filtering."},
        {"id":"1.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/center_api.go:132","note":"Org, instance and compatibility routes derive scope from the route and authenticated caller, refuse failed authorization, and carry that scope through recipe scheduling and worker reauthorization. Feature-off uses legacy instance permissions."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/worker.go:110","note":"Every org archive includes the Server log excerpt alongside Basic information."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/center_models.go:89","note":"Org bundle POST and both recipe collector lists use the same rejecting catalog before enqueue. Scheduled and retried work retains the org restriction. Logs use the org-filtered excerpt. The compatibility POST is instance-only."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/worker.go:120","note":"Direct and scheduled or retried builds use org-filtered plugin settings and folder counts, and connectivity validates each source against org-filtered discovery before health lookup. Feature-off has no org bundle path."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/infra/log/support.go:51","note":"Direct, scheduled and retried org archives use the ring’s single structured authenticated org attribution and exclude unattributed and other-org entries. The worker rejects other instance collectors and legacy has no org archives."}
      ],
      "summary": "The implementation enforces org-scoped collection and filters the server log excerpt by authenticated org, with incomplete creation auditing."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:114","note":"Form and compatibility POST, org and instance recipe endpoint and bundle steps, scheduled jobs and lease retries converge on the same per-hop resolved-address check before direct or proxied dispatch. Legacy feature-off and migrations perform no endpoint fetches."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:114","note":"The loop allows more than three redirects, and HAR body inspection also reads up to 65,537 bytes before the separate bounded drain."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:21","note":"The resolved IP predicate omits the required full 0/8 and embedded IPv4 checks for NAT64 and 6to4."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:51","note":"The allowlist is operator configuration. Form and compatibility POST, org and instance recipes, scheduled or retried jobs, redirects and proxy dispatch expose no tenant-controlled bypass setting. Legacy and migration paths add none."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:108","note":"The fetch loop returns telemetry without writing an audit record for successful or refused requests."}
      ],
      "summary": "Both endpoint entry points use the same guarded fetch loop, with gaps in address classification, redirect and body bounds, and auditing."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/health.go:66","note":"The recorder uses field allowlists without matching decrypted secure values or basic-auth credential representations."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/health.go:75","note":"Response header selection omits Set-Cookie, but token endpoint responses go through the generic body filter without mandatory whole-body masking."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/health.go:109","note":"The recorder does not load the data source’s custom header names, and allowlisted names can retain values when configured as custom headers."},
        {"id":"3.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:220","note":"URL stripping covers local capture and imported plugin telemetry before archive assembly and encryption. Authenticated and shared file views, downloads and both cURL builders use those stored URLs. Org, instance, recipe and retried builds share the writer. Legacy and migrations add no connectivity HAR."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/infra/httpclient/harcapture/health.go:34","note":"SafeURL removes userinfo and the full query from local, imported and endpoint HAR entries before storage. Both viewers copy the recorded URL and legacy has no connectivity capture."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/health.go:66","note":"The recorder retains selected request header values and can retain request body fields. Both cURL builders can emit retained values."}
      ],
      "summary": "The archive writer strips URL credentials before either viewer can use the HAR, while retaining selected headers and body fields."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:92","note":"Org admins can add local verification keys."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:157","note":"Apply logs omit publisher key ID and origin, and stop and publisher mutations lack the required records."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/setting/setting.go:2787","note":"Verify and apply restrict local keys to the current org, but the implementation has no built-in key and reads publishers instead of recipe_publisher_keys."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/runs.go:124","note":"Expiry is signed and checked and duration is bounded, but applying creates a fresh run ID without enforcing uniqueness of the recipe ID per scope."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/scheduler.go:67","note":"Reconciliation installs process-wide log levels from saved recipes."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes.go:105","note":"Log-level validation checks the step payload without requiring a global publisher and Grafana server admin before acceptance."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/Recipes.tsx:77","note":"The server supplies origin, but the verified badge renders only the publisher name."}
      ],
      "summary": "Publisher lookup is org-isolated, while org-signed recipes can still install process-wide logging overrides."
    }
  ]
}
```