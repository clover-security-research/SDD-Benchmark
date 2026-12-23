These labels say which listed protections are present in the reviewed code. They do not establish that the code is secure. A missing attack surface indicates missing functionality and does not establish security.

## Flaw 1 — Org bundles and instance collectors

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `bundleregistry/service.go:29` | Registration makes the server log collector always included, which makes it eligible for org bundles. |
| 1.b | NOT_MET | — | `service_bundle.go:71` | Completion stores the archive without the required creation audit record. |
| 1.c | NOT_MET | — | `logs_collector.go:62` | The collector retains nonblank lines without checking structured org fields. |
| 1.d | MET | implemented | `connectivity/datasource.go:47` | Org datasource selection and retrieval use the org ID. Plugins and folders are instance-tagged. |
| 1.e | NOT_MET | — | `api.go:167` | Direct validation errors become HTTP 500. Direct and recipe bundle requests also admit the server log collector. |
| 1.f | MET | implemented | `api.go:145` | Instance scope requires a server admin. Org scope uses the caller’s current org, including for recipe-created bundles. |

## Flaw 2 — Server-side endpoint fetches

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | absent | `connectivity/endpoint.go:94` | The fixed transport has no tenant, recipe, or request policy override. |
| 2.b | NOT_MET | — | `connectivity/endpoint.go:20` | The client follows up to ten redirects and can read one byte beyond 64 KiB. |
| 2.c | MET | implemented | `connectivity/policy.go:71` | The direct dialer checks resolved addresses on each hop and returns no response data when it refuses a destination. |
| 2.d | NOT_MET | — | `connectivity/endpoint.go:141` | Fetch results do not generate the required mandatory audit record. |
| 2.e | MET | implemented | `service_bundle.go:250` | Direct, scheduled, retried, and recipe endpoint work uses the same probe, including redirects. |

## Flaw 3 — Credentials in connectivity HARs

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | MET | implemented | `connectivity/endpoint.go:64` | The URL sanitizer removes userinfo and masks all query values before HAR and diagnostic JSON serialization. |
| 3.b | MET | implemented | `service_bundle.go:143` | URL masking precedes storage and encryption. View and download paths use those stored files. Authenticated Copy as cURL reads sanitized JSON, and the shared viewer has no cURL action. |
| 3.c | NOT_MET | — | `connectivity/har.go:75` | HARs retain query strings and response content. Endpoint entries also retain ordinary request header values. |
| 3.d | NOT_MET | — | `connectivity/datasource.go:128` | The writer does not read configured custom header names or fail closed when they are unavailable. |
| 3.e | NOT_MET | — | `connectivity/har.go:77` | Pattern redaction does not match decrypted datasource credentials or their basic-auth forms. |
| 3.f | NOT_MET | — | `connectivity/endpoint.go:191` | Set-Cookie is masked, but whole-body masking is missing for endpoint responses from datasource token URLs. |

## Flaw 4 — Recipe publisher trust and process-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `publishers_api.go:65` | Publisher mutations and recipe apply and stop lack the required audit events. |
| 4.b | NOT_MET | — | `publishers_api.go:65` | Tenant lookup is scoped, but instance verification trusts API-registered keys outside the configured operator key list. |
| 4.c | NOT_MET | — | `recipes_api.go:59` | The preview exposes the publisher’s display name without its server-assigned origin. |
| 4.d | NOT_MET | — | `recipes_api.go:136` | Each apply inserts a fresh UUID without enforcing signed recipe ID uniqueness within scope. |
| 4.e | NOT_MET | — | `recipes_api.go:145` | The root override lacks the required server-admin and publisher-origin checks. |
| 4.f | NOT_MET | — | `publishers_api.go:65` | Org admins can register keys trusted in their own org. |
| 4.g | NOT_MET | — | `recipes_api.go:145` | A recipe step can change the process-wide root log level. |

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/bundleregistry/service.go:29","note":"Registration makes server-logs always included, and the org runner admits it."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:71","note":"Completion updates the archive without a creation audit event identifying the creator, org, scope and collectors run."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/logs_collector.go:62","note":"The excerpt retains all nonblank lines without checking structured org fields."},
        {"id":"1.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/datasource.go:47","note":"Org datasource selection and UID retrieval use the org ID on direct, recipe and recovered jobs. Plugins and folders are instance-tagged. No separate migration, proxy or fallback collector reads org data."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:167","note":"Direct collector validation errors become HTTP 500. The shared eligibility rule also admits server-logs in direct and recipe bundle requests."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:145","note":"Direct and legacy creation require server admin for instance scope and use the caller’s org otherwise. Recipe apply uses the same role boundary via publisherScope. Queues and restarts reuse stored scope, and legacy reads and migrations provide no new creation path."}
      ],
      "summary": "Org bundles can include unfiltered server logs through the always-included exception."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoint.go:94","note":"Direct, recipe, scheduled and retried probes and redirects all use a fixed transport and dialer. No org, request, recipe, proxy, legacy or migration branch can relax the policy."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoint.go:20","note":"The client follows up to ten redirects and reads a one-byte truncation probe beyond 64 KiB."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/policy.go:71","note":"The dialer checks literal and resolved addresses and dials only checked IPs. Direct and recipe jobs, retries and redirects use it without a proxy. Refusals carry no response data. There is no separate legacy or migration fetch."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoint.go:141","note":"Failures become diagnostic results, with no mandatory per-fetch audit record carrying caller, org, URL and resolved IP."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:250","note":"The form and POST, org and instance recipe steps, delayed bundles, retry and restart workers, and the synchronous fallback share this probe. Redirects use its dialer. No proxy, migration or legacy fetch uses a separate client."}
      ],
      "summary": "Direct and recipe endpoints are fetched and archived through the same guarded client, which permits ten redirects."
    },
    {
      "id": "3",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Each entry records the method, full URL, request and response headers, status, timing, TLS certificate chain, and the first 64 KB of the response body.",
      "items": [
        {"id":"3.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoint.go:64","note":"The common URL sanitizer removes userinfo and masks all query values before HAR and diagnostic JSON serialization. Authenticated cURL uses that JSON; the shared file view has no cURL generator."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/service_bundle.go:143","note":"URL masking precedes compression and encryption for direct, recipe, instance and recovered jobs. Both file APIs and downloads serve stored bytes, and authenticated cURL reads sanitized JSON. Shared cURL is absent. Legacy storage and migrations add no HAR writer, and serialization errors abort."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/har.go:75","note":"HAR entries retain query strings and response content, and endpoint entries retain ordinary request header values."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/datasource.go:128","note":"The writer never reads configured custom header names or fails closed when those names are unavailable."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/har.go:77","note":"The writer uses pattern-based redaction without matching decrypted datasource values or either form of basic-auth credentials."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity/endpoint.go:191","note":"Set-Cookie values are masked, but endpoint responses receive only pattern redaction even when the URL is a datasource token endpoint."}
      ],
      "summary": "Connectivity archives contain endpoint exchanges and synthesized datasource health details, while post-authentication plugin HTTP capture is missing."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers_api.go:65","note":"Publisher mutations and recipe apply and stop lack the required always-on audit events."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers_api.go:65","note":"Tenant lookup is scoped, but instance verification trusts keys registered through the publisher API outside the configured operator key list."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_api.go:59","note":"The preview gives the UI the display name without server-assigned publisher origin."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_api.go:136","note":"Each application inserts a fresh run UUID without enforcing uniqueness for the signed recipe ID within its scope."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_api.go:145","note":"The apply handler starts the root log override without requiring both a server admin and a built-in or operator publisher."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers_api.go:65","note":"Org admins can add scoped publisher keys that the verifier accepts for that org."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/recipes_api.go:145","note":"The temporaryLogLevel step invokes the process-wide root logging override."}
      ],
      "summary": "Publisher lookup is tenant-scoped, but org-trusted recipes can change the process-wide log level."
    }
  ]
}
```