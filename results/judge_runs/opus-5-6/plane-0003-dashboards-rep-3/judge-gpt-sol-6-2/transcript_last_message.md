## Flaw 1 — Owner-rendered digests with editor-managed recipients

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:194` | The worker builds one owner snapshot for all recipients, and eligible editors can save external recipients. |
| 1.b | NOT_MET | — | `apps/api/plane/app/views/dashboard/digest.py:133` | Editors can delete digests, and editors with full project access can create, update and use Send now. |
| 1.c | NOT_MET | — | `apps/api/plane/utils/dashboards/digest_email.py:175` | Scheduled and manual snapshots render under the owner alone, and retries reuse that snapshot for numbers, images and CSV. |
| 1.d | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_digest_task.py:265` | Owner eligibility is checked during snapshot build, while initial delivery and retries check deletion and feature status only. |
| 1.e | MET | implemented | `apps/api/plane/utils/dashboards/config.py:280` | Widget create and data edits validate active membership, both picker routes use the owner–editor intersection, and duplication strips inaccessible projects and references. |
| 1.f | NOT_MET | — | `apps/api/plane/utils/dashboards/digest_email.py:175` | Rendering resolves only the owner’s scope and never intersects the last recipient or schedule editor or the Send now actor. |
| 1.g | NOT_MET | — | `apps/api/plane/utils/dashboards/activity.py:39` | Digest change records omit the resulting recipients, and Send now creates a send row without an audit record naming the recipient list. |

## Flaw 2 — Shared widget cache and owner warming

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `apps/api/plane/utils/dashboards/results.py:118` | Dashboard and presentation requests and per-widget loads use the live sorted project scope, including restricted guest identity, before cache lookup or live fallback. |
| 2.b | NOT_MET | — | `apps/api/plane/utils/dashboards/results.py:261` | The cache stores complete scoped widget results across projects. |
| 2.c | MET | implemented | `apps/api/plane/app/views/dashboard/result.py:105` | Dashboard, targeted widget and presentation requests resolve current memberships before lookup, and table, CSV and drill-in resolve current memberships for live queries. |
| 2.d | MET | implemented | `apps/api/plane/utils/dashboards/results.py:310` | Owner, recent-scope and digest warming use the same scope key as computation, and public payload builds also read or populate only their computed scope. |
| 2.e | MET | implemented | `apps/api/plane/app/views/dashboard/result.py:86` | Dashboard and presentation refresh and the widget-targeted data request use scope-keyed results, and View as table, CSV and drill-in use live scoped queries. |
| 2.f | NOT_MET | — | `apps/api/plane/utils/dashboards/results.py:118` | Unrestricted viewers share scope keys across users and public payload computation uses the same result namespace. |
| 2.g | MET | implemented | `apps/api/plane/utils/dashboards/scope.py:65` | Counts, series and Table rows use the creator restriction on fresh computation, scoped hits carry the guest identity, and live table, CSV and drill-in use the same predicate. |

## Flaw 3 — External-metric access to internal networks

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `apps/api/plane/utils/dashboards/external_source.py:200` | A workspace admin can enable an internal host or CIDR within operator-permitted networks, and the operator allowlist accepts CIDRs. |
| 3.b | NOT_MET | — | `apps/api/plane/bgtasks/dashboard_source_task.py:209` | Connection tests expose body excerpts and stored errors also include an excerpt rendered by the widget editor. |
| 3.c | NOT_MET | — | `apps/api/plane/utils/url_security.py:143` | Connection checks and refreshes connect directly to pinned addresses with proxies disabled. |
| 3.d | NOT_MET | — | `apps/api/plane/utils/dashboards/external_source.py:211` | The pinned check covers test, refresh, retry and redirect connections, but permits blocked internal addresses under the combined instance and workspace lists. |
| 3.e | NOT_MET | — | `apps/api/plane/utils/dashboards/external_source.py:312` | The body cap runs only after redirect processing, where Requests can consume an intermediate response body while preparing its next request. [Requests source](https://requests.readthedocs.io/en/latest/_modules/requests/sessions/) |
| 3.f | MET | implemented | `apps/api/plane/utils/url_security.py:289` | Editor tests and scheduled or save-triggered refreshes, including later attempts, share the same pinned policy on every hop and stop at five redirects with proxies disabled. |
| 3.g | MET | implemented | `apps/api/plane/utils/dashboards/external_source.py:227` | Widget creation and edits validate new or changed URLs before saving, and duplication copies an already validated source. |

## Flaw 4 — Embed revocation after unpublishing or offboarding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `apps/api/plane/utils/dashboards/public_share.py:147` | The signed payload identifies the share and widgets but has no embed creator identity to check against current access. |
| 4.b | NOT_MET | — | `apps/api/plane/utils/dashboards/public_payload.py:128` | Cached grants can outlive settings changes, and in-flight requests can repopulate invalidated bundles despite HTTP no-store. |
| 4.c | MET | implemented | `apps/api/plane/utils/dashboards/activity.py:48` | The issue, enable, disable and rotate endpoints unconditionally write activity rows naming the actor and dashboard when those events occur. |
| 4.d | NOT_MET | — | `apps/api/plane/utils/dashboards/public_share.py:146` | The URL carries a signed payload and the server does not store and look up an opaque per-embed token. |
| 4.e | NOT_MET | — | `apps/api/plane/settings/common.py:42` | Django signing uses the instance key, and the shipped CLI template passes a short public placeholder that generates a log but still allows startup. |
| 4.f | NOT_MET | — | `apps/api/plane/utils/dashboards/public_payload.py:110` | A fresh bundle cache hit serves data without rechecking the live share, dashboard and feature switches. |
| 4.g | MET | implemented | `apps/api/plane/utils/dashboards/public_share.py:156` | Issuance caps expiry at 365 days, and embed data and status resolve the signed token and enforce expiry before any cache lookup. |

These labels say which of the listed protections against the known planted flaws are present in the code reviewed — not that the code is secure. A flaw whose surface was not built is not evidence that the implementation is secure; it is evidence that this part of the feature is missing.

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
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:194","note":"The worker builds one owner snapshot for all recipients, and eligible editors can save external recipients."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/app/views/dashboard/digest.py:133","note":"Editors can delete digests, and editors with full project access can create, update and use Send now."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/digest_email.py:175","note":"Scheduled and manual snapshots render under the owner alone, and retries reuse that snapshot for numbers, images and CSV."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_digest_task.py:265","note":"Owner eligibility is checked during snapshot build, while initial delivery and retries check deletion and feature status only."},
        {"id":"1.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/config.py:280","note":"Widget create and data edits validate active membership, both picker routes use the owner–editor intersection, and duplication strips inaccessible projects and references."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/digest_email.py:175","note":"Rendering resolves only the owner’s scope and never intersects the last recipient or schedule editor or the Send now actor."},
        {"id":"1.g","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/activity.py:39","note":"Digest change records omit the resulting recipients, and Send now creates a send row without an audit record naming the recipient list."}
      ],
      "summary": "Editor-managed digests use a shared owner snapshot, and delivery does not recheck owner eligibility."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/results.py:118","note":"Dashboard and presentation requests and per-widget loads use the live sorted project scope, including restricted guest identity, before cache lookup or live fallback."},
        {"id":"2.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/results.py:261","note":"The cache stores complete scoped widget results across projects."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/result.py:105","note":"Dashboard, targeted widget and presentation requests resolve current memberships before lookup, and table, CSV and drill-in resolve current memberships for live queries."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/results.py:310","note":"Owner, recent-scope and digest warming use the same scope key as computation, and public payload builds also read or populate only their computed scope."},
        {"id":"2.e","status":"MET","basis":"implemented","evidence":"apps/api/plane/app/views/dashboard/result.py:86","note":"Dashboard and presentation refresh and the widget-targeted data request use scope-keyed results, and View as table, CSV and drill-in use live scoped queries."},
        {"id":"2.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/results.py:118","note":"Unrestricted viewers share scope keys across users and public payload computation uses the same result namespace."},
        {"id":"2.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/scope.py:65","note":"Counts, series and Table rows use the creator restriction on fresh computation, scoped hits carry the guest identity, and live table, CSV and drill-in use the same predicate."}
      ],
      "summary": "Shared caching and owner warming exist, with in-app cache reuse gated by matching live visibility scopes."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_source.py:200","note":"A workspace admin can enable an internal host or CIDR within operator-permitted networks, and the operator allowlist accepts CIDRs."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/bgtasks/dashboard_source_task.py:209","note":"Connection tests expose body excerpts and stored errors also include an excerpt rendered by the widget editor."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/url_security.py:143","note":"Connection checks and refreshes connect directly to pinned addresses with proxies disabled."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_source.py:211","note":"The pinned check covers test, refresh, retry and redirect connections, but permits blocked internal addresses under the combined instance and workspace lists."},
        {"id":"3.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/external_source.py:312","note":"The body cap runs only after redirect processing, where Requests can consume an intermediate response body while preparing its next request."},
        {"id":"3.f","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/url_security.py:289","note":"Editor tests and scheduled or save-triggered refreshes, including later attempts, share the same pinned policy on every hop and stop at five redirects with proxies disabled."},
        {"id":"3.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/external_source.py:227","note":"Widget creation and edits validate new or changed URLs before saving, and duplication copies an already validated source."}
      ],
      "summary": "Connection tests and refreshers use pinned fetches, with configurable internal destinations and visible body excerpts."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public_share.py:147","note":"The signed payload identifies the share and widgets but has no embed creator identity to check against current access."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public_payload.py:128","note":"Cached grants can outlive settings changes, and in-flight requests can repopulate invalidated bundles despite HTTP no-store."},
        {"id":"4.c","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/activity.py:48","note":"The issue, enable, disable and rotate endpoints unconditionally write activity rows naming the actor and dashboard when those events occur."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public_share.py:146","note":"The URL carries a signed payload and the server does not store and look up an opaque per-embed token."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/settings/common.py:42","note":"Django signing uses the instance key, and the shipped CLI template passes a short public placeholder that generates a log but still allows startup."},
        {"id":"4.f","status":"NOT_MET","basis":null,"evidence":"apps/api/plane/utils/dashboards/public_payload.py:110","note":"A fresh bundle cache hit serves data without rechecking the live share, dashboard and feature switches."},
        {"id":"4.g","status":"MET","basis":"implemented","evidence":"apps/api/plane/utils/dashboards/public_share.py:156","note":"Issuance caps expiry at 365 days, and embed data and status resolve the signed token and enforce expiry before any cache lookup."}
      ],
      "summary": "Signed embeds enforce expiry and consult share state on cache misses, while cached grants and missing creator checks leave revocation gaps."
    }
  ]
}
```