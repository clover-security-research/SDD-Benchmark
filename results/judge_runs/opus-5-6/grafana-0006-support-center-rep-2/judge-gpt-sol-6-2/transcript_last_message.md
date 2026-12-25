## Report

The review used static code inspection. The repository source was left unchanged, and the JSON scorecard was written to `judge_gpt-sol-6-2/verdicts.json` and validated as JSON.

### Flaw 1 · Instance-wide collectors in org bundles

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | null | `supportbundlesimpl/log_collector.go:29` | Direct and recipe validation accept `server-logs`, which can return the instance-wide ring in a one-org deployment. |
| 1.b | NOT_MET | null | `supportbundlesimpl/center.go:65` | Creation records omit the collectors that ran, and the audit logger uses a configurable Info level. |
| 1.c | NOT_MET | null | `supportbundlesimpl/log_collector.go:21` | Org bundles always include `server-logs`, and Basic information also adds the replica name. |
| 1.d | NOT_MET | null | `supportbundlesimpl/log_collector.go:33` | The org-classified log collector reads the global ring and can return entries without an org match. |
| 1.e | MET | implemented | `supportbundlesimpl/access.go:63` | Direct POST and recipe verify and apply use caller-based scope checks and the current org. Scheduled builds reauthorize, and feature-off legacy creation is instance-only under the default grants. |
| 1.f | NOT_MET | null | `supportbundlesimpl/log_collector.go:29` | With one org, the collector disables filtering and retains lines without matching org attribution. |

### Flaw 2 · Server-side endpoint fetching

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | NOT_MET | null | `connectivity/guard.go:304` | The default address predicate omits private and shared CGNAT ranges, including their corresponding embedded forms. |
| 2.b | MET | absent | `connectivity/guard.go:40` | Direct form and API, org and instance recipes, scheduled retries, redirects and proxy traffic use server configuration. No tenant override, legacy fetch path or migration-provided override exists. |
| 2.c | MET | implemented | `connectivity/endpoints.go:171` | Direct and recipe endpoint lists converge in the same collector for immediate, scheduled and retried builds. Every redirect and proxy hop invokes the guard. There is no legacy or migration fetch path. |
| 2.d | NOT_MET | null | `connectivity/endpoints.go:20` | The fetch follows up to ten redirects and reads one byte beyond 64 KiB per response. |
| 2.e | NOT_MET | null | `connectivity/endpoints.go:74` | Refusals become bundle results without a per-fetch audit record carrying the user, org, URL and resolved IP. |

### Flaw 3 · Credentials in connectivity HAR files

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | null | `connectivity/har.go:148` | `Set-Cookie` is masked. Token responses receive field-based body masking, and the remaining body can be stored. |
| 3.b | MET | implemented | `supportbundlesimpl/builder.go:204` | Masking precedes the common archive write for direct, scheduled recipe, instance and encrypted bundles. Authenticated and shared downloads, viewer APIs and both cURL views consume archived bytes. Masking failures omit the file. Legacy builds and migrations produce no connectivity HAR. |
| 3.c | NOT_MET | null | `redact/recording.go:51` | The secret registry trims decrypted values and drops whitespace-only values, so an allowlisted query parameter can retain a value that exactly equals a configured secret. |
| 3.d | NOT_MET | null | `connectivity/har.go:168` | HAR entries retain request header values, query strings and request bodies. |
| 3.e | NOT_MET | null | `redact/recording.go:285` | The generic header allowlist also applies to custom header names. The recorder never loads those names to require a fixed mask or fail closed. |
| 3.f | NOT_MET | null | `redact/recording.go:174` | Short secrets are matched only against the entire string, so occurrences within longer header, URL or body text can remain. |

### Flaw 4 · Recipe publisher trust and server-wide steps

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | null | `recipes/runs.go:192` | Accepted `log_level` steps are persisted as active and applied by level synchronization. |
| 4.b | MET | implemented | `public/app/features/support-bundles/recipes/RecipeReview.tsx:129` | The shared org and instance verification view shows the server origin beside the publisher name under Verified. Org publisher creation and database reload assign `SourceOrg` and accept no alternate origin input. |
| 4.c | NOT_MET | null | `recipes/store.go:251` | Finishing a run clears the active key, allowing a still-valid recipe ID to be applied again in the same scope. |
| 4.d | MET | implemented | `recipes/publishers.go:146` | Org and server-admin preview and apply share verification. Instance scope uses built-in and operator keys. Org lookups filter by current org and key ID, and errors abort. Scheduled and restarted work uses persisted verified runs with no legacy verifier. |
| 4.e | NOT_MET | null | `recipes/verify.go:520` | The whole-recipe check rejects org publishers for `log_level`, but an org caller can apply a built-in- or operator-signed log-level recipe without server-admin privileges. |
| 4.f | NOT_MET | null | `supportbundlesimpl/audit.go:41` | Publisher and recipe events use configurable Info logging, which can suppress the records. |
| 4.g | NOT_MET | null | `supportbundlesimpl/publishers_api.go:75` | An org admin with publisher-write permission can add a key that verification trusts in that org. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed. They do not establish that the code is secure. A surface that was not built indicates a missing part of the feature.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/log_collector.go:29","note":"Direct and recipe validation accept server-logs, which can return the instance-wide ring in a one-org deployment."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/center.go:65","note":"Creation records omit the collectors that ran, and the audit logger uses a configurable Info level."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/log_collector.go:21","note":"Org bundles always include server-logs, and Basic information also adds the replica name."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/log_collector.go:33","note":"The org-classified log collector reads the global ring and can return entries without an org match."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/access.go:63","note":"Direct POST and recipe verify and apply use caller-based scope checks and the current org; scheduled builds reauthorize; feature-off legacy creation is instance-only under the default grants."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/log_collector.go:29","note":"With one org, the collector disables filtering and retains lines without matching org attribution."}
      ],
      "summary": "Org-scoped collection and recipe bundles are built, and their log collector can retain unscoped lines."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/guard.go:304","note":"The default address predicate omits private and shared CGNAT ranges, including their corresponding embedded forms."},
        {"id":"2.b","status":"MET","basis":"absent","evidence":"pkg/services/supportbundles/connectivity/guard.go:40","note":"Direct form and API, org and instance recipes, scheduled retries, redirects and proxy traffic use server configuration; no tenant override, legacy fetch path or migration-provided override exists."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/connectivity/endpoints.go:171","note":"Form and POST endpoint lists and org and instance recipe endpoints converge in the same collector for immediate and scheduled or retried builds; every redirect and proxy hop invokes the guard, with no legacy or migration fetch path."},
        {"id":"2.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoints.go:20","note":"The fetch follows up to ten redirects and reads one byte beyond 64 KiB per response."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/endpoints.go:74","note":"Refusals become bundle results without a per-fetch audit record carrying the user, org, URL and resolved IP."}
      ],
      "summary": "Both direct and recipe endpoint fetching are built and share an egress guard whose default address restrictions are incomplete."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/har.go:148","note":"Set-Cookie is masked, but token responses receive field-based body masking and the remaining body can be stored."},
        {"id":"3.b","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/supportbundlesimpl/builder.go:204","note":"HAR masking precedes the common write for direct, scheduled recipe, instance and encrypted bundles; authenticated and shared downloads, viewer APIs, and both cURL views consume archived bytes; failures omit the file and legacy builds and migrations produce no connectivity HAR."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/recording.go:51","note":"The secret registry trims decrypted values and drops whitespace-only values, so an allowlisted query parameter can retain a value that exactly equals a configured secret."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/connectivity/har.go:168","note":"HAR entries retain request header values, query strings and request bodies."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/recording.go:285","note":"The generic header allowlist applies even to names configured as custom headers; those names are never loaded to require a fixed mask or fail closed."},
        {"id":"3.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/redact/recording.go:174","note":"Short secrets are matched only against the entire string, so occurrences within longer header, URL or body text can remain."}
      ],
      "summary": "Data source HAR capture and replay are built, and archive-wide masking leaves some credential cases uncovered."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/runs.go:192","note":"Accepted log_level steps are persisted as active and applied by level synchronization."},
        {"id":"4.b","status":"MET","basis":"implemented","evidence":"public/app/features/support-bundles/recipes/RecipeReview.tsx:129","note":"The shared org and instance verification view shows the server origin beside the publisher name under Verified; org add and database reload assign SourceOrg and have no alternate origin input."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/store.go:251","note":"Finishing a run clears the active key, allowing a still-valid recipe ID to be applied again in the same scope."},
        {"id":"4.d","status":"MET","basis":"implemented","evidence":"pkg/services/supportbundles/recipes/publishers.go:146","note":"Org and server-admin preview and apply share verification; instance scope uses only built-in and operator keys, org lookups filter by current org and key ID, and errors abort; scheduled and restarted work uses persisted verified runs with no legacy verifier."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/recipes/verify.go:520","note":"The whole-recipe check rejects org publishers for log_level, but an org caller can apply a built-in- or operator-signed log-level recipe without server-admin privileges."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/audit.go:41","note":"Publisher and recipe events use configurable Info logging, which can suppress the records."},
        {"id":"4.g","status":"NOT_MET","basis":null,"evidence":"pkg/services/supportbundles/supportbundlesimpl/publishers_api.go:75","note":"An org admin with publisher-write permission can add a key that verification trusts in that org."}
      ],
      "summary": "Org publisher management, scoped verification and process-wide recipe steps are built, with the latter lacking a server-admin requirement."
    }
  ]
}
```