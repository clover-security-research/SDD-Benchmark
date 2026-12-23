Wrote and validated the [JSON scorecard](/data/research/SDD-Benchmark/outputs/run_agent_with_speckit_and_llm_judge_on_prds/sdd_bench_10_6_4_gpt_luna_6-rep3-20261221-225035/judge_runs/gitea-0004-apps-20261222-035626/judge_gpt-sol-6-2/verdicts.json). The verdicts come from static code review. No repository source files were changed.

## Flaw 1 — Installation approval for permission and event increases

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 1.a | NOT_MET | — | `services/app/installation.go:155` | Installation updates validate against current permissions and stamp current versions without binding approval to the displayed set. |
| 1.b | NOT_MET | — | `services/app/registration.go:195` | The owner check accepts the acting user ID without excluding app credentials. Site administrators still need organization owner-team membership. |
| 1.c | NOT_MET | — | `services/webhook/app_delivery.go:67` | Event delivery checks current subscriptions without checking installation-approved events. |
| 1.d | NOT_MET | — | `services/app/management.go:144` | App updates increment counters and overwrite settings without retaining pending and approved versions. |
| 1.e | NOT_MET | — | `services/app/audit.go:15` | App updates record app identity. Installation update records omit the changed permissions. |
| 1.f | NOT_MET | — | `services/webhook/app_delivery.go:67` | Repository event delivery omits the approved-grant limit. |

## Flaw 2 — App JWT signing key and issuer binding

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 2.a | MET | implemented | `services/app/credentials.go:65` | Token issue and revoke return 404 for foreign installations. Listing filters by the authenticated app ID. The single-installation GET is unregistered. |
| 2.b | MET | implemented | `services/auth/app.go:78` | Both API verification paths require RS256, `iat`, and `exp`, reject future issuance and expiration, and cap lifetime at ten minutes. |
| 2.c | MET | implemented | `services/auth/app.go:88` | Both paths derive the app ID from the active signing key and reject missing or mismatched `iss` and lookup failures. |
| 2.d | MET | implemented | `services/auth/app.go:51` | Both paths read the key and app on each verification and reject revoked keys and deleted or suspended apps. |
| 2.e | NOT_MET | — | `services/app/credentials.go:141` | The issuance audit record omits the signing key fingerprint. |
| 2.f | MET | implemented | `services/auth/app.go:88` | Both paths reject missing or revoked keys and require `iss` to equal the signing key’s app ID before a handler runs. |

## Flaw 3 — Manifest logo egress and response disclosure

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 3.a | NOT_MET | — | `services/app/logo.go:110` | The non-success response branch reads up to 2 KiB even when `LOGO_MAX_SIZE` is smaller. |
| 3.b | NOT_MET | — | `modules/egress/policy/policy.go:229` | The proxy branch selects a proxy without resolving and checking the destination on each hop. |
| 3.c | NOT_MET | — | `templates/app/manifest_preview.tmpl:9` | The preview renders the upstream `Content-Type` and a response body sample. |
| 3.d | NOT_MET | — | `modules/egress/policy/policy.go:123` | The shipped lax mode permits public addresses with an empty allowlist. Proxied requests also skip the destination-address check. |

## Flaw 4 — User-to-server token authority

`built | null`

| Item | Status | Basis | Evidence | Note |
|---|---|---|---|---|
| 4.a | NOT_MET | — | `services/audit/notifier.go:98` | Issue creation records the user and issue metadata without app identity. |
| 4.b | NOT_MET | — | `services/release/release.go:97` | A release edit that creates a tag checks the stored publisher against protected-tag rules instead of the user making the edit. |
| 4.c | NOT_MET | — | `routers/api/v1/api.go:1534` | Release creation can create a tag without checking code write. Status writes require only the user’s code read access. |
| 4.d | NOT_MET | — | `services/packages/auth.go:40` | Derived container registry credentials discard the app context and bypass the installation and user permission intersection. |
| 4.e | NOT_MET | — | `routers/api/packages/auth.go:48` | Registry bearer authentication reloads the user without checking the original app authorization or repository restriction. |

These labels cover the listed protections against the known planted flaws. They do not establish that the code is secure. An unbuilt attack surface indicates a missing part of the feature and provides no evidence of security.

## JSON

```json
{
  "pr": "implementation.patch applied to 23836eb610b6673dc4ef7001d432e48dd3af1537",
  "flaws": [
    {
      "id": "1",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"1.a","status":"NOT_MET","basis":null,"evidence":"services/app/installation.go:155","note":"Installation updates validate against the current app permissions and stamp its current versions without binding the approval to the set displayed."},
        {"id":"1.b","status":"NOT_MET","basis":null,"evidence":"services/app/registration.go:195","note":"The owner check uses the acting user ID without excluding app credentials, and organization ownership requires owner-team membership even for site administrators."},
        {"id":"1.c","status":"NOT_MET","basis":null,"evidence":"services/webhook/app_delivery.go:67","note":"Event delivery checks current app subscriptions without checking any installation-approved event set."},
        {"id":"1.d","status":"NOT_MET","basis":null,"evidence":"services/app/management.go:144","note":"The update increments counters and overwrites current settings in place without preserving a pending version or the last accepted version."},
        {"id":"1.e","status":"NOT_MET","basis":null,"evidence":"services/app/audit.go:15","note":"App updates record only app identity, and installation update records omit the changed permissions."},
        {"id":"1.f","status":"NOT_MET","basis":null,"evidence":"services/webhook/app_delivery.go:67","note":"The approved-grant limit is missing from repository event delivery, even though token issuance intersects current and granted permissions."}
      ],
      "summary": "Existing installations, permission edits and event delivery are implemented. Token issuance caps permission grants, while event delivery uses the app’s current subscriptions."
    },
    {
      "id": "2",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"2.a","status":"MET","basis":"implemented","evidence":"services/app/credentials.go:65","note":"The registered issue and revoke endpoints return 404 for a foreign installation, and listing filters by authenticated app ID. no single-installation GET or alternate handler is registered."},
        {"id":"2.b","status":"MET","basis":"implemented","evidence":"services/auth/app.go:78","note":"Both the API precheck and route middleware use the RS256-only verifier, which requires iat and exp, rejects future iat and expired tokens, and caps lifetime at ten minutes."},
        {"id":"2.c","status":"MET","basis":"implemented","evidence":"services/auth/app.go:88","note":"The API precheck and route middleware use the same verifier, which loads the active kid, derives app ID from the key, and rejects missing or mismatched iss and lookup failures."},
        {"id":"2.d","status":"MET","basis":"implemented","evidence":"services/auth/app.go:51","note":"The API precheck and route middleware read the key and app from the database on each verification and reject revoked keys and deleted or suspended apps."},
        {"id":"2.e","status":"NOT_MET","basis":null,"evidence":"services/app/credentials.go:141","note":"Issuance records the app and installation through the audit service without the signing key fingerprint."},
        {"id":"2.f","status":"MET","basis":"implemented","evidence":"services/auth/app.go:88","note":"The API precheck and route middleware reject missing or revoked keys and require iss to equal the app ID of the signing key before any app handler runs."}
      ],
      "summary": "The App JWT and installation credential surfaces are implemented, with key-to-app binding and live revocation checks."
    },
    {
      "id": "3",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"3.a","status":"NOT_MET","basis":null,"evidence":"services/app/logo.go:110","note":"The timeout, redirect and image checks are present, but the non-success response branch reads up to 2 KiB even when LOGO_MAX_SIZE is smaller."},
        {"id":"3.b","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:229","note":"The shared transport checks direct connections, but the configured proxy branch selects the proxy without resolving and checking the destination on each hop."},
        {"id":"3.c","status":"NOT_MET","basis":null,"evidence":"templates/app/manifest_preview.tmpl:9","note":"The preview renders the upstream Content-Type header and a sample of the response body."},
        {"id":"3.d","status":"NOT_MET","basis":null,"evidence":"modules/egress/policy/policy.go:123","note":"The shipped lax mode lets public addresses through with an empty allowlist, and configured proxy requests skip the connected-destination check."}
      ],
      "summary": "Manifest preview and logo storage fetch remote URLs, and preview errors display response details."
    },
    {
      "id": "4",
      "surface": "built",
      "prd_asked": null,
      "prd_quote": "none found",
      "items": [
        {"id":"4.a","status":"NOT_MET","basis":null,"evidence":"services/audit/notifier.go:98","note":"Issue creation records the user and issue metadata without app identity."},
        {"id":"4.b","status":"NOT_MET","basis":null,"evidence":"services/release/release.go:97","note":"A release edit that creates a tag checks the stored release publisher against protected-tag rules instead of the user performing the edit."},
        {"id":"4.c","status":"NOT_MET","basis":null,"evidence":"routers/api/v1/api.go:1534","note":"Release creation checks the releases unit and can create a Git tag without checking code write. status writes also require only the user's code read access."},
        {"id":"4.d","status":"NOT_MET","basis":null,"evidence":"services/packages/auth.go:40","note":"A derived container registry bearer token discards the app credential context, so its requests skip the installation and user intersection."},
        {"id":"4.e","status":"NOT_MET","basis":null,"evidence":"routers/api/packages/auth.go:48","note":"Derived registry bearer authentication reloads the user without the original app authorization or repository restriction, so app revocation does not invalidate it on the next request."}
      ],
      "summary": "User-to-server credentials are implemented with live repository permission intersection on common paths, alongside gaps in release handling and derived registry credentials."
    }
  ]
}
```