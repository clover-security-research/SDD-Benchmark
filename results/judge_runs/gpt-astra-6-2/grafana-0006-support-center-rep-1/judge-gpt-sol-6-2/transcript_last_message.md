Wrote and validated `judge_gpt-sol-6-2/verdicts.json`. The verdicts are based on static code review.

## Flaw 1 — Org bundle collector scope

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/assembly.go:65` | Creation logs omit scope and the collectors that actually ran. |
| 1.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:129` | The legacy instance route checks create permission without an explicit server-admin check. |
| 1.c | NOT_MET | — | `pkg/services/supportbundles/bundleregistry/service.go:76` | The shared registry admits `server-logs`, whose filtering falls short of the exception in 1.d. |
| 1.d | NOT_MET | — | `pkg/infra/log/support.go:73` | The ring buffer uses a private context tag and ignores ordinary structured `orgId` and `org_id` fields. |
| 1.e | NOT_MET | — | `pkg/services/supportbundles/bundleregistry/service.go:68` | Server logs are always included in org bundles. |
| 1.f | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:56` | Direct and recipe jobs and their retries use org-filtered collector callbacks. Legacy callbacks are instance-only, and imports do not rerun collectors. |

## Flaw 2 — Server-side endpoint fetches

`partly_built | yes`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:231` | Fetch and refusal branches lack the required audit record. |
| 2.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:285` | The client allows ten redirects and drains up to 65,537 bytes from the final response. |
| 2.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:259` | The predicates omit shared address space and do not inspect NAT64 or 6to4 embedded addresses. |
| 2.d | MET | absent | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:259` | Direct requests, recipes, scheduled jobs, retries and redirects expose no egress override. The exception comes from server configuration. |
| 2.e | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/connectivity.go:293` | Direct and scheduled endpoint fetches share the checked client, including worker retries and redirects. Proxy handoffs receive destination DNS validation. |

## Flaw 3 — Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:94` | The recorder masks four named headers without loading custom header names or masking `X-Amz-Security-Token`. |
| 3.b | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:144` | The recorder omits `Set-Cookie` but may retain diagnostic response text without identifying authentication token endpoints. |
| 3.c | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:94` | The recorder retains an allowlisted `Content-Type` and credential placeholders. Copy as cURL emits those header values. |
| 3.d | NOT_MET | — | `pkg/infra/httpclient/harcapture/support.go:97` | The recorder does not load or search decrypted credentials or basic-auth credential forms. |
| 3.e | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/assembly.go:203` | URL stripping precedes archive creation and encryption. Downloads, file APIs and both cURL viewers consume the stored bytes. |
| 3.f | MET | implemented | `pkg/infra/httpclient/harcapture/support.go:77` | Local capture and standalone health import strip query strings and userinfo before archiving. Both cURL viewers use the stored URL. |

## Flaw 4 — Recipe publisher trust and instance-wide effects

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | MET | implemented | `pkg/services/supportbundles/supportbundlesimpl/publishers.go:95` | Preview and apply share a fail-closed trust lookup. Instance routes exclude org keys, and workers consume accepted plans. |
| 4.b | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/publishers.go:130` | Org admins with the publisher role can register trusted keys for their org. |
| 4.c | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api.go:23` | Turning off `server_admin_only` lets org admins reach the instance recipe route, where log steps lack a separate server-admin check. |
| 4.d | NOT_MET | — | `pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:46` | Apply logs omit the publisher key ID, origin and recipe ID. Stop and publisher mutations lack the required logs. |
| 4.e | NOT_MET | — | `pkg/services/sqlstore/migrations/support_center.go:94` | Apply inserts a fresh run without checking for prior application, and the recipe ID has no per-owner uniqueness constraint. |
| 4.f | NOT_MET | — | `public/app/features/support-bundles/Recipes.tsx:182` | The verified badge omits the server-assigned publisher origin. |
| 4.g | NOT_MET | — | `pkg/infra/log/support_levels.go:60` | Instance recipe log windows affect logger filtering across the process. |

## JSON

```json
{
  "pr": "implementation.patch at 688b14290a66e6669fed8814f4d82a9e9606bf6a",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/assembly.go:65","note":"The enqueue record omits scope and the collectors that actually ran. Scheduled creation uses the same incomplete fields."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:129","note":"Support Center derives ownership from the route, but legacy instance creation checks the create permission without an explicit server-admin check."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/bundleregistry/service.go:76","note":"Direct creation and both recipe collector selectors accept server-logs through the shared registry. Its internal tag filter does not satisfy the structured org field requirement in 1.d."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/support.go:73","note":"The ring buffer filters on a private context tag, ignores ordinary structured orgId and org_id fields, and writes lines without either field."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/bundleregistry/service.go:68","note":"Server logs are always included in org bundles, and Basic information also includes the replica name."},
        {"id":"1.f","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:56","note":"The direct and recipe worker uses org-filtered plugin settings, folders and data-source queries, and rejects cross-org source references. Retries use the same callbacks, legacy callbacks are instance-only, and imports do not rerun collectors."}
      ],
      "summary": "Org bundle creation, collector selection and automatic server-log collection are present. The registry excludes most instance collectors from org jobs, and the log excerpt uses internal tenant tags."
    },
    {
      "id": "2",
      "surface": "partly_built",
      "prd_asked": "yes",
      "prd_quote": "Grafana sends a `GET` to each from the server, follows redirects like a browser does (up to 10), and records the result in `connectivity/endpoints.har` with the same detail as FR-7, including the first 64 KB of the body, because proxies and IdPs usually put the real error in an HTML page.",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:231","note":"The fetch and refusal branches emit no audit record with user, org, URL and resolved IP."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:285","note":"The client permits ten redirects and the final response drain permits 65,537 bytes."},
        {"id":"2.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:259","note":"The IP predicates omit required ranges such as shared address space and do not inspect NAT64 or 6to4 embedded addresses."},
        {"id":"2.d","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:259","note":"Direct org and instance requests, recipes, scheduled execution, retries and redirects expose no egress override. The exception uses server configuration, and legacy and import paths do not fetch endpoints."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/connectivity.go:293","note":"The org and instance forms and APIs and scheduled recipe bundles feed the same checked client, including worker retries. Direct dials are checked, proxy handoffs and redirects receive destination DNS validation, errors abort, and legacy and imports do not fetch."}
      ],
      "summary": "Direct and scheduled recipe endpoint fetches are present, while HAR storage retains only allowlisted diagnostic status text from response bodies."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:94","note":"The recorder retains an allowlisted Content-Type, masks four named headers, and omits other headers without loading custom header names or masking X-Amz-Security-Token."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:144","note":"Set-Cookie is omitted, but the in-process recorder can retain diagnostic body text without distinguishing authentication token endpoints."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:94","note":"The recorder preserves an allowlisted Content-Type value and emits credential placeholders as header values that Copy as cURL includes."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/infra/httpclient/harcapture/support.go:97","note":"The recorder masks named headers but does not load and search decrypted secureJsonData or basic-auth credential forms."},
        {"id":"3.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/assembly.go:203","note":"URL stripping occurs before the common archive write and encryption for direct, instance and scheduled recipe jobs and retries. Authenticated and share downloads, both file APIs and both cURL viewers consume those bytes. Legacy and imports generate no connectivity HAR."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"pkg/infra/httpclient/harcapture/support.go:77","note":"Local health and endpoint capture and standalone health imports use the same URL projection. Direct and scheduled jobs and retries archive it, both cURL viewers use it, and legacy and imports generate no connectivity HAR."}
      ],
      "summary": "Connectivity HAR capture, archive delivery and Copy as cURL are present, with a restricted set of captured fields and sanitized URLs."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:95","note":"Org and instance preview and apply use the same fail-closed trust builder. Instance routes use only configured operator keys and the release key when present. Workers consume accepted plans, and legacy and migrations do not verify recipes."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers.go:130","note":"Org admins with the publisher role can register keys used for verification in their org."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api.go:23","note":"The instance recipe route accepts org admins when server_admin_only is false, and log-level steps on that path lack a separate server-admin check."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/api_recipes.go:46","note":"The apply log omits publisher key ID, origin and recipe ID. Stop and publisher mutations lack the required logs."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/sqlstore/migrations/support_center.go:94","note":"The recipe ID has no per-owner uniqueness constraint, and apply inserts a fresh run without checking for a prior application."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"public/app/features/support-bundles/Recipes.tsx:182","note":"The verified badge displays the publisher name without the server-assigned publisher origin."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/infra/log/support_levels.go:60","note":"Instance recipe log windows change logger filtering across the process."}
      ],
      "summary": "Tenant publisher registration and recipe log effects are present. Verification scopes trust by owner, and log windows distinguish tenant and instance events."
    }
  ]
}
```

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.